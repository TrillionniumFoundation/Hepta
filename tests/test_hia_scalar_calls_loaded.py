"""Fresh original scalar-call checks connected to benign actual loaded images."""
from __future__ import annotations

from contextlib import contextmanager
import copy
import ctypes
import _ctypes
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import platform
import shutil
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_program import verify_program
from hepta.hia_program_native import compile_program_machine, emit_program_machine
from hepta.hia_safe_core import (ARTIFACT_OBLIGATIONS, SCALAR_CALL_LAYOUT, SafeCoreRejected,
                                 validate_safe_core_artifact)
from hepta.hia_safe_core_elf import _ELF, SafeCoreELFRejected
from hepta.hia_safe_core_leaf_elf import LEAF_LAYOUT
from hepta.hia_safe_core_selfhost_elf import SELFHOST_SCALAR_LAYOUT
from hepta.hia_safe_core_loaded import (
    SafeCoreLoadedRejected, bind_loaded_safe_core_artifact, validate_loaded_scalar_call_artifact,
)
from hepta.hia_native_differential import _pin_native_artifact
from tools.qualify_hia_scalar_calls_loaded import (
    CASES, SOURCE_FILES, checked_checkout_identity, _observe, reference_admission, qualify,
)

ROOT = Path(__file__).resolve().parents[1]
AVAILABLE = (platform.system() == "Linux" and platform.machine().lower() in {"x86_64", "amd64"}
             and shutil.which("ld") is not None and importlib.util.find_spec("z3") is not None)


class ScalarCallLoadedSourceTests(unittest.TestCase):
    def test_exact_source_qualification_refuses_selected_native_admission(self):
        self.assertFalse(reference_admission()["native_manifest_selected"])
        with patch.dict(os.environ, {"HEPTA_HIA_CORE_ADMISSION_MANIFEST": "not-opened-control"}), \
                self.assertRaisesRegex(ValueError, "separate qualification"):
            reference_admission()
        with patch("hepta.hia_native_helpers._SCOPE_OWNER", object()), \
                self.assertRaisesRegex(ValueError, "separate qualification"):
            reference_admission()

    @unittest.skipUnless(AVAILABLE, "loaded-byte host prerequisites are required")
    def test_qualification_never_falls_back_from_partial_or_wrong_encoder_pins(self):
        with tempfile.TemporaryDirectory() as temp, \
                patch("tools.qualify_hia_scalar_calls_loaded.checkout_identity", return_value={}), \
                patch("tools.qualify_hia_scalar_calls_loaded.emit_program_machine",
                      side_effect=AssertionError("unadmitted encoder reached emission")):
            path = Path(temp) / "manifest.json"
            path.write_bytes(b"{}")
            for number, (manifest, pin, message) in enumerate((
                    (str(path), None, "supplied together"), (None, "0" * 64, "supplied together"),
                    (str(path), "0" * 64, "manifest identity mismatch"))):
                with self.subTest(number=number):
                    report = qualify(Path(temp) / str(number), "1" * 40,
                                     encoding_manifest=manifest, encoding_manifest_sha256=pin)
                    self.assertFalse(report["ok"])
                    self.assertEqual(report["cases"], [])
                    self.assertIn(message, report["error"]["message"])

    def test_new_execution_sources_must_be_actual_members_of_the_exact_commit(self):
        files = {name: sha256((ROOT / name).read_bytes()).hexdigest() for name in SOURCE_FILES}
        state = {"head": "1" * 40, "tree": "2" * 40, "status": "", "files": files}
        identified = checked_checkout_identity(state, "1" * 40)
        self.assertEqual(identified["execution_sources"], files)
        for name in ("tools/qualify_hia_scalar_calls_loaded.py",
                     "hepta/hia_safe_core_loaded.py",
                     "examples/hia_safe_core/scalar_calls_depth4.core.hepta"):
            missing = copy.deepcopy(state)
            del missing["files"][name]
            with self.subTest(missing=name), self.assertRaisesRegex(ValueError, "absent"):
                checked_checkout_identity(missing, "1" * 40)
        with self.assertRaisesRegex(ValueError, "exact clean"):
            checked_checkout_identity(state, "3" * 40)
        modified = copy.deepcopy(state)
        modified["files"]["hepta/hia_safe_core_loaded.py"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "differs from the raw commit"):
            checked_checkout_identity(modified, "1" * 40)


@unittest.skipUnless(AVAILABLE, "qualified Linux x86-64, ld and pinned Z3 are required")
class ScalarCallLoadedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temporary = tempfile.TemporaryDirectory(prefix="hia-scalar-calls-loaded-")
        cls.addClassCleanup(temporary.cleanup)
        cls.root, cls.cases = Path(temporary.name), {}
        for name, export, typ in CASES:
            raw = (ROOT / ("examples/hia_safe_core/" + name + ".core.hepta")).read_bytes()
            checked = verify_program(raw)
            image = emit_program_machine(checked)
            path = cls.root / (name + ".so")
            compile_program_machine(image, program=checked, output=path, linker="ld")
            final = path.read_bytes()
            # Only ordinary independently validated benign images are loaded.
            validation = validate_safe_core_artifact(
                raw, image.object_bytes, final, profile_version=2, artifact_layout=SCALAR_CALL_LAYOUT)
            cls.cases[name] = {
                "raw": raw, "checked": checked, "object": image.object_bytes,
                "path": path, "final": final, "validation": validation,
                "export": export, "type": typ,
            }

    @contextmanager
    def load(self, name="scalar_calls_repeated"):
        case = self.cases[name]
        pinned, _, descriptor = _pin_native_artifact(case["path"])
        self.assertEqual(pinned, case["final"])
        library = None
        try:
            library = ctypes.CDLL("/proc/self/fd/" + str(descriptor), mode=os.RTLD_LOCAL | os.RTLD_NOW)
            entry = getattr(library, case["export"])
            typ = ctypes.c_uint32 if case["type"] == "u32" else ctypes.c_uint8
            entry.argtypes, entry.restype = [typ], typ
            yield case, descriptor, entry
        finally:
            try:
                if library is not None:
                    _ctypes.dlclose(library._handle)
            finally:
                os.close(descriptor)

    def bind(self, case, descriptor, entry, *, count=None, **kwargs):
        return bind_loaded_safe_core_artifact(
            case["object"], case["final"], case["export"], descriptor, entry,
            artifact_layout=SCALAR_CALL_LAYOUT,
            scalar_call_functions=(len(case["checked"].as_dict()["functions"]) if count is None else count),
            **kwargs)

    def validate(self, case, descriptor, entry, **kwargs):
        return validate_loaded_scalar_call_artifact(
            case["raw"], case["object"], case["final"], descriptor, entry, **kwargs)

    def test_fresh_models_bind_both_real_call_shapes_before_and_after_normal_execution(self):
        for name, _, _ in CASES:
            with self.subTest(case=name), self.load(name) as (case, descriptor, entry):
                with patch("hepta.hia_program_native.emit_program_machine",
                           side_effect=AssertionError("independent checker invoked producer")), \
                        patch("hepta.hia_program_native.compile_program_machine",
                              side_effect=AssertionError("independent checker invoked linker")):
                    before = self.validate(case, descriptor, entry)
                    observation = _observe(name, entry)
                    self.assertEqual(observation["native_calls"], 7 if case["type"] == "u32" else 256)
                    self.assertEqual(observation["caller_abi"]["resolved_entry_address"],
                                     ctypes.cast(entry, ctypes.c_void_p).value)
                    after = self.validate(case, descriptor, entry)
                self.assertEqual(before["status"], "model_checked_and_live_bytes_observed")
                self.assertEqual(before["subject"], case["validation"]["subject"])
                self.assertEqual(before["loaded_binding"], after["loaded_binding"])
                self.assertEqual(before["source_call_profile"]["functions"],
                                 [fn["name"] for fn in case["checked"].as_dict()["functions"]])
                self.assertEqual([(row["name"], row["result"]) for row in
                                  before["semantic_validation"]["obligations"]], list(ARTIFACT_OBLIGATIONS))
                binding = before["loaded_binding"]
                self.assertEqual(binding["image_binding"], before["semantic_validation"]["image_binding"])
                self.assertFalse(binding["semantic_validation_performed"])
                self.assertFalse(before["claims"]["native_function_invoked"])
                self.assertFalse(before["claims"]["resource_recursive_or_loop_calls_proved"])
                self.assertFalse(before["claims"]["whole_language_soundness_proved"])
                segments = [segment for segment in _ELF(case["final"], 3).segments
                            if segment["type"] == 1 and segment["flags"] & 1]
                self.assertEqual(len(segments), 1)
                segment = segments[0]
                executable = case["final"][segment["offset"]:segment["offset"] + segment["filesz"]]
                self.assertEqual(binding["loaded_executable_bytes"], len(executable))
                self.assertEqual(binding["loaded_executable_sha256"], sha256(executable).hexdigest())
                self.assertEqual(sum(item["bytes"] for item in binding["executable_ranges"]), len(executable))
                self.assertEqual({item["permissions"] for item in binding["executable_ranges"]}, {"r-xp"})
                self.assertEqual(binding["loaded_mapping"]["inode"], os.fstat(descriptor).st_ino)

    def test_function_count_is_explicit_exact_bounded_and_cannot_broaden_default_layouts(self):
        with self.load() as (case, descriptor, entry):
            for count in (None, True, False, 1, 5, "2", 2.0):
                with self.subTest(count=count), self.assertRaisesRegex(SafeCoreLoadedRejected, "two-to-four"):
                    bind_loaded_safe_core_artifact(
                        case["object"], case["final"], case["export"], descriptor, entry,
                        artifact_layout=SCALAR_CALL_LAYOUT, scalar_call_functions=count)
            with patch("hepta.hia_safe_core_loaded.verify_loaded_symbols",
                       side_effect=AssertionError("unmatched inventory reached live observer")):
                with self.assertRaises(SafeCoreELFRejected):
                    self.bind(case, descriptor, entry, count=3)
                with self.assertRaises(SafeCoreELFRejected):
                    bind_loaded_safe_core_artifact(
                        case["object"], case["final"], case["export"], descriptor, entry)
            for layout in (None, LEAF_LAYOUT, SELFHOST_SCALAR_LAYOUT):
                with self.subTest(layout=layout), self.assertRaisesRegex(SafeCoreLoadedRejected, "explicit"):
                    bind_loaded_safe_core_artifact(
                        case["object"], case["final"], case["export"], descriptor, entry,
                        artifact_layout=layout, scalar_call_functions=2)
            self.assertEqual(entry(7), 9)

    def test_exact_export_offset_is_required_even_with_the_same_sealed_file(self):
        with self.load() as (case, descriptor, entry):
            address = ctypes.cast(entry, ctypes.c_void_p).value
            internal = ctypes.CFUNCTYPE(ctypes.c_uint32, ctypes.c_uint32)(
                address - case["validation"]["image_binding"]["entry_offset"])
            # This is an address observation only; the non-export is never called.
            with self.assertRaisesRegex(SafeCoreLoadedRejected, "entry offset"):
                self.bind(case, descriptor, internal)
            self.assertEqual(entry(7), 9)
            self.assertEqual(os.pread(descriptor, len(case["final"]), 0), case["final"])

    def test_a_different_sealed_descriptor_cannot_stand_for_the_loaded_image(self):
        with self.load() as (case, descriptor, entry):
            _, _, other = _pin_native_artifact(case["path"])
            try:
                with self.assertRaises(SafeCoreLoadedRejected):
                    self.validate(case, other, entry)
                self.assertEqual(os.pread(other, len(case["final"]), 0), case["final"])
            finally:
                os.close(other)
            self.assertEqual(entry(1), 3)

    def test_original_source_and_other_valid_function_inventory_cannot_mix(self):
        repeated = self.cases["scalar_calls_repeated"]
        source = json.loads(repeated["raw"])
        source["exports"] = ["fn0"]
        source["functions"][0]["name"] = "fn0"
        verify_program(source)
        with self.load("scalar_calls_depth4") as (nested, descriptor, entry), \
                patch("hepta.hia_safe_core_loaded.bind_loaded_safe_core_artifact",
                      side_effect=AssertionError("mismatched source reached live observer")):
            with self.assertRaisesRegex(SafeCoreELFRejected, "closed function inventory"):
                validate_loaded_scalar_call_artifact(
                    source, nested["object"], nested["final"], descriptor, entry)
            self.assertEqual(entry(7), 4)

    def test_missing_kernel_memory_evidence_refuses_and_preserves_caller_descriptors(self):
        with self.load() as (case, descriptor, entry):
            original_open = os.open
            def unavailable(path, *args, **kwargs):
                if path == "/proc/self/mem":
                    raise PermissionError("controlled unavailable current-process observation")
                return original_open(path, *args, **kwargs)
            with patch("hepta.hia_safe_core_loaded.os.open", side_effect=unavailable), \
                    self.assertRaises(SafeCoreLoadedRejected):
                self.bind(case, descriptor, entry)
            self.assertEqual(os.pread(descriptor, len(case["final"]), 0), case["final"])
            self.assertEqual(entry(7), 9)

    def test_retained_readonly_self_memory_descriptor_is_owned_by_the_caller(self):
        with self.load() as (case, descriptor, entry):
            memory = os.open("/proc/self/mem", os.O_RDONLY | os.O_CLOEXEC)
            try:
                result = self.validate(case, descriptor, entry, memory_fd=memory)
                self.assertTrue(result["loaded_binding"]["exact_live_executable_bytes_observed"])
                self.assertGreater(os.fstat(memory).st_ino, 0)
                self.assertEqual(entry(255), 257)
            finally:
                os.close(memory)

    def test_incomplete_or_mismatched_fresh_internal_result_never_reaches_live_observation(self):
        case = self.cases["scalar_calls_repeated"]
        variants = []
        for field, value in (("complete", False), ("profile", "other-profile"), ("checker", None)):
            report = copy.deepcopy(case["validation"])
            report[field] = value
            variants.append(report)
        report = copy.deepcopy(case["validation"])
        report["obligations"].pop()
        variants.append(report)
        report = copy.deepcopy(case["validation"])
        report["subject"]["final_image_sha256"] = "0" * 64
        variants.append(report)
        report = copy.deepcopy(case["validation"])
        report["scalar_call_profile"]["functions"] = ["entry", "different-helper"]
        variants.append(report)
        for index, report in enumerate(variants):
            with self.subTest(control=index), \
                    patch("hepta.hia_safe_core.validate_safe_core_artifact", return_value=report), \
                    patch("hepta.hia_safe_core_loaded.bind_loaded_safe_core_artifact",
                          side_effect=AssertionError("incomplete check reached live observer")), \
                    self.assertRaises(SafeCoreLoadedRejected):
                self.validate(case, 0, None)

    def test_callers_cannot_supply_a_previous_receipt_or_function_inventory_to_the_combined_api(self):
        case = self.cases["scalar_calls_repeated"]
        for extra in ({"validation": case["validation"]}, {"scalar_call_functions": 2}, {"export": "entry"}):
            with self.subTest(argument=next(iter(extra))), self.assertRaises(TypeError):
                self.validate(case, 0, None, **extra)


if __name__ == "__main__":
    unittest.main()
