"""Regression tests for projection, frame continuity and compact evidence."""
from argparse import ArgumentParser
from copy import deepcopy
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from compare import Pool, adapter, fixed, read
from review import OBSERVED, audit, restore, block
from samples import CATALOG, STATE, catalog_reply, fixture, js, q, packet


class Checks(unittest.TestCase):
    def setUp(self):
        self.rows = deepcopy(records)
        self.calls = {r['index']: r['checks'] for r in self.rows}

    def test_replay(self):
        value = audit(self.rows, sources, driver)
        self.assertEqual(value['positive_calls_by_index'], {367: 2})
        self.assertEqual(value['roles'], dict(positive=2, handoff=8, dependency=6, reject=4))
        self.assertEqual(value['max_workspace'], 100*(1 << 20)+4096)

    def test_fixture(self):
        for flag in (0, 1):
            obj = fixture(flag)
            head = b'HCATCQ01'+q(1, flag, flag, CATALOG, 0, 0, 0)
            data = js(obj).ljust(CATALOG, b' ')
            self.assertEqual(len(obj['tools']), 11)
            self.assertEqual(catalog_reply(head+data, flag)[64:], js(obj))
            with self.assertRaises(ValueError):
                catalog_reply(head+data[:-1], flag)

    def test_header(self):
        self.assertEqual(len(packet(1, 0)), 72)
        self.assertEqual(packet(1, 1, 625)[:32], b'HFCAPQ01'+q(1, 40, 625))

    def test_sparse_pool(self):
        pool = Pool()
        data = b'a'+bytes(8191)+b'a'
        indices = pool.capture(data)
        self.assertEqual(indices, [[0, 0], [2, 0]])
        self.assertEqual(restore(indices, len(data), list(map(block, pool.items))), data)

    def test_before(self):
        self.calls[367][0]['initial'] = self.calls[367][1]['initial']
        with self.assertRaises(ValueError):
            audit(self.rows, sources, driver)

    def test_role(self):
        self.calls[367][0]['role'] = 'positive'
        with self.assertRaises(ValueError):
            audit(self.rows, sources, driver)

    def test_result(self):
        self.calls[367][0]['result'] = 32
        with self.assertRaises(ValueError):
            audit(self.rows, sources, driver)

    def test_body(self):
        self.calls[367][0]['work_pages'].pop()
        with self.assertRaises(ValueError):
            audit(self.rows, sources, driver)

    def test_output(self):
        self.calls[367][0]['output'] = self.calls[447][0]['output']
        with self.assertRaises(ValueError):
            audit(self.rows, sources, driver)

    def test_rejected(self):
        self.assertEqual([c['result'] for c in self.calls[367][-2:]], [0xffffffff, 0xffffffff])
        self.assertEqual([c['role'] for c in self.calls[447]], ['dependency', 'reject']*2)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    for key in ('ledger', 'prior', 'large'):
        parser.add_argument('--'+key, type=Path, required=True)
    args = parser.parse_args()
    driver = adapter(args.large)
    sources = fixed(args.ledger, args.prior)
    records = read(HERE/'events.jsonl', OBSERVED)
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(Checks)
    if not unittest.TextTestRunner(stream=sys.stdout, verbosity=2).run(suite).wasSuccessful():
        raise SystemExit(1)
