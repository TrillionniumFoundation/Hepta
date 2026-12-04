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




class ColdArchiveReadWorkerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs, cls.before, cls.after = control.bound_sources(ROOT)

    def request(self):
        started = time.monotonic_ns()
        return {"schema": "hepta.cold-archive-read-workers.v2", "started_ns": started,
                "deadline_ns": started + 120 * 1000000000, "worker_count": 2,
                "reader_pin": {"neutral": "only this finite validator fixture"},
                "original_archive": control.ARCHIVE_PIN, "original_ids": control.ORIGINAL_IDS,
                "partitions": [control.partition_indices(0), control.partition_indices(1)],
                "members": ["neutral-member-" + str(index) for index in range(47)],
                "parent_pid": os.getpid(), "parent_pgid": os.getpgrp()}

    def test_full_source_code_cache_never_reuses_state_namespace_descriptor_or_results(self):
        raw = bytes(range(128)) * 600
        control.compiled_policy.cache_clear()
        with sealed(raw) as first_fd, sealed(raw) as second_fd:
            first = control.ReadPolicy(self.after, first_fd, len(raw),
                                       deadline_ns=time.monotonic_ns() + 60 * 1000000000)
            second = control.ReadPolicy(self.after, second_fd, len(raw),
                                        deadline_ns=time.monotonic_ns() + 60 * 1000000000)
            self.assertIs(first.advance.__code__, second.advance.__code__)
            self.assertIsNot(first.advance.__globals__, second.advance.__globals__)
            self.assertIsNot(first.state, second.state)
            self.assertIsNot(first.request, second.request)
            self.assertNotEqual(first.fd, second.fd)
            first.drive(501, {502})
            self.assertEqual(control.word(first.state, 2312), 65536)
            self.assertEqual(control.word(second.state, 2312), 0)
            self.assertEqual(second.stats["pread_calls"], 0)
            second.drive(501, {502})
            self.assertEqual(second.stats["pread_calls"], 1)
            self.assertEqual(first.state[800000:800032], second.state[800000:800032])
            self.assertEqual(control.compiled_policy.cache_info().hits, 1)
            changed = control.ReadPolicy(self.after + "\n# complete-byte distinct neutral input\n",
                                         second_fd, len(raw),
                                         deadline_ns=time.monotonic_ns() + 60 * 1000000000)
            self.assertIsNot(first.advance.__code__, changed.advance.__code__)
            self.assertEqual(control.compiled_policy.cache_info().misses, 2)

    def test_fixed_two_worker_partition_keeps_all_47_once(self):
        first, second = control.partition_indices(0), control.partition_indices(1)
        self.assertEqual((len(first), len(second)), (24, 23))
        self.assertEqual(set(first) & set(second), set())
        self.assertEqual(sorted(first + second), list(range(47)))
        for invalid in (-1, 2, True, 0.0, "0"):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                control.partition_indices(invalid)

    def test_worker_cannot_renew_deadline_replace_source_or_drop_assignment(self):
        import copy
        request = self.request()
        control.validate_request(request, 0, request["reader_pin"], request["started_ns"])
        for key, replacement in (("deadline_ns", request["deadline_ns"] + 1),
                                 ("reader_pin", {"replaced": True}),
                                 ("partitions", [list(range(38)), list(range(38, 47))]),
                                 ("worker_count", 3)):
            altered = copy.deepcopy(request)
            altered[key] = replacement
            with self.subTest(key=key), self.assertRaises(ValueError):
                control.validate_request(altered, 0, request["reader_pin"], request["started_ns"])
        with self.assertRaises(ValueError):
            control.validate_request(request, 1, request["reader_pin"], request["deadline_ns"])
        with self.assertRaises(ValueError):
            control.validate_request(request, 1, request["reader_pin"], request["started_ns"] - 1)

    def test_two_actual_neutral_child_waits_keep_same_owner_group_and_full_streams(self):
        import json
        import sys
        import tempfile
        code = ("import json,os,sys; "
                "print(json.dumps({'pid':os.getpid(),'ppid':os.getppid(),'pgid':os.getpgrp()})); "
                "sys.stderr.write('neutral child complete\\n')")
        commands = [[sys.executable, "-I", "-S", "-B", "-c", code] for _ in range(2)]
        with tempfile.TemporaryDirectory(prefix="hia-read-worker-neutral-") as directory:
            output = Path(directory)
            result = control.launch_two_workers(commands, output, time.monotonic_ns() + 10 * 1000000000)
            self.assertEqual(len({row["pid"] for row in result}), 2)
            for index, row in enumerate(result):
                raw = (output / ("worker-" + str(index)) / "stdout").read_bytes()
                observed = json.loads(raw)
                self.assertEqual(observed, {"pid": row["pid"], "ppid": os.getpid(), "pgid": os.getpgrp()})
                self.assertEqual(control.pin(raw), row["stdout"])
                self.assertEqual(row["returncode"], 0)
                self.assertTrue(row["direct_child_reaped"])
                self.assertFalse(row["descendant_cleanup_authority"])
                self.assertFalse(row["new_session"])
                with self.assertRaises(ChildProcessError):
                    os.waitpid(row["pid"], os.WNOHANG)

    def test_actual_failed_child_is_not_complete_pass_and_both_original_terminals_remain(self):
        import json
        import sys
        import tempfile
        commands = [[sys.executable, "-I", "-S", "-B", "-c", "import sys; print('retained failure'); sys.exit(7)"],
                    [sys.executable, "-I", "-S", "-B", "-c", "print('retained other child')"]]
        with tempfile.TemporaryDirectory(prefix="hia-read-worker-failed-neutral-") as directory:
            output = Path(directory)
            with self.assertRaises(ValueError):
                control.launch_two_workers(commands, output, time.monotonic_ns() + 10 * 1000000000)
            record = json.loads((output / "WORKER-LIFECYCLES.json").read_bytes())
            self.assertEqual([row["returncode"] for row in record["workers"]], [7, 0])
            self.assertTrue(record["actual_direct_children_reaped"])
            self.assertTrue(record["complete_group_echild_requires_original_outer_owner"])
            self.assertEqual((output / "worker-0/stdout").read_bytes(), b"retained failure\n")
            self.assertEqual((output / "worker-1/stdout").read_bytes(), b"retained other child\n")

    def test_expired_original_interval_dispatches_no_new_child(self):
        import json
        import tempfile
        from unittest import mock
        with tempfile.TemporaryDirectory(prefix="hia-read-worker-deadline-neutral-") as directory:
            output = Path(directory)
            with mock.patch.object(control.subprocess, "Popen") as launch, self.assertRaises(ValueError):
                control.launch_two_workers([["never"], ["never"]], output, time.monotonic_ns())
            launch.assert_not_called()
            record = json.loads((output / "WORKER-LIFECYCLES.json").read_bytes())
            self.assertEqual(record["workers"], [])
            self.assertFalse(record["actual_direct_children_reaped"])

if __name__ == "__main__":
    unittest.main()
