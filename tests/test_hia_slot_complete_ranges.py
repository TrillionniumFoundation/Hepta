"""Current complete-range HIA controls and all exact predecessor controls.

These controls never replace the original 248/7,574 Source or Native gates.
All current and retained programs execute independently with fresh VM owners.
"""
from contextlib import ExitStack
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import struct
import tempfile
import unittest

from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_program_runtime import _Owner, _View
from hepta.hia_program_runtime_prepared import prepare_runtime_program
from hepta.hia_program_runtime_dispatch import prepare_runtime_dispatch, fresh_machine
from tests.hia_independent_vm import IndependentMachine
from tests import hia_slot_complete_range_history as history
from tools import generate_hia_slot_operations as generator
from tools.build_hia_slot_operations import INPUTS

ROOT = Path(__file__).resolve().parents[1]
SOURCE = 'examples/hia_bootstrap/slot_operations.hepta'
GENERATOR = 'tools/generate_hia_slot_operations.py'
LIMITS = (4_000_000, 16 << 20, None, 128)
EVIDENCE = 'HEPTA_HIA_SLOT_COMPLETE_RANGE_EVIDENCE'


def encoded(value):
    if type(value) is bytes:
        return {'bytes_hex': value.hex()}
    if type(value) in (tuple, list):
        return [encoded(item) for item in value]
    if type(value) is dict:
        return {key: encoded(item) for key, item in value.items()}
    return value


def canonical(value):
    return (json.dumps(encoded(value), sort_keys=True, separators=(',', ':')) + '\n').encode()


def request(mode=1):
    return struct.pack('<16Q', generator.REQUEST_MAGIC, 0, 0, 0, 0, mode, 17, 23, *([0] * 8))


class SlotCompleteRangeSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stack = ExitStack()
        cls.addClassCleanup(cls.stack.close)
        cls.sources = cls.stack.enter_context(history.source_view(ROOT, INPUTS))
        cls.raw = (cls.sources['prior'][SOURCE], cls.sources['current'][SOURCE])
        cls.programs = tuple(prepare_runtime_program(assemble_program(raw)) for raw in cls.raw)
        cls.plans = tuple(prepare_runtime_dispatch(program, machine_type=IndependentMachine)
                          for program in cls.programs)
        if any(plan is None for plan in cls.plans):
            raise AssertionError('complete-range controls lost independent VM dispatch')

    def setUp(self):
        base = os.environ.get(EVIDENCE)
        if base == '':
            raise ValueError('empty complete-range source evidence path')
        if base is None:
            temporary = tempfile.TemporaryDirectory(prefix='hia-slot-complete-range-')
            self.addCleanup(temporary.cleanup)
            self.evidence = Path(temporary.name)
        else:
            base = Path(base).resolve()
            base.mkdir(mode=0o700, parents=True, exist_ok=True)
            self.evidence = Path(tempfile.mkdtemp(prefix=self._testMethodName + '-', dir=base))
        self.report = {'schema': 'hepta.hia.slot-complete-range-source-control.v1',
            'profile': history.PROFILE, 'test': self.id(), 'status': 'HOLD',
            'qualification': False, 'original_full_gates_replaced': False,
            'native_executed': False, 'limits': list(LIMITS),
            'source_before': {name: history.pin(raw) for name, raw in self.sources['files'].items()}}
        self.addCleanup(self._finish)

    def _finish(self):
        after = {name: history.pin((ROOT / name).read_bytes()) for name in self.sources['files']}
        self.report['source_after'] = after
        self.report['source_stable'] = after == self.report['source_before']
        if not self.report['source_stable']:
            self.report['status'] = 'HOLD_SOURCE_CHANGED'
        self.report['files'] = {path.name: history.pin(path.read_bytes())
                                for path in self.evidence.iterdir() if path.is_file()}
        (self.evidence / 'report.json').write_bytes(canonical(self.report))
        self.assertTrue(self.report['source_stable'], 'complete-range control source changed')

    def _invoke(self, which, function, buffers, kinds=None):
        owners = [_Owner(index + 1, bytearray(raw)) for index, raw in enumerate(buffers)]
        arguments, views = [], []
        for index, owner in enumerate(owners):
            kind = 'readonly' if len(buffers) > 1 and index == 0 else 'mutable'
            if kinds is not None:
                kind = kinds[index]
            view = _View(owner, kind != 'readonly')
            views.append(view)
            if kind == 'bare':
                argument = owner
            elif kind == 'expired-owner':
                owner.active = False
                argument = view
            elif kind == 'expired-view':
                view.active = False
                argument = view
            elif kind == 'expired-parent':
                view.parent = _View(owner, True, False)
                argument = view
            elif kind == 'cyclic':
                view.parent = view
                argument = view
            elif kind == 'invalid':
                argument = 17
            elif kind == 'missing':
                continue
            else:
                argument = view
            arguments.append(argument)
        machine = fresh_machine(self.programs[which], LIMITS, self.plans[which],
                                machine_type=IndependentMachine)
        self.assertIs(machine.scalar_reference, None)
        self.assertIs(vars(machine).get('_dispatch_plan'), self.plans[which])
        try:
            outcome = ('returned', machine.invoke(machine.functions[function], arguments))
        except BaseException as error:
            outcome = ('raised', type(error).__module__ + '.' + type(error).__qualname__,
                       getattr(error, 'code', None), str(error))
        observation = (outcome, tuple(bytes(owner.data) for owner in owners),
                       tuple(owner.active for owner in owners),
                       tuple((view.active, view.mutable) for view in views), machine.resources())
        return observation, machine.steps

    def _compare(self, cases, count):
        self.assertEqual(len(cases), count)
        self.assertEqual(len({case[0] for case in cases}), count)
        # Complete prior results are frozen before the first current invocation.
        prior = [self._invoke(0, function, buffers, kinds)
                 for _, function, buffers, kinds in cases]
        (self.evidence / 'planned.json').write_bytes(canonical(cases))
        prior_raw = canonical([{'id': case[0], 'observation': row[0], 'steps': row[1]}
                               for case, row in zip(cases, prior)])
        expected_path = self.evidence / 'prior-expectations.json'
        expected_path.write_bytes(prior_raw)
        self.report['prior_frozen_before_current'] = history.pin(prior_raw)
        frozen = sha256(canonical(prior)).hexdigest()
        totals = [sum(row[1] for row in prior), 0]
        differences, completed = [], []
        with (self.evidence / 'current-observations.jsonl').open('xb') as stream:
            for case, expected in zip(cases, prior):
                label, function, buffers, kinds = case
                current = self._invoke(1, function, buffers, kinds)
                stream.write(canonical({'id': label, 'observation': current[0], 'steps': current[1]}))
                stream.flush()
                if current[0] != expected[0]:
                    differences.append({'id': label, 'prior': expected[0], 'current': current[0]})
                completed.append(label)
                totals[1] += current[1]
        (self.evidence / 'differences.json').write_bytes(canonical(differences))
        self.report.update(planned=[case[0] for case in cases], completed=completed,
            cases=count, differences=len(differences), actual_step_totals=totals)
        self.assertEqual(expected_path.read_bytes(), prior_raw)
        self.assertEqual(sha256(canonical(prior)).hexdigest(), frozen)
        self.assertEqual(completed, [case[0] for case in cases])
        self.assertFalse(differences, 'complete current and frozen prior observations differ')
        self.assertGreater(totals[0], 0)
        self.assertGreater(totals[1], 0)
        return totals

    def test_00_complete_source_relation_helpers_and_original_limits(self):
        self.assertEqual(generator.SOURCE_PROFILE, history.PROFILE)
        self.assertEqual(render_assembly(generator.document()).encode(), self.raw[1])
        namespace = {'__name__': '_exact_prior_slot_author',
                     '__file__': str(ROOT / GENERATOR), '__package__': None}
        exec(compile(self.sources['prior'][GENERATOR], str(ROOT / GENERATOR), 'exec',
                     dont_inherit=True), namespace)
        self.assertEqual(render_assembly(namespace['document']()).encode(), self.raw[0])
        self.assertEqual(generator.PROTOCOL, namespace['PROTOCOL'])
        self.assertEqual(generator.document(word_memory=False), namespace['document'](word_memory=False))
        old, current = (program.as_dict() for program in self.programs)
        self.assertEqual(len(old['functions']), 31)
        self.assertEqual(len(current['functions']), 31)
        changed = {left['name'] for left, right in zip(old['functions'], current['functions'])
                   if left != right}
        self.assertEqual(changed, {'f0', 'f1', 'f22', 'f26'})
        for name in ('f28', 'f29', 'f30'):
            self.assertEqual(next(fn for fn in old['functions'] if fn['name'] == name),
                             next(fn for fn in current['functions'] if fn['name'] == name))
        self.assertLessEqual(len(self.raw[1]), 1 << 20)
        self.assertLessEqual(len(self.raw[1].splitlines()), 16384)
        self.assertLessEqual(sum(len(fn['blocks']) for fn in current['functions']), 1536)
        self.assertLessEqual(sum(len(block['ops']) for fn in current['functions'] for block in fn['blocks']), 8192)
        for fn in current['functions']:
            self.assertLessEqual(len(fn['blocks']), 256)
            definitions = {item['name'] for item in fn['params']}
            for block in fn['blocks']:
                self.assertLessEqual(len(block['params']), 16)
                definitions.update(item['name'] for item in block['params'])
                definitions.update(item['name'] for op in block['ops'] for item in op['out'])
            self.assertLessEqual(len(definitions), 2048)
        from tests.hia_slot_operations_qualification_support import (
            ORIGINAL_SECONDS, CANDIDATE_SECONDS, TOTAL_SECONDS, CLEANUP_SECONDS,
            ORACLE_PREFIX, DERIVED_FILE, admit_cases)
        self.assertEqual((ORIGINAL_SECONDS, CANDIDATE_SECONDS, TOTAL_SECONDS, CLEANUP_SECONDS),
                         (180, 1800, 1800, 5))
        self.assertEqual(len(admit_cases(ROOT / ORACLE_PREFIX, ROOT / DERIVED_FILE, 'original248')[0]), 248)
        self.assertEqual(len(admit_cases(ROOT / ORACLE_PREFIX, ROOT / DERIVED_FILE, 'derived7574')[0]), 7574)
        self.report.update(status='PASS_CURRENT_SOURCE_RELATION',
            current_sources={name: history.pin(raw) for name, raw in self.sources['current'].items()},
            prior_sources={name: history.pin(raw) for name, raw in self.sources['prior'].items()},
            changed_functions=sorted(changed), unchanged_helpers=['f28', 'f29', 'f30'])

    def test_01_all_eleven_retained_control_methods_in_complete_prior_domain(self):
        with history.historical_tree(ROOT, INPUTS) as stage, history.historical_modules(stage) as modules:
            classes = (
                modules['tests.test_hia_slot_fixed_words'].SlotFixedWordSourceTests,
                modules['tests.test_hia_slot_straight_words'].SlotStraightWordSourceTests,
                modules['tests.test_hia_slot_word_memory'].SlotWordMemorySourceTests,
            )
            suite = unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromTestCase(cls) for cls in classes)
            self.assertEqual(suite.countTestCases(), 11)
            output = io.StringIO()
            result = unittest.TextTestRunner(stream=output, verbosity=2).run(suite)
            (self.evidence / 'retained-controls.log').write_text(output.getvalue())
            self.report.update(domain='STRICT_COMPLETE_PREDECESSOR_ONLY',
                prior_sources={name: history.pin((stage / name).read_bytes()) for name in history.SOURCES},
                original_authorities=history.AUTHORITIES, tests_run=result.testsRun,
                skipped=len(result.skipped), failed=len(result.failures), errors=len(result.errors))
            self.assertEqual(result.testsRun, 11, output.getvalue())
            self.assertFalse(result.skipped, output.getvalue())
            self.assertTrue(result.wasSuccessful(), output.getvalue())
        self.report['status'] = 'PASS_COMPLETE_RETAINED_CONTROLS'

    def test_02_all_647_checksum_lengths_contents_and_resource_shapes(self):
        cases = []
        for length in (*range(194), 255, 256, 1024):
            for pattern in (0, 17, 255):
                raw = bytes((pattern + index * 29) & 255 for index in range(length))
                cases.append(('checksum.' + str(length) + '.' + str(pattern), 'f26', (raw,), None))
        for length in (0, 1, 7, 8, 191, 192, 193):
            for kind in ('readonly', 'bare', 'expired-owner', 'expired-view', 'expired-parent',
                         'cyclic', 'invalid', 'missing'):
                raw = bytes((17 + index * 29) & 255 for index in range(length))
                cases.append(('checksum.shape.' + str(length) + '.' + kind, 'f26', (raw,), (kind,)))
        before, current = self._compare(cases, 647)
        self.assertLess(current, before)
        self.report['status'] = 'PASS_CURRENT_CHECKSUM_SOURCE_CONTROL'

    def test_03_all_1470_complete_range_mutations_and_original_frame_outcomes(self):
        cases = []
        for length in (*range(194), 255, 256, 1024):
            cases.append(('initialize.zero.' + str(length), 'f1', (request(), b'X' * 96, bytes(length)), None))
        for offset in range(192):
            for value in (1, 255):
                changed = bytearray(192)
                changed[offset] = value
                cases.append(('initialize.nonzero.' + str(offset) + '.' + str(value),
                              'f1', (request(), b'X' * 96, bytes(changed)), None))
        for mode in range(1, 16):
            seed, _ = self._invoke(0, 'f0', (request(mode), b'X' * 96, bytes(192)))
            self.assertEqual(seed[0], ('returned', [96]))
            state = seed[1][2]
            cases.append(('valid.mode.' + str(mode), 'f22', (state,), None))
            if mode == 1:
                seed_state = state
        for length in (*range(194), 255, 256, 1024):
            state = seed_state[:length].ljust(length, b'\x00')
            cases.append(('valid.length.' + str(length), 'f22', (state,), None))
        for offset in range(192):
            for value in (1, 255):
                changed = bytearray(seed_state)
                changed[offset] ^= value
                cases.append(('valid.changed.' + str(offset) + '.' + str(value), 'f22', (bytes(changed),), None))
        for length in (0, 1, 7, 8, 103, 104, 191, 192, 193):
            for kind in ('readonly', 'bare', 'expired-owner', 'expired-view', 'expired-parent',
                         'cyclic', 'invalid', 'missing'):
                state = seed_state[:length].ljust(length, b'\x00')
                cases.append(('valid.shape.' + str(length) + '.' + kind, 'f22', (state,), (kind,)))
                cases.append(('initialize.shape.' + str(length) + '.' + kind,
                              'f1', (request(), b'X' * 96, bytes(length)), ('readonly', 'mutable', kind)))
        for offset in range(64, 128):
            for value in (1, 255):
                changed = bytearray(request())
                changed[offset] = value
                cases.append(('entry.reserved.' + str(offset) + '.' + str(value),
                              'f0', (bytes(changed), b'X' * 96, bytes(192)), None))
        for buffer_index, extent in enumerate((128, 96, 192)):
            for length in (0, 1, 7, 8, extent - 1, extent, extent + 1):
                buffers = [request(), b'X' * 96, bytes(192)]
                buffers[buffer_index] = buffers[buffer_index][:length].ljust(length, b'\x00')
                cases.append(('entry.length.' + str(buffer_index) + '.' + str(length), 'f0', tuple(buffers), None))
        before, current = self._compare(cases, 1470)
        self.assertLess(current, before)
        self.report['status'] = 'PASS_CURRENT_COMPLETE_RANGE_SOURCE_CONTROL'

    def test_04_complete_history_refuses_unregistered_bytes_aliases_and_terminal_changes(self):
        names = set(history.SOURCES) | set(history.AUTHORITIES) | {history.SELF, history.FIXTURE}
        with tempfile.TemporaryDirectory(prefix='hia-slot-history-controls-') as directory:
            root = Path(directory).resolve()
            for name in names:
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes((ROOT / name).read_bytes())
            for name in (GENERATOR, SOURCE, history.FIXTURE, 'tests/test_hia_slot_fixed_words.py'):
                path = root / name
                raw = path.read_bytes()
                with self.subTest(source=name):
                    path.write_bytes(raw + b'\n')
                    with self.assertRaises(ValueError), history.source_view(root):
                        self.fail('unregistered whole source admitted')
                    path.write_bytes(raw)
            fixture = root / history.FIXTURE
            raw = fixture.read_bytes()
            fixture.unlink()
            with self.assertRaises(FileNotFoundError), history.source_view(root):
                self.fail('missing fixed fixture admitted')
            fixture.write_bytes(raw)
            source = root / SOURCE
            raw = source.read_bytes()
            alias = root / 'alias'
            source.rename(alias)
            source.symlink_to(alias)
            with self.assertRaises(ValueError), history.source_view(root):
                self.fail('symlinked current source admitted')
            source.unlink()
            alias.rename(source)
            with self.assertRaises(ValueError):
                with history.source_view(root):
                    source.write_bytes(raw + b'\n')
            source.write_bytes(raw)
            with self.assertRaises(ValueError):
                with history.historical_tree(root, ()) as projected:
                    path = projected / SOURCE
                    path.write_bytes(path.read_bytes() + b'\n')
            with self.assertRaises(ValueError):
                with history.historical_tree(root, ()) as projected:
                    (projected / 'unregistered').write_bytes(b'new')
        self.report['status'] = 'PASS_HISTORY_REFUSAL_CONTROLS'


if __name__ == '__main__':
    unittest.main()
