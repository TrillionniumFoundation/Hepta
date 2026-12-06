"""Finite custody controls; no installed parent or native execution is claimed."""
from hashlib import sha1, sha256
import importlib.util
import os
from pathlib import Path
import tempfile
import time
import types
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
OBSERVER_PATH = Path(os.environ.get("HIA_PRODUCTION_OBSERVER_SOURCE", str(HERE.parent / "hia_production_observer.py")))
spec = importlib.util.spec_from_file_location("tested_production_observer", OBSERVER_PATH)
observer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(observer)


class CustodyControls(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="observer-custody-only-", dir="/tmp")
        self.addCleanup(self.temporary.cleanup)
        self.base = Path(self.temporary.name)
        self.source = self.base / "public-fixture"
        self.source.mkdir()
        self.entries = {}
        for name, raw, mode in (("README", b"public fixture\n", 0o644),
                                ("bin/run", b"#!/bin/sh\nexit 0\n", 0o755)):
            path = self.source / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(mode)
            self.entries[name] = {"git_mode": "100644" if mode == 0o644 else "100755",
                "git_blob": sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}
        self.deadline = time.monotonic_ns() + 10_000_000_000

    def copy(self):
        target = self.base / "copy"
        inventory = observer._copy_tracked(self.source, target, self.entries, self.deadline)
        return target, inventory

    def test_private_copy_preserves_all_bytes_git_modes_and_distinct_inodes(self):
        target, inventory = self.copy()
        self.assertEqual(set(inventory), set(self.entries))
        for name, row in inventory.items():
            self.assertEqual(row["git_mode"], self.entries[name]["git_mode"])
            self.assertNotEqual(row["source_identity"][:2], row["observer_identity"][:2])
            self.assertEqual((self.source / name).read_bytes(), (target / name).read_bytes())
            self.assertEqual((target / name).stat().st_nlink, 1)
        observer._check_tree(target, inventory)

    def test_complete_git_blob_change_is_refused(self):
        (self.source / "README").write_bytes(b"changed fixture\n")
        with self.assertRaisesRegex(ValueError, "Git blob"):
            self.copy()

    def test_physical_git_mode_change_is_refused(self):
        (self.source / "bin/run").chmod(0o644)
        with self.assertRaisesRegex(ValueError, "mode"):
            self.copy()

    def test_source_symlink_and_extra_hardlink_are_refused(self):
        path = self.source / "README"
        os.link(path, self.base / "extra-link")
        with self.assertRaisesRegex(ValueError, "single-link"):
            self.copy()
        (self.base / "extra-link").unlink()
        raw = path.read_bytes()
        path.unlink()
        outside = self.base / "outside"
        outside.write_bytes(raw)
        path.symlink_to(outside)
        with self.assertRaisesRegex(ValueError, "single-link"):
            observer._read(path)

    def test_source_replaced_after_open_is_refused(self):
        path = self.source / "README"
        replacement = self.base / "replacement"
        replacement.write_bytes(path.read_bytes())
        replacement.chmod(0o644)
        old_open = os.open
        def replace(name, flags, *args, **kwargs):
            result = old_open(name, flags, *args, **kwargs)
            if Path(name) == path:
                os.replace(replacement, path)
            return result
        with patch.object(os, "open", side_effect=replace):
            with self.assertRaisesRegex(ValueError, "before descriptor admission"):
                observer._read(path)

    def test_tree_requires_complete_canonical_modes_and_denominator(self):
        raw = b"".join((row["git_mode"] + " blob " + row["git_blob"] + "\t" + name).encode() + b"\0"
                       for name, row in self.entries.items())
        self.assertEqual(observer._parse_tree(raw, 2), self.entries)
        for bad, count in ((raw[:-1], 2), (raw, 8995), (raw + raw.split(b"\0")[0] + b"\0", 3),
                           (raw.replace(b"100644", b"120000"), 2),
                           (raw.replace(b"\tREADME", b"\t../escape"), 2),
                           (raw.replace(b"\tREADME", b"\t.git/config"), 2)):
            with self.subTest(raw=bad[:60], count=count):
                with self.assertRaises(ValueError):
                    observer._parse_tree(bad, count)

    def test_extra_files_and_empty_directories_are_refused(self):
        target, inventory = self.copy()
        (target / "shadow.py").write_bytes(b"pass\n")
        with self.assertRaisesRegex(ValueError, "additional"):
            observer._check_tree(target, inventory)
        (target / "shadow.py").unlink()
        (target / "empty-shadow").mkdir()
        with self.assertRaisesRegex(ValueError, "additional"):
            observer._check_tree(target, inventory)

    def test_existing_output_and_expired_deadline_do_not_replace_files(self):
        target, inventory = self.copy()
        before = (target / "README").read_bytes()
        with self.assertRaises(FileExistsError):
            observer._copy_tracked(self.source, target, self.entries, self.deadline)
        with self.assertRaisesRegex(ValueError, "deadline"):
            observer._copy_tracked(self.source, self.base / "expired", self.entries, time.monotonic_ns() - 1)
        self.assertEqual((target / "README").read_bytes(), before)
        self.assertFalse(any((self.base / "expired").iterdir()))

    def fixture_binding(self):
        # This constructs only the custody unit. It never calls prepare_observer,
        # never passes its actual ParentBinding/8995-file gate, and owns no native code.
        target, inventory = self.copy()
        report = {"fixture_only": True, "actual_installed_parent": False}
        report_path = self.base / "PREPARATION.json"
        manifest_path = self.base / "source-inventory.json"
        manifest_raw = observer.encoded(inventory)
        identity = observer._write(manifest_path, manifest_raw, 0o600)
        parent = types.SimpleNamespace(source=self.source, unchanged=lambda: None,
                                       report={"status": "ADMITTED_ORIGINAL_INSTALLATION"})
        binding = observer.ObserverBinding(parent, target, inventory, {}, {}, {"sha256": "a" * 64},
            report, report_path, {manifest_path: (manifest_raw, identity)}, types.ModuleType("fixture_only"))
        observer._publish_report(report_path, report, binding)
        return binding

    def test_published_report_is_held_and_complete_byte_mutation_is_refused(self):
        binding = self.fixture_binding()
        self.assertIn(binding.report_path, binding._captured)
        binding.unchanged()
        binding.report_path.write_bytes(b"{}\n")
        with self.assertRaisesRegex(ValueError, "authority input"):
            binding.unchanged()

    def test_in_memory_report_and_manifest_changes_are_refused(self):
        binding = self.fixture_binding()
        binding.report["fixture_only"] = False
        with self.assertRaisesRegex(ValueError, "receipt"):
            binding.unchanged()
        binding.report["fixture_only"] = True
        binding.inventory["README"]["bytes"] += 1
        with self.assertRaisesRegex(ValueError, "inventory"):
            binding.unchanged()

    def test_fake_parent_and_wrong_adapter_source_refused_before_output(self):
        module = types.ModuleType("fixture_only_adapter")
        with self.assertRaisesRegex(ValueError, "actual original"):
            observer._validate_parent(object(), module, "a" * 64)
        class Fake:
            report = {"status": "HOLD"}
        module.ParentBinding = Fake
        path = self.base / "adapter.py"
        path.write_bytes(b"# public fixture only\n")
        module.__file__ = str(path)
        with self.assertRaisesRegex(ValueError, "source pin"):
            observer._validate_parent(Fake(), module, "a" * 64)
        with self.assertRaisesRegex(ValueError, "installation is not admitted"):
            observer._validate_parent(Fake(), module, sha256(path.read_bytes()).hexdigest())


if __name__ == "__main__":
    unittest.main(verbosity=2)
