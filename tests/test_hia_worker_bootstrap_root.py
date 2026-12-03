"""Admission controls for creating one missing native Worker state-root leaf.

The fixtures inject kernel observations into the actual generated HIA policy.
They do not perform filesystem effects or qualify an installed Worker; the
separate native component gate exercises those effects and a fresh request.
"""
from pathlib import Path
import struct
import unittest

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_runtime import _Machine, _Owner, _View

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "examples/hia_bootstrap/worker_bootstrap_flow.hepta"
BAD = 0xfffffffd
BOUND_ROOT, ROOT_CREATED, ROOT_REOPENED, LEGACY_PATH = 8, 9, 10, 11
ROOT_BIND, ROOT_CREATE, PATH_EFFECT = 14, 22, 15


def observation(sequence, operation, error=0, *, descriptor=0, payload=b""):
    return struct.pack("<8Q", int.from_bytes(b"HIADFO01", "little"),
                       sequence, operation, error, descriptor, len(payload), 0, len(payload)) + payload


def directory(*, uid=1000, owner=1000, mode=0o40700, device=7, inode=19):
    return struct.pack("<5Q", uid, device, inode, mode, owner)


class Policy:
    def __init__(self, checked, state=BOUND_ROOT, operation=ROOT_BIND):
        self.checked = checked
        self.entry = checked.as_dict()["functions"][0]
        self.state = bytearray(4096)
        struct.pack_into("<3Q", self.state, 0, state, 10, operation)

    def call(self, error=0, *, descriptor=0, payload=b"", sequence=None, operation=None):
        seq, op = struct.unpack_from("<2Q", self.state, 8)
        raw = observation(seq if sequence is None else sequence,
                          op if operation is None else operation,
                          error, descriptor=descriptor, payload=payload)
        owners = (_Owner(-1, bytearray(raw)), _Owner(-2, bytearray(2048)), _Owner(-3, self.state))
        machine = _Machine(self.checked, 100000000, 16 << 20, None, 128)
        count = machine.invoke(self.entry, [_View(owners[0], False), _View(owners[1], True),
                                           _View(owners[2], True)])[0]
        if bytes(owners[0].data) != raw:
            raise AssertionError("the read-only observation changed")
        return count, bytes(owners[1].data)


class WorkerBootstrapRootTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.checked = assemble_program(SOURCE.read_bytes())

    def policy(self, state=BOUND_ROOT, operation=ROOT_BIND):
        return Policy(self.checked, state, operation)

    def command(self, result, expected_operation):
        count, output = result
        self.assertGreaterEqual(count, 512)
        self.assertLessEqual(count, 2048)
        self.assertEqual(output[:8], b"HIADFC01")
        self.assertEqual(struct.unpack_from("<Q", output, 16)[0], expected_operation)

    def test_only_exact_missing_root_observation_authorizes_creation(self):
        policy = self.policy()
        self.command(policy.call(2), ROOT_CREATE)
        self.assertEqual(struct.unpack_from("<3Q", policy.state), (ROOT_CREATED, 11, ROOT_CREATE))
        for error in (1, 5, 13, 17, 20, 22, 30, 40):
            with self.subTest(error=error):
                self.assertEqual(self.policy().call(error)[0], BAD)
        self.assertEqual(self.policy().call(2, descriptor=4, payload=directory())[0], BAD)

    def test_created_and_competing_root_both_require_reopen(self):
        for result in (0, 17):
            with self.subTest(result=result):
                policy = self.policy()
                self.command(policy.call(2), ROOT_CREATE)
                self.command(policy.call(result), ROOT_BIND)
                self.assertEqual(struct.unpack_from("<3Q", policy.state), (ROOT_REOPENED, 12, ROOT_BIND))
                self.command(policy.call(descriptor=4, payload=directory()), PATH_EFFECT)
                self.assertEqual(struct.unpack_from("<Q", policy.state)[0], LEGACY_PATH)
                self.assertEqual(struct.unpack_from("<3Q", policy.state, 192), (4, 7, 19))

    def test_creation_failure_does_not_loop_or_admit_extra_payload(self):
        for error in (1, 2, 5, 13, 20, 22, 28, 30, 40):
            with self.subTest(error=error):
                self.assertEqual(self.policy(ROOT_CREATED, ROOT_CREATE).call(error)[0], BAD)
        self.assertEqual(self.policy(ROOT_CREATED, ROOT_CREATE).call(0, payload=directory())[0], BAD)
        self.assertEqual(self.policy(ROOT_CREATED, ROOT_CREATE).call(17, payload=directory())[0], BAD)
        self.assertEqual(self.policy(ROOT_REOPENED, ROOT_BIND).call(2)[0], BAD)

    def test_existing_owned_root_preserves_original_admission(self):
        for mode in (0o40700, 0o40750, 0o40755):
            with self.subTest(mode=mode):
                policy = self.policy()
                self.command(policy.call(descriptor=4, payload=directory(mode=mode)), PATH_EFFECT)
                self.assertEqual(struct.unpack_from("<Q", policy.state)[0], LEGACY_PATH)

    def test_unsafe_or_changed_root_is_refused_after_eexist_too(self):
        invalid = (
            {"owner": 1001}, {"mode": 0o40720}, {"mode": 0o40702},
            {"mode": 0o40777}, {"mode": 0o100700}, {"mode": 0o120700},
        )
        for state in (BOUND_ROOT, ROOT_REOPENED):
            for values in invalid:
                with self.subTest(state=state, values=values):
                    self.assertEqual(self.policy(state).call(descriptor=4, payload=directory(**values))[0], BAD)
            for descriptor in (0, 1, 2, 2147483648):
                with self.subTest(state=state, descriptor=descriptor):
                    self.assertEqual(self.policy(state).call(descriptor=descriptor, payload=directory())[0], BAD)

    def test_creation_receipts_cannot_cross_ticket_or_operation(self):
        for state, operation in ((BOUND_ROOT, ROOT_BIND), (ROOT_CREATED, ROOT_CREATE), (ROOT_REOPENED, ROOT_BIND)):
            with self.subTest(state=state):
                policy = self.policy(state, operation)
                self.assertEqual(policy.call(2, sequence=9)[0], BAD)
                self.assertEqual(self.policy(state, operation).call(2, operation=99)[0], BAD)

    def test_failed_reopen_preserves_failure_without_a_second_create(self):
        for result in (0, 17):
            policy = self.policy()
            self.command(policy.call(2), ROOT_CREATE)
            self.command(policy.call(result), ROOT_BIND)
            before = bytes(policy.state)
            self.assertEqual(policy.call(2)[0], BAD)
            self.assertEqual(bytes(policy.state), before)


if __name__ == "__main__":
    unittest.main()
