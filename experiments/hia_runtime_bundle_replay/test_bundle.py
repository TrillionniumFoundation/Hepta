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
from samples import CASES, IDS, LIMIT, begin, fixture


class Checks(unittest.TestCase):
    def setUp(self):
        self.rows = deepcopy(records)
        self.events = {r['index']: r['checks'] for r in self.rows}

    def test_complete(self):
        summary = audit(self.rows, sources)
        self.assertEqual(summary['positive_calls_by_index'], {i: 3 for i in IDS})
        self.assertEqual(summary['roles'], dict(positive=9, reject=3, handoff=108, dependency=45))
        self.assertEqual(summary['distinct_new_sources'], 2)
        self.assertEqual(summary['distinct_new_images'], 2)
        self.assertEqual(summary['distinct_positive_histories'], 6)

    def test_headers(self):
        packet, key = begin(b'{"label":"tile"}')
        self.assertEqual(len(key), 83)
        self.assertEqual(len(packet), 179)
        self.assertEqual(len(fixture(14)), 144)
        self.assertEqual(LIMIT, {720: 9997, 723: 20000, 742: 20000})

    def test_utf8_boundary(self):
        _, text, at = CASES[-1]
        data = json.dumps(dict(label=text), ensure_ascii=False, separators=(',', ':')).encode()
        with self.assertRaises(UnicodeDecodeError):
            data[:at].decode()
        self.assertEqual(json.loads(data[:at]+data[at:])['label'], text)

    def test_same_bytes(self):
        self.assertEqual(self.events[723], self.events[742])
        def completed(i):
            return [r['payload'] for r in self.events[i] if r['role'] == 'positive']
        # Same JSON bodies, different sequence numbers in the reply headers.
        self.assertNotEqual(completed(720), completed(742))
        self.assertEqual(len(completed(720)), len(completed(742)))
        self.assertNotEqual(len(self.events[720]), len(self.events[742]))

    def test_nested_value(self):
        self.events[718][0]['packet'] = self.events[718][-1]['packet']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_continuation(self):
        self.events[723][5]['prior_state'] = self.events[723][0]['prior_state']
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_missing_child(self):
        self.events[740].pop()
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_intermediate(self):
        self.events[742][1]['role'] = 'positive'
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_rejection(self):
        self.events[720][-1]['result'] = 64
        with self.assertRaises(ValueError):
            audit(self.rows, sources)

    def test_output(self):
        self.events[723][0]['output'] = self.events[723][1]['output']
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
