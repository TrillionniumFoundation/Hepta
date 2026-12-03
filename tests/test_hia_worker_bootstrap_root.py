"""Discovery startup root creation and unchanged admission boundaries.

These source/policy controls exercise the explicit HIA observation protocol.
They do not claim an installed bootstrap run: that separate native component
must execute the actual role images and preserve its original 120+3 budget.
"""
from __future__ import annotations

from pathlib import Path
import struct
import unittest

from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_worker_bootstrap_flow as author
from tools import generate_hia_worker_flow_packer as packer

ROOT = Path(__file__).resolve().parents[1]
BAD = 0xfffffffd
BOUND_ROOT, ROOT_CREATED, LEGACY_PATH, ROOT_RECHECKED = 8, 9, 10, 25
ROOT_BIND, ROOT_CREATE, ROOT_CHECK = 14, 28, 17
ATTEMPTED = 280


def word(data, offset):
    return struct.unpack_from("<Q", data, offset)[0]


def put(data, offset, value):
    struct.pack_into("<Q", data, offset, value)


def workspace(state=BOUND_ROOT, op=ROOT_BIND):
    data = bytearray(4096)
    for offset, value in ((0, state), (8, 7), (16, op)):
        put(data, offset, value)
    return data


def observation(work, status=0, *, directory=False):
    data = bytearray(104 if directory else 64)
    for offset, value in ((0, int.from_bytes(b"HIADFO01", "little")),
            (8, word(work, 8)), (16, word(work, 16)), (24, status)):
        put(data, offset, value)
    if directory:
        for offset, value in ((32, 9), (40, 40), (56, 40),
                (64, 1000), (72, 7), (80, 11), (88, 0o40700), (96, 1000)):
            put(data, offset, value)
    return data


class BootstrapRootSourceTests(unittest.TestCase):
    def test_policy_is_exact_normal_authoring_output(self):
        self.assertEqual((ROOT / author.SOURCE).read_bytes(),
            render_assembly(author.document(author.program(), author.SOURCE.stem)).encode())

    def test_packer_is_exact_normal_authoring_output(self):
        raw = render_assembly(packer.source_packer(
            (ROOT / packer.FLOW).read_bytes(), (ROOT / packer.PORTS).read_bytes(),
            packer.BOOTSTRAP_PACKER, kind="discovery-bootstrap",
            peers=(ROOT / packer.PEERS).read_bytes())).encode()
        self.assertEqual((ROOT / packer.BOOTSTRAP_PACKER).read_bytes(), raw)


class BootstrapRootPolicyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        def store(target, offset, value):
            target[offset] = value
        scope = {"length": len, "byte": lambda raw, at: raw[at],
                 "store": store, "choose": lambda condition, yes, no: yes if condition else no}
        exec(compile("from __future__ import annotations\n" + author.program(),
                     "<bootstrap-root-policy-control>", "exec"), scope)
        cls.policy = staticmethod(scope["bootstrap"])

    def call(self, obs, work):
        out = bytearray(b"\xa5" * 2048)
        before = bytes(obs)
        result = self.policy(obs, out, work)
        self.assertEqual(bytes(obs), before)
        return result, out, work

    def refused(self, obs, work):
        result, output, _ = self.call(obs, work)
        self.assertEqual(result, BAD)
        self.assertEqual(output, b"\xa5" * 2048)

    def test_missing_root_requests_one_creation_then_rebinds(self):
        for result_code in (0, 17):
            with self.subTest(create_result=result_code):
                work = workspace()
                result, command, work = self.call(observation(work, 2), work)
                self.assertEqual(result, 512)
                self.assertEqual((word(command, 16), word(work, 0), word(work, ATTEMPTED)),
                                 (ROOT_CREATE, ROOT_CREATED, 1))
                result, command, work = self.call(observation(work, result_code), work)
                self.assertEqual(result, 512)
                self.assertEqual((word(command, 16), word(work, 0)), (ROOT_BIND, BOUND_ROOT))
                result, command, work = self.call(observation(work, directory=True), work)
                self.assertEqual(word(command, 16), 15)
                self.assertEqual(word(work, 0), LEGACY_PATH)
                self.assertEqual(tuple(word(work, n) for n in (192, 200, 208)), (9, 7, 11))
                self.assertGreater(result, 512)

    def test_other_errno_malformed_observations_and_repeat_creation_refuse(self):
        for status in (0, 1, 5, 13, 17, 20, 30, 40):
            with self.subTest(bind_status=status):
                work = workspace()
                self.refused(observation(work, status), work)
        for state, op, status in ((BOUND_ROOT, ROOT_BIND, 2), (ROOT_CREATED, ROOT_CREATE, 0),
                                  (ROOT_CREATED, ROOT_CREATE, 17)):
            for offset in (8, 16, 32, 40, 48, 56):
                with self.subTest(state=state, offset=offset):
                    work = workspace(state, op)
                    obs = observation(work, status)
                    put(obs, offset, word(obs, offset) + 1)
                    self.refused(obs, work)
            work = workspace(state, op)
            self.refused(observation(work, status) + b"\0", work)
        for status in (1, 2, 5, 13, 20, 30, 40):
            with self.subTest(create_status=status):
                work = workspace(ROOT_CREATED, ROOT_CREATE)
                self.refused(observation(work, status), work)
        work = workspace()
        put(work, ATTEMPTED, 1)
        self.refused(observation(work, 2), work)

    def test_existing_root_owner_mode_and_descriptor_checks_remain(self):
        work = workspace()
        result, command, work = self.call(observation(work, directory=True), work)
        self.assertGreater(result, 512)
        self.assertEqual(word(command, 16), 15)
        self.assertEqual(word(work, ATTEMPTED), 0)
        for offset, value in ((24, 5), (32, 0), (32, 2), (32, 1 << 31),
                (88, 0o100600), (88, 0o120700), (88, 0o40720), (88, 0o40702), (96, 1001)):
            with self.subTest(offset=offset, value=value):
                work = workspace()
                obs = observation(work, directory=True)
                put(obs, offset, value)
                self.refused(obs, work)

    def test_final_recheck_requires_the_original_fd_device_and_inode(self):
        def ready():
            work = workspace(ROOT_RECHECKED, ROOT_CHECK)
            for offset, value in ((192, 9), (200, 7), (208, 11), (264, 13), (272, 128)):
                put(work, offset, value)
            return work
        work = ready()
        result, command, _ = self.call(observation(work, directory=True), work)
        self.assertEqual(result, 512)
        self.assertEqual(word(command, 16), 3)
        self.assertEqual(tuple(word(command, n) for n in (64, 72, 80)), (13, 8, 120))
        for offset, value in ((32, 10), (72, 8), (80, 12), (88, 0o40722), (96, 1001)):
            with self.subTest(offset=offset):
                work = ready()
                obs = observation(work, directory=True)
                put(obs, offset, value)
                self.refused(obs, work)


if __name__ == "__main__":
    unittest.main()
