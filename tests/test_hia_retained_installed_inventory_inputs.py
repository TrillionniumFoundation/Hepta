"""Current physical custody and refusal controls for explicit prior test data."""
import ast
from hashlib import sha256
import importlib
import os
from pathlib import Path
import tempfile
import unittest

from tests import hia_retained_installed_inventory_inputs as inputs

ROOT = Path(__file__).absolute().parents[1]
METHODS = {
    'tests/test_hia_installed_resource_history.py:InstalledResourceHistoryTests:test_current_source_replays_complete_current_and_historical_predecessors': (1892, 'ddd0ee2db82bf15796c76853139017411b29a204c590e45b4d5b00ddc1d52a3e'),
    'tests/test_hia_installed_resource_history.py:InstalledResourceHistoryTests:test_all_thirty_methods_remain_and_twenty_eight_are_unchanged': (2079, '7a871709bb1ef81a8238e3d6296747c5b549797e005d9ec76408c146d60ebe04'),
    'tests/test_hia_installed_resource_history.py:InstalledResourceHistoryTests:test_terminal_fixture_and_physical_source_mutation_refuse': (1581, 'f259b044b3af8eeaba40c531b3187c3070e1b4dd798a6a2996e1607f58b3e964'),
    'tests/test_hia_package_resource_inventory.py:PackageResourceInventoryTests:test_current_admission_keeps_every_original_resource_once': (1252, '402fe71fdc61d24c4be29f1e2c448efe80f9fe715c02a255d5baf31fd25e3bb1'),
    'tests/test_hia_package_resource_inventory.py:PackageResourceInventoryTests:test_current_word_resource_keeps_the_complete_original_inventory': (1175, '9a0953bea1cfdf0ac3fe6b9961337d37bd185369253d0b087e26cefe18fada5d'),
}


class RetainedInstalledInventoryInputTests(unittest.TestCase):
    def test_all_five_original_method_sources_remain_exact(self):
        self.assertEqual(len(METHODS), 5)
        for key, expected in METHODS.items():
            name, group, method = key.split(':')
            source = (ROOT / name).read_text()
            cls = next(n for n in ast.parse(source).body
                       if isinstance(n, ast.ClassDef) and n.name == group)
            node = next(n for n in cls.body
                        if isinstance(n, ast.FunctionDef) and n.name == method)
            raw = ast.get_source_segment(source, node).encode()
            self.assertEqual((len(raw), sha256(raw).hexdigest()), expected)

    def test_complete_current_inputs_and_real_private_predecessors_remain_distinct(self):
        for domain, (module, _) in inputs.DOMAINS.items():
            namespace = dict(vars(importlib.import_module(module)))
            initial = dict(namespace)
            with self.subTest(domain=domain), inputs.selected_inputs(namespace, domain) as (prepared, staged):
                self.assertNotEqual(namespace['ROOT'], ROOT)
                self.assertEqual(staged.root, namespace['ROOT'])
                changed = set(prepared.report['explicit_replacements'])
                self.assertEqual(len(changed), 1)
                for name, row in prepared.original.items():
                    self.assertEqual(staged._initial[name], row)
                    self.assertEqual((staged.root / name).read_bytes(), row[0])
                    if name in changed:
                        self.assertNotEqual(prepared.current.captures[name], row[0])
                    else:
                        self.assertEqual(prepared.current.captures[name], row[0])
                self.assertFalse(prepared.report['physical_capture_rewritten'])
                self.assertFalse(prepared.report['current_product_execution_qualified'])
                prepared.verify()
            self.assertEqual(namespace, initial)
            self.assertFalse(staged.root.exists())

    def test_private_mutation_review_relabel_and_body_failure_restore_bindings(self):
        for domain, (module, _) in inputs.DOMAINS.items():
            for change in ('bytes', 'extra', 'review', 'binding', 'body'):
                namespace = dict(vars(importlib.import_module(module)))
                initial = dict(namespace)
                exception = RuntimeError if change == 'body' else ValueError
                with self.subTest(domain=domain, change=change), self.assertRaises(exception):
                    with inputs.selected_inputs(namespace, domain) as (prepared, staged):
                        if change == 'body':
                            raise RuntimeError('controlled retained assertion failure')
                        if change == 'bytes':
                            name = next(iter(prepared.report['explicit_replacements']))
                            target = staged.root / name
                            target.write_bytes(target.read_bytes() + b'\n')
                        elif change == 'extra':
                            (staged.root / 'extra').write_bytes(b'extra')
                        elif change == 'review':
                            prepared.report['current_product_execution_qualified'] = True
                        else:
                            namespace['ROOT'] = ROOT
                self.assertEqual(namespace, initial)
                self.assertFalse(staged.root.exists())

    def test_unknown_current_bytes_and_late_source_identity_changes_are_refused(self):
        original = inputs.Inputs(ROOT, 'installed-caller')
        for change in ('unknown', 'late-bytes', 'late-mode', 'late-inode'):
            with self.subTest(change=change), tempfile.TemporaryDirectory(prefix='hia-package-input-control-') as directory:
                root = Path(directory)
                for name, (raw, mode) in original.current._initial.items():
                    target = root / name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(raw)
                    target.chmod(mode)
                target = root / 'tests/test_hia_agent_installed_resources.py'
                if change == 'unknown':
                    target.write_bytes(target.read_bytes() + b'\n')
                    with self.assertRaises(ValueError):
                        inputs.Inputs(root, 'installed-caller')
                    continue
                current = inputs.Inputs(root, 'installed-caller')
                if change == 'late-bytes':
                    target.write_bytes(target.read_bytes() + b'\n')
                elif change == 'late-mode':
                    target.chmod((target.stat().st_mode & 0o777) ^ 0o100)
                else:
                    replacement = root / 'replacement'
                    replacement.write_bytes(target.read_bytes())
                    replacement.chmod(target.stat().st_mode & 0o777)
                    os.replace(replacement, target)
                with self.assertRaises(ValueError):
                    current.verify()
        original.verify()


if __name__ == '__main__':
    unittest.main()
