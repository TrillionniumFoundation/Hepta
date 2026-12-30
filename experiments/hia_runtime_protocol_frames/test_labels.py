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
from samples import BAD


class Checks(unittest.TestCase):
    def setUp(self):
        self.rows = deepcopy(records)
        self.events = {r['index']: r['checks'] for r in self.rows}

    def test_complete(self):
        summary = audit(self.rows, sources)
        self.assertEqual(summary['positive_calls_by_index'], {254: 48, 256: 48})
        self.assertEqual(summary['roles'], dict(positive=96, reject=4))
        self.assertEqual(summary['distinct_positive_histories'], 96)

    def test_pair(self):
        for key in ('packet', 'output', 'payload', 'result'):
            left, right = ([r[key] for r in self.events[i]] for i in (254, 256))
            self.assertEqual(left, right)
            if key == 'output':
                self.assertEqual(len(set(left[:-2])), 24)
            elif key == 'packet':
                self.assertEqual(len(set(left[:-2])), 48)

    def test_bytes(self):
        from samples import expected
        self.assertEqual(expected('示例/蓝/'.encode())[32:], '示例/.octofs_tmp_蓝.tmp'.encode())

    def test_result(self):
        self.events[254][8]['result'] -= 1
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_packet(self):
        self.events[256][0]['packet'] = self.events[256][1]['packet']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_altered_out(self):
        self.events[254][2]['output'] = self.events[254][0]['output']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_truncated(self):
        self.events[256].pop()
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_empty_leaf(self):
        from samples import expected
        with self.assertRaises(ValueError):
            expected(b'')

    def test_short(self):
        self.assertEqual(self.events[254][-2]['result'], BAD)
        self.events[254][-2]['role'] = 'positive'
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_extra(self):
        self.assertEqual(self.events[256][-1]['result'], BAD)
        self.events[256][-1]['result'] = 32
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
