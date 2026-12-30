"""Offline, deterministic tests for the replay evidence and reference model."""
from argparse import ArgumentParser
from copy import deepcopy
from pathlib import Path
import json
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from compare import fixed, read
from review import OBSERVED, audit
from samples import BAD, SMALL, OUT, reference, boundaries, windows


class Checks(unittest.TestCase):
    def setUp(self):
        self.rows = deepcopy(records)
        self.events = {r['index']: r['checks'] for r in self.rows}

    def test_complete(self):
        summary = audit(self.rows, sources)
        self.assertEqual(summary['positive_calls_by_index'], {781: 93})
        self.assertEqual(summary['roles'], dict(positive=93, reject=3, control=1))
        self.assertEqual(summary['distinct_positive_histories'], 93)
        self.assertEqual(summary['code_points_sampled'], 46849)
        self.assertEqual(summary['boundary_points'], 3192)
        self.assertEqual(summary['checked_ranges'], 909)

    def test_windows(self):
        _, ranges = reference()
        starts = windows(ranges)
        self.assertEqual(len(starts), 92)
        points = {p for a in starts for p in range(a, a+OUT)}
        self.assertTrue(boundaries(ranges) <= points)
        self.assertTrue({0, 0xd7ff, 0xd800, 0xdfff, 0xe000, 0x10ffff} <= points)

    def test_unicode(self):
        expected, _ = reference()
        self.assertEqual([expected.count(n) for n in [0, 15, 16]], [157476, 954588, 2048])
        for ch in '"\\\x00\x7f\u0301\u2028\ufeff\ue000':
            self.assertEqual(expected[ord(ch)], 15)
        for ch in ' AZ示例😀':
            self.assertEqual(expected[ord(ch)], 0)
        self.assertEqual(expected[0xd800:0xe000], bytes([16])*2048)

    def test_result(self):
        self.events[781][8]['result'] -= 1
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_packet(self):
        self.events[781][0]['packet'] = self.events[781][1]['packet']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_altered_out(self):
        self.events[781][2]['output'] = self.events[781][0]['output']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_zero_workspace(self):
        self.events[781][-5]['work_changed'] = 1
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_missing(self):
        self.events[781].pop()
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_control(self):
        self.assertEqual(self.events[781][-4]['result'], 0)
        self.events[781][-4]['role'] = 'positive'
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_rejections(self):
        self.assertEqual([c['result'] for c in self.events[781][-3:]], [BAD, BAD, SMALL])
        self.events[781][-1]['result'] = BAD
        with self.assertRaises(ValueError):
            audit(self.rows, sources)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--ledger', type=Path, required=True)
    parser.add_argument('--prior', type=Path, required=True)
    args = parser.parse_args()
    sources = fixed(args.ledger, args.prior)
    records = read(HERE/'events.jsonl', OBSERVED)
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(Checks)
    if not unittest.TextTestRunner(stream=sys.stdout, verbosity=2).run(suite).wasSuccessful():
        raise SystemExit(1)
