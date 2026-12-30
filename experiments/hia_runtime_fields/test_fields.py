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
from samples import PAIRS, READERS, RENDER, FIELDS, SCALARS, image, object_for, exercise


class Checks(unittest.TestCase):
    def setUp(self):
        self.rows = deepcopy(records)
        self.events = {r['index']: r['checks'] for r in self.rows}

    def test_complete(self):
        summary = audit(self.rows, sources)
        self.assertEqual(summary['roles'], dict(positive=120, reject=57))
        self.assertEqual(summary['new_paths'], 20)
        self.assertEqual(summary['distinct_new_sources'], 17)
        self.assertEqual(summary['unique_source_inputs'], 99)
        for i in READERS:
            self.assertEqual(summary['positive_calls_by_index'][i], 2*len(SCALARS)+len(FIELDS))

    def test_utf8_lengths(self):
        for name, labels in FIELDS:
            raw = image(object_for(name, labels), 100)
            root, size = unpack_from('<QQ', raw, 224)
            self.assertEqual(raw[root:root+size].decode(), name)
            base, count = unpack_from('<QQ', raw, 272)
            self.assertEqual(count, len(labels))
            for item in labels:
                self.assertEqual(base % 8, 0)
                kind, next_record = unpack_from('<QQ', raw, base)
                self.assertEqual(kind, 6)
                offset, size = unpack_from('<QQ', raw, base+32)
                self.assertEqual(raw[offset:offset+size].decode(), item)
                base = next_record
            self.assertEqual(base, 0)

    def test_scalars(self):
        for kind, value in SCALARS:
            raw = image(value, kind)
            self.assertEqual(unpack_from('<QQQ', raw, 8), (len(raw), 128, kind))
            if kind == 1:
                self.assertEqual(raw[192:].rstrip(b'\0').decode(), value)
            else:
                self.assertEqual(unpack_from('<Q', raw, 152), (int(value),))

    def test_pairs(self):
        for a, b in PAIRS:
            self.assertEqual(self.events[a], self.events[b])

    def test_distinguish_report_from_validation(self):
        for i in RENDER:
            a = self.events[i]
            self.assertEqual([e['denied'] for e in a], [False, True]*3+[True])
            self.assertEqual(a[0]['payload'], a[2]['payload'])
            self.assertNotEqual(a[1]['payload'], a[3]['payload'])

    def test_truncated_reader(self):
        def wrong(i, name, raw, n, payload, role):
            return payload[:-1] if i == 222 and name == 'fields-1' else payload
        with self.assertRaises(ValueError):
            exercise(wrong)

    def test_wrong_role(self):
        self.events[223][1].update(role='positive', denied=False)
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_order(self):
        self.events[221].reverse()
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_rejection(self):
        self.events[222][-1]['result'] = 0
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_output(self):
        self.events[489][0]['output'] = self.events[489][0]['payload']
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
