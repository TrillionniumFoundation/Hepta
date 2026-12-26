"""Explicit Linux x86-64, GNU binutils and pinned Z3 integration gate."""
import unittest

from experiments.hia_plan_selection import replay as r
from experiments.hia_plan_selection.verify import check_policy


class NativeSelectionTests(unittest.TestCase):
    def test_two_pass_native_replay(self):
        report = r.run()
        self.assertEqual(report["decision_calls"], 155)
        self.assertFalse(report["adoption_authorized"])
        self.assertTrue(report["selector"]["matched_live_mapping_before_and_after"])
        self.assertEqual(report["selector"]["policy"]["policy_disagreement"], "unsat")
        self.assertEqual(report["second_pass"]["selected_minus_fixed_ns"], 0)
        self.assertEqual(report["second_pass"]["selected_total_ns"], 462389828)

    def test_wrong_carry_guard_refused(self):
        raw = (r.HERE / "choose.hepta").read_bytes()
        changed = raw.replace(b"compare.ge(p_total,planned)", b"compare.le(p_total,planned)")
        self.assertNotEqual(raw, changed)
        with self.assertRaisesRegex(ValueError, "policy mismatch"):
            check_policy(r.assemble_program(changed))
