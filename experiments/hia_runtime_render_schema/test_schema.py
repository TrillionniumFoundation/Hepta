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
from samples import render, envelope, valid, CATALOG


class Checks(unittest.TestCase):
    def setUp(self):
        self.rows = deepcopy(records)
        self.events = {r['index']: r['checks'] for r in self.rows}

    def test_complete(self):
        summary = audit(self.rows, sources)
        self.assertEqual(summary['positive_calls_by_index'], {33: 15, 97: 15, 364: 7})
        self.assertEqual(summary['roles'], dict(positive=37, reject=13))
        self.assertEqual(summary['distinct_new_sources'], 3)
        self.assertEqual(summary['distinct_new_images'], 3)

    def test_size_is_bytes(self):
        packet, expected = render(2, '青', '🙂', False)
        self.assertEqual(unpack_from('<QQ', packet, 16), (3, 4))
        self.assertEqual(json.loads(expected[32:])['source'], '青')
        self.assertEqual(unpack_from('<Q', expected, 16)[0], len(expected)-32)

    def test_opaque_bytes(self):
        self.assertTrue(valid(envelope(b'\xff', 'base64', None)))
        self.assertFalse(valid(envelope(b'item', 'utf8', '')))
        self.assertNotEqual(CATALOG[33], CATALOG[97])

    def test_paired_results(self):
        a, b = self.events[33], self.events[97]
        for x, y in zip(a, b, strict=True):
            self.assertEqual((x['packet'], x['result']), (y['packet'], y['result']))
            self.assertNotEqual(x['initial'], y['initial'])

    def test_wrong_role(self):
        self.events[33][1].update(role='reject', denied=True)
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_catalog(self):
        self.events[97][0]['prior_state'] = self.events[33][0]['prior_state']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_order(self):
        self.events[364].reverse()
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_rejection(self):
        self.events[97][-1]['result'] = 0
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_output(self):
        self.events[364][0]['output'] = self.events[364][0]['payload']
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
