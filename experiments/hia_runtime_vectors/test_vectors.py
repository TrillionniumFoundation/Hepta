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
from dags import GRAPHS, document, encode, enumerate_choices, solve
from stages import PRIMARY


class Checks(unittest.TestCase):
    def setUp(self):
        self.rows = deepcopy(records)
        self.events = {r['index']: r['checks'] for r in self.rows}

    def test_complete(self):
        summary = audit(self.rows, sources)
        self.assertEqual(summary['graphs'], 32)
        self.assertEqual(summary['indices'], PRIMARY)
        self.assertEqual(summary['distinct_new_sources'], 8)
        self.assertEqual(summary['distinct_new_images'], 8)
        self.assertNotIn(667, summary['indices'])

    def test_first_max(self):
        plan, result = solve(GRAPHS['sparse'])
        self.assertEqual(result['states'][0]['action'], 3)
        self.assertEqual(result['exact_tie_state_count'], 1)
        self.assertEqual(unpack_from('<Q', plan, 136)[0], 3)

    def test_near(self):
        _, result = solve(GRAPHS['near'])
        self.assertEqual(result['exact_tie_state_count'], 0)
        self.assertEqual(result['near_tie_state_count'], 1)
        self.assertEqual(result['states'][0]['action'], 1)

    def test_enumeration(self):
        graph = GRAPHS['weighted']
        _, answer = solve(graph)
        self.assertEqual(answer['states'][2]['value'], 1.375)
        self.assertEqual(enumerate_choices(graph, answer), 4)
        answer['states'][2]['q'][0] = 0.0
        with self.assertRaises(ValueError):
            enumerate_choices(graph, answer)

    def test_input_order(self):
        obj = document([[2], [[(1, 0, 2, 0)], 1]])
        import json
        a, b = encode(obj), encode(obj, False)
        self.assertNotEqual(a, b)
        self.assertEqual(json.loads(a[64:]), json.loads(b[64:]))

    def test_unexpected_rejection(self):
        self.events[657][0].update(role='reject', denied=True)
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_missing_output(self):
        self.events[662].pop(3)
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_state_mismatch(self):
        c = self.events[660][5]
        c['prior_state'] = c['state']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_order(self):
        self.events[660].reverse()
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_readback(self):
        c = self.events[660][-1]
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
