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
from samples import control, q, resume


class Checks(unittest.TestCase):
    def setUp(self):
        self.rows = deepcopy(records)
        self.events = {r['index']: r['checks'] for r in self.rows}

    def test_complete(self):
        summary = audit(self.rows, sources)
        self.assertEqual(summary['positive_calls_by_index'], {422: 2, 766: 2})
        self.assertEqual(summary['roles'], dict(positive=4, reject=3, handoff=29, dependency=244, control=4))
        self.assertEqual(summary['distinct_new_sources'], 2)
        self.assertEqual(summary['distinct_positive_histories'], 4)

    def test_handshake(self):
        raw = control(1, b'aabb', start=2)
        self.assertEqual(raw[8:48], q(1, 0, 0, 4, 2))
        self.assertEqual(raw[48:], b'aabb')

    def test_return_length(self):
        body = bytes(97)
        packet = resume(4, 64, body)
        self.assertEqual(packet[24:32], q(64))
        self.assertEqual(packet[88:96], q(97))
        self.assertEqual(packet[96:], body)

    def test_codec(self):
        self.events[756][0]['packet'] = self.events[756][1]['packet']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_nested_value(self):
        self.events[751][0]['packet'] = self.events[751][1]['packet']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_continuation(self):
        self.events[766][5]['prior_state'] = self.events[766][0]['prior_state']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_missing_child(self):
        self.events[746].pop()
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_intermediate(self):
        self.events[754][2]['role'] = 'positive'
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_comparison(self):
        self.events[754][-1]['result'] = 64
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_short(self):
        self.events[422][-1]['result'] = 64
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
