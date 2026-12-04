"""Finite read-slice controls; no native archive owner or qualification run."""
from __future__ import annotations
from contextlib import contextmanager
import errno
import fcntl
import os
from pathlib import Path
import struct
import time
import unittest

from tools import hia_cold_archive_window_readback as control

ROOT = Path(__file__).resolve().parents[1]


@contextmanager
def sealed(raw):
    fd = os.memfd_create("archive-window-neutral-control", os.MFD_CLOEXEC | os.MFD_ALLOW_SEALING)
    try:
        os.fchmod(fd, 0o600)
        offset = 0
        while offset < len(raw):
            n = os.write(fd, raw[offset:])
            if n <= 0:
                raise RuntimeError("neutral fixture short write")
            offset += n
        fcntl.fcntl(fd, fcntl.F_ADD_SEALS, 15)
        yield fd
    finally:
        os.close(fd)


def normal(raw, magic=b"HIAQAZ01"):
    return struct.pack("<8s3Q", magic, len(raw), len(raw), 0) + raw


def reference(raw_size, prior):
    return struct.pack("<8s4Q", b"HIAQAZ03", raw_size, 8, 3, prior)


class ColdArchiveWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs, cls.before, cls.after = control.bound_sources(ROOT)

    def policy(self, fd, size, **kwargs):
        return control.ReadPolicy(self.after, fd, size,
                                  deadline_ns=time.monotonic_ns() + 60 * 1000000000, **kwargs)

    def test_complete_source_inverse_and_original_validation_paths(self):
        relation = control.source_relation(self.before, self.after)
        for name in ("advance", "deadline", "journal_bytes", "unpack_chunk", "unpack_chunk_rle",
                     "chunk_fingerprint", "chunk_cache_store", "hashing", "transfer",
                     "inventory", "archiving", "sealing"):
            self.assertIn(name, relation["unchanged_functions"])
        self.assertTrue(relation["admission_whole_ast_inverse"])
        self.assertTrue(relation["scanner_whole_ast_inverse"])
        self.assertEqual(relation["extra_product_fds"], 0)
        self.assertEqual(relation["workspace_bytes"], 4194304)
        self.assertFalse(relation["hardware_or_full_program_proof"])

    def test_all_byte_offsets_around_window_edges_match_original_requested_bytes(self):
        raw = bytes(range(256)) * 769
        with sealed(raw) as fd:
            old = control.ReadPolicy(self.before, fd, len(raw),
                                     deadline_ns=time.monotonic_ns() + 60 * 1000000000)
            new = self.policy(fd, len(raw))
            for offset in (0, 1, 31, 32, 65503, 65504, 65505, 65520, 65535, 65536, 131040,
                           131041, 131072, len(raw) - 32):
                for item in (old, new):
                    control.put(item.state, 2032, offset)
                    item.drive(501, {502})
                self.assertEqual(old.state[800000:800032], raw[offset:offset + 32])
                self.assertEqual(new.state[800000:800032], raw[offset:offset + 32])
            self.assertLess(new.stats["pread_calls"], old.stats["pread_calls"])

    def test_all_three_physical_profiles_and_maximum_payload_keep_direct_prior_reads(self):
        first = normal(bytes(range(64)))
        second = normal(bytes(range(256)) * 255 + bytes(range(224)), b"HIAQAZ02")
        self.assertEqual(len(second), 65536)
        raw = first + reference(64, 0) * 7 + second
        prior = len(first) + 40 * 7
        raw += reference(65504, prior) * 3 + first
        with sealed(raw) as fd:
            result = control.replay_fd(self.before, self.after, fd, len(raw),
                                       time.monotonic_ns() + 60 * 1000000000)
        self.assertTrue(result["all_returned_bytes_equal"])
        self.assertEqual(result["physical_chunks"], 13)
        self.assertEqual(result["back_reference_chunks"], 10)
        self.assertEqual(result["complete_returned_requests"], 46)
        self.assertEqual(result["old"]["clock_calls"], 13)
        self.assertEqual(result["new"]["clock_calls"], 13)
        self.assertLess(result["new"]["pread_calls"], result["old"]["pread_calls"])
        self.assertFalse(result["original_journal_semantic_admission_or_execution_qualified"])

    def test_partial_then_eintr_then_full_read_publishes_only_complete_window(self):
        raw = bytes(range(256)) * 600
        calls = []
        policy = None
        def interrupted(fd, count, offset):
            calls.append((count, offset, control.word(policy.state, 2312),
                          bytes(policy.state[800000:800032])))
            if len(calls) == 1:
                return os.pread(fd, 7, offset)
            if len(calls) == 2:
                raise OSError(errno.EINTR, "neutral interrupted read")
            return os.pread(fd, count, offset)
        with sealed(raw) as fd:
            policy = self.policy(fd, len(raw), pread=interrupted)
            policy.state[800000:800032] = b"Z" * 32
            policy.drive(501, {502})
            self.assertEqual(calls[:2], [(65536, 0, 0, b"Z" * 32),
                                        (65529, 7, 0, b"Z" * 32)])
            self.assertEqual(calls[2], (65529, 7, 0, b"Z" * 32))
            self.assertEqual(control.word(policy.state, 2312), 65536)
            self.assertEqual(policy.state[800000:800032], raw[:32])
            self.assertEqual(policy.stats["pread_returned_bytes"], 65536)
            self.assertEqual(policy.stats["eintr_returns"], 1)

    def test_eof_after_partial_read_refuses_without_publishing(self):
        raw = bytes(range(256)) * 300
        calls = 0
        def short(fd, count, offset):
            nonlocal calls
            calls += 1
            return os.pread(fd, 11, offset) if calls == 1 else b""
        with sealed(raw) as fd:
            policy = self.policy(fd, len(raw), pread=short)
            policy.state[800000:800032] = b"Q" * 32
            with self.assertRaises(control.PolicyExit) as error:
                policy.drive(501, {502})
            self.assertEqual(error.exception.code, 74)
            self.assertEqual(control.word(policy.state, 2312), 0)
            self.assertEqual(policy.state[800000:800032], b"Q" * 32)

    def test_error_after_partial_read_refuses_without_publishing(self):
        raw = bytes(range(256)) * 300
        calls = 0
        def broken(fd, count, offset):
            nonlocal calls
            calls += 1
            if calls == 1:
                return os.pread(fd, 13, offset)
            raise OSError(errno.EIO, "neutral read error")
        with sealed(raw) as fd:
            policy = self.policy(fd, len(raw), pread=broken)
            with self.assertRaises(control.PolicyExit) as error:
                policy.drive(501, {502})
            self.assertEqual(error.exception.code, 74)
            self.assertEqual(control.word(policy.state, 2312), 0)

    def test_oversized_return_is_rejected_before_cache_becomes_valid(self):
        raw = bytes(range(256)) * 300
        with sealed(raw) as fd:
            policy = self.policy(fd, len(raw), pread=lambda descriptor, count, offset: b"X" * (count + 1))
            with self.assertRaises(control.PolicyExit) as error:
                policy.drive(501, {502})
            self.assertEqual(error.exception.code, 74)
            self.assertEqual(control.word(policy.state, 2312), 0)

    def test_failed_refill_invalidates_a_previous_window(self):
        raw = bytes(range(256)) * 600
        with sealed(raw) as fd:
            policy = self.policy(fd, len(raw))
            policy.drive(501, {502})
            self.assertEqual(control.word(policy.state, 2312), 65536)
            policy.pread = lambda descriptor, count, offset: b""
            control.put(policy.state, 2032, 65536)
            with self.assertRaises(control.PolicyExit) as error:
                policy.drive(501, {502})
            self.assertEqual(error.exception.code, 74)
            self.assertEqual(control.word(policy.state, 2312), 0)

    def test_cache_hit_still_checks_each_original_physical_deadline(self):
        raw = normal(bytes(range(64))) * 2
        with sealed(raw) as fd:
            for source in (self.before, self.after):
                deadline = 7000000000
                now = [deadline - 1]
                policy = control.ReadPolicy(source, fd, len(raw), deadline_ns=deadline, clock=lambda: now[0])
                policy.drive(500, {502})
                reads = policy.stats["pread_calls"]
                control.put(policy.state, 2032, 96)
                now[0] = deadline
                with self.assertRaises(control.PolicyExit) as error:
                    policy.drive(500, {502})
                self.assertEqual(error.exception.code, 124)
                self.assertEqual(policy.stats["pread_calls"], reads)
                self.assertEqual(policy.stats["clock_calls"], 2)

    def test_component_reader_rejects_unsealed_or_wrong_size_input(self):
        fd = os.memfd_create("unsealed-neutral", os.MFD_CLOEXEC | os.MFD_ALLOW_SEALING)
        try:
            os.write(fd, b"x" * 64)
            with self.assertRaises(ValueError):
                self.policy(fd, 64)
            fcntl.fcntl(fd, fcntl.F_ADD_SEALS, 15)
            with self.assertRaises(ValueError):
                self.policy(fd, 63)
            with self.assertRaises(OSError) as error:
                os.pwrite(fd, b"z", 0)
            self.assertEqual(error.exception.errno, errno.EPERM)
        finally:
            os.close(fd)

    def test_original_read_extent_and_target_bounds_cannot_be_widened(self):
        raw = bytes(range(128))
        with sealed(raw) as fd:
            for target, count, offset in ((799999, 1, 0), (865536, 1, 0), (800000, 65537, 0),
                                          (800000, 0, 0), (800000, 32, 97), (800000, 1, 129)):
                policy = self.policy(fd, len(raw))
                action = policy.window_read(policy.request, policy.output, policy.state,
                                            target, count, offset, 502)
                self.assertEqual(action, 1)
                self.assertEqual(control.word(policy.output, 0), 60)
                self.assertEqual(control.word(policy.output, 8), 74)
                self.assertEqual(control.word(policy.state, 2312), 0)
                self.assertEqual(policy.stats["pread_calls"], 0)

    def test_empty_original_member_performs_no_reads_and_grants_no_execution(self):
        with sealed(b"") as fd:
            result = control.replay_fd(self.before, self.after, fd, 0,
                                       time.monotonic_ns() + 60 * 1000000000)
        self.assertEqual(result["physical_chunks"], 0)
        self.assertEqual(result["complete_returned_requests"], 0)
        self.assertEqual(result["old"]["pread_calls"], 0)
        self.assertEqual(result["new"]["pread_calls"], 0)
        self.assertFalse(result["original_journal_semantic_admission_or_execution_qualified"])


if __name__ == "__main__":
    unittest.main()
