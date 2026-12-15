"""Compatibility controls for explicit main/native-input and leaf build APIs.

These tests create host-produced A64 object bytes; they never execute them.
The native leaf execution matrix stays in its existing matching-cold fixtures.
"""
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_program import verify_program, _VERIFIED_ADMISSION
from hepta import hia_program_aarch64_direct as a64
from hepta.object_symbols import inspect_object_symbols
from tools import build_hia_scalar_leaf_native as leaf

ROOT = Path(__file__).resolve().parents[1]
SCALAR = ROOT / "examples/hia_safe_core/scalar_add.core.hepta"


class AArch64SeparatedInputProfilesTests(unittest.TestCase):
    def test_main_rejects_helpers_before_either_admission_route(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "unused.o"
            with patch.dict(os.environ, {"HEPTA_HIA_CORE_ADMISSION_MANIFEST": "selected"}):
                with patch("hepta.hia_program.verify_program",
                           side_effect=AssertionError("Core admission ran")) as verify:
                    with patch.object(a64, "emit_program_aarch64_direct_with_native_inputs",
                                      side_effect=AssertionError("explicit route was selected")) as explicit:
                        with self.assertRaisesRegex(a64.HIAProgramAArch64DirectRejected,
                                                    "does not accept native helper selections"):
                            a64.build_program_aarch64_direct(SCALAR.read_bytes(), target)
                        verify.assert_not_called()
                        explicit.assert_not_called()
            self.assertEqual(list(Path(directory).iterdir()), [])

    def test_v9_is_only_in_the_named_input_profile(self):
        from tools.hia_word_memory_cases import owned_program
        checked = verify_program(owned_program())
        with self.assertRaisesRegex(a64.HIAProgramAArch64DirectRejected, "Core schema"):
            a64.emit_program_aarch64_direct(checked)
        result = a64.emit_program_aarch64_direct_with_native_inputs(checked)
        self.assertIs(type(result), a64.HIAProgramAArch64NativeInputMachine)
        self.assertEqual(result.profile, a64.NATIVE_INPUT_PROFILE)
        self.assertNotEqual(result.profile, a64.PROFILE)
        self.assertEqual(inspect_object_symbols(result.object_bytes, "ELF64", 183)["defined"],
                         frozenset(result.exports))
        identity = json.loads(result.input_execution_bytes)
        self.assertIn("selectors", identity)
        self.assertIn("native_helpers", identity)
        self.assertEqual(identity["native_helper_semantics"],
                         "operator-selected trusted code; actual mappings identified, not independently refined")

    def test_same_core_bytes_do_not_make_profile_images_interchangeable(self):
        checked = verify_program(json.loads(SCALAR.read_text()))
        main = a64.emit_program_aarch64_direct(checked)
        explicit = a64.emit_program_aarch64_direct_with_native_inputs(checked)
        self.assertEqual(main.object_bytes, explicit.object_bytes)
        self.assertEqual(main.text_bytes, explicit.text_bytes)
        self.assertTrue(main.source_identity)
        self.assertEqual(main.source_identity_scope, "main-declared-source-bytes.v1")
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "unused.o"
            for publisher, other in (
                    (a64.compile_program_aarch64_direct, explicit),
                    (a64.compile_program_aarch64_direct_with_native_inputs, main)):
                with self.subTest(publisher=publisher.__name__):
                    with self.assertRaisesRegex(a64.HIAProgramAArch64DirectRejected,
                                                "exact AArch64 machine image"):
                        publisher(other, program=checked, output=target)
            self.assertEqual(list(Path(directory).iterdir()), [])

    def test_borrowed_byte_routes_keep_distinct_profiles_and_publications(self):
        for example, name in (("read_byte", "read_byte"), ("guarded_update", "update_byte")):
            with self.subTest(example=example), tempfile.TemporaryDirectory() as directory:
                checked = verify_program((ROOT / "examples/hia_safe_core" /
                                          (example + ".core.hepta")).read_bytes())
                exports = ((name, 64),)
                main = a64.emit_program_aarch64_direct(checked, foreign_buffer_exports=exports)
                explicit = a64.emit_program_aarch64_direct_with_native_inputs(
                    checked, foreign_buffer_exports=exports)
                self.assertEqual(main.object_bytes, explicit.object_bytes)
                self.assertNotEqual(main.profile, explicit.profile)
                self.assertEqual(main.source_identity_scope, "main-declared-source-bytes.v1")
                self.assertIn("native_helpers", json.loads(explicit.input_execution_bytes))
                routes = (
                    (a64.compile_program_aarch64_direct, main, "main",
                     "hepta.hia.program.direct-linux-aarch64-borrowed-bytes-main-reference.v1"),
                    (a64.compile_program_aarch64_direct_with_native_inputs, explicit, "explicit",
                     "hepta.hia.program.direct-linux-aarch64-borrowed-bytes-reference.v1"),
                )
                for publisher, image, route, expected_profile in routes:
                    target = Path(directory) / (route + ".o")
                    receipt = publisher(image, program=checked, output=target)
                    self.assertEqual(receipt["profile"], expected_profile)
                    self.assertEqual(receipt["foreign_buffer_exports"], [[name, 64]])
                    self.assertEqual(target.read_bytes(), image.object_bytes)
                    self.assertFalse(receipt["claims"]["native_execution_qualified"])
                    self.assertFalse(receipt["claims"]["backend_refinement_proved"])

    def test_explicit_publication_identifies_input_profile_and_keeps_execution_false(self):
        checked = verify_program(json.loads(SCALAR.read_text()))
        image = a64.emit_program_aarch64_direct_with_native_inputs(checked)
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "explicit.o"
            report = a64.compile_program_aarch64_direct_with_native_inputs(
                image, program=checked, output=target)
            self.assertEqual(target.read_bytes(), image.object_bytes)
            self.assertEqual(report["input_profile"], a64.NATIVE_INPUT_PROFILE)
            self.assertEqual(report["input_execution"], json.loads(image.input_execution_bytes))
            self.assertNotIn("source_identity", report)
            for key in ("self_hosted", "native_execution_qualified", "backend_refinement_proved",
                        "whole_language_soundness_proved", "final_loaded_image_validated"):
                self.assertIs(report["claims"][key], False)

    def test_named_route_keeps_foreign_admission_and_target_refusals(self):
        checked = verify_program(json.loads(SCALAR.read_text()))
        token = _VERIFIED_ADMISSION.set(lambda *_a, **_k: checked)
        try:
            with self.assertRaisesRegex(a64.HIAProgramAArch64DirectRejected,
                                        "caller-owned admission callable"):
                a64.emit_program_aarch64_direct_with_native_inputs(checked)
        finally:
            _VERIFIED_ADMISSION.reset(token)
        with self.assertRaisesRegex(a64.HIAProgramAArch64DirectRejected, "machine plans"):
            a64.emit_program_aarch64_direct_with_native_inputs(checked, machine_plan={})
        with self.assertRaisesRegex(a64.HIAProgramAArch64DirectRejected, "Linux AArch64"):
            a64.emit_program_aarch64_direct_with_native_inputs(
                checked, target="aarch64-linux-android")


class LeafSeparatedBuildProfilesTests(unittest.TestCase):
    def test_omitted_kind_does_not_select_component_or_create_output_on_cold_refusal(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            compiler, cold, output = root / "compiler", root / "cold", root / "output"
            compiler.write_bytes(b"not a compiler")
            cold.write_bytes(b"{}")
            with patch.object(leaf, "admit_cold_build", side_effect=ValueError("cold-refused")):
                with patch.object(leaf, "build_component",
                                  side_effect=AssertionError("component selected")) as component:
                    with self.assertRaisesRegex(ValueError, "cold-refused"):
                        leaf.build(output, compiler, cold)
                    component.assert_not_called()
            self.assertFalse(output.exists())

    def test_component_kind_is_explicit_and_unsupported_kind_refuses_before_io(self):
        output, compiler, cold = Path("/unused/output"), Path("/unused/compiler"), Path("/unused/cold")
        for kind in ("producer", "shared"):
            with self.subTest(kind=kind), patch.object(leaf, "build_component",
                    return_value=Path(kind + "-component-build.json")) as component:
                self.assertEqual(leaf.build(output, compiler, cold, kind=kind),
                                 Path(kind + "-component-build.json"))
                component.assert_called_once_with(output, compiler, cold, kind=kind)
        with self.assertRaisesRegex(ValueError, "one explicit native leaf component"):
            leaf.build(output, compiler, cold, kind="operator-or-component")

    def test_component_receipt_cannot_select_the_operator_producer(self):
        from hepta.hia_scalar_leaf_native import _Selection
        value = {"schema": "hepta.hia.native-leaf-component-build.v1",
                 "component": "producer", "status": "BUILT_FROM_MATCHING_COLD_COMPILER"}
        raw = (json.dumps(value, sort_keys=True) + "\n").encode()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "producer-component-build.json"
            path.write_bytes(raw)
            with self.assertRaisesRegex(ValueError, "missing or unknown fields"):
                _Selection(path, sha256(raw).hexdigest())

    def test_component_delivery_keeps_exact_header_and_default_legacy_check(self):
        for module in ("scalar_leaf_native", "scalar_leaf_shared"):
            source = ("hia-asm.v1 hepta.hia.program.v8 " + module + "\nbody\n").encode()
            self.assertEqual(leaf.component_executable_source(source, module),
                             b"hia-asm.v1 hepta.hia.program.v8 selfhost_exec\nbody\n")
            for bad in (b"prefix " + source, source.replace(b"program.v8", b"program.v9", 1),
                        source.split(b"\n", 1)[0]):
                with self.assertRaisesRegex(ValueError, "unexpected delivery header"):
                    leaf.component_executable_source(bad, module)
        repeated = (b"hia-asm.v1 hepta.hia.program.v8 scalar_leaf_native\n"
                    b"v8 scalar_leaf_native\n")
        with self.assertRaisesRegex(ValueError, "unexpected delivery header"):
            leaf.executable_source(repeated)


class ScalarModuleSupportBoundaryTests(unittest.TestCase):
    def test_module_support_does_not_reenter_recursive_compiler_source_author(self):
        from tools import generate_hia_scalar_module_object as module
        with patch.object(module.base, "source_program",
                          side_effect=AssertionError("recursive source author entered")):
            first = module.source_program()
            self.assertEqual(first, module.source_program())
        self.assertIn("def check_calls(", first)
        self.assertIn("def function_start(", first)
        self.assertEqual(module.PROFILE, "hia.scalar-module-slots.v1-linux-x86_64")
        self.assertEqual(module.NAMESPACE_PREFIX, b".hia_slots_v1_effect0.")
        self.assertEqual(module.CONSTANTS["MAX_CORE_NODES"], 262144)
        self.assertEqual(module.CONSTANTS["MAX_INSTRUCTIONS"], 8192)
        self.assertEqual(module.CONSTANTS["MAX_RELOCATIONS"], 12000)


if __name__ == "__main__":
    unittest.main()
