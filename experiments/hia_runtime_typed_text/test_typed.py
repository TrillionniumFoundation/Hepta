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
from samples import CALL, IDS, MORE, WORDS, listing, mark


class Checks(unittest.TestCase):
    def setUp(self):
        self.rows = deepcopy(records)
        self.events = {r['index']: r['checks'] for r in self.rows}

    def test_complete(self):
        summary = audit(self.rows, sources)
        self.assertEqual(summary['positive_calls_by_index'], {260: 4, 343: 4, 593: 4})
        self.assertEqual(summary['roles'], dict(positive=12, reject=12, dependency=56,
                                                 control=12, handoff=16))
        self.assertEqual(summary['distinct_new_sources'], 3)
        self.assertEqual(summary['distinct_new_images'], 3)
        self.assertEqual(summary['distinct_positive_inputs'], 12)

    def test_headers_and_control(self):
        self.assertEqual(len(set(CALL.values())), 3)
        for i in IDS:
            steps = [c for c in self.events[i] if c['role'] in ('handoff', 'control')]
            self.assertEqual({c['result'] for c in steps}, {MORE})
            completed = [c for c in self.events[i] if c['role'] == 'positive']
            self.assertEqual(len(completed), len(WORDS))
            self.assertTrue(all(c['output_changed'] > 32 for c in completed))
            if i in (343, 593):
                self.assertEqual({c['result'] for c in completed}, {32})

    def test_line_label(self):
        self.assertEqual(mark(1, b'one'), b'1:6b')
        self.assertTrue(listing('表格\n'.encode())[0].endswith('|表格'.encode()))

    def test_child(self):
        self.events[600][1]['packet'] = self.events[600][0]['packet']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_sequence(self):
        self.events[260][1]['workspace'] = self.events[260][0]['workspace']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_prior(self):
        self.events[343][2]['prior_state'] = self.events[343][0]['prior_state']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_omission(self):
        self.events[593].pop(1)
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_handoff(self):
        self.events[343][0]['role'] = 'positive'
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_rejection(self):
        self.events[593][-1]['result'] = 0
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_output(self):
        self.events[260][3]['output'] = self.events[260][0]['output']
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
