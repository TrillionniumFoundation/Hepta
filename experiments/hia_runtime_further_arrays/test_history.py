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
        self.assertEqual(summary['positive_calls_by_index'], {625: 8})
        self.assertEqual(summary['roles'], dict(positive=8, reject=5, handoff=128, dependency=364))
        self.assertEqual(summary['distinct_positive_histories'], 8)
        self.assertEqual(summary['self_contained_positive_calls'], 0)

    def test_abi(self):
        self.assertTrue(all(c['symbol'] == 'f16' for c in self.events[397]))
        for i in (399, 402, 603):
            self.assertTrue(all(c['symbol'] == 'f0' for c in self.events[i]))

    def test_bytes(self):
        self.events[603][5]['output'] = self.events[603][3]['output']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_result(self):
        self.events[625][3]['result'] -= 1
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_order(self):
        self.events[402][0]['packet'] = self.events[402][11]['packet']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_wrong_prefix(self):
        self.events[402][0]['workspace'] = self.events[402][1]['workspace']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_missing_sequence(self):
        self.events[368].pop()
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_short(self):
        self.assertEqual(self.events[625][-1]['result'], BAD)
        self.events[625][-1]['role'] = 'positive'
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_prior(self):
        self.events[402][1]['prior_state'] = self.events[402][0]['prior_state']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_intermediate(self):
        self.events[625][0]['role'] = 'positive'
        with self.assertRaises(ValueError):
            audit(self.rows, sources)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--ledger', type=Path, required=True)
    parser.add_argument('--prior', type=Path, required=True)
    parser.add_argument('--model', type=Path, required=True)
    args = parser.parse_args()
    sources = fixed(args.ledger, args.prior, args.model)
    records = read(HERE/'events.jsonl', OBSERVED)
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(Checks)
    if not unittest.TextTestRunner(stream=sys.stdout, verbosity=2).run(suite).wasSuccessful():
        raise SystemExit(1)
