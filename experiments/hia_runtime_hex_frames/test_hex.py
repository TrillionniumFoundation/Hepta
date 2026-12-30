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
from samples import IDS, OUTPUT, STATE, WINDOWS, fixture, start, frame, supply, result
from compare import MAX, split


class Checks(unittest.TestCase):
    def setUp(self):
        self.rows = deepcopy(records)
        self.events = {r['index']: r['checks'] for r in self.rows}

    def test_complete(self):
        summary = audit(self.rows, sources)
        self.assertEqual(summary['native_invocations'], 60)
        self.assertEqual(summary['roles'], dict(positive=2, reject=2, handoff=2))
        self.assertEqual(summary['distinct_new_sources'], 2)
        self.assertEqual(summary['distinct_new_images'], 2)
        self.assertEqual(summary['terminal_callback_calls'], 2)

    def test_windows(self):
        offset = 0
        for anchor, width in WINDOWS:
            self.assertEqual(anchor, offset)
            self.assertLessEqual(width+OUTPUT+4, MAX)
            offset += width
        self.assertEqual(offset, STATE)

    def test_inputs(self):
        self.assertNotEqual(fixture(780), fixture(782))
        for i in IDS:
            data = fixture(i)
            w = supply(frame(i, data), data)
            self.assertNotEqual(w, start())
            self.assertEqual(result(w, data)[256:256+len(data)], bytes(len(data)))

    def test_ranges(self):
        wire, spans = split(b'ab', start())
        self.assertEqual(len(wire), 4098)
        self.assertEqual(spans, [[STATE-4096, 4096]])

    def test_identity(self):
        self.rows[0]['image'] = self.rows[1]['image']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_missing_slice(self):
        self.events[780][0]['parts'].pop()
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_order(self):
        self.events[780][0]['parts'].reverse()
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_descriptor(self):
        parts = self.events[780][0]['parts']
        parts[0]['descriptor'] = parts[1]['descriptor']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_nonterminal(self):
        self.events[780][0]['role'] = 'positive'
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_callback(self):
        self.events[780][1]['prior_state'] = self.events[780][0]['state']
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
