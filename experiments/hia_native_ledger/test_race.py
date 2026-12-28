"""Only the two exit codes in the explicit winner race can trade places."""
from copy import deepcopy
from pathlib import Path
import runpy
import unittest

compare = runpy.run_path(str(Path(__file__).with_name("audit.py")))["policy_exits"]


def sample():
    before = [dict(actual_exit=i, expected_exit=i, original_child_reaped=True) for i in range(12)]
    race = [dict(child_pid=pid, original_child_reaped=True, actual_exit=code)
            for pid, code in [(111, 0), (222, 73)]]
    marker = dict(test="__main__.NativeLedgerControls.test_independent_processes_have_one_sequence_winner")
    return before[:6]+race+[marker]+before[6:]


class Comparison(unittest.TestCase):
    def test_both_winner_orders(self):
        first = sample()
        other = deepcopy(first)
        other[6]["actual_exit"], other[7]["actual_exit"] = 73, 0
        self.assertEqual(compare(first), compare(other))
        self.assertEqual(other[6]["actual_exit"], 73)

    def test_preserves_order_of_every_other_child(self):
        changed = sample()
        changed[0], changed[1] = changed[1], changed[0]
        self.assertNotEqual(compare(sample()), compare(changed))

    def test_changed_or_unreaped(self):
        for i, key, value in ((6, "child_pid", 222), (6, "child_pid", 0),
                              (7, "actual_exit", 0), (6, "actual_exit", 73),
                              (6, "actual_exit", False), (7, "actual_exit", 91),
                              (7, "original_child_reaped", False), (8, "test", "other"),
                              (3, "actual_exit", 17), (1, "original_child_reaped", False)):
            with self.subTest(i=i, field=key, value=value):
                trial = sample()
                trial[i][key] = value
                with self.assertRaises(ValueError):
                    compare(trial)

    def test_missing_or_extra(self):
        trial = sample()
        for bad in (trial[1:], trial[:-1], trial + [trial[8]], trial + [trial[7]],
                    trial[:7]+trial[8:], trial[:8]+[{}]+trial[8:]):
            with self.assertRaises(ValueError):
                compare(bad)


if __name__ == "__main__":
    unittest.main()
