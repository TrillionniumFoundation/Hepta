"""Light, non-native negative controls for the independent observer boundary."""
from pathlib import Path
import importlib.util
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).absolute().parent
BUNDLE = ROOT / "post-cold-observer-7d"
GIT = ROOT / "git-tree-7dffa867.json"
SPEC = importlib.util.spec_from_file_location("post_cold_observer_under_test", BUNDLE / "post_cold_observer.py")
OBSERVER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(OBSERVER)


class ObserverInputBoundary(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="post-cold-reader-negative-", dir=ROOT)
        self.folder = Path(self.temp.name)
        self.bundle = self.folder / "observer"
        shutil.copytree(BUNDLE, self.bundle)
        self.git = self.folder / "git.json"
        shutil.copyfile(GIT, self.git)

    def tearDown(self):
        self.temp.cleanup()

    def load(self):
        with patch("subprocess.Popen", side_effect=AssertionError("No process may execute in this static check")):
            return OBSERVER.fixed_inputs(self.bundle, self.git)

    def reject_changed(self, filename):
        path = self.bundle / filename
        raw = path.read_bytes()
        path.write_bytes(raw + b"\n")
        with self.assertRaises(AssertionError):
            self.load()

    def test_exact_frozen_inputs_admit_without_starting_a_process(self):
        profile, _, git, _, _, audit, _ = self.load()
        self.assertEqual((profile["head"], profile["tree"]), (OBSERVER.HEAD, OBSERVER.TREE))
        self.assertEqual(len(git["files"]), 9501)
        self.assertEqual({k: v["assertion_count"] for k, v in audit["blocks"].items()}, {"run": 4, "cold": 31, "post": 38})
        self.assertTrue(audit["reverse_tail_ast_identical"])
        self.assertFalse(audit["original_main_executed"])

    def test_profile_additional_newline_is_rejected(self):
        self.reject_changed("fixed-inputs.json")

    def test_original_chain_additional_newline_is_rejected(self):
        self.reject_changed("original_hia_native_cold_chain.py")

    def test_original_constructor_additional_newline_is_rejected(self):
        self.reject_changed("original_hia_native_cold_construct.py")

    def test_post_plan_additional_newline_is_rejected(self):
        self.reject_changed("post-build-plan.json")

    def test_pre_plan_additional_newline_is_rejected(self):
        self.reject_changed("pre-build-plan.json")

    def test_git_manifest_additional_newline_is_rejected(self):
        self.git.write_bytes(self.git.read_bytes() + b"\n")
        with self.assertRaises(AssertionError):
            self.load()

    def test_deleted_cold_assertion_is_rejected_before_reuse(self):
        path = self.bundle / "original_hia_native_cold_chain.py"
        original = path.read_bytes()
        target = b'        assert len(catalog) == len(result["phases"]) == 60\n'
        self.assertEqual(original.count(target), 1)
        path.write_bytes(original.replace(target, b""))
        with self.assertRaises(AssertionError):
            self.load()

    def test_symlink_reader_is_rejected_even_with_identical_bytes(self):
        path = self.bundle / "original_hia_native_cold_chain.py"
        path.unlink()
        path.symlink_to(BUNDLE / path.name)
        with self.assertRaises(AssertionError):
            self.load()

    def test_hardlinked_reader_is_rejected_even_with_identical_bytes(self):
        path = self.bundle / "original_hia_native_cold_chain.py"
        other = self.folder / "alias.py"
        other.hardlink_to(path)
        with self.assertRaises(AssertionError):
            self.load()

    def test_unexpected_bootstrap_argument_shape_is_rejected(self):
        raw = (BUNDLE / "original_hia_native_cold_chain.py").read_bytes()
        target = b'args.build / "bootstrap"'
        self.assertEqual(raw.count(target), 1)
        with self.assertRaises(AssertionError):
            OBSERVER.extract_original(raw.replace(target, b'args.build / "other"'), "mutated-only-for-negative-control.py")

    def test_optimized_python_is_rejected_before_any_native_task(self):
        process = subprocess.run([sys.executable, "-O", "-B", str(BUNDLE / "post_cold_observer.py"),
                                  "--check-reuse-only", "--git-manifest", str(GIT)], capture_output=True, timeout=10)
        self.assertNotEqual(process.returncode, 0)
        self.assertIn(b"Assertions must remain enabled", process.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
