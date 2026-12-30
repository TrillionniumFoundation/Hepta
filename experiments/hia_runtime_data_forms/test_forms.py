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
from samples import History, json_vector


class Checks(unittest.TestCase):
    def setUp(self):
        self.rows = deepcopy(records)
        self.events = {r['index']: r['checks'] for r in self.rows}

    def test_complete(self):
        summary = audit(self.rows, sources)
        self.assertEqual(summary['positive_calls_by_index'],
                         {368: 29, 542: 5, 606: 7, 644: 18, 653: 18})
        self.assertEqual(summary['distinct_new_sources'], 4)
        self.assertEqual(summary['distinct_new_images'], 4)

    def test_byte_positions(self):
        for text, row, col in (('{"样本":}', 1, 11), ('{\n"样":}', 2, 7)):
            _, reply = json_vector(text, 'expected value')
            self.assertEqual(unpack_from('<QQ', reply, 24), (row, col))
        _, reply = json_vector('"ab', 'EOF while parsing a string')
        self.assertEqual(unpack_from('<QQ', reply, 24), (1, 3))

    def test_queues(self):
        h = History()
        h.step(0)
        for k in range(12):
            h.step(1, b'a', bytes([65+k]), 64)
        self.assertEqual((len(h.entries), len(h.arrivals)), (10, 12))
        self.assertEqual(h.step(2, b'a')[1][64:], b'L')
        self.assertEqual((len(h.entries), len(h.arrivals)), (9, 12))
        h.step(4)
        self.assertFalse(any(h.state()))

    def test_unexpected_rejection(self):
        self.events[542][0].update(role='reject', denied=True)
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_missing_output(self):
        self.events[653].pop(3)
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_state_mismatch(self):
        c = self.events[368][5]
        c['prior_state'] = c['state']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_order(self):
        self.events[368].reverse()
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_readback(self):
        c = self.events[368][-1]
        c['readback'] = c['output']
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
