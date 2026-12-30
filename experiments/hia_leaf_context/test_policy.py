"""Boundary and receipt checks for the frozen batch choice."""
from copy import deepcopy
from dataclasses import replace
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from audit import verify_samples
from policy import Context, decide, CPU, CORE, TARGET, fit


class Decisions(unittest.TestCase):
    def setUp(self):
        self.model = fit()
        self.raw = bytes(4 << 20)
        self.ctx = Context('json_marks', 4096, 22, 48, True, CORE, CPU, TARGET, 4096, True)

    def decision(self, costs=None, **changes):
        return decide(replace(self.ctx, **changes), self.raw, self.model, costs or {})

    def test_host_and_registry(self):
        self.assertEqual(self.decision(), ('paired', 'resident'))
        for attr, bad in [('core', 'other'), ('target', 'other'), ('cpu', 'other'),
                          ('chunk', True), ('chunk', 0), ('chunk', (1 << 20)+1), ('extra_pages', -1),
                          ('page_size', 8192), ('private_frame', 47), ('task', 'unknown')]:
            self.assertEqual(self.decision(**{attr: bad}), ('blocked', 'incompatible'))
        self.assertEqual(self.decision(allow_experiment=False), ('tables', 'disabled'))

    def test_resources_and_support(self):
        self.assertEqual(self.decision(extra_pages=21), ('tables', 'mapping'))
        self.assertEqual(self.decision(task='histogram', chunk=16384, extra_pages=6, private_frame=6191),
                         ('tables', 'stack'))
        self.assertEqual(self.decision(task='histogram', chunk=16384, extra_pages=6, private_frame=6192),
                         ('lanes', 'resident'))
        self.model['paired']['training']['ci_record']['tables']['wins'] = 17
        self.assertEqual(self.decision(), ('tables', 'support'))

    def test_cold_and_small(self):
        self.assertEqual(self.decision(resident=False), ('tables', 'cold-unknown'))
        self.assertEqual(self.decision({'paired': 10**9}, resident=False), ('tables', 'cold-cost'))
        self.assertEqual(self.decision({'paired': 1}, resident=False), ('tables', 'offline-review'))
        self.assertEqual(self.decision(chunk=255), ('tables', 'small'))
        self.raw = self.raw[:4096]
        self.assertEqual(self.decision(), ('tables', 'overhead'))

    def test_missing_misrouted_and_uncharged_samples(self):
        original = json.loads((HERE/'results.json').read_bytes())
        verify_samples(original)
        for change in (lambda r: r.pop(), lambda r: r.reverse(),
                       lambda r: r[4].__setitem__(4, 0),
                       lambda r: r[0].__setitem__(3, 'lanes'),
                       lambda r: r[3][-1].__setitem__(-1, 0)):
            record = deepcopy(original)
            change(record['samples'])
            with self.assertRaises(ValueError):
                verify_samples(record)


if __name__ == '__main__':
    unittest.main()
