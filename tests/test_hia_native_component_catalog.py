"""All original catalog controls with explicit, reversible stage46 inputs.

The complete stage41 test file is unchanged. This source gate transfers no
native, cold, installed, or whole-delivery qualification.
"""
from __future__ import annotations
import ast
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
from types import ModuleType
import unittest
from tools import generate_hia_release_extension_catalog as catalog
from tools import hia_native_release_dependencies as dependencies

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL = 'tests/test_hia_current_native_release_catalog.py'
ORIGINAL_PIN = (7586, '55094c6984315037bb7de3530f4e2e007779d162d1fe0a61c5e96629646f9fd7')
ADDED_ENUM = (
    'examples/hia_bootstrap/core_enum_workspace.hepta',
    'examples/hia_bootstrap/core_enum_workspace_json.hepta',
    'examples/hia_bootstrap/core_enum_workspace_materializer.hepta',
    'examples/hia_bootstrap/release_stage_enum_workspace.hiastd',
)
ADDED_BORROWED_RESOURCES = (
    'examples/hia_bootstrap/borrowed_cfg_module_frontend.hepta',
    'examples/hia_bootstrap/borrowed_cfg_module_linker.hepta',
    'examples/hia_bootstrap/borrowed_cfg_module_object.hepta',
    'examples/hia_bootstrap/borrowed_write_module_frontend.hepta',
    'examples/hia_bootstrap/borrowed_write_module_linker.hepta',
    'examples/hia_bootstrap/borrowed_write_module_object.hepta',
)
BORROWED_AUTHORITY_PINS = {
    False: (
        (116409, '706223d6af9df0a1cfe822e883c59a82b8ff6e9f8af279f00a445e30f5015e1e'),
        (116797, 'eaf8a8abc063b050187cae2c7e35e8a4a6d0a59c08f7ed5d97ec91e7c70a854a')),
    True: (
        (116387, '9d9b359f7a24c88617d65858cf635812dc46ca2e107ac272173c0bbbba445477'),
        (116775, 'dc86928928e33445bf1b1bb698a643413c433efc21c7bf434fd0056a31cf2382')),
}
ADDED_NATIVE = (
    'examples/hia_bootstrap/borrowed_module_frontend.hepta',
    'examples/hia_bootstrap/borrowed_module_linker.hepta',
    'examples/hia_bootstrap/borrowed_module_object.hepta',
    'examples/hia_bootstrap/borrowed_workspace_internal.hepta',
    'examples/hia_bootstrap/borrowed_workspace_packer.hepta',
    'examples/hia_bootstrap/borrowed_workspace_projector.hepta',
    'examples/hia_bootstrap/release_stage_borrowed_workspace.hiastd',
    'examples/hia_bootstrap/release_stage_scalar_helper_workspace.hiastd',
    'examples/hia_bootstrap/release_stage_worker_compiler_bound.hiastd',
    'examples/hia_bootstrap/release_stage_worker_compiler_report.hiastd',
    'examples/hia_bootstrap/safe_core_call_binder.hepta',
    'examples/hia_bootstrap/safe_core_call_projector.hepta',
    'examples/hia_bootstrap/scalar_helper_module_frontend.hepta',
    'examples/hia_bootstrap/scalar_helper_module_object.hepta',
    'examples/hia_bootstrap/scalar_helper_workspace_projector.hepta',
    'examples/hia_bootstrap/worker_compiler_bound.hepta',
    'examples/hia_bootstrap/worker_compiler_bound_packer.hepta',
    'examples/hia_bootstrap/worker_compiler_build_observation.hepta',
    'examples/hia_bootstrap/worker_compiler_emit_receipt.hepta',
    'examples/hia_bootstrap/worker_compiler_report.hepta',
    'examples/hia_bootstrap/worker_compiler_retained_build.hepta',
    'examples/hia_bootstrap/worker_read_native_entry_packer.hepta',
    'tools/hia_worker_compiler_bound_syscalls.S',
    *ADDED_ENUM,
    *ADDED_BORROWED_RESOURCES,
)
STAGES = {
    'borrowed_workspace': (42, ('hia-workspace-borrowed-link',)),
    'worker_compiler_bound': (43, ('hia-worker-selected-compiler-pack',
        'hia-worker-selected-compiler-policy.bin', 'hia-worker-selected-compiler-binding.bin',
        'hia-worker-selected-compiler-sha256.bin')),
    'worker_compiler_report': (44, ('hia-worker-compiler-report', 'hia-worker-compiler-observer',
        'hia-worker-compiler-retained', 'hia-worker-compiler-receipt')),
    'scalar_helper_workspace': (45, ('hia-workspace-scalar-helper-link',)),
    'enum_workspace': (46, ('hia-workspace-enum-link',)),
}
SELECTION = None


def shape(node):
    return ast.dump(node, include_attributes=False)


def borrowed_predecessor(raw, *, cold):
    """Invert only the six declared additions in two complete frozen catalogs."""
    if type(cold) is not bool or type(raw) is not bytes:
        raise ValueError('complete immutable borrowed authority selection required')
    before, after = BORROWED_AUTHORITY_PINS[cold]
    if (len(raw), sha256(raw).hexdigest()) != after:
        raise ValueError('complete current borrowed authority differs')
    value = json.loads(raw)
    key = 'files' if cold else 'paths'
    paths = value[key]
    if paths != sorted(set(paths)) or not set(ADDED_BORROWED_RESOURCES) <= set(paths):
        raise ValueError('complete borrowed authority inventory differs')
    value[key] = [name for name in paths if name not in ADDED_BORROWED_RESOURCES]
    previous = (json.dumps(value, indent=2) + '\n').encode('ascii')
    if (len(previous), sha256(previous).hexdigest()) != before:
        raise ValueError('complete previous borrowed authority differs')
    value[key] = sorted([*value[key], *ADDED_BORROWED_RESOURCES])
    if (json.dumps(value, indent=2) + '\n').encode('ascii') != raw:
        raise ValueError('complete borrowed authority inverse differs')
    return previous


def selected_module(raw):
    if (len(raw), sha256(raw).hexdigest()) != ORIGINAL_PIN:
        raise ValueError('complete original stage41 catalog controls differ')
    first = ast.parse(raw)
    added = next(node for node in first.body if isinstance(node, ast.Assign)
        and any(isinstance(target, ast.Name) and target.id == 'ADDED' for target in node.targets))
    old_added = ast.literal_eval(added.value)
    if len(old_added) != 19 or len(ADDED_NATIVE) != 33 or set(old_added) & set(ADDED_NATIVE):
        raise ValueError('explicit native successor input inventory differs')
    products = [name for _, names in STAGES.values() for name in names]
    old_products = "[*previous['publications'], 'hia-arm64-scalar-object', 'hia-keyword-compile', 'hia-worker-compiler-capture', 'hia-worker-compiler-product']"
    new_products = old_products[:-1] + ', ' + ', '.join(repr(name) for name in products) + ']'
    inputs = (
        ('self.assertEqual(names, catalog.NATIVE_WORKER_COMPILER_DAGS)',
         'self.assertEqual(names, catalog.NATIVE_ENUM_WORKSPACE_DAGS)'),
        ("self.assertEqual(names, (*catalog.NATIVE_SCALAR_LEAF_DAGS, 'arm64_scalar', 'keyword', 'worker_compiler'))",
         "self.assertEqual(names, (*catalog.NATIVE_WORKER_COMPILER_DAGS, 'borrowed_workspace', 'worker_compiler_bound', 'worker_compiler_report', 'scalar_helper_workspace', 'enum_workspace'))"),
        ("self.assertEqual(catalog.catalog_layout(names)[2], 'current-native-worker-compiler-forty-one')",
         "self.assertEqual(catalog.catalog_layout(names)[2], 'current-native-enum-workspace-forty-six')"),
        ("self.assertEqual((result['stages'], result['publications']), (41, 158))",
         "self.assertEqual((result['stages'], result['publications']), (46, 169))"),
        ("self.assertEqual(current['publications'], " + old_products + ')',
         "self.assertEqual(current['publications'], " + new_products + ')'),
        ('self.assertEqual(len(paths), count + 18)', 'self.assertEqual(len(paths), count + 51)'),
        ("self.assertEqual(len(release['required_sources']), 1001)",
         "self.assertEqual(len(release['required_sources']), 1026)"),
        ("self.assertEqual(dependencies.check_authorities(ROOT, release['required_sources']), {'native_source_paths': 1908, 'cold_source_paths': 1907})",
         "self.assertEqual(dependencies.check_authorities(ROOT, release['required_sources']), {'native_source_paths': 1941, 'cold_source_paths': 1940})"),
    )
    pairs = [(ast.parse(before).body[0], ast.parse(after).body[0]) for before, after in inputs]
    pairs.append((added, ast.parse('ADDED = ' + repr((*old_added, *ADDED_NATIVE))).body[0]))
    def replace(tree, reverse=False):
        selected = [(after, before) if reverse else (before, after) for before, after in pairs]
        mapping = {shape(before): (index, after) for index, (before, after) in enumerate(selected)}
        counts = [0] * len(selected)
        if len(mapping) != 9:
            raise ValueError('complete catalog input selections are not unique')
        class Select(ast.NodeTransformer):
            def generic_visit(self, node):
                match = mapping.get(shape(node))
                if match is not None:
                    index, after = match
                    counts[index] += 1
                    return deepcopy(after)
                return super().generic_visit(node)
        result = Select().visit(deepcopy(tree))
        if counts != [1] * 9:
            raise ValueError('catalog selection omitted or duplicated an original input')
        return result
    chosen = replace(first)
    if shape(replace(chosen, reverse=True)) != shape(first):
        raise ValueError('complete original catalog AST inverse differs')
    module = ModuleType(ORIGINAL[:-3].replace('/', '.'))
    module.__dict__.update(__file__=str(ROOT / ORIGINAL), __package__='tests')
    exec(compile(ast.fix_missing_locations(chosen), str(ROOT / ORIGINAL), 'exec'), vars(module))
    ids = [module.__name__ + '.' + node.name + '.' + name
        for node in first.body if isinstance(node, ast.ClassDef)
        for name in sorted(item.name for item in node.body
            if isinstance(item, ast.FunctionDef) and item.name.startswith('test_'))]
    if len(ids) != 4 or len(set(ids)) != 4:
        raise ValueError('complete original catalog test inventory differs')
    return module, ids


class NativeComponentCatalogTests(unittest.TestCase):
    def test_authority_synchronization_preserves_byte_order_and_is_idempotent(self):
        required = dependencies.release_dependencies(ROOT)['required_sources']
        with tempfile.TemporaryDirectory(prefix='hia-enum-catalog-order-') as directory:
            root = Path(directory)
            originals = {}
            for name, key in ((dependencies.AUTHORITY, 'paths'),
                              (dependencies.COLD_FILES, 'files')):
                originals[name] = (ROOT / name).read_bytes()
                value = json.loads(originals[name])
                value[key] = sorted(set(value[key]) - set(ADDED_ENUM))
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps(value, indent=2) + '\n')
            for _ in range(2):
                dependencies.synchronize_authorities(root, required)
                for name, original in originals.items():
                    self.assertEqual((root / name).read_bytes(), original, name)

    def test_enum_addition_preserves_the_complete_stage45_table_and_authorities(self):
        actual = (ROOT / dependencies.TABLE).read_bytes()
        rows = [row for row in actual.splitlines(keepends=True)[1:]
                if int(row.split(b'\t')[1]) <= 45]
        previous = b'stage\t45\t168\n' + b''.join(rows)
        self.assertEqual((len(previous), sha256(previous).hexdigest()),
            (130179, 'fcbe8649b11ab9f84339d32574725d7350b504487f56ca72315bd5be9769cb5c'))
        for name, key, size, digest in (
            (dependencies.AUTHORITY, 'paths', 116157, 'a1bb7cfcc79b6367af78d5ef5505adac44010dd0c4096d82342a15a56970443d'),
            (dependencies.COLD_FILES, 'files', 116135, '7a877189c8d54c7b3304483eb065fb2b7ce1f0201ade33f411d78d10eb0b5759')):
            value = json.loads(borrowed_predecessor((ROOT / name).read_bytes(),
                                                   cold=name == dependencies.COLD_FILES))
            self.assertTrue(set(ADDED_ENUM) <= set(value[key]))
            value[key] = sorted(set(value[key]) - set(ADDED_ENUM))
            raw = (json.dumps(value, indent=2) + '\n').encode()
            self.assertEqual((len(raw), sha256(raw).hexdigest()), (size, digest))

    def test_borrowed_authority_selection_rejects_partial_mutable_and_old_domains(self):
        for name, cold in ((dependencies.AUTHORITY, False), (dependencies.COLD_FILES, True)):
            raw = (ROOT / name).read_bytes()
            previous = borrowed_predecessor(raw, cold=cold)
            self.assertEqual((len(previous), sha256(previous).hexdigest()),
                             BORROWED_AUTHORITY_PINS[cold][0])
            changed = raw[:100] + bytes([raw[100] ^ 1]) + raw[101:]
            for wrong in (raw[:-1], raw + b'\n', changed, previous, bytearray(raw), raw.decode()):
                with self.subTest(path=name, kind=type(wrong).__name__), self.assertRaises(ValueError):
                    borrowed_predecessor(wrong, cold=cold)
            with self.assertRaises(ValueError):
                borrowed_predecessor(raw, cold=int(cold))

    def test_complete_stage41_table_and_native_inventories_have_exact_inverses(self):
        actual = (ROOT / dependencies.TABLE).read_bytes()
        rows = [row for row in actual.splitlines(keepends=True)[1:] if int(row.split(b'\t')[1]) <= 41]
        original = b'stage\t41\t158\n' + b''.join(rows)
        self.assertEqual((len(original), sha256(original).hexdigest()),
            (126436, '937ada0e4833a2d1b090006ce1671ea71952e4e6c9a371cdbe31d327fe9a1da3'))
        for name, key, size, digest in (
            (dependencies.AUTHORITY, 'paths', 114674, '27a64b90db33746841684461314ee6fd0873d853d1e2204a845a8051c7935a5b'),
            (dependencies.COLD_FILES, 'files', 114652, 'e6c588de81320e47e402a37050a1ea9b6198888ab97fcabe9407066f2140a30c')):
            value = json.loads((ROOT / name).read_bytes())
            self.assertTrue(set(ADDED_NATIVE) <= set(value[key]))
            value[key] = sorted(set(value[key]) - set(ADDED_NATIVE))
            raw = (json.dumps(value, indent=2) + '\n').encode()
            self.assertEqual((len(raw), sha256(raw).hexdigest()), (size, digest))

    def test_new_stages_keep_complete_products_and_only_native_production_inputs(self):
        report = dependencies.release_dependencies(ROOT)
        recipes = {row['name']: row for row in report['recipes']}
        layout = catalog.catalog_layout(report['registered_dags'])[1]
        for name, (number, outputs) in STAGES.items():
            self.assertEqual(layout[name], number)
            self.assertEqual(recipes[name]['publications'], list(outputs))
            self.assertTrue(recipes[name]['sources'])
            self.assertFalse(any(path.endswith(('.py', '.rs', '.cpp')) for path in recipes[name]['sources']))
        receipt = recipes['worker_compiler_report']
        self.assertEqual(len(receipt['sources']), 8)
        self.assertTrue(all(name.endswith('.hepta') for name in receipt['sources']))
        self.assertIn('tools/hia_worker_compiler_bound_syscalls.S', recipes['worker_compiler_bound']['sources'])

    def test_successors_reject_partial_reordered_and_duplicate_registrations(self):
        domains = (
            (catalog.NATIVE_BORROWED_WORKSPACE_DAGS, 'current-native-borrowed-workspace-forty-two'),
            (catalog.NATIVE_BOUND_COMPILER_DAGS, 'current-native-bound-compiler-forty-three'),
            (catalog.NATIVE_COMPILER_RECEIPT_DAGS, 'current-native-compiler-receipts-forty-four'),
            (catalog.NATIVE_SCALAR_HELPER_WORKSPACE_DAGS, 'current-native-scalar-helper-forty-five'),
            (catalog.NATIVE_ENUM_WORKSPACE_DAGS, 'current-native-enum-workspace-forty-six'))
        for names, profile in domains:
            self.assertEqual(catalog.catalog_layout(names)[2], profile)
            for wrong in ((*names, names[-1]), (*names[:-2], names[-1], names[-2]),
                          (*names, 'worker_compat'), (*names, 'unreviewed_component')):
                with self.subTest(profile=profile, names=wrong), self.assertRaises(ValueError):
                    catalog.catalog_layout(wrong)


def load_tests(loader, tests, pattern):
    global SELECTION
    raw = (ROOT / ORIGINAL).read_bytes()
    module, expected = selected_module(raw)
    selected = loader.loadTestsFromModule(module)
    pending, observed = [selected], []
    while pending:
        item = pending.pop()
        if isinstance(item, unittest.TestSuite):pending.extend(reversed(list(item)))
        else:observed.append(item.id())
    if observed != expected or loader.errors:
        raise ValueError('complete original catalog controls were not loaded')
    SELECTION = {'original_source_sha256': ORIGINAL_PIN[1], 'original_stages': 41,
        'selected_stages': 46, 'original_ids': expected, 'whole_module_ast_inverse_verified': True,
        'physical_original_file_rewritten': False, 'native_qualification_transferred': False,
        'whole_native_delivery_qualified': False}
    class CompleteSuite(unittest.TestSuite):
        def run(self, result, debug=False):
            if (ROOT / ORIGINAL).read_bytes() != raw:raise ValueError('original catalog source changed')
            try:return super().run(result, debug=debug)
            finally:
                if (ROOT / ORIGINAL).read_bytes() != raw:raise ValueError('original catalog source changed')
    return CompleteSuite([selected, tests])
