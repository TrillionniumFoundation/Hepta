"""Source controls for complete bootstrap custody and successor equality.

These fixtures are explicitly non-native. They exercise the production summary,
actual predecessor byte binding and actual-product comparison boundaries. They
do not qualify a cold report, substitute receipts or execute any target image.
"""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest

from experiments.hia_compiler_modules_v5_workspace import owner_selection
from experiments.hia_compiler_owners_modular import recursive_bool_generations as gate
from experiments.hia_compiler_owners_modular import run_recursive_bool_chain as chain


def require(condition, message):
    if not condition:
        raise ValueError(message)


observer = SimpleNamespace(require=require, digest=lambda raw: sha256(raw).hexdigest())


class RecursiveBoolGenerationSourceTests(unittest.TestCase):
    def setUp(self):
        self.base_selected = b"explicit non-native baseline-selection fixture"
        self.baseline_sha = "a" * 64
        self.products = {role: {
            "image_sha256": observer.digest((role + " fixture").encode()),
            "image_bytes": 512, "entry_offset": 256,
            "linked_payload_sha256": observer.digest((role + " payload fixture").encode()),
        } for role in owner_selection.ROLES}
        bootstrap = deepcopy(self.products)
        bootstrap["object"]["image_sha256"] = observer.digest(b"cross-profile bootstrap fixture")
        self.report = {
            "schema": chain.REPORT_SCHEMA, "status": chain.PASS_STATUS,
            "profile": chain.PROFILE, "compiler_scope": chain.COMPILER_SCOPE,
            "historical_classic_compiler_selected": False,
            "baseline_chain_report_sha256": self.baseline_sha,
            "baseline_selection_sha256": observer.digest(self.base_selected),
            "completed_native_calls": 160, "completed_admitted_native_calls": 160,
            "retained_attempted_native_requests": 160,
            "bootstrap_completed_native_calls": 40, "successor_completed_native_calls": 120,
            "bootstrap_is_fixed_point_successor": False, "fixed_point_generations": [1, 2, 3],
            "bootstrap": {"generation": 0, "owners": bootstrap},
            "budgets_per_owned_stage": {"wall_seconds": 20, "CPU_seconds": 10, "cleanup_seconds": 3},
            "all_four_complete_sources_in_explicit_modules": True,
            "all_successor_products_equal": True,
            "new_owner_images_executed_in_later_generations": True,
            "cold_qualification_passed": False, "ordinary_compiler_profile_changed": False,
            "host_partition_Core_and_process_bridge_retained": True,
            "generations": [{"generation": g, "owners": deepcopy(self.products)} for g in (1, 2, 3)],
            "stages": [{"path": "G" + str(g) + "-" + role, "native_calls": 10,
                "report_sha256": observer.digest((str(g) + role + " receipt fixture").encode())}
                for g in (0, 1, 2, 3) for role in owner_selection.ROLES],
        }

    def validate(self, report):
        gate.validate_lineage_summary(report, self.baseline_sha, self.base_selected,
                                      observer, owner_selection, chain)

    def test_explicit_different_bootstrap_and_three_equal_successors(self):
        self.validate(self.report)
        gate.generation_products(self.report, 0, self.report["bootstrap"]["owners"], observer, chain)
        for generation in (1, 2, 3):
            gate.generation_products(self.report, generation, self.products, observer, chain)

    def test_missing_bootstrap_or_bootstrap_owner_is_refused(self):
        missing = deepcopy(self.report)
        missing["bootstrap"] = None
        with self.assertRaisesRegex(ValueError, "complete G0 bootstrap"):
            self.validate(missing)
        for role in owner_selection.ROLES:
            missing = deepcopy(self.report)
            del missing["bootstrap"]["owners"][role]
            with self.subTest(role=role), self.assertRaises(ValueError):
                self.validate(missing)

    def test_missing_reordered_or_duplicate_stage_cannot_keep_a_pass_count(self):
        for index in range(16):
            missing = deepcopy(self.report)
            del missing["stages"][index]
            with self.subTest(index=index), self.assertRaisesRegex(ValueError, "sixteen"):
                self.validate(missing)
        changed = deepcopy(self.report)
        changed["stages"][4] = deepcopy(changed["stages"][0])
        with self.assertRaisesRegex(ValueError, "sixteen"):
            self.validate(changed)
        changed = deepcopy(self.report)
        changed["stages"][0], changed["stages"][1] = changed["stages"][1], changed["stages"][0]
        with self.assertRaisesRegex(ValueError, "sixteen"):
            self.validate(changed)

    def test_old_120_call_report_and_changed_stage_counts_are_refused(self):
        for key, value in (("schema", "hepta.audit.recursive-bool-complete-modular-owners.v1"),
                           ("completed_native_calls", 120), ("bootstrap_completed_native_calls", 0),
                           ("successor_completed_native_calls", 160),
                           ("bootstrap_is_fixed_point_successor", True),
                           ("fixed_point_generations", [0, 1, 2])):
            changed = deepcopy(self.report)
            changed[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.validate(changed)
        changed = deepcopy(self.report)
        changed["stages"][7]["native_calls"] = 9
        with self.assertRaisesRegex(ValueError, "sixteen"):
            self.validate(changed)

    def test_each_unequal_successor_image_entry_or_payload_is_refused(self):
        for generation in (1, 2, 3):
            for field in ("image_sha256", "entry_offset", "linked_payload_sha256"):
                changed = deepcopy(self.report)
                changed["generations"][generation - 1]["owners"]["object"][field] = (
                    272 if field == "entry_offset" else "f" * 64)
                with self.subTest(generation=generation, field=field), self.assertRaises(ValueError):
                    self.validate(changed)

    def test_actual_G0_and_successor_products_cannot_be_replaced_by_summary(self):
        for generation in (0, 1, 2, 3):
            declared = self.report["bootstrap"] if generation == 0 else self.report["generations"][generation - 1]
            for role in owner_selection.ROLES:
                actual = deepcopy(declared["owners"])
                actual[role]["linked_payload_sha256"] = "f" * 64
                with self.subTest(generation=generation, role=role), self.assertRaisesRegex(ValueError, "actual guarded"):
                    gate.generation_products(self.report, generation, actual, observer, chain)

    def test_every_intermediate_predecessor_file_is_bound_to_actual_bytes(self):
        previous = {role: (role + " non-native predecessor fixture").encode() for role in owner_selection.ROLES}
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            for role, raw in previous.items():
                (folder / (role + ".selected.bin")).write_bytes(raw)
            captured = gate.predecessor_images(folder, previous, observer, owner_selection)
            self.assertEqual(len(captured), 4)
            for item in captured:
                item.recheck()
            for role, raw in previous.items():
                path = folder / (role + ".selected.bin")
                path.write_bytes(bytes([raw[0] ^ 1]) + raw[1:])
                with self.subTest(role=role), self.assertRaisesRegex(ValueError, "preceding actual owner bytes"):
                    gate.predecessor_images(folder, previous, observer, owner_selection)
                path.write_bytes(raw)

    def test_source_cold_baseline_identity_cannot_be_relabelled(self):
        for key in ("baseline_chain_report_sha256", "baseline_selection_sha256"):
            changed = deepcopy(self.report)
            changed[key] = "f" * 64
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.validate(changed)


if __name__ == "__main__":
    unittest.main()
