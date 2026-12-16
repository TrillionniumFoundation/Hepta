"""Finite Source controls for the complete selected-export adapter.

These tests call the real exporter and reconstruct its exact retained bytes.
They never run Lean, a solver, HIA native code or a mathematical interpreter.
"""
from __future__ import annotations

import copy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from tools import hia_selected_certificate as certificate
from tools import hia_selected_complete_export as adapter
from tools import hia_selected_named_binding as binding
from tools import qualify_hia_selected_formal as original
from tools import qualify_hia_selected_main_model_bridge as bridge
from tools import qualify_hia_selected_main_translation as named


class CompleteExportAdapterSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = named.SELECTED.read_bytes()
        cls.models, _ = named.proof_sources()
        cls.checked, cls.generated, cls.mapping = original.export_program(cls.raw)

    def adapt(self, *, root=None, raw=None, generated=None, mapping=None):
        return adapter.adapt(
            named.ROOT if root is None else root,
            self.raw if raw is None else raw,
            self.generated if generated is None else generated,
            self.mapping if mapping is None else mapping,
            self.models[0],
        )

    def test_actual_complete_export_is_retained_before_named_projection(self):
        declaration, target, mapping, receipt = self.adapt()
        files = named.prepare_export(self.raw, self.models)
        self.assertEqual(files["production-export.lean"], self.generated.encode())
        self.assertEqual(json.loads(files["production-map.json"]), self.mapping)
        self.assertEqual(set(mapping), {
            "function", "input_registers", "instructions", "result_register"})
        self.assertEqual(mapping["result_register"], 5)
        self.assertEqual(target["result"], 5)
        self.assertEqual(files["register-map.json"], named.encoded(mapping))
        self.assertEqual(files["actual-target.lean"], declaration.encode())
        self.assertEqual(json.loads(files["complete-export-adapter.json"]), receipt)
        self.assertEqual(receipt["complete_generated_text"]["sha256"],
                         sha256(self.generated.encode()).hexdigest())
        self.assertTrue(receipt["complete_extension_and_metadata_reconstructed"])
        self.assertIn("theorem actual_ssa_meets_fixed_specification", self.generated)
        self.assertNotIn(b"theorem selected_program_correct", files["input.lean"])
        self.assertNotIn(b"actual_ssa_meets_fixed_specification", files["input.lean"])
        self.assertFalse(receipt["fixed_specification_kernel_checked"])
        self.assertFalse(receipt["certificate_kernel_checked"])

    def test_complete_tail_and_original_declaration_cannot_be_ignored(self):
        changed_texts = {
            "appended-tail": self.generated + "\n#check Nat\n",
            "trimmed-tail": self.generated[:-1],
            "changed-certificate-proof": self.generated.replace(
                "theorem actual_export_matches_ssa", "theorem extra_export_matches_ssa", 1),
            "changed-target": self.generated.replace(
                "def selectedProgram : Program := {", "def replacement : Program := {", 1),
        }
        for label, changed in changed_texts.items():
            with self.subTest(label=label):
                self.assertNotEqual(changed, self.generated)
                with self.assertRaises(ValueError):
                    self.adapt(generated=changed)

    def test_closed_metadata_keys_hashes_and_boolean_types_are_checked(self):
        mutations = (
            ("extra-map-key", lambda value: value.update(unobserved=True)),
            ("extra-certificate-key", lambda value: value["ssa_certificate"].update(extra=True)),
            ("missing-certificate-key", lambda value: value["ssa_certificate"].pop("data_sha256")),
            ("data-hash", lambda value: value["ssa_certificate"].update(data_sha256="0" * 64)),
            ("combined-hash", lambda value: value["ssa_certificate"].update(combined_lean_sha256="0" * 64)),
            ("proof-source-hash", lambda value: value["ssa_certificate"]["proof_sources"][
                "formal/HiaSelectedCore.lean"].update(sha256="0" * 64)),
            ("preparation-int", lambda value: value["ssa_certificate"].update(preparation_only=1)),
            ("claim-int", lambda value: value["ssa_certificate"].update(python_exporter_refinement_proved=0)),
        )
        for label, mutate in mutations:
            changed = copy.deepcopy(self.mapping)
            mutate(changed)
            with self.subTest(label=label), self.assertRaises(ValueError):
                self.adapt(mapping=changed)

    def test_actual_source_and_cross_input_metadata_mismatches_are_rejected(self):
        changed_raw = named.changed_source(self.raw)
        _, changed_text, changed_mapping = original.export_program(changed_raw)
        self.assertNotEqual(changed_text, self.generated)
        with self.assertRaises(ValueError):
            self.adapt(raw=changed_raw)
        mismatch = copy.deepcopy(self.mapping)
        mismatch["ssa_certificate"] = copy.deepcopy(changed_mapping["ssa_certificate"])
        with self.assertRaises(ValueError):
            self.adapt(mapping=mismatch)
        mismatch = copy.deepcopy(self.mapping)
        mismatch["instructions"][0]["hia_operation"]["args"].reverse()
        with self.assertRaises(ValueError):
            self.adapt(mapping=mismatch)

    def test_actual_pinned_proof_source_mismatch_is_rejected(self):
        with tempfile.TemporaryDirectory(prefix="complete-export-proof-") as temporary:
            root = Path(temporary)
            for relative in certificate.PROOF_SOURCES:
                destination = root / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes((named.ROOT / relative).read_bytes())
            self.adapt(root=root)
            path = root / "formal/HiaRegisterSafety.lean"
            old = path.read_bytes()
            path.write_bytes(old.replace(b"namespace HiaSelectedCore", b"namespace HiaSelectedC0re", 1))
            self.assertNotEqual(path.read_bytes(), old)
            self.assertEqual(len(path.read_bytes()), len(old))
            with self.assertRaisesRegex(ValueError, "proof source identity differs"):
                self.adapt(root=root)

    def test_legacy_four_field_format_is_explicitly_rejected(self):
        marker = "#print axioms HiaSelectedCore.selected_program_correct\n"
        boundary = self.generated.index(marker) + len(marker)
        legacy = self.generated[:boundary]
        mapping = {key: copy.deepcopy(self.mapping[key]) for key in adapter.REGISTER_FIELDS}
        self.assertEqual(sha256(legacy.encode()).hexdigest(),
                         self.mapping["ssa_certificate"]["original_export_sha256"])
        self.assertTrue(legacy.endswith(binding.ORIGINAL_SUFFIX))
        with self.assertRaisesRegex(ValueError, "complete production mapping"):
            self.adapt(generated=legacy, mapping=mapping)
        with self.assertRaisesRegex(ValueError, "complete certificate extension"):
            self.adapt(generated=legacy)
        with self.assertRaisesRegex(ValueError, "complete production mapping"):
            self.adapt(mapping=mapping)

    def test_arbitrary_named_domain_does_not_claim_the_old_fixed_specification(self):
        document = json.loads(self.raw)
        function = document["functions"][0]
        block = function["blocks"][0]
        block["ops"] = [copy.deepcopy(block["ops"][1])]
        block["term"]["values"] = [function["params"][0]["name"]]
        variants = [document, *original.mutation_documents(self.checked.as_dict()).values()]
        all_models, _ = bridge.proof_sources()
        for index, variant in enumerate(variants):
            with self.subTest(index=index):
                files = bridge.prepare_export(named.encoded(variant), all_models)
                self.assertIn(b"theorem selected_program_correct", files["production-export.lean"])
                self.assertIn(b"actual_ssa_meets_fixed_specification", files["production-export.lean"])
                self.assertNotIn(b"theorem selected_program_correct", files["input.lean"])
                self.assertNotIn(b"actual_ssa_meets_fixed_specification", files["input.lean"])
                receipt = json.loads(files["complete-export-adapter.json"])
                self.assertFalse(receipt["fixed_specification_kernel_checked"])
                self.assertFalse(receipt["certificate_kernel_checked"])
                self.assertFalse(bridge.CLAIMS["retained_fixed_specification_gate_replaced"])
        self.assertEqual(len(variants), 3)

    def test_dependency_closure_and_projected_mapping_have_no_mutable_alias(self):
        self.assertEqual((len(named.SOURCE_FILES), len(bridge.SOURCE_FILES)), (34, 40))
        for relative in certificate.PROOF_SOURCES:
            self.assertIn(relative, named.SOURCE_FILES)
        self.assertIn("tools/hia_selected_certificate.py", named.SOURCE_FILES)
        self.assertIn("tools/hia_selected_complete_export.py", named.SOURCE_FILES)
        adapter.imported_sources(named.ROOT)
        original_map = copy.deepcopy(self.mapping)
        _, _, projected, receipt = self.adapt()
        projected["instructions"][0]["result_register"] = 99
        receipt["proof_sources"]["formal/HiaSelectedCore.lean"]["sha256"] = "0" * 64
        self.assertEqual(self.mapping, original_map)
        self.assertFalse(receipt["receipt_authorizes_execution"])
        self.assertFalse(receipt["python_exporter_refinement_proved"])


if __name__ == "__main__":
    unittest.main()
