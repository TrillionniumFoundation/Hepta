"""Current workflow source checks; original v1 controls run in their own fixture."""
import ast
from pathlib import Path
import unittest

from tools import hia_native_integrated_workflow_selection as selected
from tests.test_hia_native_final_workflow_selection import python_blocks

ROOT = Path(__file__).resolve().parents[1]


class IntegratedWorkflowSelectionTests(unittest.TestCase):
    def test_both_complete_workflows_replay_the_unchanged_original_endpoints(self):
        observed = selected.observation()
        self.assertEqual(sum(len(row["retained_public_versions"])
                             for row in observed["files"].values()), 9)
        for name in selected.previous.CURRENT:
            current = (ROOT / name).read_bytes()
            old = selected.predecessor(name, current)
            self.assertEqual(selected.pin(old), selected.previous.CURRENT[name])
            self.assertEqual(selected.choose_workflow(name, old), current)
        for field in ("physical_capture_rewritten", "native_execution_claimed",
                      "historical_qualification_transferred", "whole_cold_qualified",
                      "whole_native_delivery_qualified"):
            self.assertIs(observed[field], False)

    def test_original_native_budgets_owners_counts_and_embedded_programs_remain(self):
        markers = ("timeout", "phase_count", "qualification_nodes", "whole_cold_qualified",
                   "whole_native_delivery_qualified", "production_authority", "historical_qualification",
                   "cold_qualification_granted", "original_native_cold_budget_changed")
        for name in selected.previous.CURRENT:
            current = (ROOT / name).read_bytes()
            old = selected.predecessor(name, current)
            obligations = lambda raw: [line for line in raw.decode().splitlines()
                                       if any(marker in line for marker in markers)]
            self.assertEqual(obligations(current), obligations(old))
            for index, block in enumerate(python_blocks(current)):
                compile(ast.parse(block), name + ":" + str(index), "exec")
        native = (ROOT / selected.NATIVE).read_text()
        self.assertIn("assert prep['phase_count'] == 60 and prep['qualification_nodes'] == 479890", native)
        self.assertIn("tools/hia_native_final_native_prepare.py", native)
        self.assertIn("tools/hia_native_cold_construct.py", native)

    def test_all_original_control_domains_have_explicit_fixture_calls(self):
        native = (ROOT / selected.NATIVE).read_text()
        for kind in ("workflow", "bridge-source", "bridge-generation", "generation-predecessor", "source-predecessor"):
            self.assertEqual(native.count("tools/qualify_hia_native_final_retained_controls.py " + kind + " "), 1)
        self.assertIn("tests.test_hia_native_final_retained_current_profile", native)
        for name in selected.previous.CURRENT:
            text = (ROOT / name).read_text()
            self.assertIn("tests.test_hia_current_phase_catalog_successor", text)
            self.assertIn("tests.test_hia_cold_catalog_consumers", text)
            for watch in selected.WATCHES:
                self.assertIn("      - '" + watch + "'\n", text)


if __name__ == "__main__":
    unittest.main()
