"""Offline unit tests for the record model and fixed evidence."""
from argparse import ArgumentParser
from copy import deepcopy
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from compare import fixed, helpers, pages, read
from review import OBSERVED, audit, restore


class Checks(unittest.TestCase):
    def setUp(self):
        self.rows = deepcopy(records)
        self.events = {r['index']: r['checks'] for r in self.rows}

    def test_positive(self):
        summary = audit(self.rows, sources, *support)
        self.assertEqual(summary['positive_calls_by_index'], {513: 4, 538: 2})
        self.assertEqual(summary['roles'], dict(positive=6, handoff=17, dependency=17, control=4, reject=3))
        self.assertEqual(summary['distinct_positive_packets'], 6)

    def test_sparse(self):
        data = b'a'+bytes(8192*2-2)+b'b'
        self.assertEqual(restore(pages(data), len(data)), data)
        self.assertEqual(set(pages(data)), {'0', '12288'})

    def test_offset(self):
        bad = {'1': pages(b'a'*4096)['0']}
        with self.assertRaises(ValueError):
            restore(bad, 8192)

    def test_count(self):
        with self.assertRaises(ValueError):
            restore(pages(b'a'*8192), 4096)

    def test_wrong_result(self):
        self.events[513][0]['result'] -= 1
        with self.assertRaises(ValueError):
            audit(self.rows, sources, *support)

    def test_missing_page(self):
        self.events[513][0]['pages'].pop('0')
        with self.assertRaises(ValueError):
            audit(self.rows, sources, *support)

    def test_replay_order(self):
        calls = self.events[513]
        calls[0], calls[1] = calls[1], calls[0]
        with self.assertRaises(ValueError):
            audit(self.rows, sources, *support)

    def test_extra(self):
        self.events[538].append(self.events[538][0])
        with self.assertRaises(ValueError):
            audit(self.rows, sources, *support)

    def test_handoff(self):
        self.events[513][0]['role'] = 'positive'
        with self.assertRaises(ValueError):
            audit(self.rows, sources, *support)

    def test_changed_prior(self):
        self.events[513][1]['initial'] = self.events[513][0]['initial']
        with self.assertRaises(ValueError):
            audit(self.rows, sources, *support)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    for key in ('ledger', 'prior', 'large', 'chain'):
        parser.add_argument('--'+key, type=Path, required=True)
    args = parser.parse_args()
    support = helpers(args.large, args.chain)
    sources = fixed(args.ledger, args.prior)
    records = read(HERE/'events.jsonl', OBSERVED)
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(Checks)
    if not unittest.TextTestRunner(stream=sys.stdout, verbosity=2).run(suite).wasSuccessful():
        raise SystemExit(1)
