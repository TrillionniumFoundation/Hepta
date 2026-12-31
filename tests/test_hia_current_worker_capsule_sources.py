"""Current capsule sources: exact roles, retained bytes and bounded VM behavior.

These are source/ABI component controls. They do not execute a Worker, install
a release, or replace the separate original native compilation receipts.
"""
import ast
from hashlib import sha256
from pathlib import Path
import struct
import unittest
from unittest.mock import patch

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_runtime import _Machine, _Owner, _View
from tools import generate_hia_worker_capsule_check as author
from tools import generate_hia_read_capsule as read
from tools import generate_hia_readonly_worker_capsule as other
from tools import hia_native_worker_capsule_roles as roles

ROOT = Path(roles.__file__).resolve().parents[1]
KINDS = ("read", "readonly", "native", "evaluate-replay", "evaluate-intake", "evaluate-full")
CAPACITY = 1 << 20
WORKSPACE = 2 << 20


def elf():
    body = bytearray(64)
    body[:6] = b"\x7fELF\x02\x01"
    body[18] = 62
    return bytes(body)


def frame(body, operation=2, role=1, digest=None):
    value = sha256(body).digest() if digest is None else digest
    return struct.pack("<8s3Q", b"HIAWCC01", operation, role, len(body)) + value + body


def word(value, offset):
    return struct.unpack_from("<Q", value, offset)[0]


class CurrentCapsuleSourceControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sources = {}
        cls.programs = {}
        cls.records = {}
        for kind in KINDS:
            text, record = author.render(kind)
            raw = text.encode()
            cls.sources[kind] = raw
            cls.records[kind] = record
            cls.programs[kind] = assemble_program(raw)

    def invoke(self, kind, raw, *, phase=1, mode=1, capacity=CAPACITY, workspace=WORKSPACE):
        program = self.programs[kind]
        machine = _Machine(program, 50_000_000, 64 << 20, None, 256)
        source = _Owner(-1, bytearray(raw))
        output = _Owner(-2, bytearray([165]) * capacity)
        scratch = bytearray(workspace)
        if workspace >= 24:
            struct.pack_into("<Q", scratch, 0, phase)
            struct.pack_into("<Q", scratch, 16, mode)
        work = _Owner(-3, scratch)
        before = bytes(scratch)
        result = machine.invoke(program.as_dict()["functions"][0],
            [_View(source, False), _View(output, True), _View(work, True)])[0]
        self.assertEqual(bytes(source.data), raw)
        return result, bytes(output.data), bytes(work.data), before

    def accepted(self, kind, raw):
        result, output, work, before = self.invoke(kind, raw)
        self.assertEqual(result, 0, kind)
        expected = bytearray([165]) * CAPACITY
        expected[:32] = bytes(32)
        expected[32:64] = raw[32:64]
        expected[64:88] = raw[8:32]
        expected[:8] = b"HIAWCO01"
        expected[8:40] = raw[32:64]
        self.assertEqual(output, expected)
        self.assertEqual((word(work, 0), word(work, 16), word(work, 88)), (1, 3, 40))
        self.assertEqual(work[1088:], before[1088:])

    def early_refusal(self, kind, raw, *, status=16, **kwargs):
        result, output, work, before = self.invoke(kind, raw, **kwargs)
        self.assertEqual(result, status)
        self.assertEqual(output, bytes([165]) * len(output))
        self.assertEqual(work, before)

    def policy_refusal(self, kind, raw):
        result, output, work, before = self.invoke(kind, raw)
        self.assertEqual(result, 16)
        expected = bytearray([165]) * CAPACITY
        expected[:32] = bytes(32)
        expected[32:64] = raw[32:64]
        expected[64:88] = raw[8:32]
        self.assertEqual(output, expected)
        self.assertEqual(work, before)

    def test_all_six_render_parse_and_preserve_original_module_limits(self):
        self.assertEqual(author.KINDS, KINDS)
        for kind, program in self.programs.items():
            with self.subTest(kind=kind):
                doc = program.as_dict()
                blocks = [b for f in doc["functions"] for b in f["blocks"]]
                self.assertLessEqual(len(blocks), 1536)
                self.assertLessEqual(max(len(f["blocks"]) for f in doc["functions"]), 256)
                self.assertLessEqual(sum(len(b["ops"]) for b in blocks), 8192)
                self.assertLessEqual(max(len(b["params"]) for b in blocks), 16)
                raw = self.sources[kind]
                self.assertEqual(self.records[kind]["source_bytes"], len(raw))
                self.assertEqual(self.records[kind]["sha256"], sha256(raw).hexdigest())

    def test_complete_retained_evaluate_full_is_byte_identical(self):
        path = ROOT / "examples/hia_bootstrap/source_worker_capsule_check_evaluate_full.hepta"
        self.assertEqual(self.sources["evaluate-full"], path.read_bytes())

    def test_all_ordered_role_declarations_match_current_authority(self):
        declared = {"read": read.ROLES, "readonly": other.ROLES, "native": other.NATIVE_ROLES,
            "evaluate-replay": other.replay_inventory(),
            "evaluate-intake": other.replay_inventory(intake=True), "evaluate-full": roles.inventory()}
        self.assertEqual(tuple(declared), KINDS)
        for kind, names in declared.items():
            self.assertEqual(tuple(names), roles.checked_roles(kind))
            self.assertEqual(len(set(names)), len(names))

    def test_current_bootstrap_count_enters_each_nonread_policy(self):
        for kind in KINDS[1:]:
            tree = ast.parse(author.source(kind))
            expressions = [n for n in ast.walk(tree) if isinstance(n, ast.Compare)
                and isinstance(n.left, ast.Call) and isinstance(n.left.func, ast.Name)
                and n.left.func.id == "capsule_word" and len(n.left.args) == 2
                and ast.unparse(n.left.args[1]) == "pack + 8"
                and any(isinstance(v, ast.Constant) and v.value == len(roles.BOOTSTRAP_FILES)
                        for v in n.comparators)]
            self.assertTrue(expressions, kind)

    def test_unknown_kind_and_current_kind_order_are_refused(self):
        for kind in (None, True, 0, [], {}, "", "evaluate_full", "read/../native"):
            with self.subTest(kind=repr(kind)), self.assertRaises(ValueError):
                author.source(kind)
        with patch.object(roles, "KINDS", tuple(reversed(KINDS))), self.assertRaises(ValueError):
            author.source("read")

    def test_changed_order_or_missing_role_is_refused(self):
        for changed in (tuple(reversed(other.ROLES)), other.ROLES[:-1]):
            with patch.object(other, "ROLES", changed), self.assertRaises(ValueError):
                author.source("readonly")

    def test_build_handshake_preserves_all_other_bytes(self):
        raw = struct.pack("<QQ", 1, 5) + b"build"
        for kind in KINDS:
            result, output, work, before = self.invoke(kind, raw, phase=0, mode=0)
            expected = bytearray(before);struct.pack_into("<Q", expected, 16, 1)
            self.assertEqual(result, 0)
            self.assertEqual(output, bytes([165]) * CAPACITY)
            self.assertEqual(work, expected)

    def test_build_handshake_refusals_are_readonly(self):
        good = struct.pack("<QQ", 1, 5) + b"build"
        for kind in KINDS:
            for raw in (good[:-1], good + b"x", good[:16] + b"Build",
                        struct.pack("<QQ", 0, 5) + b"build", struct.pack("<QQ", 1, 4) + b"build"):
                with self.subTest(kind=kind, raw=raw):
                    self.early_refusal(kind, raw, phase=0, mode=0)

    def test_finished_phase_is_terminal_without_mutation(self):
        for kind in KINDS:
            self.early_refusal(kind, b"", phase=2, mode=3, status=3)

    def test_wrong_phase_or_mode_is_refused_without_mutation(self):
        for kind in KINDS:
            for phase, mode in ((0, 1), (1, 0), (2, 1), (3, 3), ((1 << 64) - 1, 1)):
                self.early_refusal(kind, frame(elf()), phase=phase, mode=mode)

    def test_original_output_and_workspace_lower_bounds(self):
        for kind in KINDS:
            self.early_refusal(kind, frame(elf()), capacity=CAPACITY - 1, status=17)
            self.early_refusal(kind, frame(elf()), workspace=WORKSPACE - 1, status=17)

    def test_request_magic_length_and_extent_refused_before_output(self):
        good = frame(elf())
        for kind in KINDS:
            bad = bytearray(good);bad[0] ^= 1
            other_length = bytearray(good);struct.pack_into("<Q", other_length, 24, 65)
            for raw in (b"", good[:63], bytes(bad), bytes(other_length), good + b"x"):
                self.early_refusal(kind, raw)

    def test_elf_first_and_last_actual_role_accept(self):
        for kind in KINDS:
            for role in (1, len(roles.checked_roles(kind))):
                with self.subTest(kind=kind, role=role):
                    self.accepted(kind, frame(elf(), role=role))

    def test_unknown_role_and_operation_refused_before_hash(self):
        for kind in KINDS:
            for role in (0, len(roles.checked_roles(kind)) + 1, (1 << 64) - 1):
                self.policy_refusal(kind, frame(elf(), role=role))
            self.policy_refusal(kind, frame(elf(), operation=9))

    def test_elf_shape_rejections_preserve_policy_first_write_domain(self):
        variations = [elf()[:63]]
        for offset, value in ((0, 0), (4, 1), (5, 2), (18, 0), (19, 1)):
            raw = bytearray(elf());raw[offset] = value;variations.append(bytes(raw))
        for kind in KINDS:
            for body in variations:
                self.policy_refusal(kind, frame(body))

    def test_wrong_expected_hash_keeps_exact_computed_digest_and_canaries(self):
        body = elf();actual = sha256(body).digest()
        expected_hash = bytes([actual[0] ^ 1]) + actual[1:]
        raw = frame(body, digest=expected_hash)
        for kind in KINDS:
            result, output, work, before = self.invoke(kind, raw)
            self.assertEqual(result, 16)
            expected = bytearray([165]) * CAPACITY
            expected[:32] = actual;expected[32:64] = expected_hash;expected[64:88] = raw[8:32]
            self.assertEqual(output, expected)
            self.assertEqual(work[1088:], before[1088:])

    def test_both_typed_json_roles_use_their_own_current_ordinals(self):
        body = b"{" + b" " * 61 + b"}\n"
        for kind in KINDS:
            names = roles.checked_roles(kind)
            for name in ("hia-typed-workspace.json", "hia-typed-workspace-nominal.json"):
                if name in names:
                    ordinal = names.index(name) + 1
                    self.accepted(kind, frame(body, role=ordinal))
                    self.policy_refusal(kind, frame(elf(), role=ordinal))
                    self.policy_refusal(kind, frame(body[:-1] + b" ", role=ordinal))

    def test_json_body_does_not_enter_an_ordinary_elf_role(self):
        body = b"{" + b" " * 61 + b"}\n"
        for kind in KINDS:
            self.policy_refusal(kind, frame(body, role=1))

    def test_retained_read_manifest_accepts_complete_current_role_rows(self):
        count = len(roles.checked_roles("read"));at = 40 + 48 * count
        body = bytearray(at + 312 + 3)
        struct.pack_into("<5Q", body, 0, int.from_bytes(b"HIARCP01", "little"), 1, count, 315, 0)
        for index in range(count):
            struct.pack_into("<2Q", body, 40 + index * 48, index + 1, 64)
        struct.pack_into("<7Q", body, at, int.from_bytes(b"HIARWD01", "little"), 0, 0, 1, 1, 1, 0)
        body[-3:] = b"abc"
        self.accepted("read", frame(bytes(body), operation=1, role=0))
        for offset in (16, 40, at):
            changed = bytearray(body);changed[offset] ^= 1
            self.policy_refusal("read", frame(bytes(changed), operation=1, role=0))

    def test_manifest_operation_cannot_use_an_image_role(self):
        for kind in KINDS:
            self.policy_refusal(kind, frame(elf(), operation=1, role=1))


if __name__ == "__main__":
    unittest.main()
