"""Actual source/import custody for the retained Rust-reference NDU tests."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from tests import hia_ndu_reference_source_fixture as fixture
from tests import test_hia_ndu_persistent_ranker as persistent_tests


class NduReferenceSourceFixtureTests(unittest.TestCase):
    def source(self):
        temporary = tempfile.TemporaryDirectory(prefix="ndu-reference-control-")
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name) / "source"
        root.mkdir()
        relation = json.loads((fixture.ROOT / fixture.RELATION).read_bytes())
        names = set(fixture.OWNED) | set(relation["sources"]) | {
            row["fixture"] for row in relation["sources"].values()}
        names.update((fixture.ORIGINAL_TEST,
                      "tests/hia_hosted_contract_source_fixture.py"))
        for name in names:
            raw, mode = fixture.READ(fixture.ROOT, name)
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(mode)
        def git(*args):
            return subprocess.run(["git", "-C", str(root), *args],
                                  capture_output=True, check=True)
        git("init", "--quiet")
        git("add", ".")
        git("-c", "user.name=Fixture", "-c", "user.email=fixture@invalid",
            "commit", "--quiet", "-m", "capture exact fixture inputs")
        return root, git

    def test_complete_current_and_reference_files_have_separate_identities(self):
        root, _ = self.source()
        before = {str(path.relative_to(root)): fixture.READ(root, str(path.relative_to(root)))
                  for path in root.rglob("*") if path.is_file() and ".git" not in path.parts}
        with fixture.reference_source(root) as (view, proof):
            relation = json.loads((root / fixture.RELATION).read_bytes())
            for name, row in relation["sources"].items():
                self.assertEqual((view / name).read_bytes(), (root / row["fixture"]).read_bytes())
                self.assertEqual(sha256((root / name).read_bytes()).hexdigest(),
                                 row["current"]["sha256"])
            self.assertFalse(proof["current_product_qualified"])
            self.assertFalse(proof["terminal_inputs_stable"])
        self.assertTrue(proof["terminal_inputs_stable"])
        self.assertEqual({name: fixture.READ(root, name) for name in before}, before)

    def test_unknown_current_source_is_rejected_before_reference_execution(self):
        root, _ = self.source()
        names = json.loads((root / fixture.RELATION).read_bytes())["sources"]
        for name in names:
            with self.subTest(source=name):
                path = root / name
                raw = path.read_bytes()
                path.write_bytes(raw + b"\n# unknown current source\n")
                try:
                    with self.assertRaisesRegex(ValueError, "current or exact reference source"):
                        with fixture.reference_source(root):
                            self.fail("unknown current source admitted")
                finally:
                    path.write_bytes(raw)

    def test_unknown_reference_or_relation_is_rejected(self):
        root, _ = self.source()
        relation = json.loads((root / fixture.RELATION).read_bytes())
        names = [fixture.RELATION, *[row["fixture"] for row in relation["sources"].values()]]
        for name in names:
            with self.subTest(source=name):
                path = root / name
                raw = path.read_bytes()
                path.write_bytes(raw + b"\n")
                try:
                    with self.assertRaises(ValueError):
                        with fixture.reference_source(root):
                            self.fail("unknown retained authority admitted")
                finally:
                    path.write_bytes(raw)

    def test_current_source_late_change_is_rejected(self):
        root, _ = self.source()
        with self.assertRaisesRegex(ValueError, "current NDU fixture source changed"):
            with fixture.reference_source(root):
                path = root / "hepta/hia_ndu_optimizer.py"
                path.write_bytes(path.read_bytes() + b"\n# late current drift\n")

    def test_reference_source_late_change_is_rejected(self):
        root, _ = self.source()
        with self.assertRaisesRegex(ValueError, "retained NDU fixture source changed"):
            with fixture.reference_source(root) as (view, _):
                path = view / "hepta/hia_ndu_persistent_ranker.py"
                path.write_bytes(path.read_bytes() + b"\n# late reference drift\n")

    def test_mode_only_drift_is_rejected(self):
        root, _ = self.source()
        with self.assertRaisesRegex(ValueError, "current NDU fixture source changed"):
            with fixture.reference_source(root):
                (root / "hepta/hia_ndu_prepared_ranker.py").chmod(0o600)

    def test_late_index_inventory_addition_is_rejected(self):
        root, git = self.source()
        with self.assertRaisesRegex(ValueError, "Git identity or source inventory changed"):
            with fixture.reference_source(root):
                (root / "new-source.py").write_text("VALUE = 1\n")
                git("add", "new-source.py")

    def test_late_private_inventory_addition_is_rejected(self):
        root, _ = self.source()
        with self.assertRaisesRegex(ValueError, "view source inventory changed"):
            with fixture.reference_source(root) as (view, _):
                (view / "new-source.py").write_text("VALUE = 1\n")

    def test_redirected_source_root_is_rejected(self):
        root, _ = self.source()
        link = root.parent / "redirected"
        link.symlink_to(root, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "root is redirected"):
            with fixture.reference_source(link):
                self.fail("redirected source admitted")

    def test_external_inputs_keep_original_bounds_and_terminal_identity(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            fifo = root / "fifo"
            os.mkfifo(fifo)
            with self.assertRaisesRegex(ValueError, "regular-file bound"):
                fixture._external(fifo, 128)
            path = root / "binary"
            path.write_bytes(b"abcd")
            with self.assertRaisesRegex(ValueError, "regular-file bound"):
                fixture._external(path, 3)
            actual_read = os.read
            changed = []
            def read(fd, count):
                raw = actual_read(fd, count)
                if not changed:
                    path.write_bytes(b"changed")
                    changed.append(True)
                return raw
            with patch.object(os, "read", side_effect=read):
                with self.assertRaisesRegex(ValueError, "changed during its bounded read"):
                    fixture._external(path, 128)
            self.assertEqual(changed, [True])

    def test_failed_reference_admission_restores_real_imports_and_globals(self):
        names = ("PreparedNduRanker", "PersistentNduRanker", "_bytes", "_run_bounded_shadow")
        original = {name: getattr(persistent_tests, name) for name in names}
        modules = {name: module for name, module in sys.modules.items()
                   if fixture.imports._project_module(name)}
        path_object, path_values = sys.path, tuple(sys.path)
        probe = type("ReferenceSetupProbe", (unittest.TestCase,), {})
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            binary = root / "binary"
            binary.write_bytes(b"not a qualified native image")
            (root / "build-receipt.json").write_text(json.dumps({"schema": fixture.REFERENCE_SCHEMA}))
            selected = {"HEPTA_NDU_BRIDGE": str(binary), "HEPTA_NDU_BUILD": str(root)}
            with patch.dict(os.environ, selected):
                try:
                    with self.assertRaisesRegex(ValueError, "wrong source, scope or build gates"):
                        persistent_tests.NativePersistentRankerTests.setUpClass.__func__(probe)
                finally:
                    probe.doClassCleanups()
                self.assertFalse(getattr(probe, "tearDown_exceptions", ()))
        self.assertIs(sys.path, path_object)
        self.assertEqual(tuple(sys.path), path_values)
        self.assertEqual({name: module for name, module in sys.modules.items()
                          if fixture.imports._project_module(name)}, modules)
        for name, value in original.items():
            self.assertIs(getattr(persistent_tests, name), value)

    def test_current_profile_does_not_select_reference_and_unknown_profile_rejects(self):
        original = {name: getattr(persistent_tests, name)
                    for name in ("PreparedNduRanker", "PersistentNduRanker")}
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            receipt = root / "build-receipt.json"
            selected = {"HEPTA_NDU_BRIDGE": str(root / "must-not-be-read"),
                        "HEPTA_NDU_BUILD": str(root)}
            with patch.dict(os.environ, selected), patch.object(
                    fixture, "reference_source", side_effect=AssertionError("unexpected reference view")):
                receipt.write_text(json.dumps({"schema": fixture.CURRENT_SCHEMA}))
                probe = type("CurrentProfileProbe", (unittest.TestCase,), {})
                persistent_tests.NativePersistentRankerTests.setUpClass.__func__(probe)
                receipt.write_text(json.dumps({"schema": "unreviewed"}))
                with self.assertRaisesRegex(ValueError, "unreviewed NDU native test input profile"):
                    persistent_tests.NativePersistentRankerTests.setUpClass.__func__(probe)
        for name, value in original.items():
            self.assertIs(getattr(persistent_tests, name), value)


if __name__ == "__main__":
    unittest.main()
