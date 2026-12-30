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
from samples import SAMPLES, SNAP, data_record, metadata, snapshot, components


class Checks(unittest.TestCase):
    def setUp(self):
        self.rows = deepcopy(records)
        self.events = {r['index']: r['checks'] for r in self.rows}

    def test_complete(self):
        summary = audit(self.rows, sources)
        self.assertEqual(summary['roles'], dict(positive=33, reject=11, handoff=92, dependency=15))
        self.assertEqual(summary['new_paths'], 6)
        self.assertEqual(summary['distinct_positive_histories'], 9)
        self.assertEqual(summary['distinct_new_sources'], 2)
        self.assertEqual(summary['distinct_new_images'], 2)

    def test_offsets(self):
        for _, word, size in SAMPLES:
            row = data_record(word, size)
            self.assertEqual(len(row), 144)
            self.assertEqual(unpack_from('<Q', row, 48), (size,))
            self.assertEqual(unpack_from('<I', row, 24), (word + 32768,))
            result = snapshot(word)
            self.assertEqual(len(result), 73856)
            self.assertEqual(unpack_from('<Q', result, 32), (metadata(word)['mode'],))
            self.assertEqual(unpack_from('<QQQ', result, 96), (128, 8320, len(result)))
            self.assertFalse(any(result[128:]))

    def test_labels(self):
        def check(i, label, raw, reply, role, stream, first):
            self.assertEqual(i, 650)
            self.assertEqual(len(raw), 96+unpack_from('<Q', raw, 88)[0])
            self.assertEqual(len(reply), 64+unpack_from('<Q', reply, 56)[0])
            return reply
        for name, _, _ in SAMPLES:
            self.assertEqual(components(check, 'leaf', name), name.split('/')[-1].encode())

    def test_copies(self):
        for i in SNAP[1:]:
            self.assertEqual(self.events[SNAP[0]], self.events[i])

    def test_replica_divergence(self):
        self.events[SNAP[2]][0]['steps'] += 1
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_dependency_credit(self):
        self.events[638][0]['role'] = 'positive'
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_wrong_workspace(self):
        self.events[650][1]['prior_state'] = self.events[650][0]['prior_state']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_transport_order(self):
        self.events[650].reverse()
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_rejection(self):
        self.events[635][-1]['result'] = 0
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
