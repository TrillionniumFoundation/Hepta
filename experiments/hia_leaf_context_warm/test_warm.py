"""Policy and accounting regressions for the second experiment."""
from copy import deepcopy
from dataclasses import replace
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from audit_warm import verify_samples
from warm import CASES, first, propose, training


class WarmChecks(unittest.TestCase):
    def setUp(self):
        self.prior, self.costs = training()
        self.context = first.context(CASES[0], self.prior['host'])
        self.batch = (b'[1, 2, 3]'*131072)

    def choose(self, raw=None, **changes):
        return propose(replace(self.context, **changes), self.batch if raw is None else raw,
                       self.prior['model'], self.costs)

    def test_budget_and_shape(self):
        self.assertEqual(self.choose(), ('paired', 'sampled'))
        self.assertEqual(self.choose(extra_pages=21), ('tables', 'mapping'))
        self.assertEqual(self.choose(allow_experiment=False), ('tables', 'disabled'))
        self.assertEqual(self.choose(chunk=1023), ('tables', 'small-batch'))
        self.assertEqual(self.choose(resident=False), ('tables', 'cold-cost'))
        self.assertEqual(self.choose(b'['+b'x'*(1 << 20)), ('tables', 'density'))
        self.assertEqual(self.choose(b'x'+self.batch), ('tables', 'shape'))
        self.assertEqual(self.choose(b'['+b','*(1 << 20)), ('tables', 'density'))

    def test_histogram_never_selected(self):
        self.assertEqual(self.choose(task='histogram'), ('tables', 'hist-review'))
        self.assertEqual(self.choose(task='histogram', core='other'), ('blocked', 'incompatible'))

    def test_rejects_bad_time_route_and_order(self):
        original = json.loads((HERE/'results.json').read_bytes())
        verify_samples(original)
        for change in (lambda rows: rows.pop(), lambda rows: rows.reverse(),
                       lambda rows: rows[6].__setitem__(5, 0),
                       lambda rows: rows[0].__setitem__(3, 'lanes'),
                       lambda rows: rows[6].__setitem__(4, rows[6][5])):
            record = deepcopy(original)
            change(record['samples'])
            with self.assertRaises(ValueError):
                verify_samples(record)


if __name__ == '__main__':
    unittest.main()
