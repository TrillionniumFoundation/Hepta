"""Data and retained mathematical-evidence controls; no HIA/VM/native run."""
from __future__ import annotations

import copy
import json
import os
from pathlib import Path
import unittest

from tools import hia_selected_named_binding as binding
from tools import qualify_hia_selected_main_translation as formal


class NamedTranslationDataTests(unittest.TestCase):
    def test_real_raw_names_are_projected_independently(self):
        document, actual = binding.decode_projection(formal.SELECTED.read_bytes())
        self.assertEqual(actual, {
            "first": "left", "second": "right", "result": "restored",
            "code": [
                {"output": "sum", "operation": "add", "left": "left", "right": "right"},
                {"output": "bias", "operation": "literal", "value": 17},
                {"output": "biased", "operation": "add", "left": "sum", "right": "bias"},
                {"output": "restored", "operation": "sub", "left": "biased", "right": "bias"},
            ]})
        self.assertEqual(document["functions"][0]["name"], "add_with_cancelled_bias")

    def test_duplicate_json_keys_are_not_erased(self):
        raw = formal.SELECTED.read_bytes()
        changed = raw.replace(b'"schema": "hepta.hia.program.v6",',
                              b'"schema": "hepta.hia.program.v6", "schema": "hepta.hia.program.v6",', 1)
        self.assertNotEqual(raw, changed)
        with self.assertRaisesRegex(binding.BindingRejected, "duplicate JSON key"):
            binding.decode_projection(changed)

    def test_boolean_literal_and_unmodeled_attributes_are_rejected(self):
        for change in ("boolean", "attribute"):
            document = json.loads(formal.SELECTED.read_bytes())
            operations = document["functions"][0]["blocks"][0]["ops"]
            if change == "boolean":
                operations[1]["attrs"]["value"] = True
            else:
                operations[0]["attrs"]["saturating"] = True
            with self.subTest(change=change), self.assertRaises(binding.BindingRejected):
                binding.decode_projection(json.dumps(document).encode())

    def test_valid_source_variant_changes_actual_export_without_changing_old_spec(self):
        models, names = formal.proof_sources()
        raw = formal.SELECTED.read_bytes()
        original = formal.prepare_export(raw, models)
        changed = formal.prepare_export(formal.changed_source(raw), models)
        self.assertEqual(len(names), 28)
        self.assertNotEqual(original["actual-target.lean"], changed["actual-target.lean"])
        self.assertIn(b".add 0 1", original["actual-target.lean"])
        self.assertIn(b".sub 0 1", changed["actual-target.lean"])
        for files in (original, changed):
            self.assertIn(b"def specification (left right : Word) : Word := left + right",
                          files["production-export.lean"])
            self.assertIn(binding.ORIGINAL_SUFFIX.encode(), files["production-export.lean"])
            self.assertNotIn(b"theorem selected_program_correct", files["input.lean"])
            self.assertIn(b"compile_correct actualNamedSource", files["input.lean"])

    def test_const_only_and_argument_return_are_in_the_real_data_domain(self):
        document = json.loads(formal.SELECTED.read_bytes())
        function = document["functions"][0]
        block = function["blocks"][0]
        block["ops"] = [copy.deepcopy(block["ops"][1])]
        block["term"]["values"] = [function["params"][0]["name"]]
        raw = formal.encoded(document)
        models, _ = formal.proof_sources()
        actual = formal.prepare_export(raw, models)
        changed = formal.prepare_export(formal.changed_source(raw), models)
        self.assertEqual(actual["actual-target.lean"],
                         b"def selectedProgram : Program := {\n  code := [.literal (BitVec.ofNat 32 17)],\n  result := 0\n}\n")
        self.assertNotEqual(actual["actual-target.lean"], changed["actual-target.lean"])
        mismatch = formal.mismatched_target(actual["actual-target.lean"].decode())
        self.assertIn("  result := 1\n", mismatch)

    def test_mapping_must_bind_source_operation_and_actual_output_slot(self):
        models, _ = formal.proof_sources()
        files = formal.prepare_export(formal.SELECTED.read_bytes(), models)
        document = json.loads(files["raw.core.json"])
        mapping = json.loads(files["production-map.json"])
        target = json.loads(files["actual-target.json"])
        for change in ("source", "output_slot"):
            changed = copy.deepcopy(mapping)
            if change == "source":
                changed["instructions"][0]["hia_operation"]["args"].reverse()
            else:
                changed["instructions"][0]["result_register"] = 3
            with self.subTest(change=change), self.assertRaises(binding.BindingRejected):
                binding.compare_production_mapping(document, changed, target)

    def test_profile_does_not_silently_expand_to_129_operations_or_other_widths(self):
        for change in ("count", "width"):
            document = json.loads(formal.SELECTED.read_bytes())
            if change == "count":
                block = document["functions"][0]["blocks"][0]
                block["ops"] = [copy.deepcopy(block["ops"][1]) for _ in range(129)]
            else:
                document = json.loads(json.dumps(document).replace('"u32"', '"u64"'))
            with self.subTest(change=change), self.assertRaises(binding.BindingRejected):
                binding.decode_projection(formal.encoded(document))


class NamedTranslationEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = os.environ.get("SELECTED_MAIN_NAMED_EVIDENCE")
        if not path:
            raise unittest.SkipTest("set SELECTED_MAIN_NAMED_EVIDENCE to a completed named-translation report")
        cls.directory = Path(path).resolve(strict=True)
        cls.report = json.loads((cls.directory / "qualification.json").read_bytes())

    def test_real_complete_kernel_and_data_binding(self):
        formal.validate_report(self.report, self.directory)
        self.assertTrue(self.report["ok"])
        self.assertEqual(set(self.report["subjects"]), {"original", "changed_source"})
        self.assertEqual(len(self.report["theorems"]), 28)
        for row in self.report["subjects"].values():
            self.assertEqual(row["process"]["returncode"], 0)
            self.assertFalse(any("sorryAx" in values for values in row["axioms"].values()))
        self.assertEqual(self.report["negative"]["process"]["returncode"], 1)
        self.assertTrue(self.report["negative"]["derived_not_production"])

    def test_missing_subject_or_promoted_claim_is_rejected(self):
        mutations = (
            lambda report: report["subjects"].pop("changed_source"),
            lambda report: report["claims"].update(python_exporter_general_refinement_proved=True),
            lambda report: report["claims"].update(executed_python_code_attested=True),
            lambda report: report["checker_source_observation"]["files"].pop("hia_program.py"),
            lambda report: report["checker_source_observation"].update(executed_python_code_attested=True),
            lambda report: report.pop("python_source_process"),
            lambda report: report["claims"].update(actual_raw_projection_to_actual_export_binding_checked=1),
            lambda report: report.update(fixed_specification_theorem_executed_by_this_profile=True),
        )
        for index, mutate in enumerate(mutations):
            changed = copy.deepcopy(self.report)
            mutate(changed)
            with self.subTest(index=index), self.assertRaises(ValueError):
                formal.validate_report(changed, self.directory)

    def test_truncated_negative_dependency_inventory_is_rejected(self):
        changed = copy.deepcopy(self.report)
        changed["negative"]["axioms"].pop("HiaNamedSelectedBinding.bound_export_accepted")
        with self.assertRaises(ValueError):
            formal.validate_report(changed, self.directory)

    def test_changed_retained_target_is_rejected_and_restored(self):
        target = self.directory / "original/actual-target.lean"
        original = target.read_bytes()
        try:
            target.write_text(formal.mismatched_target(original.decode()), encoding="utf-8")
            with self.assertRaises(ValueError):
                formal.validate_report(self.report, self.directory)
        finally:
            target.write_bytes(original)
        self.assertEqual(target.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
