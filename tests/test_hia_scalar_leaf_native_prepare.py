"""Exact current source composition, retained refusal and preparation controls."""
import ast
from copy import deepcopy
from difflib import SequenceMatcher
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

from tools import hia_scalar_leaf_native_prepare as leaf
from tools import hia_native_encoder_profile as encoder
from tools import hia_native_encoder_source_successor as source
from tools import hia_scalar_workspace_native_prepare as workspace
from tools import hia_native_package_cli_history as custody

ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return (ROOT / name).read_bytes()


def row(name, before, after):
    old, new = before.splitlines(keepends=True), after.splitlines(keepends=True)
    a, b = [0], [0]
    for line in old:
        a.append(a[-1] + len(line))
    for line in new:
        b.append(b[-1] + len(line))
    edits = [{'old_offset': a[i], 'new_offset': b[k],
              'old_hex': b''.join(old[i:j]).hex(), 'new_hex': b''.join(new[k:l]).hex()}
             for kind, i, j, k, l in SequenceMatcher(None, old, new, autojunk=False).get_opcodes()
             if kind != 'equal']
    return {'path': name, 'before': source.pin(before), 'after': source.pin(after), 'edits': edits}


class ScalarLeafNativePreparationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.selected = leaf.relation(read)

    def test_complete_source_relations_and_original_pins_are_preserved(self):
        capture = custody._Capture(ROOT)
        current = leaf.relation(capture.take)
        previous = leaf.PreviousInputs(capture, current)
        original = source.relation(previous.take)
        self.assertEqual(original['qualification'], source.QUALIFICATION)
        for name in leaf.RELATIONS:
            actual = capture.take(name)
            before = previous.take(name)
            self.assertEqual(source.pin(before), current['source_relations'][name]['before'])
            self.assertEqual(source.pin(actual), current['source_relations'][name]['after'])
            self.assertEqual(capture.take(name), actual)
        self.assertEqual({name: source.pin(read(name)) for name in leaf.PARENTS},
                         current['parents'])
        capture.verify()

    def test_actual_current_selection_executes_the_retained_physical_domain(self):
        selection = leaf.preparation().capture_selection()
        observed = selection.record()
        self.assertEqual((observed['source_count'], observed['cold_source_count']), (1890, 1889))
        self.assertEqual((observed['release']['stages'], observed['release']['publications']), (38, 154))
        previous = observed['release']['retained_encoder_domain']
        self.assertEqual((previous['source_count'], previous['cold_source_count']), (1885, 1884))
        self.assertEqual((previous['stages'], previous['publications']), (37, 153))
        self.assertEqual(previous['comparison'], 'ACTUAL_PHYSICAL_PREDECESSOR_DATA_ONLY')
        self.assertEqual(previous['selection_sources'], len(self.selected['retained_selection']))
        self.assertTrue(observed['original_main_ast_inverse'])
        for name in ('historical_qualification_transferred', 'native_execution_claimed',
                     'whole_cold_qualified', 'whole_native_delivery_qualified'):
            self.assertIs(observed[name], False)
        selection.verify()

    def test_original_1885_and_1884_readers_refuse_current_bytes(self):
        with self.assertRaises(ValueError):
            source.relation(read)
        with self.assertRaises(ValueError):
            workspace._checked_catalogs(custody._Capture(ROOT))
        with self.assertRaises(ValueError):
            encoder.preparation().capture_selection()

    def test_each_actual_source_and_parent_mutation_is_refused(self):
        names = {*leaf.RELATIONS, *leaf.REGISTERED_MEMBERS, *leaf.PARENTS}
        for changed in sorted(names):
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                leaf.relation(lambda name: read(name) + (b'\n' if name == changed else b''))

    def test_same_count_catalog_substitution_is_refused(self):
        for name, key in ((leaf.AUTHORITY, 'paths'), (leaf.COLD, 'files')):
            value = json.loads(read(name))
            value[key] = sorted(['examples/hia_bootstrap/undeclared.hepta',
                                 *value[key][1:]])
            raw = source.canonical(value)
            with self.subTest(name=name), self.assertRaises(ValueError):
                leaf.relation(lambda path: raw if path == name else read(path))

    def test_four_exact_registration_blocks_reject_other_edits(self):
        selected = self.selected
        names = ('MANIFEST.in', 'tools/hia_selfhost_contract.py')
        before = tuple(leaf.predecessor(read(name), name, selected) for name in names)
        self.assertEqual(leaf.registration_bytes(*before), tuple(read(name) for name in names))
        self.assertEqual(len(leaf.REGISTRATION_BLOCKS), 4)
        self.assertEqual(len(leaf.REGISTERED_MEMBERS), 30)
        for name, original in zip(names, before):
            for suffix in (b'\n# undeclared addition\n', b'\n'):
                actual = read(name) + suffix
                changed = deepcopy(selected)
                changed['source_relations'][name] = row(name, original, actual)
                with self.subTest(name=name, suffix=suffix), self.assertRaises(ValueError):
                    leaf._registration(changed, lambda path: actual if path == name else read(path))

    def test_original_native_preparation_assertions_and_process_bodies_remain(self):
        actual = leaf.preparation_program(read('tools/hia_scalar_workspace_native_prepare.py'))
        retained = encoder.preparation_program(read('tools/hia_scalar_workspace_native_prepare.py'))
        for name in ('selected_main', '_program', 'preparation_function', 'main'):
            def function(tree):
                return next(node for node in tree.body
                            if isinstance(node, ast.FunctionDef) and node.name == name)
            self.assertEqual(ast.dump(function(actual), include_attributes=False),
                             ast.dump(function(retained), include_attributes=False))
        prepared = leaf.preparation()
        original = prepared._original('prepare')[1]
        selected = prepared.selected_main(original)
        old_main = next(node for node in ast.parse(original).body
                        if isinstance(node, ast.FunctionDef) and node.name == 'main')
        self.assertEqual([ast.dump(node, include_attributes=False)
                          for node in ast.walk(old_main) if isinstance(node, ast.Assert)],
                         [ast.dump(node, include_attributes=False)
                          for node in ast.walk(selected) if isinstance(node, ast.Assert)])

    def test_original_seven_construction_plans_and_ndu_domain_remain(self):
        prepared = leaf.preparation()
        self.assertEqual(prepared.CONSTRUCTION_PLANS, workspace.CONSTRUCTION_PLANS)
        self.assertEqual(len(prepared.CONSTRUCTION_PLANS), 7)
        self.assertEqual(prepared.NDU_POLICY_PIN, workspace.NDU_POLICY_PIN)
        self.assertEqual(prepared.constructor.PROFILE, workspace.constructor.PROFILE)
        self.assertEqual(prepared.PINS['prepare'], workspace.PINS['prepare'])
        self.assertEqual(set(prepared.PINS), set(workspace.PINS))
        self.assertEqual({name: value for name, value in prepared.PINS.items() if name != 'catalog'},
                         {name: value for name, value in workspace.PINS.items() if name != 'catalog'})

    def test_loaded_selection_function_changes_are_refused(self):
        with patch.object(leaf.PreviousInputs, 'take', lambda self, name: read(name)):
            with self.assertRaises(ValueError):
                leaf.relation(read)
        with patch.object(encoder, 'preparation_program', lambda raw: ast.parse(raw)):
            with self.assertRaises(ValueError):
                leaf.relation(read)

    def test_current_contract_is_observed_without_transferring_qualification(self):
        record = leaf.current_observation()
        self.assertIn(record['current_contract'], (
            'HOLD_REQUIRES_ACTUAL_NATIVE_PREPARATION',
            'SOURCE_CONTRACT_MATCHED_COLD_NOT_OBSERVED'))
        self.assertIs(record['native_execution_claimed'], False)
        self.assertIs(record['whole_cold_qualified'], False)
        self.assertIs(record['whole_native_delivery_qualified'], False)

    def test_complete_cli_check_and_catalog_ndu_author_entries(self):
        for arguments in (('--check',), ('--catalog', '--check'), ('--ndu', '--check'), ('--help',)):
            result = subprocess.run([sys.executable, '-B', '-m', leaf.MODULE, *arguments],
                cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
            self.assertEqual(result.returncode, 0,
                             (arguments, result.stderr.decode(errors='replace')))
            if arguments == ('--check',):
                self.assertEqual(json.loads(result.stdout)['source_count'], 1890)

    def test_declared_source_inventory_excludes_contract_and_workflows(self):
        self.assertNotIn(leaf.CONTRACT, self.selected['retained_reads'])
        for field in ('retained_reads', 'retained_selection', 'retained_dependencies'):
            self.assertFalse(any(name.startswith('.github/workflows/')
                                 for name in self.selected[field]))
        cold = json.loads(read(leaf.COLD))['files']
        self.assertNotIn(leaf.CONTRACT, cold)
        self.assertEqual(len(cold), 1889)
        self.assertEqual(self.selected['qualification'], source.QUALIFICATION)


class ScalarLeafDeliverySelectionTests(unittest.TestCase):
    def test_export_keeps_every_complete_original_function(self):
        from tools import export_hia_scalar_workspace_bootstrap as original
        selected = leaf.export()
        for node in ast.parse(read('tools/export_hia_scalar_workspace_bootstrap.py')).body:
            if isinstance(node, ast.FunctionDef):
                actual, previous = getattr(selected, node.name), getattr(original, node.name)
                self.assertIs(actual.__code__, previous.__code__)
                self.assertIs(actual.__globals__, vars(selected))
                self.assertIs(previous.__globals__, vars(original))
        self.assertEqual(selected.preparation.PROFILE, leaf.PROFILE)
        self.assertEqual(selected.preparation.MODULE, leaf.MODULE)
        self.assertEqual(len(selected.expected_calls(ROOT, '/actual-producer')), 11)
        self.assertEqual(len(selected.retained.BOOTSTRAP_NAMES), 8)
        self.assertEqual(selected.ORIGINALS, original.ORIGINALS)

    def test_binding_changes_only_explicit_identity_and_five_source_counts(self):
        raw = read('tools/bind_hia_scalar_workspace_delivery.py')
        old, new = encoder.binding_program(raw), leaf.binding_program(raw)
        original = {node.name: node for node in old.body if isinstance(node, ast.FunctionDef)}
        current = {node.name: node for node in new.body if isinstance(node, ast.FunctionDef)}
        self.assertEqual(set(current), set(original))
        counts = {'report_scopes': 3, 'check_bootstrap': 1, 'bind': 1}
        for name in current:
            if name == 'modules':
                continue
            restored = deepcopy(current[name])
            matches = [node for node in ast.walk(restored) if isinstance(node, ast.Constant)
                       and type(node.value) is int and node.value == 1890]
            self.assertEqual(len(matches), counts.get(name, 0), name)
            for node in matches:
                node.value = 1885
            self.assertEqual(ast.dump(restored, include_attributes=False),
                             ast.dump(original[name], include_attributes=False), name)
        selected = leaf.binding()
        self.assertEqual(selected.PROFILE, leaf.PROFILE)
        self.assertEqual(selected.RECEIPT, 'scalar-leaf-publication-binding.json')
        self.assertEqual(len(selected.REPORTS), 6)
        self.assertEqual(selected.PINS, __import__(
            'tools.bind_hia_scalar_workspace_delivery', fromlist=['PINS']).PINS)

    def test_original_frontend_inverses_still_refuse_current_leaf_bytes(self):
        from tools import author_hia_scalar_workspace_distribution_frontend as author
        selected = leaf.relation(read)
        for name, inverse, expected in (
            (leaf.CATALOG, author.catalog_predecessor, author.CATALOG_BEFORE),
            (leaf.OWNER, author.owner_predecessor, author.OWNER_BEFORE)):
            actual = read(name)
            with self.subTest(path=name), self.assertRaises(ValueError):
                inverse(actual)
            before = leaf.predecessor(actual, name, selected)
            self.assertEqual(source.pin(inverse(before)), source.pair(expected))
        self.assertEqual(source.pin(read('tools/author_hia_scalar_workspace_distribution_frontend.py')),
                         source.pair(leaf.PARENTS['tools/author_hia_scalar_workspace_distribution_frontend.py']))

    def test_author_entry_requires_repository_imports_to_follow_empty_cache(self):
        prefix = 'import runpy,sys;sys.path.insert(0,sys.argv.pop(1));'
        run = ('sys.argv=["tools.hia_scalar_leaf_native_prepare","--author","--help"];'
               'runpy.run_module("tools.hia_scalar_leaf_native_prepare",run_name="__main__")')
        for imported in (False, True):
            code = prefix + ('import tools.hia_scalar_leaf_native_prepare;' if imported else '') + run
            result = subprocess.run([sys.executable, '-I', '-B', '-c', code, str(ROOT)],
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
            if imported:
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(b'requires a fresh isolated source entry', result.stderr)
            else:
                self.assertEqual(result.returncode, 0, result.stderr.decode(errors='replace'))

    def test_loaded_export_and_binding_changes_cannot_borrow_original_sources(self):
        from tools import export_hia_scalar_workspace_bootstrap as export
        from tools import bind_hia_scalar_workspace_delivery as binding
        for module, name, select in ((export, 'check_calls', leaf.export),
                                     (binding, 'report_scopes', leaf.binding)):
            with self.subTest(function=name), patch.object(module, name, lambda *args: None):
                with self.assertRaises(ValueError):
                    select()

    def test_export_and_binding_cli_keep_original_argument_parsers(self):
        for mode in ('--export', '--bind'):
            code = ('import runpy,sys;sys.path.insert(0,sys.argv.pop(1));'
                    'sys.argv=["tools.hia_scalar_leaf_native_prepare",' + repr(mode)
                    + ',"--help"];runpy.run_module("tools.hia_scalar_leaf_native_prepare",run_name="__main__")')
            result = subprocess.run([sys.executable, '-I', '-B', '-c', code, str(ROOT)],
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
            self.assertEqual(result.returncode, 0, result.stderr.decode(errors='replace'))


if __name__ == '__main__':
    unittest.main()
