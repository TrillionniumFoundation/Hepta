"""Whole-file historical CLI input and unchanged current-admission controls."""
import ast
from copy import deepcopy
import importlib
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

from tools import build_hia_cli_native as current_cli
from tools import hia_native_cold_admission as admission
from tools import hia_native_package_cli_history as cli_history
from tools import hia_native_package_source_history as history
from tools.run_hia_unittest_gate import load_declared_suite

ROOT = Path(__file__).resolve().parents[1]


class PackageCliSourceHistoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profile = cli_history.load_profile(ROOT)
        names = set(cls.profile["current_input_sources"]) | {cli_history.SELF, cli_history.PROFILE}
        cls.inputs = {name: (ROOT / name).read_bytes() for name in names}
        cls.current = cls.inputs[cli_history.SOURCE]
        cls.prior = cli_history.original_cli_source(cls.current, cls.profile)

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix="hia-cli-history-control-")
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

    def test_complete_original_cli_and_suite_relations_preserve_every_other_body(self):
        self.assertEqual(history.pin(self.prior),
                         {"bytes": 6235,
                          "sha256": "26542e155ca1d053d454f47d657ddd39364939c5dc2a6857f3765a3b9625fc2a",
                          "git_blob": "9a2a50c42d8a74f83fabf96200e46b9171c542ce"})
        self.assertEqual(history.pin(self.current)["sha256"],
                         "0bc8bf34ec18e983ad61ee56a734d61378afaace572fe59fdb021d42b79a16f1")
        self.assertEqual(history.rewrite(self.prior, self.profile["cli_relation"]), self.current)
        current = self.inputs[history.SELF]
        original = cli_history.original_history_source(current, self.profile)
        self.assertEqual(history.pin(original)["sha256"],
                         "7237a392ed2a8001375df7894ee8d7ce58d1052c00f8ca342970ecee2c292eb7")
        self.assertEqual(history.rewrite(original, self.profile["suite_relation"]), current)
        def bodies(raw):
            return {node.name: ast.dump(node, include_attributes=False)
                    for node in ast.parse(raw).body if isinstance(node, (ast.FunctionDef, ast.ClassDef))}
        old, new = bodies(original), bodies(current)
        self.assertEqual(set(old), set(new))
        self.assertEqual({k: v for k, v in old.items() if k != "OriginalSourceMapSuite"},
                         {k: v for k, v in new.items() if k != "OriginalSourceMapSuite"})
        profile = history.load_profile(ROOT)
        self.assertEqual(profile["projected_source_paths"], [history.SOURCE])
        self.assertEqual(len(profile["original_control_ids"]), 23)
        history.original_control_class(self.inputs[history.CONTROL], profile)
        self.assertEqual(self.profile["original_commit"], "cdc4f9a918436ed06ae6a1c92ff21dbb7016f629")

    def test_incomplete_cli_or_suite_hunks_and_whole_source_mixing_are_rejected(self):
        for raw in (self.current + b"\n", self.current[:-1], self.prior,
                    self.current[:41] + b"X" + self.current[42:], bytearray(self.current)):
            with self.subTest(size=len(raw)), self.assertRaises(ValueError):
                cli_history.original_cli_source(raw, self.profile)
        for key in ("cli_relation", "suite_relation"):
            current = self.current if key == "cli_relation" else self.inputs[history.SELF]
            for kind in ("missing", "offset", "new-byte", "old-pin"):
                profile = deepcopy(self.profile)
                relation = profile[key]
                if kind == "missing":
                    relation["hunks"].pop()
                elif kind == "offset":
                    relation["hunks"][0]["new_offset"] += 1
                elif kind == "new-byte":
                    relation["hunks"][0]["new_hex"] += "00"
                else:
                    relation["original_source"]["sha256"] = "0" * 64
                with self.subTest(relation=key, kind=kind), self.assertRaises(ValueError):
                    history.original_source(current, relation)

    def test_nine_owner_inputs_and_real_preflight_source_are_complete(self):
        before = importlib.import_module("tools.build_hia_cli_native")
        preflight = importlib.import_module("tools.build_hia_json_preflight")
        import tools
        with cli_history.original_cli_guard_view(ROOT) as (module, record, view):
            self.assertIs(importlib.import_module("tools.build_hia_cli_native"), module)
            self.assertIs(tools.build_hia_cli_native, module)
            self.assertIs(importlib.import_module("tools.build_hia_json_preflight"), preflight)
            self.assertIs(tools.build_hia_json_preflight, preflight)
            self.assertEqual(module.ROOT, view)
            self.assertEqual(len(module.OWNER_FILES), 9)
            self.assertEqual(module.OWNER_FILES, tuple(self.profile["owner_files"]))
            self.assertEqual(module._build.__code__.co_filename, str(view / cli_history.SOURCE))
            self.assertEqual(module.admit_cold_build.__code__.co_filename, str(view / cli_history.PREFLIGHT))
            self.assertEqual(module.admit_cold_build.__globals__["ROOT"], view)
            for name in module.OWNER_FILES:
                self.assertEqual((view / name).read_bytes(),
                                 self.prior if name == cli_history.SOURCE else self.inputs[name])
            self.assertEqual((view / cli_history.PREFLIGHT).read_bytes(), self.inputs[cli_history.PREFLIGHT])
            self.assertEqual(record["projected_source_paths"], [cli_history.SOURCE])
            self.assertFalse(record["historical_native_input_bytes_claimed"])
            self.assertFalse(record["current_product_execution_qualified"])
        self.assertIs(importlib.import_module("tools.build_hia_cli_native"), before)
        self.assertIs(importlib.import_module("tools.build_hia_json_preflight"), preflight)
        self.assertTrue(record["terminal_reread_identical"])
        self.assertTrue(record["current_module_restored"])

    def test_all_original_47_ids_and_actual_three_producers_guard_remain(self):
        suite, identities = load_declared_suite([
            "tests.test_hia_native_package_custody", "tests.test_hia_native_package_imports"])
        self.assertEqual(suite.countTestCases(), 47)
        self.assertEqual(len(identities), 47)
        pending, selected = [suite], []
        while pending:
            item = pending.pop()
            if isinstance(item, history.OriginalSourceMapSuite):
                selected.append(item)
            elif isinstance(item, unittest.TestSuite):
                pending.extend(item)
        self.assertEqual(len(selected), 1)
        self.assertEqual(tuple(test.id() for test in selected[0]), (self.profile["retained_control_id"],))
        result = unittest.TestResult()
        selected[0].run(result)
        self.assertEqual(result.testsRun, 1)
        self.assertEqual((result.failures, result.errors, result.skipped), ([], [], []))
        self.assertTrue(selected[0].review["terminal_reread_identical"])
        self.assertTrue(selected[0].cli_review["terminal_reread_identical"])
        self.assertEqual(selected[0].review["projected_source_paths"], [history.SOURCE])
        self.assertEqual(selected[0].cli_review["projected_source_paths"], [cli_history.SOURCE])

    def test_current_cli_really_parses_and_refuses_malformed_cold_before_output(self):
        compiler, cold, output = (self.folder / name for name in ("compiler", "cold", "output"))
        compiler.write_bytes(b"data-only compiler")
        cold.write_bytes(b"data-only cold")
        original = admission.read_json
        with (patch.object(current_cli, "admit_cold_build", return_value={}),
              patch.object(admission, "read_json", wraps=original) as called,
              patch.object(current_cli, "compile_stage",
                           side_effect=AssertionError("malformed cold reached compilation")) as compile_call,
              self.assertRaises(json.JSONDecodeError)):
            current_cli.build(output, compiler, cold)
        called.assert_called_once_with(b"data-only cold")
        compile_call.assert_not_called()
        self.assertFalse(output.exists())
        self.assertEqual((ROOT / cli_history.SOURCE).read_bytes(), self.current)

    def test_each_complete_support_source_and_reader_or_profile_cannot_drift(self):
        for name in sorted(self.inputs):
            root = self.fixture()
            path = root / name
            path.write_bytes(path.read_bytes() + b"\n")
            with self.subTest(path=name), self.assertRaises(ValueError):
                with cli_history.original_cli_guard_view(root, install=False):
                    self.fail("changed complete input entered the historical view")

    def test_symlinks_hardlinks_modes_and_parent_or_root_aliases_are_refused(self):
        for kind in ("symlink", "hardlink", "mode600", "mode755", "mode4644", "parent", "root"):
            root = self.fixture()
            path = root / cli_history.SOURCE
            alias = path.with_name("cli-alias")
            if kind == "symlink":
                path.rename(alias)
                path.symlink_to(alias.name)
            elif kind == "hardlink":
                os.link(path, alias)
            elif kind.startswith("mode"):
                path.chmod(int(kind[4:], 8))
            elif kind == "parent":
                physical = root / "physical-tools"
                (root / "tools").rename(physical)
                (root / "tools").symlink_to(physical.name, target_is_directory=True)
            else:
                physical = root.with_name(root.name + "-real")
                root.rename(physical)
                root.symlink_to(physical.name, target_is_directory=True)
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                with cli_history.original_cli_guard_view(root, install=False):
                    self.fail("redirected or noncanonical input entered historical view")

    def test_late_live_view_bytes_modes_and_directory_replacement_are_refused(self):
        for kind in ("live-bytes", "live-mode", "live-file", "live-parent",
                     "view-bytes", "view-mode", "view-file", "view-parent", "review"):
            root = self.fixture()
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                with cli_history.original_cli_guard_view(root, install=False) as (_, record, view):
                    selected = view if kind.startswith("view") else root
                    path = selected / cli_history.SOURCE
                    if kind.endswith("bytes"):
                        path.write_bytes(path.read_bytes() + b"\n")
                    elif kind.endswith("mode"):
                        path.chmod(0o600)
                    elif kind.endswith("file"):
                        raw = path.read_bytes()
                        path.unlink()
                        path.write_bytes(raw)
                        path.chmod(0o644)
                    elif kind.endswith("parent"):
                        parent = selected / "tools"
                        old = selected / "original-tools"
                        parent.rename(old)
                        shutil.copytree(old, parent)
                    else:
                        record["current_product_execution_qualified"] = True

    def test_private_namespace_and_alias_drift_refuses_and_restores_selection(self):
        import tools
        before = importlib.import_module("tools.build_hia_cli_native")
        preflight = importlib.import_module("tools.build_hia_json_preflight")
        for kind in ("root", "owner", "function", "alias", "preflight"):
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                with cli_history.original_cli_guard_view(ROOT) as (module, _, _):
                    if kind == "root":
                        module.ROOT = ROOT
                    elif kind == "owner":
                        module.SOURCES["control"] = "changed.hepta"
                    elif kind == "function":
                        module.owner_sources.__code__ = (lambda: {}).__code__
                    elif kind == "alias":
                        sys.modules["tools.build_hia_cli_native"] = before
                    else:
                        tools.build_hia_json_preflight = module
            self.assertIs(importlib.import_module("tools.build_hia_cli_native"), before)
            self.assertIs(tools.build_hia_cli_native, before)
            self.assertIs(importlib.import_module("tools.build_hia_json_preflight"), preflight)
            self.assertIs(tools.build_hia_json_preflight, preflight)

    def test_original_exception_restores_aliases_and_still_finishes_full_custody(self):
        before = importlib.import_module("tools.build_hia_cli_native")
        preflight = importlib.import_module("tools.build_hia_json_preflight")
        with self.assertRaisesRegex(RuntimeError, "original test body failure"):
            with cli_history.original_cli_guard_view(ROOT) as (_, record, _):
                raise RuntimeError("original test body failure")
        self.assertIs(importlib.import_module("tools.build_hia_cli_native"), before)
        self.assertIs(importlib.import_module("tools.build_hia_json_preflight"), preflight)
        self.assertTrue(record["terminal_reread_identical"])


if __name__ == "__main__":
    unittest.main()
