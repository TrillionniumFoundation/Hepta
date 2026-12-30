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
from samples import Arena, BAD, IDS, WORK, event, q


class Checks(unittest.TestCase):
    def setUp(self):
        self.rows = deepcopy(records)
        self.events = {r['index']: r['checks'] for r in self.rows}

    def test_complete(self):
        summary = audit(self.rows, sources)
        self.assertEqual(summary['positive_calls_by_index'], {661: 6})
        self.assertEqual(summary['roles'], dict(positive=6, reject=1, handoff=42, dependency=30))
        self.assertEqual(summary['distinct_positive_histories'], 6)
        self.assertEqual(summary['indices'], list(IDS))

    def test_envelope(self):
        raw = event(7, b'example')
        self.assertEqual(raw[8:16], q(199))
        self.assertEqual(raw[48:56], q(7))
        self.assertEqual(raw[192:], b'example')

    def test_capacity(self):
        a = Arena('test', None)
        a.slot(1, 128, bytes(range(128)))
        a.slot(1, 180)
        p, cap, size = a.slots[1]
        self.assertEqual((cap, size), (256, 180))
        self.assertEqual(a.data[p:p+128], bytes(range(128)))
        with self.assertRaises(ValueError):
            a.write(WORK[661], b'a')

    def test_request(self):
        self.events[663][0]['packet'] = self.events[663][1]['packet']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_numerical_solution(self):
        self.events[666][1]['output'] = self.events[666][0]['output']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_continuation(self):
        self.events[661][5]['prior_state'] = self.events[661][0]['prior_state']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_scratch(self):
        self.events[661][3]['state'] = self.events[661][4]['state']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_missing_child(self):
        self.events[665].pop()
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_intermediate(self):
        self.events[661][3]['role'] = 'positive'
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_short(self):
        self.assertEqual(self.events[661][-1]['result'], BAD)
        self.events[661][-1]['result'] = 64
        with self.assertRaises(ValueError):
            audit(self.rows, sources)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--ledger', type=Path, required=True)
    parser.add_argument('--prior', type=Path, required=True)
    parser.add_argument('--model', type=Path, required=True)
    parser.add_argument('--vectors', type=Path, required=True)
    args = parser.parse_args()
    sources = fixed(args.ledger, args.prior, args.model, args.vectors)
    records = read(HERE/'events.jsonl', OBSERVED)
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(Checks)
    if not unittest.TextTestRunner(stream=sys.stdout, verbosity=2).run(suite).wasSuccessful():
        raise SystemExit(1)
