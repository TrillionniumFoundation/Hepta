"""Retain both custody predecessors and check the exact three-input VM extension."""
from contextlib import redirect_stdout
from pathlib import Path
import io
import json
import subprocess
import sys
import tempfile
import unittest
from tools import capture_hia_native_source_manifest as old
from tools import capture_hia_front_word_c2_source_manifest as selected
from tools import hia_front_word_c2_profile as current
from tests.hia_front_word_c2_retained_scope import scope

ROOT = Path(__file__).resolve().parents[1]
AUTHORITY = "docs/HIA_NATIVE_SOURCE_AUTHORITY.json"
CURRENT_RAW = (ROOT / AUTHORITY).read_bytes()
_retained = scope("front_capture")
RetainedCommonManifestTests = _retained["RetainedCommonManifestTests"]
RetainedFrontendSourceCaptureTests = _retained["CurrentFrontendC2SourceCaptureTests"]


class CombinedFrontendWordC2SourceCaptureTests(unittest.TestCase):
    def setUp(self):
        self.helper = RetainedCommonManifestTests("test_original_default_domain_and_report_shape_are_retained")

    def command(self, source, head, tree, output, profile=selected.PROFILE,
                tool="capture_hia_front_word_c2_source_manifest.py"):
        argv = [sys.executable, "-I", "-B", str(ROOT / "tools" / tool), "--source", str(source),
                "--expected-head", head, "--expected-tree", tree, "--output", str(output)]
        if profile is not None:
            argv += ["--authority-profile", profile]
        return subprocess.run(argv, capture_output=True, timeout=30)

    def test_explicit_cli_captures_every_1910_committed_file(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            source, head, tree = self.helper.fixture(root, CURRENT_RAW)
            output = root / "captured"
            result = self.command(source, head, tree, output)
            self.assertEqual(result.returncode, 0, result.stderr.decode())
            self.assertEqual(result.stderr, b"")
            self.assertEqual(json.loads(result.stdout)["source_count"], 1910)
            report = self.helper.check_complete_result(source, output, 1910)
            self.assertEqual(report["authority_profile"], {"name": selected.PROFILE, "paths": 1910,
                             "complete_authority": old.pin(CURRENT_RAW)})

    def test_new_authority_requires_new_caller_and_explicit_profile(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            source, head, tree = self.helper.fixture(root, CURRENT_RAW)
            combinations = [("capture_hia_front_word_c2_source_manifest.py", profile) for profile in
                            (None, old.RETAINED_AUTHORITY_PROFILE, old.COMMON_AUTHORITY_PROFILE)]
            combinations.append(("capture_hia_native_source_manifest.py", old.COMMON_AUTHORITY_PROFILE))
            combinations.append(("capture_hia_front_inline_c2_source_manifest.py", "inline-read-c2-1907"))
            for index, (tool, profile) in enumerate(combinations):
                output = root / ("refused-" + str(index))
                with self.subTest(tool=tool, profile=profile):
                    self.assertNotEqual(self.command(source, head, tree, output, profile, tool).returncode, 0)
                    self.assertFalse(output.exists())

    def test_current_authority_and_hidden_physical_changes_are_refused(self):
        partial = json.loads(CURRENT_RAW)
        partial["paths"].remove(current.EXTRA_SOURCES[0])
        renamed = json.loads(CURRENT_RAW)
        renamed["paths"][renamed["paths"].index(current.EXTRA_SOURCES[0])] += ".substitute"
        cases = [CURRENT_RAW + b"\n", current.inverse_authority(CURRENT_RAW),
                 *((json.dumps(value, indent=2) + "\n").encode() for value in (partial, renamed))]
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            source, _, _ = self.helper.fixture(root, CURRENT_RAW)
            for index, raw in enumerate(cases):
                (source / AUTHORITY).write_bytes(raw)
                head, tree = self.helper.commit(source)
                output = root / ("bad-authority-" + str(index))
                with self.subTest(index=index), redirect_stdout(io.StringIO()), self.assertRaises(ValueError):
                    selected.capture(source, head, tree, output, authority_profile=selected.PROFILE)
                self.assertFalse(output.exists())
            (source / AUTHORITY).write_bytes(CURRENT_RAW)
            head, tree = self.helper.commit(source)
            name = current.EXTRA_SOURCES[0]
            self.helper.git(source, "update-index", "--assume-unchanged", name)
            (source / name).write_bytes(b"different physical frontend input\n")
            self.assertEqual(self.helper.git(source, "status", "--porcelain=v1", "--untracked-files=no"), b"")
            output = root / "hidden-refused"
            with redirect_stdout(io.StringIO()), self.assertRaisesRegex(
                    ValueError, "source file bytes differ from selected Git blob"):
                selected.capture(source, head, tree, output, authority_profile=selected.PROFILE)
            self.assertFalse(output.exists())

    def test_original_capture_globals_and_all_prior_domains_remain_exact(self):
        before = dict(vars(old))
        function = selected.capture_function()
        self.assertEqual(vars(old), before)
        self.assertIsNot(function.__globals__, vars(old))
        self.assertEqual({key for key in before if function.__globals__[key] is not before[key]},
                         {"capture", "selected_authority_paths", "COMMON_AUTHORITY_PROFILE"})
        self.assertEqual(selected.selected_authority_paths(CURRENT_RAW, selected.PROFILE),
                         json.loads(CURRENT_RAW)["paths"])
        inverse = current.complete_common_authority(CURRENT_RAW)
        self.assertEqual(old.selected_authority_paths(inverse, old.COMMON_AUTHORITY_PROFILE),
                         json.loads(inverse)["paths"])
        with self.assertRaises(ValueError):
            selected.selected_authority_paths(CURRENT_RAW, old.COMMON_AUTHORITY_PROFILE)

    def test_preparation_caller_rejects_implicit_or_other_frontend_selection(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            common = [sys.executable, "-I", "-B", str(ROOT / "tools/hia_native_front_word_c2_prepare.py"),
                      "--source", str(ROOT), "--base", "2a03549ad6e9a6bf616a182b3888d10bdb2e134b",
                      "--preseed", str(root / "absent")]
            cases = [[], ["--frontend-vm-profile", "original"],
                     ["--frontend-vm-profile", "inline-read-v1"],
                     ["--reference-vm-profile", "guarded-word-v1"]]
            for index, extra in enumerate(cases):
                output = root / ("no-publication-" + str(index))
                result = subprocess.run([*common, "--output", str(output), *extra], capture_output=True, timeout=30)
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
