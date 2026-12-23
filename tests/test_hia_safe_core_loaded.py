"""Actual proof/file/entry/memory custody, including private executable COW."""
from contextlib import contextmanager
import ctypes
import _ctypes
import importlib.util
import os
from pathlib import Path
import platform
import shutil
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_program import verify_program
from hepta.hia_program_native import emit_program_machine, compile_program_machine
from hepta.hia_safe_core import validate_safe_core_artifact
from hepta.hia_safe_core_loaded import bind_loaded_safe_core_artifact, SafeCoreLoadedRejected
from hepta.hia_native_differential import _pin_native_artifact
from hepta.native_mapping_identity import verify_loaded_symbols
from tests.test_hia_program import arithmetic

AVAILABLE = (platform.system() == "Linux" and platform.machine().lower() in {"x86_64", "amd64"}
             and shutil.which("ld") is not None and importlib.util.find_spec("z3") is not None)


def incomplete_loaded_observations(original):
    """Metadata-only omissions/corruptions; never pass these to a loader."""
    from copy import deepcopy
    for name in ("only_four_claim_fields", "wrong_executable_hash",
                 "wrong_executable_size", "wrong_entry_offset",
                 "missing_sealed_mapping", "empty_executable_ranges"):
        observed = deepcopy(original)
        if name == "only_four_claim_fields":
            observed = {key: observed[key] for key in (
                "image_binding", "exact_sealed_file_bytes_observed",
                "exact_live_executable_bytes_observed", "serialized_evidence_is_authority")}
        elif name == "wrong_executable_hash":
            observed["loaded_executable_sha256"] = "0" * 64
        elif name == "wrong_executable_size":
            observed["loaded_executable_bytes"] += 1
        elif name == "wrong_entry_offset":
            observed["entry_file_offset"] += 1
        elif name == "missing_sealed_mapping":
            del observed["loaded_mapping"]
        else:
            observed["executable_ranges"] = []
        yield name, observed


@unittest.skipUnless(AVAILABLE, "qualified Linux x86-64, ld and pinned Z3 are required")
class SafeCoreLoadedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory(prefix="hia-safe-loaded-")
        cls.addClassCleanup(cls.temporary.cleanup)
        cls.root = Path(cls.temporary.name)
        cls.core = verify_program(arithmetic("int.add.wrap", "u32"))
        cls.image = emit_program_machine(cls.core)
        cls.path = cls.root / "add.so"
        compile_program_machine(cls.image, program=cls.core, output=cls.path, linker="ld")
        cls.data = cls.path.read_bytes()
        cls.validation = validate_safe_core_artifact(cls.core, cls.image.object_bytes, cls.data)

    @contextmanager
    def load(self):
        original, _, descriptor = _pin_native_artifact(self.path)
        self.assertEqual(original, self.data)
        library = None
        try:
            library = ctypes.CDLL("/proc/self/fd/" + str(descriptor), mode=os.RTLD_LOCAL | os.RTLD_NOW)
            function = library.calculate
            function.argtypes, function.restype = [ctypes.c_uint32, ctypes.c_uint32], ctypes.c_uint32
            yield descriptor, function
        finally:
            try:
                if library is not None:
                    _ctypes.dlclose(library._handle)
            finally:
                os.close(descriptor)

    def bind(self, descriptor, function, data=None):
        return bind_loaded_safe_core_artifact(self.image.object_bytes,
            self.data if data is None else data, "calculate", descriptor, function)

    def test_same_smt_checked_elf_entry_and_actual_executable_bytes_are_observed(self):
        with self.load() as (descriptor, function):
            report = self.bind(descriptor, function)
            self.assertEqual(report["image_binding"], self.validation["image_binding"])
            self.assertTrue(report["exact_live_executable_bytes_observed"])
            self.assertFalse(report["semantic_validation_performed"])
            self.assertFalse(report["native_function_invoked"])
            self.assertFalse(report["serialized_evidence_is_authority"])
            self.assertEqual(report["loaded_mapping"]["inode"], os.fstat(descriptor).st_ino)
            for left, right in ((0, 0), (7, 2), (0xffffffff, 1), (0x80000000, 0xffffffff)):
                self.assertEqual(function(left, right), (left + right) & 0xffffffff)

    def test_retained_observation_rebinds_every_executable_and_file_field(self):
        from copy import deepcopy
        from hepta.hia_safe_core import SCALAR_CALL_LAYOUT
        from hepta.hia_safe_core_loaded import check_loaded_safe_core_observation
        with self.load() as (descriptor, function):
            original = self.bind(descriptor, function)
        # Consumption happens after the real mapping has closed. It checks a
        # historical record and cannot pretend to observe or invoke that image.
        def consume(observed, **options):
            return check_loaded_safe_core_observation(
                observed, self.image.object_bytes, self.data, "calculate", **options)
        with patch("hepta.hia_safe_core_loaded.verify_loaded_symbols",
                   side_effect=AssertionError("retained receipt observed a current mapping")):
            self.assertTrue(consume(original))
            for name, observed in incomplete_loaded_observations(original):
                with self.subTest(corruption=name), self.assertRaises(SafeCoreLoadedRejected):
                    consume(observed)
            mutations = (
                (("schema",), "unissued"),
                (("semantic_validation_performed",), True),
                (("native_function_invoked",), True),
                (("whole_language_soundness_proved",), True),
                (("serialized_evidence_is_authority",), True),
                (("exact_live_executable_bytes_observed",), 1),
                (("loaded_executable_bytes",), float(original["loaded_executable_bytes"])),
                (("entry_file_offset",), float(original["entry_file_offset"])),
                (("image_binding", "entry_offset"), float(original["image_binding"]["entry_offset"])),
                (("loaded_mapping", "schema"), "unissued"),
                (("loaded_mapping", "file_bytes"), float(len(self.data))),
                (("loaded_mapping", "device_major"), False),
                (("loaded_mapping", "device_minor"), -1),
                (("loaded_mapping", "inode"), True),
                (("loaded_mapping", "inode"), 1 << 64),
                (("loaded_mapping", "seals"), original["loaded_mapping"]["seals"] & ~1),
                (("loaded_mapping", "seals"), (1 << 64) + 15),
                (("loaded_mapping", "serialized_evidence_is_authority"), True),
                (("loaded_mapping", "symbols", "calculate", "file_offset"),
                    float(original["entry_file_offset"])),
                (("loaded_mapping", "symbols", "calculate", "permissions"), "rwxp"),
            )
            for path, value in mutations:
                observed = deepcopy(original)
                cursor = observed
                for key in path[:-1]:
                    cursor = cursor[key]
                cursor[path[-1]] = value
                with self.subTest(path=path, value=value), self.assertRaises(SafeCoreLoadedRejected):
                    consume(observed)
            for path in ((), ("image_binding",), ("loaded_mapping",),
                         ("loaded_mapping", "symbols", "calculate")):
                observed = deepcopy(original)
                cursor = observed
                for key in path:
                    cursor = cursor[key]
                cursor["unissued"] = True
                with self.subTest(extra=path), self.assertRaises(SafeCoreLoadedRejected):
                    consume(observed)
            for options in ({"artifact_layout": "unissued"},
                            {"scalar_call_functions": 2},
                            {"artifact_layout": SCALAR_CALL_LAYOUT,
                             "scalar_call_functions": True}):
                with self.subTest(options=options), self.assertRaises(SafeCoreLoadedRejected):
                    consume(original, **options)

    def test_retained_ranges_require_typed_ordered_complete_file_coverage(self):
        from copy import deepcopy
        from hepta.hia_safe_core_loaded import check_loaded_safe_core_observation
        with self.load() as (descriptor, function):
            original = self.bind(descriptor, function)
        start = original["executable_ranges"][0]["file_offset"]
        size = original["loaded_executable_bytes"]
        self.assertGreater(size, 2)
        # Metadata-only partition controls; the real original above remains
        # unchanged. Two adjacent ranges describe the same complete byte span.
        split = deepcopy(original)
        split["executable_ranges"] = [
            {"start_offset": 0, "bytes": 1, "file_offset": start, "permissions": "r-xp"},
            {"start_offset": 1, "bytes": size - 1, "file_offset": start + 1, "permissions": "r-xp"}]
        def consume(observed):
            return check_loaded_safe_core_observation(
                observed, self.image.object_bytes, self.data, "calculate")
        self.assertTrue(consume(split))
        variants = []
        observed = deepcopy(split)
        observed["executable_ranges"].reverse()
        variants.append(("reordered", observed))
        observed = deepcopy(split)
        observed["executable_ranges"].pop()
        variants.append(("missing_tail", observed))
        for key, value in (("start_offset", 0), ("start_offset", 2),
                           ("file_offset", start), ("bytes", size),
                           ("bytes", 0), ("bytes", True),
                           ("bytes", float(size - 1)), ("permissions", "rwxp")):
            observed = deepcopy(split)
            observed["executable_ranges"][1][key] = value
            variants.append((key + ":" + str(value), observed))
        observed = deepcopy(split)
        observed["executable_ranges"][0]["start_offset"] = False
        variants.append(("bool_zero", observed))
        observed = deepcopy(split)
        observed["executable_ranges"][0]["extra"] = True
        variants.append(("extra_range_field", observed))
        for name, observed in variants:
            with self.subTest(corruption=name), self.assertRaises(SafeCoreLoadedRejected):
                consume(observed)

    def test_different_entry_within_same_sealed_rx_file_is_rejected(self):
        with self.load() as (descriptor, function):
            address = ctypes.cast(function, ctypes.c_void_p).value
            body = ctypes.CFUNCTYPE(ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32)(
                address - self.validation["image_binding"]["entry_offset"])
            # File identity alone really accepts this other entry; never call it.
            verify_loaded_symbols(descriptor, {"calculate": body})
            with self.assertRaisesRegex(SafeCoreLoadedRejected, "entry offset"):
                self.bind(descriptor, body)
            self.assertEqual(function(7, 2), 9)

    def test_private_cow_modification_cannot_hide_behind_unchanged_sealed_file(self):
        with self.load() as (descriptor, function):
            address = ctypes.cast(function, ctypes.c_void_p).value
            page_size = os.sysconf("SC_PAGE_SIZE")
            page = address // page_size * page_size
            original = ctypes.string_at(address, 1)
            changed = bytes([original[0] ^ 1])
            libc = ctypes.CDLL(None, use_errno=True)
            protect = libc.mprotect
            protect.argtypes, protect.restype = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int], ctypes.c_int
            changed_memory = False
            try:
                self.assertEqual(protect(page, page_size, 3), 0)
                ctypes.memmove(address, changed, 1)
                changed_memory = True
                self.assertEqual(protect(page, page_size, 5), 0)
                self.assertEqual(os.pread(descriptor, len(self.data), 0), self.data)
                verify_loaded_symbols(descriptor, {"calculate": function})
                with self.assertRaisesRegex(SafeCoreLoadedRejected, "actual executable mapping bytes differ"):
                    self.bind(descriptor, function)
            finally:
                if changed_memory:
                    self.assertEqual(protect(page, page_size, 3), 0)
                    ctypes.memmove(address, original, 1)
                self.assertEqual(protect(page, page_size, 5), 0)
            self.assertTrue(self.bind(descriptor, function)["exact_live_executable_bytes_observed"])
            self.assertEqual(function(7, 2), 9)

    def test_another_sealed_file_and_unsealed_descriptor_are_refused(self):
        with self.load() as (descriptor, function):
            _, _, other = _pin_native_artifact(self.path)
            try:
                with self.assertRaises(SafeCoreLoadedRejected):
                    self.bind(other, function)
                self.assertGreater(os.fstat(other).st_size, 0)
            finally:
                os.close(other)
            with self.path.open("rb") as ordinary:
                with self.assertRaises(SafeCoreLoadedRejected):
                    self.bind(ordinary.fileno(), function)
            self.assertEqual(function(1, 2), 3)

    def test_missing_kernel_memory_evidence_refuses_without_consuming_caller_fd(self):
        with self.load() as (descriptor, function):
            original_open = os.open
            def unavailable(path, *args, **kwargs):
                if path == "/proc/self/mem":
                    raise PermissionError("controlled unavailable live memory evidence")
                return original_open(path, *args, **kwargs)
            with patch("hepta.hia_safe_core_loaded.os.open", side_effect=unavailable):
                with self.assertRaises(SafeCoreLoadedRejected):
                    self.bind(descriptor, function)
            self.assertEqual(os.pread(descriptor, len(self.data), 0), self.data)
            self.assertEqual(function(1, 2), 3)


if __name__ == "__main__":
    unittest.main()
