"""Ordinary-data counterexamples; no PackageReadback or execution cap is minted."""
from hashlib import sha256
import os
from pathlib import Path
import sys
import tempfile
import time
from types import MethodType, SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import benchmark_hia_kernel_package as adapter
import hia_kernel_command_archive as archive
import hia_kernel_package_profile as profile


def deadline():
    return time.monotonic_ns() + 5_000_000_000


class OrdinaryInventoryView:
    # An unbound-method data harness, deliberately not a PackageReadback.
    # It supplies actual ordinary file custody to isolate the inventory check.
    _assert_live = profile.PackageReadback._assert_live


class DepotInventoryControls(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="hia-neutral-inventory-")
        self.root = Path(self.temp.name)
        self.depot = self.root / "ordinary-directory"
        self.depot.mkdir(mode=0o700)
        path = self.depot / "neutral-data"
        path.write_bytes(b"ordinary data only\n")
        os.chmod(path, 0o600)
        self.physical = profile._Physical()
        self.physical.capture(path, 4096, deadline())
        self.view = OrdinaryInventoryView()
        self.view._physical, self.view._depot = self.physical, self.depot
        self.view._members = {"neutral-data": profile.pin(path.read_bytes())}
        self.view._depot_physical = profile._signature(
            os.fstat(self.physical.directories[str(self.depot)][0]))
        self.assertIsNot(type(self.view), profile.PackageReadback)

    def tearDown(self):
        self.physical.close()
        self.temp.cleanup()

    def test_new_member_after_initial_complete_read_cannot_pass_terminal_reread(self):
        profile.PackageReadback.check_files(self.view, deadline_ns=deadline())
        (self.depot / "new-unclaimed-member").write_bytes(b"ordinary extra data")
        with self.assertRaises(profile.ProfileError):
            profile.PackageReadback.check_files(self.view, deadline_ns=deadline())
        self.assertTrue(self.physical.failed)

    def test_add_then_remove_member_does_not_restore_original_directory_identity(self):
        extra = self.depot / "temporary-unclaimed-member"
        extra.write_bytes(b"ordinary transient data")
        extra.unlink()
        self.assertEqual(sorted(p.name for p in self.depot.iterdir()), sorted(self.view._members))
        self.assertNotEqual(profile._signature(self.depot.stat()), self.view._depot_physical)
        with self.assertRaises(profile.ProfileError):
            profile.PackageReadback.check_files(self.view, deadline_ns=deadline())
        self.assertTrue(self.physical.failed)


class OrdinaryFinalizationControls(unittest.TestCase):
    def test_failed_current_receipt_descriptors_are_reported_before_finally_closes_them(self):
        with tempfile.TemporaryDirectory(prefix="hia-neutral-fd-report-") as tmp:
            output = Path(tmp)
            directory = output / "command-00000"
            directory.mkdir(mode=0o700)
            physical = profile._Physical()
            try:
                for name in archive.NAMES:
                    path = directory / name
                    path.write_bytes(("ordinary data only: " + name + "\n").encode())
                    os.chmod(path, 0o600)
                    physical.capture(path, 4096, deadline())
                # This is only the reporting function's ordinary data view.
                # No constructor token, PackageReadback or OwnedCommand exists.
                state = SimpleNamespace(output=output, physical=physical,
                    package=SimpleNamespace(costs={"read_only_operations": []}),
                    archived_commands=[], started_ns=time.monotonic_ns(),
                    raw=b"ordinary-data-only\n", _journal_sequence=0,
                    _saved_rows={}, _saved_commands={}, _saved_fields={})
                state.report = profile.initial_report()
                state.report.update(commands=[], descriptor_custody={})
                state.save = MethodType(adapter._Campaign.save, state)
                result = adapter._Campaign.finalize(state, adapter.UnknownCommand("ordinary unresolved receipts"))
                self.assertEqual(len(physical.files), 7)
                for record in physical.files.values():
                    os.fstat(record.fd)
                self.assertEqual(result["descriptor_custody"]["held_historical_receipt_fds"], 7)
                self.assertFalse(result["qualified"])
                self.assertIsNone(result["complete_economic_cost"])
                self.assertIsNot(type(state), adapter._Campaign)
                self.assertIsNot(type(state.package), profile.PackageReadback)
            finally:
                physical.close()


if __name__ == "__main__":
    unittest.main()
