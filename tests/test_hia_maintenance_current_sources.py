"""Finite source/file controls; no Runtime capture, parent, native or model."""
import argparse
from copy import deepcopy
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import time
import unittest
from unittest import mock

ARGUMENTS = argparse.ArgumentParser()
ARGUMENTS.add_argument("--subject", type=Path, required=True)
ARGUMENTS.add_argument("--scope-source", type=Path, required=True)
ARGS, REMAINING = ARGUMENTS.parse_known_args()
SPEC = importlib.util.spec_from_file_location("_current_sources_under_test", ARGS.subject)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)
SCOPE_RAW = ARGS.scope_source.read_bytes()
assert MODULE.pin(SCOPE_RAW) == {key: MODULE.SCOPE_PIN[key] for key in ("bytes", "sha256", "git_blob")}


def selection():
    return {"schema": MODULE.SCHEMA,
            "runtime": {"commit": "1" * 40, "tree": "2" * 40},
            "frontend": {"commit": "3" * 40, "tree": "4" * 40},
            "distribution": {"commit": "5" * 40, "tree": "6" * 40},
            "catalog_sha256": "7" * 64}


def interval():
    now = time.monotonic_ns()
    return {"origin_ns": now - 1_000_000, "deadline_ns": now - 1_000_000 + 180_000_000_000,
            "boot_id": Path("/proc/sys/kernel/random/boot_id").read_text().strip()}


class CurrentSourceControls(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-current-source-file-control-")
        self.root = Path(self.temporary.name)
        self.runtime = self.root / "runtime"
        self.file = self.runtime / MODULE.SCOPE_PATH
        self.file.parent.mkdir(parents=True)
        self.file.write_bytes(SCOPE_RAW)
        self.file.chmod(0o644)

    def tearDown(self):
        self.temporary.cleanup()

    def validate(self, value):
        raw = MODULE.encoded(value)
        return MODULE.selection(raw, sha256(raw).hexdigest())

    def test_complete_three_source_selection(self):
        expected = selection()
        self.assertEqual(self.validate(expected), expected)

    def test_wrong_whole_registration_digest(self):
        with self.assertRaises(ValueError):
            MODULE.selection(MODULE.encoded(selection()), "8" * 64)

    def test_missing_extra_and_untyped_source_fields(self):
        values = []
        value = selection(); del value["distribution"]; values.append(value)
        value = selection(); value["qualified"] = True; values.append(value)
        value = selection(); value["runtime"]["tree"] = True; values.append(value)
        value = selection(); value["frontend"]["commit"] = "0" * 40; values.append(value)
        value = selection(); value["distribution"]["tree"] = "A" * 40; values.append(value)
        for value in values:
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.validate(value)

    def test_distinct_real_source_roles_cannot_be_collapsed(self):
        value = selection()
        value["distribution"] = deepcopy(value["frontend"])
        with self.assertRaises(ValueError):
            self.validate(value)

    def test_duplicate_or_noncanonical_registration(self):
        raw = MODULE.encoded(selection())
        repeated = raw.replace(b'{"catalog_sha256":', b'{"schema":"duplicate","catalog_sha256":')
        for data in (raw + b"\n", repeated, json.dumps(selection(), indent=2).encode()):
            with self.subTest(bytes=len(data)), self.assertRaises(ValueError):
                MODULE.selection(data, sha256(data).hexdigest())

    def test_expired_original_interval_prevents_any_runtime_read(self):
        old = interval()
        old["origin_ns"] -= 181_000_000_000
        old["deadline_ns"] -= 181_000_000_000
        raw = MODULE.encoded(selection())
        with mock.patch.object(MODULE, "_bootstrap_bytes") as bootstrap:
            with self.assertRaises(ValueError):
                MODULE.capture_current_sources(registration_raw=raw,
                    registration_sha256=sha256(raw).hexdigest(), runtime_source=self.runtime,
                    frontend_source=self.root / "F", distribution_source=self.root / "D",
                    owner_interval=old)
        bootstrap.assert_not_called()

    def test_original_clock_rejects_wrong_boot_extended_or_boolean_time(self):
        values = []
        row = interval(); row["boot_id"] = "0" * 36; values.append(row)
        row = interval(); row["deadline_ns"] += 1; values.append(row)
        row = interval(); row["origin_ns"] = False; values.append(row)
        row = interval(); row["deadline_ns"] = float(row["deadline_ns"]); values.append(row)
        for row in values:
            with self.subTest(row=row), self.assertRaises(ValueError):
                MODULE.clock(row)

    def test_fixed_scope_fullbytes_read_without_executing_it(self):
        with mock.patch("builtins.compile", side_effect=AssertionError("source execution forbidden in this control")):
            raw, observed = MODULE._bootstrap_bytes(self.runtime)
        self.assertEqual(raw, SCOPE_RAW)
        self.assertEqual(observed["git_blob"], MODULE.SCOPE_PIN["git_blob"])
        self.assertEqual(observed["physical"][6], len(SCOPE_RAW))

    def test_same_extent_tail_byte_change_refused(self):
        replacement = SCOPE_RAW[:-1] + bytes([SCOPE_RAW[-1] ^ 1])
        self.file.write_bytes(replacement)
        with self.assertRaises(ValueError):
            MODULE._bootstrap_bytes(self.runtime)

    def test_symlink_bootstrap_refused(self):
        target = self.root / "unaltered.py"
        self.file.rename(target)
        self.file.symlink_to(target)
        with self.assertRaises((ValueError, OSError)):
            MODULE._bootstrap_bytes(self.runtime)

    def test_hardlinked_bootstrap_refused(self):
        os.link(self.file, self.root / "same-inode.py")
        with self.assertRaises(ValueError):
            MODULE._bootstrap_bytes(self.runtime)

    def test_bootstrap_mode_and_extent_refused(self):
        self.file.chmod(0o600)
        with self.assertRaises(ValueError):
            MODULE._bootstrap_bytes(self.runtime)
        self.file.chmod(0o644)
        self.file.write_bytes(SCOPE_RAW + b"\n")
        with self.assertRaises(ValueError):
            MODULE._bootstrap_bytes(self.runtime)

    def test_same_bytes_replacement_during_open_read_refused(self):
        original_read = MODULE.os.read
        fired = False
        def changing_read(fd, count):
            nonlocal fired
            value = original_read(fd, count)
            if not fired:
                fired = True
                replacement = self.root / "replacement.py"
                replacement.write_bytes(SCOPE_RAW)
                replacement.chmod(0o644)
                os.replace(replacement, self.file)
            return value
        with mock.patch.object(MODULE.os, "read", changing_read):
            with self.assertRaises(ValueError):
                MODULE._bootstrap_bytes(self.runtime)
        self.assertTrue(fired)

    def test_same_bytes_replacement_of_ancestor_refused(self):
        original_read = MODULE.os.read
        fired = False
        def changing_read(fd, count):
            nonlocal fired
            value = original_read(fd, count)
            if not fired:
                fired = True
                self.file.parent.rename(self.runtime / "tests-before")
                self.file.parent.mkdir()
                self.file.write_bytes(SCOPE_RAW)
                self.file.chmod(0o644)
            return value
        with mock.patch.object(MODULE.os, "read", changing_read):
            with self.assertRaises(ValueError):
                MODULE._bootstrap_bytes(self.runtime)

    def test_unrelated_new_sibling_does_not_fake_source_drift(self):
        original_read = MODULE.os.read
        fired = False
        def changing_read(fd, count):
            nonlocal fired
            value = original_read(fd, count)
            if not fired:
                fired = True
                (self.root / "unrelated-observer-output").mkdir()
            return value
        with mock.patch.object(MODULE.os, "read", changing_read):
            raw, _ = MODULE._bootstrap_bytes(self.runtime)
        self.assertEqual(raw, SCOPE_RAW)

    def test_canonical_directory_rejects_relative_components_and_alias(self):
        alias = self.root / "alias"
        alias.symlink_to(self.runtime, target_is_directory=True)
        values = ("relative", str(self.runtime) + "/", str(self.root) + "/./runtime",
                  str(self.root) + "/else/../runtime", str(self.root) + "//runtime", str(alias))
        for value in values:
            with self.subTest(value=value), self.assertRaises((ValueError, OSError)):
                MODULE.canonical_directory(value)
        self.assertEqual(MODULE.canonical_directory(self.runtime), self.runtime)

    def test_unregistered_reader_rejected_before_source_activity(self):
        empty = object.__new__(MODULE.CurrentParentSources)
        with mock.patch.object(empty, "check_files", side_effect=AssertionError("no source activity")) as read:
            for name in ("other.py", "../hia_current_native_campaign.py", "hia_workspace_artifact_transport.py", True):
                with self.subTest(name=name), self.assertRaises(ValueError):
                    empty.load_reader(name)
        read.assert_not_called()

    def test_unknown_source_capture_is_sticky(self):
        captured = MODULE.CurrentParentSources(MODULE._SEAL, None, None, {}, {}, {},
            interval(), {"parent_qualified": False})
        with mock.patch.object(MODULE, "_capture_binding", side_effect=ValueError("physical change")) as read:
            with self.assertRaises(ValueError):
                captured.check_files()
            with self.assertRaises(ValueError):
                captured.check_files()
            with self.assertRaises(ValueError):
                _ = captured.binding
        self.assertEqual(read.call_count, 1)
        self.assertEqual(len(captured.measurements), 1)
        self.assertFalse(hasattr(captured, "command"))
        self.assertFalse(hasattr(captured, "check_parent"))


if __name__ == "__main__":
    unittest.main(argv=[str(Path(__file__)), *REMAINING])
