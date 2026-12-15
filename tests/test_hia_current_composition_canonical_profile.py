"""Source/data controls only; no native construction or qualification is run."""
import ast
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import patch

from tools import hia_current_composition_canonical_profile as current


ROOT = Path(__file__).resolve().parents[1]


def raw(name):
    return (ROOT / name).read_bytes()


def functions(tree):
    return {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}


def owner(seconds):
    return {'schema': 'hepta.hia.selfhost-process-owner.v1', 'status': 'OWNED_PROCESS_COMPLETED',
            'qualification_seconds': seconds, 'cleanup_seconds': 3, 'returncode': 0,
            'supervisor_returncode': 0, 'timed_out': False, 'qualification_started': True,
            'preparation_completed': True, 'exit_observed_before_deadline': True,
            'event_overflow': False, 'historical_descendant_inventory_complete': False,
            'cleanup': {'attempted': True, 'complete': True, 'deadline_exceeded': False,
                        'leader_reaped': True, 'observed_echild': True,
                        'remaining_direct_children': [], 'errors': []}}


def normal_fixture():
    """Synthetic argv/owner shape, not an actual execution receipt."""
    root = Path('/exact/current/source')
    authority = str(root / 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json')
    producer = '/exact/current/preseed/products/hia-source-contract'
    worker = ['--native-source-authority', authority, '--ndu-profile', 'current-composition-ndu-v1']
    rows = (
        ('release-source-dependencies', 'tools.hia_native_release_dependencies', ['--check-source-files']),
        ('release-stage-recipes', 'tools.generate_hia_release_stage_recipes', []),
        ('worker-native-authority', 'tools.generate_hia_native_worker_sources', worker),
        ('source-qualification-phases', 'tools.generate_hia_cold_source_phase_plans', ['--source', str(root)]),
        ('native-contract-producer', None, [producer]),
        ('worker-native-authority-check', 'tools.generate_hia_native_worker_sources', [*worker, '--check']),
        ('source_release_cold_admit-check', 'tools.generate_hia_source_release_cold_admit',
         ['--contract-root', str(root), '--native-source-authority', authority, '--check']),
        ('cold_report_admit-check', 'tools.generate_hia_cold_report_admit',
         ['--contract-root', str(root), '--native-source-authority', authority, '--check']),
        ('release-stage-recipes-check', 'tools.generate_hia_release_stage_recipes', ['--check']),
        ('source-qualification-phases-check', 'tools.generate_hia_cold_source_phase_plans',
         ['--source', str(root), '--check']),
        ('release-contract-check', 'tools.generate_hia_selfhost_contract', ['--check']),
    )
    calls = []
    for label, module, args in rows:
        code = (f'import sys,runpy;sys.path.insert(0,{str(root)!r});'
                f'sys.argv=[{module!r}]+ {args!r};runpy.run_module({module!r},run_name=\'__main__\')')
        calls.append({'label': label, 'returncode': 0,
                      'argv': args if module is None else ['/usr/bin/python3', '-I', '-B', '-c', code],
                      'process_ownership': owner(30 if module is None else 120)})
    return root, {'native_producer': {'path': producer}, 'calls': calls,
                 'ndu_construction_profile': 'current-composition-ndu-v1',
                 'source_phase_recipe_profile': 'current-source-length-frame-v1',
                 'qualification_factory_profile': 'current-word-factory-v1'}


def actual_selection():
    """Read actual committed bytes under the reader's original -I -B discipline."""
    selected = current._Selection(current.PROFILE)
    try:
        exported = selected.program('--export')
        bound = selected.program('--bind')
        assert bound.PROFILE == current.PROFILE
        assert bound.modules().retained is selected.original.retained
        assert bound.modules().export.check_preparation_selection.__self__ is selected
        assert bound.modules().export.reviewed_metadata.__self__ is selected
        assert exported.__file__ == str(ROOT / current.EXPORT)
        selected.checked_readers(bound.modules(), selected.source.read)
        authority = json.loads(raw(current.AUTHORITY))['paths']
        assert len(authority) == 1913 and set(authority).issubset(selected.source.inputs)
        for name, expected in ((current.METADATA, current.METADATA_PIN),
                               (current.AUTHORITY, current.AUTHORITY_PIN)):
            captured = selected.capture.rows[str(ROOT / name)]
            assert (captured['bytes'], captured['sha256']) == expected
        assert raw(current.SELF) == current.EXECUTED_SOURCE
        return {'actual_sources': len(authority), 'readers': ['--export', '--bind'],
                'native_executed': False, 'publication_executed': False}
    finally:
        selected.verify()


class CurrentCompositionCanonicalSourceTests(unittest.TestCase):
    def test_actual_committed_source_selects_both_private_readers_without_native_execution(self):
        code = ('import sys,json;sys.path.insert(0,' + repr(str(ROOT)) + ');'
                'from tests.test_hia_current_composition_canonical_profile import actual_selection;'
                'print(json.dumps(actual_selection(),sort_keys=True))')
        observed = subprocess.run([sys.executable, '-I', '-B', '-c', code],
                                  cwd=ROOT, capture_output=True, timeout=120)
        self.assertEqual(observed.returncode, 0, observed.stderr.decode(errors='replace'))
        self.assertEqual(observed.stderr, b'')
        self.assertEqual(json.loads(observed.stdout), {'actual_sources': 1913,
                         'readers': ['--export', '--bind'], 'native_executed': False,
                         'publication_executed': False})

    def test_fixed_native_catalog_and_profile_use_actual_bytes(self):
        current._native_profile(raw)
        actual = raw(current.PROFILE_RESOURCE)
        for replacement in (actual.replace(b'native-c703-v1', b'agent-extended-v1'), actual + b' '):
            with self.assertRaises(ValueError):
                current._native_profile(lambda name: replacement if name == current.PROFILE_RESOURCE else raw(name))
        with self.assertRaises(ValueError):
            current._native_profile(lambda name: raw(name)[:-1] if name == current.TOOL_CATALOG else raw(name))

    def test_four_named_metadata_comparisons_recover_complete_retained_bytes(self):
        original = raw(current.METADATA)
        previous = current.metadata_predecessor(original)
        self.assertEqual(current.pin(original), current.METADATA_PIN)
        self.assertEqual(current.pin(previous), current.PREVIOUS_METADATA_PIN)
        old, new = json.loads(previous), json.loads(original)
        for index, before, after in current.METADATA_RELATION:
            self.assertEqual(old['native_cold_qualification']['phase_plan_catalog'][index]['plan_sha256'], before)
            self.assertEqual(new['native_cold_qualification']['phase_plan_catalog'][index]['plan_sha256'], after)
            old['native_cold_qualification']['phase_plan_catalog'][index]['plan_sha256'] = after
        self.assertEqual(old, new)
        self.assertEqual(raw(current.METADATA), original)
        for invalid in (previous, original + b' ', original.replace(b'180', b'181', 1)):
            with self.assertRaises(ValueError):
                current.metadata_predecessor(invalid)

    def test_binding_changes_only_declared_functions_and_complete_literal_domains(self):
        original = ast.parse(raw(current.BINDER))
        selected = current.binding_program(raw(current.BINDER))
        old, new = functions(original), functions(selected)
        self.assertEqual(set(old), set(new))
        changed = {name for name in old if ast.dump(old[name]) != ast.dump(new[name])}
        self.assertEqual(changed, {'report_scopes', 'check_bootstrap', 'bind', 'modules', 'checked_readers'})
        for name, count, products in (('report_scopes', 3, 2), ('check_bootstrap', 1, 1), ('bind', 1, 0)):
            values = [n.value for n in ast.walk(new[name]) if isinstance(n, ast.Constant) and type(n.value) is int]
            self.assertEqual(values.count(1913), count)
            self.assertEqual(values.count(48), products)
            self.assertNotIn(1884, values)
            self.assertNotIn(51, values)
        self.assertEqual(sum(isinstance(n, ast.Constant) and type(n.value) is int and n.value == 51
                             for n in ast.walk(original)), 3)
        with self.assertRaises(ValueError):
            current.binding_program(raw(current.BINDER) + b'\n')

    def test_export_keeps_all_other_bodies_and_requires_explicit_profile(self):
        original = ast.parse(raw(current.EXPORT))
        selected = current.export_program(raw(current.EXPORT))
        old, new = functions(original), functions(selected)
        self.assertEqual(set(old), set(new))
        self.assertEqual({name for name in old if ast.dump(old[name]) != ast.dump(new[name])},
                         {'check_preparation', 'main'})
        for name in ('check_preseed', 'check_owner_derivation', 'check_construction', 'owned_receipt'):
            self.assertEqual(ast.dump(old[name]), ast.dump(new[name]))
        self.assertIn(repr(current.PROFILE), ast.unparse(new['main']))
        self.assertEqual(current.pin(raw(current.EXPORT)), current.SOURCE_PINS[current.EXPORT])

    def test_all_forty_eight_actual_named_publications_are_required(self):
        plan = raw(current.BUILD_PLAN)
        products = {row[3]: {'bytes': 17, 'sha256': 'a' * 64} for row in current.INSTALLED}
        report = {'installed_count': 48, 'installed': products}
        self.assertTrue(current.check_inventory(plan, report, products))
        self.assertIn('roots/artifact-055-qualification_factory', products)
        broken = dict(products)
        broken['roots/arbitrary-same-count'] = broken.pop('roots/artifact-055-qualification_factory')
        with self.assertRaises(ValueError):
            current.check_inventory(plan, {'installed_count': 48, 'installed': broken}, broken)
        for count in (47, 49, 51, True):
            with self.assertRaises(ValueError):
                current.check_inventory(plan, dict(report, installed_count=count), products)
        with self.assertRaises(ValueError):
            current.check_inventory(plan + b'\n', report, products)

    def test_current_normal_call_contract_rejects_legacy_and_missing_selection(self):
        root, report = normal_fixture()
        current.check_calls(root, report)
        for field in ('ndu_construction_profile', 'source_phase_recipe_profile', 'qualification_factory_profile'):
            invalid = deepcopy(report)
            del invalid[field]
            with self.assertRaises(ValueError):
                current.check_calls(root, invalid)
        for field in ('borrowed_u64_successor', 'scalar_workspace_source_successor', 'unified_runtime_source_successor'):
            with self.assertRaises(ValueError):
                current.check_calls(root, dict(report, **{field: {}}))
        invalid = deepcopy(report)
        invalid['calls'][2]['argv'][-1] = invalid['calls'][2]['argv'][-1].replace(
            "['--native-source-authority'", "['--worker', '--native-source-authority'", 1)
        with self.assertRaises(ValueError):
            current.check_calls(root, invalid)

    def test_original_normal_budgets_ownership_and_call_order_remain_required(self):
        root, report = normal_fixture()
        for label, field, value in ((0, 'qualification_seconds', 121), (4, 'qualification_seconds', 31),
                                    (0, 'timed_out', True), (0, 'preparation_completed', False),
                                    (0, 'historical_descendant_inventory_complete', True)):
            invalid = deepcopy(report)
            invalid['calls'][label]['process_ownership'][field] = value
            with self.assertRaises(ValueError):
                current.check_calls(root, invalid)
        invalid = deepcopy(report)
        invalid['calls'][0]['process_ownership']['cleanup']['observed_echild'] = False
        with self.assertRaises(ValueError):
            current.check_calls(root, invalid)
        invalid = deepcopy(report)
        invalid['calls'][0], invalid['calls'][1] = invalid['calls'][1], invalid['calls'][0]
        with self.assertRaises(ValueError):
            current.check_calls(root, invalid)

    def test_metadata_inverse_is_only_a_comparison_and_current_read_is_retained(self):
        actual = raw(current.METADATA)
        captures, comparisons = [], []
        def read(name):
            captures.append((name, actual))
            return actual
        def retained(value):
            comparisons.append(value)
            return 479890
        selected = object.__new__(current._Selection)
        selected.source = SimpleNamespace(read=read)
        selected.original = SimpleNamespace(export=SimpleNamespace(reviewed_metadata=retained))
        self.assertEqual(selected.metadata(actual), 479890)
        self.assertEqual(captures, [(current.METADATA, actual)])
        self.assertEqual([current.pin(value) for value in comparisons], [current.PREVIOUS_METADATA_PIN])
        self.assertEqual(raw(current.METADATA), actual)
        with self.assertRaises(ValueError):
            selected.metadata(comparisons[0])
        self.assertEqual(len(comparisons), 1)

    def test_private_view_identity_complete_names_nested_data_and_order(self):
        view = SimpleNamespace(first={'items': [1, 2]}, second=object())
        guard = current._ViewGuard(view)
        original = dict(vars(view))
        guard.verify()
        view.first['items'][0] = True
        with self.assertRaises(ValueError):
            guard.verify()
        view.first['items'][0] = 1
        guard.verify()
        del view.first
        view.first = original['first']
        with self.assertRaises(ValueError):
            guard.verify()
        vars(view).clear()
        vars(view).update(original)
        guard.verify()
        view.second = object()
        with self.assertRaises(ValueError):
            guard.verify()
        view.second = original['second']
        guard.verify()

    def test_private_function_and_private_class_method_mutations_reject(self):
        module = ModuleType('canonical_private_test')
        exec('def value():\n    return 1\nclass Original:\n    def value(self):\n        return 2\n', vars(module))
        guard = current._ViewGuard(module)
        old_code = module.Original.value.__code__
        try:
            module.Original.value.__code__ = (lambda self: 9).__code__
            with self.assertRaises(ValueError):
                guard.verify()
        finally:
            module.Original.value.__code__ = old_code
        guard.verify()
        old = module.value.__defaults__
        try:
            module.value.__defaults__ = (False,)
            with self.assertRaises(ValueError):
                guard.verify()
        finally:
            module.value.__defaults__ = old
        guard.verify()

    def test_loaded_reader_code_defaults_and_fixed_literals_are_bound(self):
        source = raw(current.SELF)
        current._loaded_functions(current, source)
        original = current.pin.__code__
        try:
            current.pin.__code__ = (lambda raw: (0, 'a' * 64)).__code__
            with self.assertRaises(ValueError):
                current._loaded_functions(current, source)
        finally:
            current.pin.__code__ = original
        with patch.object(current, 'PROFILE', 'arbitrary'):
            with self.assertRaises(ValueError):
                current._loaded_functions(current, source)
        current._loaded_functions(current, source)

    def test_unknown_profile_is_rejected_before_source_access(self):
        with patch.object(Path, 'read_bytes', side_effect=AssertionError('source accessed')):
            for profile in (None, 'native-unified-runtime-1889-stage37-v1', 'arbitrary'):
                with self.assertRaisesRegex(ValueError, 'unknown explicit canonical profile'):
                    current._Selection(profile)

    def test_failed_loaded_guard_does_not_skip_physical_and_head_postflight(self):
        events = []
        selected = object.__new__(current._Selection)
        def loaded():
            events.append('loaded')
            raise ValueError('first loaded failure')
        def first():
            events.append('first physical')
            raise OSError('physical failure')
        def second():
            events.append('second physical')
        def git(root):
            events.append('actual head')
            return {'head': 'same'}
        selected.check_loaded = loaded
        selected.captures = [SimpleNamespace(verify=first), SimpleNamespace(verify=second)]
        selected.retained = SimpleNamespace(git_identity=git)
        selected.identity = {'head': 'same'}
        with self.assertRaisesRegex(ValueError, 'first loaded failure') as caught:
            selected.verify()
        self.assertEqual(events, ['loaded', 'first physical', 'second physical', 'actual head'])
        self.assertIn('physical failure', '\n'.join(caught.exception.__notes__))


class CurrentCompositionFrontendSourceTests(unittest.TestCase):
    def test_two_exact_current_sources_recover_complete_retained_bytes(self):
        from tools import author_hia_current_composition_distribution_frontend as author
        for name, inverse, before, after in (
            (author.DISTRIBUTION, author.distribution_predecessor,
             author.DISTRIBUTION_BEFORE, author.DISTRIBUTION_AFTER),
            (author.RELEASE_ENTRY, author.release_entry_predecessor,
             author.RELEASE_ENTRY_BEFORE, author.RELEASE_ENTRY_AFTER),
        ):
            actual = raw(name)
            self.assertEqual(author.pin(actual), after)
            retained = inverse(actual)
            self.assertEqual(author.pin(retained), before)
            self.assertEqual(raw(name), actual)
            for invalid in (retained, actual + b'\n', actual[:-1], bytearray(actual)):
                with self.assertRaises(ValueError):
                    inverse(invalid)

    def test_private_author_programs_keep_all_other_complete_definitions(self):
        from tools import author_hia_current_composition_distribution_frontend as author
        original = ast.parse(raw(author.PARENT))
        selected = author.frontend_program(raw(author.PARENT))
        old, new = functions(original), functions(selected)
        self.assertEqual(set(old), set(new))
        self.assertEqual({name for name in old if current._shape(old[name]) != current._shape(new[name])},
                         {'_selected_history', 'selected_program', 'main'})
        for name in set(old) - {'_selected_history', 'selected_program', 'main'}:
            self.assertEqual(current._shape(old[name]), current._shape(new[name]))
        typed = author.typed_entry_program(raw(author.TYPED))
        self.assertEqual([node.name for node in typed.body], ['selected_entry'])
        original_entry = functions(ast.parse(raw(author.TYPED)))['selected_entry']
        selected_entry = deepcopy(typed.body[0])
        insertion = next(i for i, n in enumerate(selected_entry.body)
                         if isinstance(n, ast.Assign)
                         and current._shape(n.targets[0]) == current._shape(
                             ast.parse('retained[_CURRENT_RELEASE_ENTRY] = None').body[0].targets[0]))
        del selected_entry.body[insertion:insertion + 4]
        self.assertEqual(current._shape(selected_entry), current._shape(original_entry))

    def test_current_consumers_and_all_inherited_json_helpers_are_preserved(self):
        from tools import author_hia_current_composition_distribution_frontend as author
        from tools import generate_hia_native_distribution_entry as entry
        actual = raw(author.DISTRIBUTION)
        self.assertEqual(actual.count(author.DISTRIBUTION_GUARD), 2)
        old = author.distribution_predecessor(actual)
        before, after = functions(ast.parse(old)), functions(ast.parse(actual))
        self.assertEqual(set(before), set(after))
        self.assertEqual({n for n in before if current._shape(before[n]) != current._shape(after[n])},
                         {'prepare_metadata', '_invoke_distribution'})
        current_entry = raw(author.RELEASE_ENTRY)
        previous_entry = author.release_entry_predecessor(current_entry)
        self.assertEqual([i for i, (a, b) in enumerate(zip(previous_entry, current_entry)) if a != b],
                         [8117])
        old_helpers = entry._json_helpers(previous_entry.decode()).encode()
        new_helpers = entry._json_helpers(current_entry.decode()).encode()
        self.assertEqual(old_helpers, new_helpers)
        self.assertEqual(author.pin(new_helpers), author.JSON_HELPERS_PIN)
        self.assertEqual(len(ast.parse(new_helpers).body), 17)

    def test_actual_normal_frontend_author_generates_five_current_outputs(self):
        from tempfile import TemporaryDirectory
        from tools import author_hia_current_composition_distribution_frontend as author
        head = subprocess.check_output(['/usr/bin/git', '--no-replace-objects', '-C', str(ROOT),
                                        'rev-parse', 'HEAD'], timeout=30).decode().strip()
        tree = subprocess.check_output(['/usr/bin/git', '--no-replace-objects', '-C', str(ROOT),
                                        'rev-parse', 'HEAD^{tree}'], timeout=30).decode().strip()
        with TemporaryDirectory(prefix='hia-current-frontend-source-control-') as directory:
            output = Path(directory) / 'authoring'
            module = 'tools.author_hia_current_composition_distribution_frontend'
            arguments = ['--source', str(ROOT), '--expected-head', head, '--expected-tree', tree,
                         '--output', str(output), '--source-profile', author.PROFILE]
            code = ('import sys,runpy;sys.path.insert(0,' + repr(str(ROOT)) + ');'
                    'sys.argv=[' + repr(module) + ']+' + repr(arguments)
                    + ';runpy.run_module(' + repr(module) + ',run_name="__main__")')
            observed = subprocess.run([sys.executable, '-I', '-B', '-c', code],
                                      capture_output=True, timeout=120)
            self.assertEqual(observed.returncode, 0, observed.stderr.decode())
            report = json.loads((output / 'report.json').read_bytes())
            self.assertTrue(report['passed'])
            self.assertTrue(report['normal_source_imports'])
            self.assertFalse(report['native_executed'])
            self.assertFalse(report['whole_native_distribution_qualified'])
            self.assertEqual(report['source_before'], report['source_after'])
            self.assertEqual(report['source_before']['head'], head)
            self.assertEqual(report['source_before']['tree'], tree)
            expected = {'examples/hia_bootstrap/' + role + '.hepta' for role in
                        ('native_distribution_entry', 'native_distribution_entry_packer',
                         'native_distribution_entry_bind', 'subprocess_wheel', 'subprocess_wheel_packer')}
            self.assertEqual(set(report['outputs']), expected)
            for name in expected:
                self.assertEqual((output / name).read_bytes(), raw(name))
                self.assertTrue(report['outputs'][name]['checked_in_bytes_equal'])
            for name, expected_pin in ((author.DISTRIBUTION, author.DISTRIBUTION_AFTER),
                                       (author.RELEASE_ENTRY, author.RELEASE_ENTRY_AFTER),
                                       (author.SELF, author.pin(raw(author.SELF)))):
                row = report['author_inputs'][name]
                self.assertEqual((row['bytes'], row['sha256']), expected_pin)
                captured = report['capture'][str(ROOT / name)]
                self.assertEqual((captured['bytes'], captured['sha256']), expected_pin)
            selected = report['entry_layout']['scalar_workspace_frontend_source_selection'][
                'current_composition_frontend_source_selection']
            self.assertEqual(selected['profile'], author.PROFILE)
            self.assertFalse(selected['physical_capture_rows_rewritten'])
            self.assertFalse(selected['actual_consumer_profile_guards_changed'])
            self.assertFalse(selected['actual_release_entry_ppid_changed'])
            self.assertFalse(selected['native_executed'])
            self.assertEqual(selected['complete_inherited_json_helpers'], author.record(author.JSON_HELPERS_PIN))

    def test_explicit_unknown_frontend_profile_rejects_before_input_reads(self):
        from tools import author_hia_current_composition_distribution_frontend as author
        with patch.object(Path, 'read_bytes', side_effect=AssertionError('source accessed')):
            for profile in ('arbitrary', 'native-unified-runtime-1889-stage37-v1'):
                with patch.object(sys, 'argv', ['author', '--source-profile', profile]):
                    with self.assertRaisesRegex(ValueError, 'unknown explicit current frontend profile'):
                        author.main()
            with patch.object(sys, 'argv', ['author']):
                with self.assertRaisesRegex(ValueError, 'one explicit current profile required'):
                    author.main()


if __name__ == '__main__':
    unittest.main()
