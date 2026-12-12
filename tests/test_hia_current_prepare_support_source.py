"""Complete native support successors retain the original frozen comparison."""
import ast
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from types import FunctionType
import unittest
from unittest.mock import patch

from tools import hia_current_prepare_source_generation as generation
from tools import hia_current_prepare_support_source as support

ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return (ROOT / name).read_bytes()


class CurrentPrepareSupportSourceTests(unittest.TestCase):
    def test_whole_native_support_forward_and_inverse_preserve_all_other_bytes(self):
        current = read(support.SUPPORT)
        self.assertEqual(support._identity(current), support.CURRENT_PIN)
        previous = support.transform(current, inverse=True)
        self.assertEqual(support._identity(previous), support.PREVIOUS_PIN)
        self.assertEqual(support.transform(previous), current)
        old = generation.products.json.loads(previous)
        new = generation.products.json.loads(current)
        for name, before, after in support.TRANSITIONS:
            self.assertEqual(old["source_identity"]["files"][name], before)
            self.assertEqual(new["source_identity"]["files"][name], after)
            new["source_identity"]["files"][name] = before
        self.assertEqual(old, new)

    def test_every_changed_identity_is_bound_to_actual_complete_source(self):
        current = read(support.SUPPORT)
        captured = {}

        def capture(name):
            raw = read(name)
            captured[name] = raw
            return raw

        previous, report = support.predecessor(current, capture)
        self.assertEqual(support.transform(previous), current)
        self.assertEqual(set(captured), {name for name, _, _ in support.TRANSITIONS})
        self.assertEqual(report["complete_source_identity_edges"], 31)
        for name, _, expected in support.TRANSITIONS:
            self.assertEqual(sha256(captured[name]).hexdigest(), expected)
            self.assertEqual(report["sources"][name]["actual_current"], support.pin(captured[name]))
        self.assertFalse(report["native_execution_qualification_transferred"])
        self.assertFalse(report["source_identity_is_execution_qualification"])

    def test_unknown_support_or_any_changed_source_is_rejected(self):
        current = read(support.SUPPORT)
        with self.assertRaisesRegex(ValueError, "complete current support source differs"):
            support.predecessor(current + b"\n", read)
        with self.assertRaisesRegex(ValueError, "complete support source endpoint differs"):
            support.transform(current[:-1], inverse=True)
        for name, _, _ in support.TRANSITIONS:
            with self.subTest(name=name):
                with self.assertRaisesRegex(ValueError, "complete support successor source differs"):
                    support.predecessor(current, lambda path: read(path) + b"\n"
                                        if path == name else read(path))

    def test_original_reader_still_refuses_new_support_and_accepts_named_predecessor(self):
        with self.assertRaisesRegex(ValueError, "complete current producer input differs"):
            generation.capture_frozen_source_generation(read, {})
        previous = support.transform(read(support.SUPPORT), inverse=True)
        report = {}
        generation.capture_frozen_source_generation(
            lambda name: previous if name == support.SUPPORT else read(name), report)
        retained = report["source_generation"]
        self.assertEqual(retained["actual_current_inputs"]["native_qualification_inputs"][support.SUPPORT],
                         support.pin(previous))
        self.assertFalse(retained["historical_records_requalified"])

    def test_current_capture_and_old_comparison_remain_distinct(self):
        report = {}
        generation.capture_source_generation(read, report)
        current = report["source_generation"]
        old = current["retained_frozen_source_comparison"]
        self.assertFalse(old["actual_current_capture"])
        self.assertFalse(old["current_physical_execution_qualification"])
        self.assertEqual(current["actual_current_inputs"]["native_qualification_inputs"][support.SUPPORT],
                         support.pin(read(support.SUPPORT)))
        self.assertEqual(old["record"]["actual_current_inputs"]["native_qualification_inputs"][support.SUPPORT],
                         dict(zip(("bytes", "sha256"), support.PREVIOUS_PIN)))
        self.assertFalse(current["historical_records_requalified"])
        self.assertFalse(current["nominal_native_qualification_transferred"])
        self.assertFalse(current["historical_source_substitutions"])
        self.assertEqual(current["reference_comparisons"]["original_construction"]
                         ["complete_reference_captures"], 158)
        self.assertEqual(current["reference_comparisons"]["previous_physical_replay"]
                         ["complete_reference_captures"], 162)

    def test_original_whole_reader_ast_cannot_drop_a_freeze_check(self):
        support.checked_frozen_reader(generation.capture_frozen_source_generation, read)
        program = ast.parse(read(generation.SELF))
        node = next(node for node in program.body if isinstance(node, ast.FunctionDef)
                    and node.name == "capture_frozen_source_generation")
        altered = deepcopy(node)
        altered.body.pop(1)
        module = compile(ast.Module(body=[altered], type_ignores=[]), generation.__file__, "exec")
        code = next(code for code in module.co_consts if hasattr(code, "co_name"))
        changed = FunctionType(code, vars(generation), "capture_frozen_source_generation")
        with patch.object(generation, "capture_frozen_source_generation", changed):
            with self.assertRaisesRegex(ValueError, "executing frozen source reader code differs"):
                support.checked_frozen_reader(changed, read)


if __name__ == "__main__":
    unittest.main()
