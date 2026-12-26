"""Admission and inert observer controls; these do not qualify native output."""
from contextlib import ExitStack, redirect_stderr
from copy import deepcopy
from concurrent.futures import ThreadPoolExecutor
import sys
from contextvars import Context
import ctypes
import io
from pathlib import Path
import tempfile
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import patch

from tools import qualify_hia_machine_object_callers as callers


class NativeArenaCallerAdmission(unittest.TestCase):
    def test_development_or_partial_selection_cannot_claim_arena_callers(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            cases = (
                ['--development-manifest', str(root / 'unqualified.json')],
                ['--development-manifest', str(root / 'unqualified.json'),
                 '--development-group', 'original-machine'],
                ['--cold-report', str(root / 'cold.json'),
                 '--development-group', 'original-core'],
            )
            for index, selection in enumerate(cases):
                with self.subTest(selection=selection):
                    evidence = root / str(index)
                    argv = ['qualify_hia_machine_object_callers.py', *selection,
                            '--with-object-arena', '--evidence', str(evidence)]
                    stderr = io.StringIO()
                    with patch('sys.argv', argv), redirect_stderr(stderr):
                        with self.assertRaises(SystemExit) as error:
                            callers.main()
                    self.assertEqual(error.exception.code, 2)
                    self.assertIn('native object arena requires a matching cold report', stderr.getvalue())
                    self.assertFalse(evidence.exists())

    def test_fields_and_arena_selections_are_mutually_exclusive(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for index, flags in enumerate((('--with-object-fields', '--with-object-arena'),
                                           ('--with-object-arena', '--with-object-fields'))):
                with self.subTest(flags=flags):
                    evidence = root / str(index)
                    argv = ['qualify_hia_machine_object_callers.py', '--cold-report',
                            str(root / 'cold.json'), *flags, '--evidence', str(evidence)]
                    stderr = io.StringIO()
                    with patch('sys.argv', argv), redirect_stderr(stderr):
                        with self.assertRaises(SystemExit) as error:
                            callers.main()
                    self.assertEqual(error.exception.code, 2)
                    self.assertIn('not allowed with argument', stderr.getvalue())
                    self.assertFalse(evidence.exists())


class _InertArenaFixture:
    """Python buffer copies only; no executable native image or product writer."""
    output = b'\x7fELF' + bytes(60)

    def __init__(self):
        self.before_entry = lambda: None
        self.entry_count = 1
        self.substitute = None
        self._arena_image = SimpleNamespace(image_sha256='a' * 64, _entry=self.entry)

    def entry(self, source, size, output, capacity, workspace, workspace_capacity):
        ctypes.memmove(output, self.output, len(self.output))
        return len(self.output)

    def invoke(self, name, arguments):
        if name != 'write_elf_object':
            return (name, arguments)
        self.before_entry()
        source = ctypes.create_string_buffer(bytes(80), 80)
        output = ctypes.create_string_buffer(64)
        workspace = ctypes.create_string_buffer(16)
        for unused in range(self.entry_count):
            self._arena_image._entry(source, 80, ctypes.addressof(output), 64,
                                     ctypes.addressof(workspace), 16)
        if self.substitute is not None:
            return self.substitute
        return output.raw


class ArenaObserverControls(unittest.TestCase):
    def observed(self):
        owner = _InertArenaFixture()
        attribution = callers._ArenaCallerAttribution('original-machine', [self])
        observation = callers._ArenaWriterObservation(owner, 'original-machine',
                                                       [self.id()], 1024, attribution)
        original_invoke = observation.invoke
        def invoke(name, arguments):
            if name != 'write_elf_object':
                return original_invoke(name, arguments)
            # These retained controls exercise Python buffer copies only.
            # Their single invocation has an explicit inert test boundary.
            with attribution.run():
                attribution.start_test(self, self.id())
                try:
                    return original_invoke(name, arguments)
                finally:
                    attribution.stop_test(self)
        observation.invoke = invoke
        owner._arena_image._entry = observation.entry
        return owner, observation

    def test_oracle_delegates_but_caught_writer_bypasses_remain_visible(self):
        owner, observation = self.observed()
        delegated = []
        paths = ('elf.write_elf_object', 'struct.pack', 'LoweringSession._primitive')
        guards = [observation.guard(name, lambda name=name: delegated.append(name)) for name in paths]
        for guard in guards:
            guard()
        self.assertEqual(delegated, list(paths))

        def caught_attempts():
            for guard in guards:
                with self.assertRaises(AssertionError):
                    guard()
        owner.before_entry = caught_attempts
        self.assertEqual(observation.invoke('write_elf_object', ()), owner.output)
        self.assertEqual(delegated, list(paths))
        self.assertEqual([row['entry'] for row in observation.guard_attempts], list(paths))
        self.assertEqual(len(observation.entries), 1)
        self.assertEqual(len(observation.returns), 1)
        with self.assertRaises(AssertionError):
            observation.require_complete()

    def test_one_entry_output_must_equal_the_complete_writer_return(self):
        for count, replacement in ((0, _InertArenaFixture.output),
                                   (2, None), (1, b'\x7fELF' + b'x' * 60)):
            with self.subTest(entry_count=count, replacement=replacement):
                owner, observation = self.observed()
                owner.entry_count, owner.substitute = count, replacement
                with self.assertRaises(AssertionError):
                    observation.invoke('write_elf_object', ())
                self.assertEqual(len(observation.entries), count)
                self.assertEqual(observation.returns, [])
                with self.assertRaises(AssertionError):
                    observation.require_complete()
        owner, observation = self.observed()
        self.assertEqual(observation.invoke('write_elf_object', ()), owner.output)
        observation.require_complete()
        self.assertTrue(observation.returns[0]['ELF_magic'])
        self.assertEqual(observation.returns[0]['output_bytes'], 64)

    def test_exception_restores_writer_context_and_independent_oracle_context(self):
        owner, observation = self.observed()
        oracle = observation.guard('oracle', lambda: 17)
        def fail():
            self.assertEqual(Context().run(oracle), 17)
            raise ValueError('inert writer error')
        owner.before_entry = fail
        with self.assertRaisesRegex(ValueError, 'inert writer error'):
            observation.invoke('write_elf_object', ())
        self.assertEqual(oracle(), 17)
        self.assertEqual(observation.guard_attempts, [])
        self.assertEqual(observation.entries, [])
        self.assertEqual(observation.invoke('_name', ('entry',)), ('_name', ('entry',)))
        with self.assertRaises(AssertionError):
            observation.require_complete()



def _inert_attributed_pair(*, inherited=False, none_fixtures=False, concurrent=False):
    """Real unittest fixture scheduling over private Python-only buffer stubs."""
    groups, entries, returned, ledgers, observations = [], [], [], {}, []
    for group, suffix in (('original-machine', 'machine'), ('original-core', 'core')):
        module_name = '_hia_arena_attribution_inert_' + suffix
        module = ModuleType(module_name)
        owner = _InertArenaFixture()
        invoked = []
        def write(label):
            invoked.append(label)
            return owner.invoke('write_elf_object', ())
        def module_setup():
            unittest.addModuleCleanup(lambda: write('module_cleanup'))
            write('module_setup')
        def module_teardown():
            write('module_teardown')
        def class_setup(cls):
            cls.addClassCleanup(lambda: write('class_cleanup'))
            write('class_setup')
        def class_teardown(cls):
            write('class_teardown')
        def test_first(test):
            test.assertEqual(write('test'), owner.output)
            if concurrent:
                with ThreadPoolExecutor(max_workers=2) as pool:
                    values = list(pool.map(lambda unused: write('thread'), range(8)))
                test.assertEqual(values, [owner.output] * 8)
        def test_second(test):
            test.assertEqual(write('test'), owner.output)
            type(test).doClassCleanups()
            unittest.doModuleCleanups()
        fixtures = {'__module__': module_name,
                    'setUpClass': None if none_fixtures else classmethod(class_setup),
                    'tearDownClass': None if none_fixtures else classmethod(class_teardown)}
        if inherited:
            base = type('Base', (unittest.TestCase,), fixtures)
            definitions = {'__module__': module_name}
        else:
            base = unittest.TestCase
            definitions = dict(fixtures)
        definitions.update(test_first=test_first, test_second=test_second)
        case = type('Case', (base,), definitions)
        module.Case, module.setUpModule, module.tearDownModule = case, module_setup, module_teardown
        missing = object()
        descriptors_before = {name: vars(case).get(name, missing)
                              for name in ('setUpClass', 'tearDownClass', 'doClassCleanups')}
        with ExitStack() as stack:
            stack.enter_context(patch.dict(sys.modules, {module_name: module}))
            stack.enter_context(patch.object(unittest.case, '_module_cleanups', []))
            suite = unittest.defaultTestLoader.loadTestsFromTestCase(case)
            tests = list(suite)
            loaded = [test.id() for test in tests]
            attribution = callers._ArenaCallerAttribution(group, tests)
            observation = callers._ArenaWriterObservation(owner, group, ['outside-test'],
                                                           1024, attribution)
            attribution.install(stack)
            stack.enter_context(patch.object(owner, 'invoke', observation.invoke))
            stack.enter_context(patch.object(owner._arena_image, '_entry', observation.entry))
            executed = []
            class Result(unittest.TextTestResult):
                def startTest(self, test):
                    attribution.start_test(test, test.id())
                    executed.append(test.id())
                    super().startTest(test)
                def stopTest(self, test):
                    try:
                        super().stopTest(test)
                    finally:
                        attribution.stop_test(test)
            with attribution.run():
                result = unittest.TextTestRunner(stream=io.StringIO(), resultclass=Result).run(suite)
            observation.require_complete()
        descriptors_restored = all(vars(case).get(name, missing) is value
                                   for name, value in descriptors_before.items())
        row = {'label': group, 'loaded_ids': loaded, 'executed_ids': executed,
               'tests_run': result.testsRun, 'strict_pass': result.wasSuccessful() and not result.skipped}
        for name in ('errors', 'failures', 'skipped', 'expectedFailures'):
            row[name] = [[test.id(), detail] for test, detail in getattr(result, name)]
        row['unexpectedSuccesses'] = [test.id() for test in result.unexpectedSuccesses]
        groups.append(row)
        entries.extend(observation.entries)
        returned.extend(observation.returns)
        ledgers[group] = attribution.ledger()
        observations.append({
            'group': group, 'invoked': list(invoked),
            'descriptors_restored': descriptors_restored,
            'module_removed': module_name not in sys.modules,
            'forbidden_attempts': list(observation.guard_attempts)})
    report = {'groups': groups, 'object_arena_caller_attribution': ledgers,
              'object_arena_native_entry_returns': entries,
              'object_arena_complete_writer_returns': returned}
    return report, observations


class ArenaFixtureAttributionControls(unittest.TestCase):
    def test_real_module_class_and_explicit_nested_cleanups_have_closed_events(self):
        report, observations = _inert_attributed_pair()
        accepted = callers.verify_arena_caller_attribution(report)
        self.assertEqual(len(accepted), len(report['object_arena_native_entry_returns']))
        for item in observations:
            self.assertTrue(item['descriptors_restored'])
            self.assertTrue(item['module_removed'])
            self.assertEqual(item['forbidden_attempts'], [])
            for phase in ('module_setup', 'module_teardown', 'module_cleanup',
                          'class_setup', 'class_teardown', 'class_cleanup'):
                self.assertEqual(item['invoked'].count(phase), 1)
        fixture_rows = [row for row in report['object_arena_native_entry_returns']
                        if row['attribution']['phase'] != 'test']
        self.assertTrue(fixture_rows)
        self.assertTrue(all(row['test'] is None for row in fixture_rows))
        for ledger in report['object_arena_caller_attribution'].values():
            self.assertTrue(ledger['complete'])
            self.assertEqual(ledger['violations'], [])
            self.assertEqual(ledger['events'][0]['phase'], 'group')
            self.assertEqual(ledger['events'][-1]['kind'], 'end')

    def test_inherited_classmethod_binding_and_descriptor_restoration(self):
        report, observations = _inert_attributed_pair(inherited=True)
        callers.verify_arena_caller_attribution(report)
        self.assertTrue(all(item['descriptors_restored'] for item in observations))
        for ledger in report['object_arena_caller_attribution'].values():
            fixtures = [event for event in ledger['events']
                        if event['kind'] == 'begin' and event['phase'].startswith('class_')]
            self.assertTrue(fixtures)
            self.assertTrue(all(event['owner'].endswith('.Case') for event in fixtures))

    def test_none_class_fixtures_remain_skipped_by_original_unittest(self):
        report, observations = _inert_attributed_pair(none_fixtures=True)
        callers.verify_arena_caller_attribution(report)
        self.assertTrue(all(item['descriptors_restored'] for item in observations))
        self.assertTrue(all('class_setup' not in item['invoked'] and
                            'class_teardown' not in item['invoked'] for item in observations))
        for ledger in report['object_arena_caller_attribution'].values():
            self.assertFalse(any(event['kind'] == 'begin' and event['phase'] in
                                 ('class_setup', 'class_teardown') for event in ledger['events']))

    def test_concurrent_native_rows_retain_unique_entry_and_return_indexes(self):
        report, observations = _inert_attributed_pair(concurrent=True)
        callers.verify_arena_caller_attribution(report)
        self.assertTrue(all(item['invoked'].count('thread') == 8 for item in observations))
        for group, ledger in report['object_arena_caller_attribution'].items():
            native = [event['index'] for event in ledger['events'] if event['kind'] == 'native_entry']
            returned = [event['index'] for event in ledger['events'] if event['kind'] == 'writer_return']
            self.assertEqual(native, list(range(len(native))))
            self.assertEqual(returned, list(range(len(returned))))

    def test_fixture_exception_and_skip_preserve_identity_and_cleanup_delegation(self):
        for error in (ValueError('fixture sentinel'), unittest.SkipTest('fixture skip')):
            with self.subTest(error_type=type(error).__name__):
                name = '_hia_arena_fixture_exception'
                module = ModuleType(name)
                called = []
                def setup(cls):
                    called.append('setup')
                    cls.addClassCleanup(lambda: called.append('cleanup'))
                    raise error
                case = type('Case', (unittest.TestCase,), {
                    '__module__': name, 'setUpClass': classmethod(setup),
                    'test_one': lambda test: None})
                module.Case = case
                with ExitStack() as stack:
                    stack.enter_context(patch.dict(sys.modules, {name: module}))
                    attribution = callers._ArenaCallerAttribution('original-machine', [case('test_one')])
                    attribution.install(stack)
                    with attribution.run():
                        with self.assertRaises(type(error)) as caught:
                            case.setUpClass()
                        self.assertIs(caught.exception, error)
                        case.doClassCleanups()
                self.assertEqual(called, ['setup', 'cleanup'])
                ends = [event for event in attribution.events if event['kind'] == 'end']
                self.assertTrue(any(event['outcome'] == 'raised' for event in ends))
                self.assertEqual(attribution.violations, [])

    def test_outside_writer_and_undeclared_fixture_refuse_before_stub_effects(self):
        name = '_hia_arena_fixture_outside'
        module = ModuleType(name)
        calls = []
        case = type('Case', (unittest.TestCase,), {
            '__module__': name,
            'setUpClass': classmethod(lambda cls: calls.append('fixture')),
            'test_one': lambda test: None})
        module.Case = case
        with ExitStack() as stack:
            stack.enter_context(patch.dict(sys.modules, {name: module}))
            attribution = callers._ArenaCallerAttribution('original-machine', [case('test_one')])
            owner = _InertArenaFixture()
            owner.before_entry = lambda: calls.append('writer')
            observation = callers._ArenaWriterObservation(owner, 'original-machine',
                                                           ['outside-test'], 1024, attribution)
            owner._arena_image._entry = observation.entry
            with self.assertRaises(AssertionError):
                observation.invoke('write_elf_object', ())
            self.assertEqual(calls, [])
            self.assertEqual(observation.entries, [])
            attribution.install(stack)
            foreign = type('Foreign', (case,), {'__module__': name})
            with attribution.run():
                with self.assertRaises(AssertionError):
                    foreign.setUpClass()
            self.assertEqual(calls, [])
            self.assertTrue(attribution.violations)
            self.assertFalse(attribution.complete)
            with self.assertRaises(AssertionError):
                observation.require_complete()


class ArenaAttributionLedgerControls(unittest.TestCase):
    def valid(self):
        report, observations = _inert_attributed_pair()
        callers.verify_arena_caller_attribution(report)
        return report

    def resequence(self, report, group):
        events = report['object_arena_caller_attribution'][group]['events']
        entries = [row for row in report['object_arena_native_entry_returns'] if row['group'] == group]
        returned = [row for row in report['object_arena_complete_writer_returns'] if row['group'] == group]
        for sequence, event in enumerate(events):
            event['sequence'] = sequence
            if event['kind'] == 'native_entry':
                entries[event['index']]['attribution']['entry_sequence'] = sequence
        for event in events:
            if event['kind'] == 'writer_return':
                returned[event['index']]['attribution'] = dict(entries[event['entry_index']]['attribution'])

    def test_previous_group_test_id_and_unknown_test_are_refused(self):
        for phase in ('test', 'class_setup'):
            with self.subTest(phase=phase):
                report = self.valid()
                wrong = report['groups'][1]['executed_ids'][-1]
                row = next(row for row in report['object_arena_native_entry_returns']
                           if row['group'] == 'original-machine' and row['attribution']['phase'] == phase)
                row['test'] = wrong
                with self.assertRaises(AssertionError):
                    callers.verify_arena_caller_attribution(report)
        report = self.valid()
        event = next(event for event in report['object_arena_caller_attribution']['original-machine']['events']
                     if event['kind'] == 'begin' and event['phase'] == 'test')
        event['test'] = 'unknown.module.Case.test_missing'
        with self.assertRaises(AssertionError):
            callers.verify_arena_caller_attribution(report)

    def test_forged_fixture_owner_and_phase_are_refused(self):
        for mutation in ('other-group', 'unknown-owner', 'outside-phase'):
            with self.subTest(mutation=mutation):
                report = self.valid()
                event = next(event for event in report['object_arena_caller_attribution']['original-machine']['events']
                             if event['kind'] == 'begin' and event['phase'] == 'class_setup')
                if mutation == 'other-group':
                    declared = report['object_arena_caller_attribution']['original-core']['declared_tests'][0]
                    event['owner'], event['module'] = declared['class'], declared['module']
                elif mutation == 'unknown-owner':
                    event['owner'] = event['module'] + '.Unexecuted'
                else:
                    event['phase'], event['via'] = 'outside', 'outside'
                for row in report['object_arena_native_entry_returns']:
                    if row['group'] == 'original-machine' and row['attribution']['event_id'] == event['event_id']:
                        row['attribution']['owner'] = event['owner']
                        row['attribution']['phase'] = event['phase']
                with self.assertRaises(AssertionError):
                    callers.verify_arena_caller_attribution(report)


    def test_native_row_without_an_active_test_or_fixture_is_refused(self):
        report = self.valid()
        group = 'original-machine'
        ledger = report['object_arena_caller_attribution'][group]
        index = next(index for index, event in enumerate(ledger['events'])
                     if event['kind'] == 'native_entry')
        event = ledger['events'].pop(index)
        event['event_id'] = ledger['events'][0]['event_id']
        ledger['events'].insert(1, event)
        self.resequence(report, group)
        row = next(row for row in report['object_arena_native_entry_returns']
                   if row['group'] == group)
        row['test'] = None
        row['attribution'].update(event_id=1, phase='group', owner=group)
        with self.assertRaises(AssertionError):
            callers.verify_arena_caller_attribution(report)

    def test_missing_duplicate_reordered_and_wrong_parent_events_are_refused(self):
        for mutation in ('missing-close', 'duplicate-close', 'out-of-order-close', 'wrong-parent'):
            with self.subTest(mutation=mutation):
                report = self.valid()
                group = 'original-machine'
                events = report['object_arena_caller_attribution'][group]['events']
                begin = next(event for event in events
                             if event['kind'] == 'begin' and event['phase'] == 'class_setup')
                close_index = next(index for index, event in enumerate(events)
                                   if event['kind'] == 'end' and event['event_id'] == begin['event_id'])
                if mutation == 'missing-close':
                    del events[close_index]
                elif mutation == 'duplicate-close':
                    events.insert(close_index + 1, dict(events[close_index]))
                elif mutation == 'out-of-order-close':
                    events[close_index]['event_id'] = 1
                else:
                    begin['parent_id'] = begin['event_id']
                self.resequence(report, group)
                with self.assertRaises(AssertionError):
                    callers.verify_arena_caller_attribution(report)

    def test_unlogged_native_rows_and_duplicated_writer_return_are_refused(self):
        for mutation in ('unlogged-entry', 'missing-entry-event', 'duplicate-return', 'changed-return'):
            with self.subTest(mutation=mutation):
                report = self.valid()
                group = 'original-machine'
                entries = [row for row in report['object_arena_native_entry_returns']
                           if row['group'] == group]
                returned = [row for row in report['object_arena_complete_writer_returns']
                            if row['group'] == group]
                events = report['object_arena_caller_attribution'][group]['events']
                if mutation == 'unlogged-entry':
                    report['object_arena_native_entry_returns'].append(deepcopy(entries[0]))
                elif mutation == 'missing-entry-event':
                    at = next(index for index, event in enumerate(events)
                              if event['kind'] == 'native_entry')
                    del events[at]
                elif mutation == 'duplicate-return':
                    first = next(event for event in events if event['kind'] == 'writer_return')
                    duplicate = dict(first)
                    duplicate['index'] += 1
                    at = events.index(first)
                    events.insert(at + 1, duplicate)
                    returns_all = report['object_arena_complete_writer_returns']
                    returns_all.insert(returns_all.index(returned[0]) + 1, deepcopy(returned[0]))
                else:
                    returned[0]['output_sha256'] = 'b' * 64
                self.resequence(report, group)
                with self.assertRaises(AssertionError):
                    callers.verify_arena_caller_attribution(report)

    def test_boolean_identity_and_incomplete_or_tampered_declaration_are_refused(self):
        for mutation in ('boolean-event', 'boolean-parent', 'boolean-sequence',
                         'boolean-row', 'unknown-declared-test', 'incomplete', 'violation'):
            with self.subTest(mutation=mutation):
                report = self.valid()
                ledger = report['object_arena_caller_attribution']['original-machine']
                events = ledger['events']
                if mutation == 'boolean-event':
                    events[0]['event_id'] = True
                elif mutation == 'boolean-parent':
                    events[1]['parent_id'] = True
                elif mutation == 'boolean-sequence':
                    events[1]['sequence'] = True
                elif mutation == 'boolean-row':
                    report['object_arena_native_entry_returns'][0]['attribution']['event_id'] = True
                elif mutation == 'unknown-declared-test':
                    ledger['declared_tests'][0]['test'] += '_not_executed'
                elif mutation == 'incomplete':
                    ledger['complete'] = False
                else:
                    ledger['violations'].append('caught outside invocation')
                with self.assertRaises(AssertionError):
                    callers.verify_arena_caller_attribution(report)

    def test_extra_or_unknown_group_native_rows_are_not_ignored(self):
        mutations = (
            ('object_arena_complete_writer_returns', 'unknown-group'),
            ('object_arena_complete_writer_returns', 'component'),
            ('object_arena_complete_writer_returns', 'original-machine'),
            ('object_arena_native_entry_returns', 'unknown-group'),
            ('object_arena_native_entry_returns', 'component'),
        )
        for collection, group in mutations:
            with self.subTest(collection=collection, group=group):
                report = self.valid()
                extra = deepcopy(report[collection][0])
                extra['group'] = group
                report[collection].append(extra)
                with self.assertRaises(AssertionError):
                    callers.verify_arena_caller_attribution(report)

    def test_duplicate_group_labels_cannot_overwrite_original_results(self):
        for mutation in ('same-row', 'masked-failure', 'extra-label'):
            with self.subTest(mutation=mutation):
                report = self.valid()
                duplicate = deepcopy(report['groups'][0])
                if mutation == 'masked-failure':
                    report['groups'][0]['strict_pass'] = False
                elif mutation == 'extra-label':
                    duplicate['label'] = 'undeclared-caller-group'
                report['groups'].append(duplicate)
                with self.assertRaises(AssertionError):
                    callers.verify_arena_caller_attribution(report)
