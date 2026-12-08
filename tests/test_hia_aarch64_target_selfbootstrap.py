"""Admission regressions for the physical target observer, without device effects."""
from __future__ import annotations

import copy
import os
from pathlib import Path
import tempfile
import unittest

from tools import qualify_hia_aarch64_android_selfbootstrap as observer


class AArch64TargetAdmissionTests(unittest.TestCase):
    def test_regular_file_limit_is_enforced_before_reading(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "input"
            path.write_bytes(b"abcd")
            self.assertEqual(observer.read_bounded(path, 4), b"abcd")
            with self.assertRaises(ValueError):
                observer.read_bounded(path, 3)

    def test_nonregular_and_linked_files_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            regular, alias, fifo, hard = (root / name for name in ("regular", "alias", "fifo", "hard"))
            regular.write_bytes(b"x")
            alias.symlink_to(regular)
            os.mkfifo(fifo)
            with self.assertRaises(ValueError):
                observer.read_bounded(alias, 1)
            with self.assertRaises(ValueError):
                observer.read_bounded(fifo, 1)
            hard.hardlink_to(regular)
            with self.assertRaises(ValueError):
                observer.read_bounded(hard, 1)

    def manifest(self):
        return {"schema": "hepta.hia.aarch64-target-selfbootstrap-seeds.v1", "payload": {},
                "source_manifest": {name: {"bytes": 1, "sha256": "0" * 64}
                                    for name in observer.SOURCE_FILES},
                "profile": copy.deepcopy(observer.EXPECTED_PROFILE),
                "execution_profile": copy.deepcopy(observer.EXPECTED_EXECUTION_PROFILE)}

    def test_source_domain_cannot_delete_or_add_an_authority(self):
        manifest = self.manifest()
        observer.assert_manifest_domain(manifest)
        deleted = copy.deepcopy(manifest)
        deleted["source_manifest"].pop("tools/hia_selfhost_aarch64_codegen.py")
        with self.assertRaises(ValueError):
            observer.assert_manifest_domain(deleted)
        added = copy.deepcopy(manifest)
        added["source_manifest"]["unreviewed.py"] = {"bytes": 1, "sha256": "0" * 64}
        with self.assertRaises(ValueError):
            observer.assert_manifest_domain(added)

    def test_resource_profile_rejects_type_aliases_and_changed_bounds(self):
        alias = self.manifest()
        alias["profile"]["original_one_mib_profile_qualified"] = 0
        with self.assertRaises(ValueError):
            observer.assert_manifest_domain(alias)
        changed = self.manifest()
        changed["execution_profile"]["wall_seconds"] = 21
        with self.assertRaises(ValueError):
            observer.assert_manifest_domain(changed)
        pin_alias = self.manifest()
        next(iter(pin_alias["source_manifest"].values()))["bytes"] = True
        with self.assertRaises(ValueError):
            observer.assert_manifest_domain(pin_alias)

    def test_payload_extent_alignment_hash_and_domain_precede_device_work(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "payload").mkdir()
            inputs = {name: b"abcd" for name in observer.PAYLOAD_NAMES}
            for name, raw in inputs.items():
                (root / "payload" / name).write_bytes(raw)
            payload = {name: observer.pin(raw) for name, raw in inputs.items()}
            self.assertEqual(observer.assert_bounded_payload(root, payload), inputs)
            missing = dict(payload)
            missing.pop("packer.hepta")
            with self.assertRaises(ValueError):
                observer.assert_bounded_payload(root, missing)
            oversized = copy.deepcopy(payload)
            oversized["compiler.hepta"]["bytes"] = observer.SOURCE_BYTES + 1
            with self.assertRaises(ValueError):
                observer.assert_bounded_payload(root, oversized)
            damaged = copy.deepcopy(payload)
            damaged["C0.elf"]["sha256"] = "0" * 64
            with self.assertRaises(ValueError):
                observer.assert_bounded_payload(root, damaged)
            (root / "payload" / "C0.flat").write_bytes(b"abc")
            payload["C0.flat"] = observer.pin(b"abc")
            with self.assertRaises(ValueError):
                observer.assert_bounded_payload(root, payload)

    def test_builder_and_independent_observer_source_domains_agree(self):
        from tools.build_hia_aarch64_target_selfbootstrap import SOURCE_FILES
        self.assertEqual(set(SOURCE_FILES), observer.SOURCE_FILES)
        self.assertEqual(len(SOURCE_FILES), len(observer.SOURCE_FILES))


if __name__ == "__main__":
    unittest.main()
