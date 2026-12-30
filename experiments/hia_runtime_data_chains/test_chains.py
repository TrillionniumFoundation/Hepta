"""Offline, deterministic tests for the replay evidence and reference model."""
from argparse import ArgumentParser
from copy import deepcopy
from pathlib import Path
from struct import unpack_from
import json
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from compare import fixed, read
from review import OBSERVED, audit
from samples import descriptor, message, wire, VERSIONS


class Checks(unittest.TestCase):
    def setUp(self):
        self.rows = deepcopy(records)
        self.events = {r['index']: r['checks'] for r in self.rows}

    def test_complete(self):
        summary = audit(self.rows, sources)
        self.assertEqual(summary['roles'], dict(positive=56, reject=15, dependency=44, handoff=24))
        self.assertEqual(summary['new_paths'], 7)
        self.assertEqual(summary['distinct_new_sources'], 6)
        self.assertEqual(summary['distinct_positive_histories'], 44)
        self.assertEqual(summary['positive_calls_by_index'],
                         {274: 12, 751: 12, 526: 4, 527: 4, 531: 4, 533: 4, 534: 16})

    def test_frame_offsets(self):
        raw, frame = message('initialize', 18, VERSIONS[-1], '青🙂')
        source = json.loads(raw[24:])
        for pos, want in ((64, 'initialize'), (80, '18'), (128, VERSIONS[-1])):
            start, size = unpack_from('<QQ', frame, pos)
            self.assertEqual(frame[start:start+size].decode(), want)
        start, size = unpack_from('<QQ', frame, 176)
        self.assertEqual(json.loads(frame[start:start+size]), source['params'])

    def test_catalog_field_order(self):
        for v in VERSIONS:
            a, b = descriptor(v, '3.4.1'), descriptor(v, '3.4.1', True)
            self.assertEqual(a, b)
            self.assertNotEqual(wire(a), wire(b))
            self.assertNotEqual(a, descriptor(v, '3.9.0'))

    def test_consumer_input(self):
        for e in self.events[534][:-1]:
            i = int(e['case'].split('-')[0])
            parent = next(v for v in self.events[i] if v['case'] == e['case'])
            self.assertEqual(parent['payload'], e['packet'])
            self.assertEqual(parent['role'], 'handoff')

    def test_both_plans(self):
        self.assertEqual(self.events[274], self.events[751])

    def test_stale_state(self):
        self.events[533][2]['prior_state'] = self.events[533][0]['prior_state']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_intermediate(self):
        self.events[531][2].update(role='positive')
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_dependency(self):
        self.events[536][0]['role'] = 'positive'
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_rejection(self):
        self.events[274][-1]['result'] = 0
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_output(self):
        self.events[526][0]['output'] = self.events[526][0]['prefix']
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
