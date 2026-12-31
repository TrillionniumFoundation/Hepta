"""Source identity and real isolated author refusal controls; no native claim."""
from __future__ import annotations

import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from experiments.hia_native_worker_read_82624_v1 import current_profile as profile
from experiments.hia_native_worker_read_82624_v1 import refresh_sources as replay
from experiments.hia_native_worker_release_recovery_v1 import source_admission as admission


class CurrentSourceTests(unittest.TestCase):
    def manifests(self):
        baseline, _ = profile.load_manifest()
        retained, _ = replay.read_json(replay.HERE / "RETAINED_SOURCE_PINS.json")
        return baseline, retained

    def test_complete_current_and_retained_git_trees(self):
        baseline, retained = self.manifests()
        rows = replay.admit_union(baseline, retained)
        self.assertEqual(len(rows), 4650)
        self.assertEqual(profile.git_tree(baseline["core_files"]), profile.CORE["tree"])
        self.assertEqual(profile.git_tree(rows), replay.UNION_TREE)
        self.assertEqual(len(retained["retained_files"]), 0)

    def test_old_a9_manifest_is_not_a_current_receipt(self):
        old_path = replay.HERE.parent / "hia_native_worker_read_recovery_v1/CURRENT_CORE_PINS.json"
        old = admission.read_regular(old_path)
        value = json.loads(old)
        self.assertEqual(value["core"]["commit"], "a9f94bafdc63e455cbf3b521e4bfc84aaa417e0c")
        self.assertEqual(value["source_files"], 4388)
        with self.assertRaises(admission.SourceRefused):
            profile.admit_manifest(value)
        self.assertEqual(admission.read_regular(old_path), old)

    def test_retained_source_cannot_replace_current_implementation(self):
        baseline, retained = self.manifests()
        changed = copy.deepcopy(retained)
        name = next(iter(baseline["core_files"]))
        changed["retained_files"][name] = baseline["core_files"][name]
        with self.assertRaises(admission.SourceRefused):
            replay.admit_union(baseline, changed)

    def test_complete_baseline_missing_bytes_mode_and_origin_refuse(self):
        baseline, retained = self.manifests()
        name = next(iter(baseline["core_files"]))
        changes = []
        missing = copy.deepcopy(baseline); missing["core_files"].pop(name); changes.append(missing)
        wrong = copy.deepcopy(baseline); wrong["core_files"][name]["git_blob"] = "0" * 40; changes.append(wrong)
        mode = copy.deepcopy(baseline); mode["core_files"][name]["mode"] = "100755"; changes.append(mode)
        extent = copy.deepcopy(baseline); extent["core_files"][name]["bytes"] += 1; changes.append(extent)
        origin = copy.deepcopy(baseline); origin["core"]["commit"] = "0" * 40; changes.append(origin)
        for value in changes:
            with self.subTest(pin=value["core_files"].get(name)), self.assertRaises(admission.SourceRefused):
                profile.capture_core(replay.ROOT, value)
        for key, value in (("retained_commits", [profile.CORE["commit"]]),
                           ("native_qualification_inherited", True)):
            with self.subTest(key=key), self.assertRaises(admission.SourceRefused):
                replay.admit_union(baseline, {**retained, key: value})

    def test_old_c245_source_and_generated_programs_are_not_new_receipts(self):
        old_root = replay.HERE.parent / "hia_native_worker_read_c245_v1"
        old_raw = admission.read_regular(old_root / "CURRENT_CORE_PINS.json")
        old = json.loads(old_raw)
        self.assertEqual(old["source_files"], 4396)
        with self.assertRaises(admission.SourceRefused):
            profile.admit_manifest(old)
        generated_raw = admission.read_regular(old_root / "GENERATED_PROGRAMS.json")
        with self.assertRaises(admission.SourceRefused):
            replay.checked_generation(json.loads(generated_raw))
        self.assertEqual(admission.read_regular(old_root / "CURRENT_CORE_PINS.json"), old_raw)
        self.assertEqual(admission.read_regular(old_root / "GENERATED_PROGRAMS.json"), generated_raw)

    def test_original_request_and_business_algorithms_are_preserved(self):
        import ast
        def normalized(text):
            for new, old in (("hia_native_worker_read_82624_v1", "hia_native_worker_read_c245_v1"),
                             ("hepta.hia.core82624-", "hepta.hia.c245-"),
                             ("core82624-native-", "c245-native-"), ("CORE82624_", "C245_")):
                text = text.replace(new, old)
            return {node.name: ast.dump(node, include_attributes=False)
                    for node in ast.parse(text).body if isinstance(node, (ast.FunctionDef, ast.ClassDef))}
        old_root = replay.HERE.parent / "hia_native_worker_read_c245_v1"
        for name in ("current_request_author.py", "current_business_author.py", "current_profile.py"):
            self.assertEqual(normalized(admission.read_regular(replay.HERE / name).decode()),
                             normalized(admission.read_regular(old_root / name).decode()), name)

    def test_actual_source_snapshot_covers_every_original_union_member(self):
        before = replay.input_snapshot()
        self.assertEqual(len(before["union"]), 4650)
        self.assertEqual(set(before["drivers"]), set(replay.SOURCE_NAMES))
        self.assertEqual(before["union"]["docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json"], profile.CATALOG)
        self.assertEqual(replay.input_snapshot(), before)

    def test_actual_isolated_author_entrypoints(self):
        for name in ("current_request_author.py", "current_business_author.py"):
            with self.subTest(name=name):
                result = subprocess.run([sys.executable, "-I", "-B", str(replay.HERE / name), "--help"],
                    capture_output=True, timeout=10, env={"PATH": "", "PYTHONDONTWRITEBYTECODE": "1"})
                self.assertEqual((result.returncode, result.stderr), (0, b""))
                self.assertIn(b"--core-source-root", result.stdout)

    def script(self, root, text):
        source = root / "source"; source.mkdir()
        (source / "current_request_author.py").write_text(text)
        logs = root / "logs"; logs.mkdir()
        return source, logs

    def test_real_child_failure_keeps_stdout_stderr_and_exit(self):
        with tempfile.TemporaryDirectory() as temporary:
            source, logs = self.script(Path(temporary),
                "import sys\nsys.stdout.buffer.write(b'original-out')\nsys.stderr.buffer.write(b'original-err')\nsys.exit(7)\n")
            with patch.object(replay, "HERE", source), self.assertRaisesRegex(admission.SourceRefused, "source author failed"):
                replay.author_child(logs, "request")
            self.assertEqual((logs / "request-author.stdout").read_bytes(), b"original-out")
            self.assertEqual((logs / "request-author.stderr").read_bytes(), b"original-err")
            observation = json.loads((logs / "request-author.json").read_bytes())
            self.assertEqual(observation["returncode"], 7)
            self.assertFalse(observation["timed_out"])

    def test_real_author_uses_exclusive_owned_temporary_parent(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            ambient = root / "ambient"; ambient.mkdir()
            source, logs = self.script(root,
                "import json,pathlib,tempfile,sys\n"
                "with tempfile.TemporaryDirectory(prefix='captured-author-') as folder:\n"
                " path=pathlib.Path(folder)/'original-source';path.write_bytes(b'captured')\n"
                " print(json.dumps({'temporary_parent':tempfile.gettempdir(),'path':str(path),'bytes':path.read_bytes().decode()}),flush=True)\n"
                "sys.exit(7)\n")
            with patch.dict(os.environ, {"TMPDIR": str(ambient)}), patch.object(replay, "HERE", source), \
                 self.assertRaisesRegex(admission.SourceRefused, "source author failed"):
                replay.author_child(logs, "request")
            observed = json.loads((logs / "request-author.stdout").read_bytes())
            owned = logs / "request-temporary"
            self.assertEqual(observed["temporary_parent"], str(owned))
            self.assertTrue(Path(observed["path"]).is_relative_to(owned))
            self.assertEqual(observed["bytes"], "captured")
            self.assertEqual(owned.stat().st_mode & 0o777, 0o700)
            self.assertEqual(list(owned.iterdir()), [])
            self.assertEqual(list(ambient.iterdir()), [])
            receipt = json.loads((logs / "request-author.json").read_bytes())
            self.assertEqual(receipt["temporary_root"], str(owned))
            blocked = root / "blocked"; blocked.mkdir()
            (blocked / "request-temporary").mkdir()
            with patch.object(replay, "HERE", source), patch.object(replay.subprocess, "run") as child, \
                 self.assertRaises(FileExistsError):
                replay.author_child(blocked, "request")
            child.assert_not_called()

    def test_real_timeout_and_retention_failure_preserve_original_exception(self):
        with tempfile.TemporaryDirectory() as temporary:
            source, logs = self.script(Path(temporary),
                "import sys,time\nsys.stdout.buffer.write(b'partial-out');sys.stdout.flush()\nsys.stderr.buffer.write(b'partial-err');sys.stderr.flush()\ntime.sleep(10)\n")
            (logs / "request-author.stdout").mkdir()  # A real evidence open fails.
            original, captured = subprocess.run, []
            def observed(*args, **kwargs):
                try:
                    return original(*args, **kwargs)
                except subprocess.TimeoutExpired as error:
                    captured.append(error)
                    raise
            with patch.object(replay, "HERE", source), patch.object(replay, "SOURCE_TIMEOUT", .3), \
                 patch.object(replay.subprocess, "run", side_effect=observed), self.assertRaises(subprocess.TimeoutExpired) as error:
                replay.author_child(logs, "request")
            self.assertIs(error.exception, captured[0])
            self.assertEqual(error.exception.stdout, b"partial-out")
            self.assertEqual((logs / "request-author.stderr").read_bytes(), b"partial-err")
            self.assertTrue(json.loads((logs / "request-author.json").read_bytes())["timed_out"])
            self.assertTrue(any("source-author evidence failed" in note for note in error.exception.__notes__))

    def test_zero_exit_does_not_admit_foreign_source_or_native_claim(self):
        for changed in ({"core": {"commit": "old", "tree": "old"}}, {"native_target_entries": 1}):
            with self.subTest(changed=changed), tempfile.TemporaryDirectory() as temporary:
                report = {"core": profile.CORE, "catalog": profile.CATALOG,
                    "complete_core_source_files": profile.FILES, "native_target_entries": 0,
                    **{key: False for key in profile.FALSE_BOUNDARIES}, **changed}
                text = ("import json,pathlib,sys\n"
                    "out=pathlib.Path(sys.argv[sys.argv.index('--output')+1]);out.mkdir()\n"
                    "(out/'REPORT.json').write_text(json.dumps(" + repr(report) + ",sort_keys=True,indent=2)+'\\n')\n")
                source, logs = self.script(Path(temporary), text)
                with patch.object(replay, "HERE", source), self.assertRaisesRegex(admission.SourceRefused, "different domain"):
                    replay.author_child(logs, "request")
                self.assertEqual(json.loads((logs / "request-author.json").read_bytes())["returncode"], 0)

    def test_native_and_whole_qualification_flags_are_not_source_results(self):
        value = {"schema": replay.SCHEMA, "profile": profile.PROFILE,
                 "core": profile.CORE, "catalog": profile.CATALOG, "union_tree": replay.UNION_TREE,
                 "native_target_entries": 0, "native_qualification_inherited": False,
                 **{key: False for key in profile.FALSE_BOUNDARIES}}
        self.assertIs(replay.checked_generation(value), value)
        changes = [{key: True} for key in profile.FALSE_BOUNDARIES]
        changes += [{"native_qualification_inherited": True}, {"native_target_entries": False},
                    {"core": {"commit": "a9", "tree": "old"}}]
        for changed in changes:
            with self.subTest(changed=changed), self.assertRaises(admission.SourceRefused):
                replay.checked_generation({**value, **changed})

    def test_check_cannot_write_evidence_through_a_source_alias(self):
        with tempfile.TemporaryDirectory() as temporary:
            alias = Path(temporary) / "source-alias"; alias.symlink_to(replay.ROOT, target_is_directory=True)
            candidate = alias / "unexpected-82624-source-evidence"
            result = subprocess.run([sys.executable, "-I", "-B", str(replay.HERE / "refresh_sources.py"),
                "--check", "--evidence", str(candidate)], capture_output=True, timeout=10)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(b"outside source", result.stderr)
            self.assertFalse(candidate.exists())


if __name__ == "__main__":
    unittest.main()
