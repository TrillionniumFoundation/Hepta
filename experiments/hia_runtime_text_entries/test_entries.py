"""Tests for the offline receipt audit. No HIA program runs in this file."""
from copy import deepcopy
from pathlib import Path
from unittest import TestCase, main
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import cases
import review


class TestReceipts(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = list(map(json.loads, review.pinned(
            HERE/'events.jsonl', review.OBSERVED).splitlines()))
        # Synthetic inventory for local audit tests only. The CLI pins both real inputs.
        cls.pending, cls.ledger, cls.groups = {}, {}, {}
        for row in cls.records:
            i = row['index']
            cls.pending[i] = dict(path=row['path'])
            cls.ledger[i] = {**row, 'output': row['image'], 'elf': False}
            group = row['category']
            cls.groups[i] = (group, {x.label: x for x in getattr(cases, group)() if x.index == i})

    def check(self, rows):
        return review.validate(self.pending, self.ledger, self.groups, rows)

    def test_consistent(self):
        stats = self.check(self.records)
        self.assertEqual(stats['paths'], 18)
        self.assertEqual(stats['linked_calls'], 9)
        self.assertEqual(len(stats['primary_indices']), 12)

    def test_coverage(self):
        for bad in [self.records[:-1], self.records+self.records[:1]]:
            self.assertRaises(ValueError, self.check, bad)

    def test_payload_beyond_header(self):
        rows = deepcopy(self.records)
        first = rows[0]['checks'][0]
        self.assertGreater(first['oracle_bytes'], first['result'])
        first['oracle_bytes'] = first['result']
        self.assertRaises(ValueError, self.check, rows)

    def test_link(self):
        rows = deepcopy(self.records)
        next(c for r in rows for c in r['checks'] if 'from_case' in c)['from_case'][0] = -1
        self.assertRaises(ValueError, self.check, rows)

    def test_fields(self):
        for key, value in [('initial', ''), ('steps', 0), ('bytes_compared', 4),
                           ('result', 0), ('output', ''), ('denied', True)]:
            rows = deepcopy(self.records)
            rows[0]['checks'][0][key] = value
            self.assertRaises(ValueError, self.check, rows)


if __name__ == '__main__':
    main()
