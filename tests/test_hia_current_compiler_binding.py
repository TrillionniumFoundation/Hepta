"""Exact recipe transitions and physical custody; no native qualification doubles.

The tiny HIASTD objects below test declaration/recipe mechanics only. Actual
four-way native source comparison is the separate qualifier's responsibility.
"""
import copy
from contextlib import redirect_stdout
from hashlib import sha256
import importlib
import io
import json
import os
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

from tools import hia_current_compiler_binding as binding
from tools.hia_native_release_dependencies import registered_dags

ROOT = Path(__file__).resolve().parents[1]
SOURCE = 'examples/hia_bootstrap/compiler_binding_unit.hepta'


def capture_payload(path=SOURCE):
    alias, name = b'unit.hepta', path.encode()
    return struct.pack('<3Q', 1, len(alias), len(name)) + alias + name


def recipe(compiler=None):
    nodes = [(1, 1, (int.from_bytes(b'HIANAM01', 'little'),), capture_payload()),
             (2, 2, (1,), b'')]
    if compiler is not None:
        nodes += [(11, 3, (), b'hia-source-build'),
                  (13, 4, (3,), b''),
                  (12, 5, (), bytes.fromhex(compiler['sha256'])),
                  (8, 0, (4, 5), b''),
                  (17, 6, (3,), b''),
                  (12, 7, (), struct.pack('<Q', compiler['bytes'])),
                  (8, 0, (6, 7), b'')]
    return binding.encode(nodes, 0)


class CurrentCompilerBindingTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='hia-current-compiler-binding-')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.names = registered_dags(ROOT)
        self.assertEqual(len(self.names), 27)
        self.assertTrue(binding.PINNED <= set(self.names))
        owner = self.root / 'tools/generate_hia_release_owner.py'
        owner.parent.mkdir(parents=True)
        owner.write_text('RELEASE_DAGS = ' + repr(self.names) + '\n')
        source = self.root / SOURCE
        source.parent.mkdir(parents=True)
        source.write_bytes(b'unit metadata fixture; never executed or qualified\n')
        self.bases = {}
        recipes = {}
        for name in self.names:
            prior = (binding.CURRENT if name == 'proof' else binding.PRIOR) if name in binding.PINNED else None
            raw = recipe(prior)
            path = 'examples/hia_bootstrap/release_stage_' + name + '.hiastd'
            (self.root / path).write_bytes(raw)
            self.bases[name] = raw
            changed = prior is not None and prior != binding.CURRENT
            recipes[name] = dict(path=path, base_recipe=binding.pin(raw), base_compiler=prior,
                                 compiler_identity_guarded=name in binding.PINNED,
                                 compiler_pin_rebound=changed, compiler_literal_changes=2 if changed else 0,
                                 compile_sources=[SOURCE])
        self.value = dict(schema=binding.SCHEMA, scope='FOUR_ACTUAL_NATIVE_COMPILES_PER_CAPTURED_SOURCE',
                          coverage='REGISTERED_OP2_OP3_STATIC_CAPTURES_ONLY',
                          generated_source_compilation_qualified=False,
                          prior_compiler=binding.PRIOR, current_compiler=binding.CURRENT, backend=binding.BACKEND,
                          retained_historical_receipts_rewritten=False, whole_native_release_qualified=False,
                          actual_compile_calls=4, recipes=recipes,
                          sources={SOURCE: dict(source=binding.pin(source.read_bytes()),
                                               flat=binding.pin(b'unqualified test flat'),
                                               four_native_builds_identical=True, actual_compile_calls=4)})
        self.declaration = self.write_declaration(self.value)

    def write_declaration(self, value):
        raw = (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()
        path = self.root / binding.DECLARATION
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(raw)
        return raw

    def test_prior_transition_changes_only_two_literals_and_adds_exact_guard(self):
        raw = self.bases['runtime']
        old_nodes, published, _ = binding.decode(raw)
        current = binding.rebind('runtime', raw, self.declaration, self.value)
        nodes, current_published, _ = binding.decode(current)
        self.assertEqual(current_published, published)
        self.assertEqual(len(nodes), len(old_nodes) + 8)
        positions = binding._compiler_literals(old_nodes)
        self.assertEqual([i for i, pair in enumerate(zip(old_nodes, nodes)) if pair[0] != pair[1]],
                         sorted(positions.values()))
        self.assertEqual(binding.actual_compiler_identity(nodes[:-8]), binding.CURRENT)
        self.assertEqual(nodes[-8:], binding._guard(nodes[:-8], self.declaration))
        self.assertEqual(binding.rebind('runtime', current, self.declaration, self.value), current)
        restored = list(nodes[:-8])
        for field, i in positions.items():
            literal = bytes.fromhex(binding.PRIOR[field]) if field == 'sha256' else struct.pack('<Q', binding.PRIOR[field])
            restored[i] = (*restored[i][:3], literal)
        self.assertEqual(binding.encode(restored, published), raw)

    def test_current_proof_base_retains_every_original_node_without_forged_prior(self):
        original, _, _ = binding.decode(self.bases['proof'])
        current = binding.rebind('proof', self.bases['proof'], self.declaration, self.value)
        nodes, _, _ = binding.decode(current)
        self.assertEqual(nodes[:-8], original)
        self.assertEqual(binding.actual_compiler_identity(original), binding.CURRENT)
        self.assertEqual(binding.rebind('proof', current, self.declaration, self.value), current)
        for field, changed in (('base_compiler', binding.PRIOR), ('compiler_pin_rebound', True),
                               ('compiler_literal_changes', 2)):
            value = copy.deepcopy(self.value)
            value['recipes']['proof'][field] = changed
            self.write_declaration(value)
            with self.assertRaises(ValueError):
                binding.load(self.root)

    def test_unknown_and_mixed_compiler_pairs_are_refused(self):
        for unknown in (dict(binding.CURRENT, bytes=binding.PRIOR['bytes']),
                        dict(binding.PRIOR, sha256='0' * 64)):
            nodes, _, _ = binding.decode(recipe(unknown))
            with self.assertRaisesRegex(ValueError, 'unknown or mixed'):
                binding.actual_compiler_identity(nodes)

    def test_shared_identity_literal_or_digest_is_refused(self):
        nodes, published, _ = binding.decode(self.bases['runtime'])
        for extra in ((8, 0, (5, 7), b''), (8, 0, (4, 7), b'')):
            with self.assertRaises(ValueError):
                binding._compiler_literals(nodes + [extra])

    def test_noncompiler_predecessor_edit_is_not_accepted_as_a_transition(self):
        nodes, published, _ = binding.decode(self.bases['runtime'])
        nodes[1] = (*nodes[1][:3], b'changed noncompiler payload')
        raw = binding.encode(nodes, published)
        with self.assertRaises(ValueError):
            binding.rebind('runtime', raw, self.declaration, self.value)

    def test_removed_modified_or_other_declaration_guard_is_refused(self):
        current = binding.rebind('runtime', self.bases['runtime'], self.declaration, self.value)
        nodes, published, _ = binding.decode(current)
        mutations = [nodes[:-1], nodes + [(8, 0, (1, 2), b'')]]
        altered = list(nodes)
        altered[-5] = (*altered[-5][:3], bytes([altered[-5][3][0] ^ 1]) + altered[-5][3][1:])
        mutations.append(altered)
        for changed in mutations:
            with self.assertRaises(ValueError):
                binding.rebind('runtime', binding.encode(changed, published), self.declaration, self.value)
        with self.assertRaises(ValueError):
            binding.rebind('runtime', current, self.declaration + b' ', self.value)

    def test_compile_captures_keep_original_tag_complete_path_and_predecessor(self):
        nodes, _, _ = binding.decode(self.bases['runtime'])
        wrong_tag = list(nodes); wrong_tag[0] = (1, 1, (int.from_bytes(b'HIARAW01', 'little'),), capture_payload())
        wrong_path = list(nodes); wrong_path[0] = (1, 1, nodes[0][2], capture_payload('docs/unit.json'))
        wrong_dependency = list(nodes); wrong_dependency[1] = (2, 2, (99,), b'')
        for changed in (wrong_tag, wrong_path, wrong_dependency):
            with self.assertRaises(ValueError):
                binding.captured_compile_sources(changed)

    def test_complete_registered_inventory_and_exact_four_call_domain_are_required(self):
        changes = (lambda x: x['recipes'].pop('proof'),
                   lambda x: x.__setitem__('actual_compile_calls', 3),
                   lambda x: x['sources'][SOURCE].__setitem__('actual_compile_calls', True),
                   lambda x: x['sources'][SOURCE].__setitem__('four_native_builds_identical', False),
                   lambda x: x['recipes']['proof'].__setitem__('compiler_identity_guarded', False),
                   lambda x: x['recipes']['safe'].__setitem__('base_compiler', binding.PRIOR),
                   lambda x: x['recipes']['runtime'].__setitem__('compiler_literal_changes', True),
                   lambda x: x.__setitem__('whole_native_release_qualified', True))
        for change in changes:
            value = copy.deepcopy(self.value); change(value); self.write_declaration(value)
            with self.assertRaises(ValueError):
                binding.load(self.root)

    def test_each_recipe_keeps_its_complete_actual_capture_inventory(self):
        value = copy.deepcopy(self.value)
        value['recipes']['runtime']['compile_sources'] = []
        self.write_declaration(value)
        before = {name: (self.root / row['path']).read_bytes() for name, row in value['recipes'].items()}
        with self.assertRaisesRegex(ValueError, 'complete recipe compilation captures'):
            binding.prepare(self.root)
        self.assertEqual(before, {name: (self.root / row['path']).read_bytes() for name, row in value['recipes'].items()})

    def test_duplicate_json_fields_and_nonregular_inputs_are_refused(self):
        path = self.root / binding.DECLARATION
        path.write_bytes(self.declaration[:-2] + b',"schema":"different"}\n')
        with self.assertRaises(ValueError):
            binding.load(self.root)
        self.write_declaration(self.value)
        link = self.root / 'linked.json'; link.symlink_to(path)
        with self.assertRaises(OSError):
            binding.physical(self.root, 'linked.json')
        hard = self.root / 'hard.json'; os.link(path, hard)
        with self.assertRaises(ValueError):
            binding.physical(self.root, 'hard.json')
        hard.unlink()
        fifo = self.root / 'fifo.json'; os.mkfifo(fifo)
        with self.assertRaises(ValueError):
            binding.physical(self.root, 'fifo.json')

    def test_complete_all_27_recipe_prepare_is_idempotent_and_check_only(self):
        before = {name: (self.root / row['path']).read_bytes() for name, row in self.value['recipes'].items()}
        first = binding.prepare(self.root)
        after = {name: (self.root / row['path']).read_bytes() for name, row in self.value['recipes'].items()}
        self.assertEqual(set(first), {row['path'] for row in self.value['recipes'].values()})
        for name in self.names:
            self.assertEqual(before[name] == after[name], name not in binding.PINNED)
        self.assertEqual(binding.prepare(self.root, check=True), first)
        self.assertEqual(binding.prepare(self.root), first)
        self.assertEqual(after, {name: (self.root / row['path']).read_bytes() for name, row in self.value['recipes'].items()})

    def test_source_drift_is_refused_before_any_recipe_write(self):
        before = {name: (self.root / row['path']).read_bytes() for name, row in self.value['recipes'].items()}
        (self.root / SOURCE).write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError, 'compile input changed'):
            binding.prepare(self.root)
        self.assertEqual(before, {name: (self.root / row['path']).read_bytes() for name, row in self.value['recipes'].items()})

    def test_terminal_source_and_declaration_changes_are_refused(self):
        binding.prepare(self.root)
        original_source = (self.root / SOURCE).read_bytes()
        actual = binding.rebind
        for target in (self.root / SOURCE, self.root / binding.DECLARATION):
            (self.root / SOURCE).write_bytes(original_source); self.write_declaration(self.value)
            count = 0
            def mutate(name, raw, declaration, value):
                nonlocal count
                result = actual(name, raw, declaration, value)
                count += 1
                if count == 27:
                    target.write_bytes(target.read_bytes() + b' ')
                return result
            with patch.object(binding, 'rebind', side_effect=mutate):
                with self.assertRaises(ValueError):
                    binding.prepare(self.root, check=True)

    def test_native_handle_and_node_limits_are_not_expanded(self):
        base, published, _ = binding.decode(self.bases['runtime'])
        for nodes in (base + [(12, 2043, (), b'limit')],
                      base + [(8, 0, (1, 2), b'')] * (8192 - len(base))):
            raw = binding.encode(nodes, published)
            value = copy.deepcopy(self.value); value['recipes']['runtime']['base_recipe'] = binding.pin(raw)
            with self.assertRaisesRegex(ValueError, 'original native recipe limits'):
                binding.rebind('runtime', raw, self.declaration, value)

    def test_author_binding_preserves_current_base_and_rechecks_its_sources(self):
        from tools.generate_hia_native_controller_release import ControllerRecipe
        graph = ControllerRecipe()
        graph.nodes, _, _ = binding.decode(self.bases['proof'])
        graph.next_handle = max(node[1] for node in graph.nodes) + 1
        graph.published = []
        resources = binding.bind_author(graph, 'proof', self.root, ['docs/prior-receipt.json'])
        self.assertEqual(resources, sorted(['docs/prior-receipt.json', binding.DECLARATION]))
        self.assertEqual(binding.decode(graph.binary())[0][:-8], binding.decode(self.bases['proof'])[0])
        original = binding.rebind
        def mutate(*args):
            result = original(*args)
            (self.root / SOURCE).write_bytes(b'late author input drift')
            return result
        with patch.object(binding, 'rebind', side_effect=mutate):
            with self.assertRaisesRegex(ValueError, 'compile input changed'):
                binding.bind_author(graph, 'proof', self.root, [])

    def test_cli_check_keeps_all_recipe_bytes_and_reports_its_limited_domain(self):
        binding.prepare(self.root)
        before = {row['path']: (self.root / row['path']).read_bytes()
                  for row in self.value['recipes'].values()}
        output = io.StringIO()
        with patch('sys.argv', ['binding', '--source', str(self.root), '--check']), redirect_stdout(output):
            binding.main()
        result = json.loads(output.getvalue())
        self.assertTrue(result['check'])
        self.assertFalse(result['whole_native_release_qualified'])
        self.assertFalse(result['historical_receipts_rewritten'])
        self.assertEqual(set(result['registered_recipes']), set(before))
        self.assertEqual(before, {name: (self.root / name).read_bytes() for name in before})

    def test_every_live_author_requires_binding_admission_after_its_real_graph(self):
        # Build each actual declaration-driven graph, then refuse admission.
        # The sentinel supplies no comparison or native execution result.
        modules = ('generate_hia_native_runtime_release', 'generate_hia_value_native_release',
                   'generate_hia_program_llvm_engine_native_release',
                   'generate_hia_program_llvm_budget_native_release',
                   'generate_hia_program_llvm_public_native_release',
                   'generate_hia_proof_native_release', 'generate_hia_generation_root_release')
        for name in modules:
            with self.subTest(author=name):
                author = importlib.import_module('tools.' + name)
                with patch.object(binding, 'load', side_effect=ValueError('unit admission sentinel')) as load:
                    with self.assertRaisesRegex(ValueError, '^unit admission sentinel$'):
                        author.build_recipe()
                    load.assert_called_once_with(ROOT)


if __name__ == '__main__':
    unittest.main()
