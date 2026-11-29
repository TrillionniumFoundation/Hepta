"""Whole-file and refusal checks for the explicit bounded-read history view."""
import ast
from hashlib import sha256
from pathlib import Path
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from tools.hia_bounded_read_source_history import prior_take

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests/fixtures/hia_legacy_byte_components_ff636"

class BoundedReadHistoryTests(unittest.TestCase):
    def test_both_complete_original_files_are_exact(self):
        for name in ("tests/test_hia_program_tools.py", "tools/hia_core_reference.py"):
            with self.subTest(path=name):
                actual = (ROOT / name).read_bytes()
                original = (FIXTURES / (name + ".txt")).read_bytes()
                self.assertEqual(prior_take(name, actual), original)
                self.assertEqual((ROOT / name).read_bytes(), actual)

    def test_late_added_or_changed_current_bytes_are_refused(self):
        for name in ("tests/test_hia_program_tools.py", "tools/hia_core_reference.py"):
            actual = (ROOT / name).read_bytes()
            for changed in (actual + b"\n", actual.replace(b"import", b"Import", 1)):
                with self.subTest(path=name, sha256=sha256(changed).hexdigest()):
                    with self.assertRaises(ValueError):
                        prior_take(name, changed)

    def test_three_complete_native_owner_views_and_late_bytes(self):
        for name in ("hepta/hia_program_tools.py", "hepta/hia_bounded_read_native.py",
                     "tools/generate_hia_bounded_read.py"):
            actual = (ROOT / name).read_bytes()
            with self.subTest(path=name):
                self.assertEqual(prior_take(name, actual), (FIXTURES / (name + ".txt")).read_bytes())
                self.assertEqual((ROOT / name).read_bytes(), actual)
                for changed in (actual + b"\n", actual[:-1]):
                    with self.assertRaises(ValueError):
                        prior_take(name, changed)

    def test_inspect_successor_keeps_both_complete_physical_generations(self):
        name = "hepta/hia_program_tools.py"
        actual = (ROOT / name).read_bytes()
        handoff = (
            b"    from .hia_cli_inspect_native import selected_inspect\n"
            b"    selected = selected_inspect(verified)\n"
            b"    if selected is not None:\n"
            b"        return selected\n"
        )
        self.assertEqual(actual.count(handoff), 1)
        predecessor = actual.replace(handoff, b"", 1)
        self.assertEqual(sha256(predecessor).hexdigest(),
                         "fa0d5f4dd465858c910f93afed7d309ae8a376b12904f714321860ebc91ae0ac")
        original = (FIXTURES / (name + ".txt")).read_bytes()
        self.assertEqual(prior_take(name, predecessor), original)
        self.assertEqual(prior_take(name, actual), original)
        self.assertEqual((ROOT / name).read_bytes(), actual)

    def test_inspect_successor_rejects_changed_handoff_and_unrelated_policy(self):
        name = "hepta/hia_program_tools.py"
        actual = (ROOT / name).read_bytes()
        mutations = (
            actual.replace(b"selected_inspect(verified)", b"selected_inspect(document)", 1),
            actual.replace(b"if selected is not None:", b"if selected:", 1),
            actual.replace(b"verified = verify_program(document)",
                           b"verified = document", 1),
            actual.replace(b"def read_bounded(", b"def changed_read_bounded(", 1),
            actual.replace(b"    selected = selected_inspect(verified)\n",
                           b"    selected = selected_inspect(verified)\n" * 2, 1),
        )
        for changed in mutations:
            with self.subTest(sha256=sha256(changed).hexdigest()):
                self.assertNotEqual(changed, actual)
                with self.assertRaises(ValueError):
                    prior_take(name, changed)

    def test_inspect_successor_verifies_before_selection_and_preserves_errors(self):
        from hepta import hia_program_tools as public
        from hepta import hia_program
        from hepta import hia_cli_inspect_native
        document, verified, selected = object(), object(), {}
        events = []
        def verify(value):
            self.assertIs(value, document)
            events.append("verify")
            return verified
        def select(value):
            self.assertIs(value, verified)
            events.append("select")
            return selected
        with patch.object(hia_program, "verify_program", side_effect=verify):
            with patch.object(hia_cli_inspect_native, "selected_inspect", side_effect=select):
                self.assertIs(public.inspect_program(document), selected)
        self.assertEqual(events, ["verify", "select"])
        rejected = ValueError("original verification refusal")
        with patch.object(hia_program, "verify_program", side_effect=rejected):
            with patch.object(hia_cli_inspect_native, "selected_inspect") as choose:
                with self.assertRaises(ValueError) as seen:
                    public.inspect_program(document)
                self.assertIs(seen.exception, rejected)
                choose.assert_not_called()
        refused = ValueError("selected native owner refusal")
        with patch.object(hia_program, "verify_program", return_value=verified):
            with patch.object(hia_cli_inspect_native, "selected_inspect", side_effect=refused):
                with self.assertRaises(ValueError) as seen:
                    public.inspect_program(document)
                self.assertIs(seen.exception, refused)

    def test_inspect_successor_unselected_result_matches_complete_retained_method(self):
        from hepta import hia_program_tools as public
        from hepta import hia_program
        from hepta import hia_cli_inspect_native
        original = (FIXTURES / "hepta/hia_program_tools.py.txt").read_bytes()
        method = next(n for n in ast.parse(original).body
                      if isinstance(n, ast.FunctionDef) and n.name == "inspect_program")
        namespace = {"__package__": "hepta", "function_signature": public.function_signature}
        exec(compile(ast.Module(body=[method], type_ignores=[]),
                     "retained-bounded-read-inspect-method", "exec"), namespace)
        document = object()
        for schema in ("hepta.hia.program.v8", "hepta.hia.program.v9"):
            data = {"schema": schema, "module": "historical-inspect", "functions": []}
            verified = SimpleNamespace(
                sha256="a" * 64, input_sha256="b" * 64,
                normalization_report={"control": "preserved"},
                as_dict=lambda: data,
            )
            with self.subTest(schema=schema):
                with patch.object(hia_program, "verify_program", return_value=verified) as verify:
                    with patch.object(hia_cli_inspect_native, "selected_inspect", return_value=None) as choose:
                        self.assertEqual(public.inspect_program(document),
                                         namespace["inspect_program"](document))
                        self.assertEqual(verify.call_count, 2)
                        choose.assert_called_once_with(verified)

    def test_undeclared_sources_and_mutable_inputs_are_refused(self):
        name = "tests/test_hia_program_tools.py"
        actual = (ROOT / name).read_bytes()
        with self.assertRaises(ValueError):
            prior_take("hepta/hia_program_tools.py", actual)
        with self.assertRaises(TypeError):
            prior_take(name, bytearray(actual))

if __name__ == "__main__":
    unittest.main()
