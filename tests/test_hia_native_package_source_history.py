"""Full original package guard inputs and actual current-helper refusal controls."""
from copy import deepcopy
import importlib
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from tools import hia_native_package_source_history as history
from tools import build_hia_source_build as current_builder
from tools import hia_sqlite_build_inputs as current_helper
from tools.run_hia_unittest_gate import load_declared_suite

ROOT = Path(__file__).resolve().parents[1]


class PackageSourceHistoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profile = history.load_profile(ROOT)
        cls.current = (ROOT / history.SOURCE).read_bytes()
        cls.prior = history.original_source(cls.current, cls.profile)
        names = set(cls.profile["current_source_names"]) | {
            history.SELF, history.PROFILE, history.CONTROL}
        cls.inputs = {name: (ROOT / name).read_bytes() for name in names}

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix="hia-package-history-control-")
        self.addCleanup(self.directory.cleanup)
        self.folder = Path(self.directory.name)
        self.serial = 0

    def fixture(self):
        self.serial += 1
        root = self.folder / ("physical-" + str(self.serial))
        for name, raw in self.inputs.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(0o644)
        return root

    def test_complete_original_file_inverse_forward_and_unchanged_producer_pair(self):
        self.assertEqual(history.pin(self.prior), self.profile["original_source"])
        self.assertEqual(history.rewrite(self.prior, self.profile), self.current)
        self.assertEqual(history.pin(self.current)["sha256"],
                         "ddb71669d0d0f53e2282ad1368225b95363f632d776239333323dfc76d99318b")
        self.assertEqual(history.pin((ROOT / history.HELPER).read_bytes())["sha256"],
                         "742ebc096f171d107c02f8708d4d8fd0a1166537a229f05739ebe8c4830a2d4d")
        self.assertEqual(len(self.profile["hunks"]), 6)
        self.assertEqual(len(self.profile["original_control_ids"]), 23)
        self.assertEqual(self.profile["original_commit"],
                         "cdc4f9a918436ed06ae6a1c92ff21dbb7016f629")
        self.assertEqual(self.profile["projected_source_paths"], [history.SOURCE])
        self.assertFalse(self.profile["historical_native_input_bytes_claimed"])
        self.assertFalse(self.profile["native_execution_claimed"])
        self.assertFalse(self.profile["current_product_qualification_transferred"])

    def test_mixed_complete_sources_and_incomplete_relations_are_refused(self):
        for raw in (self.current + b"\n", self.current[:-1], self.prior,
                    self.current[:31] + b"X" + self.current[32:], bytearray(self.current)):
            with self.subTest(kind=type(raw).__name__, size=len(raw)), self.assertRaises(ValueError):
                history.original_source(raw, self.profile)
        for kind in ("missing", "offset", "new-byte", "old-pin"):
            profile = deepcopy(self.profile)
            if kind == "missing": profile["hunks"].pop()
            elif kind == "offset": profile["hunks"][0]["new_offset"] += 1
            elif kind == "new-byte": profile["hunks"][0]["new_hex"] += "00"
            else: profile["original_source"]["sha256"] = "0" * 64
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                history.original_source(self.current, profile)

    def test_six_original_inputs_are_complete_and_current_alias_is_restored(self):
        before = importlib.import_module("tools.build_hia_source_build")
        original_current = {name: (ROOT / name).read_bytes()
                            for name in self.profile["current_source_names"]}
        with history.original_builder_view(ROOT) as (module, record, view):
            self.assertIs(importlib.import_module("tools.build_hia_source_build"), module)
            self.assertEqual(module.SOURCES, tuple(self.profile["original_source_names"]))
            self.assertEqual(module._build_captured.__code__.co_filename, str(view / history.SOURCE))
            for name in module.SOURCES:
                self.assertEqual((view / name).read_bytes(),
                                 self.prior if name == history.SOURCE else original_current[name])
            self.assertFalse((view / history.HELPER).exists())
            self.assertFalse(record["terminal_reread_identical"])
            self.assertEqual(record["projected_source_paths"], [history.SOURCE])
            self.assertFalse(record["historical_native_input_bytes_claimed"])
            self.assertTrue(record["nonprojected_inputs_are_current_physical_bytes"])
            self.assertFalse(record["current_product_execution_qualified"])
        self.assertTrue(record["terminal_reread_identical"])
        self.assertTrue(record["current_module_restored"])
        self.assertIs(importlib.import_module("tools.build_hia_source_build"), before)
        self.assertEqual({name: (ROOT / name).read_bytes() for name in original_current}, original_current)

    def test_original_gate_plan_keeps_all_47_ids_and_original_method_executes(self):
        suite, identities = load_declared_suite([
            "tests.test_hia_native_package_custody", "tests.test_hia_native_package_imports"])
        self.assertEqual(suite.countTestCases(), 47)
        self.assertEqual(len(identities), 47)
        self.assertEqual(len(set(identities)), 47)
        self.assertTrue(set(self.profile["original_control_ids"]) <= set(identities))
        selected = []
        pending = [suite]
        while pending:
            item = pending.pop()
            if isinstance(item, history.OriginalSourceMapSuite):
                selected.append(item)
            elif isinstance(item, unittest.TestSuite):
                pending.extend(item)
        self.assertEqual(len(selected), 1)
        self.assertEqual(tuple(test.id() for test in selected[0]),
                         (self.profile["retained_control_id"],))
        result = unittest.TestResult()
        selected[0].run(result)
        self.assertEqual(result.testsRun, 1)
        self.assertEqual((result.failures, result.errors, result.skipped), ([], [], []))
        self.assertTrue(selected[0].review["terminal_reread_identical"])
        self.assertFalse(selected[0].review["original_assertions_rewritten"])

    def test_current_helper_really_rejects_malformed_cold_before_outputs_or_execution(self):
        compiler, cold = self.folder / "compiler", self.folder / "cold"
        compiler.write_bytes(b"data-only compiler")
        cold.write_bytes(b"data-only cold")
        output = self.folder / "current-refused-output"
        original_function = current_helper.capture_builder_inputs
        with (patch.object(current_builder, "admit_cold_build", return_value={}),
              patch.object(current_helper, "capture_builder_inputs", wraps=original_function) as called,
              patch.object(current_helper, "capture_component_custody",
                           side_effect=AssertionError("malformed cold reached custody")) as custody,
              patch.object(current_helper, "read_cold_build_inputs",
                           side_effect=AssertionError("malformed cold reached physical admission")) as physical,
              patch.object(current_builder, "compile_stage",
                           side_effect=AssertionError("malformed cold reached native execution")) as compile_call,
              patch.object(current_builder, "invoke",
                           side_effect=AssertionError("malformed cold reached native execution")) as invoke,
              self.assertRaises(json.JSONDecodeError)):
            current_builder._build_captured(output, compiler, cold)
        called.assert_called_once()
        custody.assert_not_called()
        physical.assert_not_called()
        compile_call.assert_not_called()
        invoke.assert_not_called()
        self.assertFalse(output.exists())
        self.assertEqual(cold.read_bytes(), b"data-only cold")
        self.assertEqual(history.pin((ROOT / history.SOURCE).read_bytes()), self.profile["current_source"])
        self.assertEqual(history.pin((ROOT / history.HELPER).read_bytes()), self.profile["current_helper"])

    def test_complete_original_class_and_reader_helper_profile_cannot_drift(self):
        for name in (history.CONTROL, history.SELF, history.HELPER, history.PROFILE):
            root = self.fixture()
            path = root / name
            raw = path.read_bytes()
            if name == history.CONTROL:
                raw = raw.replace(b"def test_exact_native_map_and_separate_complete_host_git_domain",
                                  b"def test_changed_exact_native_map_and_separate_complete_host_git_domain", 1)
            else:
                raw += b"\n"
            path.write_bytes(raw)
            with self.subTest(path=name), self.assertRaises(ValueError):
                with history.original_builder_view(root, install=False):
                    self.fail("changed source entered the original view")
        with self.assertRaises(ValueError):
            history.retain_original_guard_suite(unittest.TestSuite(), ROOT)

    def test_terminal_actual_bytes_modes_view_and_review_are_all_rechecked(self):
        for kind in ("physical-bytes", "physical-mode", "view-bytes", "view-mode", "review"):
            root = self.fixture()
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                with history.original_builder_view(root, install=False) as (_, record, view):
                    if kind == "physical-bytes":
                        (root / history.SOURCE).write_bytes(self.current + b"\n")
                    elif kind == "physical-mode":
                        (root / history.SOURCE).chmod(0o600)
                    elif kind == "view-bytes":
                        (view / history.SOURCE).write_bytes(self.prior + b"\n")
                    elif kind == "view-mode":
                        (view / history.SOURCE).chmod(0o600)
                    else:
                        record["current_product_execution_qualified"] = True

    def test_source_symlinks_hard_links_and_noncanonical_modes_are_refused(self):
        for kind in ("symlink", "hardlink", "mode"):
            root = self.fixture()
            path = root / history.SOURCE
            alias = path.with_name("builder-alias")
            if kind == "symlink":
                path.rename(alias)
                path.symlink_to(alias.name)
            elif kind == "hardlink":
                os.link(path, alias)
            else:
                path.chmod(0o600)
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                with history.original_builder_view(root, install=False):
                    self.fail("noncanonical source entered the original view")


if __name__ == "__main__":
    unittest.main()

