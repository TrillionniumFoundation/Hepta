"""Source-only controls for extra cold-generation and no-fallback boundaries.

The upstream complete-cold validator is explicitly stubbed in these small
boundary tests. They neither execute native code nor qualify a cold report.
Actual CI immediately follows with a fresh complete cold and native chain.
"""
from hashlib import sha256
import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from experiments.hia_compiler_owners_modular import cold_chain_inputs as gate
from experiments.hia_compiler_owners_modular import run_chain, run_cold_chain


def require(condition, message):
    if not condition:
        raise ValueError(message)


observer = SimpleNamespace(require=require, digest=lambda raw: sha256(raw).hexdigest(),
                           canonical=lambda value: (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode())


class ColdChainInputSourceTests(unittest.TestCase):
    def setUp(self):
        self.image = b"explicit non-native image fixture"
        self.selected = {"scope": gate.SCOPE, "compiler_sha256": observer.digest(self.image),
                         "cold_report_sha256": "a" * 64, "cold_qualification_sha256": "b" * 64}
        nested = {"generations": [{"produced_sha256": observer.digest(self.image)} for _ in range(3)]}
        self.files = {name: b"explicit non-native metadata fixture" for name in gate.FILES}
        self.files["compiler.image.bin"] = self.image
        self.files["cold-qualification.json"] = observer.canonical(nested)
        for index in (1, 2, 3):
            self.files["cold-B" + str(index) + ".image.bin"] = self.image

    def validator(self):
        return patch("experiments.hia_compiler_modules_v5_workspace.owner_build.validate_compiler_input",
                     return_value=self.selected)

    def test_every_upstream_refusal_is_propagated_before_mapping(self):
        with patch("experiments.hia_compiler_modules_v5_workspace.owner_build.validate_compiler_input",
                   side_effect=ValueError("explicit upstream refusal")) as upstream:
            with self.assertRaisesRegex(ValueError, "upstream refusal"):
                gate.validate(self.files, observer)
            upstream.assert_called_once_with(self.files)

    def test_only_three_equal_actual_generation_bytes_are_admitted(self):
        with self.validator() as upstream:
            self.assertEqual(gate.validate(self.files, observer), self.selected)
            upstream.assert_called_once_with(self.files)

    def test_development_scope_is_refused_without_fallback(self):
        self.selected["scope"] = "EXPLICIT_DEVELOPMENT_COMPILER_REUSE"
        with self.validator(), self.assertRaisesRegex(ValueError, "fallback forbidden"):
            gate.validate(self.files, observer)

    def test_changed_actual_B1_B2_or_B3_cannot_hide_behind_reported_hashes(self):
        for index in (1, 2, 3):
            with self.subTest(index=index), self.validator():
                changed = dict(self.files)
                changed["cold-B" + str(index) + ".image.bin"] += b"changed"
                with self.assertRaisesRegex(ValueError, "actual B1/B2/B3"):
                    gate.validate(changed, observer)

    def test_missing_and_unknown_copied_members_are_refused(self):
        variants = [dict(self.files, unknown=b"x"), {k: v for k, v in self.files.items() if k != "cold-B1.image.bin"}]
        for changed in variants:
            with self.subTest(keys=sorted(changed)), self.validator(), self.assertRaisesRegex(ValueError, "inventory"):
                gate.validate(changed, observer)

    def test_incomplete_or_wrong_generation_records_are_refused(self):
        for rows in ([{"produced_sha256": observer.digest(self.image)}] * 2,
                     [{"produced_sha256": "f" * 64}] * 3):
            changed = dict(self.files, **{"cold-qualification.json": observer.canonical({"generations": rows})})
            with self.subTest(rows=rows), self.validator(), self.assertRaises(ValueError):
                gate.validate(changed, observer)

    def test_manifest_binds_all_bytes_without_claiming_restored_custody(self):
        with self.validator():
            value = json.loads(gate.manifest(self.files, observer))
        self.assertEqual(value["scope"], gate.SCOPE)
        self.assertEqual(set(value["file_pins"]), set(gate.FILES))
        for name, raw in self.files.items():
            self.assertEqual(value["file_pins"][name], {"bytes": len(raw), "sha256": observer.digest(raw)})
        self.assertEqual(value["original_cold_images_captured"], 3)
        self.assertIs(value["restores_original_process_or_inode_custody"], False)
        self.assertIs(value["owner_profile_cold_qualified"], False)

    def test_original_profile_and_process_budgets_remain_exact(self):
        self.assertEqual(run_cold_chain.PROFILE, run_chain.PROFILE)
        self.assertNotEqual(run_cold_chain.SCHEMA, run_chain.SCHEMA)
        self.assertEqual(run_cold_chain.BUDGETS, run_chain.BUDGETS)
        self.assertEqual(run_cold_chain.BUDGETS, {"wall_seconds": 20, "CPU_seconds": 10, "cleanup_seconds": 3})


if __name__ == "__main__":
    unittest.main()
