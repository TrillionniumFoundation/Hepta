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
        self.assertEqual(summary['positive_calls_by_index'], {321: 6, 362: 6})
        self.assertEqual(summary['roles'], dict(positive=12, control=12, reject=2, handoff=232, dependency=6))
        self.assertEqual(summary['distinct_positive_histories'], 12)
        self.assertEqual(summary['self_contained_positive_calls'], 0)

    def test_header(self):
        self.assertTrue(all(c['result'] == 96 for c in self.events[416]))
        self.assertTrue(all(c['result'] == 40 for c in self.events[321] if c['role'] == 'positive'))

    def test_bytes(self):
        self.events[416][2]['output'] = self.events[416][1]['output']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_result(self):
        self.events[321][3]['result'] -= 1
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_order(self):
        self.events[362][0]['packet'] = self.events[362][18]['packet']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_wrong_prefix(self):
        self.events[362][0]['workspace'] = self.events[362][1]['workspace']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_missing_sequence(self):
        self.events[321].pop()
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_short(self):
        self.assertTrue(all(self.events[i][-1]['result'] == BAD for i in (321, 362)))
        self.events[321][-1]['role'] = 'positive'
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_prior(self):
        self.events[362][1]['prior_state'] = self.events[362][0]['prior_state']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_intermediate(self):
        self.events[321][0]['role'] = 'positive'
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
