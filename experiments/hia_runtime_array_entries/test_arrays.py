"""Pure data tests for the byte automata and independent receipt checks."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import review


class Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = review.read(HERE/'events.jsonl', review.OBSERVED)
        # The standalone CLI also validates the real pinned ledger and both prior inventories.
        cls.index = {row['index']: {**row, 'output': row['image']} for row in cls.rows}
        cls.machines = [bytes.fromhex(c['machine_hex']) for row in cls.rows for c in row['checks']
                        if 'machine_hex' in c]

    def check(self, rows):
        return review.verify({}, {}, self.index, rows)

    def test_all(self):
        summary, _ = self.check(self.rows)
        self.assertEqual(summary['new_paths'], 7)
        self.assertEqual(summary['matcher_calls'], 90)
        self.assertEqual((summary['matcher_hits'], summary['matcher_misses']), (30, 60))
        self.assertEqual(summary['roles']['reject'], 7)

    def test_literal(self):
        for expr in ('cat', 'é', 'a+'):
            with self.assertRaises(ValueError):
                review.check(expr, self.machines[0])

    def test_alternate_construction(self):
        # Two distinct regular expressions recognized by the same two-letter range.
        review.check('a|b', self.machines[review.PATTERNS.index('a|b')])
        self.assertEqual(review.hir('a|b'), review.hir('[a-b]'))
        self.assertNotEqual(review.tree('a|b'), review.tree('[a-b]'))

    def test_alphabet(self):
        with self.assertRaises(ValueError):
            review.check('[a-f]', self.machines[review.PATTERNS.index('[0-9]')])

    def test_receipt(self):
        for attr, value in [('output', ''), ('input_bytes', 0), ('role', 'dependency'),
                            ('steps', 0), ('bytes_compared', 4), ('symbol', 'f1')]:
            changed = deepcopy(self.rows)
            changed[0]['checks'][0][attr] = value
            with self.assertRaises(ValueError):
                self.check(changed)

    def test_state(self):
        changed = deepcopy(self.rows)
        next(r for r in changed if r['index'] == 603)['checks'][2]['prior_state'] = ''
        with self.assertRaises(ValueError):
            self.check(changed)

    def test_paths(self):
        with self.assertRaises(ValueError):
            self.check(self.rows[:-1])


if __name__ == '__main__':
    unittest.main()
