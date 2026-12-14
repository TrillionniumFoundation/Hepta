"""Current compiler relation retains complete source and execution owners."""
import ast
from copy import deepcopy
import importlib
import json
import os
from pathlib import Path
import tempfile
from types import FunctionType
import unittest
from unittest.mock import patch

from tools import hia_current_compiler_source_successor as current

ROOT = Path(__file__).resolve().parents[1]


def shape(node):
    return ast.dump(node, include_attributes=False)


class CurrentCompilerSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = (ROOT / current.SOURCE).read_bytes()
        cls.profile = current._profile(ROOT)

    def test_both_complete_source_endpoints_have_exact_four_byte_inverse(self):
        previous = current.source_predecessor(self.source)
        self.assertEqual(current.pin(previous), current.PREVIOUS_SOURCE)
        self.assertEqual([at for at, (old, new) in enumerate(zip(previous, self.source, strict=True))
                          if old != new], list(current.CALL_TARGET_OFFSETS))
        self.assertTrue(all(previous[at] == ord('7') and self.source[at] == ord('9')
                            for at in current.CALL_TARGET_OFFSETS))
        self.assertIs(current.checked_current_source(self.source), self.source)
        self.assertEqual(self.profile['git_source_endpoints']['previous']['sha256'],
                         current.PREVIOUS_SOURCE['sha256'])
        self.assertEqual(self.profile['git_source_endpoints']['current']['sha256'],
                         current.CURRENT_SOURCE['sha256'])

    def test_truncated_mutable_old_and_unreviewed_current_sources_are_rejected(self):
        changed = bytearray(self.source)
        changed[current.CALL_TARGET_OFFSETS[0]] = ord('8')
        for value in (bytearray(self.source), self.source[:-1], bytes(changed),
                      current.source_predecessor(self.source), self.source + b'\n'):
            with self.subTest(kind=type(value).__name__, length=len(value)):
                with self.assertRaises(ValueError):
                    current.checked_current_source(value)

    def test_selected_complete_profile_recovers_its_entire_original_ast(self):
        name = 'tools/hia_borrowed_u64_cold_profile.py'
        raw = (ROOT / name).read_bytes()
        original, selected = ast.parse(raw), current.selected_program(raw)
        before = ast.parse('require(pin(source) == COMPILER, "complete u64 compiler source differs")').body[0]
        after = ast.parse('_checked_current_compiler_source(source)').body[0]
        self.assertEqual(sum(shape(node) == shape(after) for node in ast.walk(selected)), 1)
        restored = deepcopy(selected)
        for parent in ast.walk(restored):
            for _, value in ast.iter_fields(parent):
                if isinstance(value, list):
                    value[:] = [deepcopy(before) if isinstance(node, ast.AST) and shape(node) == shape(after)
                                else node for node in value]
        self.assertEqual(shape(restored), shape(original))
        with self.assertRaises(ValueError):
            current.selected_program(raw + b'\n')

    def test_private_selection_does_not_change_original_reader_globals(self):
        original = current.borrowed.checked_sources
        compiler = deepcopy(current.borrowed.COMPILER)
        previous_metadata = current.borrowed.metadata_predecessor
        selected = current._selected_scope()
        self.assertIs(current.borrowed.checked_sources, original)
        self.assertIs(current.borrowed.metadata_predecessor, previous_metadata)
        self.assertEqual(current.borrowed.COMPILER, compiler)
        self.assertEqual(selected['COMPILER'], compiler)
        self.assertIs(selected['_checked_current_compiler_source'], current.checked_current_source)
        self.assertIs(selected['metadata_predecessor'], current.common.metadata_predecessor)
        self.assertIsNot(selected['checked_sources'].__globals__, vars(current.borrowed))
        self.assertEqual(len(current._original_readers()), 7)

    def test_changed_loaded_function_body_defaults_guard_or_import_is_rejected(self):
        module = current.borrowed
        raw = (ROOT / 'tools/hia_borrowed_u64_cold_profile.py').read_bytes()
        original = module.checked_sources
        replacement = FunctionType((lambda root: []).__code__, vars(module), 'checked_sources')
        cases = (
            patch.object(module, 'checked_sources', replacement),
            patch.object(original, '__defaults__', (ROOT.parent,)),
            patch.object(module, 'COMPILER', (module.COMPILER[0], '0' * 64)),
            patch.object(module, 'service', object()),
        )
        for changed in cases:
            with changed:
                with self.assertRaises(ValueError):
                    current._verify_module(module, raw)
        current._verify_module(module, raw)

    def test_all_declared_original_execution_objects_are_verified(self):
        self.assertEqual(len(self.profile['execution_inputs']), 67)
        self.assertEqual(len(self.profile['construction_source_paths']), 164)
        self.assertEqual(len(self.profile['fixed_inputs']), 64)
        self.assertEqual(len(self.profile['construction_plans']), 7)
        for name, expected in self.profile['execution_inputs'].items():
            raw = (ROOT / name).read_bytes()
            self.assertEqual(current.pin(raw), expected)
            current._verify_module(importlib.import_module(current._module_name(name)), raw)
        self.assertTrue(set(current.READER_PINS) <= set(self.profile['execution_inputs']))

    def test_current_native_component_generations_do_not_transfer_historical_pass(self):
        value = current.checked_generations(ROOT)
        self.assertEqual(value['generations'], [dict(label=label, **current.CURRENT_COMPILER)
                                               for label in ('B1', 'B2', 'B3')])
        self.assertIs(value['historical_qualification_reused'], False)
        self.assertIs(value['full_cold_qualification'], False)
        self.assertIs(value['whole_program_retirement'], False)
        self.assertTrue(all(value is False for key, value in self.profile['qualification'].items()
                            if key != 'source_relation_only'))

    def test_descriptor_capture_rejects_aliases_and_detects_same_byte_replacement(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as directory:
            path = Path(directory) / 'physical-input'
            path.write_bytes(b'complete unchanged source\n')
            before = current._read(path)
            path.unlink()
            path.write_bytes(before[0])
            self.assertEqual(current._read(path)[0], before[0])
            self.assertNotEqual(current._read(path), before)
            linked = Path(directory) / 'alias'
            linked.symlink_to(path)
            with self.assertRaises(ValueError):
                current._read(linked)
            linked.unlink()
            os.link(path, linked)
            with self.assertRaises(ValueError):
                current._read(path)

    def test_held_capture_rejects_rewritten_bytes_even_when_the_content_is_identical(self):
        capture = current.Capture(ROOT)
        self.assertEqual(len(capture.modules), 67)
        self.assertEqual(len(capture.rows), 239)
        capture.verify()
        record = capture.record()
        self.assertEqual(record['retained_readers'], 7)
        self.assertIs(record['physical_capture_rewritten'], False)
        self.assertIs(record['whole_cold_qualified'], False)
        with tempfile.TemporaryDirectory(dir=ROOT) as directory:
            path = Path(directory) / 'observed-input'
            path.write_bytes(b'observed source\n')
            name = path.relative_to(ROOT).as_posix()
            capture.rows[name] = current._read(path)
            path.write_bytes(b'observed source\n')
            with self.assertRaisesRegex(ValueError, 'current source capture changed'):
                capture.verify()


if __name__ == '__main__':
    unittest.main()
