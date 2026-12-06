"""Run all original custody controls and real Git capture of the new authority."""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from tools import capture_hia_front_word_c2_service_source_manifest as selected
from tools import capture_hia_front_word_c2_source_manifest as prior
from tools import hia_front_word_c2_service_profile as current
from tests.hia_service_source_retained_scope import scope

ROOT = Path(__file__).resolve().parents[1]
_retained = scope("capture")
RetainedCommonManifestTests = _retained["RetainedCommonManifestTests"]
RetainedFrontendSourceCaptureTests = _retained["RetainedFrontendSourceCaptureTests"]
CombinedFrontendWordC2SourceCaptureTests = _retained["CombinedFrontendWordC2SourceCaptureTests"]


class ServiceSourceCaptureTests(unittest.TestCase):
    def setUp(self):
        self.helper = RetainedCommonManifestTests("test_original_default_domain_and_report_shape_are_retained")
        self.raw = (ROOT / current.AUTHORITY).read_bytes()

    def test_actual_cli_captures_all_1911_git_blobs_and_exact_authority(self):
        with tempfile.TemporaryDirectory(prefix="hia-service-source-") as temporary:
            base = Path(temporary).resolve()
            source, head, tree = self.helper.fixture(base, self.raw)
            output = base / "capture"
            result = subprocess.run([sys.executable, "-I", "-B",
                str(ROOT / "tools/capture_hia_front_word_c2_service_source_manifest.py"),
                "--source", str(source), "--expected-head", head, "--expected-tree", tree,
                "--output", str(output), "--authority-profile", selected.PROFILE],
                capture_output=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr.decode())
            self.assertEqual(result.stderr, b"")
            report = self.helper.check_complete_result(source, output, 1911)
            self.assertEqual(report["authority_profile"], {"name": selected.PROFILE, "paths": 1911,
                "complete_authority": dict(zip(("bytes", "sha256"), current.AUTHORITY_PIN))})
            self.assertIn(current.SERVICE, [row["path"] for row in report["files"]])

    def test_each_profile_refuses_the_other_domain_and_unknown_profile(self):
        old = current.inverse_authority(self.raw)
        self.assertEqual(len(prior.selected_authority_paths(old, prior.PROFILE)), 1910)
        for tool, raw, profile in ((prior, self.raw, prior.PROFILE),
                                   (selected, old, selected.PROFILE),
                                   (selected, self.raw, prior.PROFILE),
                                   (selected, self.raw, "current")):
            with self.subTest(tool=tool.__name__, profile=profile), self.assertRaises(ValueError):
                tool.selected_authority_paths(raw, profile)

    def test_missing_service_and_hidden_changed_service_fail_without_publication(self):
        with tempfile.TemporaryDirectory(prefix="hia-service-refusals-") as temporary:
            base = Path(temporary).resolve()
            source, head, tree = self.helper.fixture(base, self.raw)
            service = source / current.SERVICE
            old = service.read_bytes()
            self.helper.git(source, "update-index", "--assume-unchanged", current.SERVICE)
            service.write_bytes(b"uncommitted physical service implementation\n")
            self.assertEqual(self.helper.git(source, "status", "--porcelain=v1", "--untracked-files=no"), b"")
            output = base / "hidden-refused"
            with redirect_stdout(io.StringIO()), self.assertRaisesRegex(ValueError, "source file bytes differ"):
                selected.capture(source, head, tree, output, authority_profile=selected.PROFILE)
            self.assertFalse(output.exists())
            service.write_bytes(old)
            self.helper.git(source, "update-index", "--no-assume-unchanged", current.SERVICE)
            service.unlink()
            head, tree = self.helper.commit(source)
            output = base / "missing-refused"
            with redirect_stdout(io.StringIO()), self.assertRaises((ValueError, FileNotFoundError)):
                selected.capture(source, head, tree, output, authority_profile=selected.PROFILE)
            self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
