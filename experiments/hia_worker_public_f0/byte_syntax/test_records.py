"""Run with Python -I -B. No native process is started by these tests."""
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check_records as checks


class SealedRecordTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = checks.catalog()

    def test_forward(self):
        rows, denies = checks.trace((HERE/'trace.txt').read_bytes(), self.catalog, checks.FORWARD)
        self.assertEqual((len(rows), sum(denies.values())), (360, 87))

    def reject_trace(self, needle, new):
        original = (HERE/'trace.txt').read_bytes()
        changed = original.replace(needle, new, 1)
        self.assertNotEqual(original, changed)
        # Supply the changed trace's digest to test checks beyond the outer pin.
        with self.assertRaises(ValueError):
            checks.trace(changed, self.catalog, checks.digest(changed))

    def test_wrong_author(self):
        self.reject_trace(b'wide_combined short_encoder', b'dual_combined short_encoder')

    def test_wrong_role(self):
        self.reject_trace(b'001 seed planner ', b'001 jobs_src planner ')

    def test_nonempty_refusal(self):
        self.reject_trace(b' none 2 0 ', b' none 2 1 ')

    def test_bad_exercise(self):
        key = self.catalog['req0'][0].encode()
        self.reject_trace(key, self.catalog['req1'][0].encode())

    def reject_measurement(self, change):
        data = json.loads((HERE/'timing.json').read_bytes())
        change(data)
        with self.assertRaises(ValueError):
            checks.timing(json.dumps(data), self.catalog)

    def test_missing_pair(self):
        self.reject_measurement(lambda data: data['rows'][0][-1].pop('literal'))

    def test_wrong_order(self):
        self.reject_measurement(lambda data: data['rows'][0][3].reverse())

    def test_hidden_regression(self):
        self.reject_measurement(lambda data: data['summary']['user']['wall_total_ns'].update(dual=1))

    def test_negative_time(self):
        self.reject_measurement(lambda data: data['rows'][0][-1].update(wide=[1, -2]))


if __name__ == '__main__':
    unittest.main()
