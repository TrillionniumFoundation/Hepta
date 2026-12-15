"""Exercise the actual authored entry policy with explicit Linux return values.

These are source-policy regression controls. They neither invoke syscalls nor
qualify a native release. The independent namespace probe and the actual
installed build have separate receipts.
"""
import ast
from pathlib import Path
import struct
import unittest


ROOT = Path(__file__).resolve().parents[1]
BASE = 2097152
U64 = (1 << 64) - 1


def policy_namespace():
    source = (ROOT / "tools/generate_hia_release_build_entry.py").read_bytes()
    tree = ast.parse(source)
    values = [node.value for node in tree.body if isinstance(node, ast.Assign)
              and any(isinstance(target, ast.Name) and target.id == "POLICY_SOURCE"
                      for target in node.targets)]
    if len(values) != 1:
        raise AssertionError("one actual policy source is required")
    policy = ast.literal_eval(values[0])
    if type(policy) is not str:
        raise AssertionError("policy must be the actual literal author input")
    namespace = dict(readbuf=bytes, mutbuf=bytearray, u64=int, u32=int,
                     byte=lambda buf, at: buf[at], length=len,
                     store=lambda buf, at, value: buf.__setitem__(at, value),
                     word_load=lambda buf, at: struct.unpack_from("<Q", buf, at)[0],
                     choose=lambda condition, yes, no: yes if condition else no)
    exec(compile(policy, "actual-release-entry-policy", "exec"), namespace)
    return namespace


class ReleaseEntryParentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.policy = policy_namespace()

    def setUp(self):
        self.output = bytearray(64)
        self.work = bytearray(8388608)

    def step(self, phase, value):
        result = self.policy["entry_start"](b"", self.output, self.work, phase, value)
        self.assertEqual(result, 1)
        return struct.unpack_from("<8Q", self.output)

    def word(self, at):
        return struct.unpack_from("<Q", self.work, at)[0]

    def put(self, at, value):
        struct.pack_into("<Q", self.work, at, value)

    def assert_exit(self, command, code):
        self.assertEqual(command, (60, code, 0, 0, 0, 0, 0, 0))
        self.assertEqual(self.word(0), 999)

    def test_visible_namespace_init_and_other_parents_keep_death_and_race_checks(self):
        for parent in (1, 2, 91, 2147483647):
            with self.subTest(parent=parent):
                self.setUp()
                self.assertEqual(self.step(2, parent), (157, 1, 15, 0, 0, 0, 0, 0))
                self.assertEqual(self.word(0), 3)
                self.assertEqual(self.word(BASE + 8), parent)
                self.assertEqual(self.step(3, 0), (110, 0, 0, 0, 0, 0, 0, 0))
                self.assertEqual(self.word(0), 4)
                self.assertEqual(self.step(4, parent), (39, 0, 0, 0, 0, 0, 0, 0))
                self.assertEqual(self.word(0), 701)
                self.assertEqual(self.word(BASE + 8), parent)

    def test_invisible_out_of_range_and_error_parents_refuse_before_prctl(self):
        for parent in (0, 2147483648, 1 << 63, U64):
            with self.subTest(parent=parent):
                self.setUp()
                self.put(BASE + 8, 123)
                self.assert_exit(self.step(2, parent), 65)
                self.assertEqual(self.word(BASE + 8), 123)

    def test_failed_parent_death_setup_refuses_before_parent_recheck(self):
        for errno in (1, 4, 12, 22):
            with self.subTest(errno=errno):
                self.setUp()
                self.put(BASE + 8, 1)
                self.assert_exit(self.step(3, (1 << 64) - errno), 74)
                self.assertEqual(self.word(BASE + 8), 1)

    def test_parent_change_after_setup_never_reaches_self_pid(self):
        for previous, current in ((1, 0), (1, 2), (1, 2147483648),
                                  (91, 0), (91, 1), (91, 92), (91, U64)):
            with self.subTest(previous=previous, current=current):
                self.setUp()
                self.put(BASE + 8, previous)
                self.step(3, 0)
                self.assert_exit(self.step(4, current), 65)
                self.assertEqual(self.word(BASE + 8), previous)
                self.assertEqual(self.word(BASE + 272), 0)

    def test_front_end_itself_still_cannot_be_pid_one(self):
        for identity in (0, 1, 2147483648, U64):
            with self.subTest(identity=identity):
                self.setUp()
                self.put(BASE + 272, 77)
                self.assert_exit(self.step(701, identity), 74)
                self.assertEqual(self.word(BASE + 272), 77)
        for identity in (2, 2147483647):
            with self.subTest(identity=identity):
                self.setUp()
                self.assertEqual(self.step(701, identity), (95, 63, 0, 0, 0, 0, 0, 0))
                self.assertEqual(self.word(BASE + 272), identity)
                self.assertEqual(self.word(0), 5)

    def test_original_deadline_and_clock_refusals_are_preserved(self):
        self.put(BASE + 224, 1800)
        self.put(BASE + 12288, 1234)
        self.put(BASE + 12296, 5678)
        self.assertEqual(self.step(7, 0),
                         (267, (1 << 64) - 100, BASE + 45056,
                          BASE + 32768, 4095, 0, 0, 60))
        self.assertEqual(self.word(BASE + 16), 3034000005678)
        self.assertEqual(self.word(BASE + 224), 1800)
        for seconds, nanoseconds, result, code in (
                (1, 1000000000, 0, 74),
                (1, 0, U64, 74),
                (9223372036, 854775807, 0, 65)):
            with self.subTest(seconds=seconds, nanoseconds=nanoseconds, result=result):
                self.setUp()
                self.put(BASE + 224, 1800)
                self.put(BASE + 12288, seconds)
                self.put(BASE + 12296, nanoseconds)
                self.assert_exit(self.step(7, result), code)
                self.assertEqual(self.word(BASE + 16), 0)

    def test_owner_request_uses_front_end_pid_and_unchanged_deadline(self):
        self.output = bytearray(67108864)
        self.put(BASE + 8, 1)
        self.put(BASE + 272, 2)
        deadline = 3034000005678
        self.put(BASE + 16, deadline)
        slots = (24, 32, 40, 88, 96, 104, 112, 120, 48, 56)
        for descriptor, offset in enumerate(slots, 3):
            self.put(BASE + offset, descriptor)
        self.put(BASE + 216, 3)
        self.put(BASE + 200, 16)
        self.work[BASE + 40960:BASE + 40963] = b"out"
        pins = bytes(range(160))
        self.work[BASE + 800:BASE + 960] = pins
        inventory = struct.pack("<8sQ", b"HIASPI01", 0)
        self.output[16777216:16777232] = inventory
        self.assertEqual(self.policy["request"](self.output, self.work), 1)
        expected = (struct.pack("<8s15Q", b"HIAOWN01", 2, deadline,
                                *range(3, 13), 3, 16, 0)
                    + pins + b"out" + inventory)
        self.assertEqual(self.output[33554432:33554432 + len(expected)], expected)
        self.assertEqual(self.word(BASE + 192), len(expected))
        self.assertEqual(self.word(BASE + 8), 1)


if __name__ == "__main__":
    unittest.main()
