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
from samples import CASES, IDS, child, key_request, q


class Checks(unittest.TestCase):
    def setUp(self):
        self.rows = deepcopy(records)
        self.events = {r['index']: r['checks'] for r in self.rows}

    def test_complete(self):
        summary = audit(self.rows, sources)
        self.assertEqual(summary['positive_calls_by_index'], {i: 2 for i in IDS})
        self.assertEqual(summary['roles'], dict(positive=6, reject=3, handoff=100, dependency=30))
        self.assertEqual(summary['distinct_new_sources'], 3)
        self.assertEqual(summary['distinct_positive_histories'], 6)
        self.assertFalse(summary['self_contained'])

    def test_sequences(self):
        def done(i):
            return [row['payload'] for row in self.events[i] if row['role'] == 'positive']
        self.assertNotEqual(done(31), done(32))
        self.assertEqual(done(32), done(734))

    def test_lengths(self):
        for label, mark in CASES:
            a, b = label.encode(), mark.encode()
            body = key_request(a, b)
            self.assertEqual(body[88:96], q(len(a)+len(b)))
            self.assertEqual(body[160:], a+b)

    def test_versions(self):
        self.assertEqual(child(31, b'a', 9)[104:128], q(9997, 9997, 9998))
        self.assertEqual(child(32, b'a', 9)[104:128], q(20000, 20000, 20000))

    def test_receipt(self):
        self.events[715][0]['packet'] = self.events[715][1]['packet']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_continuation(self):
        self.events[31][4]['prior_state'] = self.events[31][0]['prior_state']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_missing_codec(self):
        self.events[736].pop()
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_intermediate(self):
        self.events[734][12]['role'] = 'positive'
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_rejection(self):
        self.events[32][-1]['result'] = 64
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_output(self):
        self.events[720][0]['output'] = self.events[720][1]['output']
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
