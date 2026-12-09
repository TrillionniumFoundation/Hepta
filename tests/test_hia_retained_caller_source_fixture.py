"""Physical refusal and cleanup controls for the four retained source classes."""
import ast
from contextlib import contextmanager
import importlib
import importlib.machinery
import importlib.util
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from tests import hia_retained_caller_source_fixture as subject

ROOT = Path(__file__).resolve().parents[1]


@contextmanager
def changed(path, raw=None, mode=None):
    old = path.read_bytes()
    old_mode = stat.S_IMODE(path.stat().st_mode)
    if raw is not None:
        path.write_bytes(raw)
    if mode is not None:
        path.chmod(mode)
    try:
        yield
    finally:
        path.write_bytes(old)
        path.chmod(old_mode)


class RetainedCallerSourceFixtureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.authority = subject._authority((ROOT / subject.FIXTURE).read_bytes())
        names = {subject.SOURCE, subject.FIXTURE, subject.ENGINE}
        for domain in cls.authority['domains'].values():
            names.update(domain['current'])
        cls.original = {name: subject._physical(ROOT / name) for name in names}

    @classmethod
    def tearDownClass(cls):
        if cls.original != {name: subject._physical(ROOT / name) for name in cls.original}:
            raise AssertionError('retained fixture control inputs changed')

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='hia-retained-fixture-control-')
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name) / 'source'
        self.root.mkdir()
        from tests.hia_retained_solver_contract_data import CONTRACT, PROOF, TOOLS, prepare
        endpoint = subject.SOURCE_SUCCESSORS[CONTRACT]
        proof_endpoint = self.authority['domains']['journal-callers']['current'][PROOF]
        if proof_endpoint != self.authority['domains']['store-transaction']['current'][PROOF]:
            raise ValueError('historical proof fixture endpoints disagree')
        tools_endpoint = self.authority['domains']['journal-callers']['current'][TOOLS]
        if tools_endpoint != self.authority['domains']['store-transaction']['current'][TOOLS]:
            raise ValueError('historical deadline fixture endpoints disagree')
        with prepare(ROOT, self.original, expected_prior={
                'bytes': endpoint['new_bytes'], 'sha256': endpoint['new_sha256']},
                expected_proof=proof_endpoint, expected_tools=tools_endpoint) as data:
            for name, (raw, mode) in data.sources.items():
                path = self.root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)
                path.chmod(mode)
            self.fixture_source_data_review = data.report
        from tests.hia_retained_metadata_data import METHOD_IDS, metadata_data
        if self.id() in METHOD_IDS:
            self.fixture_metadata_data_review = self.enterContext(metadata_data(
                ROOT, self.root, self.original, sys.modules[__name__], self.id()))

    def fixture(self, domain='store-transaction', **kwargs):
        return subject.Fixture(self.root, domain, **kwargs)

    def test_ndu_inventory_reader_replays_both_complete_source_relations(self):
        from tools import hia_frozen_component_sources as engine

        name = subject.NDU_INVENTORY_READER
        raw = (self.root / name).read_bytes()
        relation = subject.NDU_INVENTORY_READER_SUCCESSOR
        prior_pin = {'bytes': 20746,
                     'sha256': '3b2b829b58f206a74ba1aa010c5349c3d7610a3d63a8b8473a277a91a652be3e'}
        comparison = subject.ndu_borrowed_u64_reader_predecessor(raw, engine)
        previous = engine.history_inverse(comparison, relation, prior_pin)
        self.assertEqual(subject._pin(previous), prior_pin)
        retained = subject.SOURCE_SUCCESSORS[name]
        endpoint = {'bytes': retained['old_bytes'], 'sha256': retained['old_sha256']}
        original = engine.history_inverse(previous, retained, endpoint)
        self.assertEqual(subject._pin(original), endpoint)
        state = self.fixture('journal-installed')
        try:
            review = state.report['current_source_successors']
            self.assertEqual(review['complete_current_sources'][name], subject._pin(raw))
            self.assertEqual(review['complete_prior_sources'][name], endpoint)
            self.assertEqual(review['current_reader_source_relations'][name], {
                'physical_current': subject._pin(raw), 'previous_current': prior_pin,
                'complete_inverse_and_forward_replay_verified': True})
            self.assertIs(state.report['original_native_qualification_transferred'], False)
            self.assertIs(state.report['whole_native_qualified'], False)
            state.verify()
        finally:
            state.close()

    def test_ndu_inventory_reader_unknown_endpoints_and_boolean_offsets_refuse(self):
        original = subject.NDU_INVENTORY_READER_SUCCESSOR
        mutations = []
        for field in ('old_sha256', 'new_sha256'):
            row = json.loads(json.dumps(original))
            row[field] = '0' * 64
            mutations.append(row)
        row = json.loads(json.dumps(original))
        row['hunks'][0]['old_offset'] = True
        mutations.append(row)
        for row in mutations:
            with self.subTest(relation=row['new_sha256']), patch.object(
                    subject, 'NDU_INVENTORY_READER_SUCCESSOR', row):
                with self.assertRaises(ValueError):
                    self.fixture('journal-installed')

    def test_ndu_inventory_reader_unknown_and_late_physical_bytes_refuse(self):
        path = self.root / subject.NDU_INVENTORY_READER
        with changed(path, raw=path.read_bytes() + b'\n# unreviewed inventory reader\n'):
            with self.assertRaises(ValueError):
                self.fixture('journal-installed')
        state = self.fixture('journal-installed')
        try:
            with changed(path, raw=path.read_bytes() + b'\n'):
                with self.assertRaises(ValueError):
                    state.verify()
            state.verify()
        finally:
            state.close()

    def test_complete_four_domains_keep_original_methods_and_explicit_false_qualification(self):
        for domain, (module, class_name) in subject.CLASSES.items():
            with self.subTest(domain=domain):
                state = self.fixture(domain)
                try:
                    state.verify()
                    report = state.report
                    self.assertEqual(report['scope'], 'RETAINED_SOURCE_CONTROL_DATA_ONLY')
                    for key in ('historical61_methods_executed', 'current62_methods_executed',
                                'original_native_qualification_transferred', 'whole_native_qualified'):
                        self.assertIs(report[key], False)
                    path = module.replace('.', '/') + '.py'
                    old = ast.parse((state.stage / path).read_bytes())
                    new = ast.parse((self.root / path).read_bytes())
                    def methods(tree):
                        cls = next(node for node in tree.body if isinstance(node, ast.ClassDef)
                                   and node.name == class_name)
                        return {node.name: ast.dump(node, include_attributes=False)
                                for node in cls.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}
                    self.assertEqual(methods(old), methods(new))
                    self.assertEqual(set(report['historical_data']), set(self.authority['domains'][domain]['stage']))
                    for name, row in report['historical_data'].items():
                        self.assertEqual(row['mode'], stat.S_IMODE((self.root / name).stat().st_mode))
                    if domain == 'store-transaction':
                        self.assertEqual(len(state.current62_ids), 62)
                        self.assertEqual(state.current62_ids.count(subject.ADDITIONAL_CURRENT_ID), 1)
                finally:
                    stage = state.stage
                    state.close()
                    self.assertFalse(stage.exists())

    def test_unknown_domains_and_changed_or_missing_authority_precede_stage_creation(self):
        for domain in ('', 'original61', 'current62', 'journal', None, True):
            with self.subTest(domain=domain), patch.object(subject.tempfile, 'TemporaryDirectory',
                    side_effect=AssertionError('private writes before source refusal')), self.assertRaises(ValueError):
                self.fixture(domain)
        authority = self.root / subject.FIXTURE
        with changed(authority, authority.read_bytes() + b'\n'):
            with patch.object(subject.tempfile, 'TemporaryDirectory',
                              side_effect=AssertionError('private writes before authority')), self.assertRaises(ValueError):
                self.fixture()
        saved = authority.read_bytes()
        authority.unlink()
        try:
            with self.assertRaises(ValueError):
                self.fixture()
        finally:
            authority.write_bytes(saved)

    def test_every_complete_current_source_rejects_missing_and_unknown_bytes(self):
        for name in self.authority['domains']['store-transaction']['current']:
            path = self.root / name
            with self.subTest(path=name, change='unknown'), changed(path, path.read_bytes() + b'\n'):
                with self.assertRaises(ValueError):
                    self.fixture()
            raw, mode = subject._physical(path)
            path.unlink()
            try:
                with self.subTest(path=name, change='missing'), self.assertRaises(ValueError):
                    self.fixture()
            finally:
                path.write_bytes(raw)
                path.chmod(mode)

    def test_individually_historical_inputs_cannot_form_a_mixed_current_domain(self):
        state = self.fixture()
        old = {name: (state.stage / name).read_bytes()
               for name in self.authority['domains']['store-transaction']['relations']}
        state.close()
        for name, raw in old.items():
            with self.subTest(path=name), changed(self.root / name, raw), self.assertRaises(ValueError):
                self.fixture()

    def test_leaf_parent_and_root_aliases_and_hardlinks_are_refused(self):
        name = next(iter(self.authority['domains']['store-transaction']['current']))
        target = self.root / name
        saved = target.with_name(target.name + '.kept')
        target.rename(saved)
        try:
            target.symlink_to(saved)
            with self.assertRaises(ValueError):
                self.fixture()
            target.unlink()
            os.link(saved, target)
            with self.assertRaises(ValueError):
                self.fixture()
            target.unlink()
        finally:
            saved.rename(target)
        directory = self.root / 'tests'
        directory.rename(self.root / 'tests-kept')
        directory.symlink_to('tests-kept', target_is_directory=True)
        try:
            with self.assertRaises(ValueError):
                self.fixture()
        finally:
            directory.unlink()
            (self.root / 'tests-kept').rename(directory)
        alias = self.root.parent / 'alias'
        alias.symlink_to(self.root, target_is_directory=True)
        with self.assertRaises(ValueError):
            subject.Fixture(alias, 'store-transaction')

    def test_captured_source_bytes_and_mode_are_reread_at_terminal(self):
        state = self.fixture()
        name = next(iter(self.authority['domains']['store-transaction']['current']))
        path = self.root / name
        for mutation in ({'raw': path.read_bytes() + b'\n'},
                         {'mode': stat.S_IMODE(path.stat().st_mode) ^ stat.S_IXUSR}):
            with self.subTest(mutation=tuple(mutation)), changed(path, **mutation), self.assertRaises(ValueError):
                state.verify()
        state.close()

    def test_last_callback_cannot_change_an_earlier_source_after_its_read(self):
        armed, calls, held_box = [False], [], []
        names = sorted(set(self.authority['domains']['store-transaction']['current'])
                       | {subject.SOURCE, subject.FIXTURE, subject.ENGINE})
        first, last = self.root / names[0], self.root / names[-1]
        old = first.read_bytes()
        def take(path):
            raw = path.read_bytes()
            if armed[0] and path == last:
                calls.append(path)
                if armed[0] == 'scope':
                    held_box[0].domain = 'artifact-terminal'
                else:
                    first.write_bytes(old + b'\n')
            return raw
        state = self.fixture(take=take)
        held_box.append(state)
        try:
            armed[0] = True
            with self.assertRaises(ValueError):
                state.verify()
            self.assertEqual(calls, [last])
        finally:
            armed[0] = False
            first.write_bytes(old)
        armed[0] = 'scope'
        try:
            with self.assertRaises(ValueError):
                state.verify()
        finally:
            armed[0] = False
            state.domain = 'store-transaction'
            state.close()

    def test_private_bytes_mode_complete_file_and_directory_inventory_are_checked(self):
        state = self.fixture()
        path = state.stage / next(iter(self.authority['domains']['store-transaction']['stage']))
        try:
            for mutation in ({'raw': path.read_bytes() + b'\n'},
                             {'mode': stat.S_IMODE(path.stat().st_mode) ^ stat.S_IXUSR}):
                with self.subTest(mutation=tuple(mutation)), changed(path, **mutation), self.assertRaises(ValueError):
                    state.verify()
            extra = state.stage / 'unlisted-file'
            extra.write_bytes(b'unlisted')
            with self.assertRaises(ValueError):
                state.verify()
            extra.unlink()
            extra.mkdir()
            with self.assertRaises(ValueError):
                state.verify()
            extra.rmdir()
        finally:
            state.close()

    def test_private_hardlink_and_symlink_are_refused_and_failed_close_removes_stage(self):
        for kind in ('hardlink', 'symlink'):
            with self.subTest(kind=kind):
                state = self.fixture()
                path = state.stage / next(iter(self.authority['domains']['store-transaction']['stage']))
                outside = self.root.parent / ('outside-' + kind)
                outside.write_bytes(path.read_bytes())
                path.unlink()
                if kind == 'hardlink':
                    os.link(outside, path)
                else:
                    path.symlink_to(outside)
                stage = state.stage
                with self.assertRaises(ValueError):
                    state.close()
                self.assertFalse(stage.exists())

    def test_mutable_capture_aliases_are_refused_and_report_copies_cannot_grant_qualification(self):
        state = self.fixture()
        report = state.report
        report['whole_native_qualified'] = True
        report['physical_current'].clear()
        self.assertIs(state.report['whole_native_qualified'], False)
        self.assertTrue(state.report['physical_current'])
        state.verify()
        sealed_report = state.report_raw
        state.report_raw = json.dumps(report)
        with self.assertRaises(ValueError):
            state.verify()
        state.report_raw = sealed_report
        name = next(iter(state.captured))
        saved = state.captured.pop(name)
        with self.assertRaises(ValueError):
            state.verify()
        state.captured[name] = saved
        state.close()

    def test_imported_reader_initial_drift_and_origin_redirection_are_refused(self):
        path = self.root / subject.SOURCE
        name = '_hia_retained_initial_source_control'
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        try:
            spec.loader.exec_module(module)
            with changed(path, path.read_bytes() + b'\n# changed after import and before first admission\n'):
                with self.assertRaisesRegex(ValueError, 'import-time source'):
                    module.Fixture(self.root, 'store-transaction')
            with patch.object(module, '__file__', str(self.root / subject.ENGINE)):
                with self.assertRaisesRegex(ValueError, 'import-time source'):
                    module.Fixture(self.root, 'store-transaction')
        finally:
            sys.modules.pop(name, None)

    def test_actual_relation_engine_origin_and_callback_bytes_are_bound(self):
        engine = importlib.import_module('tools.hia_frozen_component_sources')
        other = self.root.parent / 'foreign-engine.py'
        other.write_bytes(b'# unrelated reader\n')
        with patch.object(engine, '__file__', str(other)), self.assertRaises(ValueError):
            self.fixture()
        for take in (lambda path: bytearray(path.read_bytes()),
                     lambda path: path.read_bytes() + b'\n'):
            with self.subTest(take=take), self.assertRaises(ValueError):
                self.fixture(take=take)

    def test_partial_root_entry_and_body_exceptions_restore_actual_objects(self):
        first, second = SimpleNamespace(ROOT=object()), SimpleNamespace(ROOT=object())
        originals = first.ROOT, second.ROOT
        stage = self.root / 'stage'
        with subject._roots([(first, stage), (second, stage)]):
            self.assertIs(first.ROOT, stage)
            self.assertIs(second.ROOT, stage)
        self.assertIs(first.ROOT, originals[0])
        self.assertIs(second.ROOT, originals[1])
        with self.assertRaisesRegex(RuntimeError, 'inside original setup'):
            with subject._roots([(first, stage), (second, stage)]):
                raise RuntimeError('inside original setup')
        self.assertIs(first.ROOT, originals[0])
        self.assertIs(second.ROOT, originals[1])
        with self.assertRaises(AttributeError):
            with subject._roots([(first, stage), (SimpleNamespace(), stage)]):
                self.fail('partial root entry unexpectedly completed')
        self.assertIs(first.ROOT, originals[0])

    def test_changed_active_root_is_refused_after_restoring_the_original_object(self):
        owner = SimpleNamespace(ROOT=object())
        original, stage = owner.ROOT, self.root / 'stage'
        with self.assertRaisesRegex(ValueError, 'active fixture roots'):
            with subject._roots([(owner, stage)]):
                owner.ROOT = self.root / 'another-root'
        self.assertIs(owner.ROOT, original)

    def test_metadata_parent_replacement_is_refused_and_restores_the_actual_parent(self):
        from tools.run_hia_unittest_gate import load_declared_suite
        _, before_ids = load_declared_suite(subject.METADATA_MODULES)
        parent = sys.modules['tests']
        modules = {name: sys.modules[name] for name in subject.METADATA_MODULES}
        state = subject.Fixture(ROOT, 'store-transaction')
        try:
            with self.assertRaisesRegex(ValueError, 'metadata aliases'):
                with subject._historical_metadata(state):
                    sys.modules['tests'] = SimpleNamespace(__name__='tests')
            self.assertIs(sys.modules['tests'], parent)
            for name, module in modules.items():
                self.assertIs(sys.modules[name], module)
                self.assertIs(vars(parent)[name.rsplit('.', 1)[-1]], module)
            _, after_ids = load_declared_suite(subject.METADATA_MODULES)
            self.assertEqual(before_ids, after_ids)
        finally:
            state.close()

    def test_metadata_partial_import_restores_current_modules_parent_aliases_and_all_62_ids(self):
        from tools.run_hia_unittest_gate import load_declared_suite
        _, before_ids = load_declared_suite(subject.METADATA_MODULES)
        self.assertEqual(len(before_ids), 62)
        self.assertIn(subject.ADDITIONAL_CURRENT_ID, before_ids)
        modules = {name: sys.modules[name] for name in subject.METADATA_MODULES}
        parent = sys.modules['tests']
        aliases = {name: vars(parent)[name.rsplit('.', 1)[-1]] for name in modules}
        bytecode = sys.dont_write_bytecode
        state = subject.Fixture(ROOT, 'store-transaction')
        real_exec = importlib.machinery.SourceFileLoader.exec_module
        loaded = []
        def execute(loader, module):
            if Path(module.__file__).is_relative_to(state.stage):
                loaded.append(module.__name__)
                if len(loaded) == 2:
                    raise RuntimeError('second historical metadata import')
            return real_exec(loader, module)
        try:
            with patch.object(importlib.machinery.SourceFileLoader, 'exec_module', execute):
                with self.assertRaisesRegex(RuntimeError, 'second historical metadata import'):
                    with subject._historical_metadata(state):
                        self.fail('partially imported metadata must not be consumed')
            self.assertEqual(len(loaded), 2)
            self.assertIs(sys.dont_write_bytecode, bytecode)
            for name, module in modules.items():
                self.assertIs(sys.modules[name], module)
                self.assertIs(vars(parent)[name.rsplit('.', 1)[-1]], aliases[name])
            _, after_ids = load_declared_suite(subject.METADATA_MODULES)
            self.assertEqual(before_ids, after_ids)
        finally:
            state.close()

    def test_historical_metadata_body_exception_restores_current_plan_and_retains_false_flags(self):
        from tools.run_hia_unittest_gate import load_declared_suite
        state = subject.Fixture(ROOT, 'store-transaction')
        _, before_ids = load_declared_suite(subject.METADATA_MODULES)
        originals = {name: sys.modules[name] for name in subject.METADATA_MODULES}
        try:
            with self.assertRaisesRegex(RuntimeError, 'after original declaration'):
                with subject._historical_metadata(state):
                    suite, original_ids = load_declared_suite(subject.METADATA_MODULES)
                    self.assertEqual(len(original_ids), 61)
                    self.assertEqual(suite.countTestCases(), 61)
                    self.assertNotIn(subject.ADDITIONAL_CURRENT_ID, original_ids)
                    self.assertEqual(set(original_ids), set(before_ids) - {subject.ADDITIONAL_CURRENT_ID})
                    for name in originals:
                        self.assertIsNot(sys.modules[name], originals[name])
                        self.assertTrue(Path(sys.modules[name].__file__).is_relative_to(state.stage))
                    raise RuntimeError('after original declaration')
            _, after_ids = load_declared_suite(subject.METADATA_MODULES)
            self.assertEqual(before_ids, after_ids)
            for name, module in originals.items():
                self.assertIs(sys.modules[name], module)
            self.assertIs(state.report['current62_methods_executed'], False)
            self.assertIs(state.report['historical61_methods_executed'], False)
        finally:
            state.close()

    def test_four_complete_entry_relations_restore_original_data_without_importing_test_modules(self):
        watched = {name.replace('/', '.')[:-3] for name in subject.CONTROL_SOURCES}
        before = {name: sys.modules.get(name) for name in watched}
        for name, expected in subject.CONTROL_SOURCES.items():
            with self.subTest(path=name):
                raw = (self.root / name).read_bytes()
                original, held = subject.original_test_source(self.root, name, raw)
                self.assertEqual(subject._pin(original), expected['original'])
                self.assertEqual(subject._pin(raw), expected['current'])
                self.assertEqual(set(held.captured), {name, subject.FIXTURE, subject.ENGINE, subject.SOURCE})
                self.assertEqual(held.report['scope'], 'EXPLICIT_OUTER_HISTORICAL_SOURCE_DATA_ONLY')
                for key in ('historical_test_module_imported', 'historical_test_methods_executed',
                            'current_test_methods_executed', 'qualification_transferred'):
                    self.assertIs(held.report[key], False)
                subject.verify_test_source(held)
        self.assertEqual(before, {name: sys.modules.get(name) for name in watched})

    def test_entry_relation_requires_every_physical_authority_and_the_complete_current_file(self):
        name = 'tests/test_hia_store_transaction_native.py'
        raw = (self.root / name).read_bytes()
        original, held = subject.original_test_source(self.root, name, raw)
        for invalid in (original, raw + b'\n', bytearray(raw), raw[:-1]):
            with self.subTest(kind=type(invalid).__name__), self.assertRaises(ValueError):
                subject.original_test_source(self.root, name, invalid)
        subject.verify_test_source(held)
        for path_name in (name, subject.FIXTURE, subject.ENGINE, subject.SOURCE):
            path = self.root / path_name
            with self.subTest(path=path_name, action='unknown'), changed(path, path.read_bytes() + b'\n'):
                with self.assertRaises(ValueError):
                    subject.original_test_source(self.root, name, raw)
            previous, mode = subject._physical(path)
            path.unlink()
            try:
                with self.subTest(path=path_name, action='missing'), self.assertRaises(ValueError):
                    subject.original_test_source(self.root, name, raw)
            finally:
                path.write_bytes(previous)
                path.chmod(mode)

    def test_entry_relation_last_callback_modes_loaded_origins_and_scope_are_terminally_checked(self):
        name = 'tests/test_hia_store_transaction_native.py'
        raw = (self.root / name).read_bytes()
        names = sorted((name, subject.FIXTURE, subject.ENGINE, subject.SOURCE))
        first, last = self.root / names[0], self.root / names[-1]
        initial = first.read_bytes()
        armed, invoked, held_box = [False], [], []
        def take(path):
            data = path.read_bytes()
            if armed[0] and path == last:
                invoked.append(path)
                if armed[0] == 'scope':
                    held_box[0].name = 'tests/test_hia_journal_caller_preparation.py'
                else:
                    first.write_bytes(initial + b'\n')
            return data
        _, held = subject.original_test_source(self.root, name, raw, take=take)
        held_box.append(held)
        try:
            armed[0] = True
            with self.assertRaises(ValueError):
                subject.verify_test_source(held)
            self.assertEqual(invoked, [last])
        finally:
            armed[0] = False
            first.write_bytes(initial)
        armed[0] = 'scope'
        try:
            with self.assertRaises(ValueError):
                subject.verify_test_source(held)
        finally:
            armed[0] = False
            held.name = name
        selected = self.root / name
        with changed(selected, mode=stat.S_IMODE(selected.stat().st_mode) ^ stat.S_IXUSR):
            with self.assertRaises(ValueError):
                subject.verify_test_source(held)
        engine = importlib.import_module('tools.hia_frozen_component_sources')
        with patch.object(engine, '__file__', str(ROOT / subject.SOURCE)):
            with self.assertRaises(ValueError):
                subject.verify_test_source(held)
        original = held.original
        held.original += b'\n'
        with self.assertRaises(ValueError):
            subject.verify_test_source(held)
        held.original = original
        copied = held.report
        copied['qualification_transferred'] = True
        self.assertIs(held.report['qualification_transferred'], False)
        sealed_report = held.report_raw
        held.report_raw = json.dumps(copied)
        with self.assertRaises(ValueError):
            subject.verify_test_source(held)
        held.report_raw = sealed_report
        subject.verify_test_source(held)

    def test_entry_relation_unknown_scope_and_callback_forgery_cannot_substitute_physical_bytes(self):
        name = 'tests/test_hia_store_transaction_native.py'
        path = self.root / name
        raw = path.read_bytes()
        for invalid in ('hepta/hia_agent_store.py', '../' + name, '', None, True):
            with self.subTest(path=invalid), self.assertRaises(ValueError):
                subject.original_test_source(self.root, invalid, raw)
        def held_bytes(selected):
            return raw if selected == path else selected.read_bytes()
        with changed(path, raw + b'\n'), self.assertRaises(ValueError):
            subject.original_test_source(self.root, name, raw, take=held_bytes)
        for take in (lambda selected: bytearray(selected.read_bytes()),
                     lambda selected: selected.read_bytes() + b'\n'):
            with self.subTest(take=take), self.assertRaises(ValueError):
                subject.original_test_source(self.root, name, raw, take=take)


if __name__ == '__main__':
    unittest.main()
