"""Exact composite successor and all 12 unchanged prior binding controls."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import types
import unittest

from tools import hia_native_generation_composite_binding as binding

ROOT = Path(__file__).resolve().parents[1]


def graph(stage, root=ROOT):
    return (root / binding.prior.prior.BOOT / ('release_stage_' + stage + '.hiastd')).read_bytes()


def inputs(destination):
    for relative in (*binding.LEGACY_FILES, binding.PROFILE_PATH,
                     'tools/hia_native_generation_composite_binding.py'):
        path = destination / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes((ROOT / relative).read_bytes())
    (destination / 'tools/__init__.py').write_bytes(b'')


def predecessor(stage):
    raw = graph(stage)
    return binding.inverse_graph(raw, stage, root=ROOT) if stage in binding.STAGES else raw


class CompositeBindingTests(unittest.TestCase):
    def test_isolated_cli_and_current_complete_scope(self):
        result = subprocess.run([sys.executable, '-I', '-B',
            ROOT / 'tools/hia_native_generation_composite_binding.py', '--root', ROOT],
            capture_output=True, timeout=5, check=True)
        self.assertEqual(result.stderr, b'')
        self.assertEqual(json.loads(result.stdout), binding.prepare(ROOT))
        self.assertEqual(binding.prepare(ROOT)['composite_edited_literals'], 12)
        self.assertIs(binding.prepare(ROOT)['native_execution_claimed'], False)

    def test_complete_forward_inverse_preserves_every_original_node(self):
        profile = binding.load_profile(ROOT)
        count = sites = 0
        for stage in binding.STAGES:
            with self.subTest(stage=stage):
                current = graph(stage)
                original = predecessor(stage)
                self.assertEqual(binding.bind_graph(original, stage, root=ROOT), current)
                self.assertEqual(binding.bind_graph(current, stage, root=ROOT), current)
                self.assertEqual(binding.prior.bind_graph(original, stage, root=ROOT), original)
                row = profile['graphs'][stage]
                self.assertEqual(binding.pin(original), row['previous'])
                self.assertEqual(binding.pin(current), row['current'])
                before_count, before = binding.prior.prior.parse_graph(original)
                after_count, after = binding.prior.prior.parse_graph(current)
                self.assertEqual(before_count, after_count)
                self.assertEqual(len(original), len(current))
                self.assertEqual(len(before), len(after))
                selected = {edit['node'] for edit in row['edits']}
                for index, (old, new) in enumerate(zip(before, after, strict=True)):
                    self.assertEqual(old[:3], new[:3])
                    if index in selected:
                        self.assertEqual(old[0], 12)
                        self.assertNotEqual(old[3], new[3])
                    else:
                        self.assertEqual(old, new)
                count += len(selected)
                sites += row['comparison_sites']
        self.assertEqual((count, sites), (12, 17))
        self.assertIs(profile['whole_release_qualified'], False)

    def test_cross_stage_publication_import_and_unchanged_root_product(self):
        profile = binding.load_profile(ROOT)
        sidecar, root = (profile['graphs'][name] for name in binding.STAGES)
        for field in ('previous', 'current'):
            self.assertEqual(sidecar['subjects']['sidecar_image'][field],
                             root['subjects']['sidecar_import'][field])
        self.assertEqual(len(root['edits']), 2)
        self.assertEqual({row['role'] for row in root['edits']}, {'sidecar_import'})
        historical = json.loads((ROOT / 'docs/HIA_NATIVE_GENERATION_ROOT_RELEASE_BUILD.json').read_bytes())
        product = root['current_publications'][0]
        self.assertEqual({key: product[key] for key in ('bytes', 'sha256')},
                         historical['products'][product['name']])
        self.assertEqual(set(profile['unchanged_graphs']), {'generation_frontend', 'generation_prepare'})

    def test_complete_graphs_refuse_partial_extra_wrong_stage_and_old_reader(self):
        for stage in binding.STAGES:
            current = graph(stage)
            original = predecessor(stage)
            for raw in (current + b' ', current[:-1], original + b'\0',
                        bytes([current[0] ^ 1]) + current[1:]):
                with self.subTest(stage=stage, size=len(raw)), self.assertRaises(ValueError):
                    binding.bind_graph(raw, stage, root=ROOT)
            other = next(name for name in binding.STAGES if name != stage)
            with self.assertRaises(ValueError):
                binding.bind_graph(current, other, root=ROOT)
            with self.assertRaises(ValueError):
                binding.prior.bind_graph(current, stage, root=ROOT)
        with self.assertRaisesRegex(ValueError, 'unregistered'):
            binding.bind_graph(graph(binding.STAGES[0]), 'future', root=ROOT)

    def test_literal_consumers_cannot_become_native_inputs_or_other_roles(self):
        profile = binding.load_profile(ROOT)
        for stage in binding.STAGES:
            row = profile['graphs'][stage]
            published, nodes = binding.prior.prior.parse_graph(predecessor(stage))
            for edit in row['edits']:
                changed = list(nodes)
                index = edit['consumers'][0]
                runners = [node[2][0] for node in nodes[:index] if node[0] == 6]
                changed[index] = ((6, 2048, (runners[-1], 0, edit['handle']), b'') if runners
                                  else (16, 2048, (edit['handle'],), b''))
                with self.subTest(stage=stage, role=edit['role'], field=edit['field']), self.assertRaises(ValueError):
                    binding.rewrite(binding.prior.prior.encode_graph(published, changed), stage, row)

    def test_missing_extra_comparisons_and_wrong_producer_are_rejected(self):
        stage = 'generation_sidecar'
        row = binding.load_profile(ROOT)['graphs'][stage]
        published, nodes = binding.prior.prior.parse_graph(predecessor(stage))
        comparison = row['edits'][0]['consumers'][0]
        for changed in (nodes[:comparison] + nodes[comparison + 1:], nodes + [nodes[comparison]]):
            with self.assertRaisesRegex(ValueError, 'inventory'):
                binding.rewrite(binding.prior.prior.encode_graph(published, changed), stage, row)
        changed = list(nodes)
        subject = row['subjects']['code_packet']
        index = subject['producer_node']
        op, handle, args, payload = changed[index]
        changed[index] = (op, handle, args[:-1] + (args[-2],), payload)
        with self.assertRaisesRegex(ValueError, 'producer or role'):
            binding.rewrite(binding.prior.prior.encode_graph(published, changed), stage, row)
        changed = list(nodes)
        _, _, pair, _ = changed[comparison]
        actual = next(handle for handle in pair if handle != row['edits'][0]['handle'])
        index = next(i for i, node in enumerate(changed) if node[1] == actual)
        op, handle, args, payload = changed[index]
        changed[index] = (op, handle, (row['subjects']['code_image']['handle'],), payload)
        with self.assertRaises(ValueError):
            binding.rewrite(binding.prior.prior.encode_graph(published, changed), stage, row)

    def test_incomplete_literal_relation_and_identity_transition_are_rejected(self):
        stage = 'generation_sidecar'
        row = binding.load_profile(ROOT)['graphs'][stage]
        original = predecessor(stage)
        for altered in (dict(row, edits=row['edits'][:-1]),
                        dict(row, edits=row['edits'] + [row['edits'][0]])):
            with self.assertRaises(ValueError):
                binding.rewrite(original, stage, altered)
        altered = copy.deepcopy(row)
        altered['edits'][0]['after_hex'] = '00' * 32
        with self.assertRaisesRegex(ValueError, 'actual transition'):
            binding.rewrite(original, stage, altered)
        altered = copy.deepcopy(row)
        altered['edits'][0]['subject'] += 1
        with self.assertRaisesRegex(ValueError, 'different subject'):
            binding.rewrite(original, stage, altered)

    def test_whole_profile_old_authors_controls_and_documents_remain_pinned(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            inputs(root)
            path = root / binding.PROFILE_PATH
            original = path.read_bytes()
            path.write_bytes(original + b' ')
            with self.assertRaisesRegex(ValueError, 'complete generation composite profile'):
                binding.load_profile(root)
            path.write_bytes(original)
            for relative in binding.LEGACY_FILES:
                path = root / relative
                original = path.read_bytes()
                path.write_bytes(original + b'\n')
                with self.subTest(path=relative), self.assertRaisesRegex(ValueError, 'complete prior'):
                    binding.load_profile(root)
                path.write_bytes(original)

    def test_preparation_admits_all_inputs_before_write_and_is_idempotent(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            inputs(root)
            for stage in binding.prior.STAGES:
                path = root / binding.prior.prior.BOOT / ('release_stage_' + stage + '.hiastd')
                path.parent.mkdir(parents=True, exist_ok=True)
                # Exercise both upstream old graphs and the explicit new relation.
                path.write_bytes(binding.prior.inverse_graph(predecessor(stage), stage, root=ROOT))
            with self.assertRaisesRegex(ValueError, 'require explicit'):
                binding.prepare(root)
            first = graph(binding.prior.STAGES[0], root)
            path = root / binding.prior.prior.BOOT / 'release_stage_generation_root.hiastd'
            original = path.read_bytes()
            path.write_bytes(original + b' ')
            with self.assertRaises(ValueError):
                binding.prepare(root, write=True)
            self.assertEqual(graph(binding.prior.STAGES[0], root), first)
            path.write_bytes(original)
            report = binding.prepare(root, write=True)
            self.assertIs(report['whole_release_qualified'], False)
            self.assertEqual(binding.prepare(root), report)
            for stage in binding.prior.STAGES:
                self.assertEqual(graph(stage, root), graph(stage))


class OriginalSourceBuilderSuite(unittest.TestSuite):
    """Run the original eight plus original four V3 methods on their full domain."""
    def countTestCases(self):
        return 12

    def run(self, result, debug=False):
        binding.load_profile(ROOT)
        original_path = ROOT / 'tests/test_hia_native_source_builder_binding.py'
        original = original_path.read_bytes()
        binding.require(binding.pin(original) == binding.LEGACY_FILES[
            'tests/test_hia_native_source_builder_binding.py'], 'complete prior binding tests changed')
        with tempfile.TemporaryDirectory(prefix='hia-generation-composite-prior-') as temporary:
            root = Path(temporary)
            inputs(root)
            for stage in binding.prior.prior.STAGES:
                raw = predecessor(stage)
                if stage in binding.prior.STAGES:
                    binding.require(binding.prior.bind_graph(raw, stage, root=ROOT) == raw,
                                    'inverse graph differs from original source-builder scope')
                else:
                    legacy = binding.prior.prior.load_profile(ROOT)
                    binding.require(binding.prior.prior.bind_graph(raw, stage, profile=legacy) == raw,
                                    'unchanged graph differs from original V3 scope')
                path = root / binding.prior.prior.BOOT / ('release_stage_' + stage + '.hiastd')
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)
            module = types.ModuleType('original_source_builder_composite_tests')
            # Defining the exact original module at the private fixture path also
            # binds its original graph(root=ROOT) default to that complete domain.
            module.__file__ = str(root / 'tests/test_hia_native_source_builder_binding.py')
            exec(compile(original, str(original_path), 'exec'), module.__dict__)
            module.ROOT = root
            suite = unittest.defaultTestLoader.loadTestsFromModule(module)
            binding.require(suite.countTestCases() == 12, 'original eight plus four control inventory changed')
            suite.run(result, debug=debug)
        return result


def load_tests(loader, tests, pattern):
    tests.addTest(OriginalSourceBuilderSuite())
    return tests


if __name__ == '__main__':
    unittest.main()
