"""The exact catalog successor and every retained composite/V3 control."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import types
import unittest

from tools import hia_native_generation_catalog_binding as binding

ROOT = Path(__file__).resolve().parents[1]


def graph(stage=binding.STAGE, root=ROOT):
    return (root/binding.BOOT/('release_stage_'+stage+'.hiastd')).read_bytes()


def inputs(root):
    paths = set(binding.prior.LEGACY_FILES) | set(binding.LEGACY_FILES)
    paths.update((binding.PROFILE_PATH, 'tools/hia_native_generation_catalog_binding.py',
                  binding.catalog.CATALOG, binding.catalog.SOURCE,
                  binding.catalog.CATALOG_BEFORE, binding.catalog.SOURCE_BEFORE,
                  binding.catalog.GENERIC_PATH))
    for relative in paths:
        target = root/relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((ROOT/relative).read_bytes())
    (root/'tools/__init__.py').write_bytes(b'')


class CatalogBindingTests(unittest.TestCase):
    def test_current_complete_preparation_is_idempotent(self):
        report = binding.prepare(ROOT)
        self.assertEqual(report['catalog_edited_literals'], 7)
        self.assertEqual(report['catalog_identity_bindings'], 12)
        self.assertEqual(report['retained_composite_edited_literals'], 12)
        self.assertIs(report['all_current'], True)
        self.assertIs(report['native_execution_claimed'], False)
        self.assertIs(report['whole_release_qualified'], False)
        self.assertEqual(binding.prepare(ROOT, write=True), report)

    def test_isolated_source_author_cli(self):
        result = subprocess.run([sys.executable, '-I', '-B',
            ROOT/'tools/hia_native_generation_catalog_binding.py', '--root', ROOT],
            capture_output=True, check=True, timeout=10)
        self.assertEqual(result.stderr, b'')
        self.assertEqual(json.loads(result.stdout), binding.prepare(ROOT))

    def test_complete_forward_inverse_changes_only_seven_typed_literals(self):
        current = graph()
        previous = binding.inverse_graph(current, root=ROOT)
        self.assertEqual(binding.bind_graph(previous, root=ROOT), current)
        self.assertEqual(binding.bind_graph(current, root=ROOT), current)
        self.assertEqual(binding.prior.bind_graph(previous, binding.STAGE, root=ROOT), previous)
        row = binding.load_profile(ROOT)['graph']
        self.assertEqual(binding.pin(previous), row['previous'])
        self.assertEqual(binding.pin(current), row['current'])
        old_count, old = binding.prior.prior.prior.parse_graph(previous)
        new_count, new = binding.prior.prior.prior.parse_graph(current)
        self.assertEqual((len(old), old_count, len(previous)), (1867, 1, 107716))
        self.assertEqual((len(new), new_count, len(current)), (1867, 1, 107716))
        selected = {edit['node'] for edit in row['edits']}
        self.assertEqual(len(selected), 7)
        for index, (before, after) in enumerate(zip(old, new, strict=True)):
            self.assertEqual(before[:3], after[:3])
            self.assertEqual(len(before[3]), len(after[3]))
            if index in selected:
                self.assertEqual(before[0], 12)
                self.assertNotEqual(before[3], after[3])
            else:
                self.assertEqual(before, after)
        self.assertEqual({r['role'] for r in row['identity_bindings']}, set(binding.ROLE_HANDLES))

    def test_id_five_agrees_with_actual_sidecar_and_every_other_identity_stays_fixed(self):
        profile = binding.load_profile(ROOT)
        baseline, _ = binding.catalog.retained_inputs(ROOT)
        current = binding.catalog.parse((ROOT/binding.catalog.CATALOG).read_bytes())
        sidecar = binding.prior.load_profile(ROOT)['graphs']['generation_sidecar']['subjects']['sidecar_image']['current']
        self.assertEqual(profile['catalog']['sidecar'], sidecar)
        self.assertEqual({key: current['components'][4][key] for key in ('bytes','sha256')}, sidecar)
        restored = copy.deepcopy(current)
        restored['components'][4] = baseline['components'][4]
        self.assertEqual(restored, baseline)
        self.assertEqual((ROOT/binding.catalog.SOURCE).read_bytes(), binding.catalog.render(current, baseline))
        self.assertEqual(profile['graph']['subjects']['identity_catalog_source']['current'],
                         binding.pin((ROOT/binding.catalog.SOURCE).read_bytes()))
        self.assertEqual(profile['graph']['subjects']['identity_catalog_json']['current'],
                         binding.pin((ROOT/binding.catalog.CATALOG).read_bytes()))

    def test_catalog_json_must_change_together_with_hia_source_and_root(self):
        record = binding.load_profile(ROOT)['graph']
        published, nodes = binding.prior.prior.prior.parse_graph(graph())
        edit = next(row for row in record['edits'] if row['role'] == 'identity_catalog_json')
        index = edit['node']
        operation, handle, args, _ = nodes[index]
        nodes[index] = (operation, handle, args, bytes.fromhex(edit['before_hex']))
        # This is the formerly incomplete successor: HIA source and root pins
        # were updated while the actual JSON capture still selected old bytes.
        stale_json = binding.prior.prior.prior.encode_graph(published, nodes)
        with self.assertRaises(ValueError):
            binding.bind_graph(stale_json, root=ROOT)
        with self.assertRaisesRegex(ValueError, 'identity literal differs'):
            binding.rewrite(stale_json, record, inverse=True)

    def test_complete_graph_authentication_rejects_other_domains_and_unreviewed_bytes(self):
        current = graph()
        previous = binding.inverse_graph(current, root=ROOT)
        for raw in (current+b' ', current[:-1], previous+b'\0',
                    bytes([current[0]^1])+current[1:], graph('generation_sidecar')):
            with self.subTest(size=len(raw)), self.assertRaises(ValueError):
                binding.bind_graph(raw, root=ROOT)
        with self.assertRaises(ValueError):
            binding.prior.bind_graph(current, binding.STAGE, root=ROOT)
        with self.assertRaises(ValueError):
            binding.inverse_graph(previous, root=ROOT)

    def test_every_changed_and_unchanged_literal_retains_only_its_original_consumers(self):
        row = binding.load_profile(ROOT)['graph']
        previous = binding.inverse_graph(graph(), root=ROOT)
        published, nodes = binding.prior.prior.prior.parse_graph(previous)
        for identity in row['identity_bindings']:
            altered = list(nodes)
            index = identity['consumers'][0]
            altered[index] = (16, 2048, (identity['handle'],), b'')
            raw = binding.prior.prior.prior.encode_graph(published, altered)
            with self.subTest(role=identity['role'], field=identity['field']), self.assertRaises(ValueError):
                binding.rewrite(raw, row)
        for changed in (nodes+[nodes[row['identity_bindings'][0]['consumers'][0]]], nodes[:-1]):
            with self.assertRaisesRegex(ValueError, 'inventory'):
                binding.rewrite(binding.prior.prior.prior.encode_graph(published, changed), row)

    def test_catalog_source_selection_and_compilation_roles_are_resolved(self):
        row = binding.load_profile(ROOT)['graph']
        previous = binding.inverse_graph(graph(), root=ROOT)
        published, nodes = binding.prior.prior.prior.parse_graph(previous)
        changed = list(nodes)
        index = next(i for i, n in enumerate(nodes) if n[1] == 2)
        operation, handle, args, payload = changed[index]
        self.assertIn(binding.catalog.SOURCE.encode(), payload)
        changed[index] = (operation, handle, args, payload.replace(
            b'generation_component_identity_catalog.hepta', b'generation_component_identity_catalog.other'))
        with self.assertRaises(ValueError):
            binding.rewrite(binding.prior.prior.prior.encode_graph(published, changed), row)
        for target in (10, 22):
            changed = list(nodes)
            index = next(i for i,n in enumerate(nodes) if n[1] == target)
            op, handle, args, payload = changed[index]
            changed[index] = (op, handle, (args[0], 5, args[2]), payload)
            with self.assertRaises(ValueError):
                binding.rewrite(binding.prior.prior.prior.encode_graph(published, changed), row)

    def test_missing_duplicate_or_false_identity_relations_are_rejected(self):
        row = binding.load_profile(ROOT)['graph']
        previous = binding.inverse_graph(graph(), root=ROOT)
        for altered in (dict(row, identity_bindings=row['identity_bindings'][:-1]),
                        dict(row, identity_bindings=row['identity_bindings']+[row['identity_bindings'][0]]),
                        dict(row, edits=row['edits'][:-1])):
            with self.assertRaises(ValueError):
                binding.rewrite(previous, altered)
        for key, value in (('after_hex', '00'*32), ('subject', 22), ('changed', False)):
            altered = copy.deepcopy(row)
            altered['identity_bindings'][0][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                binding.rewrite(previous, altered)

    def test_whole_profile_current_sources_and_all_historical_authors_are_pinned(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            inputs(root)
            for relative in (binding.PROFILE_PATH, *binding.LEGACY_FILES,
                             binding.catalog.CATALOG, binding.catalog.SOURCE):
                path = root/relative
                original = path.read_bytes()
                path.write_bytes(original+b'\n')
                with self.subTest(path=relative), self.assertRaises(ValueError):
                    binding.load_profile(root)
                path.write_bytes(original)

    def test_all_inputs_are_admitted_before_publication_and_mixed_ancestors_are_supported(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            inputs(root)
            for stage in binding.prior.prior.STAGES:
                raw = graph(stage)
                if stage == binding.STAGE:
                    raw = binding.inverse_graph(raw, root=ROOT)
                if stage in binding.prior.STAGES:
                    raw = binding.prior.inverse_graph(raw, stage, root=ROOT)
                raw = binding.prior.prior.inverse_graph(raw, stage, root=ROOT)
                path = root/binding.BOOT/('release_stage_'+stage+'.hiastd')
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)
            with self.assertRaisesRegex(ValueError, 'require explicit'):
                binding.prepare(root)
            first = graph(binding.prior.prior.STAGES[0], root)
            path = root/binding.BOOT/'release_stage_generation_root.hiastd'
            original = path.read_bytes()
            path.write_bytes(original+b' ')
            with self.assertRaises(ValueError):
                binding.prepare(root, write=True)
            self.assertEqual(first, graph(binding.prior.prior.STAGES[0], root))
            path.write_bytes(original)
            report = binding.prepare(root, write=True)
            self.assertEqual(binding.prepare(root), report)
            for stage in binding.prior.prior.STAGES:
                self.assertEqual(graph(stage, root), graph(stage))


class OriginalCompositeSuite(unittest.TestSuite):
    """Execute the exact prior test bytes on the exact inverse graph domain."""
    def countTestCases(self):
        return 21

    def run(self, result, debug=False):
        binding.load_profile(ROOT)
        original_path = ROOT/'tests/test_hia_native_generation_composite_binding.py'
        original = original_path.read_bytes()
        binding.require(binding.pin(original) == binding.LEGACY_FILES[
            'tests/test_hia_native_generation_composite_binding.py'],
            'complete prior composite controls changed')
        with tempfile.TemporaryDirectory(prefix='hia-generation-catalog-prior-') as folder:
            root = Path(folder)
            inputs(root)
            for stage in binding.prior.prior.prior.STAGES:
                raw = graph(stage)
                if stage == binding.STAGE:
                    raw = binding.inverse_graph(raw, root=ROOT)
                if stage in binding.prior.STAGES:
                    binding.require(binding.prior.bind_graph(raw, stage, root=ROOT) == raw,
                                    'catalog inverse differs from complete composite domain')
                path = root/binding.BOOT/('release_stage_'+stage+'.hiastd')
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)
            module = types.ModuleType('original_composite_catalog_tests')
            module.__file__ = str(root/'tests/test_hia_native_generation_composite_binding.py')
            exec(compile(original, str(original_path), 'exec'), module.__dict__)
            module.ROOT = root
            suite = unittest.defaultTestLoader.loadTestsFromModule(module)
            binding.require(suite.countTestCases() == 21, 'complete original composite control inventory changed')
            suite.run(result, debug=debug)
        return result


def load_tests(loader, tests, pattern):
    tests.addTest(OriginalCompositeSuite())
    return tests


if __name__ == '__main__':
    unittest.main()
