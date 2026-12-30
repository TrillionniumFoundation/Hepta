"""Read-only receipt and data-layout regressions. Never load image bytes."""
from argparse import ArgumentParser
from copy import deepcopy
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from compare import PORTABLE, fixed, read, adapter, digest
from review import OBSERVED, audit
from samples import descriptor, header, STATE


class Checks(unittest.TestCase):
    def setUp(self):
        self.rows = deepcopy(records)
        self.calls = {r['index']: r['checks'] for r in self.rows}

    def test_replay(self):
        facts = audit(self.rows, sources, portable)
        self.assertEqual(facts['roles'], dict(positive=24, control=2, reject=37))
        self.assertEqual(facts['calls'], 63)
        self.assertEqual(facts['distinct_new_sources'], 7)
        self.assertFalse(facts['packed_images_executed'])

    def test_headers(self):
        for i in (270, 285, 605, 774, 671):
            packet, size, _, state = descriptor(i, 0)
            self.assertEqual(len(state), STATE)
            self.assertEqual(len(header(size)), 176)
            self.assertEqual(int.from_bytes(header(size)[96:104], 'little'), size)
            self.assertEqual(digest(packet), self.calls[i][0]['packet'])
            self.assertEqual(digest(state), self.calls[i][0]['state'])

    def test_state(self):
        row = self.calls[540]
        self.assertTrue(all(c['state'] == d['init'] for c, d in zip(row, row[1:])))
        self.assertEqual(row[0]['packet'], row[3]['packet'])
        self.assertNotEqual(row[0]['state'], row[3]['state'])
        self.assertEqual(row[4]['packet'], row[5]['packet'])
        self.assertNotEqual(row[4]['output'], row[5]['output'])
        self.assertEqual(row[-1]['init'], row[-1]['state'])

    def test_legacy(self):
        for a, b in zip(self.calls[285], self.calls[774]):
            self.assertEqual(a['packet'], b['packet'])
            if a['role'] == 'positive':
                self.assertEqual(a['result'] - b['result'], 160)

    def test_nested(self):
        with self.assertRaises(ValueError):
            descriptor(664, 0, bytes(856377))
        for slot in (0, 3):
            self.assertEqual(self.calls[671][slot]['result'], 856378)
            self.assertEqual(self.calls[664][slot]['result'], 1648234)

    def test_limits(self):
        a, b = bytes(2**21), bytes(4096)
        driver = adapter()
        self.assertEqual(sum(map(len, driver.parts(a, a, b))), 96+len(a)*2+len(b))
        for xs in ((a+b, a, b), (a, a+b, b), (a, a, b+b), (b'', a, b)):
            with self.assertRaises(ValueError):
                driver.parts(*xs)

    def test_prior_state(self):
        self.calls[540][3]['init'] = self.calls[540][0]['init']
        with self.assertRaises(ValueError):
            audit(self.rows, sources, portable)

    def test_output(self):
        self.calls[664][3]['output'] = self.calls[664][0]['output']
        with self.assertRaises(ValueError):
            audit(self.rows, sources, portable)

    def test_role(self):
        self.calls[270][1]['role'] = 'positive'
        with self.assertRaises(ValueError):
            audit(self.rows, sources, portable)

    def test_short(self):
        self.calls[774].pop()
        with self.assertRaises(ValueError):
            audit(self.rows, sources, portable)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    for key in ('ledger', 'prior', 'portable'):
        parser.add_argument('--'+key, type=Path, required=True)
    args = parser.parse_args()
    sources = fixed(args.ledger, args.prior)
    records = read(HERE/'events.jsonl', OBSERVED)
    portable = read(args.portable, PORTABLE)
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(Checks)
    if not unittest.TextTestRunner(stream=sys.stdout, verbosity=2).run(suite).wasSuccessful():
        raise SystemExit(1)
