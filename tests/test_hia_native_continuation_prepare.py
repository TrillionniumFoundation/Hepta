"""Complete original program and empty-cache boundaries remain explicit."""
import ast
from copy import deepcopy
from pathlib import Path
import subprocess
import sys
import tempfile
from types import FunctionType, ModuleType, SimpleNamespace
import unittest
from unittest.mock import patch
from tools import hia_native_continuation_prepare as current

ROOT = Path(__file__).resolve().parents[1]


def functions(raw):
    return {node.name: node for node in ast.parse(raw).body if isinstance(node, ast.FunctionDef)}


def shape(node):
    return ast.dump(node, include_attributes=False)


class NativeContinuationPreparationTests(unittest.TestCase):
    def selected(self):
        return {'native': {'authority_paths': list(range(1908)), 'cold_paths': list(range(1907))},
                'release': {'stages': 41, 'catalog_profile': 'explicit-test-complete-current-domain'}}

    def test_complete_original_early_author_has_an_exact_inverse(self):
        raw = (ROOT / current._LEAF_SOURCE).read_bytes()
        selected = current._author_ast(raw)
        actual = functions((ROOT / current.SELF).read_bytes())['_author_entry']
        self.assertEqual(shape(selected.body[0]), shape(actual))
        self.assertEqual(len(selected.body[0].body), len(functions(raw)['_author_entry'].body) + 1)
        self.assertIsInstance(actual.body[2], ast.If)
        self.assertEqual(shape(actual.body[3]), shape(ast.parse('_check_author_source()').body[0]))

    def test_original_empty_cache_guard_precedes_repository_imports(self):
        fresh = subprocess.run([sys.executable, '-I', '-B', str(ROOT / current.SELF), '--author', '--help'],
                               cwd=ROOT, capture_output=True, timeout=30)
        self.assertEqual(fresh.returncode, 0, fresh.stderr.decode(errors='replace'))
        loaded = subprocess.run([sys.executable, '-I', '-B', '-c',
            'import runpy,sys;sys.path.insert(0,sys.argv.pop(1));import tools.hia_scalar_leaf_native_prepare;'
            'sys.argv=["entry","--author","--help"];'
            'runpy.run_path("tools/hia_native_continuation_prepare.py",run_name="__main__")', str(ROOT)],
            cwd=ROOT, capture_output=True, timeout=30)
        self.assertNotEqual(loaded.returncode, 0)
        self.assertIn(b'fresh isolated source entry', loaded.stderr)

    def test_complete_original_source_export_binding_and_main_functions_are_unchanged(self):
        original = functions((ROOT / current._LEAF_SOURCE).read_bytes())
        actual = functions((ROOT / current.SELF).read_bytes())
        for name in ('_capture', '_parent', 'predecessor', '_author_pins', 'generate',
                     '_publication_modules', 'current_observation', 'main'):
            with self.subTest(name=name):
                self.assertEqual(shape(actual[name]), shape(original[name]))
        changed_export = deepcopy(actual['export'])
        selection = ast.parse('_select_export_calls(module, raw)').body[0]
        indices = [i for i, node in enumerate(changed_export.body) if shape(node) == shape(selection)]
        self.assertEqual(len(indices), 1)
        at = indices[0]
        self.assertEqual(shape(changed_export.body[at - 2]),
                         shape(ast.parse('source.loaded_functions(module, raw)').body[0]))
        self.assertEqual(shape(changed_export.body[at - 1]),
                         shape(ast.parse('module.checked_originals(capture.take)').body[0]))
        changed_export.body.pop(at)
        self.assertEqual(shape(changed_export), shape(original['export']))
        changed_binding = deepcopy(actual['binding'])
        data = next(node for node in ast.walk(changed_binding) if isinstance(node, ast.Dict)
                    and any(isinstance(key, ast.Constant) and key.value == '_continuation_checked_export_function'
                            for key in node.keys))
        at = next(i for i, key in enumerate(data.keys) if key.value == '_continuation_checked_export_function')
        self.assertEqual(shape(data.values[at]), shape(ast.parse('_checked_export_function', mode='eval').body))
        data.keys.pop(at)
        data.values.pop(at)
        self.assertEqual(shape(changed_binding), shape(original['binding']))
        changed = deepcopy(actual['preparation'])
        data = next(node for node in ast.walk(changed) if isinstance(node, ast.Dict)
                    and any(isinstance(key, ast.Constant) and key.value == '_continuation_retained_read'
                            for key in node.keys))
        for name, expression in (
            ('_continuation_retained_read', '_continuation_retained_read'),
            ('_continuation_catalog_pins', 'catalog_pins'),
            ('_continuation_author_pins', 'author_pins'),
            ('_continuation_worker_edits', 'idempotent.worker_edits'),
            ('_continuation_preparation_edits', 'idempotent.preparation_edits'),
            ('_continuation_construction_function', 'idempotent.construction_function'),
            ('_continuation_compiler_graph', 'compiler.graph'),
            ('_continuation_current_ndu_policy', '_continuation_current_ndu_policy'),
            ('_continuation_common_rows', '_continuation_common_rows'),
        ):
            indices = [i for i, key in enumerate(data.keys) if key.value == name]
            self.assertEqual(len(indices), 1)
            self.assertEqual(shape(data.values[indices[0]]), shape(ast.parse(expression, mode='eval').body))
            data.keys.pop(indices[0])
            data.values.pop(indices[0])
        initialization = ast.parse('catalog_pins, author_pins = _initial_pins(capture, selected)').body[0]
        indices = [i for i, node in enumerate(changed.body) if shape(node) == shape(initialization)]
        self.assertEqual(len(indices), 1)
        changed.body.pop(indices[0])
        admission = ast.parse('selected = relation(capture.take)').body[0]
        original_admission = ast.parse('relation(capture.take)').body[0]
        self.assertEqual(sum(shape(node) == shape(admission) for node in ast.walk(changed)), 1)
        changed = current.encoder._replace(changed, admission, original_admission)
        selection = ast.parse('preparation_program(raw, selected)', mode='eval').body
        original_selection = ast.parse('preparation_program(raw)', mode='eval').body
        self.assertEqual(sum(shape(node) == shape(selection) for node in ast.walk(changed)), 1)
        changed = current.encoder._replace(changed, selection, original_selection)
        self.assertEqual(shape(changed), shape(original['preparation']))

    def test_factory_pin_values_come_from_the_same_complete_capture_and_author_endpoint(self):
        raw = {name: ('complete current input: ' + name + '\n').encode()
               for name in (current.AUTHORITY, current.COLD, current.TABLE)}
        reads = []

        class Capture:
            def take(self, name):
                reads.append(name)
                return raw[name]

        selected = {'source_relations': {
            current.CATALOG: {
                'before': current.source.pair(current.workspace.PINS['catalog']),
                'after': current.source.pin(b'complete current catalog author\n'),
            },
            current.DEPENDENCIES: {
                'before': current.source.pair(current.workspace.PINS['dependencies']),
                'after': current.source.pin(b'complete current dependencies author\n'),
            },
        }}
        catalogs, authors = current._initial_pins(Capture(), selected)
        self.assertEqual(reads, list(raw))
        self.assertEqual(catalogs, {name: (len(value), current.source.pin(value)['sha256'])
                                    for name, value in raw.items()})
        expected = selected['source_relations'][current.CATALOG]['after']
        dependencies = selected['source_relations'][current.DEPENDENCIES]['after']
        self.assertEqual(authors, dict(current.workspace.PINS,
                                      catalog=(expected['bytes'], expected['sha256']),
                                      dependencies=(dependencies['bytes'], dependencies['sha256'])))
        for name in (current.CATALOG, current.DEPENDENCIES):
            changed = deepcopy(selected)
            changed['source_relations'][name]['before']['sha256'] = '0' * 64
            with self.subTest(author=name), self.assertRaises(ValueError):
                current._initial_pins(Capture(), changed)

    def test_reused_relation_capture_keeps_the_original_physical_and_execution_owners(self):
        with self.assertRaisesRegex(ValueError, 'complete original physical capture'):
            current._relation_pin(object())
        capture = current.custody._Capture(ROOT)
        capture.root = ROOT.parent
        with self.assertRaisesRegex(ValueError, 'complete original physical capture'):
            current._relation_pin(capture)
        capture.root = ROOT
        with tempfile.TemporaryDirectory() as directory:
            copy = Path(directory) / Path(current.SELF).name
            copy.write_bytes(current.EXECUTED_SOURCE)
            self.assertEqual(copy.read_bytes(), current.EXECUTED_SOURCE)
            with patch.object(current, '__file__', str(copy)):
                with self.assertRaisesRegex(ValueError, 'executing preparation differs'):
                    current._relation_pin(capture)

    def test_factory_initializers_and_record_reuse_have_explicit_complete_ast_inverses(self):
        raw = Path(current.workspace.__file__).read_bytes()
        before = current.leaf.preparation_program(raw)
        after = current.preparation_program(raw, self.selected())
        for name, original, selected in (
            ('CATALOG_PINS', '_leaf_catalog_pins()', '_continuation_catalog_pins'),
            ('PINS', '_leaf_author_pins()', '_continuation_author_pins'),
        ):
            left = current.encoder._assignment(before, name, original)[0]
            right = current.encoder._assignment(after, name, selected)[0]
            self.assertEqual(shape(left.value), shape(ast.parse(original, mode='eval').body))
            self.assertEqual(shape(right.value), shape(ast.parse(selected, mode='eval').body))
            restored = deepcopy(right)
            restored.value = ast.parse(original, mode='eval').body
            self.assertEqual(shape(restored), shape(left))
        old_record = next(n for n in ast.walk(before)
                          if isinstance(n, ast.FunctionDef) and n.name == 'record')
        new_record = next(n for n in ast.walk(after)
                          if isinstance(n, ast.FunctionDef) and n.name == 'record')
        original = ast.parse('_leaf_relation_pin()', mode='eval').body
        selected = ast.parse('_leaf_relation_pin(self.capture)', mode='eval').body
        self.assertEqual(sum(shape(node) == shape(original) for node in ast.walk(old_record)), 1)
        self.assertEqual(sum(shape(node) == shape(selected) for node in ast.walk(new_record)), 1)
        restored = current.encoder._replace(deepcopy(new_record), selected, original)
        old_result = next(node.value for node in old_record.body if isinstance(node, ast.Return))
        new_result = next(node.value for node in restored.body if isinstance(node, ast.Return))
        at = next(i for i, key in enumerate(new_result.keys) if key.value == 'current_ndu_compiler_profile')
        self.assertEqual(new_result.values[at].value, 'current-compiler-v100')
        new_result.keys.pop(at)
        new_result.values.pop(at)
        for original_key, original_value, selected_key, selected_value in zip(
                old_result.keys, old_result.values, new_result.keys, new_result.values):
            if original_key.value in ('source_count', 'cold_source_count'):
                selected_value.value = original_value.value
            elif original_key.value == 'leaf_source_relation':
                selected_key.value = original_key.value
        self.assertEqual(shape(restored), shape(old_record))

    def test_publication_selection_preserves_complete_original_edit_expressions_and_factory(self):
        raw = Path(current.workspace.__file__).read_bytes()
        before = current.leaf.preparation_program(raw)
        after = current.preparation_program(raw, self.selected())
        for name, hook in (('WORKER_EDITS', '_continuation_worker_edits'),
                           ('PREPARATION_EDITS', '_continuation_preparation_edits')):
            old = current.encoder._assignment(before, name, 'None')[0]
            new = current.encoder._assignment(after, name, 'None')[0]
            self.assertIsInstance(new.value, ast.Call)
            self.assertEqual(new.value.func.id, hook)
            self.assertEqual(len(new.value.args), 1)
            self.assertEqual(new.value.keywords, [])
            restored = deepcopy(new)
            restored.value = deepcopy(new.value.args[0])
            if name == 'PREPARATION_EDITS':
                previous = 'from tools.hia_scalar_leaf_native_prepare import generate'
                selected = 'from tools.hia_native_continuation_prepare import generate'
                literals = [node for node in ast.walk(restored) if isinstance(node, ast.Constant)
                            and type(node.value) is str and selected in node.value]
                self.assertEqual(len(literals), 1)
                literals[0].value = literals[0].value.replace(selected, previous)
            self.assertEqual(shape(restored), shape(old))
        old = next(node for node in before.body if isinstance(node, ast.FunctionDef)
                   and node.name == 'construction_function')
        new = next(node for node in after.body if isinstance(node, ast.FunctionDef)
                   and node.name == 'construction_function')
        calls = [node for node in ast.walk(new) if isinstance(node, ast.Call)
                 and isinstance(node.func, ast.Name)
                 and node.func.id == '_continuation_construction_function']
        self.assertEqual(len(calls), 1)
        restored = deepcopy(new)
        selected = ast.Name(id='_continuation_construction_function', ctx=ast.Load())
        original = ast.parse('service.retained_function', mode='eval').body
        restored = current.encoder._replace(restored, selected, original)
        self.assertEqual(shape(restored), shape(old))

    def test_current_compiler_graph_has_a_complete_original_function_inverse(self):
        raw = Path(current.workspace.__file__).read_bytes()
        before = current.leaf.preparation_program(raw)
        after = current.preparation_program(raw, self.selected())
        old = next(node for node in before.body if isinstance(node, ast.FunctionDef)
                   and node.name == 'graph')
        new = next(node for node in after.body if isinstance(node, ast.FunctionDef)
                   and node.name == 'graph')
        original = ast.parse("build = common._graph_scope()['graph'](root, entry=entry)").body[0]
        selected = ast.parse('build = _continuation_compiler_graph(root, entry=entry)').body[0]
        self.assertEqual(sum(shape(node) == shape(selected) for node in ast.walk(new)), 1)
        restored = current.encoder._replace(deepcopy(new), selected, original)
        self.assertEqual(shape(restored), shape(old))
        self.assertIs(current.compiler.graph.__globals__, vars(current.compiler))

    def test_private_publication_factory_executes_without_another_source_capture(self):
        raw = Path(current.workspace.__file__).read_bytes()
        tree = current.preparation_program(raw, self.selected())
        catalog_pins = dict(current.workspace.CATALOG_PINS)
        author_pins = dict(current.workspace.PINS)
        scope = current.encoder._execute(tree, name='tools._continuation_publication_control',
            path=ROOT / current.SELF, additions={
                '_continuation_catalog_pins': catalog_pins,
                '_continuation_author_pins': author_pins,
                '_continuation_worker_edits': current.idempotent.worker_edits,
                '_continuation_preparation_edits': current.idempotent.preparation_edits,
                '_continuation_construction_function': current.idempotent.construction_function,
            })
        self.assertIs(scope.CATALOG_PINS, catalog_pins)
        self.assertIs(scope.PINS, author_pins)
        self.assertEqual(len(scope.WORKER_EDITS), 3)
        self.assertEqual(len(scope.PREPARATION_EDITS), 19)
        self.assertIs(scope._continuation_construction_function,
                      current.idempotent.construction_function)
        original = (ROOT / 'tools/hia_native_cold_prepare.py').read_bytes()
        selected_main = scope.selected_main(original)
        self.assertIn('_unchanged_selection(selection)', ast.unparse(selected_main))

    def test_complete_preparation_keeps_main_process_and_all_five_constructor_comparisons(self):
        raw = Path(current.workspace.__file__).read_bytes()
        old = current.leaf.preparation_program(raw)
        selected = current.preparation_program(raw, self.selected())
        self.assertEqual(shape(next(n for n in old.body if isinstance(n, ast.FunctionDef) and n.name == 'main')),
                         shape(next(n for n in selected.body if isinstance(n, ast.FunctionDef) and n.name == 'main')))
        before = [n for n in ast.walk(old) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                  and isinstance(n.func.value, ast.Name) and n.func.value.id == 'constructor'
                  and n.func.attr in ('source_profile', 'metadata', 'package_policy')]
        after = [n for n in ast.walk(selected) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                 and isinstance(n.func.value, ast.Name) and n.func.value.id == 'constructor'
                 and n.func.attr in ('source_profile', 'metadata', 'package_policy')]
        self.assertEqual(len(before), 5)
        self.assertEqual(len(after), 5)
        for left, right in zip(before, after):
            restored = deepcopy(right)
            self.assertEqual(restored.args[0].func.id, '_continuation_retained_read')
            restored.args[0] = deepcopy(left.args[0])
            self.assertEqual(shape(left), shape(restored))

    def test_current_ndu_selection_preserves_the_original_policy_pin_and_complete_author_body(self):
        raw = Path(current.workspace.__file__).read_bytes()
        old = current.leaf.preparation_program(raw)
        selected = current.preparation_program(raw, self.selected())
        before = next(n for n in old.body if isinstance(n, ast.FunctionDef) and n.name == 'ndu_main')
        after = next(n for n in selected.body if isinstance(n, ast.FunctionDef) and n.name == 'ndu_main')
        guard = ast.parse("require(pin(raw) == NDU_POLICY_PIN, 'complete current NDU package policy differs')").body[0]
        self.assertEqual(sum(shape(node) == shape(guard) for node in ast.walk(after)), 1)
        restored = deepcopy(after)
        class RestoreRead(ast.NodeTransformer):
            count = 0

            def visit_Call(self, node):
                if isinstance(node.func, ast.Name) and node.func.id == '_continuation_retained_read':
                    self.count += 1
                    return ast.Attribute(value=deepcopy(node.args[0]), attr='take', ctx=ast.Load())
                return self.generic_visit(node)

        inverse = RestoreRead()
        restored = inverse.visit(restored)
        self.assertEqual(inverse.count, 3)
        new = ast.parse('raw, path = _continuation_current_ndu_policy(raw, capture), ROOT / constructor.ndu.PACKAGE_POLICY').body[0]
        original = ast.parse('path = ROOT / constructor.ndu.PACKAGE_POLICY').body[0]
        restored = current.encoder._replace(restored, new, original)
        self.assertEqual(shape(restored), shape(before))
        guard_at = next(i for i, node in enumerate(after.body) if shape(node) == shape(guard))
        self.assertEqual(shape(after.body[guard_at + 1]), shape(new))
        old_compare = ast.parse('self.capture.take(constructor.ndu.PACKAGE_POLICY) == policy', mode='eval').body
        new_compare = ast.parse('self.capture.take(constructor.ndu.PACKAGE_POLICY) == _continuation_current_ndu_policy(policy, self.capture)', mode='eval').body
        self.assertEqual(sum(shape(node) == shape(old_compare) for node in ast.walk(old)), 1)
        self.assertEqual(sum(shape(node) == shape(new_compare) for node in ast.walk(selected)), 1)

    def test_complete_binding_keeps_original_main_and_exact_five_count_inputs(self):
        from tools import bind_hia_scalar_workspace_delivery as binding
        raw = Path(binding.__file__).read_bytes()
        before = current.leaf.binding_program(raw)
        after = current.binding_program(raw, self.selected())
        self.assertEqual(shape(next(n for n in before.body if isinstance(n, ast.FunctionDef) and n.name == 'main')),
                         shape(next(n for n in after.body if isinstance(n, ast.FunctionDef) and n.name == 'main')))
        changed = [n for n in ast.walk(after) if isinstance(n, ast.Constant) and type(n.value) is int and n.value == 1908]
        self.assertEqual(len(changed), 5)

    def export_fixture(self):
        from tools import export_hia_scalar_workspace_bootstrap as original
        raw = Path(original.__file__).read_bytes()
        module = ModuleType('tools._continuation_export_fixture')
        module.__dict__.update(vars(original))
        module.preparation = SimpleNamespace(**dict(vars(current.workspace), MODULE=current.MODULE))
        for node in ast.parse(raw).body:
            if isinstance(node, ast.FunctionDef):
                old = vars(original)[node.name]
                chosen = FunctionType(old.__code__, vars(module), old.__name__, old.__defaults__, old.__closure__)
                chosen.__kwdefaults__ = old.__kwdefaults__
                vars(module)[node.name] = chosen
        current.source.loaded_functions(module, raw)
        module.checked_originals()
        before = module.expected_calls
        current._select_export_calls(module, raw)
        return module, before, raw

    def call_receipt_fixture(self, rows, producer):
        calls = []
        for label, module, arguments in rows:
            if module is None:
                command = arguments
            else:
                code = ('import sys,runpy;sys.path.insert(0,' + repr(str(ROOT))
                        + ');sys.argv=[' + repr(module) + ']+ ' + repr(arguments)
                        + ';runpy.run_module(' + repr(module) + ",run_name='__main__')")
                command = [sys.executable, '-I', '-B', '-c', code]
            calls.append({'label': label, 'argv': command, 'returncode': 0})
        return {'native_producer': {'path': producer}, 'calls': calls}

    def test_export_executes_the_original_eleven_calls_and_selects_exactly_four(self):
        module, original, raw = self.export_fixture()
        producer = '/tmp/native-contract-fixture'
        before = original(ROOT, producer)
        selected = module.expected_calls(ROOT, producer)
        self.assertEqual(len(before), 11)
        self.assertEqual(len(selected), 11)
        changes = [index for index, pair in enumerate(zip(before, selected)) if pair[0] != pair[1]]
        self.assertEqual(changes, [1, 3, 8, 9])
        for index in changes:
            label, name, arguments = before[index]
            self.assertEqual(selected[index],
                             (label, current.idempotent.MODULE, ['--module', name, *arguments]))
        self.assertIs(module._continuation_original_expected_calls, original)
        selected_program = current._export_expected_calls_program(raw)
        expected = ast.parse('return _continuation_export_calls(\n'
                             '    _continuation_original_expected_calls(root, producer), root, producer)').body
        self.assertEqual([shape(node) for node in selected_program.body[0].body], [shape(node) for node in expected])
        module.check_calls(ROOT, self.call_receipt_fixture(selected, producer))
        with self.assertRaisesRegex(ValueError, 'complete original export reader'):
            current._export_expected_calls_program(raw + b'\n')

    def test_export_refuses_legacy_helper_arguments_order_and_failed_calls(self):
        module, original, _ = self.export_fixture()
        producer = '/tmp/native-contract-fixture'
        before, selected = original(ROOT, producer), module.expected_calls(ROOT, producer)
        for index in (1, 3, 8, 9):
            changed = list(selected)
            changed[index] = before[index]
            with self.subTest(old_route=index), self.assertRaises(ValueError):
                module.check_calls(ROOT, self.call_receipt_fixture(changed, producer))
            changed[index] = (selected[index][0], current.idempotent.MODULE, selected[index][2][1:])
            with self.subTest(missing_argument=index), self.assertRaises(ValueError):
                module.check_calls(ROOT, self.call_receipt_fixture(changed, producer))
            changed[index] = (selected[index][0], 'tools.undeclared_author', selected[index][2])
            with self.subTest(other_module=index), self.assertRaises(ValueError):
                module.check_calls(ROOT, self.call_receipt_fixture(changed, producer))
        record = self.call_receipt_fixture(selected, producer)
        for operation in ('reorder', 'drop', 'failed'):
            changed = deepcopy(record)
            if operation == 'reorder':
                changed['calls'][0], changed['calls'][1] = changed['calls'][1], changed['calls'][0]
            elif operation == 'drop':
                changed['calls'].pop()
            else:
                changed['calls'][3]['returncode'] = 1
            with self.subTest(operation=operation), self.assertRaises(ValueError):
                module.check_calls(ROOT, changed)

    def test_export_mapping_refuses_changed_original_four_call_domain(self):
        module, original, _ = self.export_fixture()
        producer = '/tmp/native-contract-fixture'
        before = original(ROOT, producer)
        for index in (1, 3, 8, 9):
            changed = list(before)
            label, name, arguments = changed[index]
            changed[index] = (label, name, [*arguments, '--undeclared'])
            with self.subTest(index=index), self.assertRaisesRegex(ValueError, 'original publication call differs'):
                current._export_calls(tuple(changed), ROOT, producer)
        with self.assertRaisesRegex(ValueError, 'eleven-call'):
            current._export_calls(tuple(reversed(before)), ROOT, producer)

    def test_binding_admits_both_complete_planners_and_rejects_forged_functions(self):
        module, original, raw = self.export_fixture()
        expected = original.__code__
        self.assertIs(current._checked_export_function(module, module.expected_calls, expected, raw), original)
        selected = module.expected_calls
        for field in ('expected_calls', '_continuation_original_expected_calls', '_continuation_export_calls'):
            saved = getattr(module, field)
            setattr(module, field, lambda *args: ())
            try:
                with self.subTest(field=field), self.assertRaisesRegex(ValueError, 'export call planner'):
                    current._checked_export_function(module, module.expected_calls, expected, raw)
            finally:
                setattr(module, field, saved)
        other_scope = FunctionType(selected.__code__, dict(vars(module)), selected.__name__)
        with self.assertRaisesRegex(ValueError, 'selected export call planner'):
            current._checked_export_function(module, other_scope, expected, raw)

    def test_binding_runs_all_original_loaded_readers_after_exact_planner_admission(self):
        from tools import bind_hia_scalar_workspace_delivery as original
        module, _, _ = self.export_fixture()
        raw = Path(original.__file__).read_bytes()
        before = current.leaf.binding_program(raw)
        selected = current.binding_program(raw, self.selected())
        old = next(node for node in before.body if isinstance(node, ast.FunctionDef) and node.name == 'checked_readers')
        new = next(node for node in selected.body if isinstance(node, ast.FunctionDef) and node.name == 'checked_readers')
        restored = deepcopy(new)
        addition = ast.parse('actual = _continuation_checked_export_function(module, actual, expected, raw)').body[0]
        parents = [(parent, i) for parent in ast.walk(restored) if isinstance(parent, ast.For)
                   for i, node in enumerate(parent.body) if shape(node) == shape(addition)]
        self.assertEqual(len(parents), 1)
        parent, at = parents[0]
        self.assertEqual(at, 0)
        parent.body.pop(at)
        self.assertEqual(shape(restored), shape(old))
        scope = dict(vars(original), _continuation_checked_export_function=current._checked_export_function)
        exec(compile(ast.fix_missing_locations(ast.Module(body=[new], type_ignores=[])),
                     '<complete-retained-reader-comparison-control>', 'exec'), scope)
        readers = original.modules()
        readers.export = module
        scope['checked_readers'](readers, lambda name: (ROOT / name).read_bytes())

    def test_unreviewed_parent_and_historical_domain_are_rejected(self):
        with self.assertRaises(ValueError):
            current._author_ast((ROOT / current._LEAF_SOURCE).read_bytes() + b'\n')
        old = self.selected()
        old['release']['stages'] = 38
        with self.assertRaises(ValueError):
            current.preparation_program(Path(current.workspace.__file__).read_bytes(), old)


class OwnedMetadataRelationSourceTests(unittest.TestCase):
    def test_complete_current_metadata_has_the_original_common_inverse(self):
        import json
        common = current.workspace.common
        raw = (ROOT / common.METADATA).read_bytes()
        original = bytes(raw)
        retained = current._owned_metadata_predecessor(raw)
        self.assertEqual(common.pin(raw), (144178,
            'b1e5ded12a7cc32213a64b987fab8abc4d351618856dcdc6907b008d2090c87b'))
        self.assertEqual(common.pin(retained), common.CURRENT_METADATA)
        self.assertEqual(common.pin(common.metadata_predecessor(retained)),
                         common.operator.retained.PREVIOUS_METADATA)
        self.assertEqual(json.loads(raw)['native_cold_qualification'],
                         json.loads(retained)['native_cold_qualification'])
        self.assertEqual(raw, original)
        self.assertEqual((ROOT / common.METADATA).read_bytes(), original)
        with self.assertRaises(ValueError):
            common.metadata_operator(raw)

    def test_current_native_contract_keeps_the_actual_owned_declaration(self):
        import json
        common = current.workspace.common
        actual = json.loads((ROOT / common.METADATA).read_bytes())
        product = json.loads((ROOT / current.CONTRACT).read_bytes())
        retained = json.loads(current._owned_metadata_predecessor(
            (ROOT / common.METADATA).read_bytes()))
        for key in ('profile', 'executable_cli', 'support', 'native_cold_qualification'):
            self.assertEqual(actual[key], product[key], key)
        owner = next(row for row in actual['support'] if row['area'] == 'owned_resources')
        old_owner = next(row for row in retained['support'] if row['area'] == 'owned_resources')
        self.assertEqual(owner['executable_allocation']['syscalls'], ['mmap', 'munmap'])
        self.assertEqual(owner['executable_allocation']['maximum_size'], (1 << 63) - 1)
        self.assertNotIn('executable_allocation', old_owner)
        self.assertEqual(owner['allocation'], old_owner['allocation'])
        self.assertIn('chains in selfhost_exec', owner['excluded'])
        self.assertNotEqual(actual['profile'], retained['profile'])

    def test_complete_common_comparison_selection_has_original_function_inverse(self):
        raw = Path(current.workspace.__file__).read_bytes()
        original = current.leaf.preparation_program(raw)
        selected = current.preparation_program(
            raw, NativeContinuationPreparationTests().selected())
        before = next(node for node in original.body if isinstance(node, ast.FunctionDef)
                      and node.name == '_checked_common_authors')
        after = deepcopy(next(node for node in selected.body if isinstance(node, ast.FunctionDef)
                              and node.name == '_checked_common_authors'))
        comparison = ast.parse('comparison = _continuation_common_rows(rows, capture)').body[0]
        sites = [index for index, node in enumerate(after.body) if shape(node) == shape(comparison)]
        self.assertEqual(len(sites), 1)
        self.assertEqual(shape(after.body[sites[0] + 1]), shape(ast.parse('check(comparison)').body[0]))
        after.body.pop(sites[0])
        after = current.encoder._replace(after, ast.parse('check(comparison)').body[0],
                                          ast.parse('check(rows)').body[0])
        after = current.encoder._replace(after,
            ast.parse('return common.metadata_predecessor(comparison[common.METADATA][0])').body[0],
            ast.parse('return common.metadata_predecessor(rows[common.METADATA][0])').body[0])
        self.assertEqual(shape(after), shape(before))

    def test_complete_inverse_refuses_changed_fields_and_noncanonical_inputs(self):
        import json
        common = current.workspace.common
        raw = (ROOT / common.METADATA).read_bytes()
        variants = [raw[:-1], raw + b'\n', bytearray(raw),
                    current._owned_metadata_predecessor(raw)]
        for key, value in (('qualification_wall_limit_seconds', 181),
                           ('cleanup_wall_limit_seconds', 4)):
            changed = json.loads(raw)
            changed['native_cold_qualification'][key] = value
            variants.append(common.encoded(changed))
        changed = json.loads(raw)
        owner = next(row for row in changed['support'] if row['area'] == 'owned_resources')
        owner['executable_allocation']['maximum_size'] = 1 << 63
        variants.append(common.encoded(changed))
        changed = json.loads(raw)
        changed['executable_cli']['kernel_dependencies'].remove('munmap')
        variants.append(common.encoded(changed))
        for variant in variants:
            with self.subTest(kind=type(variant).__name__, size=len(variant)):
                with self.assertRaises(ValueError):
                    current._owned_metadata_predecessor(variant)


if __name__ == '__main__':
    unittest.main()
