"""Ordinary-file descriptor and identity controls; no child or native dispatch.

These controls create only seven-file byte inventories. They never create an
OwnedCommand, PackageReadback, actual terminal, proof or study admission.
"""
from hashlib import sha256
import inspect
import os
from pathlib import Path
import pickle
import sys
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import benchmark_hia_kernel_package as adapter
import hia_kernel_command_archive as archive
import hia_kernel_package_profile as profile


def deadline():
    return time.monotonic_ns() + 5_000_000_000


class OrdinaryDirectoryControls(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-neutral-receipt-")
        self.base = Path(self.temporary.name)
        self.root = self.base / "ancestor" / "root"
        self.root.mkdir(mode=0o700, parents=True)
        self.physical = profile._Physical()

    def tearDown(self):
        self.physical.close()
        self.temporary.cleanup()

    def originals(self, label="ordinary-000", names=archive.NAMES):
        directory = self.root / label
        directory.mkdir(mode=0o700)
        raw = {}
        for name in names:
            # Deliberately not valid owner JSON or an executable.
            raw[name] = ("ordinary-data-only " + name + "\n").encode()
            path = directory / name
            path.write_bytes(raw[name])
            os.chmod(path, 0o600)
            self.physical.capture(path, 4096, deadline())
        return directory, raw

    def freeze(self, label="ordinary-000"):
        directory, raw = self.originals(label)
        cap = archive.freeze_directory(self.physical, self.root, directory, deadline_ns=deadline())
        return cap, directory, raw

    def test_complete_originals_release_only_historical_descriptors(self):
        directory, raw = self.originals()
        original_fds = [record.fd for record in self.physical.files.values()]
        directory_fd = self.physical.directories[str(directory)][0]
        root_fd = self.physical.directories[str(self.root)][0]
        before = len(os.listdir("/proc/self/fd"))
        cap = archive.freeze_directory(self.physical, self.root, directory, deadline_ns=deadline())
        after = len(os.listdir("/proc/self/fd"))
        self.assertEqual(before - after, 8)
        self.assertEqual(self.physical.files, {})
        self.assertNotIn(str(directory), self.physical.directories)
        for fd in [*original_fds, directory_fd]:
            with self.assertRaises(OSError):
                os.fstat(fd)
        os.fstat(root_fd)
        cap.check_files(deadline_ns=deadline())
        self.assertEqual(cap.ref_bytes("stdout", deadline_ns=deadline()), raw["stdout"])
        document = cap.document
        self.assertEqual(document["retained_receipt_file_descriptors"], 0)
        self.assertIs(document["grants_process_terminal_or_descendant_authority"], False)
        self.assertIs(document["grants_study_or_package_admission"], False)
        self.assertIsNot(type(cap), profile.PackageReadback)
        self.assertIsNot(type(cap), adapter.OwnedCommand)
        self.assertIsNone(cap.costs["complete_economic_cost"])
        self.assertEqual(set(document["files"]), set(archive.NAMES))
        for name, original in raw.items():
            self.assertEqual(document["files"][name]["sha256"], sha256(original).hexdigest())

    def test_plain_json_cannot_create_original_byte_custody(self):
        with self.assertRaises(archive.ArchiveError):
            archive.FrozenDirectoryReadback(None, self.physical, self.root, "ordinary", (), {}, [])
        with self.assertRaises(archive.ArchiveError):
            archive.freeze_directory({"complete": True}, self.root, self.root / "ordinary",
                                     deadline_ns=deadline())

    def test_original_byte_custody_cannot_be_serialized(self):
        cap, unused, raw = self.freeze()
        with self.assertRaises(TypeError):
            pickle.dumps(cap)

    def test_missing_original_name_is_not_replaced_with_empty_bytes(self):
        directory, unused = self.originals(names=archive.NAMES[:-1])
        with self.assertRaises(archive.ArchiveError):
            archive.freeze_directory(self.physical, self.root, directory, deadline_ns=deadline())
        self.assertEqual(len(self.physical.files), 6)

    def test_extra_original_name_is_not_ignored(self):
        directory, unused = self.originals()
        (directory / "extra").write_bytes(b"unclaimed ordinary data")
        with self.assertRaises(archive.ArchiveError):
            archive.freeze_directory(self.physical, self.root, directory, deadline_ns=deadline())
        self.assertTrue(self.physical.failed)

    def test_capture_then_replace_cannot_be_archived(self):
        directory, raw = self.originals()
        replacement = self.base / "replacement"
        replacement.write_bytes(raw["stdout"])
        os.chmod(replacement, 0o600)
        os.replace(replacement, directory / "stdout")
        with self.assertRaises(archive.ArchiveError):
            archive.freeze_directory(self.physical, self.root, directory, deadline_ns=deadline())
        self.assertTrue(self.physical.failed)

    def test_same_bytes_new_inode_after_archive_is_sticky(self):
        cap, directory, raw = self.freeze()
        original = directory / "stdout"
        moved = self.base / "moved-original"
        original.rename(moved)
        original.write_bytes(raw["stdout"])
        os.chmod(original, 0o600)
        with self.assertRaises(archive.ArchiveError):
            cap.check_files(deadline_ns=deadline())
        self.assertTrue(self.physical.failed)
        os.replace(moved, original)
        with self.assertRaises(archive.ArchiveError):
            cap.check_files(deadline_ns=deadline())
        with self.assertRaises(archive.ArchiveError):
            unused = cap.document

    def test_growth_and_restoration_cannot_remove_refusal(self):
        cap, directory, raw = self.freeze()
        (directory / "stdout").write_bytes(raw["stdout"] + b"growth")
        with self.assertRaises(archive.ArchiveError):
            cap.check_files(deadline_ns=deadline())
        (directory / "stdout").write_bytes(raw["stdout"])
        with self.assertRaises(archive.ArchiveError):
            cap.ref_bytes("stdout", deadline_ns=deadline())
        operations = cap.costs["read_only_operations"]
        self.assertFalse(operations[-1]["complete"])
        self.assertGreaterEqual(operations[-1]["end_ns"], operations[-1]["start_ns"])

    def test_reading_one_name_rechecks_other_originals(self):
        cap, directory, unused = self.freeze()
        path = directory / "OWNER.json.request.json"
        raw = path.read_bytes()
        path.write_bytes(b"X" + raw[1:])
        with self.assertRaises(archive.ArchiveError):
            cap.ref_bytes("stdout", deadline_ns=deadline())
        self.assertTrue(self.physical.failed)

    def test_mode_change_preserves_unknown_cost_instead_of_validity(self):
        cap, directory, unused = self.freeze()
        os.chmod(directory / "stderr", 0o640)
        with self.assertRaises(archive.ArchiveError):
            cap.check_files(deadline_ns=deadline())
        self.assertIsNone(cap.costs["complete_economic_cost"])
        self.assertFalse(cap.costs["read_only_operations"][-1]["complete"])

    def test_terminal_directory_replacement_is_refused(self):
        cap, directory, raw = self.freeze()
        old = self.root / "moved-directory"
        directory.rename(old)
        directory.mkdir(mode=0o700)
        for name, content in raw.items():
            (directory / name).write_bytes(content)
        with self.assertRaises(archive.ArchiveError):
            cap.check_files(deadline_ns=deadline())

    def test_ancestor_replacement_is_refused_even_with_original_open_root(self):
        cap, directory, unused = self.freeze()
        ancestor = self.root.parent
        ancestor.rename(self.base / "old-ancestor")
        ancestor.mkdir(mode=0o700)
        self.root.mkdir(mode=0o700)
        with self.assertRaises(archive.ArchiveError):
            cap.check_files(deadline_ns=deadline())
        self.assertTrue(self.physical.failed)

    def test_deadline_expiry_is_sticky_and_records_actual_failed_interval(self):
        cap, unused, raw = self.freeze()
        with self.assertRaises(profile.ProfileError):
            cap.check_files(deadline_ns=time.monotonic_ns() - 1)
        self.assertTrue(self.physical.failed)
        operation = cap.costs["read_only_operations"][-1]
        self.assertFalse(operation["complete"])
        self.assertGreaterEqual(operation["end_ns"], operation["start_ns"])
        with self.assertRaises(archive.ArchiveError):
            cap.check_files(deadline_ns=deadline())

    def test_uncaptured_name_is_never_arbitrary_read_authority(self):
        cap, unused, raw = self.freeze()
        with self.assertRaises(archive.ArchiveError):
            cap.ref_bytes("../other", deadline_ns=deadline())

    def test_two_hundred_directories_do_not_retain_fourteen_hundred_file_fds(self):
        # This is byte-custody stress under the existing descriptor limit,
        # not two hundred process launches or successful benchmark rows.
        self.physical._directory(self.root, deadline())
        baseline = len(os.listdir("/proc/self/fd"))
        capabilities = []
        maximum = baseline
        for index in range(200):
            directory, raw = self.originals("ordinary-" + str(index))
            maximum = max(maximum, len(os.listdir("/proc/self/fd")))
            cap = archive.freeze_directory(self.physical, self.root, directory, deadline_ns=deadline())
            capabilities.append(cap)
            self.assertEqual(len(os.listdir("/proc/self/fd")), baseline)
        self.assertEqual(maximum - baseline, 8)
        self.assertEqual(self.physical.files, {})
        for cap in capabilities:
            cap.check_files(deadline_ns=deadline())
        self.assertEqual(len(os.listdir("/proc/self/fd")), baseline)
        self.assertTrue(all(cap.document["retained_receipt_file_descriptors"] == 0
                            for cap in capabilities))
        print("ordinary archive FD control:", {"directories": len(capabilities),
            "receipt_files": len(capabilities) * 7, "baseline_fds": baseline,
            "maximum_observed_fds": maximum, "final_fds": len(os.listdir("/proc/self/fd")),
            "native_or_child_executions": 0})


class DescriptorDomainControls(unittest.TestCase):
    def test_actual_required_domain_fits_existing_1024_without_raising_limit(self):
        self.assertEqual(adapter.descriptor_requirement(12), 734)
        self.assertLessEqual(adapter.descriptor_requirement(12), 1024)
        self.assertEqual(adapter.MAX_NONPACKAGE_FILES, 192)
        self.assertEqual(adapter.MAX_DIRECTORIES_PER_READER, 64)
        self.assertNotIn("setrlimit", inspect.getsource(adapter.run_original))

    def test_boolean_or_negative_original_count_is_not_an_allowance(self):
        for value in (True, -1, 65537):
            with self.assertRaises(adapter.CampaignError):
                adapter.descriptor_requirement(value)


if __name__ == "__main__":
    unittest.main()

