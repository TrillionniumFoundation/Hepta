"""Fail-closed controls for the separately scoped symbolic observer."""
from pathlib import Path
import importlib.util
import os
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "wide_move_proof", ROOT / "tools/qualify_hia_aarch64_wide_move_proof.py")
Q = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(Q)
SELECTOR = ROOT / "tools/hia_selfhost_aarch64_compact_codegen.py"


class ObserverAdmission(unittest.TestCase):
    def test_actual_fifo_is_rejected_without_a_writer(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fifo"
            os.mkfifo(path, 0o600)
            with self.assertRaises(ValueError):
                Q.read_snapshot(path)

    def test_symlink_and_hardlink_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "source"
            path.write_bytes(b"source")
            linked = Path(directory) / "linked"
            linked.symlink_to(path)
            with self.assertRaises(OSError):
                Q.read_snapshot(linked)
            linked.unlink()
            os.link(path, linked)
            with self.assertRaises(ValueError):
                Q.read_snapshot(path)

    def test_large_sparse_file_is_rejected_before_read(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sparse"
            with path.open("wb") as stream:
                stream.truncate(256 << 20)
            with mock.patch.object(Q.os, "read", side_effect=AssertionError("must not read")):
                with self.assertRaises(ValueError):
                    Q.read_snapshot(path)

    def test_actual_in_place_input_mutation_is_detected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "source"
            path.write_bytes(b"a" * 70000)
            original_read = Q.os.read
            changed = False
            def mutate_after_first_read(fd, size):
                nonlocal changed
                result = original_read(fd, size)
                if result and not changed:
                    changed = True
                    with path.open("r+b") as stream:
                        stream.seek(69999)
                        stream.write(b"b")
                return result
            with mock.patch.object(Q.os, "read", side_effect=mutate_after_first_read):
                with self.assertRaises(ValueError):
                    Q.read_snapshot(path)
            self.assertTrue(changed)

    def test_complete_source_ast_pin_rejects_changed_encoding(self):
        raw, _ = Q.read_snapshot(SELECTOR)
        node, digest = Q.selector_ast(raw)
        self.assertEqual(digest, Q.EXPECTED_AST)
        with self.assertRaises(ValueError):
            Q.selector_ast(raw.replace(b"2457862144", b"3531603968", 1))

    def test_new_python_empty_field_default_does_not_change_the_ast_pin(self):
        raw, _ = Q.read_snapshot(SELECTOR)
        original_dump = Q.ast.dump
        def newer_dump(node, *, include_attributes=False, show_empty=False):
            if not show_empty:
                return "empty AST fields were omitted"
            options = {"show_empty": True} if "show_empty" in Q.inspect.signature(original_dump).parameters else {}
            return original_dump(node, include_attributes=include_attributes, **options)
        with mock.patch.object(Q.ast, "dump", newer_dump):
            _, digest = Q.selector_ast(raw)
        self.assertEqual(digest, Q.EXPECTED_AST)

    def test_all_three_solver_refutations_are_concrete_wrong_values(self):
        raw, _ = Q.read_snapshot(SELECTOR)
        node, _ = Q.selector_ast(raw)
        controls = [
            ("wrong-movn", 2457862144, 3531603968, (0, 65535, 65535, 65535)),
            ("wrong-movk", 4068474880, 3531603968, ("other", "other", 0, 0)),
            ("wrong-shift", 21, 20, (0, 0, "other", 0)),
        ]
        with tempfile.TemporaryDirectory() as directory:
            for name, before, after, classes in controls:
                with self.subTest(name=name):
                    row = Q.check_case(Q.replace_literal(node, before, after), classes,
                                       Path(directory), name, expected=Q.z3.sat)
                    witness = row["counterexample"]
                    self.assertLess(witness["rd"], 31)
                    self.assertNotEqual(witness["concrete_actual_destination"],
                                        witness["concrete_expected_destination"])
                    self.assertTrue(witness["wrong_value_confirmed_by_integer_decoder"])


if __name__ == "__main__":
    unittest.main()
