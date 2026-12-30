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
from samples import render, snapshot, utf_state


class Checks(unittest.TestCase):
    def setUp(self):
        self.rows = deepcopy(records)
        self.events = {r['index']: r['checks'] for r in self.rows}

    def test_complete(self):
        summary = audit(self.rows, sources)
        self.assertEqual(summary['positive_calls_by_index'], {610: 31, 621: 7})
        self.assertEqual(summary['roles'], dict(positive=38, reject=8, handoff=178))
        self.assertEqual(summary['distinct_new_sources'], 2)
        self.assertEqual(summary['distinct_new_images'], 2)

    def test_size_is_bytes(self):
        packet, expected = render(2, '青', '🙂')
        self.assertEqual(unpack_from('<QQ', packet, 16), (3, 4))
        self.assertEqual(json.loads(expected[32:])['previous_directory'], '青')
        self.assertEqual(unpack_from('<Q', expected, 16)[0], len(expected)-32)

    def test_utf8(self):
        self.assertEqual(utf_state(2, b'\xe0'), 0xbfa002)
        self.assertEqual(utf_state(2, b'\xed'), 0x9f8002)
        self.assertEqual(utf_state(2, b'\xf0'), 0xbf9003)
        self.assertEqual(utf_state(2, b'\xf4'), 0x8f8003)
        self.assertEqual(utf_state(2, b'\xff'), 2**64-1)
        self.assertEqual(utf_state(5, b'\xff'), 0)

    def test_next_offset(self):
        w = snapshot(2, b'id', 3, 3, b'abc', 1)
        self.assertEqual(w[8192:8195], b'abc')
        self.assertEqual(unpack_from('<QQ', w, 552), (8195, 65536))

    def test_wrong_role(self):
        self.events[610][1].update(role='positive')
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_state_bytes(self):
        c = self.events[610][2]
        c['prior_state'] = c['state']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_order(self):
        self.events[610].reverse()
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_readback(self):
        self.events[610][1]['readback'] = self.events[610][1]['initial']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_output(self):
        self.events[621][0]['output'] = self.events[621][0]['payload']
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
