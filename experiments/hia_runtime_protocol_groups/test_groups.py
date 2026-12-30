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
from samples import IDS, VECTORS, metadata, value


class Checks(unittest.TestCase):
    def setUp(self):
        self.rows = deepcopy(records)
        self.events = {r['index']: r['checks'] for r in self.rows}

    def test_complete(self):
        summary = audit(self.rows, sources)
        self.assertEqual(summary['positive_calls_by_index'], {696: 12, 701: 4, 702: 4, 705: 4, 706: 4})
        self.assertEqual(summary['roles'], dict(positive=28, reject=5, handoff=16, dependency=4))
        self.assertEqual(summary['distinct_new_sources'], 5)
        self.assertEqual(summary['distinct_new_images'], 5)
        self.assertEqual(summary['distinct_positive_histories'], 28)

    def test_binary_table(self):
        for j, fields in enumerate(VECTORS):
            obj, data = metadata(j)
            self.assertEqual(data[:8], b'HMTSS001')
            self.assertEqual(data[73856:], b''.join(v for _, v in fields))
            self.assertEqual(list(obj['xattrs']), [k for k, _ in fields])
            self.assertEqual(int.from_bytes(data[56:64], 'little'), len(fields))

    def test_field_text(self):
        text = 'tile-青🙂'
        encoded = value(text)
        self.assertEqual(int.from_bytes(encoded[40:48], 'little'), len(text))
        self.assertEqual(encoded[64:], text.encode('utf-32le'))

    def test_closed(self):
        self.assertEqual(set(IDS)-{702}, {696, 701, 705, 706})
        for c in self.events[702]:
            if c['role'] == 'positive':
                self.assertTrue(c['case'].endswith('-done'))
                self.assertEqual(c['result'], 64)
                self.assertGreater(c['output_changed'], 64)

    def test_wrong_selection(self):
        self.events[696][0]['packet'] = self.events[696][1]['packet']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_continuation(self):
        self.events[702][2]['prior_state'] = self.events[702][0]['prior_state']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_omitted_report(self):
        self.events[691].pop()
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_intermediate(self):
        self.events[702][3]['role'] = 'positive'
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_rejection(self):
        self.events[706][-1]['result'] = 0
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_output(self):
        self.events[705][0]['output'] = self.events[705][1]['output']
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
