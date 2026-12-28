"""Current-source admission and retention controls, without native speed claims."""
import argparse
import ast
import copy
from collections import Counter
from hashlib import sha256
from itertools import permutations
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest import mock

from experiments.hia_state_workloads import measure_current as M
from experiments.hia_state_workloads import audit_current as A


class WorkloadProtocolTests(unittest.TestCase):
    def test_historical_six_source_witnesses_remain_exact(self):
        old = json.loads((M.HERE / "results.json").read_bytes())
        self.assertEqual(M.sources(), old["sources"])
        self.assertEqual(M.original.COMMIT, "0833b58fbced0cbeac2c45b3349ad9474f9aa81d")
        self.assertEqual(M.original.TREE, "d92769721a294831243b315194c05d2e5cf61d43")

    def test_original_native_build_controls_sampling_and_oracles_are_reused(self):
        for name in ("artifacts", "build", "controls", "direct_build", "order",
                     "reject_bad_references", "sample", "sources", "datasets"):
            with self.subTest(function=name):
                self.assertIs(getattr(M, name), getattr(M.original, name))
        self.assertEqual(M.ARMS, ("hia", "rust", "cpp"))
        self.assertEqual(Counter(map(tuple, M.order())), {row: 4 for row in permutations(M.ARMS)})

    def test_complete_measured_loop_is_the_original_ast(self):
        def loop(path):
            tree = ast.parse(path.read_bytes())
            run = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "run")
            return next(n for n in ast.walk(run) if isinstance(n, ast.For)
                        and isinstance(n.target, ast.Tuple)
                        and any(isinstance(v, ast.Name) and v.id == "round_id" for v in n.target.elts))
        self.assertEqual(ast.dump(loop(M.HERE / "measure.py"), include_attributes=False),
                         ast.dump(loop(Path(M.__file__)), include_attributes=False))

    def test_commit_is_explicit_complete_lowercase_identity(self):
        self.assertEqual(M.exact_commit("a" * 40), "a" * 40)
        for invalid in ("HEAD", "fc5e109", "A" * 40, "a" * 39, "a" * 41, "../source", 123, None):
            with self.subTest(value=invalid), self.assertRaises(argparse.ArgumentTypeError):
                M.exact_commit(invalid)

    def observation_fixture(self):
        # Unit control only: retained historical real samples exercise the
        # selected audit body. This is never published as a current native run.
        row = json.loads((M.HERE / "results.json").read_bytes())
        identity = {"root": str(M.HERE.parents[1]), "commit": row["commit"], "tree": row["tree"]}
        row.update(schema="hepta.workloads.direct-current.v1", status="PASS", source_checkout=identity,
                   entry=M.entry_identity(), artifact_directory="artifacts")
        return row, identity, copy.deepcopy(row["datasets"])

    def test_current_audit_retains_all_original_observation_checks(self):
        row, identity, expected = self.observation_fixture()
        records = A.audit(row, identity, expected)
        self.assertEqual(sum(len(values) for values in records.values()), 144)
        changes = (
            lambda value: value["runs"].pop(),
            lambda value: value["runs"][0][3].__setitem__(-1, 0),
            lambda value: value["runs"][1].__setitem__(3, {"failure": "timeout"}),
            lambda value: value["negative_controls"].pop(),
            lambda value: value["build"]["direct"]["claims"].update(fallback_used=True),
            lambda value: value["controls"]["rust"].update(calls=1067),
            lambda value: value["datasets"]["histogram"].update(bytes=1),
            lambda value: value["source_checkout"].update(commit="0" * 40),
            lambda value: value["entry"].update(sha256="0" * 64),
        )
        for index, change in enumerate(changes):
            altered = copy.deepcopy(row)
            change(altered)
            with self.subTest(mutation=index), self.assertRaises(ValueError):
                A.audit(altered, identity, expected)

    def test_current_audit_requires_independent_complete_dataset_receipts(self):
        row, identity, expected = self.observation_fixture()
        expected["json_marks"]["reference_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "complete current data oracle"):
            A.audit(row, identity, expected)


class WorkloadCheckoutTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="hia-state-source-")
        self.addCleanup(temp.cleanup)
        self.parent = Path(temp.name)
        self.root = self.parent / "source"
        self.driver = self.root / "experiments/hia_state_workloads"
        self.driver.mkdir(parents=True)
        for name in (*M.sources(), "measure_current.py", "audit.py", "results.json"):
            shutil.copyfile(M.HERE / name, self.driver / name)
        (self.root / "ordinary.txt").write_text("original\n")
        (self.root / ".gitignore").write_text("ignored.bin\n")
        excluded = {"GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE",
                    "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES"}
        env = {k: v for k, v in os.environ.items() if k not in excluded and not k.startswith("HEPTA_HIA_")}
        patch = mock.patch.dict(os.environ, env, clear=True)
        patch.start(); self.addCleanup(patch.stop)
        self.git("init", "--quiet")
        self.git("add", ".")
        self.git("-c", "user.name=Source control", "-c", "user.email=fixture@example.invalid",
                 "commit", "--quiet", "-m", "nonexecuting admission fixture")
        self.commit = self.git("rev-parse", "HEAD").strip()
        self.tree = self.git("rev-parse", "HEAD^{tree}").strip()
        for module in (M, M.original):
            patch = mock.patch.object(module, "HERE", self.driver)
            patch.start(); self.addCleanup(patch.stop)

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.root), *args], text=True,
                                       stderr=subprocess.PIPE, timeout=30)

    def identity(self):
        return M.source_identity(self.root, self.commit)

    def test_real_clean_commit_and_tree_are_bound(self):
        self.assertEqual(self.identity(), {"root": str(self.root), "commit": self.commit, "tree": self.tree})

    def test_wrong_commit_refuses_before_compiler_snapshot_or_output(self):
        output = self.parent / "output"
        with mock.patch.object(M, "build") as build, mock.patch.object(M, "snapshot") as snapshot:
            with self.assertRaisesRegex(ValueError, "exact requested source commit"):
                M.run(self.root, output, "0" * 40)
        build.assert_not_called(); snapshot.assert_not_called()
        self.assertFalse(output.exists())

    def test_source_subdirectory_or_foreign_entry_refuses(self):
        with self.assertRaisesRegex(ValueError, "belongs to selected source"):
            M.source_identity(self.driver, self.commit)
        with mock.patch.object(M, "HERE", self.parent / "elsewhere"), self.assertRaises(ValueError):
            self.identity()

    def test_modified_untracked_and_ignored_files_refuse(self):
        ordinary = self.root / "ordinary.txt"
        ordinary.write_text("changed\n")
        with self.assertRaisesRegex(ValueError, "clean"):
            self.identity()
        ordinary.write_text("original\n")
        for name in ("untracked.py", "ignored.bin"):
            path = self.root / name
            path.write_text("not a declared input\n")
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "clean"):
                self.identity()
            path.unlink()
        self.identity()

    def test_index_flags_cannot_hide_working_bytes(self):
        for select, clear in (("--assume-unchanged", "--no-assume-unchanged"),
                              ("--skip-worktree", "--no-skip-worktree")):
            self.git("update-index", select, "ordinary.txt")
            with self.subTest(flag=select), self.assertRaisesRegex(ValueError, "flags"):
                self.identity()
            self.git("update-index", clear, "ordinary.txt")

    def test_new_commit_cannot_rename_a_changed_workload_into_the_original_protocol(self):
        path = self.driver / "tasks.cpp"
        path.write_bytes(path.read_bytes() + b"\n// changed workload witness\n")
        self.git("add", ".")
        self.git("-c", "user.name=Source control", "-c", "user.email=fixture@example.invalid",
                 "commit", "--quiet", "-m", "changed workload control")
        changed = self.git("rev-parse", "HEAD").strip()
        with self.assertRaisesRegex(ValueError, "original workload source witnesses"):
            M.source_identity(self.root, changed)

    def test_git_replace_cannot_redefine_the_requested_commit(self):
        replacement = self.git("-c", "user.name=Source control", "-c", "user.email=fixture@example.invalid",
                               "commit-tree", self.tree, "-m", "replacement object").strip()
        self.git("replace", self.commit, replacement)
        with self.assertRaisesRegex(ValueError, "replacement objects"):
            self.identity()

    def test_ambient_git_or_hia_selector_refuses(self):
        for key in ("GIT_INDEX_FILE", "HEPTA_HIA_MACHINE_ENCODING_MANIFEST"):
            with self.subTest(key=key), mock.patch.dict(os.environ, {key: "/foreign/source"}), self.assertRaises(ValueError):
                self.identity()

    def test_failed_build_retains_partial_artifact_and_no_fake_samples(self):
        output = self.parent / "failure-evidence"
        def fail(root, work):
            self.assertEqual(root, self.root)
            (work / "partial.o").write_bytes(b"retained partial build control")
            raise RuntimeError("controlled pre-measurement failure")
        with mock.patch.object(M, "snapshot", return_value={"ordinary.txt": "fixture"}), \
                mock.patch.object(M, "build", side_effect=fail), mock.patch.object(M, "sample") as sample:
            with self.assertRaisesRegex(RuntimeError, "controlled pre-measurement failure"):
                M.run(self.root, output, self.commit)
        report = json.loads((output / "results.json").read_bytes())
        self.assertEqual(report["status"], "FAIL")
        self.assertEqual(report["phase"], "build")
        self.assertEqual(report["runs"], [])
        self.assertEqual(report["commit"], self.commit)
        self.assertEqual((output / "artifacts/partial.o").read_bytes(), b"retained partial build control")
        self.assertNotIn("post_run_verified", report)
        sample.assert_not_called()

    def test_original_output_directory_cannot_be_overwritten(self):
        output = self.parent / "previous"
        output.mkdir()
        (output / "kept").write_bytes(b"original evidence")
        with mock.patch.object(M, "snapshot", return_value={}), mock.patch.object(M, "build") as build:
            with self.assertRaises(FileExistsError):
                M.run(self.root, output, self.commit)
        self.assertEqual((output / "kept").read_bytes(), b"original evidence")
        build.assert_not_called()


if __name__ == "__main__":
    unittest.main()
