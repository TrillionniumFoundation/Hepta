"""Physical provider-byte controls only; no CLI or model process executes."""
from hashlib import sha256
from pathlib import Path
import os
import stat
import tempfile
import time
import unittest
from unittest.mock import patch

from tools import hia_maintenance_submissions as submissions


class ProviderCustodyControls(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="hia-provider-custody-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()

    def reference(self, raw=b"bounded-original-provider", *, mode=0o500):
        path = self.root / "provider"
        path.write_bytes(raw); path.chmod(mode)
        return {"path": str(path), "bytes": len(raw), "sha256": sha256(raw).hexdigest(), "mode": mode}

    def reader(self):
        return submissions.Readback(time.monotonic_ns() + 10_000_000_000)

    def test_equal_declared_identity_cannot_hide_changed_provider_binary(self):
        # Reuse existing neutral PROCESS/prompt/five-counter files. This is
        # deliberately not a qualified provider, parent, or maintenance task.
        from tests.test_hia_maintenance_submissions import ProviderReadbackControls
        helper = ProviderReadbackControls("runTest")
        helper.setUp(); self.addCleanup(helper.doCleanups)
        fixture = helper.fixture()
        (turns, unused), unused_binding = helper.verify(fixture)
        self.assertEqual(turns[0]["charged_model_tokens"], 17)
        reference = fixture[2]["provider"]["binary"]
        path = Path(reference["path"])
        original = path.read_bytes()
        path.chmod(0o700)
        path.write_bytes(original[:-1] + bytes([original[-1] ^ 1]))
        path.chmod(reference["mode"])
        self.assertNotEqual(sha256(path.read_bytes()).hexdigest(), reference["sha256"])
        with self.assertRaisesRegex(ValueError, "provider|bytes|digest|identity"):
            helper.verify(fixture)

    def test_existing_binary_bound_is_streamed_beyond_the_document_bound(self):
        # This is sparse neutral data, not an executable or a larger allowance.
        # The existing file-reference contract permits 512 MiB; ordinary JSON
        # documents remain limited to 64 MiB.
        path = self.root / "large-provider"
        tail = b"frozen-provider-tail"
        size = (65 << 20) + len(tail)
        with path.open("wb") as stream:
            stream.truncate(size); stream.seek(size - len(tail)); stream.write(tail)
        path.chmod(0o500)
        checksum = sha256()
        with path.open("rb") as stream:
            while chunk := stream.read(1 << 20):
                checksum.update(chunk)
        reference = {"path": str(path), "bytes": size, "sha256": checksum.hexdigest(), "mode": 0o500}
        actual_read, calls = os.read, []

        def read(fd, count):
            chunk = actual_read(fd, count)
            calls.append((count, len(chunk)))
            return chunk

        reader = self.reader()
        with patch.object(submissions.os, "read", side_effect=read):
            self.assertEqual(reader.verify_file(reference), reference)
            reader.terminal()
        self.assertTrue(all(request <= 1 << 20 for request, unused in calls))
        self.assertEqual(sum(returned for unused, returned in calls), 2 * size)
        self.assertEqual(reader.binding()["files"][str(path)]["reference"], reference)

    def test_terminal_read_rejects_a_same_extent_changed_tail(self):
        reference = self.reference()
        reader = self.reader(); reader.verify_file(reference)
        path = Path(reference["path"])
        path.chmod(0o700)
        with path.open("r+b") as stream:
            stream.seek(-1, os.SEEK_END); stream.write(b"!")
        path.chmod(reference["mode"])
        with self.assertRaisesRegex(ValueError, "bytes|identity"):
            reader.terminal()

    def test_identical_bytes_new_inode_does_not_replace_the_original(self):
        reference = self.reference()
        reader = self.reader(); reader.verify_file(reference)
        path = Path(reference["path"])
        replacement = self.root / "replacement"
        replacement.write_bytes(path.read_bytes()); replacement.chmod(reference["mode"])
        os.replace(replacement, path)
        with self.assertRaisesRegex(ValueError, "rebound"):
            reader.terminal()

    def test_mutation_after_a_chunk_was_read_cannot_hide_behind_matching_hash(self):
        reference = self.reference(b"A" * (2 << 20), mode=0o700)
        path = Path(reference["path"])
        before = path.stat()
        actual_read, calls = os.read, []

        def read(fd, count):
            chunk = actual_read(fd, count)
            if not calls and chunk:
                with path.open("r+b") as stream:
                    stream.write(b"B")
                os.utime(path, ns=(before.st_atime_ns, before.st_mtime_ns))
            calls.append(len(chunk))
            return chunk

        with patch.object(submissions.os, "read", side_effect=read):
            with self.assertRaisesRegex(ValueError, "physical identity changed"):
                self.reader().verify_file(reference)
        self.assertEqual(sum(calls), reference["bytes"])

    def test_deadline_expiry_during_stream_closes_the_original_descriptor(self):
        reference = self.reference(b"A" * ((1 << 20) + 1))
        deadline = time.monotonic_ns() + 10_000_000_000
        reader = submissions.Readback(deadline)
        actual_open, opened = os.open, []

        def opening(*args, **kwargs):
            descriptor = actual_open(*args, **kwargs)
            opened.append(descriptor)
            return descriptor

        with patch.object(submissions.os, "open", side_effect=opening), patch.object(
                submissions.time, "monotonic_ns", side_effect=[deadline - 2, deadline - 1, deadline]):
            with self.assertRaisesRegex(ValueError, "deadline expired"):
                reader.verify_file(reference)
        self.assertEqual(reader.deadline_ns, deadline)
        self.assertEqual(len(opened), 1)
        with self.assertRaises(OSError):
            os.fstat(opened[0])
        self.assertEqual(reader.rows, {})

    def test_symlink_hardlink_and_mode_changes_are_refused(self):
        reference = self.reference()
        original = Path(reference["path"])
        link = self.root / "symbolic"
        link.symlink_to(original)
        with self.assertRaises((OSError, ValueError)):
            self.reader().verify_file({**reference, "path": str(link)})
        hard = self.root / "hard"
        os.link(original, hard)
        with self.assertRaisesRegex(ValueError, "identity"):
            self.reader().verify_file(reference)
        hard.unlink(); original.chmod(0o700)
        with self.assertRaisesRegex(ValueError, "identity"):
            self.reader().verify_file(reference)

    def test_original_reference_bound_and_exact_types_fail_before_open(self):
        reference = self.reference()
        for changed in ({"bytes": (512 << 20) + 1}, {"bytes": True}, {"mode": True}, {"bytes": 0}):
            with self.subTest(changed=changed), patch.object(submissions.os, "open") as opening:
                with self.assertRaisesRegex(ValueError, "bounded complete physical"):
                    self.reader().verify_file({**reference, **changed})
                opening.assert_not_called()


if __name__ == "__main__":
    unittest.main()
