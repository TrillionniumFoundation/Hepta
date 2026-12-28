"""Source admission controls; these tests do not measure or qualify native speed."""
import argparse
import ast
from collections import Counter
from hashlib import sha256
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest import mock

from benchmarks.hia_source_scan_plan import run_plan as P

HISTORICAL = "f94386a753e5812a18f73afab68d749010ac271d"


class SourceScanProtocolTests(unittest.TestCase):
    def test_default_is_frozen_and_explicit_pin_requires_full_lowercase_id(self):
        args = ["--source", "/source", "--out", "/output", "--cpu", "0"]
        self.assertEqual(P.arguments(args).commit, HISTORICAL)
        self.assertEqual(P.arguments(args + ["--commit", "a" * 40]).commit, "a" * 40)
        for invalid in ("HEAD", "59f7aaf", "A" * 40, "a" * 39, "a" * 41, "../source", "0" * 39 + "g"):
            with self.subTest(invalid=invalid), self.assertRaises(argparse.ArgumentTypeError):
                P.exact_commit(invalid)

    def test_all_original_arms_and_williams_positions_and_adjacencies_remain(self):
        arms = {"batch64", "plan64", "batch128", "plan128", "cpp", "rust", "cpp_native", "rust_native"}
        self.assertEqual(set(P.ARMS), arms)
        rows = P.schedule()
        self.assertEqual(len(rows), 112)
        self.assertTrue(all(len(row) == 8 and set(row) == arms for row in rows))
        for position in zip(*rows):
            self.assertEqual(Counter(position), {arm: 14 for arm in arms})
        self.assertEqual(Counter((a, b) for row in rows for a, b in zip(row, row[1:])),
                         {(a, b): 14 for a in arms for b in arms if a != b})

    def test_original_build_flags_plans_workload_controls_and_schedule_are_unchanged(self):
        # These source hashes are taken from parent 59f7aaf, before this CLI-only change.
        # They freeze the full old functions, not freshly chosen performance thresholds.
        expected = {
            "schedule": "e26232aa4ad275bec0cd53875eabf4d502ee9e041c5784e49d52de1168a32738",
            "build": "cf8b3b243cc73c8af43e9da3555d842f9250892134579bedad811550fd32684b",
            "extra_controls": "3f705032f3dca9b755b66612dc5c4711afb406f12870b6caaec2153f733e826b",
        }
        source = Path(P.__file__).read_text()
        tree = ast.parse(source)
        actual = {node.name: sha256(ast.get_source_segment(source, node).encode()).hexdigest()
                  for node in tree.body if isinstance(node, ast.FunctionDef) and node.name in expected}
        self.assertEqual(actual, expected)


class SourceScanCheckoutTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="hia-scan-source-")
        self.addCleanup(temp.cleanup)
        self.parent = Path(temp.name)
        self.root = self.parent / "source"
        self.root.mkdir()
        self.driver = self.root / "benchmarks/hia_source_scan_plan"
        self.driver.mkdir(parents=True)
        (self.driver / "run_plan.py").write_text("# nonexecuting source control fixture\n")
        (self.root / "ordinary.txt").write_text("original\n")
        (self.root / ".gitignore").write_text("ignored.bin\n")
        source_overrides = {"GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE",
                            "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES"}
        env = {k: v for k, v in os.environ.items()
               if not k.startswith("HEPTA_HIA_") and k not in source_overrides}
        self.env = mock.patch.dict(os.environ, env, clear=True)
        self.env.start()
        self.addCleanup(self.env.stop)
        self.git("init", "--quiet")
        self.git("add", ".")
        self.git("-c", "user.name=Source control", "-c", "user.email=fixture@example.invalid",
                 "commit", "--quiet", "-m", "nonexecuting fixture")
        self.commit = self.git("rev-parse", "HEAD").strip()
        self.tree = self.git("rev-parse", "HEAD^{tree}").strip()
        owned = mock.patch.object(P, "HERE", self.driver)
        owned.start()
        self.addCleanup(owned.stop)

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.root), *args], text=True,
                                       stderr=subprocess.PIPE, timeout=30)

    def identity(self):
        return P.source_identity(self.root, self.commit)

    def test_actual_clean_current_commit_and_tree_are_bound(self):
        result = self.identity()
        self.assertEqual(result, {"root": str(self.root), "commit": self.commit,
                                  "tree": self.tree, "historical_profile": False})
        self.assertEqual(result, self.identity())

    def test_wrong_commit_is_rejected_before_output_or_cpu_selection(self):
        output = self.parent / "output"
        with mock.patch.object(P.os, "sched_setaffinity") as affinity, mock.patch.object(P, "build") as build:
            with self.assertRaisesRegex(ValueError, "source commit mismatch"):
                P.main(["--source", str(self.root), "--commit", "0" * 40,
                        "--out", str(output), "--cpu", "0"])
        self.assertFalse(output.exists())
        affinity.assert_not_called()
        build.assert_not_called()

    def test_source_subdirectory_is_not_a_checkout(self):
        with self.assertRaisesRegex(ValueError, "actual Git checkout root"):
            P.source_identity(self.driver, self.commit)

    def test_current_commit_cannot_use_an_external_driver(self):
        with mock.patch.object(P, "HERE", self.parent / "external"), self.assertRaisesRegex(ValueError, "own source scan driver"):
            self.identity()

    def test_historical_profile_keeps_its_external_driver_contract(self):
        with mock.patch.object(P, "ROOT", self.commit), mock.patch.object(P, "HERE", self.parent / "historical"):
            self.assertTrue(self.identity()["historical_profile"])

    def test_modified_untracked_and_ignored_files_each_refuse(self):
        tracked = self.root / "ordinary.txt"
        tracked.write_text("changed\n")
        with self.assertRaisesRegex(ValueError, "clean"):
            self.identity()
        tracked.write_text("original\n")
        for name in ("untracked.py", "ignored.bin"):
            p = self.root / name
            p.write_text("not admitted\n")
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "clean"):
                self.identity()
            p.unlink()
        self.identity()

    def test_assume_unchanged_and_skip_worktree_cannot_hide_files(self):
        for flag, clear in (("--assume-unchanged", "--no-assume-unchanged"),
                            ("--skip-worktree", "--no-skip-worktree")):
            self.git("update-index", flag, "ordinary.txt")
            with self.subTest(flag=flag), self.assertRaisesRegex(ValueError, "hidden index flags"):
                self.identity()
            self.git("update-index", clear, "ordinary.txt")

    def test_selected_hia_helper_and_git_overrides_refuse(self):
        for key in ("HEPTA_HIA_MACHINE_ENCODING_MANIFEST", "GIT_INDEX_FILE"):
            with self.subTest(key=key), mock.patch.dict(os.environ, {key: "/untrusted/selection"}), self.assertRaises(ValueError):
                self.identity()

    def test_checkout_must_still_be_clean_at_final_observation(self):
        before = self.identity()
        (self.root / "late.py").write_text("changed during measurement\n")
        with self.assertRaisesRegex(ValueError, "clean"):
            self.identity()
        self.assertEqual(before["tree"], self.tree)


if __name__ == "__main__":
    unittest.main()
