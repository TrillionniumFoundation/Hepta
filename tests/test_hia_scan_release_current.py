"""Current installed-scan provenance and original-protocol controls; no timing claims."""
import argparse
import ast
import ctypes as ct
from hashlib import sha256
import os
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from experiments.hia_scan_release import current as C


class CurrentScanProtocolTests(unittest.TestCase):
    def test_explicit_full_commit_is_required(self):
        args = ["--source", "/source", "--out", "/output", "--cpu", "0", "--cpp", "clang++-20"]
        with self.assertRaises(SystemExit):
            C.arguments(args)
        self.assertEqual(C.arguments(args + ["--commit", "a" * 40]).commit, "a" * 40)
        for value in ("HEAD", "7877bdf", "A" * 40, "a" * 39, "../source"):
            with self.subTest(value=value), self.assertRaises(argparse.ArgumentTypeError):
                C.run_plan.exact_commit(value)

    def test_original_installation_and_full_protocol_functions_are_preserved(self):
        # Parent 7877bdf: preserve the historical producer/install/recheck and
        # the complete arm, flags, workload, guard and balanced-order functions.
        expected = {
            "experiments/hia_scan_release/qualify.py": {
                "execute": "91420a0a30b44074d78818d583f2ab8db403f669c83d55d69b491fda27cdde6c",
                "installed": "53010f6e2506a4127cfb6e725598a943e5bba8aa6d5482d88db1cd825b2e4bb4",
                "subject": "618c9907e750e51aedf45bd4f98a148b0c99238bb87383fc14c3eeebf18f6ebd",
                "verify": "94fa6313698337a48c78b606153d84575d2c0aed3f0c916c94f3d2b09a2012fd"},
            "benchmarks/hia_source_scan_x86_simd/run.py": {
                "build": "905c9b3d0c3e9e76174a1508f81787e7a2a2ff7a8b0f7968353e15b04f912ad5",
                "detect": "0f94e253a9acfa9f07db2f615df709af1e50711de782c388d30316297a066537",
                "guards": "7a2223c651008f738833228a2baa6327cf6390b2ada2f931c096f7e04a5f842b",
                "loaded": "fdde1a39adbc6d313849cc39f24920043d2c4d45996aea407451f206ec7b30f9",
                "schedule": "4d5b16ab1af8055985dab4bd3ec1493d444c43e8288e121b3c3dc7a91520a3ca"},
            "benchmarks/hia_source_scan_plan/run_plan.py": {
                "extra_controls": "3f705032f3dca9b755b66612dc5c4711afb406f12870b6caaec2153f733e826b"},
        }
        for name, functions in expected.items():
            source = (C.ROOT / name).read_text()
            actual = {node.name: sha256(ast.get_source_segment(source, node).encode()).hexdigest()
                      for node in ast.parse(source).body if isinstance(node, ast.FunctionDef)
                      and node.name in functions}
            self.assertEqual(actual, functions)

    def test_every_selected_pointer_must_be_from_the_installed_handle(self):
        signature = ct.CFUNCTYPE(ct.c_uint64, ct.c_void_p, ct.c_uint64)
        installed = signature(lambda data, size: size)
        other_image = signature(lambda data, size: size)
        work = Path("/current-output")
        library = SimpleNamespace(_name=str(work / "installed/avx2.so"), count_lf=installed)
        options = (work, ["avx2"], {("avx2", "count_lf"): installed}, {"avx2": library}, ["count_lf"])
        result = C.installed_entries(*options)
        self.assertEqual(result["avx2/count_lf"]["address"], ct.cast(installed, ct.c_void_p).value)
        with self.assertRaisesRegex(ValueError, "not the installed function"):
            C.installed_entries(work, ["avx2"], {("avx2", "count_lf"): other_image},
                                {"avx2": library}, ["count_lf"])
        with self.assertRaisesRegex(ValueError, "incomplete installed ISA set"):
            C.installed_entries(work, ["avx2", "sse2"], options[2], options[3], ["count_lf"])
        library._name = str(work / "release/avx2.so")
        with self.assertRaisesRegex(ValueError, "not the installed library"):
            C.installed_entries(*options)


class CurrentScanCheckoutTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="hia-installed-scan-")
        self.addCleanup(temp.cleanup)
        self.parent = Path(temp.name)
        self.root, self.work = self.parent / "source", self.parent / "output"
        driver = self.root / "benchmarks/hia_source_scan_plan"
        driver.mkdir(parents=True)
        (driver / "run_plan.py").write_text("# source identity fixture\n")
        (self.root / "ordinary.txt").write_text("original\n")
        (self.root / ".gitignore").write_text("ignored.bin\n")
        overrides = {"GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE",
                     "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES"}
        env = {k: v for k, v in os.environ.items() if not k.startswith("HEPTA_HIA_") and k not in overrides}
        for context in (patch.dict(os.environ, env, clear=True), patch.object(C, "ROOT", self.root),
                        patch.object(C.run_plan, "HERE", driver), patch.object(C.platform, "system", return_value="Linux"),
                        patch.object(C.platform, "machine", return_value="x86_64")):
            context.start()
            self.addCleanup(context.stop)
        self.git("init", "--quiet")
        self.git("add", ".")
        self.git("-c", "user.name=Source control", "-c", "user.email=fixture@example.invalid",
                 "commit", "--quiet", "-m", "nonexecuting fixture")
        self.commit = self.git("rev-parse", "HEAD").strip()

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.root), *args], text=True,
                                       stderr=subprocess.PIPE, timeout=30)

    def admit(self):
        return C.admit(self.root, self.work, self.commit)

    def test_actual_own_checkout_commit_and_tree(self):
        self.assertEqual(self.admit(), {"root": str(self.root), "commit": self.commit,
                                       "tree": self.git("rev-parse", "HEAD^{tree}").strip(),
                                       "historical_profile": False})
        self.assertFalse(self.work.exists())

    def test_wrong_commit_refuses_before_output_or_cpu_selection(self):
        with patch.object(C.os, "sched_setaffinity") as affinity:
            with self.assertRaisesRegex(ValueError, "source commit mismatch"):
                C.main(["--source", str(self.root), "--out", str(self.work), "--commit", "0" * 40,
                        "--cpu", "0", "--cpp", "clang++-20"])
        affinity.assert_not_called()
        self.assertFalse(self.work.exists())

    def test_separate_producer_or_internal_output_refuses(self):
        for root, work in ((self.parent, self.work), (self.root, self.root / "output")):
            with self.subTest(root=root, work=work), self.assertRaisesRegex(ValueError, "own checkout"):
                C.admit(root, work, self.commit)

    def test_tracked_untracked_and_ignored_changes_refuse(self):
        path = self.root / "ordinary.txt"
        path.write_text("changed\n")
        with self.assertRaisesRegex(ValueError, "clean"):
            self.admit()
        path.write_text("original\n")
        for name in ("new.py", "ignored.bin"):
            path = self.root / name
            path.write_text("unadmitted\n")
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "clean"):
                self.admit()
            path.unlink()
        self.admit()

    def test_hidden_index_or_ambient_selected_producer_refuses(self):
        for flag, clear in (("--assume-unchanged", "--no-assume-unchanged"),
                            ("--skip-worktree", "--no-skip-worktree")):
            self.git("update-index", flag, "ordinary.txt")
            with self.subTest(flag=flag), self.assertRaisesRegex(ValueError, "hidden index flags"):
                self.admit()
            self.git("update-index", clear, "ordinary.txt")
        for key in ("HEPTA_HIA_MACHINE_ENCODING_MANIFEST", "GIT_INDEX_FILE"):
            with self.subTest(key=key), patch.dict(os.environ, {key: "/untrusted/selection"}):
                with self.assertRaises(ValueError):
                    self.admit()


if __name__ == "__main__":
    unittest.main()
