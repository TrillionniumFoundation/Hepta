"""Neutral file/package boundaries; never fabricate a qualified current parent."""
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace
import os
import tempfile
import unittest
from unittest.mock import patch

from tools import hia_maintenance_current_support as support
from tools import hia_maintenance_parent as historical


class CurrentSupportControls(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-current-support-neutral-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve(strict=True)

    def neutral(self):
        output = self.root / "neutral-support"
        path = output / "package/hepta/__init__.py"
        path.parent.mkdir(parents=True)
        raw = b"# neutral source bytes, never imported\n"
        path.write_bytes(raw)
        path.chmod(0o400)
        row = {**support.pin(raw), "mode": 0o400}
        inputs = SimpleNamespace(output=output, targets={"hepta/__init__.py": row}, payload=lambda _: raw)
        return inputs, path, raw

    def test_serialized_or_duck_parent_cannot_read_or_stage_any_tree(self):
        for admission in ({}, SimpleNamespace(binding={}, check_parent=lambda: {})):
            for method in (support.stage_support, support.read_support):
                with self.subTest(method=method.__name__, kind=type(admission).__name__):
                    with patch.object(support, "tree", side_effect=AssertionError("source read")):
                        with self.assertRaisesRegex(ValueError, "real complete current"):
                            method(admission, self.root / "not-read", self.root / "not-created")
        self.assertFalse((self.root / "not-created").exists())

    def test_historical_parent_type_is_rejected_before_accessing_its_state(self):
        # Uninitialized historical instance is used only to prove exact-type
        # refusal; it cannot be a successful parent or enter a package reader.
        historical_shape = object.__new__(historical.ParentAdmission)
        with self.assertRaisesRegex(ValueError, "real complete current"):
            support.parent_binding(historical_shape)

    def test_exact_current_schema_and_original_eight_native_member_domain(self):
        self.assertEqual(support.SCHEMA, "hepta.hia.maintenance-current-observer-support.v1")
        self.assertEqual(len(support.NDU_NAMES), 8)
        self.assertEqual({row[1] for row in support.NDU_NAMES}, {
            "hia-ndu-evaluator.elf", "hia-ndu-evaluator-native-build.json",
            "hia-ndu-rank-engine.bin", "hia-ndu-rank-context.bin",
            "hia-ndu-normalizer.elf", "hia-ndu-public-proof.elf",
            "hia-ndu-threshold.hiadat", "hia-ndu-rank-build.json"})
        self.assertEqual(support.AUTHORITY, "docs/HIA_NATIVE_SOURCE_AUTHORITY.json")

    def test_full_neutral_package_bytes_are_read_again_at_terminal(self):
        inputs, path, raw = self.neutral()
        audit, rows = support.package_inventory(inputs)
        self.assertEqual(rows["hepta/__init__.py"]["sha256"], sha256(raw).hexdigest())
        audit.terminal()
        path.rename(self.root / "previous-inode")
        path.write_bytes(raw)
        path.chmod(0o400)
        with self.assertRaises(ValueError):
            audit.terminal()

    def test_extra_package_member_cannot_hide_outside_declared_names(self):
        inputs, path, raw = self.neutral()
        (path.parent / "unexpected.py").write_bytes(b"# unregistered\n")
        with self.assertRaisesRegex(ValueError, "inventory"):
            support.package_inventory(inputs)

    def test_package_bytes_cannot_be_relabelled_as_different_origin(self):
        inputs, _, _ = self.neutral()
        inputs.payload = lambda _: b"# a different origin\n"
        with self.assertRaisesRegex(ValueError, "actual origin"):
            support.package_inventory(inputs)

    def test_all_source_member_paths_are_canonical_relative(self):
        self.assertEqual(support.relative("hepta/_data/neutral.hepta"), "hepta/_data/neutral.hepta")
        for bad in ("", "/absolute", "../escape", "hepta/../escape",
                    "hepta//member", "hepta/./member", "hepta\\member", "x\0y"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                support.relative(bad)


if __name__ == "__main__":
    unittest.main(verbosity=2)
