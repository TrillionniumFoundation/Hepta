"""Source data and retained model-bridge evidence controls; no native execution."""
from __future__ import annotations

import copy
import json
import os
from pathlib import Path
import unittest

from tools import hia_selected_model_bridge as bridge
from tools import qualify_hia_selected_main_model_bridge as formal
from tools import qualify_hia_selected_main_translation as retained


class ModelBridgeDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.models, cls.names = formal.proof_sources()
        cls.raw = retained.SELECTED.read_bytes()
        cls.original = formal.prepare_export(cls.raw, cls.models)
        cls.changed = formal.prepare_export(retained.changed_source(cls.raw), cls.models)

    def test_two_real_exports_keep_named_input_and_old_specification(self):
        self.assertEqual(len(self.names), 96)
        self.assertEqual(len(set(self.names)), 96)
        observation = retained.checker_source_observation()
        self.assertEqual(len(observation["files"]), 13)
        self.assertIn("hia_program.py", observation["files"])
        self.assertIn("hia_json_preflight.py", observation["files"])
        self.assertIs(observation["executed_python_code_attested"], False)
        self.assertFalse(formal.CLAIMS["executed_python_code_attested"])
        self.assertEqual(formal.SCHEMA, "hepta.hia.selected-model-bridge.certificate-extended.v1")
        for files in (self.original, self.changed):
            self.assertTrue(files["input.lean"].startswith(files["retained-named-input.lean"]))
            self.assertIn(b"theorem selected_program_correct", files["production-export.lean"])
            self.assertNotIn(b"theorem selected_program_correct", files["input.lean"])
            self.assertIn(b"checked_certificate_compiles\n", files["input.lean"])
            self.assertIn(b"checked_certificate_three_way_agreement\n", files["input.lean"])
            self.assertIn(b"theorem bound_export_accepted", files["retained-named-input.lean"])
            self.assertIn(b"theorem actual_export_matches_certificate", files["input.lean"])
        self.assertIn(b".add 0 1", self.original["actual-target.lean"])
        self.assertIn(b".sub 0 1", self.changed["actual-target.lean"])
        self.assertNotEqual(self.original["actual-target.lean"], self.changed["actual-target.lean"])
        self.assertIn(b"\xe2\x9f\xa80, [0, 1], 2, .add 0 1\xe2\x9f\xa9",
                      self.original["ssa-certificate.lean"])
        self.assertIn(b"\xe2\x9f\xa80, [0, 1], 2, .sub 0 1\xe2\x9f\xa9",
                      self.changed["ssa-certificate.lean"])

    def test_actual_wrong_output_metadata_is_preserved_for_the_kernel(self):
        document = json.loads(self.raw)
        mapping = json.loads(self.original["register-map.json"])
        changed = copy.deepcopy(mapping)
        changed["instructions"][0]["result_register"] = 3
        text = bridge.mapping_data(document, changed)
        self.assertIn("⟨0, [0, 1], 3, .add 0 1⟩", text)
        self.assertNotIn("⟨0, [0, 1], 2, .add 0 1⟩", text)
        self.assertEqual(changed["instructions"][0]["lean_operation"],
                         mapping["instructions"][0]["lean_operation"])
        self.assertEqual(changed["result_register"], mapping["result_register"])

    def test_source_row_identity_and_finite_map_syntax_are_required(self):
        document = json.loads(self.raw)
        mapping = json.loads(self.original["register-map.json"])
        for field, value in (
            ("hia_operation", {**mapping["instructions"][0]["hia_operation"], "args": ["right", "left"]}),
            ("operation_index", True),
            ("result_register", 130),
            ("lean_operation", ".add 0 1\n#check Nat"),
        ):
            changed = copy.deepcopy(mapping)
            changed["instructions"][0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                bridge.mapping_data(document, changed)

    def test_wrong_return_negative_retains_actual_mapping_and_both_equalities(self):
        files = formal.prepare_negative(self.original, self.models)
        self.assertEqual(files["retained-production-map.json"], self.original["production-map.json"])
        self.assertEqual(files["retained-raw.core.json"], self.raw)
        self.assertEqual(files["ssa-certificate.lean"], self.original["ssa-certificate.lean"])
        self.assertEqual(files["derived-target.lean"],
                         retained.mismatched_target(self.original["actual-target.lean"].decode()).encode())
        self.assertTrue(files["input.lean"].startswith(files["retained-named-input.lean"]))
        diagnostics = formal.negative_diagnostics(files["input.lean"].decode(), Path("input.lean"))
        self.assertEqual(len(set(diagnostics)), 2)
        self.assertEqual(bridge.NEGATIVE_BINDINGS, frozenset({
            "HiaNamedSelectedBinding.bound_export_accepted",
            "HiaNamedSelectedBinding.bound_export_refines",
            "HiaSelectedProductionBridge.actual_export_matches_certificate",
            "HiaSelectedProductionBridge.actual_compiled_from_certificate",
            "HiaSelectedProductionBridge.actual_three_way_semantics",
        }))

    def test_named_prefix_and_complete_model_inventory_cannot_be_replaced(self):
        legacy, extra = self.models
        mapping = json.loads(self.original["register-map.json"])
        arguments = (
            self.original["retained-named-input.lean"].decode(),
            self.raw, mapping, legacy, extra, self.original["actual-target.lean"].decode())
        with self.assertRaises(ValueError):
            bridge.extend(arguments[0] + "\n", *arguments[1:])
        with self.assertRaises(ValueError):
            bridge.theorem_names(self.names[:28], extra[:-1])
        self.assertFalse(formal.CLAIMS["certificate_generation_complete_proved"])
        self.assertFalse(formal.CLAIMS["retained_fixed_specification_gate_replaced"])


class ModelBridgeEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = os.environ.get("SELECTED_MAIN_MODEL_BRIDGE_EVIDENCE")
        if not path:
            raise unittest.SkipTest("set SELECTED_MAIN_MODEL_BRIDGE_EVIDENCE to a completed model-bridge report")
        cls.directory = Path(path).resolve(strict=True)
        cls.report = formal.read_json(cls.directory / "qualification.json")

    def test_complete_actual_exports_and_kernel_evidence(self):
        formal.validate_report(self.report, self.directory)
        self.assertEqual(set(self.report["subjects"]), {"original", "changed_source"})
        for row in self.report["subjects"].values():
            self.assertEqual(row["process"]["returncode"], 0)
            self.assertEqual(len(row["axioms"]), 96)
            self.assertFalse(any("sorryAx" in values for values in row["axioms"].values()))
        negative = self.report["negative"]
        self.assertEqual(negative["process"]["returncode"], 1)
        self.assertEqual({name for name, values in negative["axioms"].items() if "sorryAx" in values},
                         bridge.NEGATIVE_BINDINGS)

    def test_missing_observations_or_promoted_claims_are_rejected(self):
        mutations = (
            lambda report: report["subjects"].pop("changed_source"),
            lambda report: report["negative"]["axioms"].pop("HiaSelectedProductionBridge.actual_source_decodes"),
            lambda report: report["source_after"]["files"].pop("formal/selected/HiaSelectedSsaBridgeProof.lean"),
            lambda report: report["claims"].update(certificate_generation_complete_proved=True),
            lambda report: report["checker_source_observation"]["files"].pop("hia_program.py"),
            lambda report: report["checker_source_observation"].update(executed_python_code_attested=True),
            lambda report: report["claims"].update(executed_python_code_attested=True),
            lambda report: report.pop("python_source_process"),
            lambda report: report.update(fixed_specification_theorem_executed_by_this_profile=True),
        )
        for index, mutate in enumerate(mutations):
            changed = copy.deepcopy(self.report)
            mutate(changed)
            with self.subTest(index=index), self.assertRaises(ValueError):
                formal.validate_report(changed, self.directory)

    def test_retained_mapping_change_is_rejected_and_restored(self):
        path = self.directory / "original/production-map.json"
        original = path.read_bytes()
        changed = json.loads(original)
        changed["instructions"][0]["result_register"] = 3
        try:
            path.write_bytes(formal.encoded(changed))
            with self.assertRaises(ValueError):
                formal.validate_report(self.report, self.directory)
        finally:
            path.write_bytes(original)
        self.assertEqual(path.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
