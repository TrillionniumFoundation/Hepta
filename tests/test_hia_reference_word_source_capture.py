"""Full retained custody fixtures and explicit guarded-reference capture."""
from contextlib import redirect_stdout
from hashlib import sha256
from pathlib import Path
import ast
import copy
import io
import json
import subprocess
import sys
import tempfile
import unittest

from tools import capture_hia_native_source_manifest as old
from tools import capture_hia_reference_word_source_manifest as selected
from tools import hia_reference_word_cold_profile as current

ROOT = Path(__file__).resolve().parents[1]
AUTHORITY = "docs/HIA_NATIVE_SOURCE_AUTHORITY.json"
CURRENT_RAW = (ROOT / AUTHORITY).read_bytes()
RETAINED_SCOPE_PIN = (9515, "2be322b33edbbe713c424b46b78a7b0d36ff7f6727a74e63cd70ca430afa3dc8")


def retained_scope():
    """Run every original test method with its complete original authority."""
    path = ROOT / "tests/test_hia_native_source_manifest_scope.py"
    raw = path.read_bytes()
    current.require(current.pin(raw) == RETAINED_SCOPE_PIN, "complete retained source custody tests changed")
    original = ast.parse(raw)
    targets = [node for node in original.body if isinstance(node, ast.Assign)
               and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
               and node.targets[0].id == "COMMON_RAW"]
    expected = ast.parse("COMMON_RAW = (ROOT / AUTHORITY).read_bytes()").body[0]
    current.require(len(targets) == 1 and ast.dump(targets[0], include_attributes=False)
                    == ast.dump(expected, include_attributes=False), "retained fixture capture scope changed")
    changed = copy.deepcopy(original)
    at = original.body.index(targets[0])
    changed.body[at].value = ast.Call(func=ast.Name(id="_complete_authority_inverse", ctx=ast.Load()),
                                    args=[copy.deepcopy(targets[0].value)], keywords=[])
    inverse = copy.deepcopy(changed)
    inverse.body[at] = copy.deepcopy(targets[0])
    current.require(ast.dump(inverse, include_attributes=False) == ast.dump(original, include_attributes=False),
                    "complete retained custody test AST inverse differs")
    scope = {"__name__": "tests._reference_word_retained_capture_scope", "__file__": str(path),
             "_complete_authority_inverse": current.inverse_authority}
    exec(compile(ast.fix_missing_locations(changed), str(path), "exec"), scope)
    current.require(current.pin(scope["COMMON_RAW"]) == current.AUTHORITY_PIN,
                    "complete retained authority fixture differs")
    return scope["NativeSourceManifestScopeTests"]


RetainedCommonManifestTests = retained_scope()


class CurrentReferenceSourceCaptureTests(unittest.TestCase):
    def setUp(self):
        self.helper = RetainedCommonManifestTests("test_original_default_domain_and_report_shape_are_retained")

    def command(self, source, head, tree, output, profile=selected.PROFILE):
        argv = [sys.executable, "-I", "-B", str(ROOT / "tools/capture_hia_reference_word_source_manifest.py"),
                "--source", str(source), "--expected-head", head, "--expected-tree", tree, "--output", str(output)]
        if profile is not None:
            argv += ["--authority-profile", profile]
        return subprocess.run(argv, capture_output=True, timeout=30)

    def test_current_cli_captures_all_1901_real_committed_files_and_manifest_bytes(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            source, head, tree = self.helper.fixture(root, CURRENT_RAW)
            output = root / "captured"
            result = self.command(source, head, tree, output)
            self.assertEqual(result.returncode, 0, result.stderr.decode())
            self.assertEqual(result.stderr, b"")
            self.assertEqual(json.loads(result.stdout)["source_count"], 1901)
            report = self.helper.check_complete_result(source, output, 1901)
            self.assertEqual(report["authority_profile"], {
                "name": selected.PROFILE, "paths": 1901, "complete_authority": old.pin(CURRENT_RAW)})

    def test_new_domain_requires_distinct_explicit_caller_and_profile(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            source, head, tree = self.helper.fixture(root, CURRENT_RAW)
            for index, profile in enumerate((None, old.RETAINED_AUTHORITY_PROFILE, old.COMMON_AUTHORITY_PROFILE)):
                with self.subTest(profile=profile):
                    output = root / ("new-refusal-" + str(index))
                    self.assertNotEqual(self.command(source, head, tree, output, profile).returncode, 0)
                    self.assertFalse(output.exists())
                    output = root / ("old-refusal-" + str(index))
                    self.assertNotEqual(self.helper.actual_cli(source, head, tree, output, profile).returncode, 0)
                    self.assertFalse(output.exists())

    def test_current_domain_rejects_same_count_relabel_partial_and_noncanonical_bytes(self):
        other = json.loads(CURRENT_RAW)
        other["paths"][-1] += ".substitute"
        partial = json.loads(CURRENT_RAW)
        partial["paths"].remove(current.EXTRA_SOURCES[0])
        duplicated = json.loads(CURRENT_RAW)
        duplicated["paths"][1] = duplicated["paths"][0]
        cases = [CURRENT_RAW + b"\n", current.inverse_authority(CURRENT_RAW),
                 *(json.dumps(value, indent=2).encode() + b"\n" for value in (other, partial, duplicated))]
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            source, _, _ = self.helper.fixture(root, CURRENT_RAW)
            for index, raw in enumerate(cases):
                (source / AUTHORITY).write_bytes(raw)
                head, tree = self.helper.commit(source)
                output = root / ("mutant-" + str(index))
                with self.subTest(index=index), redirect_stdout(io.StringIO()), self.assertRaises(ValueError):
                    selected.capture(source, head, tree, output, authority_profile=selected.PROFILE)
                self.assertFalse(output.exists())

    def test_current_scope_retains_physical_git_blob_checks_for_hidden_worktree_changes(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            source, head, tree = self.helper.fixture(root, CURRENT_RAW)
            name = current.EXTRA_SOURCES[0]
            self.helper.git(source, "update-index", "--assume-unchanged", name)
            (source / name).write_bytes(b"different physical current input\n")
            self.assertEqual(self.helper.git(source, "status", "--porcelain=v1", "--untracked-files=no"), b"")
            output = root / "refused"
            with redirect_stdout(io.StringIO()), self.assertRaisesRegex(ValueError, "source file bytes differ from selected Git blob"):
                selected.capture(source, head, tree, output, authority_profile=selected.PROFILE)
            self.assertFalse(output.exists())

    def test_complete_original_tool_and_module_globals_are_unchanged(self):
        before = dict(vars(old))
        function = selected.capture_function()
        self.assertEqual(current.pin(Path(old.__file__).read_bytes()), selected.CAPTURE_PIN)
        self.assertEqual(vars(old), before)
        self.assertIsNot(function.__globals__, vars(old))
        changed = {key for key in before if function.__globals__[key] is not before[key]}
        self.assertEqual(changed, {"capture", "selected_authority_paths", "COMMON_AUTHORITY_PROFILE"})
        self.assertEqual(selected.selected_authority_paths(CURRENT_RAW, selected.PROFILE), json.loads(CURRENT_RAW)["paths"])
        with self.assertRaises(ValueError):
            selected.selected_authority_paths(CURRENT_RAW, old.COMMON_AUTHORITY_PROFILE)


if __name__ == "__main__":
    unittest.main()
