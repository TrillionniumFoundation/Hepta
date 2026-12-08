"""Run all five original Core source controls at the explicit current matrix."""
from __future__ import annotations
import ast
from contextlib import contextmanager
import json
from pathlib import Path
import tempfile
import unittest

from tools import hia_core_source_domain_history as history

ROOT = Path(__file__).resolve().parents[1]
_HELD = history.CoreSourceHistory(ROOT)
_SCOPE = _HELD.test_scope()
CoreSourceDomainTests = _SCOPE.CoreSourceDomainTests
unittest.addModuleCleanup(_HELD.verify)


class CoreCurrentMatrixHistoryTests(unittest.TestCase):
    def capture_all(self, held):
        result = {}
        for domain, declarations in held.gate.CORE_SOURCE_METHODS.items():
            sources = {row['path']: (held.root / row['path']).read_bytes()
                       for row in declarations.values()}
            result[domain] = held.verify_domain(domain, sources)
        return result

    @contextmanager
    def physical_copy(self):
        self.capture_all(_HELD)
        with tempfile.TemporaryDirectory(prefix='hia-core-matrix-source-') as directory:
            root = Path(directory)
            for name, (raw, mode) in _HELD.rows.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)
                path.chmod(mode)
            yield root

    def test_all_original_domains_keep_complete_methods_and_the_existing_three_file_relation(self):
        reviews = self.capture_all(_HELD)
        self.assertEqual(sum(len(row['method_ids']) for row in reviews.values()), 23)
        relations = [row['complete_existing_matrix_relation'] for row in reviews.values()
                     if row['complete_existing_matrix_relation'] is not None]
        self.assertEqual(len(relations), 1)
        relation = relations[0]
        self.assertTrue(relation['complete_inverse_and_forward_replay_verified'])
        self.assertFalse(relation['physical_capture_rewritten'])
        self.assertEqual(len(relation['complete_physical_sources']), 3)
        self.assertEqual(len(relation['complete_original_sources']), 3)
        self.assertEqual(relation['authority'], {'path': history.FIXTURE, **history.FIXED[history.FIXTURE]})
        caller = reviews['core-caller-inventory']
        name = 'tests/test_hia_service_bootstrap_journal_preparation.py'
        self.assertEqual(caller['current_physical_module_pins'][name],
            {'bytes': 18965, 'sha256': '44d7a0f6de9b7e8fffca008258d88dbc744e3342fb53adf9d9f777ce9849705b'})
        self.assertEqual(caller['module_pins'][name],
            {'bytes': 18934, 'sha256': '5859a18ae259dfdc015273a3282e0982f95f3b4cc70900de55d83c28b3af57e2'})
        evidence = __import__('os').environ.get('HEPTA_HIA_CORE_SOURCE_HISTORY_EVIDENCE')
        if evidence:
            path = Path(evidence).absolute()
            self.assertFalse(path.is_relative_to(ROOT))
            path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            with path.open('x') as stream:
                stream.write(json.dumps(_HELD.report(), sort_keys=True, indent=2) + '\n')

    def test_every_complete_input_rejects_changed_bytes_and_missing_sources(self):
        with self.physical_copy() as root:
            for name, (raw, mode) in tuple(_HELD.rows.items()):
                path = root / name
                for mutation in ('changed', 'missing'):
                    with self.subTest(path=name, mutation=mutation):
                        if mutation == 'changed':
                            path.write_bytes(raw + b'\n')
                        else:
                            path.unlink()
                        try:
                            with self.assertRaises((ValueError, OSError)):
                                self.capture_all(history.CoreSourceHistory(root))
                        finally:
                            path.write_bytes(raw)
                            path.chmod(mode)

    def test_current_physical_inputs_reject_old_bytes_and_final_mode_or_callback_drift(self):
        with self.physical_copy() as root:
            held = history.CoreSourceHistory(root)
            self.capture_all(held)
            name = 'tests/test_hia_service_bootstrap_journal_preparation.py'
            path = root / name
            raw, mode = history.read(path)
            domain = 'core-caller-inventory'
            declarations = held.gate.CORE_SOURCE_METHODS[domain]
            sources = {row['path']: (root / row['path']).read_bytes()
                       for row in declarations.values()}
            old, _ = held.matrix.matrix_source_predecessors(root, sources)
            for replacement in (old[name], raw + b'\n', bytearray(raw), None):
                with self.subTest(kind=type(replacement).__name__), self.assertRaises(ValueError):
                    held.verify_domain(domain, dict(sources, **{name: replacement}))
            path.chmod(mode ^ 0o100)
            try:
                with self.assertRaises(ValueError):
                    held.verify()
            finally:
                path.chmod(mode)
            held.verify()
            armed = [False]
            trigger = [None]
            def take(selected):
                value = selected.read_bytes()
                if armed[0] and selected == trigger[0]:
                    path.write_bytes(raw + b'late callback drift')
                return value
            held = history.CoreSourceHistory(root, take=take)
            self.capture_all(held)
            trigger[0] = root / next(reversed(held.rows))
            self.assertNotEqual(trigger[0], path)
            armed[0] = True
            try:
                with self.assertRaises(ValueError):
                    held.verify()
            finally:
                armed[0] = False
                path.write_bytes(raw)
            held.verify()

    def test_the_entire_original_test_ast_and_all_five_method_ids_remain_exact(self):
        original = ast.parse((ROOT / history.TEST).read_bytes())
        original_class, = (node for node in original.body if isinstance(node, ast.ClassDef))
        names = sorted(node.name for node in original_class.body
                       if isinstance(node, ast.FunctionDef) and node.name.startswith('test_'))
        self.assertEqual(len(names), 5)
        self.assertEqual(unittest.defaultTestLoader.getTestCaseNames(CoreSourceDomainTests), names)
        self.assertEqual(CoreSourceDomainTests.__module__, 'tests.test_hia_core_source_domains')
        self.assertTrue(_HELD.ast_relation['complete_original_ast_inverse_identical'])
        self.assertEqual(_HELD.ast_relation['selected_imports'], 1)
        self.assertEqual(_HELD.ast_relation['original_methods_changed'], 0)
        self.assertEqual(history.pin((ROOT / history.TEST).read_bytes()), history.FIXED[history.TEST])
        self.assertEqual(history.pin((ROOT / history.QUALIFIER).read_bytes()), history.FIXED[history.QUALIFIER])


if __name__ == '__main__':
    unittest.main()
