"""Counterexamples for the additive proof-caller source relation."""
import ast
from pathlib import Path
import unittest

from tools import hia_agent_proof_source_history as history

ROOT = Path(__file__).resolve().parents[1]


def methods(raw):
    lines = raw.splitlines(keepends=True)
    cls = next(node for node in ast.parse(raw).body
               if isinstance(node, ast.ClassDef) and node.name == "ProofContractTests")
    return {
        node.name: b"".join(lines[
            min([node.lineno] + [decorator.lineno for decorator in node.decorator_list]) - 1:
            node.end_lineno])
        for node in cls.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }


class ProofCallerSourceHistoryTests(unittest.TestCase):
    def test_complete_old_module_and_every_old_method_survive_both_added_cases(self):
        raw = (ROOT / history.CALLER).read_bytes()
        prior, review = history.predecessor(raw)
        self.assertEqual(history.pin(prior), history.PRIOR)
        self.assertEqual(history.pin(raw), history.CURRENT)
        old_methods, current_methods = methods(prior), methods(raw)
        self.assertEqual(set(current_methods) - set(old_methods), set(history.ADDED_METHODS))
        for name, source in old_methods.items():
            with self.subTest(method=name):
                self.assertEqual(source, current_methods[name])
        self.assertEqual(len([name for name in old_methods if name.startswith("test_")]), 22)
        self.assertEqual(len([name for name in current_methods if name.startswith("test_")]), 24)
        self.assertIn(b'["native_selection_sha256"] = "0" * 64',
                      current_methods[history.ADDED_METHODS[0]])
        self.assertIn(b'del changed["result"]["checks"][0]["checker"]["native_selection_sha256"]',
                      current_methods[history.ADDED_METHODS[1]])
        self.assertTrue(review["complete_inverse_and_forward_replay_verified"])
        self.assertFalse(review["physical_capture_rewritten"])
        self.assertFalse(review["current_product_execution_qualified"])

    def test_unknown_reverted_truncated_or_duplicate_source_is_rejected(self):
        raw = (ROOT / history.CALLER).read_bytes()
        prior, _ = history.predecessor(raw)
        variants = [prior, raw[:-1], raw + b"\n", raw + history.ADDITION]
        for offset in (0, history.INSERT_OFFSET, history.INSERT_OFFSET + 300, len(raw) - 1):
            changed = bytearray(raw)
            changed[offset] ^= 1
            variants.append(bytes(changed))
        for index, changed in enumerate(variants):
            with self.subTest(variant=index), self.assertRaises(ValueError):
                history.predecessor(changed)

    def test_scoped_comparison_metadata_restores_the_current_complete_proof_module(self):
        import importlib
        import sys
        from tests import hia_scoped_evaluation_cold_preparation as preparation
        module_name = 'tests.test_hia_agent_native_proof_contract'
        current = importlib.import_module(module_name)
        loader = unittest.defaultTestLoader
        self.assertEqual(loader.loadTestsFromModule(current).countTestCases(), 24)
        with preparation.historical_view(ROOT, 'scoped') as (stage, review):
            retained = importlib.import_module(module_name)
            self.assertIsNot(retained, current)
            self.assertEqual(Path(retained.__file__).resolve(), stage / history.CALLER)
            self.assertEqual(loader.loadTestsFromModule(retained).countTestCases(), 22)
            self.assertTrue(review['retained_proof_metadata_only'])
            self.assertFalse(review['native_product_execution_claimed'])
            self.assertEqual(history.pin((stage / history.CALLER).read_bytes()), history.PRIOR)
        self.assertIs(sys.modules[module_name], current)
        self.assertEqual(loader.loadTestsFromModule(current).countTestCases(), 24)
        self.assertEqual(history.pin(Path(current.__file__).read_bytes()), history.CURRENT)
        with self.assertRaises(ValueError):
            with preparation.historical_view(ROOT, 'scoped') as (stage, _):
                path = stage / history.CALLER
                path.write_bytes(path.read_bytes() + b'\n')
        self.assertIs(sys.modules[module_name], current)
        self.assertEqual(loader.loadTestsFromModule(current).countTestCases(), 24)

    def test_nonbytes_and_changed_reader_are_rejected(self):
        raw = (ROOT / history.CALLER).read_bytes()
        for wrong in (raw.decode(), bytearray(raw), None):
            with self.subTest(value=type(wrong).__name__), self.assertRaises(ValueError):
                history.predecessor(wrong)
        helper = (ROOT / history.SELF).read_bytes()
        history.verify_executed_source(helper)
        for wrong in (helper[:-1], helper + b"\n", bytearray(helper)):
            with self.assertRaises(ValueError):
                history.verify_executed_source(wrong)


if __name__ == "__main__":
    unittest.main()
