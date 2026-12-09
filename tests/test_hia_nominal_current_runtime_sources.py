"""Complete source inverses and refusal controls for the nominal current domain."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from tools import hia_nominal_current_runtime_source as source

ROOT = Path(__file__).resolve().parents[1]


class NominalCurrentRuntimeSourceTests(unittest.TestCase):
    def test_complete_program_has_only_two_expectations_and_reference_launch(self):
        value = source.declaration()
        original = (ROOT / source.ORIGINAL).read_bytes()
        current = source.project(original)
        self.assertEqual(source.restore(current), original)
        self.assertEqual(source.pin(current), value['current'])
        old_tree, new_tree = ast.parse(original), ast.parse(current)
        self.assertEqual(len(old_tree.body), len(new_tree.body))
        changed = []
        for old, new in zip(old_tree.body, new_tree.body):
            if ast.dump(old, include_attributes=False) != ast.dump(new, include_attributes=False):
                self.assertIsInstance(old, ast.FunctionDef)
                self.assertEqual(old.name, new.name)
                changed.append(old.name)
        self.assertEqual(changed, ['check_argument_cli', 'check_render_assembly', 'check_publication'])
        self.assertEqual(current.count(b'timeout=20'), original.count(b'timeout=20'))
        self.assertEqual(current.count(b"env={'PATH': ''}"), original.count(b"env={'PATH': ''}"))
        self.assertEqual([n.name for n in old_tree.body if isinstance(n, ast.FunctionDef)],
                         [n.name for n in new_tree.body if isinstance(n, ast.FunctionDef)])
        self.assertEqual(len(original), 57259)
        self.assertEqual(sha256(original).hexdigest(),
                         'd67c72e54b71ee17e4bf945ec868e6f485eaed03a8e2814bf2052f419c369811')

    def test_reference_launch_only_adds_bytecode_suppression(self):
        old_tree = ast.parse((ROOT / source.ORIGINAL).read_bytes())
        current = source.project((ROOT / source.ORIGINAL).read_bytes())
        new_tree = ast.parse(current)
        old = next(n for n in old_tree.body
                   if isinstance(n, ast.FunctionDef) and n.name == 'check_argument_cli')
        new = next(n for n in new_tree.body
                   if isinstance(n, ast.FunctionDef) and n.name == old.name)
        launch = next(n.value for n in new.body
                      if isinstance(n, ast.Assign) and len(n.targets) == 1
                      and isinstance(n.targets[0], ast.Name) and n.targets[0].id == 'reference')
        self.assertIsInstance(launch, ast.List)
        self.assertEqual(ast.dump(launch.elts[0], include_attributes=False),
                         ast.dump(ast.parse('sys.executable', mode='eval').body,
                                  include_attributes=False))
        self.assertEqual(launch.elts[1].value, '-B')
        self.assertEqual(launch.elts[2].value, '-c')
        del launch.elts[1]
        self.assertEqual(ast.dump(new, include_attributes=False),
                         ast.dump(old, include_attributes=False))
        value = source.source_relation()
        self.assertEqual(value['changed_expectations'],
                         ['check_render_assembly', 'check_publication'])
        self.assertTrue(value['reference_bytecode_writes_disabled'])

    def test_real_reference_python_preserves_fresh_source_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            module = root / 'nominal_reference_cache_probe.py'
            raw = b'VALUE = "complete-reference-child"\n'
            module.write_bytes(raw)
            module.chmod(0o644)
            fields = ('st_dev', 'st_ino', 'st_mode', 'st_nlink',
                      'st_mtime_ns', 'st_ctime_ns')
            before = tuple(getattr(root.lstat(), field) for field in fields)
            run = subprocess.run(
                [sys.executable, '-B', '-c',
                 'import nominal_reference_cache_probe as p; print(p.VALUE)'],
                env={'PATH': '', 'LC_ALL': 'C.UTF-8', 'NO_COLOR': '1',
                     'PYTHONPATH': str(root)},
                stdin=subprocess.DEVNULL, capture_output=True, timeout=20, check=False)
            self.assertEqual((run.returncode, run.stdout, run.stderr),
                             (0, b'complete-reference-child\n', b''))
            self.assertEqual(module.read_bytes(), raw)
            self.assertEqual(sorted(p.name for p in root.iterdir()), [module.name])
            self.assertEqual(tuple(getattr(root.lstat(), field) for field in fields), before)

    def test_actual_nominal_assembly_commit_has_a_complete_source_inverse(self):
        value = source.declaration()['nominal_assembly_inverse']
        current = (ROOT / 'tools/hia_nominal_constructor.S').read_bytes()
        self.assertEqual(source.pin(current), value['current'])
        prior = current
        for row in reversed(value['edits']):
            before, after = row['old'].encode(), row['new'].encode()
            self.assertEqual(prior[row['new_start']:row['new_end']], after)
            prior = prior[:row['new_start']] + before + prior[row['new_end']:]
        self.assertEqual(source.pin(prior), value['original'])
        forward = prior
        for row in reversed(value['edits']):
            before, after = row['old'].encode(), row['new'].encode()
            self.assertEqual(forward[row['old_start']:row['old_end']], before)
            forward = forward[:row['old_start']] + after + forward[row['old_end']:]
        self.assertEqual(forward, current)
        self.assertIn(b'jmp primitive_stdin_refusal', current)
        self.assertIn(b'Raw handoff frames retain their original wire ABI.', current)

    def test_unknown_original_bytes_are_rejected(self):
        raw = (ROOT / source.ORIGINAL).read_bytes()
        for invalid in (raw + b'\n', raw[:-1], raw.replace(b'timeout=20', b'timeout=21', 1)):
            with self.subTest(size=len(invalid)), self.assertRaises(ValueError):
                source.project(invalid)

    def test_unknown_selected_bytes_or_expected_diagnostics_are_rejected(self):
        raw = source.project((ROOT / source.ORIGINAL).read_bytes())
        for invalid in (raw + b'\n', raw[:-1], raw.replace(b'E_DRIVER', b'E_OTHER', 1),
                        raw.replace(b"[sys.executable, '-B', '-c'", b"[sys.executable, '-c'", 1)):
            with self.subTest(size=len(invalid)), self.assertRaises(ValueError):
                source.restore(invalid)

    def test_fixed_inputs_bind_original_and_current_products(self):
        rows = source.verify_inputs()
        self.assertEqual(set(rows), set(source.declaration()['unchanged_inputs']))
        self.assertIn('hepta/cli.py', rows)
        self.assertIn('tools/hia_nominal_constructor.S', rows)
        self.assertIn('examples/hia_bootstrap/core_nominal_report_json.hepta', rows)
        value = source.declaration()['diagnostic_history']
        self.assertEqual(value['nominal_commit'], 'e73deace6706a865b455d5227ba28543302246dd')
        self.assertEqual(value['nominal_blob'], 'c26f2491c2798f795552c7a69db256f7e7210a7f')
        self.assertFalse(source.source_relation()['historical_silent_domain_passed'])
        self.assertFalse(source.source_relation()['cold_qualification_transferred'])

    def test_complete_fixed_input_byte_changes_modes_and_symlinks_reject(self):
        for change in ('bytes', 'mode', 'symlink'):
            with self.subTest(change=change), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                for name in source.declaration()['unchanged_inputs']:
                    target = root / name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes((ROOT / name).read_bytes())
                    target.chmod(0o644)
                target = root / 'hepta/cli.py'
                if change == 'bytes':
                    target.write_bytes(target.read_bytes() + b'\n')
                elif change == 'mode':
                    target.chmod(0o600)
                else:
                    target.rename(target.with_suffix('.preserved'))
                    target.symlink_to(target.with_suffix('.preserved').name)
                with self.assertRaises((ValueError, OSError)):
                    source.verify_inputs(root)

    def test_reference_is_the_real_physical_reference_function(self):
        raw = (ROOT / 'hepta/cli.py').read_bytes()
        module, function, code = source.reference_identity(raw)
        self.assertIs(module._reference_hia_main, function)
        self.assertIs(function.__code__, code)
        with patch.object(module, '_reference_hia_main', lambda argv: 2):
            with self.assertRaises(ValueError):
                source.reference_identity(raw)

    def test_current_scope_keeps_every_original_callable_and_exception(self):
        with source.current_scope() as namespace:
            self.assertEqual(namespace['__file__'], str(ROOT / source.ORIGINAL))
            self.assertTrue(callable(namespace['check']))
            self.assertTrue(callable(namespace['check_render_assembly']))
            self.assertTrue(callable(namespace['check_publication']))
            self.assertNotIn('_reference_hia_main', namespace)
        with self.assertRaisesRegex(RuntimeError, 'preserved failure'):
            with source.current_scope():
                raise RuntimeError('preserved failure')

    def test_complete_workflow_inverse_changes_only_one_runtime_entry(self):
        raw = (ROOT / '.github/workflows/hia-core.yml').read_bytes()
        previous = source.workflow_predecessor(raw)
        declaration = source.declaration()['workflow']
        self.assertEqual(source.pin(previous), declaration['original'])
        self.assertEqual(raw.count(declaration['new_command'].encode()), 1)
        for invalid in (raw + b'\n', raw.replace(b'--oracle-images', b'--other-images', 1)):
            with self.assertRaises(ValueError):
                source.workflow_predecessor(invalid)

    def test_independent_reference_uses_fixed_expected_json_not_native_output(self):
        selected = source.project((ROOT / source.ORIGINAL).read_bytes()).decode()
        for edit in source.declaration()['edits']:
            self.assertIn("'code': 'E_DRIVER'", edit['new'])
            self.assertIn("\"E_HIA_EFFECT: missing effects ['alloc']\"", edit['new'])
            self.assertNotIn('json.loads(result.stdout)', edit['new'])
            self.assertNotIn('json.loads(refused', edit['new'])
        self.assertIn("_reference_hia_main(\n                ['normalize'", selected)
        self.assertIn("expected = reference(broken, '-o', forbidden)", selected)

    def test_all_current_domain_inputs_are_in_source_and_archive_declarations(self):
        from tools.hia_selfhost_contract import SOURCE_FILES
        manifest = (ROOT / 'MANIFEST.in').read_text().splitlines()
        names = (*source.SUPPORT, 'docs/HIA_NOMINAL_CURRENT_RUNTIME.md')
        for name in names:
            with self.subTest(path=name):
                self.assertIn(name, SOURCE_FILES)
                self.assertIn('include ' + name, manifest)
        workflow = (ROOT / '.github/workflows/hia-bootstrap-discovery-native.yml').read_text()
        self.assertIn('tests.test_hia_nominal_current_runtime_sources', workflow)


if __name__ == '__main__':
    unittest.main()
