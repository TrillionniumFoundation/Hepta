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
from samples import BATCHES, slot, numeric, profile, prior, exercise


class Checks(unittest.TestCase):
    def setUp(self):
        self.rows = deepcopy(records)
        self.events = {r['index']: r['checks'] for r in self.rows}

    def test_complete(self):
        summary = audit(self.rows, sources)
        self.assertEqual(summary['roles'], dict(positive=15, reject=3, dependency=5, handoff=23))
        self.assertEqual(summary['positive_calls_by_index'], {3: 5, 407: 5, 616: 5})
        self.assertEqual(summary['new_paths'], 3)
        self.assertEqual(summary['distinct_new_sources'], 3)
        self.assertEqual(summary['unique_source_inputs'], 15)

    def test_four_lengths(self):
        raw, frame = slot(2, '甲乙')
        lengths = unpack_from('<4Q', raw, 8)
        self.assertEqual(lengths, (6, 3, 4, 3))
        self.assertEqual(unpack_from('<4Q', frame, 128), (7, 4, 5, 3))
        self.assertEqual(frame[160:], 'S甲乙SA22Sitem'.encode()+bytes(range(3)))
        self.assertEqual(unpack_from('<Q', prior(3))[0], 4)

    def test_numeric(self):
        for j in range(max(BATCHES)):
            row, obj = numeric(j)
            self.assertEqual(unpack_from('<Q', row)[0], len(row))
            self.assertEqual(unpack_from('<Q', row, 64)[0], obj['max_cpu_threads'])
            self.assertEqual(unpack_from('<Q', row, 48)[0], len(obj['providers']))
        data = json.loads(profile(16)[1][32:])['profiles']
        self.assertEqual(data[15]['max_memory_bytes'], 16*4096)

    def test_handoff(self):
        def wrong(i, name, raw, n, payload, role):
            return payload[:-1] if i == 407 and role == 'handoff' else payload
        with self.assertRaises(ValueError):
            exercise(wrong)

    def test_zero_workspace(self):
        self.events[3][1]['prior_state'] = self.events[407][0]['prior_state']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_partial_reply(self):
        self.events[407][1]['role'] = 'positive'
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_dependency(self):
        self.events[408][0]['role'] = 'positive'
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_short_header(self):
        self.events[3][-1]['result'] = 0xffffffff
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_output(self):
        self.events[616][0]['output'] = self.events[616][0]['payload']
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
