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
from samples import catalog, envelope, projection, render, result, valid


class Checks(unittest.TestCase):
    def setUp(self):
        self.rows = deepcopy(records)
        self.events = {r['index']: r['checks'] for r in self.rows}

    def test_complete(self):
        summary = audit(self.rows, sources)
        self.assertEqual(summary['positive_calls_by_index'], {100: 3, 437: 3, 441: 12, 447: 12, 769: 12})
        self.assertEqual(summary['roles'], dict(positive=42, reject=9, dependency=2))
        self.assertEqual(summary['distinct_new_sources'], 5)
        self.assertEqual(summary['distinct_new_images'], 5)
        self.assertEqual(summary['distinct_positive_inputs'], 42)

    def test_titles(self):
        old = json.loads(render(catalog(100, 0)))['tools']
        new = json.loads(render(catalog(437, 0)))['tools']
        self.assertEqual(len(old), 11)
        self.assertEqual(old, new[:-1])
        self.assertEqual(new[-1]['title'], 'HIA SLOT STATUS')
        self.assertIn('图形', json.loads(render(catalog(437, 1)))['tools'][-1]['description'])

    def test_nullable(self):
        wire = render(catalog(437, 2))
        self.assertNotEqual(projection(wire, 2), projection(wire, 3))
        self.assertIn(b'"anyOf"', projection(wire, 3))
        self.assertNotIn(b'"anyOf"', projection(wire, 2))

    def test_result(self):
        body = render(catalog(100, 1))[:-1]
        head, tail, packet = result(2, body)
        self.assertEqual(int.from_bytes(packet[16:24], 'little'), len(tail))
        self.assertEqual(json.loads(head+packet[32:])['result'], json.loads(body))
        self.assertFalse(valid(envelope(body, 'base64', '')))

    def test_descriptor_dependency(self):
        self.events[529][0].update(role='positive')
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_body(self):
        self.events[447][0]['payload'] = self.events[447][1]['payload']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_packet(self):
        self.events[441][0]['packet'] = self.events[441][2]['packet']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_rejection(self):
        self.events[441][-1]['result'] = 0
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_error_is_not_success(self):
        self.events[447][-2].update(role='positive', denied=False)
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_omitted(self):
        self.events[100].pop()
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
