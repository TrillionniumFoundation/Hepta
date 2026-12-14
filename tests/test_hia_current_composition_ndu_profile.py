"""Source and custody controls for the explicit current NDU selection."""
from __future__ import annotations

import ast
from contextlib import redirect_stdout
from hashlib import sha256
import io
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import FunctionType, SimpleNamespace
import unittest
from unittest.mock import patch

from tools import hia_current_composition_ndu_profile as current
from tools import generate_hia_ndu_package_members as original

ROOT = Path(__file__).resolve().parents[1]


class CurrentCompositionNduProfileSourceTests(unittest.TestCase):
    def read(self, name):
        return (ROOT / name).read_bytes()

    def test_actual_declaration_replays_all_sources_and_observation(self):
        captured = current.Capture(ROOT)
        report, rank = current.checked_observation(captured)
        self.assertEqual(report["source_head"], current.OBSERVED_HEAD)
        self.assertEqual(report["native_calls"], 205)
        self.assertEqual(report["products"][0], report["products"][1])
        self.assertEqual(len(rank["source_files"]), 89)
        self.assertEqual(len(rank["rank_roles"]), 21)
        self.assertEqual(set(report["changed_sources"]), {
            "examples/hia_bootstrap/core_admission.hepta",
            "examples/hia_bootstrap/json_canonical.hepta",
            "examples/hia_bootstrap/selfhost.hepta"})
        self.assertEqual(set(report["changed_complete_products"]), {"context", "normalizer", "proof"})
        for name in ("whole_cold_qualified", "whole_native_release_qualified",
                     "installed_release_qualified", "worker_qualified"):
            self.assertFalse(report[name])
        captured.verify()

    def test_private_author_keeps_original_bodies_defaults_and_domain(self):
        from hepta import hia_loaded_source as loaded
        captured = current.Capture(ROOT)
        private, verify = current._author_view(captured)
        functions = {name: value for name, value in vars(original).items()
                     if type(value) is FunctionType and value.__globals__ is vars(original)}
        for name, value in functions.items():
            self.assertEqual(loaded._code_shape(private[name].__code__), loaded._code_shape(value.__code__))
            self.assertEqual(private[name].__defaults__, value.__defaults__)
            self.assertEqual(private[name].__kwdefaults__, value.__kwdefaults__)
        retained = dict(private["RANK_PROFILE_PINS"])
        self.assertEqual(retained.pop(current.PROFILE), current.PINS[current.RANK][1])
        self.assertEqual(retained, original.RANK_PROFILE_PINS)
        self.assertEqual(original.CURRENT_PROFILE, "constructor-identity-v98")
        self.assertNotIn(current.PROFILE, original.RANK_PROFILE_PINS)
        rows = private["inventory"](current._Root(captured.read), profile=current.PROFILE)
        self.assertEqual(len(rows), 99)
        self.assertEqual(len([row for row in rows if row["destination"]]), 8)
        self.assertEqual([row["name"] for row in rows[:8]], [row[1] for row in original.MEMBERS])
        self.assertEqual([row["mode"] for row in rows[:8]], [row[3] for row in original.MEMBERS])
        verify()
        captured.verify()

    def test_selected_policy_is_accepted_by_general_core(self):
        from hepta.hia_agent_assembly import assemble_program
        raw = current.package_policy(profile=current.PROFILE)
        document = assemble_program(raw).as_dict()
        self.assertEqual(document["module"], "ndu_package_members")
        self.assertLess(sum(len(fn["blocks"]) for fn in document["functions"]), 1536)
        self.assertLessEqual(sum(len(block["ops"]) for fn in document["functions"]
                                 for block in fn["blocks"]), 8192)
        self.assertNotIn(current.PROFILE, original.RANK_PROFILE_PINS)

    def test_unknown_selection_and_old_default_reject_new_domain(self):
        def forbidden_read(name):
            self.fail("unknown profile read source: " + name)
        for value in (None, "constructor-dispatch-v99", "constructor-identity-v98", "unknown", 1):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "unknown exact"):
                current.package_policy(profile=value, read=forbidden_read)
        for profile in original.RANK_PROFILE_PINS:
            with self.subTest(profile=profile), self.assertRaisesRegex(ValueError, "whole NDU contract changed"):
                original.inventory(ROOT, profile=profile)
        with self.assertRaisesRegex(ValueError, "unknown exact"):
            original.inventory(ROOT, profile=current.PROFILE)

    def test_changed_evidence_and_sources_refuse_before_author_selection(self):
        names = (current.REPORT, current.CALLS, current.PREVIOUS, current.RANK,
                 current.OBSERVER, current.AUTHORITY,
                 "examples/hia_bootstrap/core_admission.hepta",
                 "examples/hia_bootstrap/json_canonical.hepta",
                 "examples/hia_bootstrap/selfhost.hepta",
                 "examples/hia_bootstrap/ndu_rank_main.hepta")
        for name in names:
            def read(path, changed=name):
                raw = self.read(path)
                return raw + b"\n" if path == changed else raw
            with self.subTest(name=name), patch.object(current, "_author_view") as choose:
                with self.assertRaises(ValueError):
                    current.package_policy(profile=current.PROFILE, read=read)
                choose.assert_not_called()

    def test_callback_postflight_checks_every_captured_input_after_change(self):
        values = {"one": b"first", "two": b"second", "three": b"third"}
        for change in ("callback-only", "physical-masked", "late-physical"):
            with self.subTest(change=change), TemporaryDirectory() as directory:
                root = Path(directory)
                for name, raw in values.items():
                    (root / name).write_bytes(raw)
                seen = []
                armed = False
                def read(name):
                    seen.append(name)
                    if armed and change == "callback-only" and name == "one":
                        return b"changed"
                    if armed and change == "late-physical" and name == "three":
                        (root / "one").write_bytes(b"changed")
                    return values[name]
                captured = current.Capture(root, read)
                for name in values:
                    captured.read(name)
                if change == "physical-masked":
                    (root / "one").write_bytes(b"changed")
                armed = True
                seen.clear()
                with self.assertRaisesRegex(ValueError, "postflight differs"):
                    captured.verify()
                self.assertEqual(seen, list(values))

    def test_final_callback_cannot_change_loaded_author_after_its_last_read(self):
        verify_capture = current.Capture.verify
        old_code = original.inventory.__code__
        in_postflight = False
        changed = False
        def read(name):
            nonlocal changed
            raw = self.read(name)
            if in_postflight and name == current.AUTHOR:
                original.inventory.__code__ = (lambda *args, **kwargs: []).__code__
                changed = True
            return raw
        def postflight(captured):
            nonlocal in_postflight
            in_postflight = True
            try:
                return verify_capture(captured)
            finally:
                in_postflight = False
        try:
            with patch.object(current.Capture, "verify", postflight):
                with self.assertRaisesRegex(ValueError, "loaded original author"):
                    current.package_policy(profile=current.PROFILE, read=read)
            self.assertTrue(changed)
        finally:
            original.inventory.__code__ = old_code

    def test_loaded_original_body_defaults_and_constants_cannot_be_reselected(self):
        captured = current.Capture(ROOT)
        private, verify = current._author_view(captured)
        old_code = original.inventory.__code__
        try:
            original.inventory.__code__ = (lambda *args, **kwargs: []).__code__
            with self.assertRaisesRegex(ValueError, "loaded original author"):
                verify()
        finally:
            original.inventory.__code__ = old_code
        old_defaults = original.inventory.__kwdefaults__
        try:
            original.inventory.__kwdefaults__ = {"profile": current.PROFILE}
            with self.assertRaisesRegex(ValueError, "loaded original author"):
                verify()
        finally:
            original.inventory.__kwdefaults__ = old_defaults
        with patch.object(original, "WORK_BYTES", original.WORK_BYTES + 1):
            with self.assertRaisesRegex(ValueError, "loaded original package constants"):
                verify()
        with patch.object(original, "RANK_PROFILE_PINS", dict(original.RANK_PROFILE_PINS,
                                                             **{current.PROFILE: current.PINS[current.RANK][1]})):
            with self.assertRaisesRegex(ValueError, "loaded original package constants"):
                verify()
        verify()
        self.assertEqual(private["WORK_BYTES"], 16384)

    def test_worker_subprocesses_select_only_ndu_and_preserve_all_other_commands(self):
        from tools import generate_hia_native_worker_sources as worker
        authority = ROOT / worker.AUTHORITY
        for selected in (None, current.PROFILE):
            for check in (False, True):
                argv = [worker.__file__, "--native-source-authority", str(authority)]
                if selected is not None:
                    argv += ["--ndu-profile", selected]
                if check:
                    argv.append("--check")
                with self.subTest(selected=selected, check=check), patch.object(sys, "argv", argv), \
                        patch.object(worker.subprocess, "run") as run, redirect_stdout(io.StringIO()):
                    worker.main()
                actual = [call.args[0] for call in run.call_args_list]
                expected = []
                for module in worker.MODULES:
                    if module == "tools.generate_hia_artifact_page_manifest":
                        legacy = [sys.executable, "-m", module, "--profile", "legacy-scheduler-64k-v1"]
                        expected.append(legacy + (["--check"] if check else []))
                    command = [sys.executable, "-m", module]
                    if module == "tools.generate_hia_ndu_package_members" and selected is not None:
                        command = [sys.executable, "-m", "tools.hia_current_composition_ndu_profile",
                                   "--profile", selected]
                    if module == "tools.generate_hia_artifact_page_manifest":
                        command += ["--profile", "native-source-authority-v1"]
                    if module in worker.AUTHORITY_MODULES:
                        command += ["--native-source-authority", str(authority)]
                    if check:
                        command.append("--check")
                    expected.append(command)
                self.assertEqual(len(actual), 12)
                self.assertEqual(actual, expected)
                for call in run.call_args_list:
                    self.assertEqual(call.kwargs, {"cwd": ROOT, "check": True})

    def test_prepare_passes_same_selection_to_author_and_check(self):
        tree = ast.parse(self.read("tools/hia_native_cold_prepare.py"))
        main = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "main")
        statements = next(node for node in main.body if isinstance(node, ast.Try)).body
        index = next(i for i, node in enumerate(statements) if isinstance(node, ast.Assign)
                     and any(isinstance(target, ast.Name) and target.id == "ndu_arguments"
                             for target in node.targets))
        initial = ast.Module(body=statements[index:index + 2], type_ignores=[])
        calls = [node for node in ast.walk(main) if isinstance(node, ast.Call)
                 and isinstance(node.func, ast.Name) and node.func.id == "module"
                 and node.args and isinstance(node.args[0], ast.Constant)
                 and node.args[0].value in ("worker-native-authority", "worker-native-authority-check")]
        self.assertEqual(len(calls), 2)
        for selected in (None, current.PROFILE):
            environment = {"authority_path": ROOT / current.AUTHORITY,
                           "args": SimpleNamespace(ndu_profile=selected)}
            exec(compile(initial, "<actual-native-prepare-selection>", "exec"), environment)
            expected = ["--native-source-authority", str(ROOT / current.AUTHORITY)]
            if selected is not None:
                expected += ["--ndu-profile", selected]
            for call in calls:
                self.assertEqual(call.args[1].value, "tools.generate_hia_native_worker_sources")
                actual = eval(compile(ast.Expression(call.args[2]), "<actual-worker-call>", "eval"), environment)
                self.assertEqual(actual, expected + (["--check"] if call.args[0].value.endswith("-check") else []))


if __name__ == "__main__":
    unittest.main()
