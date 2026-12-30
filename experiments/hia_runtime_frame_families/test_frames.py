"""Offline, deterministic tests for the replay evidence and reference model."""
from argparse import ArgumentParser
from copy import deepcopy
from pathlib import Path
from struct import unpack_from
import json
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from compare import fixed, read
from review import OBSERVED, audit
from samples import selection, CURRENT, ACTOR, JSON, ALIASES, PREVIOUS, VERSIONS, as_value


class Checks(unittest.TestCase):
    def setUp(self):
        self.rows = deepcopy(records)
        self.events = {r['index']: r['checks'] for r in self.rows}

    def test_complete(self):
        summary = audit(self.rows, sources)
        self.assertEqual(summary['roles'], dict(positive=68, reject=31, handoff=120, dependency=96))
        self.assertEqual(summary['new_paths'], 10)
        self.assertEqual(summary['distinct_positive_histories'], 34)
        self.assertEqual(summary['distinct_new_sources'], 5)

    def test_value_domain(self):
        self.assertEqual(selection({})[64:], b"KeyError: 'expected_version'")
        for value in VERSIONS:
            nested = selection(dict(expected_version=value))[64:]
            self.assertEqual(nested, as_value(value or '', 0 if value is None else 5))
        with self.assertRaises(ValueError):
            selection(dict(expected_version=4))

    def test_wide(self):
        msg = selection(dict(expected_version='青🙂'))
        self.assertEqual(unpack_from('<QQQ', msg, 104), (2, 1, 8))
        self.assertEqual(msg[128:].decode('utf-32le'), '青🙂')

    def test_identical_sources(self):
        for first, *aliases in ALIASES:
            for i in aliases:
                self.assertEqual(self.events[first], self.events[i])

    def test_revisions(self):
        for a, b in zip(self.events[CURRENT[0]], self.events[PREVIOUS], strict=True):
            self.assertEqual([a[k] for k in ('packet', 'payload', 'role')],
                             [b[k] for k in ('packet', 'payload', 'role')])

    def test_dependency_credit(self):
        self.events[717][0]['role'] = 'positive'
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_partial_reply(self):
        self.events[ACTOR[0]][0]['role'] = 'positive'
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_wrong_workspace(self):
        self.events[JSON[0]][1]['prior_state'] = self.events[JSON[0]][0]['prior_state']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_adapter_order(self):
        self.events[ACTOR[0]].reverse()
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_rejection(self):
        self.events[CURRENT[0]][-1]['result'] = 0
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
