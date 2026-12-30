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
        self.assertEqual(summary['positive_calls_by_index'], {269: 6})
        self.assertEqual(summary['roles']['handoff'], 6*19+9)
        self.assertEqual(summary['roles']['reject'], 2)
        self.assertEqual(summary['distinct_positive_histories'], 6)

    def test_unchanged(self):
        self.assertTrue(self.events[269][-2]['denied'])
        self.assertEqual(self.events[269][-2]['case'], 'stale-done')
        self.assertFalse(any(c['case'].startswith('stale-') for c in self.events[259]))
        self.assertFalse(any(c['case'].startswith('stale-') for c in self.events[368]))

    def test_intermediate(self):
        self.assertEqual(self.events[269][0]['result'], 0xffffffe0)
        self.events[269][0]['role'] = 'positive'
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_continuation(self):
        self.events[266][7]['prior_state'] = self.events[266][8]['prior_state']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_line_check(self):
        self.events[395][2]['packet'] = self.events[395][0]['packet']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_cache(self):
        self.events[603][2]['packet'] = self.events[603][1]['packet']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_history(self):
        self.events[368][2]['output'] = self.events[368][1]['output']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_workspace(self):
        self.events[269][5]['workspace'] = self.events[269][4]['workspace']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_missing_child(self):
        self.events[268].pop()
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_short(self):
        self.assertEqual(self.events[269][-1]['result'], BAD)
        self.events[269][-1]['result'] = 64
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
