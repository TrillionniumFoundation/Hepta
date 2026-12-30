"""Offline checks of the pinned source, independent counts and replay receipts."""
from argparse import ArgumentParser
from copy import deepcopy
from pathlib import Path
import json
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from prepare import apply, digest, need, read, variant, OLD_SHA, RAW_SHA, FLAT_SHA
from replay import FIXTURE

SOURCE = '78b95751e03345bf75d144e16a3987c6d5501cdabe822788e136917b0b264b8a'
RESULTS = 'e1510cd6ec14085e8b8bec51bb9101943c31c55c40fd3aceafcdcced9486fefa'


def verify(report):
    candidate = report['candidate']
    need(candidate['source'] == RAW_SHA and candidate['image'] == FLAT_SHA, 'candidate')
    need(candidate['unchanged_functions'] == 52 and report['builds'] == 20, 'scope')
    runs = report['cases']
    need([c['case'] for c in runs] == ['alpha', 'two', 'one', 'wide', 'empty',
                                        'pair', 'ceiling', 'utf8'], 'cases')
    ok = [samples.LATIN, samples.MIXED, (('single', b'x'),), (('wide', b'z'*256),),
          samples.EMPTY, samples.TWO_EMPTY]
    for j, c in enumerate(runs):
        need(c['final_json'] == (digest(samples.json_result(ok[j])) if j < 6 else None), j)
        before, current, patched = [c[k] for k in ('legacy', 'official', 'patched')]
        for k in ('calls', 'calls_by_index', 'bytes_compared', 'trace_sha256'):
            need(current[k] == patched[k], (j, k))
        if j < 4:
            n = len(ok[j][0][1])
            delta = c['delta']
            need(before['calls'] == delta['equal_frames'] + 4, 'failure sequence')
            need(delta['word_before'] == n and delta['word_after'] == 0, j)
            need(delta['changed_word_bytes'] == [i for i, x in enumerate(n.to_bytes(8, 'little'))
                                                 if x], 'word range')
        else:
            need(before['trace_sha256'] == current['trace_sha256'] and 'delta' not in c, j)
    for key, field in (('total_calls', 'calls'), ('total_bytes', 'bytes_compared')):
        need(report[key] == sum(c[k][field] for c in runs for k in ('legacy', 'official', 'patched')), key)


class Checks(unittest.TestCase):
    def test_receipts(self):
        verify(results)
        self.assertEqual(prepared['before'], OLD_SHA)
        self.assertEqual(prepared['after'], RAW_SHA)
        self.assertEqual(prepared['author']['word'], 0)

    def test_single_replacement(self):
        old, new, fixed = variant(args.runtime)
        self.assertEqual(apply(old), new)
        self.assertNotEqual(new, fixed)
        self.assertEqual([n for n, (a, b) in enumerate(zip(old.splitlines(), new.splitlines(),
                                                         strict=True), 1) if a != b], [2757])

    def test_frozen_input(self):
        old, new, fixed = variant(args.runtime)
        for other in (old+b'\n', new, fixed):
            with self.assertRaises(ValueError):
                apply(other)

    def test_delta(self):
        edited = deepcopy(results)
        edited['cases'][3]['delta']['changed_word_bytes'] = [0]
        with self.assertRaises(ValueError):
            verify(edited)

    def test_old_behavior(self):
        edited = deepcopy(results)
        edited['cases'][-1]['legacy']['trace_sha256'] = ''
        with self.assertRaises(ValueError):
            verify(edited)

    def test_boundary(self):
        edited = deepcopy(results)
        edited['cases'][0]['patched']['trace_sha256'] = ''
        with self.assertRaises(ValueError):
            verify(edited)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--runtime', type=Path, required=True)
    parser.add_argument('--fixtures', type=Path, required=True)
    args = parser.parse_args()
    read(args.fixtures/'samples.py', FIXTURE)
    sys.path.insert(0, str(args.fixtures.resolve()))
    import samples
    prepared = json.loads(read(HERE/'source.json', SOURCE))
    results = json.loads(read(HERE/'results.json', RESULTS))
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(Checks)
    if not unittest.TextTestRunner(stream=sys.stdout, verbosity=2).run(suite).wasSuccessful():
        raise SystemExit(1)
