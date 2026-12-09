"""Complete old and current discovery domains, with physical source refusals."""
from __future__ import annotations
import ast
from contextlib import contextmanager
import copy
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from tools import hia_cli_discovery_source_history as history
from tests import test_hia_cli_fixture_snapshot as fixture_snapshot_tests

ROOT = Path(__file__).resolve().parents[1]
_HELD = history.SourceHistory(ROOT)
_SCOPE = _HELD.test_scope()
_SELECTION_SCOPE = _HELD.selection_scope(_SCOPE)
unittest.addModuleCleanup(_HELD.close)


# Keep this aggregate in one unittest module lifetime. Inherited methods are
# the complete independently declared descriptor/Git controls, unchanged.
class CurrentCliFixturePhysicalInputTests(fixture_snapshot_tests.PhysicalFixtureInputTests):
    pass


class CurrentCliFixtureGitInputTests(fixture_snapshot_tests.RealGitFixtureInputTests):
    pass


class CurrentCliFixtureSelectionTests(fixture_snapshot_tests.CompleteFixtureSelectionTests):
    pass


class CurrentCliDiscoveryJsonSourceTests(_SCOPE.CliDiscoveryJsonSourceTests):
    def setUp(self):
        _HELD.verify()

    def tearDown(self):
        _HELD.verify()


class CurrentCliDiscoverySelectionSourceTests(_SELECTION_SCOPE.CliDiscoverySelectionSourceTests):
    def setUp(self):
        _HELD.verify()

    def tearDown(self):
        _HELD.verify()


class CliDiscoverySourceHistoryTests(unittest.TestCase):
    @contextmanager
    def physical_copy(self):
        with tempfile.TemporaryDirectory(prefix='hia-cli-source-history-negative-') as directory:
            root = Path(directory)
            for name, (raw, mode) in _HELD._rows.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)
                path.chmod(mode)
            yield root

    def test_complete_fixture_guard_selection_is_only_one_discarded_expression(self):
        raw = (ROOT / history.TEST).read_bytes()
        original = ast.parse(raw)
        selected, proof = history.selected_ast(raw, history.TEST_EDITS, guarded_native=True)
        self.assertEqual(proof['fixture_statement_selections'], 9)
        self.assertTrue(proof['complete_inverse_identical'])
        calls = [node for node in ast.walk(selected) if isinstance(node, ast.Call)
                 and isinstance(node.func, ast.Name) and node.func.id == '_current_fixture_guard']
        self.assertEqual(len(calls), 1)
        parents = [node for node in ast.walk(selected)
                   if any(child is calls[0] for child in ast.iter_child_nodes(node))]
        self.assertEqual(len(parents), 1)
        self.assertIsInstance(parents[0], ast.Expr)
        self.assertEqual(ast.unparse(calls[0].args[0]), 'cls.cold')
        changed = copy.deepcopy(original)
        class ReplaceDiscard(ast.NodeTransformer):
            def visit_Expr(self, node):
                if ast.unparse(node) == 'qualifier.admit_fixture(cls.cold)':
                    return ast.Assign(targets=[ast.Name(id='observed', ctx=ast.Store())],
                                      value=node.value)
                return self.generic_visit(node)
        changed = ast.fix_missing_locations(ReplaceDiscard().visit(changed))
        with self.assertRaisesRegex(ValueError, 'statement inventory differs'):
            history.selected_ast(ast.unparse(changed), history.TEST_EDITS, guarded_native=True)

    def test_all_seven_complete_byte_inverses_and_forward_replays(self):
        self.assertEqual(len(_HELD.fixture['files']), 7)
        from tools import hia_frozen_component_sources as engine
        for name, relation in _HELD.relations.items():
            with self.subTest(path=name):
                current = (ROOT / name).read_bytes()
                prior = engine.history_inverse(current, relation, {
                    'bytes': relation['old_bytes'], 'sha256': relation['old_sha256']})
                self.assertEqual(prior, _HELD.prior(name))
                blob = sha1(b'blob ' + str(len(prior)).encode() + b'\0' + prior).hexdigest()
                self.assertEqual(blob, _HELD.fixture['files'][name]['old_git_blob'])
                replay = prior
                for row in reversed(relation['hunks']):
                    before, after = bytes.fromhex(row['old_hex']), bytes.fromhex(row['new_hex'])
                    offset = row['old_offset']
                    self.assertEqual(replay[offset:offset + len(before)], before)
                    replay = replay[:offset] + after + replay[offset + len(before):]
                self.assertEqual(replay, current)

    def test_generic_word_successor_preserves_exact_complete_intermediate_and_original(self):
        from tools import hia_frozen_component_sources as engine
        current = _HELD.word_author_predecessor()
        successor = _HELD.word_successor
        step = successor['to_predecessor']
        predecessor = engine.history_inverse(current, step, {
            'bytes': 45944,
            'sha256': '31ea3e5cbb16805f9b2c64b2a5140b4ee243a4f4325e546a54f6e1d631863026'})
        replay = predecessor
        for hunk in reversed(step['hunks']):
            old, new = bytes.fromhex(hunk['old_hex']), bytes.fromhex(hunk['new_hex'])
            offset = hunk['old_offset']
            self.assertEqual(replay[offset:offset + len(old)], old)
            replay = replay[:offset] + new + replay[offset + len(old):]
        self.assertEqual(replay, current)
        original = engine.history_inverse(current, successor['to_original'], {
            'bytes': 34423,
            'sha256': '526f0949ed39d0c0e1ba3adce00c3a2f2eebd52486ac47c6eaf63fa9563ded53'})
        self.assertEqual(original, _HELD.prior(history.WORD_AUTHOR))
        self.assertEqual(history.pin((ROOT / history.FIXTURE).read_bytes()), history.FIXTURE_PIN)
        self.assertIs(successor['cold_qualification_transferred'], False)
        self.assertIs(successor['whole_native_delivery_qualified'], False)

    def test_generic_word_successor_state_mutation_refuses(self):
        with self.physical_copy() as root:
            held = history.SourceHistory(root)
            for key in ('to_predecessor', 'to_original'):
                relation = held.word_successor[key]
                before = relation['old_sha256']
                relation['old_sha256'] = '0' * 64
                with self.assertRaisesRegex(ValueError, 'relation or projected bytes changed'):
                    held.verify()
                relation['old_sha256'] = before
                held.verify()

    def test_ast_identity_successor_preserves_each_complete_author_and_both_old_fixtures(self):
        from tools import hia_frozen_component_sources as engine
        current = _HELD.portable_ast_predecessor()
        successor = _HELD.ast_successor
        previous = engine.history_inverse(current, successor['to_predecessor'], {
            'bytes': 46392,
            'sha256': '1a64c7a0f57533476358dafe3c64426220ab314f806a4fd4a8e1e838991be150'})
        self.assertEqual(previous, _HELD.word_author_predecessor())
        original = engine.history_inverse(current, successor['to_original'], {
            'bytes': 34423,
            'sha256': '526f0949ed39d0c0e1ba3adce00c3a2f2eebd52486ac47c6eaf63fa9563ded53'})
        self.assertEqual(original, _HELD.prior(history.WORD_AUTHOR))
        for name, expected in ((history.FIXTURE, history.FIXTURE_PIN),
                               (history.WORD_SUCCESSOR, history.WORD_SUCCESSOR_PIN)):
            self.assertEqual(history.pin((ROOT / name).read_bytes()), expected)
        self.assertIs(successor['cold_qualification_transferred'], False)
        self.assertIs(successor['whole_native_delivery_qualified'], False)

    def test_ast_identity_successor_refuses_changed_physical_and_retained_relations(self):
        with self.physical_copy() as root:
            fixture = root / history.AST_IDENTITY_SUCCESSOR
            original = fixture.read_bytes()
            fixture.write_bytes(original + b'\n')
            with self.assertRaisesRegex(ValueError, 'portable AST source relation changed'):
                history.SourceHistory(root)
            fixture.write_bytes(original)
            held = history.SourceHistory(root)
            for key in ('to_predecessor', 'to_original'):
                relation = held.ast_successor[key]
                before = relation['old_sha256']
                relation['old_sha256'] = '0' * 64
                with self.assertRaisesRegex(ValueError, 'relation or projected bytes changed'):
                    held.verify()
                relation['old_sha256'] = before
                held.verify()
            held._intermediates[history.WORD_AUTHOR] += b'\n'
            with self.assertRaisesRegex(ValueError, 'relation or projected bytes changed'):
                held.verify()

    def test_optional_helpers_preserve_complete_portable_and_original_authors(self):
        from tools import hia_frozen_component_sources as engine
        current = (ROOT / history.WORD_AUTHOR).read_bytes()
        successor = _HELD.optional_successor
        previous = engine.history_inverse(current, successor['to_predecessor'], {
            'bytes': 47407,
            'sha256': '3481e5dae6f35f40e4bcbf61f32c2bf1905507da41510b45fdcd1ea6f6c9fce7'})
        self.assertEqual(previous, _HELD.portable_ast_predecessor())
        original = engine.history_inverse(current, successor['to_original'], {
            'bytes': 34423,
            'sha256': '526f0949ed39d0c0e1ba3adce00c3a2f2eebd52486ac47c6eaf63fa9563ded53'})
        self.assertEqual(original, _HELD.prior(history.WORD_AUTHOR))
        for name, expected in ((history.FIXTURE, history.FIXTURE_PIN),
                               (history.WORD_SUCCESSOR, history.WORD_SUCCESSOR_PIN),
                               (history.AST_IDENTITY_SUCCESSOR, history.AST_IDENTITY_SUCCESSOR_PIN)):
            self.assertEqual(history.pin((ROOT / name).read_bytes()), expected)
        self.assertIs(successor['cold_qualification_transferred'], False)
        self.assertIs(successor['whole_native_delivery_qualified'], False)

    def test_optional_helper_source_and_retained_relation_mutations_refuse(self):
        with self.physical_copy() as root:
            fixture = root / history.OPTIONAL_HELPER_SUCCESSOR
            original = fixture.read_bytes()
            fixture.write_bytes(original + b'\n')
            with self.assertRaisesRegex(ValueError, 'optional helper source relation changed'):
                history.SourceHistory(root)
            fixture.write_bytes(original)
            held = history.SourceHistory(root)
            for key in ('to_predecessor', 'to_original'):
                relation = held.optional_successor[key]
                before = relation['old_sha256']
                relation['old_sha256'] = '0' * 64
                with self.assertRaisesRegex(ValueError, 'relation or projected bytes changed'):
                    held.verify()
                relation['old_sha256'] = before
                held.verify()
            held._portable_ast[history.WORD_AUTHOR] += b'\n'
            with self.assertRaisesRegex(ValueError, 'relation or projected bytes changed'):
                held.verify()

    def test_all_original_source19_execute_in_the_complete_physical_prior_view(self):
        stage = _HELD.comparison_root()
        for name in (history.TEST, history.SELECTION_TEST):
            self.assertEqual((stage / name).read_bytes(), (ROOT / name).read_bytes())
        script = r'''import json,pathlib,sys,unittest
sys.path.insert(0,sys.argv[1])
selectors=('tests.test_hia_cli_discovery_json.CliDiscoveryJsonSourceTests',
           'tests.test_hia_cli_discovery_selection.CliDiscoverySelectionSourceTests')
loader=unittest.TestLoader()
suite=loader.loadTestsFromNames(selectors)
def flatten(s):
 for x in s:
  if isinstance(x,unittest.TestSuite):yield from flatten(x)
  else:yield x
ids=[test.id() for test in flatten(suite)];started=[];stopped=[]
class Result(unittest.TextTestResult):
 def startTest(self,test):started.append(test.id());super().startTest(test)
 def stopTest(self,test):stopped.append(test.id());super().stopTest(test)
result=unittest.TextTestRunner(verbosity=2,resultclass=Result).run(suite)
record={'scope':'COMPLETE_UNMODIFIED_RETAINED_SOURCE19',
 'loaded_ids':ids,'started_ids':started,'stopped_ids':stopped,
 'loaded':len(ids),'tests_run':result.testsRun,
 'failures':[(t.id(),s) for t,s in result.failures],
 'errors':[(t.id(),s) for t,s in result.errors],
 'skipped':[(t.id(),s) for t,s in result.skipped],
 'expected_failures':[(t.id(),s) for t,s in result.expectedFailures],
 'unexpected_successes':[t.id() for t in result.unexpectedSuccesses],
 'loader_errors':loader.errors,'current_product_qualified':False,
 'cold_qualification_transferred':False}
print(json.dumps(record,sort_keys=True))
passed=len(ids)==19 and result.testsRun==19 and ids==started==stopped and result.wasSuccessful()
passed=passed and not any(record[k] for k in ('failures','errors','skipped','expected_failures','unexpected_successes','loader_errors'))
raise SystemExit(0 if passed else 1)
'''
        observed = subprocess.run([sys.executable, '-I', '-B', '-c', script, str(stage)],
            cwd=stage, capture_output=True, timeout=120,
            env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'))
        evidence = os.environ.get('HEPTA_HIA_CLI_SOURCE_HISTORY_EVIDENCE')
        if evidence:
            folder = Path(evidence).absolute()
            self.assertFalse(folder.is_relative_to(ROOT))
            folder.mkdir(mode=0o700, parents=True, exist_ok=False)
            (folder / 'original-source19.stdout.json').write_bytes(observed.stdout)
            (folder / 'original-source19.stderr.log').write_bytes(observed.stderr)
        self.assertEqual(observed.returncode, 0, observed.stdout + observed.stderr)
        report = json.loads(observed.stdout)
        self.assertEqual((report['loaded'], report['tests_run']), (19, 19))
        self.assertEqual(report['loaded_ids'], report['started_ids'])
        self.assertEqual(report['loaded_ids'], report['stopped_ids'])
        self.assertEqual(report['skipped'], [])
        _HELD.verify_view()

    def test_every_fixed_physical_input_rejects_changed_bytes_and_missing_files(self):
        with self.physical_copy() as root:
            fixed = history.SourceHistory(ROOT)
            for name, (raw, mode) in fixed._rows.items():
                path = root / name
                with self.subTest(path=name, change='bytes'):
                    path.write_bytes(raw + b'\n')
                    try:
                        with self.assertRaises((OSError, ValueError)):
                            history.SourceHistory(root)
                    finally:
                        path.write_bytes(raw)
                        path.chmod(mode)
                with self.subTest(path=name, change='missing'):
                    path.unlink()
                    try:
                        with self.assertRaises((OSError, ValueError)):
                            history.SourceHistory(root)
                    finally:
                        path.write_bytes(raw)
                        path.chmod(mode)

    def test_final_source_mode_byte_and_callback_drift_refuse(self):
        with self.physical_copy() as root:
            held = history.SourceHistory(root)
            name = 'hepta/cli.py'
            path = root / name
            raw, mode = history.read(path)
            path.chmod(mode ^ 0o100)
            try:
                with self.assertRaises(ValueError):
                    held.verify()
            finally:
                path.chmod(mode)
            path.write_bytes(raw + b'\n')
            try:
                with self.assertRaises(ValueError):
                    held.verify()
            finally:
                path.write_bytes(raw)
            held.verify()
            armed = [False]
            trigger = [None]
            def take(selected):
                value = selected.read_bytes()
                if armed[0] and selected == trigger[0]:
                    path.write_bytes(raw + b'callback drift')
                return value
            held = history.SourceHistory(root, take=take)
            trigger[0] = root / next(reversed(held.captured))
            self.assertNotEqual(trigger[0], path)
            armed[0] = True
            try:
                with self.assertRaises(ValueError):
                    held.verify()
            finally:
                armed[0] = False
                path.write_bytes(raw)
            held.verify()

    def test_callback_cannot_substitute_the_old_source_for_current_physical_bytes(self):
        with self.physical_copy() as root:
            def take(path):
                if path == root / 'hepta/cli.py':
                    return _HELD.prior('hepta/cli.py')
                return path.read_bytes()
            with self.assertRaisesRegex(ValueError, 'complete physical bytes'):
                history.SourceHistory(root, take=take)

    def test_relation_and_projected_state_mutation_refuse(self):
        with self.physical_copy() as root:
            held = history.SourceHistory(root)
            first = next(iter(held._views))
            original = held._views[first]
            held._views[first] = original + b'\n'
            with self.assertRaises(ValueError):
                held.verify()
            held._views[first] = original
            old = held.fixture['files'][first]['old_git_blob']
            held.fixture['files'][first]['old_git_blob'] = '0' * 40
            with self.assertRaises(ValueError):
                held.verify()
            held.fixture['files'][first]['old_git_blob'] = old
            held.verify()
            old_sha = held.relations[first]['old_sha256']
            held.relations[first]['old_sha256'] = '0' * 64
            with self.assertRaises(ValueError):
                held.verify()
            held.relations[first]['old_sha256'] = old_sha
            held.verify()

    def test_complete_test_and_control_ast_relations_keep_every_original_assertion(self):
        original = ast.parse((ROOT / history.TEST).read_bytes())
        selected, report = history.selected_ast((ROOT / history.TEST).read_bytes(),
                                                history.TEST_EDITS, guarded_native=True)
        self.assertIs(report['complete_inverse_identical'], True)
        def domains(tree):
            return {node.name: sorted(n.name for n in node.body if isinstance(n, ast.FunctionDef)
                                      and n.name.startswith('test_'))
                    for node in tree.body if isinstance(node, ast.ClassDef)}
        self.assertEqual(domains(selected), domains(original))
        self.assertEqual(len(domains(selected)['CliDiscoveryJsonSourceTests']), 13)
        self.assertEqual(len(domains(selected)['CliDiscoveryJsonNativeTests']), 4)
        selection = _HELD.selection_scope(_SCOPE)
        self.assertTrue(_HELD.selection_ast['complete_inverse_identical'])
        self.assertEqual(len(unittest.defaultTestLoader.getTestCaseNames(selection.CliDiscoverySelectionSourceTests)), 6)
        self.assertEqual(len(unittest.defaultTestLoader.getTestCaseNames(selection.CliDiscoverySelectionNativeTests)), 3)
        def assertions(tree):
            return sorted(n.func.attr for n in ast.walk(tree)
                          if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                          and n.func.attr.startswith('assert'))
        self.assertEqual(assertions(selected), assertions(original))
        for edits in ((history.TEST_EDITS[0][0] + '\npass',
                       history.TEST_EDITS[0][1], 1),):
            with self.assertRaises(ValueError):
                history.selected_ast((ROOT / history.TEST).read_bytes(), (edits,))
        control, proof = history.selected_ast((ROOT / history.CONTROL).read_bytes(),
                                              history.CONTROL_EDITS)
        self.assertIs(proof['complete_inverse_identical'], True)
        self.assertEqual([n.name for n in control.body if isinstance(n, ast.FunctionDef)],
            [n.name for n in ast.parse((ROOT / history.CONTROL).read_bytes()).body
             if isinstance(n, ast.FunctionDef)])

    def test_independent_metadata_extends_only_the_two_aarch64_fields(self):
        from hepta import cli
        from tools.hia_cli_discovery_compat import dual_version_capabilities
        prior = dual_version_capabilities()
        current = history.current_capabilities()
        self.assertEqual(current, cli.agent_capabilities())
        restored = copy.deepcopy(current)
        selfhost = restored['build']['selfhost']
        self.assertEqual(selfhost.pop('output_targets'),
                         ['x86_64-unknown-linux-gnu', 'aarch64-unknown-linux-gnu'])
        self.assertEqual(selfhost.pop('aarch64_scope'),
                         'explicit development cross compiler, scalar ELF object; no installation qualification')
        self.assertEqual(restored, prior)
        self.assertEqual(len(_SCOPE.controls.current_cases()), 71)
        old = _SCOPE.controls.cases(_SCOPE.controls.original_oracles(legacy=True))
        current_cases = _SCOPE.controls.current_cases()
        self.assertEqual([(r[0], r[1], r[2], r[3], r[7]) for r in current_cases[:61]],
                         [(r[0], r[1], r[2], r[3], r[7]) for r in old])

    def test_complete_current_entries_keep_the_entire_original_drivers_and_limits(self):
        from types import FunctionType
        from tools import qualify_hia_cli_discovery_current as entry
        for callers, source in ((False, history.QUALIFIER), (True, history.CALLER_QUALIFIER)):
            with self.subTest(path=source):
                held = history.SourceHistory(ROOT)
                try:
                    chosen = entry.selected_qualifier(held, callers=callers)
                    baseline = {'__name__': chosen['__name__'], '__package__': 'tools',
                                '__file__': str(ROOT / source)}
                    exec(compile(held.capture(source), str(ROOT / source), 'exec'), baseline)
                    changed = 'child' if callers else '_child'
                    functions = {key for key, value in baseline.items()
                                 if isinstance(value, FunctionType)
                                 and value.__globals__ is baseline}
                    self.assertEqual(functions, {key for key, value in chosen.items()
                        if isinstance(value, FunctionType)
                        and (value.__globals__ is chosen or key == changed)})
                    input_functions = {changed} if callers else {changed, 'qualify'}
                    for name in functions - input_functions:
                        self.assertEqual(chosen[name].__code__, baseline[name].__code__)
                        self.assertEqual(chosen[name].__defaults__, baseline[name].__defaults__)
                    if not callers:
                        self.assertTrue(held.qualifier_environment_ast['complete_inverse_identical'])
                        self.assertEqual(held.qualifier_environment_ast['fixture_statement_selections'], 1)
                        self.assertEqual(held.qualifier_environment_ast['additional_native_source_guards'], 0)
                    self.assertEqual(chosen['EXPECTED_IDS'], baseline['EXPECTED_IDS'])
                    original = chosen['original'] if callers else chosen
                    seconds = original.SECONDS if callers else original['SECONDS']
                    cleanup = original.CLEANUP_SECONDS if callers else original['CLEANUP_SECONDS']
                    self.assertEqual((seconds, cleanup), (180, 3))
                    self.assertEqual(Path(chosen['__file__']).name,
                        'qualify_hia_cli_discovery_current_callers.py' if callers
                        else 'qualify_hia_cli_discovery_current.py')
                    held.verify()
                finally:
                    held.close()

    def test_current_entries_refuse_mixed_source_and_preloaded_test_owners(self):
        import tests
        from unittest import mock
        from tools import qualify_hia_cli_discovery_current as entry
        with self.assertRaisesRegex(ValueError, 'explicit CLI qualifier kind'):
            entry.main([], callers=1)
        with self.assertRaisesRegex(ValueError, 'executing source'):
            entry.main([], callers=True, caller_source=b'wrong current entry')
        with self.assertRaisesRegex(ValueError, 'mixed CLI qualifier source'):
            entry.main([], caller_source=b'not a caller request')
        for callers in (False, True):
            held = history.SourceHistory(ROOT)
            try:
                selected = entry.selected_qualifier(held, callers=callers)
                for module in ('tests.test_hia_cli_discovery_json',
                               'tests.test_hia_cli_discovery_selection'):
                    with self.subTest(callers=callers, module=module):
                        sentinel = object()
                        with mock.patch.dict(sys.modules, {module: sentinel}):
                            with self.assertRaisesRegex(ValueError, 'select complete test modules once'):
                                selected['child' if callers else '_child'](Path('/absent-cli-request'))
                        self.assertNotEqual(sys.modules.get(module), sentinel)
                held.verify()
            finally:
                held.close()

    def test_actual_core_uses_complete_successors_and_the_real_worker_terminal(self):
        raw = (ROOT / '.github/workflows/hia-core.yml').read_text()
        for name in ('tests.test_hia_cli_discovery_source_successor',
                     'tests.test_hia_sqlite_default_package',
                     'tests.test_hia_sqlite_cold_metadata_successor',
                     'tests.test_hia_worker_ndu_workload_source'):
            self.assertEqual(raw.count("'" + name + "'"), 1, name)
        for old, current in (
                ('qualify_hia_cli_discovery_json.py', 'qualify_hia_cli_discovery_current.py'),
                ('qualify_hia_cli_discovery_callers.py', 'qualify_hia_cli_discovery_current_callers.py')):
            self.assertNotIn('python -B tools/' + old, raw)
            self.assertEqual(raw.count('python -B tools/' + current), 1)
        step = raw.split('      - name: Native worker request admission and ordinary request continuity\n', 1)[1].split('      - name:', 1)[0]
        self.assertIn('HEPTA_HIA_WORKER_REQUEST_COLD_REPORT: ${{ runner.temp }}/hia-cold.json', step)
        self.assertIn('HEPTA_HIA_WORKER_TERMINAL_EXECUTABLE: ${{ runner.temp }}/worker-request/hia-worker-terminal', step)
        prepare = raw.split('      - name: Build authenticated current reference fixture for complete CLI installed controls\n', 1)[1].split('      - name:', 1)[0]
        for name in ('HEPTA_HIA_TEST_PACKAGING_PYTHON', 'HEPTA_HIA_TEST_DISTRIBUTION_WHEEL',
                     'HEPTA_HIA_TEST_DISTRIBUTION_SHA256'):
            self.assertIn('"' + name + '"', prepare)
        self.assertIn('qualification_seconds=1830, cleanup_seconds=3', prepare)
        self.assertIn('verify_reference_wheel(wheel, current_sources())', prepare)
        self.assertLess(raw.index('      - name: Build authenticated current reference fixture'),
                        raw.index('      - name: Original complete CLI discovery JSON'))




    def test_checked_word_sha_keeps_the_complete_historical_author_and_domains(self):
        from tools import generate_hia_cli_discovery_json as generator
        name = 'tools/generate_hia_cli_discovery_json.py'
        original = _HELD.prior(name)
        self.assertEqual(history.pin(original), {
            'bytes': 34423, 'sha256': '526f0949ed39d0c0e1ba3adce00c3a2f2eebd52486ac47c6eaf63fa9563ded53'})
        namespace = {'__name__': 'tools._hia_cli_original_discovery_author',
                     '__package__': 'tools', '__file__': str(ROOT / name)}
        exec(compile(original, str(ROOT / name), 'exec'), namespace)
        capabilities = generator.capabilities_from_source(_HELD.prior('hepta/cli.py'))
        for version in (8, 9):
            with self.subTest(schema_version=version):
                old = namespace['generation'](capabilities=capabilities, schema_version=version)
                current = generator.generation(capabilities=capabilities, schema_version=version)
                self.assertEqual(current, old)
        current, report = generator.generation()
        self.assertEqual(current, (ROOT / 'examples/hia_bootstrap/cli_discovery_json.hepta').read_bytes())
        self.assertEqual(report['source_sha256'], history.CURRENT_GENERATION['source_sha256'])
        byte_hash = namespace['hash_functions'](word_memory=False)
        self.assertEqual(generator.hash_functions(word_memory=False), byte_hash)
        native_tree = ast.parse(generator.hash_functions(word_memory=True))
        body = native_tree.body[0]
        calls = [n.func.id for n in ast.walk(body)
                 if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)]
        self.assertNotIn('rotate', calls)
        self.assertNotIn('get', calls)
        self.assertNotIn('put', calls)
        self.assertIn('word_load', calls)
        self.assertIn('word_store', calls)

    def test_qualifier_environment_preserves_only_the_original_authenticated_fixture_triple(self):
        from unittest import mock
        from tools import qualify_hia_cli_discovery_current as entry
        held = history.SourceHistory(ROOT)
        try:
            selected = entry.selected_qualifier(held)
            get = selected['_current_reference_fixture_inputs']
            inputs = {'HEPTA_HIA_TEST_PACKAGING_PYTHON': '/absolute/packaging-python',
                      'HEPTA_HIA_TEST_DISTRIBUTION_WHEEL': '/absolute/source-bound-reference.whl',
                      'HEPTA_HIA_TEST_DISTRIBUTION_SHA256': '1' * 64}
            environment = dict(inputs, PATH='/usr/bin:/bin', HEPTA_HIA_CLI_NATIVE='forbidden',
                               HEPTA_HIA_AGENT_COLD_REPORT='forbidden', HEPTA_OTHER='forbidden')
            with mock.patch.dict(os.environ, environment, clear=True):
                self.assertEqual(get(), inputs)
                original = {key: value for key, value in os.environ.items()
                            if not key.startswith('HEPTA_')}
                current = {**original, **get()}
                self.assertEqual(current, {'PATH': '/usr/bin:/bin', **inputs})
            for bad in ({'HEPTA_HIA_TEST_DISTRIBUTION_WHEEL': '/absolute/input.whl'},
                        {'HEPTA_HIA_TEST_DISTRIBUTION_SHA256': '1' * 64},
                        {**inputs, 'HEPTA_HIA_TEST_DISTRIBUTION_SHA256': 'invalid'},
                        {**inputs, 'HEPTA_HIA_TEST_DISTRIBUTION_SHA256': 'A' * 64}):
                with self.subTest(environment=sorted(bad)):
                    with mock.patch.dict(os.environ, bad, clear=True):
                        with self.assertRaises(ValueError):
                            get()
            with mock.patch.dict(os.environ, {}, clear=True):
                self.assertEqual(get(), {})
            proof = held.qualifier_environment_ast
            self.assertTrue(proof['complete_inverse_identical'])
            self.assertEqual(proof['fixture_statement_selections'], 1)
            self.assertEqual(selected['SECONDS'], 180)
            self.assertEqual(selected['CLEANUP_SECONDS'], 3)
            held.verify()
        finally:
            held.close()



    def test_linear_hia_lowering_keeps_argument_effect_order_and_all_buffer_failures(self):
        from tools import generate_hia_cli_discovery_json as generator
        from hepta.hia_agent_assembly import assemble_program, render_assembly
        from hepta.hia_program_runtime import _Machine, _Owner, _View, HIAProgramTrap
        authored, _ = generator.source_program()
        nodes = ast.parse(authored).body
        helpers = generator.current_linear_helpers(nodes)
        name = 'tools/generate_hia_cli_discovery_json.py'
        namespace = {'__name__': 'tools._hia_cli_original_discovery_author',
                     '__package__': 'tools', '__file__': str(ROOT / name)}
        exec(compile(_HELD.prior(name), str(ROOT / name), 'exec'), namespace)
        probe = """
def probe(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    put(w, 64, 0)
    put(w, 96, 513)
    x = u16(w, next_offset(w))
    y = u32(w, next_offset(w))
    z = sha_get32(w, next_offset(w))
    sha_put32(o, 0, x + y + z)
    put(o, 8, record(2))
    return word_load(w, 64)
def next_offset(w:mutbuf) -> u64:
    value = word_load(w, 64)
    word_store(w, 64, value + 1)
    return 96
""" + '\n'.join(ast.unparse(node) for node in helpers.values())
        programs = [
            assemble_program(render_assembly(document(probe, word_memory=True)).encode())
            for document in (namespace['document'], generator.document)
        ]
        self.assertNotEqual(programs[0].canonical_bytes, programs[1].canonical_bytes)
        for work_size in (63, 64, 95, 96, 103, 104, 112):
            for output_size in (0, 7, 8, 15, 16, 23):
                with self.subTest(work=work_size, output=output_size):
                    observations = []
                    for program in programs:
                        owners = [_Owner(0, bytearray()), _Owner(1, bytearray(b'\x55' * output_size)),
                                  _Owner(2, bytearray(b'\xa5' * work_size))]
                        machine = _Machine(program, 10000, 8 << 20, None, 128)
                        try:
                            result = ('return', machine.invoke(machine.functions['f0'],
                                [_View(owners[0], False), _View(owners[1], True), _View(owners[2], True)]))
                        except HIAProgramTrap as error:
                            result = ('trap', error.code, str(error))
                        observations.append((result, [bytes(owner.data) for owner in owners],
                                             machine.resources()))
                    self.assertEqual(observations[0], observations[1])
                    result, memory, _ = observations[1]
                    if work_size >= 104 and output_size >= 16:
                        self.assertEqual(result, ('return', [3]))
                        self.assertEqual(int.from_bytes(memory[1][:8], 'little'), 1539)
                        self.assertEqual(int.from_bytes(memory[1][8:16], 'little'), 4104)
                        self.assertEqual(int.from_bytes(memory[2][64:72], 'little'), 3)
                    else:
                        self.assertEqual(result[:2], ('trap', 'bounds'))
        changed = copy.deepcopy(nodes)
        selected = next(node for node in changed if node.name == 'sha_put32')
        selected.body[0].value.args[2] = ast.Constant(0)
        with self.assertRaisesRegex(ValueError, 'linear helper body changed'):
            generator.current_linear_helpers(changed)


    def test_bounded_current_lowering_restores_the_entire_original_hia_ast(self):
        from tools import generate_hia_cli_discovery_json as generator
        from hepta.hia_agent_assembly import assemble_program, render_assembly
        source, _ = generator.source_program()
        original = ast.parse(source)
        nodes, selected, proof = generator.current_bounded_lowering(source)
        self.assertTrue(proof['complete_ast_inverse_identical'])
        self.assertEqual(proof['original_ast_sha256'], generator.CURRENT_BOUNDED_AST_SHA256)
        self.assertEqual(len(selected), 19)
        self.assertEqual({caller for caller, _ in selected}, generator.CURRENT_TABLE_CALLERS)
        current = ast.Module(body=nodes, type_ignores=[])
        restored = copy.deepcopy(current)
        restored.body[0].body[-2:-1] = copy.deepcopy(original.body[0].body[-3:-1])
        self.assertEqual(ast.dump(restored, include_attributes=False),
                         ast.dump(original, include_attributes=False))
        self.assertEqual(ast.unparse(current.body[0].body[-2]), 'copy_disjoint(o, w, n)')
        original_functions = {node.name: node for node in original.body}
        current_functions = {node.name: node for node in current.body}
        for name in set(original_functions) - {'discovery'}:
            self.assertEqual(ast.dump(current_functions[name], include_attributes=False),
                             ast.dump(original_functions[name], include_attributes=False))
        changed = copy.deepcopy(original)
        changed.body[0].body[-1].value = ast.Constant(0)
        changed_source = ast.unparse(ast.fix_missing_locations(changed))
        fallback, calls, relation = generator.current_bounded_lowering(changed_source)
        self.assertIsNone(relation)
        self.assertEqual(calls, frozenset())
        self.assertEqual(ast.dump(ast.Module(body=fallback, type_ignores=[]), include_attributes=False),
                         ast.dump(ast.parse(changed_source), include_attributes=False))
        generated = generator.document(source, word_memory=True)
        program = assemble_program(render_assembly(generated).encode())
        entry = generated['functions'][0]
        self.assertEqual([value['type'] for value in entry['params']],
                         ['readbuf', 'mutbuf', 'mutbuf'])
        operations = [op['op'] for block in entry['blocks'] for op in block['ops']]
        self.assertEqual(operations.count('borrow.read'), 1)
        self.assertEqual(operations.count('buffer.copy_range'), 1)
        self.assertEqual(operations.count('loan.end'), 1)
        self.assertEqual(program.canonical_bytes,
                         assemble_program((ROOT / 'examples/hia_bootstrap/cli_discovery_json.hepta').read_bytes()).canonical_bytes)

    def test_available_python_interpreters_generate_the_exact_frozen_current_source(self):
        # Execute the real author in each locally available interpreter.  The
        # original artifact, table, counts and AST pin are independent controls;
        # no interpreter's output becomes another interpreter's expected value.
        interpreters = {Path(sys.executable).resolve()}
        for name in ('python3.12', 'python3.13', 'python3.14'):
            executable = shutil.which(name)
            if executable is not None:
                interpreters.add(Path(executable).resolve())
        script = r'''import ast,hashlib,json,pathlib,sys
sys.path.insert(0,sys.argv[1])
from tools import generate_hia_cli_discovery_json as generator
source,metadata=generator.source_program()
nodes,calls,proof=generator.current_bounded_lowering(source)
raw,report=generator.generation()
assert raw==generator.TARGET.read_bytes(), 'current discovery differs from the frozen artifact'
assert proof is not None and proof['complete_ast_inverse_identical']
assert proof['original_ast_sha256']==generator.CURRENT_BOUNDED_AST_SHA256
assert len(calls)==19
print(json.dumps({'python':list(sys.version_info[:3]),
 'source_sha256':hashlib.sha256(source.encode()).hexdigest(),
 'generation':{name:report[name] for name in
  ('source_sha256','source_bytes','counts','table_sha256')},
 'original_ast_sha256':proof['original_ast_sha256']}))
'''
        sources = set()
        for executable in sorted(interpreters):
            with self.subTest(interpreter=str(executable)):
                result = subprocess.run([str(executable), '-I', '-B', '-c', script, str(ROOT)],
                                        capture_output=True, text=True, timeout=60, check=False)
                self.assertEqual(result.returncode, 0, result.stderr)
                observed = json.loads(result.stdout)
                self.assertEqual(observed['generation'], history.CURRENT_GENERATION)
                self.assertEqual(observed['original_ast_sha256'],
                                 'fb882ab9abab50780fd72e6b93624ca76b6194375f2b8132eb7e8e6218689d6f')
                sources.add(observed['source_sha256'])
        self.assertEqual(len(sources), 1)

    def test_bounded_ast_identity_ignores_only_empty_display_fields_and_retains_semantics(self):
        from tools import generate_hia_cli_discovery_json as generator
        source, _ = generator.source_program()
        original = ast.parse(source)
        before = ast.dump(original, include_attributes=False)
        frozen = generator.bounded_ast_dump(original)
        self.assertEqual(sha256(frozen.encode()).hexdigest(), generator.CURRENT_BOUNDED_AST_SHA256)
        display = copy.deepcopy(original)
        for node in ast.walk(display):
            node._fields = tuple(name for name in node._fields
                                 if not (isinstance(getattr(node, name, None), list)
                                         and not getattr(node, name)))
        self.assertEqual(generator.bounded_ast_dump(display), frozen)
        self.assertEqual(ast.dump(original, include_attributes=False), before)
        self.assertIn('value=None', generator.bounded_ast_dump(ast.parse('None')))

        mutations = []
        changed = copy.deepcopy(original)
        changed.body[0].body[-1].value = ast.Constant(0)
        mutations.append(('return', changed))
        changed = copy.deepcopy(original)
        seed = next(node for node in changed.body if node.name == 'seed_0')
        seed.body[0].value.args[2].value ^= 1
        mutations.append(('table seed word', changed))
        changed = copy.deepcopy(original)
        changed.body[0].args.args[2].annotation.id = 'readbuf'
        mutations.append(('formal ownership', changed))
        changed = copy.deepcopy(original)
        changed.body[0].decorator_list.append(ast.Name(id='changed', ctx=ast.Load()))
        mutations.append(('nonempty decorators', changed))
        changed = copy.deepcopy(original)
        call = next(node for node in ast.walk(changed) if isinstance(node, ast.Call))
        call.keywords.append(ast.keyword(arg='changed', value=ast.Constant(1)))
        mutations.append(('nonempty keywords', changed))
        for label, changed in mutations:
            with self.subTest(semantic_change=label):
                self.assertNotEqual(generator.bounded_ast_dump(changed), frozen)
                text = ast.unparse(ast.fix_missing_locations(changed))
                nodes, calls, proof = generator.current_bounded_lowering(text)
                self.assertIsNone(proof)
                self.assertEqual(calls, frozenset())
                self.assertEqual(ast.dump(ast.Module(body=nodes, type_ignores=[]), include_attributes=False),
                                 ast.dump(ast.parse(text), include_attributes=False))

    def test_bounded_table_relation_rejects_invalid_references_and_physical_extents(self):
        from tools import generate_hia_cli_discovery_json as generator
        table, _, _ = generator.structured_table()
        schemas = len(generator.metadata_domain()[0])
        proof = generator.current_table_bounds(table, schemas)
        self.assertEqual(proof['table_sha256'], generator.CURRENT_TABLE_SHA256)
        self.assertLess(proof['table_end'], generator.STACK_BASE)
        self.assertLess(proof['every_widened_load_end_below'], proof['entry_workspace_minimum'])
        trials = []
        for kind in (4, 5, 6, 7, 8):
            index = next(i for i, (k, flags, data) in enumerate(table.nodes) if k == kind)
            changed = copy.deepcopy(table)
            k, flags, data = changed.nodes[index]
            if kind == 4:
                data = ((len(table.nodes) + 1, 1),)
            elif kind == 5:
                data = ((0, 1),)
            else:
                data = (*data[:-1], len(table.nodes) + 1)
            changed.nodes[index] = (k, flags, data)
            trials.append(changed)
        changed = copy.deepcopy(table)
        index = next(i for i, (kind, flags, data) in enumerate(table.nodes) if kind == 3)
        kind, flags, _ = changed.nodes[index]
        changed.nodes[index] = (kind, flags, b'x' * 40000)
        trials.append(changed)
        changed = copy.deepcopy(table)
        index = next(i for i, (kind, flags, data) in enumerate(table.nodes) if kind == 4)
        kind, flags, data = changed.nodes[index]
        changed.nodes[index] = (kind, flags, ((data[0][0], schemas + 1),))
        trials.append(changed)
        for index, changed in enumerate(trials):
            with self.subTest(rejected_table=index):
                with self.assertRaises((ValueError, AssertionError)):
                    generator.current_table_bounds(changed, schemas)


if __name__ == '__main__':
    unittest.main()
