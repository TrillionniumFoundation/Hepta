"""Complete current native sources and the explicitly retained stage-38 table."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

from tools import generate_hia_release_extension_catalog as catalog
from tools import hia_native_release_dependencies as dependencies

ROOT = Path(__file__).resolve().parents[1]
RETIRED = 'tools/hia_scalar_workspace_pipeline.S'
ADDED = (
    'examples/hia_bootstrap/arm64_container_input.hepta',
    'examples/hia_bootstrap/arm64_encoding.hepta',
    'examples/hia_bootstrap/arm64_object_container.hepta',
    'examples/hia_bootstrap/arm64_pipeline_input.hepta',
    'examples/hia_bootstrap/arm64_pipeline_packer.hepta',
    'examples/hia_bootstrap/arm64_scalar_lowering.hepta',
    'examples/hia_bootstrap/arm64_scalar_packet.hepta',
    'examples/hia_bootstrap/release_stage_arm64_scalar.hiastd',
    'examples/hia_bootstrap/release_stage_keyword.hiastd',
    'examples/hia_bootstrap/release_stage_worker_compiler.hiastd',
    'examples/hia_bootstrap/selfhost_keyword_bundle_packer.hepta',
    'examples/hia_bootstrap/selfhost_keyword_core.hepta',
    'examples/hia_bootstrap/selfhost_keyword_table.hepta',
    'examples/hia_bootstrap/worker_compiler_capture.hepta',
    'examples/hia_bootstrap/worker_compiler_capture_packer.hepta',
    'examples/hia_bootstrap/worker_compiler_product.hepta',
    'examples/hia_bootstrap/worker_compiler_product_bind.hepta',
    'examples/hia_bootstrap/worker_compiler_product_packer.hepta',
    'examples/hia_bootstrap/worker_compiler_selection.hepta',
)


class CurrentNativeReleaseCatalogTests(unittest.TestCase):
    def test_complete_current_order_and_exact_predecessor_domains(self):
        names = dependencies.registered_dags(ROOT)
        self.assertEqual(names, catalog.NATIVE_WORKER_COMPILER_DAGS)
        self.assertEqual(names, (*catalog.NATIVE_SCALAR_LEAF_DAGS, 'arm64_scalar', 'keyword', 'worker_compiler'))
        self.assertEqual(catalog.catalog_layout(names)[2], 'current-native-worker-compiler-forty-one')
        self.assertEqual(catalog.catalog_layout(catalog.NATIVE_KEYWORD_DAGS)[2], 'current-native-keyword-forty')
        self.assertEqual(catalog.catalog_layout(catalog.NATIVE_ARM64_SCALAR_DAGS)[2],
                         'current-native-arm64-thirty-nine')
        self.assertEqual(catalog.catalog_layout(catalog.NATIVE_SCALAR_LEAF_DAGS)[2],
                         'current-native-scalar-leaf-thirty-eight')
        self.assertEqual(catalog.catalog_layout(catalog.NATIVE_SCALAR_WORKSPACE_DAGS)[2],
                         'current-native-scalar-workspace-thirty-seven')
        for wrong in (names[::-1], (*names, 'keyword'),
                      (*catalog.NATIVE_SCALAR_LEAF_DAGS, 'keyword', 'arm64_scalar', 'worker_compiler'),
                      (*catalog.NATIVE_SCALAR_LEAF_DAGS, 'keyword', 'worker_compiler'),
                      (*catalog.NATIVE_ARM64_SCALAR_DAGS, 'worker_compiler'), (*names, 'unregistered')):
            with self.subTest(names=wrong), self.assertRaises(ValueError):
                catalog.catalog_layout(wrong)

    def test_actual_catalog_replays_and_exact_38_rows_survive_declared_retirement(self):
        actual = (ROOT / dependencies.TABLE).read_bytes()
        replay, result = catalog.generated_table(ROOT)
        self.assertEqual(replay, actual)
        self.assertEqual((result['stages'], result['publications']), (41, 158))
        self.assertEqual(result['extension_stages']['arm64_scalar'], 39)
        self.assertEqual(result['extension_stages']['keyword'], 40)
        self.assertEqual(result['extension_stages']['worker_compiler'], 41)
        rows = [row for row in actual.splitlines(keepends=True)[1:]
                if int(row.split(b'\t')[1]) <= 38]
        retired_row = b'resource\t37\t' + RETIRED.encode() + b'\n'
        self.assertNotIn(retired_row, rows)
        position = rows.index(b'output\t37\thia-workspace-scalar-link\n')
        rows.insert(position, retired_row)
        original = b'stage\t38\t154\n' + b''.join(rows)
        self.assertEqual(len(original), 124113)
        self.assertEqual(sha256(original).hexdigest(),
                         '1c0b88ca524d93475572a92c7e3eac169dd0efe6f917888528d025efad2d9836')
        # Every old row, including ordering, has a complete exact comparison.
        previous = dependencies.read_source_table(original)
        current = dependencies.read_source_table(actual)
        self.assertEqual(current['publications'],
                         [*previous['publications'], 'hia-arm64-scalar-object', 'hia-keyword-compile',
                          'hia-worker-compiler-capture', 'hia-worker-compiler-product'])

    def test_complete_native_inventory_has_only_explicit_additions_and_one_retirement(self):
        expected = ((dependencies.AUTHORITY, 'paths', 1890, 113567,
                     'd318f04b778e4812795413314215f31659cd5a37c349a9eae9a1d544a2695f9c'),
                    (dependencies.COLD_FILES, 'files', 1889, 113545,
                     '0aae3dfd450ea5477b45b6be5a656a22a24176d81f0e538f4245363aa2b80308'))
        for name, key, count, size, digest in expected:
            current = json.loads((ROOT / name).read_bytes())
            paths = current[key]
            self.assertEqual(paths, sorted(set(paths)))
            self.assertEqual(len(paths), count + 18)
            self.assertTrue(set(ADDED) <= set(paths))
            self.assertNotIn(RETIRED, paths)
            self.assertFalse(any(path.endswith(('.py', '.rs', '.cpp')) for path in paths))
            previous = dict(current, **{key: sorted((set(paths) - set(ADDED)) | {RETIRED})})
            raw = (json.dumps(previous, indent=2) + '\n').encode()
            self.assertEqual((len(raw), sha256(raw).hexdigest()), (size, digest))
        release = dependencies.release_dependencies(ROOT)
        self.assertEqual(len(release['required_sources']), 1001)
        self.assertNotIn(RETIRED, release['required_sources'])
        self.assertEqual(dependencies.check_authorities(ROOT, release['required_sources']),
                         {'native_source_paths': 1908, 'cold_source_paths': 1907})
        dependencies.check_source_files(ROOT, release['required_sources'])

    def test_workspace_recipe_uses_hia_without_opening_assembly_or_running_author_tools(self):
        from tools import generate_hia_scalar_workspace_release as workspace
        original_read = Path.read_bytes
        def read(path):
            if path.suffix in ('.S', '.s', '.inc'):
                raise AssertionError('current workspace recipe consulted assembly: ' + str(path))
            return original_read(path)
        with patch.object(Path, 'read_bytes', read), \
             patch.object(subprocess, 'run', side_effect=AssertionError('external author process')), \
             patch.object(subprocess, 'Popen', side_effect=AssertionError('external author process')), \
             patch.object(subprocess, 'check_output', side_effect=AssertionError('external author process')):
            recipe = workspace.build_recipe(ROOT)
            actual = (ROOT / workspace.RECIPE).read_bytes()
        self.assertEqual(recipe.binary(), actual)
        parsed = dependencies.read_recipe(actual)
        self.assertEqual(parsed['publications'], ['hia-workspace-scalar-link'])
        self.assertTrue(all(name.endswith('.hepta') for name in parsed['sources']))
        self.assertEqual(set(parsed['sources']), set(workspace.COMPILED))
        self.assertEqual(recipe.nodes[-1][0], 7)


if __name__ == '__main__':
    unittest.main()
