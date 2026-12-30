"""Offline checks for both JSON encodings and the actual HIA receipts."""
from argparse import ArgumentParser
from copy import deepcopy
from pathlib import Path
import json
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from contract import SPEC, SPEC_RAW, PRIMARY, digest, key_orders, load_reference, reference, typed
from compare import fixed, read
from review import OBSERVED, audit
from framing import frame


class Checks(unittest.TestCase):
    def setUp(self):
        self.rows = deepcopy(records)
        self.events = {r['index']: r['checks'] for r in self.rows}

    def test_framing(self):
        for raw in [SPEC_RAW]+[raw for _, _, raw in key_orders(dags)]:
            self.assertEqual(frame(raw, 'serde'), dags.frame(b'HSJVAL01', 1, len(raw))+raw)
            expected = dags.encode(json.loads(raw))
            self.assertEqual(frame(expected[64:], 'params'), expected)
        with self.assertRaises(ValueError):
            frame(SPEC_RAW, 'params')
        with self.assertRaises(ValueError):
            frame(b'{"states":[],"states":[]}', 'serde')

    def test_coverage(self):
        check = audit(self.rows, sources, dags)
        self.assertEqual(check['indices'], PRIMARY)
        self.assertEqual(check['distinct_new_sources'], 3)
        self.assertEqual(check['distinct_new_images'], 3)
        self.assertEqual(set(check['writes'].values()), {41, 189})

    def test_example(self):
        obj = json.loads(SPEC_RAW)
        self.assertEqual(obj, dags.document(SPEC))
        private_json = dags.encode(obj)[64:]
        typed_json = typed(SPEC)
        self.assertNotEqual(private_json, typed_json)
        self.assertEqual(json.loads(private_json), json.loads(typed_json))
        self.assertEqual(digest(typed_json), reference(dags, SPEC)[16:48].hex())
        self.assertNotEqual(digest(private_json), digest(typed_json))

    def test_orders(self):
        all_inputs = [raw for _, _, raw in key_orders(dags)]
        self.assertEqual(len(set(all_inputs)), 24)
        self.assertEqual(len({dags.encode(json.loads(raw)) for raw in all_inputs}), 1)
        names = [tuple(json.loads(row)['states'][1]['actions'][0]['branches'][0]) for row in all_inputs]
        self.assertEqual(len(set(names)), 24)

    def test_native_reordering(self):
        for i, j in [(544, 657), (545, 663)]:
            raw, cleaned = self.events[j][:2]
            self.assertEqual(raw['result'], 0xfffffffd)
            self.assertTrue(raw['denied'])
            self.assertFalse(cleaned['denied'])
            self.assertEqual(self.events[i][0]['payload'], digest(dags.encode(json.loads(SPEC_RAW))[64:]))

    def test_empty_span(self):
        self.events[659][1]['write'][2] = 0
        with self.assertRaises(ValueError):
            audit(self.rows, sources, dags)

    def test_wrong_offset(self):
        self.events[669][2]['write'][1] += 1
        with self.assertRaises(ValueError):
            audit(self.rows, sources, dags)

    def test_missing_output(self):
        self.events[665].pop(0)
        with self.assertRaises(ValueError):
            audit(self.rows, sources, dags)

    def test_independent_implementation_pin(self):
        pins = json.loads((HERE/'reference.json').read_bytes())
        source = pins['files']['src/mcp/weight_bellman.rs']['sha256']
        self.assertEqual(source, reference(dags, SPEC)[48:80].hex())

    def test_complete_reply(self):
        self.events[668][0]['payload'] = self.events[668][0]['output']
        with self.assertRaises(ValueError):
            audit(self.rows, sources, dags)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    for key in ('ledger', 'prior', 'vectors'):
        parser.add_argument('--'+key, type=Path, required=True)
    args = parser.parse_args()
    dags = load_reference(args.vectors)
    sources = fixed(args.ledger, args.prior)
    records = read(HERE/'events.jsonl', OBSERVED)
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(Checks)
    if not unittest.TextTestRunner(stream=sys.stdout, verbosity=2).run(suite).wasSuccessful():
        raise SystemExit(1)
