"""Actual current source and the complete retained eleven-method domain."""
from pathlib import Path
import os
import tempfile
import unittest

from tools import hia_current_compiler_binding_history as history
from tools import qualify_hia_constructor_source_compiler_binding as gate
from tools.export_hia_native_cold_bootstrap import Capture

ROOT = Path(__file__).resolve().parents[1]


class ConstructorSourceCompilerBindingTests(unittest.TestCase):
    def test_complete_reader_and_rank_history_preserve_both_declared_domains(self):
        captured = Capture()
        def read(name):
            return captured.read(ROOT / name)
        previous, selected = history.historical_inputs(read)
        self.assertEqual(len(previous), 8 if selected["current_constructor_selected"] else 0)
        actual = read(history.READER)
        retained = history.prior_reader(actual)
        self.assertEqual(history.pin(retained), history.READER_RELATION["before"])
        original = gate.current.reader_predecessor(history.READER, retained)
        self.assertEqual(gate.current.original_bytes(history.READER, original), original)
        self.assertEqual(gate.current.current_source_bytes(history.READER, actual), actual)
        captured.verify()

    def test_actual_current_gate_and_all_original_current_methods(self):
        destination = os.environ.get("HEPTA_HIA_CONSTRUCTOR_COMPILER_BINDING_EVIDENCE")
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(destination).absolute() if destination else Path(temporary) / "scope"
            report = gate.qualify(ROOT, output)
            self.assertTrue(report["passed"])
            self.assertTrue(report["actual_current"]["passed"])
            self.assertEqual(report["actual_current"]["historical"]["tests_run"], 11)
            self.assertEqual(report["original_current"]["tests_run"], 11)
            self.assertEqual(report["original_current"]["loaded_test_ids"], list(gate.ORIGINAL_IDS))
            self.assertTrue(report["complete_current_replay_after_original_controls"])
            self.assertFalse(report["original_current"]["current_source_qualification"])
            for name in ("native_execution_claimed", "whole_cold_qualified",
                         "whole_native_delivery_qualified", "historical_qualification_reused"):
                self.assertFalse(report[name])


if __name__ == "__main__":
    unittest.main()
