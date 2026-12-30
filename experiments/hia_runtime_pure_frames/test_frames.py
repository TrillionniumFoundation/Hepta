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
from samples import make, rows, word


class Checks(unittest.TestCase):
    def setUp(self):
        self.rows = deepcopy(records)
        self.events = {r['index']: r['checks'] for r in self.rows}

    def test_complete(self):
        summary = audit(self.rows, sources)
        self.assertEqual(summary['positive_calls_by_index'], {248: 32})
        self.assertEqual(summary['roles'], dict(positive=32, reject=4, dependency=96))
        self.assertEqual(summary['distinct_new_sources'], 1)
        self.assertEqual(summary['distinct_new_images'], 1)
        self.assertEqual(summary['distinct_positive_inputs'], 32)
        self.assertEqual(summary['distinct_frames'], 16)
        self.assertEqual(summary['distinct_reports'], 16)

    def test_position(self):
        packets, req, hit, query = make(True, 1, 3)
        self.assertIsInstance(json.loads(packets[0]), dict)
        self.assertIsInstance(json.loads(packets[1]), list)
        self.assertEqual(word(req, 24), len(req)-128)
        self.assertEqual(query, {'line': 2, 'column': 6})
        self.assertEqual(hit['generated'], {'line': 2, 'column': 5})
        self.assertEqual(hit['original']['column'], 1)
        self.assertEqual(hit['original']['line'], 2)
        self.assertIn('🙂', hit['original']['source'])
        self.assertEqual(rows(3, hit), [hit])

    def test_no_resolved_files(self):
        _, _, hit, _ = make(False, 0, 1)
        src, = rows(1, hit)
        self.assertFalse(src['source_opened'] or src['url_resolved'])
        self.assertEqual(src['section_pointer'], '')

    def test_dependency(self):
        self.events[238][1]['role'] = 'positive'
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_ledger(self):
        self.rows[-1]['image'] = self.rows[0]['image']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_budget(self):
        self.events[242][0]['vm_resources']['peak_bytes'] = 1 << 24
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_wrong_packet(self):
        self.events[248][0]['packet'] = self.events[248][1]['packet']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_wrong_report(self):
        self.events[247][0]['frame'] = self.events[247][2]['frame']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_rejection(self):
        self.events[248][-1]['result'] = 0
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_omitted(self):
        self.events[229].pop()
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
