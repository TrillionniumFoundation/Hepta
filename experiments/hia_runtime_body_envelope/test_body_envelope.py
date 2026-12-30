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
from samples import CASES, IDS, envelope, q, resume


class Checks(unittest.TestCase):
    def setUp(self):
        self.rows = deepcopy(records)
        self.events = {r['index']: r['checks'] for r in self.rows}

    def test_complete(self):
        summary = audit(self.rows, sources)
        self.assertEqual(summary['positive_calls_by_index'], {744: 2})
        self.assertEqual(summary['roles'], dict(positive=2, reject=1, handoff=10, dependency=46))
        self.assertEqual(summary['distinct_new_sources'], 1)
        self.assertEqual(summary['distinct_new_images'], 1)
        self.assertEqual(summary['distinct_positive_histories'], 2)

    def test_header_length(self):
        for labels in CASES:
            raw = envelope(*(x.encode() for x in labels))
            self.assertEqual(raw[88:96], q(len(raw)-176))

    def test_return_length(self):
        body = bytes(80)
        packet = resume(4, 64, body)
        self.assertEqual(packet[24:32], q(64))
        self.assertEqual(packet[88:96], q(80))
        self.assertEqual(packet[96:], body)

    def test_substitution(self):
        self.events[734][0]['packet'] = self.events[734][2]['packet']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_nested_value(self):
        self.events[748][0]['packet'] = self.events[748][-1]['packet']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_continuation(self):
        self.events[744][5]['prior_state'] = self.events[744][0]['prior_state']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_missing_child(self):
        self.events[742].pop()
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_intermediate(self):
        self.events[734][17]['role'] = 'positive'
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_rejection(self):
        self.events[744][-1]['result'] = 64
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_output(self):
        self.events[744][0]['output'] = self.events[744][1]['output']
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
