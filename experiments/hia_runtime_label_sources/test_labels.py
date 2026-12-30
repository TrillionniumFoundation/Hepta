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
from samples import BAD


class Checks(unittest.TestCase):
    def setUp(self):
        self.rows = deepcopy(records)
        self.events = {r['index']: r['checks'] for r in self.rows}

    def test_complete(self):
        summary = audit(self.rows, sources)
        self.assertEqual(summary['positive_calls_by_index'], {283: 5, 396: 5, 416: 5})
        self.assertEqual(summary['roles'], dict(positive=15, reject=3, handoff=31))
        self.assertEqual(summary['distinct_positive_histories'], 15)
        self.assertEqual(summary['self_contained_positive_calls'], 5)

    def test_header(self):
        self.assertTrue(all(c['result'] == 96 for c in self.events[416][:-1]))
        self.assertTrue(all(c['result'] == 40 for c in self.events[283] if c['role'] == 'positive'))

    def test_bytes(self):
        self.events[416][2]['output'] = self.events[416][1]['output']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_result(self):
        self.events[283][3]['result'] -= 1
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_order(self):
        self.events[396][0]['packet'] = self.events[396][5]['packet']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_wrong_prefix(self):
        self.events[396][0]['workspace'] = self.events[396][1]['workspace']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_missing_sequence(self):
        self.events[283].pop()
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_short(self):
        self.assertTrue(all(events[-1]['result'] == BAD for events in self.events.values()))
        self.events[283][-1]['role'] = 'positive'
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_prior(self):
        self.events[396][1]['prior_state'] = self.events[396][0]['prior_state']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_intermediate(self):
        self.events[283][0]['role'] = 'positive'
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
