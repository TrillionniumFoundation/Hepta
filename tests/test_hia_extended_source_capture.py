"""Real committed current 1918 custody, including all seven added inputs."""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest

from tools import capture_hia_front_word_c2_extended_source_manifest as selected
from tools import capture_hia_front_word_c2_service_source_manifest as prior
from tools import hia_front_word_c2_extended_profile as current
from tests import hia_front_word_c2_retained_scope as original_scope

ROOT = Path(__file__).resolve().parents[1]
SCOPE_PIN = (5318, "ea50538b437f73fbe0a8a9a209ff6f1ac287ba690b93e7c6391a32f551dd264d")


def fixture_case():
    # Reuse only the original real-Git fixture and complete-result checker.
    # Its default old authority is recovered as data; every current invocation
    # below explicitly supplies the actual current 1918 bytes.
    c2 = current.prior.prior
    bindings = dict(vars(c2))
    bindings["complete_common_authority"] = lambda raw: c2.complete_common_authority(
        current.prior.inverse_authority(current.inverse_authority(raw)))
    before = dict(vars(original_scope))
    factory = current.retained_function(original_scope, "scope", SCOPE_PIN,
                                        {"current": SimpleNamespace(**bindings)})
    result = factory("common")
    current.require(vars(original_scope) == before, "original real-Git fixture globals changed")
    return result["NativeSourceManifestScopeTests"](
        "test_original_default_domain_and_report_shape_are_retained")


class ExtendedSourceCaptureTests(unittest.TestCase):
    def setUp(self):
        self.helper = fixture_case()
        self.raw = (ROOT / current.AUTHORITY).read_bytes()

    def test_actual_cli_reads_every_1918_git_blob_and_every_manifest_byte(self):
        with tempfile.TemporaryDirectory(prefix="hia-extended-source-") as temporary:
            base = Path(temporary).resolve()
            source, head, tree = self.helper.fixture(base, self.raw)
            output = base / "captured"
            result = subprocess.run([sys.executable, "-I", "-B",
                str(ROOT / "tools/capture_hia_front_word_c2_extended_source_manifest.py"),
                "--source", str(source), "--expected-head", head, "--expected-tree", tree,
                "--output", str(output), "--authority-profile", selected.PROFILE],
                capture_output=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr.decode())
            self.assertEqual(result.stderr, b"")
            self.assertEqual(json.loads(result.stdout)["source_count"], 1918)
            report = self.helper.check_complete_result(source, output, 1918)
            self.assertEqual(report["authority_profile"], {"name": selected.PROFILE, "paths": 1918,
                "complete_authority": dict(zip(("bytes", "sha256"), current.AUTHORITY_PIN))})
            self.assertEqual([r["path"] for r in report["files"]], json.loads(self.raw)["paths"])
            self.assertTrue(set(current.ADDITIONS) <= {r["path"] for r in report["files"]})

    def test_old_current_and_unknown_profiles_are_never_interchangeable(self):
        old = current.inverse_authority(self.raw)
        self.assertEqual(len(prior.selected_authority_paths(old, prior.PROFILE)), 1911)
        self.assertEqual(selected.selected_authority_paths(self.raw, selected.PROFILE), json.loads(self.raw)["paths"])
        for tool, raw, profile in ((prior, self.raw, prior.PROFILE),
                                   (selected, old, selected.PROFILE),
                                   (selected, self.raw, prior.PROFILE),
                                   (selected, self.raw, "current"),
                                   (selected, self.raw, None)):
            with self.subTest(tool=tool.__name__, profile=profile), self.assertRaises(ValueError):
                tool.selected_authority_paths(raw, profile)

    def test_each_added_and_old_member_hidden_byte_drift_is_refused_before_publication(self):
        with tempfile.TemporaryDirectory(prefix="hia-extended-drift-") as temporary:
            base = Path(temporary).resolve()
            source, head, tree = self.helper.fixture(base, self.raw)
            for index, name in enumerate((*current.ADDITIONS, current.prior.SERVICE)):
                path = source / name
                original = path.read_bytes()
                self.helper.git(source, "update-index", "--assume-unchanged", name)
                try:
                    path.write_bytes(original + b"uncommitted bytes\n")
                    self.assertEqual(self.helper.git(source, "status", "--porcelain=v1", "--untracked-files=no"), b"")
                    output = base / ("refused-" + str(index))
                    with redirect_stdout(io.StringIO()), self.assertRaisesRegex(ValueError, "source file bytes differ"):
                        selected.capture(source, head, tree, output, authority_profile=selected.PROFILE)
                    self.assertFalse(output.exists())
                finally:
                    path.write_bytes(original)
                    self.helper.git(source, "update-index", "--no-assume-unchanged", name)
                self.assertEqual(path.read_bytes(), original)

    def test_each_added_and_old_member_missing_from_commit_is_refused(self):
        with tempfile.TemporaryDirectory(prefix="hia-extended-missing-") as temporary:
            base = Path(temporary).resolve()
            source, _, _ = self.helper.fixture(base, self.raw)
            for index, name in enumerate((*current.ADDITIONS, current.prior.SERVICE)):
                path = source / name
                original = path.read_bytes()
                path.unlink()
                try:
                    head, tree = self.helper.commit(source)
                    output = base / ("refused-" + str(index))
                    with redirect_stdout(io.StringIO()), self.assertRaises((ValueError, FileNotFoundError)):
                        selected.capture(source, head, tree, output, authority_profile=selected.PROFILE)
                    self.assertFalse(output.exists())
                finally:
                    path.write_bytes(original)
                    self.helper.commit(source)
                self.assertEqual(path.read_bytes(), original)

    def test_current_cli_failure_propagates_and_creates_no_output_for_wrong_selection(self):
        with tempfile.TemporaryDirectory(prefix="hia-extended-profile-refusal-") as temporary:
            base = Path(temporary).resolve()
            source, head, tree = self.helper.fixture(base, self.raw)
            for index, profile in enumerate((prior.PROFILE, "current", None)):
                output = base / ("refused-" + str(index))
                command = [sys.executable, "-I", "-B",
                    str(ROOT / "tools/capture_hia_front_word_c2_extended_source_manifest.py"),
                    "--source", str(source), "--expected-head", head, "--expected-tree", tree,
                    "--output", str(output)]
                if profile is not None:
                    command += ["--authority-profile", profile]
                result = subprocess.run(command, capture_output=True, timeout=30)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, b"")
                self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
