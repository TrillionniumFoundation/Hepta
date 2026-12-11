"""Fixed selfhost ELF binding to isolated sealed mappings and actual RX bytes.

The committed affine byte fixture exercises an independent SMT/ELF/live-byte
path. It is not evidence that this checkout's compiler produced the fixture.
Changed private bytes are only observed and restored, never invoked.
"""
from contextlib import contextmanager
from copy import deepcopy
import ctypes
import _ctypes
from hashlib import sha256
import importlib.util
import io
import os
from pathlib import Path
import platform
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_machine_elf import write_elf_object
from hepta.hia_native_differential import _pin_native_artifact
from hepta.hia_safe_core import validate_selfhost_scalar_artifact
from hepta.hia_safe_core_elf import _ELF, SafeCoreELFRejected
from hepta.hia_safe_core_leaf_elf import LEAF_LAYOUT
from hepta.hia_safe_core_loaded import (SafeCoreLoadedRejected, SELFHOST_LOADED_SCHEMA,
    bind_loaded_safe_core_artifact, bind_loaded_selfhost_scalar_artifact)
from hepta.hia_safe_core_selfhost_elf import ELF_PROFILE, bind_selfhost_scalar_artifact
from hepta.native_mapping_identity import verify_loaded_symbols
from tests.test_hia_safe_core_selfhost import AFFINE_ENTRY, AFFINE_TEXT, affine_document

AVAILABLE = (platform.system() == "Linux" and platform.machine().lower() in {"x86_64", "amd64"}
             and shutil.which("ld") is not None and importlib.util.find_spec("z3") is not None)


class SelfhostLoadedInputTests(unittest.TestCase):
    def test_public_selfhost_entry_has_no_caller_selected_authority_or_layout(self):
        for name in ("binder", "authority", "proof", "validation", "artifact_layout"):
            with self.subTest(name=name), patch("hepta.hia_safe_core_loaded.bind_selfhost_scalar_artifact") as binder:
                with self.assertRaises(TypeError):
                    bind_loaded_selfhost_scalar_artifact(b"object", b"final", "affine", 0,
                                                         object(), **{name: object()})
                binder.assert_not_called()

    def test_bounded_plain_inputs_reject_before_the_fixed_elf_binder(self):
        class Derived(bytes):
            pass
        valid = [b"object", b"final", "affine", 0, object()]
        cases = [(0, bytearray(b"object")), (1, memoryview(b"final")), (0, Derived(b"object")),
                 (0, b""), (1, b""), (1, bytes(8 * 1024 * 1024 + 1)),
                 (2, ""), (2, "x" * 513), (2, b"affine"),
                 (3, True), (3, -1), (3, 0.0), (3, None)]
        for index, value in cases:
            args = valid.copy()
            args[index] = value
            with self.subTest(index=index, kind=type(value).__name__), \
                    patch("hepta.hia_safe_core_loaded.bind_selfhost_scalar_artifact") as binder:
                with self.assertRaises(SafeCoreLoadedRejected):
                    bind_loaded_selfhost_scalar_artifact(*args)
                binder.assert_not_called()

    def test_legacy_public_entry_does_not_select_the_selfhost_profile(self):
        for layout in (ELF_PROFILE, SELFHOST_LOADED_SCHEMA, "selfhost", True):
            with self.subTest(layout=layout), \
                    patch("hepta.hia_safe_core_loaded.bind_selfhost_scalar_artifact") as binder:
                with self.assertRaisesRegex(SafeCoreLoadedRejected, "unknown loaded-artifact layout"):
                    bind_loaded_safe_core_artifact(b"object", b"final", "affine", 0,
                                                  object(), artifact_layout=layout)
                binder.assert_not_called()


@unittest.skipUnless(AVAILABLE, "qualified Linux x86-64, ld and pinned Z3 are required")
class SelfhostScalarLoadedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory(prefix="hia-selfhost-loaded-")
        cls.addClassCleanup(cls.temporary.cleanup)
        cls.root = Path(cls.temporary.name)
        cls.object_bytes = write_elf_object(AFFINE_TEXT, [{"name": "affine", "offset": AFFINE_ENTRY,
            "size": len(AFFINE_TEXT) - AFFINE_ENTRY, "global": True}], [])
        object_path, cls.path = cls.root / "fixture.o", cls.root / "fixture.so"
        object_path.write_bytes(cls.object_bytes)
        linked = subprocess.run(["ld", "-m", "elf_x86_64", "-shared", "-z", "defs",
            "-z", "noexecstack", "-z", "relro", "-z", "now", "--hash-style=both",
            "--build-id=none", str(object_path), "-o", str(cls.path)], capture_output=True, timeout=30)
        if linked.returncode:
            raise AssertionError(linked.stderr.decode(errors="replace"))
        cls.final_bytes = cls.path.read_bytes()
        # No candidate image is loaded until the fresh independent model passes.
        cls.validation = validate_selfhost_scalar_artifact(affine_document(), cls.object_bytes,
            cls.final_bytes, query_directory=cls.root / "queries")
        if [row["result"] for row in cls.validation["obligations"]] != ["sat", "unsat", "unsat", "unsat", "unsat"]:
            raise AssertionError("the supplied affine fixture did not pass the five model obligations")

    @contextmanager
    def load(self, path=None):
        _, _, descriptor = _pin_native_artifact(self.path if path is None else path)
        library = None
        try:
            library = ctypes.CDLL("/proc/self/fd/" + str(descriptor), mode=os.RTLD_LOCAL | os.RTLD_NOW)
            function = library.affine
            function.argtypes, function.restype = [ctypes.c_uint64], ctypes.c_uint64
            yield descriptor, function
        finally:
            try:
                if library is not None:
                    _ctypes.dlclose(library._handle)
            finally:
                os.close(descriptor)

    def bind(self, descriptor, function):
        return bind_loaded_selfhost_scalar_artifact(self.object_bytes, self.final_bytes,
                                                    "affine", descriptor, function)

    @staticmethod
    def protection():
        protect = ctypes.CDLL(None, use_errno=True).mprotect
        protect.argtypes, protect.restype = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int], ctypes.c_int
        return protect

    def test_fresh_model_exact_entry_and_live_bytes_match_before_and_after_finite_calls(self):
        with self.load() as (descriptor, function):
            before = self.bind(descriptor, function)
            self.assertEqual(before["schema"], SELFHOST_LOADED_SCHEMA)
            self.assertEqual(before["artifact_profile"], ELF_PROFILE)
            self.assertEqual(before["entry_symbol"], "affine")
            self.assertEqual(before["image_binding"], self.validation["image_binding"])
            self.assertEqual(before["image_binding"]["imports"], [])
            self.assertEqual(before["loaded_executable_sha256"], sha256(AFFINE_TEXT).hexdigest())
            self.assertEqual(before["loaded_executable_bytes"], len(AFFINE_TEXT))
            self.assertEqual(before["entry_file_offset"],
                self.validation["image_binding"]["linked_text_file_offset"] + AFFINE_ENTRY)
            self.assertEqual(before["loaded_mapping"]["inode"], os.fstat(descriptor).st_ino)
            for name in ("semantic_validation_performed", "native_function_invoked",
                         "whole_language_soundness_proved", "serialized_evidence_is_authority",
                         "execution_authority_granted"):
                self.assertIs(before[name], False)
            self.assertTrue(before["exact_sealed_file_bytes_observed"])
            self.assertTrue(before["exact_live_executable_bytes_observed"])
            for value in list(range(256)) + [value | 0xffffffffffffff00 for value in range(256)]:
                self.assertEqual(function(value), ((value & 255) * 3 + 1) & 255)
            self.assertEqual(self.bind(descriptor, function), before)

    def test_only_the_fixed_independent_selfhost_elf_binder_is_used(self):
        with self.load() as (descriptor, function):
            for layout in (None, LEAF_LAYOUT):
                with self.subTest(legacy_layout=layout), self.assertRaises(SafeCoreELFRejected):
                    bind_loaded_safe_core_artifact(self.object_bytes, self.final_bytes, "affine",
                                                  descriptor, function, artifact_layout=layout)
            with patch("hepta.hia_safe_core_loaded.bind_selfhost_scalar_artifact",
                       wraps=bind_selfhost_scalar_artifact) as binder, \
                    patch("hepta.hia_safe_core_loaded.bind_final_artifact", side_effect=AssertionError("legacy binder")), \
                    patch("hepta.hia_safe_core_loaded.bind_scalar_leaf_artifact", side_effect=AssertionError("leaf binder")), \
                    patch("subprocess.Popen", side_effect=AssertionError("producer or command execution")):
                result = self.bind(descriptor, function)
                binder.assert_called_once_with(self.object_bytes, self.final_bytes, "affine")
                self.assertEqual(result["image_binding"], self.validation["image_binding"])

    def test_unbound_object_bytes_reject_before_observing_a_descriptor(self):
        changed = bytearray(self.object_bytes)
        changed[_ELF(self.object_bytes, 1).section(".text")["offset"]] ^= 1
        with patch("hepta.hia_safe_core_loaded.os.dup", side_effect=AssertionError("not bound")):
            with self.assertRaisesRegex(SafeCoreELFRejected, "text bytes differ"):
                bind_loaded_selfhost_scalar_artifact(bytes(changed), self.final_bytes, "affine", 0, object())

    def test_another_entry_in_the_same_sealed_rx_image_is_refused(self):
        with self.load() as (descriptor, function):
            address = ctypes.cast(function, ctypes.c_void_p).value
            body = ctypes.CFUNCTYPE(ctypes.c_uint64, ctypes.c_uint64)(address - AFFINE_ENTRY)
            # File identity alone accepts this pointer. It is never invoked.
            verify_loaded_symbols(descriptor, {"affine": body})
            with self.assertRaisesRegex(SafeCoreLoadedRejected, "entry offset"):
                self.bind(descriptor, body)
            self.assertEqual(os.pread(descriptor, len(self.final_bytes), 0), self.final_bytes)

    def test_private_body_wrapper_and_tail_changes_are_refused_without_invocation(self):
        with self.load() as (descriptor, function):
            entry = ctypes.cast(function, ctypes.c_void_p).value
            text_start = entry - AFFINE_ENTRY
            page_size, protect = os.sysconf("SC_PAGE_SIZE"), self.protection()
            for offset in (0, AFFINE_ENTRY, len(AFFINE_TEXT) - 1):
                with self.subTest(text_offset=offset):
                    address = text_start + offset
                    page = address // page_size * page_size
                    original = ctypes.string_at(address, 1)
                    changed_memory = False
                    try:
                        self.assertEqual(protect(page, page_size, 3), 0)
                        ctypes.memmove(address, bytes([original[0] ^ 1]), 1)
                        changed_memory = True
                        self.assertEqual(protect(page, page_size, 5), 0)
                        self.assertEqual(os.pread(descriptor, len(self.final_bytes), 0), self.final_bytes)
                        verify_loaded_symbols(descriptor, {"affine": function})
                        with self.assertRaisesRegex(SafeCoreLoadedRejected, "actual executable mapping bytes differ"):
                            self.bind(descriptor, function)
                        # Never invoke the target with any changed byte.
                    finally:
                        if changed_memory:
                            self.assertEqual(protect(page, page_size, 3), 0)
                            ctypes.memmove(address, original, 1)
                        self.assertEqual(protect(page, page_size, 5), 0)
                    self.assertTrue(self.bind(descriptor, function)["exact_live_executable_bytes_observed"])

    def test_another_sealed_inode_and_unsealed_descriptor_keep_caller_ownership(self):
        with self.load() as (descriptor, function):
            _, _, other = _pin_native_artifact(self.path)
            try:
                with self.assertRaises(SafeCoreLoadedRejected):
                    self.bind(other, function)
                self.assertEqual(os.fstat(other).st_size, len(self.final_bytes))
            finally:
                os.close(other)
            with self.path.open("rb") as ordinary:
                with self.assertRaises(SafeCoreLoadedRejected):
                    self.bind(ordinary.fileno(), function)
                self.assertFalse(ordinary.closed)
            self.assertEqual(os.fstat(descriptor).st_size, len(self.final_bytes))

    def test_different_sealed_file_extent_is_refused_even_with_the_correct_entry(self):
        path = self.root / "extra-unchecked-byte.so"
        path.write_bytes(self.final_bytes + b"\0")
        with self.load(path) as (descriptor, function):
            verify_loaded_symbols(descriptor, {"affine": function})
            with self.assertRaisesRegex(SafeCoreLoadedRejected, "sealed image extent differs"):
                self.bind(descriptor, function)
            self.assertEqual(os.fstat(descriptor).st_size, len(self.final_bytes) + 1)

    def test_missing_or_short_live_memory_evidence_is_refused(self):
        for mode in ("unavailable", "short"):
            with self.subTest(mode=mode), self.load() as (descriptor, function):
                real_open, real_pread, memory_fds = os.open, os.pread, set()
                def observe_open(path, *args, **kwargs):
                    if path == "/proc/self/mem" and mode == "unavailable":
                        raise PermissionError("controlled missing live memory observation")
                    opened = real_open(path, *args, **kwargs)
                    if path == "/proc/self/mem":
                        memory_fds.add(opened)
                    return opened
                def observe_read(fd, size, offset):
                    data = real_pread(fd, size, offset)
                    return data[:-1] if fd in memory_fds else data
                with patch("hepta.hia_safe_core_loaded.os.open", side_effect=observe_open), \
                        patch("hepta.hia_safe_core_loaded.os.pread", side_effect=observe_read):
                    with self.assertRaises(SafeCoreLoadedRejected):
                        self.bind(descriptor, function)
                self.assertEqual(os.pread(descriptor, len(self.final_bytes), 0), self.final_bytes)

    def test_incomplete_executable_range_observation_is_refused(self):
        with self.load() as (descriptor, function), \
                patch("hepta.hia_safe_core_loaded.open", return_value=io.BytesIO(b""), create=True):
            with self.assertRaisesRegex(SafeCoreLoadedRejected, "complete kernel mapping evidence"):
                self.bind(descriptor, function)

    def test_changed_repeat_mapping_observation_never_returns_a_binding(self):
        with self.load() as (descriptor, function):
            calls = []
            def changed_observation(fd, symbols):
                result = verify_loaded_symbols(fd, symbols)
                calls.append(result)
                if len(calls) == 2:
                    result = deepcopy(result)
                    result["inode"] += 1
                return result
            with patch("hepta.hia_safe_core_loaded.verify_loaded_symbols", side_effect=changed_observation):
                with self.assertRaisesRegex(SafeCoreLoadedRejected, "changed during observation"):
                    self.bind(descriptor, function)
            self.assertEqual(len(calls), 2)
            self.assertEqual(os.fstat(descriptor).st_size, len(self.final_bytes))

    def test_writable_mapping_permissions_are_refused_without_target_invocation(self):
        with self.load() as (descriptor, function):
            address = ctypes.cast(function, ctypes.c_void_p).value
            page_size, protect = os.sysconf("SC_PAGE_SIZE"), self.protection()
            page = address // page_size * page_size
            try:
                self.assertEqual(protect(page, page_size, 3), 0)
                with self.assertRaises(SafeCoreLoadedRejected):
                    self.bind(descriptor, function)
            finally:
                self.assertEqual(protect(page, page_size, 5), 0)
            self.assertTrue(self.bind(descriptor, function)["exact_live_executable_bytes_observed"])


if __name__ == "__main__":
    unittest.main()
