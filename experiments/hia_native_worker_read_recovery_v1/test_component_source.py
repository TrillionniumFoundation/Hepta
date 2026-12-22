"""Source-only refusal controls for the explicit native component qualifier."""
import ast
import copy
import json
from pathlib import Path
import unittest

from experiments.hia_native_worker_read_recovery_v1 import qualify_components as controls
from experiments.hia_native_worker_read_recovery_v1 import current_author

HERE = Path(__file__).resolve().parent


def admissible_report():
    compiler = {"bytes": 628108,
                "sha256": "b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96"}
    report = {
        "schema": "hepta.hia.current-retained-read-development-build.v1",
        "status": "CURRENT_READ_COMPONENTS_COMPILED",
        "core": {"commit": controls.admission.CORE_COMMIT, "tree": controls.admission.CORE_TREE},
        "complete_core_source_files": 4298, "compiler_scope": "retained-development-B3",
        "fresh_cold_campaign": None, "native_compiler_calls": 5, "business_functional_calls": 0,
        "role_programs": copy.deepcopy(current_author.ROLE_PROGRAMS), "compiler": compiler,
        "programs": {}, **{key: False for key in controls.FALSE_BOUNDARIES},
    }
    for name, pins in controls.PROGRAM_PINS.items():
        receipt = {
            "status": "returned", "abi_status": 0, "source_unchanged": True,
            "forbidden_compiler_modules_loaded": [], "input_bytes": pins["source"]["bytes"],
            "input_sha256": pins["source"]["sha256"], "source_sha256": pins["source"]["sha256"],
            "produced_bytes": pins["image"]["bytes"], "produced_sha256": pins["image"]["sha256"],
            "artifact_sha256": compiler["sha256"], "format": "flat-x86-64",
        }
        report["programs"][name] = {
            **copy.deepcopy(pins), "image_path": "compiles/" + name + ".flat",
            "original_compile_wall_limit_seconds": 20, "native_compile_receipt": receipt}
    return report


class ComponentSourceControls(unittest.TestCase):
    def test_preserves_all_eleven_original_store_method_bodies(self):
        source = (HERE / "controls/tests/test_hia_agent_store_transport_native.py").read_bytes()
        cls = controls.named_node(source, "StoreTransportTests")
        original = tuple(node.name for node in cls.body if isinstance(node, ast.FunctionDef)
                         and node.name.startswith("test_"))
        self.assertEqual(original, controls.STORE_TESTS)
        self.assertEqual(len(original), 11)

    def test_historical_control_bytes_and_modes_match_the_original_objects(self):
        manifest = json.loads((HERE / "COMPONENT_CONTROL_PINS.json").read_bytes())
        self.assertEqual(tuple(manifest["historical_files"]), controls.CONTROL_FILES)
        for name, pin in manifest["historical_files"].items():
            raw = controls.admission.capture(HERE / "controls", name, pin)
            self.assertEqual(len(raw), pin["bytes"])

    def test_component_success_cannot_promote_whole_worker_boundaries(self):
        controls.admit_build(admissible_report())
        for key in controls.FALSE_BOUNDARIES:
            for changed in (True, None, 0):
                report = admissible_report()
                report[key] = changed
                with self.subTest(key=key, changed=changed):
                    with self.assertRaises(controls.admission.SourceRefused):
                        controls.admit_build(report)

    def test_missing_extra_or_remapped_component_is_refused(self):
        for mutation in ("missing", "extra", "role"):
            report = admissible_report()
            if mutation == "missing":
                report["programs"].pop("agent_journal")
            elif mutation == "extra":
                report["programs"]["invented"] = report["programs"]["agent_journal"]
            else:
                report["role_programs"]["hia-agent-journal"] = "agent_read_page"
            with self.assertRaises(controls.admission.SourceRefused):
                controls.admit_build(report)

    def test_native_receipt_cannot_be_replaced_by_a_hosted_or_changed_result(self):
        mutations = (
            ("abi_status", False), ("abi_status", 1), ("source_unchanged", False),
            ("forbidden_compiler_modules_loaded", ["hepta.hia_hosted_compiler"]),
            ("input_sha256", "0" * 64), ("produced_sha256", "0" * 64),
            ("artifact_sha256", "0" * 64), ("format", "hosted-source"),
        )
        for field, value in mutations:
            report = admissible_report()
            report["programs"]["agent_read_page"]["native_compile_receipt"][field] = value
            with self.subTest(field=field):
                with self.assertRaises(controls.admission.SourceRefused):
                    controls.admit_build(report)

    def test_original_compile_budget_is_not_widened_or_retyped(self):
        for changed in (21, 120, 20.0, True, None):
            report = admissible_report()
            report["programs"]["agent_journal"]["original_compile_wall_limit_seconds"] = changed
            with self.subTest(changed=changed):
                with self.assertRaises(controls.admission.SourceRefused):
                    controls.admit_build(report)

    def test_definition_selection_refuses_absent_and_ambiguous_methods(self):
        for raw in (b"pass\n", b"def same(): pass\ndef same(): pass\n"):
            with self.assertRaises(controls.admission.SourceRefused):
                controls.named_node(raw, "same")
        with self.assertRaises(controls.admission.SourceRefused):
            controls.named_node(b"class A: pass\nclass A: pass\n", "f", owner="A")

    def test_control_ast_loader_cannot_accept_imports(self):
        with self.assertRaises(controls.admission.SourceRefused):
            controls.execute_nodes(ast.parse("import os").body, {}, "unexpected-import")

    def test_producer_binds_every_native_call_to_the_captured_b3(self):
        from hashlib import sha256
        from experiments.hia_native_worker_read_recovery_v1.compile_programs import (
            B3_SHA256, validate_compilation)
        source, image = b"bounded source fixture", b"bounded output fixture"
        receipt = {"artifact_sha256": B3_SHA256, "image_sha256": B3_SHA256,
            "format": "flat-x86-64", "status": "returned", "abi_status": 0,
            "source_unchanged": True, "forbidden_compiler_modules_loaded": [],
            "input_bytes": len(source), "input_sha256": sha256(source).hexdigest(),
            "source_sha256": sha256(source).hexdigest(), "produced_bytes": len(image),
            "produced_sha256": sha256(image).hexdigest()}
        validate_compilation(receipt, source, image)
        for field, value in (("artifact_sha256", "0" * 64), ("image_sha256", "0" * 64),
                ("source_sha256", "0" * 64), ("input_sha256", "0" * 64),
                ("format", "foreign-compiler-format"), ("input_bytes", len(source) + 1),
                ("produced_bytes", len(image) + 1), ("abi_status", False)):
            with self.subTest(field=field):
                with self.assertRaises(controls.admission.SourceRefused):
                    validate_compilation({**receipt, field: value}, source, image)
        with self.assertRaises(controls.admission.SourceRefused):
            validate_compilation(receipt, source, image + b"x")



if __name__ == "__main__":
    unittest.main()
