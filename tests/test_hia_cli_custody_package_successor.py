"""Actual current CLI import, complete source replay and custody refusals."""
import ast
from copy import deepcopy
from pathlib import Path
import unittest
from tests import hia_current_caller_input_profile as caller
from tools import hia_cli_assembly_source_history as assembly
from tools import hia_cli_custody_package_successor as current

ROOT = Path(__file__).resolve().parents[1]


class CliCustodyPackageSuccessorTests(unittest.TestCase):
    @staticmethod
    def read(name):
        return (ROOT / name).read_bytes()

    def test_current_native_bridge_uses_actual_caller_and_preserves_physical_capture(self):
        raw = self.read(assembly.NATIVE_SOURCE)
        prior, capture = assembly.native_bridge_predecessor(ROOT, raw)
        self.assertEqual(assembly.pin(self.read(current.CALLER)), assembly.NATIVE_CAPTURE_PIN)
        self.assertEqual(capture.read(current.CALLER), caller._EXECUTED_SOURCE)
        self.assertEqual(assembly.pin(prior), assembly.NATIVE_PREDECESSOR)
        capture.verify()

    def test_only_package_selection_and_assembly_pin_change_executable_statements(self):
        selected = current.profile(self.read)
        retained = current.retained_apple_reader(self.read, selected=selected)
        for name, binding in ((current.CALLER, 'audit_successor'), (current.ASSEMBLY, 'NATIVE_CAPTURE_PIN')):
            old, new = ast.parse(retained(name)), ast.parse(self.read(name))
            def normalize(tree):
                for node in ast.walk(tree):
                    if binding == 'audit_successor' and isinstance(node, ast.ImportFrom):
                        for alias in node.names:
                            if alias.asname == binding:
                                alias.name = 'package_reader'
                    if binding == 'NATIVE_CAPTURE_PIN' and isinstance(node, ast.Assign):
                        if any(isinstance(target, ast.Name) and target.id == binding for target in node.targets):
                            node.value = ast.Constant(value='complete_caller_pin')
                return ast.dump(tree, include_attributes=False)
            self.assertEqual(normalize(old), normalize(new), name)

    def test_complete_predecessor_replays_without_rewriting_captured_source(self):
        capture = caller.Capture(ROOT)
        selected = current.profile(capture.read)
        retained = current.retained_apple_reader(capture.read, selected=selected)
        rows = dict(capture.rows)
        self.assertEqual(current.pin(current.canonical(current.previous.profile(retained))),
                         current.IMMUTABLE_APPLE[current.previous.PROFILE])
        for name, expected in current.PREVIOUS_INPUTS.items():
            self.assertEqual(current.pin(retained(name)), expected)
            self.assertEqual(capture.rows[name], rows[name])
            self.assertEqual(capture.read(name), self.read(name))
        capture.verify()

    def test_current_caller_registers_the_repair_and_preserves_native_scope(self):
        selected = caller.profile(current_package=True)
        self.assertEqual(selected['additional_sdist_support'][-4:], list(current.ADDITIONAL_SUPPORT))
        self.assertEqual(selected['current_manifest'], current.pin(self.read(current.MANIFEST)))
        self.assertIn('apple_optional_source_package_successor', selected)
        self.assertFalse(selected['cli_custody_package_successor']['physical_capture_rewritten'])
        for name, expected in current.DEFAULT_INPUTS.items():
            self.assertEqual(current.pin(self.read(name)), expected)

    def test_every_relation_and_new_support_refuses_changed_actual_source(self):
        for changed in (*current.PREVIOUS_INPUTS, current.SELF, current.PROFILE, current.TEST, current.AUTHOR):
            for late in (False, True):
                counts = {}
                def read(name):
                    raw = self.read(name)
                    counts[name] = counts.get(name, 0) + 1
                    return raw + b'\n' if name == changed and (not late or counts[name] > 1) else raw
                with self.subTest(path=changed, late=late), self.assertRaises(ValueError):
                    current.profile(read)

    def test_frozen_apple_inputs_and_native_contract_cannot_be_replaced(self):
        for changed in {**current.IMMUTABLE_APPLE, **current.DEFAULT_INPUTS}:
            def read(name):
                raw = self.read(name)
                return raw[:-1] if name == changed else raw
            with self.subTest(path=changed), self.assertRaises(ValueError):
                current.profile(read)

    def test_selected_relation_or_qualification_flag_cannot_be_rewritten(self):
        selected = current.profile(self.read)
        for key in ('native_execution_claimed', 'whole_native_delivery_qualified'):
            modified = deepcopy(selected)
            modified[key] = True
            with self.assertRaises(ValueError):
                current.retained_apple_reader(self.read, selected=modified)
        modified = deepcopy(selected)
        modified['source_relations'][current.ASSEMBLY]['before']['sha256'] = '0' * 64
        with self.assertRaises(ValueError):
            current.retained_apple_reader(self.read, selected=modified)


if __name__ == '__main__':
    unittest.main()
