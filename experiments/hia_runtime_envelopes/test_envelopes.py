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
from samples import SDK, ping, hints, exercise


class Checks(unittest.TestCase):
    def setUp(self):
        self.rows = deepcopy(records)
        self.events = {r['index']: r['checks'] for r in self.rows}

    def test_complete(self):
        summary = audit(self.rows, sources)
        self.assertEqual(summary['roles'], dict(positive=75, reject=10))
        self.assertEqual(summary['new_paths'], 10)
        self.assertEqual(summary['distinct_new_sources'], 10)
        self.assertEqual(summary['unique_source_inputs'], 75)

    def test_hint_text(self):
        raw, actual = hints('蓝', ['a', '🙂'])
        self.assertEqual(actual.decode(), '蓝\n\n⚠️ a\n⚠️ 🙂\n')
        self.assertEqual(unpack_from('<Q', raw, 8)[0], len('蓝'.encode()))
        self.assertEqual(hints('title', [])[1], b'title')
        self.assertNotEqual(hints('', [''])[1], hints('', [])[1])

    def test_ping_token(self):
        for value in (0, 27, '蓝🙂'):
            raw, expected = ping(value, False)
            self.assertEqual(json.loads(raw[24:])['id'], value)
            offset, size = unpack_from('<QQ', expected, 80)
            self.assertEqual(json.loads(expected[offset:offset+size]), value)
            self.assertEqual(expected[offset+size:], b'{}')

    def test_nonempty_params(self):
        a, x = ping(27, False)
        b, y = ping(27, True)
        self.assertNotEqual(a, b)
        self.assertEqual(x, y)

    def test_sdk(self):
        first, second = (self.events[i] for i in SDK)
        for a, b in zip(first, second, strict=True):
            for k in ('packet', 'result', 'output', 'role'):
                self.assertEqual(a[k], b[k])

    def test_handoff(self):
        def wrong(i, name, raw, n, payload, role):
            return payload[:-1] if i == 480 else payload
        with self.assertRaises(ValueError):
            exercise(wrong)

    def test_wrong_role(self):
        self.events[520][1].update(role='reject', denied=True)
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_order(self):
        self.events[480].reverse()
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_rejection(self):
        self.events[370][-1]['result'] = 0
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_output(self):
        self.events[196][0]['output'] = self.events[196][0]['payload']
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
