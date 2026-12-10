"""Complete original custody execution and changed-input comparison controls."""
import ast
from pathlib import Path
import subprocess
import tempfile
import unittest

from tools import hia_native_package_cli_history as reader
from tools import hia_native_package_cli_input_successor as legacy
from tools import hia_native_package_source_history as history
from tools import hia_public_native_package_cli_comparison as comparison
from tools import hia_public_native_package_custody as current

ROOT = Path(__file__).resolve().parents[1]


class PublicNativePackageCustodyTests(unittest.TestCase):
    def inputs(self, root=ROOT):
        profile = reader.load_profile(ROOT)
        capture = reader._Capture(root)
        return capture, {name: capture.take(name)
                         for name in profile['current_input_sources']}, profile

    def fixture(self):
        temporary = tempfile.TemporaryDirectory(prefix='hia-public-cli-comparison-control-')
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name).resolve()
        for name in reader.load_profile(ROOT)['current_input_sources']:
            target = root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((ROOT / name).read_bytes())
            target.chmod(0o644)
        return root

    def test_complete_legacy_comparison_functions_and_class_are_retained(self):
        old = ast.parse((ROOT / legacy.SELF).read_bytes())
        new = ast.parse((ROOT / comparison.SELF).read_bytes())
        keep = lambda tree: [ast.dump(node, include_attributes=False)
                             for node in tree.body
                             if isinstance(node, (ast.FunctionDef, ast.ClassDef))]
        self.assertEqual(keep(old), keep(new))
        self.assertEqual(current.pin((ROOT / legacy.SELF).read_bytes()), current.LEGACY_PIN)
        capture, inputs, profile = self.inputs()
        selected = comparison.InputComparison(capture, inputs, profile)
        self.assertEqual({name: history.pin(raw) for name, raw in selected.sources.items()},
                         profile['current_input_sources'])
        self.assertEqual(set(selected.sources), set(inputs))
        for name in comparison.PATHS:
            self.assertNotEqual(selected.sources[name], inputs[name])
        selected.verify()
        self.assertFalse(selected.review['physical_capture_rewritten'])
        self.assertTrue(selected.review['materialized_owners_use_actual_current_bytes'])

    def test_every_complete_current_input_rejects_physical_byte_changes(self):
        profile = reader.load_profile(ROOT)
        for name in profile['current_input_sources']:
            with self.subTest(path=name):
                root = self.fixture()
                path = root / name
                raw = path.read_bytes()
                path.write_bytes(bytes([raw[0] ^ 1]) + raw[1:])
                capture, inputs, retained = self.inputs(root)
                with self.assertRaises(ValueError):
                    comparison.InputComparison(capture, inputs, retained)

    def test_projected_and_unprojected_late_same_bytes_replacements_are_rejected(self):
        names = ('examples/hia_bootstrap/cli_control.hepta',
                 'examples/hia_bootstrap/cli_format.hepta')
        for name in names:
            for replacement in (False, True):
                with self.subTest(path=name, replacement=replacement):
                    root = self.fixture()
                    capture, inputs, profile = self.inputs(root)
                    selected = comparison.InputComparison(capture, inputs, profile)
                    path = root / name
                    raw = path.read_bytes()
                    if replacement:
                        other = path.with_suffix('.replacement')
                        other.write_bytes(raw)
                        other.chmod(0o644)
                        other.replace(path)
                    else:
                        path.write_bytes(raw)
                    with self.assertRaises(ValueError):
                        selected.verify()

    def test_input_inventory_and_mutable_or_foreign_values_are_rejected(self):
        capture, inputs, profile = self.inputs()
        name = next(iter(inputs))
        missing = dict(inputs)
        del missing[name]
        cases = (missing, {**inputs, 'unknown.py': b'unknown'},
                 {**inputs, name: bytearray(inputs[name])},
                 {**inputs, name: b'foreign complete bytes'})
        for changed in cases:
            with self.subTest(names=tuple(changed)), self.assertRaises(ValueError):
                comparison.InputComparison(capture, changed, profile)

    def test_real_original_git_show_and_complete_current_wheel_source_are_bound(self):
        from tools import build_hia_default_release as wheel
        before = wheel.ROOT
        actual = (ROOT / current.WHEEL_SOURCE).read_bytes()
        with current.original_wheel_view(ROOT) as view:
            self.assertEqual(wheel.ROOT, view)
            self.assertEqual((view / current.WHEEL_SOURCE).read_bytes(), actual)
            old = subprocess.check_output(['git', '-C', str(view), 'show',
                                          current.WHEEL_COMMIT + ':' + current.WHEEL_SOURCE])
            self.assertEqual(history.pin(old)['git_blob'], current.WHEEL_BLOB)
            self.assertEqual(subprocess.check_output(['git', '-C', str(view),
                                                     'rev-list', '--all']), b'')
        self.assertIs(wheel.ROOT, before)

    def test_original_complete_plan_and_scoped_namespaces_are_preserved(self):
        import tools
        from tests import test_hia_native_package_custody as original
        loader = unittest.TestLoader()
        suite = loader.loadTestsFromModule(original)
        self.assertFalse(loader.errors)
        ids = tuple(test.id() for test in history._cases(suite))
        self.assertEqual(len(ids), 30)
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(ids.count(current.WHEEL_TEST), 1)
        self.assertIs(tools.hia_native_package_cli_input_successor, legacy)
        with current.comparison_view(ROOT):
            self.assertIs(tools.hia_native_package_cli_input_successor, comparison)
        self.assertIs(tools.hia_native_package_cli_input_successor, legacy)


if __name__ == '__main__':
    unittest.main()
