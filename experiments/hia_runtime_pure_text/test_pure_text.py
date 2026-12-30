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
from samples import CASES, q, source
from observe import STATE, WINDOWS, describe, split


class Checks(unittest.TestCase):
    def setUp(self):
        self.rows = deepcopy(records)
        self.events = {r['index']: r['checks'] for r in self.rows}

    def test_complete(self):
        summary = audit(self.rows, sources)
        self.assertEqual(summary['positive_calls_by_index'], {595: 4})
        self.assertEqual(summary['roles'], dict(positive=4, reject=1, handoff=83, dependency=12))
        self.assertEqual(summary['distinct_positive_histories'], 4)
        self.assertEqual(summary['native_runs'], 188)

    def test_counts(self):
        for label, text, _ in CASES:
            raw = source(label.encode(), text.encode())
            self.assertEqual(raw[56:64], q(len(raw)-64))
            self.assertEqual(raw[40:48], q(len(text.encode())))

    def test_split(self):
        buf = bytearray(STATE)
        for j in (0, 4095, 4096, WINDOWS[1][0]-1, WINDOWS[1][0], STATE-1):
            buf[j] = 1
        data, ranges = split(b'abc', buf)
        self.assertEqual(len(ranges), 3)
        self.assertEqual(sum(ranges[-1]), STATE)
        self.assertEqual(data[:3], b'abc')

    def test_span(self):
        with self.assertRaises(ValueError):
            describe(1, 0, [[STATE-1, 2]])

    def test_request(self):
        self.events[736][1]['packet'] = self.events[736][4]['packet']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_field(self):
        self.events[736][0]['opaque'] = self.events[736][1]['opaque']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_continuation(self):
        self.events[595][5]['prior_state'] = self.events[595][0]['prior_state']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_output(self):
        self.events[595][20]['output'] = self.events[595][19]['output']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_missing_window(self):
        self.events[595][1]['parts'].pop()
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_short(self):
        self.events[595][-1]['result'] = 64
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
