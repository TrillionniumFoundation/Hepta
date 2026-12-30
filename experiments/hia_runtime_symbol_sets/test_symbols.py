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
from samples import IDS, classify, resume, q


class Checks(unittest.TestCase):
    def setUp(self):
        self.rows = deepcopy(records)
        self.events = {r['index']: r['checks'] for r in self.rows}

    def test_complete(self):
        summary = audit(self.rows, sources)
        self.assertEqual(summary['positive_calls_by_index'], {98: 3, 284: 4})
        self.assertEqual(summary['roles'], dict(positive=7, control=8, reject=4, handoff=10, dependency=10))
        self.assertEqual(summary['distinct_new_sources'], 2)
        self.assertEqual(summary['distinct_new_images'], 2)
        self.assertEqual(summary['distinct_positive_invocations'], 7)
        self.assertEqual(summary['terminal_callback_calls'], 4)

    def test_precedence(self):
        self.assertEqual(classify(dict(effect_outcome='unknown', timed_out=True)), 1)
        self.assertEqual(classify(dict(effect_outcome='done', timed_out=True, cancelled=True)), 2)
        self.assertEqual(classify(dict(effect_outcome='done', timed_out=False, cancelled=True)), 3)

    def test_missing(self):
        self.events[545].pop()
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_identity(self):
        header = bytes.fromhex(self.events[284][0]['head'])
        with self.assertRaises(ValueError):
            resume(header.ljust(131072, b'\0'), 5, b'HJSVR002'+q(0, 2, 0)+b'{}')

    def test_empty(self):
        self.events[615][0]['role'] = 'positive'
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_history(self):
        self.events[284][1]['prior_state'] = self.events[284][0]['prior_state']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_reply(self):
        self.events[284][0]['head'] = self.events[284][3]['head']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_marker(self):
        self.events[284][0]['role'] = 'positive'
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_result(self):
        self.events[98][0]['result'] = 0
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_payload(self):
        self.events[545][0]['payload'] = self.events[545][1]['payload']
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
