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
from samples import PAIRS, TYPED, codec, variants, exercise


class Checks(unittest.TestCase):
    def setUp(self):
        self.rows = deepcopy(records)
        self.events = {r['index']: r['checks'] for r in self.rows}

    def test_complete(self):
        summary = audit(self.rows, sources)
        self.assertEqual(summary['roles'], dict(positive=155, reject=25))
        self.assertEqual(summary['new_paths'], 19)
        self.assertEqual(summary['unique_source_inputs'], 105)
        self.assertEqual(summary['distinct_new_sources'], 15)
        self.assertEqual(summary['distinct_new_images'], 15)
        for i in TYPED:
            self.assertEqual(summary['positive_calls_by_index'][i], len(list(variants())))

    def test_decoder(self):
        self.assertEqual(codec(b'AP8=')[64:], b'\x00\xff')
        self.assertEqual(unpack_from('<Q', codec(b'YQ='), 8), (3,))
        self.assertEqual(codec(b'YQ=')[64:], b'Incorrect padding')

    def test_pairs(self):
        for a, b in PAIRS:
            self.assertEqual(self.events[a], self.events[b])

    def test_generated_inputs(self):
        for i, events in self.events.items():
            positive = [c['packet'] for c in events if c['role'] == 'positive']
            self.assertEqual(len(positive), len(set(positive)), i)
            self.assertTrue(events[-1]['denied'], i)

    def test_nested_bytes(self):
        def wrong(i, name, raw, n, payload, role):
            return payload[:-1] if i == 265 else payload
        with self.assertRaises(ValueError):
            exercise(wrong)

    def test_round_trip(self):
        def wrong(i, name, raw, n, payload, role):
            return payload[:-1] if i == 733 else payload
        with self.assertRaises(ValueError):
            exercise(wrong)

    def test_wrong_role(self):
        self.events[620][1].update(role='reject', denied=True)
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_order(self):
        self.events[281].reverse()
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_rejection(self):
        self.events[322][-1]['result'] = 0
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_output(self):
        self.events[408][0]['output'] = self.events[408][0]['payload']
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
