"""Exact current authority, retained native preparation and physical custody."""
from __future__ import annotations

import ast
from contextlib import ExitStack
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from tools import hia_current_native_source_profile as current
from tools import hia_current_native_prepare as prepare

ROOT = Path(__file__).resolve().parents[1]


class CurrentNativeSourceProfileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = current.compose_authority((ROOT / current.AUTHORITY).read_bytes())
        cls.previous = current.inverse_authority(cls.raw)

    def test_complete_1912_authority_has_exact_1911_inverse(self):
        self.assertEqual(current.pin(self.raw), current.AUTHORITY_PIN)
        self.assertEqual(current.pin(self.previous), current.PRIOR_AUTHORITY_PIN)
        self.assertEqual(current.compose_authority(self.previous), self.raw)
        self.assertEqual(current.compose_authority(self.raw), self.raw)
        paths = json.loads(self.raw)["paths"]
        previous = json.loads(self.previous)["paths"]
        self.assertEqual(len(paths), 1912)
        self.assertEqual(paths, sorted([*previous, current.ADAPTER]))
        self.assertEqual(current.service.compose_authority(self.previous), self.previous)
        with self.assertRaises(ValueError):
            current.service.compose_authority(self.raw)

    def test_physical_authority_is_the_explicit_current_endpoint(self):
        self.assertEqual((ROOT / current.AUTHORITY).read_bytes(), self.raw)

    def test_missing_extra_duplicate_relabelled_and_noncanonical_paths_are_refused(self):
        value = json.loads(self.raw)
        paths = value["paths"]
        cases = [self.raw + b"\n", self.raw[:-1], bytearray(self.raw),
                 current.service.inverse_authority(self.previous)]
        for selected in ([p for p in paths if p != paths[0]],
                         [*paths, "examples/hia_bootstrap/unreviewed.hepta"],
                         [*paths, current.ADAPTER], list(reversed(paths)),
                         [p + ".replacement" if p == current.ADAPTER else p for p in paths]):
            cases.append(current.encoded(dict(value, paths=selected)))
        for index, changed in enumerate(cases):
            for operation in (current.compose_authority, current.inverse_authority):
                with self.subTest(case=index, operation=operation.__name__), self.assertRaises(ValueError):
                    operation(changed)
        with self.assertRaises(ValueError):
            current.inverse_authority(self.previous)

    def test_retained_construction_changes_only_explicit_private_bindings(self):
        original = current.service.prior
        before = dict(vars(original))
        borrowed_before = dict(vars(current.borrowed))
        selected = current.construction_function()
        self.assertEqual(vars(original), before)
        self.assertEqual(vars(current.borrowed), borrowed_before)
        self.assertIsNot(selected.__globals__, vars(original))
        self.assertEqual({name for name in before if selected.__globals__[name] is not before[name]},
                         {"generate", "compose_authority", "PROFILE", "graph"})
        self.assertIs(selected.__globals__["graph"], current.borrowed.graph)
        self.assertEqual(selected.__globals__["PROFILE"], current.borrowed.PROFILE)
        self.assertIs(selected.__globals__["compose_authority"], current.compose_authority)

    def test_current_graph_keeps_seven_stages_sixty_phases_and_original_import_bounds(self):
        build = current.borrowed.graph(ROOT)
        self.assertEqual(len(build.stages), 7)
        self.assertTrue(all(len(stage.bindings) <= 64 for stage in build.stages))
        self.assertEqual(len(current.borrowed.checked_sources(ROOT)), 60)


class CurrentNativePreparationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = Path(prepare.borrowed.retained.__file__).read_bytes()

    def test_selected_main_retains_every_original_call_and_deadline(self):
        old = prepare.borrowed.select_main(self.original)
        selected = prepare.select_main(self.original)
        # Extra calls describe the explicit selector and its two custody checks.
        # Every original call, including native contract production and process
        # ownership, must still occur with identical arguments in the same order.
        def calls(tree):
            return [prepare.dump(node) for node in ast.walk(tree) if isinstance(node, ast.Call)]
        previous = calls(old)
        actual = calls(selected)
        extra = (
            'parser.add_argument("--native-source-profile", choices=("' + current.PROFILE + '",), required=True)',
            '_capture_current_selection(source)',
            '_unchanged_current_selection(source, report["current_native_source_successor"])',
        )
        allowed = {prepare.dump(ast.parse(text).body[0].value) for text in extra}
        self.assertEqual([call for call in actual if call not in allowed], previous)
        self.assertEqual(sum(call in allowed for call in actual), 4)
        names = [node.module for node in ast.walk(selected) if isinstance(node, ast.ImportFrom)]
        self.assertIn("tools.hia_current_native_source_profile", names)
        self.assertNotIn("tools.hia_borrowed_u64_cold_profile", names)
        self.assertIn(prepare.borrowed.PROFILE,
                      [node.value for node in ast.walk(selected) if isinstance(node, ast.Constant)])

    def test_selector_refuses_changed_original_source_and_incomplete_anchor_inventory(self):
        with self.assertRaises(ValueError):
            prepare.select_main(self.original + b"\n")
        original = ast.parse("check()\ncheck()\n")
        old, new = ast.parse("check()").body, ast.parse("replacement()").body
        unchanged = deepcopy(original)
        with self.assertRaises(ValueError):
            prepare._replace_statements(original, old, new, 1)
        self.assertEqual(prepare.dump(original), prepare.dump(unchanged))

    def test_preparation_selection_does_not_mutate_original_module_globals(self):
        before = dict(vars(prepare.borrowed.retained))
        old_selector = dict(vars(prepare.borrowed))
        selected = prepare.preparation_function()
        self.assertEqual(vars(prepare.borrowed.retained), before)
        self.assertEqual(vars(prepare.borrowed), old_selector)
        self.assertIsNot(selected.__globals__, vars(prepare.borrowed.retained))
        self.assertIs(selected.__globals__["_capture_u64_selection"], prepare.borrowed.capture_selection)
        self.assertIs(selected.__globals__["_unchanged_u64_selection"], prepare.borrowed.selection.unchanged)
        self.assertIs(selected.__globals__["_capture_current_selection"], prepare.capture_selection)

    def test_explicit_entry_help_names_both_independent_profile_selections(self):
        result = subprocess.run([sys.executable, "-B", "-m", "tools.hia_current_native_prepare", "--help"],
                                cwd=ROOT, capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--frontend-vm-profile", result.stdout)
        self.assertIn(prepare.borrowed.PROFILE, result.stdout)
        self.assertIn("--native-source-profile", result.stdout)
        self.assertIn(current.PROFILE, result.stdout)

    def _capture_root(self, stack):
        root = Path(stack.enter_context(tempfile.TemporaryDirectory(prefix="hia-current-native-selection-")))
        for name in prepare.SOURCES:
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes((ROOT / name).read_bytes())
        authority = root / current.AUTHORITY
        authority.parent.mkdir(parents=True, exist_ok=True)
        authority.write_bytes(current.compose_authority((ROOT / current.AUTHORITY).read_bytes()))
        stack.enter_context(mock.patch.object(prepare, "ROOT", root))
        stack.enter_context(mock.patch.object(current, "__file__", str(root / prepare.SOURCES[0])))
        return root

    def test_current_source_capture_retains_physical_identity_and_never_claims_execution(self):
        with ExitStack() as stack:
            root = self._capture_root(stack)
            record = prepare.capture_selection(root)
            self.assertEqual(record["profile"], current.PROFILE)
            self.assertEqual(set(record["selection_sources"]), set(prepare.SOURCES))
            for key in ("native_execution_claimed", "whole_cold_qualified", "whole_native_delivery_qualified"):
                self.assertIs(record[key], False)
            prepare.unchanged(root, record)
            path = root / prepare.SOURCES[2]
            saved = path.read_bytes()
            path.unlink()
            path.write_bytes(saved)
            with self.assertRaises(ValueError):
                prepare.unchanged(root, record)

    def test_current_capture_refuses_source_drift_symlink_and_previous_authority(self):
        for mutation in ("source", "symlink", "authority"):
            with self.subTest(mutation=mutation), ExitStack() as stack:
                root = self._capture_root(stack)
                if mutation == "source":
                    path = root / prepare.SOURCES[0]
                    path.write_bytes(path.read_bytes() + b"\n")
                elif mutation == "symlink":
                    path = root / prepare.SOURCES[2]
                    raw = path.read_bytes()
                    path.unlink()
                    replacement = root / "test-replacement.py"
                    replacement.write_bytes(raw)
                    path.symlink_to(replacement)
                else:
                    path = root / current.AUTHORITY
                    path.write_bytes(current.inverse_authority(path.read_bytes()))
                with self.assertRaises(ValueError):
                    prepare.capture_selection(root)


if __name__ == "__main__":
    unittest.main()
