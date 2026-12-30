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
from samples import respond, q, MORE, BAD


class Checks(unittest.TestCase):
    def setUp(self):
        self.rows = deepcopy(records)
        self.events = {r['index']: r['checks'] for r in self.rows}

    def test_complete(self):
        summary = audit(self.rows, sources)
        self.assertEqual(summary['positive_calls_by_index'], {342: 4})
        self.assertEqual(summary['roles'], dict(positive=4, reject=1, handoff=116, dependency=92))
        self.assertEqual(summary['distinct_positive_histories'], 4)

    def test_size(self):
        raw = respond(4, 5, b'abc')
        self.assertEqual(raw[8:64], q(2, 1, 5, 4, 3, 3, 0))
        self.assertEqual(raw[64:], b'abc')

    def test_intermediate(self):
        self.assertEqual(self.events[342][28]['result'], MORE)
        self.events[342][28]['role'] = 'positive'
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
        self.events[343][1]['workspace'] = ''
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_missing_child(self):
        self.events[345].pop()
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_short(self):
        self.assertEqual(self.events[342][-1]['result'], BAD)
        self.events[342][-1]['result'] = 64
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
