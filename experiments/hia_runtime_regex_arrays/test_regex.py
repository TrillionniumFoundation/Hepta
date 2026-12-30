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
from samples import reference, q, call_slot


class Checks(unittest.TestCase):
    def setUp(self):
        self.rows = deepcopy(records)
        self.calls = {r['index']: r['checks'] for r in self.rows}

    def test_replay(self):
        value = audit(self.rows, sources, driver)
        self.assertEqual(value['positive_calls_by_index'], {491: 5, 612: 5})
        self.assertEqual(value['roles'], {'positive': 10, 'handoff': 43, 'dependency': 44,
                                          'reject': 4, 'table-request': 3})
        self.assertEqual(value['extended_calls'], 4)

    def test_different_semantics(self):
        self.assertEqual(reference(491, 'abc', 'qabcq'), (1, 0))
        self.assertEqual(reference(612, 'abc', 'qabcq'), (1, 1))
        self.assertEqual(reference(491, 'a+', 'aba'), (1, 0))
        self.assertEqual(reference(612, 'a+', 'aba'), (1, 1))

    def test_captures(self):
        for i in [491, 612]:
            self.assertEqual(reference(i, '(λ|字)+', '字λ'), (2, 1))

    def test_descriptor(self):
        state = bytearray(4096)
        state[128:131] = b'abc'
        state[-256:-184] = b'HIACAL01'+q(1, 10, 2, 128, 3, 2, 1024, 64)
        self.assertEqual(call_slot(state, 1, 10, 128, b'abc', 1024, 64), b'abc')
        with self.assertRaises(ValueError):
            call_slot(state, 2, 10, 128, b'abc', 1024, 64)

    def test_sparse_pool(self):
        pool = Pool()
        data = b'a'+bytes(8191)+b'a'
        indices = pool.capture(data)
        self.assertEqual(indices, [[0, 0], [2, 0]])
        self.assertEqual(restore(indices, len(data), list(map(block, pool.items))), data)

    def test_missing_tail(self):
        with self.assertRaises(ValueError):
            restore([[0, 0]], 3, [b'a'*4096])
        with self.assertRaises(ValueError):
            restore([[1, 0], [0, 0]], 8192, [b'a'*4096])

    def test_role(self):
        self.calls[500][0]['role'] = 'positive'
        with self.assertRaises(ValueError):
            audit(self.rows, sources, driver)

    def test_input(self):
        self.calls[500][0]['initial'] = self.calls[500][0]['output']
        with self.assertRaises(ValueError):
            audit(self.rows, sources, driver)

    def test_wrong_page(self):
        self.calls[500][0]['return_pages'].pop(0)
        with self.assertRaises(ValueError):
            audit(self.rows, sources, driver)

    def test_unpaired(self):
        self.calls[491][0]['role'] = 'positive'
        with self.assertRaises(ValueError):
            audit(self.rows, sources, driver)

    def test_early_reject(self):
        for i in (491, 612):
            end = self.calls[i][-2:]
            self.assertEqual([c['result'] for c in end], [0xffffffff, 0xfffffffe])
            self.assertEqual([c['role'] for c in end], ['reject', 'reject'])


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
