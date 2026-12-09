"""Exercise the distinct reference build profile and retain the complete cold owner."""
from __future__ import annotations

import ast
from contextlib import contextmanager
import ctypes
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import textwrap
import unittest
from unittest.mock import patch

from tools import hia_selfhost_process_owner as original
from tools import hia_reference_fixture_process_owner as owner
from tests.test_hia_selfhost_process_owner import FAMILY

ROOT = Path(__file__).resolve().parents[1]
PROFILE = "tools/hia_reference_fixture_process_owner.py"
ORIGINAL = "tools/hia_selfhost_process_owner.py"
_ORIGINAL_FUNCTION = original.run_owned
_ORIGINAL_CODE = original.run_owned.__code__


@unittest.skipUnless(sys.platform == "linux", "reference owner is explicitly Linux-only")
class ReferenceFixtureProcessOwnerTests(unittest.TestCase):
    def execute(self, directory, code, *, selected=owner, seconds=1830, cleanup=3, args=()):
        root = Path(directory)
        return selected.run_owned(
            [sys.executable, "-I", "-S", "-B", "-c", code, *map(str, args)],
            cwd=root, env={"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"},
            stdout_path=root / "stdout", stderr_path=root / "stderr",
            receipt_path=root / "OWNER.json", qualification_seconds=seconds,
            cleanup_seconds=cleanup)

    def assert_reaped(self, result):
        self.assertTrue(result["cleanup"]["complete"], result)
        self.assertTrue(result["cleanup"]["observed_echild"])
        self.assertTrue(result["cleanup"]["leader_reaped"])
        self.assertEqual(result["cleanup"]["remaining_direct_children"], [])
        for row in result["direct_and_adopted_children"]:
            self.assertFalse(Path("/proc/%d" % row["pid"]).exists(), row)

    @contextmanager
    def physical_profile(self):
        with tempfile.TemporaryDirectory(prefix="hia-reference-owner-source-") as folder:
            root = Path(folder)
            for name in (PROFILE, ORIGINAL):
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes((ROOT / name).read_bytes())
                path.chmod(0o644)
            spec = importlib.util.spec_from_file_location("_reference_owner_physical_test", root / PROFILE)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            work = root / "work"
            work.mkdir(mode=0o700)
            yield root, work, module

    def test_entire_frozen_owner_has_only_two_declared_changes_and_an_exact_inverse(self):
        raw = (ROOT / ORIGINAL).read_bytes()
        self.assertEqual(len(raw), 17601)
        self.assertEqual(sha256(raw).hexdigest(),
                         "36946082b3345f45ee2b28f1f810a22936d182a586cd0404154dfb01b3bd53a2")
        selected = raw
        edits = (
            (b'SCHEMA = "hepta.hia.selfhost-process-owner.v1"\n',
             b'SCHEMA = "hepta.hia.reference-fixture-process-owner.v1"\n'),
            (b"QUALIFICATION_SECONDS = 180\n", b"QUALIFICATION_SECONDS = 1830\n"),
        )
        for before, after in edits:
            self.assertEqual(selected.count(before), 1)
            selected = selected.replace(before, after, 1)
        self.assertEqual(owner._SELECTED_SOURCE, selected)
        inverse = selected
        for before, after in reversed(edits):
            self.assertEqual(inverse.count(after), 1)
            inverse = inverse.replace(after, before, 1)
        self.assertEqual(inverse, raw)
        old_functions = [ast.dump(n, include_attributes=False) for n in ast.parse(raw).body
                         if isinstance(n, (ast.FunctionDef, ast.ClassDef))]
        new_functions = [ast.dump(n, include_attributes=False) for n in ast.parse(selected).body
                         if isinstance(n, (ast.FunctionDef, ast.ClassDef))]
        self.assertEqual(new_functions, old_functions)
        self.assertIs(original.run_owned, _ORIGINAL_FUNCTION)
        self.assertIs(original.run_owned.__code__, _ORIGINAL_CODE)
        self.assertEqual(original.QUALIFICATION_SECONDS, 180)
        self.assertEqual(original.CLEANUP_SECONDS, 3)
        self.assertEqual(owner.source_relation()["changed_declarations"],
                         ["SCHEMA", "QUALIFICATION_SECONDS"])

    def test_actual_1830_second_profile_retains_raw_streams_and_parent_subreaper(self):
        libc = ctypes.CDLL(None)
        before, after = ctypes.c_int(), ctypes.c_int()
        self.assertEqual(libc.prctl(37, ctypes.byref(before), 0, 0, 0), 0)
        with tempfile.TemporaryDirectory(prefix="hia-reference-owner-positive-") as folder:
            result = self.execute(folder, "import os;os.write(1,b'out\\x00\\r\\n');os.write(2,b'err\\xff')")
            self.assertEqual(result["status"], "OWNED_PROCESS_COMPLETED", result)
            self.assertEqual(result["schema"], owner.SCHEMA)
            self.assertEqual(result["qualification_seconds"], 1830)
            self.assertEqual(result["cleanup_seconds"], 3)
            self.assertFalse(result["timed_out"])
            self.assertTrue(result["exit_observed_before_deadline"])
            self.assert_reaped(result)
            self.assertEqual((Path(folder) / "stdout").read_bytes(), b"out\x00\r\n")
            self.assertEqual((Path(folder) / "stderr").read_bytes(), b"err\xff")
            physical = json.loads((Path(folder) / "OWNER.json").read_bytes())
            self.assertEqual(physical["schema"], owner.SCHEMA)
            self.assertEqual(physical["implementation_sha256"], sha256((ROOT / PROFILE).read_bytes()).hexdigest())
            self.assertEqual(result["receipt_sha256"], sha256((Path(folder) / "OWNER.json").read_bytes()).hexdigest())
        self.assertEqual(libc.prctl(37, ctypes.byref(after), 0, 0, 0), 0)
        self.assertEqual(before.value, after.value)

    def test_original_owner_still_refuses_1830_before_any_process_or_output(self):
        with tempfile.TemporaryDirectory(prefix="hia-reference-original-refusal-") as folder, \
                patch.object(original.subprocess, "Popen") as launch:
            with self.assertRaises(original.OwnerFailure):
                self.execute(folder, "pass", selected=original)
            launch.assert_not_called()
            self.assertEqual(list(Path(folder).iterdir()), [])

    def test_profile_bounds_and_types_refuse_before_launch(self):
        with tempfile.TemporaryDirectory(prefix="hia-reference-budgets-") as folder, \
                patch.object(owner._PROFILE["subprocess"], "Popen") as launch:
            for seconds in (True, 0, -1, float("nan"), float("inf"), 1830.01, 1831, 1e-10):
                with self.subTest(seconds=seconds), self.assertRaises(owner.OwnerFailure):
                    self.execute(folder, "pass", seconds=seconds)
            for cleanup in (True, 0, -1, float("nan"), float("inf"), 3.01, 1e-10):
                with self.subTest(cleanup=cleanup), self.assertRaises(owner.OwnerFailure):
                    self.execute(folder, "pass", cleanup=cleanup)
            launch.assert_not_called()
            self.assertEqual(list(Path(folder).iterdir()), [])

    def test_actual_long_profile_reaps_cross_session_child_and_grandchild(self):
        with tempfile.TemporaryDirectory(prefix="hia-reference-family-") as folder:
            result = self.execute(folder, FAMILY, args=(folder, "success"))
            self.assertEqual(result["status"], "OWNED_PROCESS_COMPLETED", result)
            records = [json.loads(line) for line in (Path(folder) / "family.jsonl").read_bytes().splitlines()]
            self.assertEqual({r["role"] for r in records},
                             {"leader", "new_session_child", "new_session_grandchild"})
            self.assertEqual(len({r["sid"] for r in records}), 3)
            self.assertEqual({r["pid"] for r in records},
                             {r["pid"] for r in result["direct_and_adopted_children"]})
            self.assert_reaped(result)

    def test_timeout_and_nonzero_exit_keep_the_original_terminal_meanings(self):
        for code, seconds, status, result_code in (
            ("import time;time.sleep(10)", .3, "QUALIFICATION_TIMEOUT", -9),
            ("raise SystemExit(7)", 1830, "QUALIFICATION_FAILED", 7),
        ):
            with self.subTest(status=status), tempfile.TemporaryDirectory(prefix="hia-reference-terminal-") as folder:
                result = self.execute(folder, code, seconds=seconds)
                self.assertEqual(result["status"], status, result)
                self.assertEqual(result["returncode"], result_code)
                self.assert_reaped(result)

    def test_each_complete_source_rejects_bytes_modes_missing_symlinks_and_directory_replacement(self):
        for name in (PROFILE, ORIGINAL):
            for change in ("bytes", "mode", "missing", "symlink", "directory"):
                with self.subTest(name=name, change=change), self.physical_profile() as (root, work, module):
                    path = root / name
                    if change == "bytes":
                        path.write_bytes(path.read_bytes() + b"\n")
                    elif change == "mode":
                        path.chmod(0o600)
                    elif change == "missing":
                        path.unlink()
                    elif change == "symlink":
                        target = path.with_suffix(".preserved")
                        path.rename(target)
                        path.symlink_to(target.name)
                    else:
                        old = root / "prior-tools"
                        (root / "tools").rename(old)
                        (root / "tools").mkdir(mode=0o755)
                        for member in old.iterdir():
                            member.rename(root / "tools" / member.name)
                    with patch.object(module._PROFILE["subprocess"], "Popen") as launch:
                        with self.assertRaises((ValueError, OSError)):
                            self.execute(work, "pass", selected=module)
                        launch.assert_not_called()

    def test_changed_selected_constants_and_function_code_refuse_without_launch(self):
        with self.physical_profile() as (_, work, module):
            before = module._PROFILE["QUALIFICATION_SECONDS"]
            module._PROFILE["QUALIFICATION_SECONDS"] = 1831
            try:
                with self.assertRaises(ValueError):
                    self.execute(work, "pass", selected=module)
            finally:
                module._PROFILE["QUALIFICATION_SECONDS"] = before
            function = module._PROFILE["require"]
            code = function.__code__
            function.__code__ = (lambda condition, message: None).__code__
            try:
                with self.assertRaises(ValueError):
                    self.execute(work, "pass", selected=module)
            finally:
                function.__code__ = code
            self.assertEqual(list(work.iterdir()), [])
            module.source_relation()

    def test_actual_late_source_mutation_cannot_be_accepted(self):
        with self.physical_profile() as (root, work, module):
            code = "from pathlib import Path;import sys;p=Path(sys.argv[1]);p.write_bytes(p.read_bytes()+b'\\n')"
            with self.assertRaises(ValueError):
                self.execute(work, code, selected=module, args=(root / ORIGINAL,))
            receipt = json.loads((work / "OWNER.json").read_bytes())
            self.assertTrue(receipt["cleanup"]["observed_echild"])
            self.assertTrue(receipt["cleanup"]["complete"])
            self.assertFalse(Path("/proc/%d" % receipt["qualification_pid"]).exists())

    def test_workflow_is_the_complete_original_command_with_only_explicit_profile_and_controls(self):
        raw = (ROOT / ".github/workflows/hia-core.yml").read_text()
        marker = "      - name: Build authenticated current reference fixture for complete CLI installed controls\n        run: |\n"
        self.assertEqual(raw.count(marker), 1)
        body = raw.split(marker, 1)[1].split("\n      - name:", 1)[0]
        current = (textwrap.dedent(body).rstrip("\n") + "\n").encode()
        prefix = (b"python -B tools/run_hia_unittest_gate.py "
                  b"tests.test_hia_selfhost_process_owner tests.test_hia_reference_fixture_process_owner\n")
        old_import = b"from tools.hia_selfhost_process_owner import run_owned\n"
        new_import = b"from tools.hia_reference_fixture_process_owner import run_owned\n"
        self.assertEqual(current.count(prefix), 1)
        self.assertEqual(current.count(new_import), 1)
        predecessor = current.replace(prefix, b"", 1).replace(new_import, old_import, 1)
        self.assertEqual(len(predecessor), 2830)
        self.assertEqual(sha256(predecessor).hexdigest(),
                         "a1bd233748d325d7f4095a4883e083fbe87f6db48fd56ec0a4ba53d730f6153e")
        self.assertIn(b"qualification_seconds=1830, cleanup_seconds=3", predecessor)


if __name__ == "__main__":
    unittest.main()
