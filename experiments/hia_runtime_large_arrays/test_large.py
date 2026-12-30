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
from samples import BAD, SMALL, target, typed, q
from large import M, parts


class Checks(unittest.TestCase):
    def setUp(self):
        self.rows = deepcopy(records)
        self.events = {r['index']: r['checks'] for r in self.rows}

    def test_complete(self):
        summary = audit(self.rows, sources)
        self.assertEqual(summary['positive_calls_by_index'], {539: 6, 602: 5, 770: 4})
        self.assertEqual(summary['roles'], dict(positive=15, reject=6))
        self.assertEqual(summary['distinct_positive_histories'], 15)
        self.assertEqual(summary['max_workspace'], 96*M)

    def test_fields(self):
        _, result = target(1, '蓝', {'n': 17})
        self.assertEqual(result[64:80], q(160, 35))
        self.assertEqual(result[160:], '{"name":"蓝","arguments":{"n":17}}蓝{"n":17}'.encode())

    def test_order(self):
        request, response = typed(2, {'code': 3, 'message': 'ok'})
        self.assertEqual(request[24:], b'{"message":"ok","code":3}')
        self.assertEqual(response, b'{"code":3,"message":"ok"}')

    def test_packet_limit(self):
        with self.assertRaises(ValueError):
            parts(bytes(65537), b'a', b'b')
        with self.assertRaises(ValueError):
            parts(b'a', bytes(4*M+1), b'b')

    def test_result(self):
        self.events[539][0]['result'] -= 1
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_adapter(self):
        self.events[539][0]['adapter'] = self.events[602][0]['adapter']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_packet(self):
        self.events[539][0]['packet'] = self.events[539][1]['packet']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_output(self):
        self.events[539][0]['output'] = self.events[539][1]['output']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_bad_workspace(self):
        self.events[539][0]['capacity'][1] -= 1
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_rejections(self):
        for i in self.events:
            self.assertEqual([c['result'] for c in self.events[i][-2:]], [BAD, SMALL])
        self.events[539][-1]['role'] = 'positive'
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
