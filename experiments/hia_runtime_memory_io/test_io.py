"""Offline, deterministic tests for the replay evidence and reference model."""
from argparse import ArgumentParser
from copy import deepcopy
from pathlib import Path
from struct import unpack_from
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from compare import fixed, read
from review import OBSERVED, audit
from samples import decode_oracle, intermediate, offset, typed


class Checks(unittest.TestCase):
    def setUp(self):
        self.rows = deepcopy(records)
        self.events = {r['index']: r['checks'] for r in self.rows}

    def test_complete(self):
        summary = audit(self.rows, sources)
        self.assertEqual(summary['positive_calls_by_index'],
                         {690: 14, 691: 37, 694: 9, 695: 14, 700: 15, 704: 37, 709: 9})
        self.assertEqual(summary['roles'], dict(positive=135, reject=43, dependency=116))
        self.assertEqual(summary['distinct_new_sources'], 7)
        self.assertEqual(summary['distinct_new_images'], 7)

    def test_signed_boundaries(self):
        for x, valid in ((-(2**63)-6, False), (-(2**63)-5, True),
                         (2**63-6, True), (2**63-5, False)):
            _, data, role = offset(709, x, typed(x, str(x)), 5)
            self.assertEqual(role, 'positive' if valid else 'reject')
            if valid:
                self.assertEqual(unpack_from('<q', data, 16)[0], x+5)
            else:
                self.assertTrue(data[64:].startswith(b'OverflowError: '))

    def test_escapes(self):
        self.assertEqual(intermediate('青\n🙂', ''), '"青\\u000a🙂"')
        self.assertEqual(decode_oracle('YQ==')[64:], b'a')
        self.assertEqual(decode_oracle('YQ=')[64:], b'Error: Incorrect padding')

    def test_count_dependency_as_new(self):
        self.events[687][0].update(role='positive')
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_unexpected_rejection(self):
        self.events[694][0].update(role='reject', denied=True)
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_missing_output(self):
        self.events[700].pop(3)
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_handoff_mismatch(self):
        c = self.events[690][5]
        c['initial'] = c['output']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_order(self):
        self.events[691].reverse()
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_output_mismatch(self):
        c = self.events[704][5]
        c['output'] = c['prefix']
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
