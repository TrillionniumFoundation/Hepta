"""Current producer epoch controls, separate from retained host qualification."""
import ast
from pathlib import Path
import tempfile
import time
from types import FunctionType
import unittest

from tools import hia_current_prepare_source_generation as generation
from tools import verify_hia_current_prepare_source_generation as observer

ROOT = Path(__file__).resolve().parents[1]


class CurrentPrepareSourceGenerationTests(unittest.TestCase):
    def test_six_complete_native_inverses_do_not_requalify_old_host_inputs(self):
        old, reference = generation.source_predecessors()
        self.assertEqual(set(old), set(generation.NATIVE_PATHS))
        self.assertEqual(len(old), 6)
        self.assertEqual(len(reference["native_calls"]), 156)
        with self.assertRaisesRegex(ValueError, "complete construction input differs"):
            generation.products.predecessors()
        with self.assertRaisesRegex(ValueError, "complete construction input differs"):
            generation.retained_physical.checked_record()

    def test_every_frozen_current_producer_and_old_capture_domain_is_read(self):
        captured = {}

        def read(name):
            raw = (ROOT / name).read_bytes()
            if name in captured:
                self.assertEqual(captured[name], raw)
            captured[name] = raw
            return raw

        report = {}
        generation.capture_source_generation(read, report)
        selected = report["source_generation"]
        for field, count in (("production_files", 18), ("native_qualification_inputs", 57),
                             ("source_control_files", 4)):
            self.assertEqual(len(selected["actual_current_inputs"][field]), count)
            for name, identity in selected["actual_current_inputs"][field].items():
                self.assertEqual(generation.pin(captured[name]), identity)
        references = selected["reference_comparisons"]
        self.assertEqual(references["original_construction"]["complete_reference_captures"], 158)
        self.assertEqual(references["previous_physical_replay"]["complete_reference_captures"], 162)
        for row in references.values():
            self.assertIn("hepta/hia_program.py", row["actual_differences"])
            self.assertIn(generation.CONTRACT, row["actual_differences"])
            self.assertFalse(row["historical_host_qualification_transferred"])
        self.assertFalse(selected["historical_records_requalified"])
        self.assertFalse(selected["nominal_native_qualification_transferred"])
        self.assertFalse(selected["nominal_source_controls_reexecuted"])
        self.assertFalse(report["historical_reference_role"]["current_host_input_qualification"])

    def test_changed_frozen_nominal_source_or_contract_fails_before_execution(self):
        for name in ("hepta/hia_program.py", generation.CONTRACT):
            with self.subTest(name=name):
                altered = (ROOT / name).read_bytes() + b"\n"
                with self.assertRaisesRegex(ValueError, "complete current"):
                    generation.capture_source_generation(
                        lambda path: altered if path == name else (ROOT / path).read_bytes(), {})

    def test_complete_observer_inverse_and_every_graph_method_are_preserved(self):
        raw = (ROOT / observer.RETAINED).read_bytes()
        program = observer.selected_program(raw)
        self.assertIsInstance(program, ast.Module)
        before = dict(vars(observer.retained))
        run = observer.selected_run()
        self.assertIsInstance(run, FunctionType)
        self.assertEqual(before, vars(observer.retained))
        with tempfile.TemporaryDirectory() as directory:
            view = observer.retained.constructor.observer_view(ROOT, Path(directory), time.monotonic(), {})
        from tools import build_hia_current_generation_depots as engine
        from hepta import hia_loaded_source as loaded
        for class_name in ("Graph", "Registry"):
            for name, value in vars(getattr(engine, class_name)).items():
                if type(value) is FunctionType and (class_name, name) != ("Graph", "__init__"):
                    self.assertEqual(loaded._code_shape(value.__code__),
                                     loaded._code_shape(vars(view[class_name])[name].__code__))
        self.assertEqual((ROOT / observer.RETAINED).read_bytes(), raw)

    def test_removing_any_retained_full_graph_guard_is_rejected(self):
        raw = (ROOT / observer.RETAINED).read_bytes()
        self.assertEqual(raw.count(b"and not graph.changes"), 1)
        altered = raw.replace(b"and not graph.changes", b"and True", 1)
        with self.assertRaisesRegex(ValueError, "complete retained physical observer differs"):
            observer.selected_program(altered)


if __name__ == "__main__":
    unittest.main()
