"""Complete declared cold inputs must survive portable source staging."""
from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest import mock

from tools import hia_native_sdist as staging
from tools import hia_selfhost_contract as contract
from tools import build_hia_native_distribution as distribution

AUTHORITY = "docs/HIA_NATIVE_SOURCE_AUTHORITY.json"
METADATA = "docs/HIA_NATIVE_SELFHOST_METADATA.json"


class DeclaredSourceClosureTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="hia-declared-snapshot-")
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name)
        self.source, self.target = self.base / "source", self.base / "target"
        self.source.mkdir()
        self.target.mkdir()
        self.static = ("tools/hosted_builder.py",)
        self.required = (contract.CONTRACT_PATH, "pyproject.toml")
        # Use a complete native authority fixture accepted by the real release
        # validator; a source-map fragment is no longer an admitted contract.
        native_paths = sorted(("Makefile", "examples/native-only.hepta",
                               AUTHORITY, METADATA, contract.CONTRACT_PATH))
        authority = {"schema": "hepta.hia.native-source-authority.v1",
                     "paths": native_paths}
        metadata = {"source_identity": {"files": {}, "roles": {
            "authoring_authority": AUTHORITY}}}
        self.inputs = {
            "Makefile": (b"all:\n\t@echo native-source\n", 0o644),
            "examples/native-only.hepta": (b"native fixture bytes\n", 0o500),
            "tools/hosted_builder.py": (b"# hosted development source\n", 0o644),
            "hepta/late_package_helper.py": (b"# additional package development source\n", 0o644),
            "pyproject.toml": (b"[build-system]\nrequires=[]\n", 0o644),
            AUTHORITY: ((json.dumps(authority, sort_keys=True) + "\n").encode(), 0o644),
            METADATA: ((json.dumps(metadata, sort_keys=True) + "\n").encode(), 0o644),
        }
        for name, (raw, mode) in self.inputs.items():
            self.write(name, raw, mode)
        self.declared = {name: sha256(self.inputs[name][0]).hexdigest()
                         for name in native_paths if name != contract.CONTRACT_PATH}
        self.write_contract(self.declared)
        self.environment = dict(os.environ, GIT_AUTHOR_NAME="HIA fixture",
                                GIT_AUTHOR_EMAIL="fixture@hia.invalid",
                                GIT_COMMITTER_NAME="HIA fixture",
                                GIT_COMMITTER_EMAIL="fixture@hia.invalid")
        for argv in (["init", "--quiet"], ["add", "--all"],
                     ["-c", "commit.gpgsign=false", "commit", "--quiet", "-m", "Exact source fixture"]):
            subprocess.run(["/usr/bin/git", *argv], cwd=self.source, env=self.environment,
                           check=True, capture_output=True, timeout=10)
        self.origin = subprocess.check_output(["/usr/bin/git", "rev-parse", "HEAD"],
                                             cwd=self.source, env=self.environment, text=True).strip()
        self.patches = [mock.patch.object(contract, "SOURCE_FILES", self.static),
                        mock.patch.object(staging, "REQUIRED", self.required)]
        for patch in self.patches:
            patch.start()
            self.addCleanup(patch.stop)

    def write(self, name, raw, mode=0o644):
        path = self.source / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        path.chmod(mode)

    def write_contract(self, files):
        raw = (json.dumps({"source_identity": {"files": files, "roles": {
            "authoring_authority": "docs/HIA_NATIVE_SOURCE_AUTHORITY.json"}}},
                          sort_keys=True) + "\n").encode()
        self.write(contract.CONTRACT_PATH, raw)
        return raw

    def test_all_declared_native_static_and_package_inputs_keep_bytes_modes_and_origin(self):
        names = set(self.inputs) | {contract.CONTRACT_PATH}
        before = {name: distribution.fingerprint(self.source / name) for name in names}
        record = staging.stage_source_snapshot(self.target, self.source)
        self.assertEqual(set(record["files"]), names)
        self.assertEqual(record["origin_head"], self.origin)
        for name, original in before.items():
            self.assertEqual(distribution.fingerprint(self.source / name), original)
            self.assertEqual((self.target / name).read_bytes(), (self.source / name).read_bytes())
            self.assertEqual(record["files"][name],
                             {key: original[key] for key in ("bytes", "sha256", "mode")})
            self.assertEqual((self.target / name).stat().st_mode & 0o777, original["mode"])
        self.assertNotIn("Makefile", self.static)
        self.assertNotIn("Makefile", self.required)

    def test_portable_materialization_retains_newly_declared_inputs_and_new_git_identity(self):
        record = staging.stage_source_snapshot(self.target, self.source)
        marker_before = (self.target / staging.MARKER).read_bytes()
        with staging.materialized_source(self.target) as (materialized, identity):
            self.assertNotEqual(identity["new_build_source_head"], self.origin)
            self.assertEqual(identity["origin_head"], self.origin)
            self.assertFalse(identity["historical_commit_recovered"])
            for name, expected in record["files"].items():
                raw = (materialized / name).read_bytes()
                self.assertEqual(sha256(raw).hexdigest(), expected["sha256"])
                self.assertEqual(len(raw), expected["bytes"])
                self.assertEqual((materialized / name).stat().st_mode & 0o777, expected["mode"])
        self.assertEqual((self.target / staging.MARKER).read_bytes(), marker_before)

    def test_declared_missing_file_is_refused_during_staging(self):
        authority = json.loads((self.source / AUTHORITY).read_bytes())
        authority["paths"] = sorted([*authority["paths"], "docs/not-present.md"])
        raw = (json.dumps(authority, sort_keys=True) + "\n").encode()
        self.write(AUTHORITY, raw)
        self.write_contract({**self.declared, AUTHORITY: sha256(raw).hexdigest(),
                             "docs/not-present.md": "0" * 64})
        with self.assertRaisesRegex(ValueError, "native cold admission source is missing"):
            staging.stage_source_snapshot(self.target, self.source)
        self.assertFalse((self.target / staging.MARKER).exists())

    def test_changed_declared_source_is_refused_before_marker_publication(self):
        (self.source / "Makefile").write_bytes(b"changed source\n")
        with self.assertRaisesRegex(ValueError, "release source contract differs"):
            staging.stage_source_snapshot(self.target, self.source)
        self.assertFalse((self.target / staging.MARKER).exists())

    def test_changed_contract_between_selection_and_copy_is_refused(self):
        original = distribution.fingerprint
        observations = []
        def fingerprint(path):
            if Path(path) == self.source / contract.CONTRACT_PATH:
                observations.append(path)
                if len(observations) == 3:
                    self.write_contract({**self.declared, "README.md": "0" * 64})
            return original(path)
        with mock.patch.object(distribution, "fingerprint", side_effect=fingerprint):
            with self.assertRaisesRegex(ValueError, "source contract changed during staging"):
                staging.stage_source_snapshot(self.target, self.source)
        self.assertFalse((self.target / staging.MARKER).exists())

    def test_declared_path_escape_and_nonmap_are_refused(self):
        outside = self.base / "outside.md"
        outside.write_bytes(b"outside source must stay outside\n")
        self.write_contract({**self.declared, "../outside.md": sha256(outside.read_bytes()).hexdigest()})
        with self.assertRaisesRegex(ValueError, "release source contract differs"):
            staging.stage_source_snapshot(self.target, self.source)
        self.assertEqual(list(self.target.iterdir()), [])
        self.write_contract(["Makefile"])
        with self.assertRaisesRegex(ValueError, "release source contract differs"):
            staging.stage_source_snapshot(self.target, self.source)
        self.assertEqual(list(self.target.iterdir()), [])


    def test_manifest_only_target_sources_keep_bytes_modes_and_portable_identity(self):
        target = "examples/optional-target.hepta"
        self.write(target, b"optional target source\n", 0o500)
        self.write("MANIFEST.in", ("# Development inputs\ninclude " + target
                                  + "\ninclude " + target + "\n").encode())
        record = staging.stage_source_snapshot(self.target, self.source)
        self.assertEqual(set(record["files"]),
                         set(self.inputs) | {contract.CONTRACT_PATH, "MANIFEST.in", target})
        self.assertNotIn(target, self.declared)
        self.assertNotIn(target, contract.SOURCE_FILES)
        with staging.materialized_source(self.target) as (materialized, identity):
            self.assertNotEqual(identity["new_build_source_head"], self.origin)
            self.assertEqual((materialized / target).read_bytes(),
                             (self.source / target).read_bytes())
            self.assertEqual((materialized / target).stat().st_mode & 0o777, 0o500)
            self.assertEqual((materialized / "MANIFEST.in").read_bytes(),
                             (self.source / "MANIFEST.in").read_bytes())

    def test_manifest_missing_target_source_is_refused_before_marker(self):
        self.write("MANIFEST.in", b"include examples/missing-target.hepta\n")
        with self.assertRaises(FileNotFoundError):
            staging.stage_source_snapshot(self.target, self.source)
        self.assertFalse((self.target / staging.MARKER).exists())

    def test_manifest_globs_directives_and_escaping_paths_are_refused_before_copy(self):
        for line in ("include examples/*.hepta", "recursive-include examples *.hepta",
                     "include examples/a.hepta examples/b.hepta",
                     "include ../outside.hepta", "include /outside.hepta"):
            with self.subTest(line=line):
                self.write("MANIFEST.in", (line + "\n").encode())
                with self.assertRaises(ValueError):
                    staging.stage_source_snapshot(self.target, self.source)
                self.assertEqual(list(self.target.iterdir()), [])

    def test_manifest_changed_between_selection_and_copy_is_refused(self):
        self.write("MANIFEST.in", b"include tools/hosted_builder.py\n")
        original = distribution.fingerprint
        observations = []
        def fingerprint(path):
            if Path(path) == self.source / "MANIFEST.in":
                observations.append(path)
                if len(observations) == 3:
                    self.write("MANIFEST.in", b"include Makefile\n")
            return original(path)
        with mock.patch.object(distribution, "fingerprint", side_effect=fingerprint):
            with self.assertRaisesRegex(ValueError, "source manifest changed during staging"):
                staging.stage_source_snapshot(self.target, self.source)
        self.assertFalse((self.target / staging.MARKER).exists())


if __name__ == "__main__":
    unittest.main()
