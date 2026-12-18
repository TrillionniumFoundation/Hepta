"""Fresh supplied-byte proofs and actual sealed HIA-source shared images.

These fixed fixtures carry their original production provenance. Loading them
does not qualify a different compiler checkout or a Runtime/MCP installation.
No altered machine image or mismatched entry is ever executed.
"""
from contextlib import contextmanager
import copy
import ctypes
import _ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from hepta.elf_shared_abi import ELFSharedABIRejected
from hepta.hia_native_differential import _pin_native_artifact
from hepta.hia_program import execute_program, verify_program
from hepta.hia_safe_core import (ARTIFACT_OBLIGATIONS, HIA_SOURCE_SCALAR_CALL_LAYOUT,
    SafeCoreRejected, validate_safe_core_artifact)
from hepta.hia_safe_core_elf import SafeCoreELFRejected
from hepta.hia_safe_core_loaded import (SafeCoreLoadedRejected, bind_loaded_safe_core_artifact,
    validate_loaded_hia_source_scalar_call_artifact, validate_loaded_scalar_call_artifact)


ROOT = Path(__file__).resolve().parents[1]


class HiaSourceLoadedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture = json.loads((ROOT / "tests/fixtures/hia_source_scalar_call_artifacts.json").read_bytes())
        cls.rows = {row["case"]: row for row in fixture["cases"]}
        cls.static = fixture["static_cases_0e494f6e"]
        temporary = tempfile.TemporaryDirectory(prefix="hia-source-loaded-controls-")
        cls.addClassCleanup(temporary.cleanup)
        cls.directory = Path(temporary.name)
        cls.checked = {}
        for name, row in cls.rows.items():
            raw = bytes.fromhex(row["object_hex"]), bytes.fromhex(row["final_image_hex"])
            assert sha256(raw[0]).hexdigest() == row["object_sha256"]
            assert sha256(raw[1]).hexdigest() == row["final_sha256"]
            report = validate_safe_core_artifact(row["core"], *raw, profile_version=2,
                artifact_layout=HIA_SOURCE_SCALAR_CALL_LAYOUT)
            assert [(x["name"], x["result"]) for x in report["obligations"]] == list(ARTIFACT_OBLIGATIONS)
            cls.checked[name] = report
            (cls.directory / (name + ".so")).write_bytes(raw[1])

    def inputs(self, name="repeated"):
        row = self.rows[name]
        return copy.deepcopy(row["core"]), bytes.fromhex(row["object_hex"]), bytes.fromhex(row["final_image_hex"])

    @contextmanager
    def load(self, name="repeated"):
        original, _, descriptor = _pin_native_artifact(self.directory / (name + ".so"))
        self.assertEqual(original, bytes.fromhex(self.rows[name]["final_image_hex"]))
        library = None
        try:
            library = ctypes.CDLL("/proc/self/fd/" + str(descriptor), mode=os.RTLD_LOCAL | os.RTLD_NOW)
            entry = getattr(library, self.rows[name]["core"]["exports"][0])
            entry.argtypes, entry.restype = [ctypes.c_uint64], ctypes.c_uint64
            yield descriptor, entry
        finally:
            try:
                if library is not None:
                    _ctypes.dlclose(library._handle)
            finally:
                os.close(descriptor)

    def bind(self, descriptor, entry, name="repeated", **kwargs):
        core, obj, image = self.inputs(name)
        return bind_loaded_safe_core_artifact(obj, image, core["exports"][0], descriptor, entry,
            artifact_layout=HIA_SOURCE_SCALAR_CALL_LAYOUT,
            scalar_call_functions=len(core["functions"]), **kwargs)

    def test_fresh_model_and_live_whole_image_bind_before_and_after_real_calls(self):
        for name in self.rows:
            core, obj, image = self.inputs(name)
            checked = verify_program(core)
            with self.subTest(case=name), self.load(name) as (descriptor, entry):
                # The proof/observer API cannot secretly load a second image.
                with patch("ctypes.CDLL", side_effect=AssertionError("validator loaded an image")):
                    first = validate_loaded_hia_source_scalar_call_artifact(core, obj, image, descriptor, entry)
                self.assertEqual(first["semantic_validation"]["image_binding"], self.checked[name]["image_binding"])
                self.assertEqual(first["loaded_binding"]["image_binding"], self.checked[name]["image_binding"])
                self.assertFalse(first["loaded_binding"]["native_function_invoked"])
                self.assertFalse(first["claims"]["serialized_receipt_authorizes_execution"])
                for value in (0, 1, 255, 256, (1 << 64) - 1):
                    expected = execute_program(checked, core["exports"][0], [value & 255])["values"][0]
                    self.assertEqual(entry(value), expected)
                second = validate_loaded_hia_source_scalar_call_artifact(core, obj, image, descriptor, entry)
                self.assertEqual(first["loaded_binding"], second["loaded_binding"])
                self.assertEqual(first["loaded_checker_source_identity"], second["loaded_checker_source_identity"])

    def test_original_loaded_entry_does_not_implicitly_admit_the_new_layout(self):
        core, obj, image = self.inputs()
        with patch("hepta.hia_safe_core_loaded.bind_loaded_safe_core_artifact",
                   side_effect=AssertionError("live binding reached")) as bind:
            with self.assertRaises((SafeCoreRejected, SafeCoreELFRejected)):
                validate_loaded_scalar_call_artifact(core, obj, image, -1, None)
            bind.assert_not_called()

    def test_valid_different_core_is_refuted_before_observing_live_memory(self):
        core, obj, image = self.inputs()
        constants = [op for function in core["functions"] for block in function["blocks"]
                     for op in block["ops"] if op["op"] == "const"]
        self.assertTrue(constants)
        constants[0]["attrs"]["value"] = (constants[0]["attrs"]["value"] + 1) & 255
        verify_program(core)
        with patch("hepta.hia_safe_core_loaded.bind_loaded_safe_core_artifact",
                   side_effect=AssertionError("live binding reached")) as bind:
            with self.assertRaises(SafeCoreRejected) as caught:
                validate_loaded_hia_source_scalar_call_artifact(core, obj, image, -1, None)
            self.assertIsNotNone(caught.exception.validation)
            self.assertFalse(caught.exception.validation["ok"])
            bind.assert_not_called()

    def test_exact_object_and_final_pair_and_explicit_count_are_required(self):
        core, obj, _ = self.inputs()
        _, _, other_image = self.inputs("depth4")
        with patch("hepta.hia_safe_core_loaded.os.dup", side_effect=AssertionError("descriptor observed")) as duplicate:
            with self.assertRaises((SafeCoreELFRejected, ELFSharedABIRejected)):
                bind_loaded_safe_core_artifact(obj, other_image, core["exports"][0], 0, None,
                    artifact_layout=HIA_SOURCE_SCALAR_CALL_LAYOUT, scalar_call_functions=2)
            for count in (None, True, 1, 5):
                with self.subTest(count=count), self.assertRaises(SafeCoreLoadedRejected):
                    bind_loaded_safe_core_artifact(obj, other_image, core["exports"][0], 0, None,
                        artifact_layout=HIA_SOURCE_SCALAR_CALL_LAYOUT, scalar_call_functions=count)
            duplicate.assert_not_called()

    def test_static_et_exec_is_never_a_shared_callable_image(self):
        with patch("hepta.hia_safe_core_loaded.os.dup", side_effect=AssertionError("descriptor observed")) as duplicate:
            for row in self.static:
                with self.subTest(case=row["case"]), self.assertRaises((SafeCoreELFRejected, ELFSharedABIRejected)):
                    bind_loaded_safe_core_artifact(bytes.fromhex(row["object_hex"]),
                        bytes.fromhex(row["final_image_hex"]), row["core"]["exports"][0], 0, None,
                        artifact_layout=HIA_SOURCE_SCALAR_CALL_LAYOUT,
                        scalar_call_functions=len(row["core"]["functions"]))
            duplicate.assert_not_called()

    def test_other_entry_inside_same_file_is_refused_without_invocation(self):
        with self.load() as (descriptor, entry):
            address = ctypes.cast(entry, ctypes.c_void_p).value
            other = ctypes.CFUNCTYPE(ctypes.c_uint64, ctypes.c_uint64)(address + 1)
            with self.assertRaisesRegex(SafeCoreLoadedRejected, "entry offset"):
                self.bind(descriptor, other)
            self.assertTrue(self.bind(descriptor, entry)["exact_live_executable_bytes_observed"])

    def test_other_sealed_and_unsealed_descriptors_preserve_caller_custody(self):
        with self.load() as (descriptor, entry):
            _, _, other = _pin_native_artifact(self.directory / "repeated.so")
            try:
                with self.assertRaises(SafeCoreLoadedRejected):
                    self.bind(other, entry)
                self.assertGreater(os.fstat(other).st_size, 0)
            finally:
                os.close(other)
            with (self.directory / "repeated.so").open("rb") as unsealed:
                with self.assertRaises(SafeCoreLoadedRejected):
                    self.bind(unsealed.fileno(), entry)
            self.assertGreater(os.fstat(descriptor).st_size, 0)

    def test_unavailable_memory_evidence_refuses_and_keeps_caller_descriptor(self):
        with self.load() as (descriptor, entry):
            original = os.open
            def refuse_memory(path, *args, **kwargs):
                if path == "/proc/self/mem":
                    raise PermissionError("controlled unavailable current-process evidence")
                return original(path, *args, **kwargs)
            with patch("hepta.hia_safe_core_loaded.os.open", side_effect=refuse_memory):
                with self.assertRaises(SafeCoreLoadedRejected):
                    self.bind(descriptor, entry)
            self.assertEqual(os.pread(descriptor, len(bytes.fromhex(self.rows["repeated"]["final_image_hex"])), 0),
                             bytes.fromhex(self.rows["repeated"]["final_image_hex"]))


if __name__ == "__main__":
    unittest.main()
