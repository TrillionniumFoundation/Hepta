"""Current stage38 source integration and retained stage37 refusal controls."""
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from tools import generate_hia_release_extension_catalog as catalog
from tools import hia_native_release_dependencies as dependencies
from tools import hia_scalar_leaf_native_prepare as leaf

ROOT = Path(__file__).resolve().parents[1]


def workspace_table(raw):
    lines = raw.splitlines(keepends=True)
    return b'stage\t37\t153\n' + b''.join(
        line for line in lines[1:] if int(line.split(b'\t')[1]) <= 37)


def source_view(root, names):
    (root / 'tools').mkdir(parents=True)
    (root / 'examples/hia_bootstrap').mkdir(parents=True)
    (root / 'docs').mkdir(parents=True)
    (root / leaf.OWNER).write_text('RELEASE_DAGS = ' + repr(tuple(names)) + '\n')
    for name in catalog.NATIVE_SCALAR_LEAF_DAGS:
        path = 'examples/hia_bootstrap/release_stage_' + name + '.hiastd'
        (root / path).write_bytes((ROOT / path).read_bytes())
    for name in (leaf.AUTHORITY, leaf.COLD, leaf.TABLE):
        (root / name).write_bytes((ROOT / name).read_bytes())


class ScalarLeafReleaseCatalogTests(unittest.TestCase):
    def test_complete_leaf_domain_retains_workspace_domain(self):
        self.assertEqual(dependencies.registered_dags(ROOT), catalog.NATIVE_SCALAR_LEAF_DAGS)
        self.assertEqual(catalog.NATIVE_SCALAR_LEAF_DAGS,
                         (*catalog.NATIVE_SCALAR_WORKSPACE_DAGS, 'scalar_leaf'))
        self.assertEqual(catalog.catalog_layout(catalog.NATIVE_SCALAR_WORKSPACE_DAGS)[2],
                         'current-native-scalar-workspace-thirty-seven')
        self.assertEqual(catalog.catalog_layout(catalog.NATIVE_SCALAR_LEAF_DAGS)[2],
                         'current-native-scalar-leaf-thirty-eight')
        for names in (catalog.NATIVE_SCALAR_LEAF_DAGS[::-1],
                      (*catalog.NATIVE_SCALAR_LEAF_DAGS, 'scalar_leaf'),
                      tuple(name for name in catalog.NATIVE_SCALAR_LEAF_DAGS
                            if name != 'scalar_workspace')):
            with self.subTest(names=names), self.assertRaises(ValueError):
                catalog.catalog_layout(names)

    def test_both_complete_domains_replay_and_all_old_rows_remain(self):
        actual = (ROOT / leaf.TABLE).read_bytes()
        before = workspace_table(actual)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source_view(root, catalog.NATIVE_SCALAR_WORKSPACE_DAGS)
            replay, old = catalog.generated_table(root, source_table=before)
            self.assertEqual(replay, before)
            self.assertEqual((old['stages'], old['publications']), (37, 153))
            (root / leaf.OWNER).write_text('RELEASE_DAGS = '
                                           + repr(catalog.NATIVE_SCALAR_LEAF_DAGS) + '\n')
            after, report = catalog.generated_table(root, source_table=before)
            self.assertEqual(after, actual)
            self.assertEqual(workspace_table(after), before)
            self.assertEqual((report['stages'], report['publications']), (38, 154))
            self.assertEqual(catalog.generated_table(root, source_table=after)[0], after)
        recipe = dependencies.read_recipe((ROOT / leaf.NATIVE_INPUTS[0]).read_bytes())
        rows = [line.split(b'\t') for line in actual.splitlines()[1:]
                if line.split(b'\t')[1] == b'38']
        self.assertEqual({row[2].decode() for row in rows if row[0] == b'resource'},
                         set(recipe['sources']) | {leaf.NATIVE_INPUTS[0]})
        self.assertEqual([row[2].decode() for row in rows if row[0] == b'output'],
                         ['hia-scalar-leaf-build'])

    def test_actual_source_closure_adds_only_five_native_inputs(self):
        release = dependencies.release_dependencies(ROOT)
        self.assertEqual(len(release['required_sources']), 984)
        self.assertLessEqual(set(leaf.NATIVE_INPUTS), set(release['required_sources']))
        self.assertEqual(dependencies.check_authorities(ROOT, release['required_sources']),
                         {'native_source_paths': 1890, 'cold_source_paths': 1889})
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source_view(root, catalog.NATIVE_SCALAR_LEAF_DAGS)
            for name, key in ((leaf.AUTHORITY, 'paths'), (leaf.COLD, 'files')):
                value = json.loads((root / name).read_bytes())
                value[key] = [path for path in value[key] if path not in leaf.NATIVE_INPUTS]
                (root / name).write_text(json.dumps(value))
            with self.assertRaises(ValueError):
                dependencies.check_authorities(root, release['required_sources'])
            dependencies.synchronize_authorities(root, release['required_sources'])
            for name, key in ((leaf.AUTHORITY, 'paths'), (leaf.COLD, 'files')):
                paths = json.loads((root / name).read_bytes())[key]
                self.assertEqual(paths, json.loads((ROOT / name).read_bytes())[key])
                self.assertFalse(any(path.endswith(('.py', '.rs', '.cpp')) for path in paths))

    def test_wrong_stage_identity_and_mixed_registration_are_refused(self):
        actual = (ROOT / leaf.TABLE).read_bytes()
        wrong = actual.replace(b'stage\t38\tnative-release-dag-scalar_leaf',
                               b'stage\t39\tnative-release-dag-scalar_leaf')
        with self.assertRaises(ValueError):
            catalog.generated_table(ROOT, source_table=wrong)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source_view(root, catalog.NATIVE_SCALAR_WORKSPACE_DAGS)
            with self.assertRaises(ValueError):
                catalog.generated_table(root, source_table=actual)

    def test_every_complete_author_input_is_registered_once(self):
        from tools.hia_selfhost_contract import SOURCE_FILES
        lines = (ROOT / 'MANIFEST.in').read_text().splitlines()
        for name in leaf.REGISTERED_MEMBERS:
            with self.subTest(name=name):
                self.assertTrue((ROOT / name).is_file())
                self.assertEqual(SOURCE_FILES.count(name), 1)
                self.assertEqual(lines.count('include ' + name), 1)

    def test_builder_accepts_native_inputs_and_captures_separate_authors(self):
        from tools.build_hia_scalar_leaf_native import (
            capture_sources, NATIVE_SOURCE_FILES, AUTHORING_SOURCE_FILES, SOURCE_FILES)
        native = {name: sha256((ROOT / name).read_bytes()).hexdigest()
                  for name in NATIVE_SOURCE_FILES}
        inputs, pins = capture_sources(ROOT, native)
        self.assertEqual(set(inputs), set(SOURCE_FILES))
        self.assertEqual(pins, {name: sha256(raw).hexdigest() for name, raw in inputs.items()})
        self.assertTrue(set(AUTHORING_SOURCE_FILES).isdisjoint(native))
        for name in NATIVE_SOURCE_FILES:
            for changed in ({key: value for key, value in native.items() if key != name},
                            dict(native, **{name: '0' * 64})):
                with self.subTest(name=name, changed=changed), self.assertRaises(ValueError):
                    capture_sources(ROOT, changed)


if __name__ == '__main__':
    unittest.main()
