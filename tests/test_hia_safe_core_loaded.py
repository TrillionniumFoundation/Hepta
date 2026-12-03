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
