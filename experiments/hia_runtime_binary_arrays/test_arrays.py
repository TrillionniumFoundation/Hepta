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
from samples import CASES, IDS, OLD, PART, request, q


class Checks(unittest.TestCase):
    def setUp(self):
        self.rows = deepcopy(records)
        self.events = {r['index']: r['checks'] for r in self.rows}

    def test_complete(self):
        summary = audit(self.rows, sources)
        self.assertEqual(summary['positive_calls_by_index'], {424: 2, 719: 2, 727: 2, 760: 2,
                                                              746: 4, 763: 4})
        self.assertEqual(summary['roles'], dict(positive=16, reject=6, handoff=404, dependency=48))
        self.assertEqual(summary['distinct_new_sources'], 3)
        self.assertEqual(summary['distinct_positive_histories'], 6)
        self.assertEqual(summary['terminal_callback_calls'], 16)

    def test_headers(self):
        label = '青'.encode()
        packet = request(b'HPUBQ001', label, PART, OLD)
        self.assertEqual(packet[88:96], q(len(packet)-96))
        self.assertEqual(packet[40:64], q(3, 45, len(OLD)))

    def test_two_fragments(self):
        first, second = CASES
        self.assertEqual(first[2], 0)
        self.assertTrue(0 < second[2] < len(second[1]))
        calls = [c for c in self.events[760] if c['role'] == 'positive']
        self.assertEqual([c['case'] for c in calls], ['item0-27-done', 'item1-28-done'])

    def test_duplicate(self):
        self.assertEqual(self.events[424], self.events[719])
        self.assertEqual(self.events[424], self.events[727])

    def test_version(self):
        self.events[765][0]['result'] = 0
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_continuation(self):
        self.events[760][5]['prior_state'] = self.events[760][0]['prior_state']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_missing_child(self):
        self.events[746].pop()
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_intermediate(self):
        self.events[763][1]['role'] = 'positive'
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_rejection(self):
        self.events[760][-1]['result'] = 64
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_output(self):
        self.events[756][0]['output'] = self.events[756][1]['output']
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
