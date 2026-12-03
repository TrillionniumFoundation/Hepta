"""Physical source controls for the hosted Bootstrap observer and its VM."""
from __future__ import annotations

import ast
import importlib.util
from hashlib import sha256
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tests import hia_service_bootstrap_support as support


class BootstrapObserverSourceCustodyTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-bootstrap-source-custody-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        (self.root / "tools").mkdir()
        (self.root / "hepta").mkdir()
        (self.root / "tests").mkdir()
        self.runtime = self.root / "hepta/hia_program_runtime.py"
        self.prepared = self.root / "hepta/hia_program_runtime_prepared.py"
        self.runtime.write_bytes(b"VM_VALUE = 1\n")
        self.prepared.write_bytes(b"PREPARED_VALUE = 2\n")
        self.names = ("tools/build_hia_service_bootstrap.py",
                      "hepta/hia_program_runtime.py", "hepta/hia_program_runtime_prepared.py",
                      "tests/hia_service_bootstrap_support.py")
        self.declaration = self.root / self.names[-1]
        self.declaration.write_text("OBSERVATION_INPUTS = ()\n")
        self.builder = self.root / self.names[0]
        self.builder.write_text("INPUTS = " + repr(self.names) + "\n")

    def snapshot(self):
        with patch.object(support, "ROOT", self.root):
            return support.source_snapshot()

    def source_bytes(self, name):
        with patch.object(support, "ROOT", self.root):
            return support._source_bytes(name)

    def test_actual_runtime_and_observed_direct_dependencies_are_declared(self):
        raw = (support.ROOT / "tools/build_hia_service_bootstrap.py").read_bytes()
        tree = ast.parse(raw)
        declaration = next(node for node in tree.body if isinstance(node, ast.Assign)
                           and any(isinstance(target, ast.Name) and target.id == "INPUTS"
                                   for target in node.targets))
        names = ast.literal_eval(declaration.value)
        required = {"hepta/hia_program_runtime.py", "hepta/hia_program_runtime_prepared.py",
                    "hepta/hia_bounded_memory.py", "hepta/hia_bounded_memory_native.py",
                    "hepta/hia_execution_ledger_native.py", "hepta/hia_scalar_reference_native.py",
                    "hepta/hia_opcodes.py", "hepta/hia_json_decode.py",
                    "hepta/hia_default_native.py", "hepta/hia_default_native_pin.py"}
        self.assertTrue(required.issubset(names))
        self.assertEqual(len(names), len(set(names)))
        observed = support.source_snapshot()
        self.assertTrue(set(names).issubset(observed))
        self.assertIn("tests/test_hia_bootstrap_observer_source_custody.py", observed)
        self.assertIn("tests/test_hia_bootstrap_generator_frame_lifetime.py", observed)
        self.assertEqual(len(observed), len(names) + len(support.OBSERVATION_INPUTS))

    def test_snapshot_preserves_complete_bytes_sha_shape(self):
        expected = {name: {"bytes": len((self.root / name).read_bytes()),
                           "sha256": sha256((self.root / name).read_bytes()).hexdigest()}
                    for name in self.names}
        self.assertEqual(self.snapshot(), expected)
        with patch.object(support, "ROOT", self.root):
            support.assert_snapshot(expected)

    def test_both_runtime_same_length_changes_are_rejected(self):
        before = self.snapshot()
        for path in (self.runtime, self.prepared):
            original = path.read_bytes()
            with self.subTest(path=path.name):
                changed = original[:-2] + b"9\n"
                self.assertEqual(len(changed), len(original))
                path.write_bytes(changed)
                with patch.object(support, "ROOT", self.root):
                    with self.assertRaises(ValueError):
                        support.assert_snapshot(before)
                path.write_bytes(original)
                self.assertEqual(self.snapshot(), before)

    def test_same_bytes_symlink_is_rejected(self):
        target = self.root / "same-bytes.py"
        target.write_bytes(self.runtime.read_bytes())
        self.runtime.unlink()
        self.runtime.symlink_to(target)
        with self.assertRaises(ValueError):
            self.snapshot()

    def test_same_bytes_hardlink_is_rejected(self):
        target = self.root / "same-bytes.py"
        target.write_bytes(self.runtime.read_bytes())
        self.runtime.unlink()
        os.link(target, self.runtime)
        with self.assertRaises(ValueError):
            self.snapshot()

    def test_symlink_directory_is_rejected(self):
        physical = self.root / "physical-hepta"
        (self.root / "hepta").rename(physical)
        (self.root / "hepta").symlink_to(physical, target_is_directory=True)
        with self.assertRaises(ValueError):
            self.snapshot()

    def test_symlink_root_is_rejected(self):
        alias = self.root / "alias"
        alias.symlink_to(self.root, target_is_directory=True)
        with patch.object(support, "ROOT", alias):
            with self.assertRaises(ValueError):
                support.source_snapshot()

    def test_same_bytes_file_replacement_during_read_is_rejected(self):
        original_read = os.read
        replacement = self.root / "replacement.py"
        replacement.write_bytes(self.runtime.read_bytes())
        replaced = False
        def read(descriptor, count):
            nonlocal replaced
            value = original_read(descriptor, count)
            if not replaced:
                replaced = True
                os.replace(replacement, self.runtime)
            return value
        with patch.object(support.os, "read", side_effect=read):
            with self.assertRaises(ValueError):
                self.source_bytes("hepta/hia_program_runtime.py")
        self.assertTrue(replaced)

    def test_parent_directory_replacement_during_read_is_rejected(self):
        original_read = os.read
        runtime, prepared = self.runtime.read_bytes(), self.prepared.read_bytes()
        replaced = False
        def read(descriptor, count):
            nonlocal replaced
            value = original_read(descriptor, count)
            if not replaced:
                replaced = True
                (self.root / "hepta").rename(self.root / "old-hepta")
                (self.root / "hepta").mkdir()
                self.runtime.write_bytes(runtime)
                self.prepared.write_bytes(prepared)
            return value
        with patch.object(support.os, "read", side_effect=read):
            with self.assertRaises(ValueError):
                self.source_bytes("hepta/hia_program_runtime.py")
        self.assertTrue(replaced)

    def test_same_length_in_place_change_with_restored_mtime_is_rejected(self):
        original_read = os.read
        before = self.runtime.stat()
        changed = False
        def read(descriptor, count):
            nonlocal changed
            value = original_read(descriptor, count)
            if not changed:
                changed = True
                self.runtime.write_bytes(b"VM_VALUE = 9\n")
                os.utime(self.runtime, ns=(before.st_atime_ns, before.st_mtime_ns))
            return value
        with patch.object(support.os, "read", side_effect=read):
            with self.assertRaises(ValueError):
                self.source_bytes("hepta/hia_program_runtime.py")
        self.assertTrue(changed)

    def test_nonregular_input_is_rejected_without_blocking(self):
        self.runtime.unlink()
        os.mkfifo(self.runtime)
        with self.assertRaises(ValueError):
            self.snapshot()

    def test_absolute_parent_and_normalized_alias_names_are_rejected(self):
        for name in (str(self.runtime), "../outside.py", "hepta/../hepta/hia_program_runtime.py",
                     "hepta//hia_program_runtime.py", "./hepta/hia_program_runtime.py", ""):
            with self.subTest(name=name):
                with self.assertRaises(ValueError):
                    self.source_bytes(name)

    def test_duplicate_source_declaration_is_rejected(self):
        self.builder.write_text("INPUTS = " + repr(self.names + (self.names[1],)) + "\n")
        with self.assertRaises(ValueError):
            self.snapshot()


    def test_observation_only_source_is_captured_and_reread(self):
        extra = self.root / "tests/observation.py"
        extra.write_bytes(b"VALUE = 1\n")
        self.declaration.write_text(
            "OBSERVATION_INPUTS = ('tests/observation.py',)\n")
        before = self.snapshot()
        self.assertIn("tests/observation.py", before)
        extra.write_bytes(b"VALUE = 2\n")
        with patch.object(support, "ROOT", self.root):
            with self.assertRaises(ValueError):
                support.assert_snapshot(before)

    def test_observation_duplicates_and_component_overlap_are_rejected(self):
        for names in ((self.names[1],), ("tests/extra.py", "tests/extra.py")):
            with self.subTest(names=names):
                self.declaration.write_text("OBSERVATION_INPUTS = " + repr(names) + "\n")
                with self.assertRaises(ValueError):
                    self.snapshot()

    def test_same_bytes_declaration_replacement_across_capture_is_rejected(self):
        original_read = support._source_bytes
        for target_name in (self.names[0], self.names[-1]):
            with self.subTest(path=target_name):
                replaced = False
                def read(name, **kwargs):
                    nonlocal replaced
                    value = original_read(name, **kwargs)
                    if not replaced and name == self.names[1] and not kwargs:
                        replaced = True
                        target = self.root / target_name
                        replacement = self.root / "replacement.py"
                        replacement.write_bytes(target.read_bytes())
                        os.replace(replacement, target)
                    return value
                with patch.object(support, "ROOT", self.root):
                    with patch.object(support, "_source_bytes", side_effect=read):
                        with self.assertRaises(ValueError):
                            support.source_snapshot()
                self.assertTrue(replaced)

    def test_loaded_support_rejects_changed_bytes_and_same_bytes_inode(self):
        actual = Path(support.__file__).read_text()
        tree = ast.parse(actual)
        node = next(node for node in tree.body if isinstance(node, ast.Assign)
                    and any(isinstance(target, ast.Name) and target.id == "OBSERVATION_INPUTS"
                            for target in node.targets))
        lines = actual.splitlines(keepends=True)
        standalone = ("".join(lines[:node.lineno - 1]) + "OBSERVATION_INPUTS = ()\n"
                      + "".join(lines[node.end_lineno:]))
        for replacement in (False, True):
            with self.subTest(replacement=replacement):
                self.declaration.write_text(standalone)
                spec = importlib.util.spec_from_file_location(
                    "_hia_support_physical_control", self.declaration)
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                module.source_snapshot()
                if replacement:
                    other = self.root / "same_support.py"
                    other.write_text(standalone)
                    os.replace(other, self.declaration)
                else:
                    self.declaration.write_text(standalone + "\n")
                with self.assertRaises(ValueError):
                    module.source_snapshot()


if __name__ == "__main__":
    unittest.main()
