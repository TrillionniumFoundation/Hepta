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
from samples import IDS, info, labels, q, schema, wire


class Checks(unittest.TestCase):
    def setUp(self):
        self.rows = deepcopy(records)
        self.events = {r['index']: r['checks'] for r in self.rows}

    def test_complete(self):
        summary = audit(self.rows, sources)
        self.assertEqual(summary['positive_calls_by_index'], {318: 1, 509: 12, 517: 12})
        self.assertEqual(summary['roles'], dict(positive=25, reject=3, control=35, dependency=4))
        self.assertEqual(summary['distinct_new_sources'], 3)
        self.assertEqual(summary['distinct_new_images'], 3)
        self.assertEqual(summary['distinct_positive_histories'], 25)
        self.assertEqual(summary['self_contained'], list(IDS))
        self.assertEqual(summary['terminal_callback_calls'], 0)

    def test_stable(self):
        self.assertEqual(labels(['青', 'z', '青', 'Z']), (3, q(3)+'青'.encode()+q(1)+b'z'+q(1)+b'Z'))

    def test_constant(self):
        body = wire(info())
        self.assertEqual(len(body), 606)
        self.assertEqual(json.loads(body)['serverInfo'], {'name': 'rmcp', 'version': '3.9.0'})

    def test_array(self):
        p, data = schema(7, [(1, 2), (1, 3), (3, 4), (5, 6), (7, 8)])
        self.assertEqual(p['shards'], [dict(device=7, inode=8)])
        self.assertEqual(data[256:], q(7, 8))
        self.assertEqual(data[56:64], q(1))

    def test_order(self):
        checks = self.events[517][:-1]
        for a, b in zip(checks[::2], checks[1::2]):
            self.assertNotEqual(a['packet'], b['packet'])
            self.assertEqual(a['output'], b['output'])

    def test_continuation(self):
        self.events[509][5]['prior_state'] = self.events[509][0]['prior_state']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_dependency(self):
        self.events[529][0]['role'] = 'positive'
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_missing_child(self):
        self.events[447].pop()
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_rejection(self):
        self.events[318][-1]['result'] = 64
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_output(self):
        self.events[517][0]['output'] = self.events[517][2]['output']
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
