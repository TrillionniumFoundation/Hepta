"""Offline receipt regression tests. Input files are data, not executable modules."""
from argparse import ArgumentParser
from copy import deepcopy
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from receipt_ledger import LEDGER, REMAINING, digest, encode, merge, read, reviewed_positive
from review import NEW, OBSERVED, audit


class Checks(unittest.TestCase):
    def setUp(self):
        self.rows = deepcopy(records)
        self.by_id = {r['index']: r for r in self.rows}

    def test_paired_routes(self):
        summary = audit(ledger, self.rows)
        self.assertEqual(summary['positive_calls_by_index'], {259: 7, 266: 9, 772: 7, 773: 9})
        self.assertEqual(summary['route_outcomes']['current'], summary['route_outcomes']['history'])

    def test_parent_requires_child(self):
        self.by_id[394]['checks'].pop(0)
        with self.assertRaises(ValueError):
            audit(ledger, self.rows)

    def test_payload_requires_matching_label(self):
        c = self.by_id[266]['checks'][0]
        c['child_output'] = c['child_input']
        with self.assertRaises(ValueError):
            audit(ledger, self.rows)

    def test_stale_is_rejection(self):
        c = next(c for c in self.by_id[266]['checks'] if c['fixture'] == 'current-stale'
                 and c['role'] == 'reject')
        c.update(denied=False, role='positive')
        with self.assertRaises(ValueError):
            audit(ledger, self.rows)

    def test_repeated_paths(self):
        stamp = (OBSERVED, self.rows)
        totals, rest = merge(ledger, base, [stamp, stamp])
        self.assertEqual(len(rest), len(base)-4)
        self.assertEqual(totals['batches'][0]['added'], list(NEW))
        self.assertEqual(totals['batches'][1]['repeated'], list(NEW))
        self.assertEqual(totals['added_distinct_sources'], 2)
        self.assertEqual(totals['remaining_sha256'], digest(encode(rest)))

    def test_measured_alias_only(self):
        new = [self.by_id[259]]
        totals, rest = merge(ledger, base, [(digest(encode(new)), new)])
        self.assertEqual(totals['added_paths'], 1)
        self.assertIn(772, {r['index'] for r in rest})

    def test_identity(self):
        for k in ('source', 'core', 'path', 'image'):
            row = dict(self.by_id[259])
            row[k] = self.by_id[266][k]
            with self.subTest(field=k), self.assertRaises(ValueError):
                merge(ledger, base, [(digest(encode([row])), [row])])

    def test_controls_excluded(self):
        row = self.by_id[266]
        row['checks'] = [c for c in row['checks'] if c['role'] != 'positive']
        self.assertFalse(reviewed_positive(row))
        self.assertFalse(reviewed_positive(self.by_id[265]))
        row['checks'][0]['role'] = 'positive'
        with self.assertRaises(ValueError):
            reviewed_positive(row)
        del row['checks'][0]['role']
        with self.assertRaises(ValueError):
            reviewed_positive(row)


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('--ledger', type=Path, required=True)
    cli.add_argument('--base', type=Path, required=True)
    args = cli.parse_args()
    _, ledger = read(args.ledger, {LEDGER})
    _, base = read(args.base, {REMAINING})
    _, records = read(HERE/'events.jsonl', {OBSERVED})
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(Checks)
    if not unittest.TextTestRunner(stream=sys.stdout, verbosity=2).run(suite).wasSuccessful():
        raise SystemExit(1)
