"""Real full-output and refusal controls for the typed frontend author view."""
from copy import deepcopy
import ast
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from tools import author_hia_typed_native_distribution_frontend as current
from tools import construct_hia_native_distribution_frontend as custody
from tools import generate_hia_native_distribution_entry as entry
from tools import generate_hia_subprocess_wheel as wheel

ROOT = Path(__file__).resolve().parents[1]


class TypedNativeDistributionAuthoringTests(unittest.TestCase):
    def inputs(self):
        return {name: (ROOT / name).read_bytes() for name in entry.INPUT_PINS}

    def test_original_failure_and_complete_owner_git_predecessor_are_reproduced(self):
        with self.assertRaisesRegex(ValueError, 'distribution author input differs: ' + current.OWNER):
            entry.source(ROOT)
        raw = (ROOT / current.OWNER).read_bytes()
        prior = current.owner_predecessor(raw)
        expected = subprocess.check_output(['/usr/bin/git', '--no-replace-objects', '-C', str(ROOT),
            'show', '39dfeefbf30516bfaac0597d9caf7083c72af9aa^:' + current.OWNER], timeout=30)
        self.assertEqual(prior, expected)
        self.assertEqual(current.pin(prior), current.OWNER_BEFORE)
        self.assertEqual(entry._common_helpers(prior.decode()), entry._common_helpers(raw.decode()))

    def test_every_original_observer_statement_recovers_by_the_one_call_inverse(self):
        selected = current.authoring_program()
        target = ast.dump(ast.parse(current.SELECTED_CALL).body[0], include_attributes=False)
        count = 0
        class Restore(ast.NodeTransformer):
            def visit_Assign(self, node):
                nonlocal count
                if ast.dump(node, include_attributes=False) == target:
                    count += 1
                    return ast.parse(current.ORIGINAL_CALL).body[0]
                return self.generic_visit(node)
        restored = Restore().visit(deepcopy(selected))
        original = ast.Module(body=[node for node in ast.parse((ROOT / current.AUTHOR).read_bytes()).body
            if isinstance(node, ast.FunctionDef) and node.name == 'main'], type_ignores=[])
        self.assertEqual(count, 1)
        self.assertEqual(ast.dump(restored, include_attributes=False),
                         ast.dump(original, include_attributes=False))

    def test_original_entry_function_code_and_namespaces_are_unchanged(self):
        before = dict(vars(entry))
        selected = current.selected_entry(entry, self.inputs())
        self.assertIs(selected.__code__, entry.outputs.__code__)
        self.assertIs(selected.__globals__['source'].__code__, entry.source.__code__)
        self.assertIsNot(selected.__globals__, vars(entry))
        self.assertEqual(vars(entry), before)
        with self.assertRaisesRegex(ValueError, 'uncaptured input'):
            selected.__globals__['_read'](ROOT, 'tools/unregistered.py')
        with self.assertRaisesRegex(ValueError, 'uncaptured input'):
            selected.__globals__['_read'](ROOT.parent, current.OWNER)

    def test_actual_five_generated_sources_equal_all_current_committed_bytes(self):
        capture = custody.Capture()
        reads = []
        def read(name):
            reads.append(name)
            return capture.read(ROOT / name)
        generated, layout = current._typed_outputs(ROOT, read)
        generated.update(wheel.outputs())
        names = {custody.SOURCE_PREFIX + role + '.hepta' for role in custody.DIRECT_ROLES}
        self.assertEqual(set(generated), names)
        for name, raw in generated.items():
            with self.subTest(source=name):
                self.assertEqual(raw, read(name))
        self.assertTrue({current.SELF, current.AUTHOR, current.ENTRY, *entry.INPUT_PINS} <= set(reads))
        self.assertEqual(layout['sources'][current.OWNER], current.OWNER_AFTER[1])
        self.assertEqual(layout['retained_input_pins'], entry.INPUT_PINS)
        self.assertEqual(layout['binding_order'], list(entry.FRONTEND_INPUTS))
        self.assertFalse(layout['typed_owner_source_selection']['physical_capture_rows_rewritten'])
        self.assertFalse(layout['typed_owner_source_selection']['native_executed'])
        capture.verify()

    def test_complete_current_owner_and_every_other_original_pin_refuse_mutation(self):
        original = self.inputs()
        for name, raw in original.items():
            with self.subTest(path=name):
                changed = dict(original)
                changed[name] = raw + b'\n'
                with self.assertRaises(ValueError):
                    current.selected_entry(entry, changed)
        for offset in (0, 78336, 101319, 105431, len(original[current.OWNER]) - 1):
            raw = bytearray(original[current.OWNER])
            raw[offset] ^= 1
            with self.subTest(offset=offset), self.assertRaisesRegex(ValueError, 'complete current'):
                current.owner_predecessor(bytes(raw))
        with self.assertRaises(ValueError):
            current.selected_entry(entry, {**original, 'tools/unregistered.py': b'unknown'})

    def test_same_bytes_replacement_remains_visible_to_original_terminal_capture(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / 'owner.py'
            path.write_bytes((ROOT / current.OWNER).read_bytes())
            capture = custody.Capture()
            raw = capture.read(path)
            before = deepcopy(capture.rows)
            self.assertEqual(current.pin(current.owner_predecessor(raw)), current.OWNER_BEFORE)
            replacement = root / 'replacement'
            replacement.write_bytes(raw)
            os.replace(replacement, path)
            with self.assertRaisesRegex(ValueError, 'captured input changed'):
                capture.verify()
            self.assertEqual(capture.rows, before)

    def test_observer_stays_outside_package_and_native_read_domains(self):
        from tools.hia_selfhost_contract import SOURCE_FILES
        import json
        import ast as syntax
        authority = json.loads((ROOT / 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json').read_bytes())['paths']
        manifest = (ROOT / 'MANIFEST.in').read_text().splitlines()
        for name in (current.SELF, 'tests/test_hia_typed_native_distribution_authoring.py'):
            self.assertNotIn(name, SOURCE_FILES)
            self.assertNotIn(name, authority)
            self.assertNotIn('include ' + name, manifest)
        tree = syntax.parse((ROOT / current.SELF).read_bytes())
        imports = [node for node in tree.body if isinstance(node, syntax.ImportFrom)]
        self.assertFalse(any(node.module and node.module.startswith(('tools', 'hepta')) for node in imports))


if __name__ == '__main__':
    unittest.main()
