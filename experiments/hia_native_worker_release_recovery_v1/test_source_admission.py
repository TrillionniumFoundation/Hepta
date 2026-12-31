"""Source-only controls for isolated recovery; these do not execute native code."""
import ast
from hashlib import sha1
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from experiments.hia_native_worker_release_recovery_v1 import source_admission as admission
from experiments.hia_native_worker_release_recovery_v1 import collection_contract as contract

HERE = Path(admission.__file__).resolve().parent


def expected(raw):
    return {"bytes": len(raw), "git_blob": sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest(),
            "mode": "100644"}


def node(source, name):
    for item in ast.parse(source).body:
        if getattr(item, "name", None) == name:
            return ast.dump(item, include_attributes=False)
        if isinstance(item, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in item.targets):
            return ast.dump(item, include_attributes=False)
    raise AssertionError(name)


class RecoverySourceControls(unittest.TestCase):
    def test_exact_original_inputs_and_native_contract(self):
        manifest, _ = admission.load_manifest()
        sources = admission.capture_component(HERE / "historical", manifest)
        collection = sources["tools/generate_hia_release_collection_release.py"].decode()
        qualifier = sources["tools/qualify_hia_release_collection.py"].decode()
        actual = Path(contract.__file__).read_text()
        for name, original in (("SPECS", collection), ("template", collection),
                               ("PARTS", qualifier), ("Native", qualifier)):
            self.assertEqual(node(actual, name), node(original, name), name)
        self.assertEqual(len(contract.PARTS), 13)
        self.assertEqual(len(contract.SPECS), 4)

    def test_complete_authority_and_all_conflicts_are_retained(self):
        manifest, _ = admission.load_manifest()
        authority = json.loads(admission.capture_component(HERE / "historical", manifest)[
            "docs/HIA_NATIVE_SOURCE_AUTHORITY.json"])
        self.assertEqual(authority["schema"], "hepta.hia.native-source-authority.v1")
        self.assertEqual(authority["paths"], list(manifest["native_authority"]))
        plan = admission.authority_plan(manifest)
        self.assertEqual(len(plan), 1888)
        self.assertEqual({state: sum(r["state"] == state for r in plan)
                          for state in ("unchanged", "missing", "current-conflict")},
                         {"unchanged": 208, "missing": 1533, "current-conflict": 147})
        conflicts = {r["path"] for r in plan if r["state"] == "current-conflict"}
        self.assertIn("examples/hia_bootstrap/release_install_policy.hepta", conflicts)
        self.assertIn("examples/hia_bootstrap/sha256_stream.hepta", conflicts)
        self.assertFalse(manifest["whole_worker_release_qualified"])
        self.assertFalse(manifest["subject_publication_authorized"])

    def test_all_original_seventeen_tests_are_retained(self):
        manifest, _ = admission.load_manifest()
        sources = admission.capture_component(HERE / "historical", manifest)
        totals = []
        for stem in ("test_hia_release_collection", "test_hia_release_collection_transport"):
            module = ast.parse(sources["tests/" + stem + ".py"])
            totals.append(sum(isinstance(n, ast.FunctionDef) and n.name.startswith("test_")
                              for cls in module.body if isinstance(cls, ast.ClassDef) for n in cls.body))
        self.assertEqual(totals, [7, 10])

    def test_exact_capture_and_same_size_mutation(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            path = root / "input.hepta"
            path.write_bytes(b"original")
            path.chmod(0o644)
            self.assertEqual(admission.capture(root, path.name, expected(b"original")), b"original")
            path.write_bytes(b"changed!")
            with self.assertRaises(admission.SourceRefused):
                admission.capture(root, path.name, expected(b"original"))

    def test_wrong_mode_and_hard_links_are_not_accepted(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            path = root / "input.hepta"
            path.write_bytes(b"source")
            path.chmod(0o600)
            with self.assertRaises(admission.SourceRefused):
                admission.capture(root, path.name, expected(b"source"))
            path.chmod(0o644)
            os.link(path, root / "second.hepta")
            with self.assertRaises(admission.SourceRefused):
                admission.capture(root, path.name, expected(b"source"))

    def test_special_source_is_refused_before_opening_the_leaf(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            os.mkfifo(root / "input.hepta", mode=0o644)
            actual_open = os.open
            def guarded_open(path, *args, **kwargs):
                if path == "input.hepta":
                    raise AssertionError("a FIFO source must not be opened")
                return actual_open(path, *args, **kwargs)
            with mock.patch.object(admission.os, "open", side_effect=guarded_open):
                with self.assertRaises(admission.SourceRefused):
                    admission.capture(root, "input.hepta", expected(b""))

    def test_fifo_replacement_after_stat_is_a_bounded_refusal(self):
        # The file is regular when capture checks it. Replacing it immediately
        # before the real open must reach the original identity refusal, rather
        # than waiting for a FIFO writer that does not exist.
        script = r'''
import importlib.util
import os
from pathlib import Path
import sys

spec = importlib.util.spec_from_file_location("capture_control", sys.argv[1])
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
folder = sys.argv[2]
root = Path(folder)
path = root / "input.hepta"
path.write_bytes(b"")
path.chmod(0o644)
original_open = os.open
def replaced_open(name, flags, *args, **kwargs):
    if name == path.name:
        path.unlink()
        os.mkfifo(path, mode=0o644)
    return original_open(name, flags, *args, **kwargs)
module.os.open = replaced_open
try:
    module.capture(root, path.name, {
        "bytes": 0, "mode": "100644",
        "git_blob": "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
    })
except module.SourceRefused as exc:
    assert "source identity, extent, links or mode differs" in str(exc)
    print("SOURCE_REFUSED")
else:
    raise AssertionError("a replaced source must not be admitted")
'''
        with tempfile.TemporaryDirectory(prefix="hia-source-capture-") as folder:
            result = subprocess.run(
                [sys.executable, "-I", "-B", "-c", script,
                 str(Path(admission.__file__)), folder],
                capture_output=True, text=True, timeout=2, check=False)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(result.stdout, "SOURCE_REFUSED\n")
        self.assertEqual(result.stderr, "")

    def test_file_and_parent_symlinks_are_not_source_admission(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "real").mkdir()
            path = root / "real/input.hepta"
            path.write_bytes(b"source")
            path.chmod(0o644)
            (root / "file.hepta").symlink_to(path)
            (root / "alias").symlink_to(root / "real", target_is_directory=True)
            for name in ("file.hepta", "alias/input.hepta"):
                with self.subTest(name=name), self.assertRaises(admission.SourceRefused):
                    admission.capture(root, name, expected(b"source"))

    def test_path_domain_is_explicit(self):
        for name in ("", "/absolute", "../outside", "a/../b", "a//b", "a/./b",
                     ".git/config", "a\\b", "a\n", "非ascii", True):
            with self.subTest(name=name), self.assertRaises(admission.SourceRefused):
                admission.relative_parts(name)

    def test_missing_full_authority_never_publishes_subject(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "old.hepta").write_bytes(b"old")
            (root / "old.hepta").chmod(0o644)
            manifest = {"core_files": {"old.hepta": expected(b"new")},
                        "native_authority": {"missing.hepta": expected(b"missing"),
                                             "old.hepta": expected(b"old")}}
            result = admission.full_worker_source_status(root, root, manifest)
            self.assertFalse(result["source_admitted"])
            self.assertEqual(result["missing"], ["missing.hepta"])
            self.assertEqual(result["current_conflicts_requiring_semantic_review"], ["old.hepta"])
            self.assertFalse(result["subject_publication_authorized"])
            self.assertFalse(result["native_worker_release_qualified"])
            with self.assertRaises(admission.SourceRefused):
                admission.require_full_worker_source(root, root, manifest)

    def test_wrong_recovered_bytes_remain_a_refusal(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "recovered.hepta").write_bytes(b"other")
            (root / "recovered.hepta").chmod(0o644)
            manifest = {"core_files": {}, "native_authority": {"recovered.hepta": expected(b"right")}}
            result = admission.full_worker_source_status(root, root, manifest)
            self.assertFalse(result["source_admitted"])
            self.assertEqual([x["path"] for x in result["mismatched"]], ["recovered.hepta"])
            self.assertFalse(result["subject_publication_authorized"])

    def test_duplicate_manifest_keys_are_refused(self):
        with self.assertRaises(admission.SourceRefused):
            json.loads('{"schema":1,"schema":2}', object_pairs_hook=admission.unique_object)


if __name__ == "__main__":
    unittest.main()
