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
        self.assertEqual(summary['positive_calls_by_index'], {402: 20})
        self.assertEqual(summary['roles'], dict(positive=20, reject=1, handoff=220, dependency=376))
        self.assertEqual(summary['distinct_positive_histories'], 9)

    def test_both_parents(self):
        positives = [e['case'] for e in self.events[402] if e['role'] == 'positive']
        self.assertEqual(sum(s.startswith('change') for s in positives), 8)
        self.assertEqual(sum(s.startswith('insert') for s in positives), 12)

    def test_intermediate(self):
        self.assertEqual(self.events[402][0]['result'], 0xffffffe8)
        self.events[402][0]['role'] = 'positive'
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_continuation(self):
        self.events[342][7]['prior_state'] = self.events[342][8]['prior_state']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_line_check(self):
        self.events[347][1]['packet'] = self.events[347][0]['packet']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_cache(self):
        self.events[603][3]['output'] = self.events[603][1]['output']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_history(self):
        self.events[368][2]['output'] = self.events[368][1]['output']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_workspace(self):
        self.events[402][5]['workspace'] = self.events[402][4]['workspace']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_missing_child(self):
        self.events[345].pop()
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_short(self):
        self.assertEqual(self.events[402][-1]['result'], BAD)
        self.events[402][-1]['result'] = 64
        with self.assertRaises(ValueError):
            audit(self.rows, sources)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--ledger', type=Path, required=True)
    parser.add_argument('--prior', type=Path, required=True)
    parser.add_argument('--model', type=Path, required=True)
    parser.add_argument('--text', type=Path, required=True)
    args = parser.parse_args()
    sources = fixed(args.ledger, args.prior, args.model, args.text)
    records = read(HERE/'events.jsonl', OBSERVED)
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(Checks)
    if not unittest.TextTestRunner(stream=sys.stdout, verbosity=2).run(suite).wasSuccessful():
        raise SystemExit(1)
