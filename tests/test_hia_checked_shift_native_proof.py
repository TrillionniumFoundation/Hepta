"""Real-Core VM controls for the separate HIAPRF04 coordinator.

Synthetic child responses below exercise sequencing, frame bounds and typed
refusal only. They do not prove the child formulas or qualify a native verifier.
The actual children and final native receipts require the separate native gate.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import struct
import unittest

from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_program_runtime import _Machine, _Owner, _View
from tools import generate_hia_checked_shift_proof as author
from tools.hia_selfhost_limits import MAX_FUNCTIONS, MAX_BLOCKS, MAX_INSTRUCTIONS

ROOT = Path(__file__).resolve().parents[1]
STEPS, HEAP, DEPTH = 10_000_000, 64 * 1024 * 1024, 256


def word(data, offset):
    return int.from_bytes(data[offset:offset + 8], "little")


def put(data, offset, value):
    data[offset:offset + 8] = value.to_bytes(8, "little")


def object_file(text_offset=64, text_size=16):
    # A complete bounded ELF section fixture; child binding remains synthetic.
    # Production always receives the independent binder's complete decision.
    data = bytearray(512)
    data[:16] = b"\x7fELF\x02\x01\x01\x00" + bytes(8)
    struct.pack_into("<HHIQQQIHHHHHH", data, 16,
                     1, 62, 1, 0, 0, 256, 0, 64, 0, 0, 64, 3, 2)
    names = b"\x00.text\x00.shstrtab\x00"
    data[192:192 + len(names)] = names
    struct.pack_into("<IIQQQQIIQQ", data, 320,
                     1, 1, 6, 0, text_offset, text_size, 0, 0, 16, 0)
    struct.pack_into("<IIQQQQIIQQ", data, 384,
                     7, 3, 0, 0, 192, len(names), 0, 0, 1, 0)
    data[text_offset:text_offset + text_size] = bytes(range(text_size))
    return data


def frame(magic=b"HIAPRF04", profile=7, budget=1000, core=b"C", obj=None, final=bytes(128)):
    obj = object_file() if obj is None else obj
    return magic + struct.pack("<5Q", profile, budget, len(core), len(obj), len(final)) + core + obj + final


def subject():
    data = bytearray(360)
    data[:8] = b"HIAPSU04"
    for offset, value in ((8, 2), (16, 7), (24, 2), (32, 40), (40, 1)):
        put(data, offset, value)
    data[64:65] = b"f"
    data[320:328] = b"HIABVP01"
    return data


def binding():
    data = bytearray(136)
    data[:8] = b"HIAEBNR1"
    put(data, 8, 64)
    put(data, 24, 16)
    return data


def machine():
    data = bytearray(72)
    data[:8] = b"HIAMOPR1"
    put(data, 48, 2)
    return data


def projection():
    data = bytearray(120)
    data[:8] = b"HIABVC01"
    return data


def obligation(role, verdict):
    data = bytearray(120)
    data[:8] = b"HIAPROR1"
    put(data, 8, role)
    put(data, 16, verdict)
    put(data, 48, 40)
    return data


class Harness:
    def __init__(self, program, raw=None, output_bytes=author.OUTPUT_LIMIT, work_bytes=author.WORK_LIMIT):
        self.program = program
        self.source = _Owner(1, bytearray(frame() if raw is None else raw))
        self.output = _Owner(2, bytearray(output_bytes))
        self.work = _Owner(3, bytearray(work_bytes))
        self.steps = []

    @property
    def w(self):
        return self.work.data

    @property
    def o(self):
        return self.output.data

    def clock(self, nanos):
        seconds, fraction = divmod(nanos, 1_000_000_000)
        put(self.w, 112, seconds)
        put(self.w, 120, fraction)

    def call(self, response=None):
        if response is not None:
            offset = word(self.w, 32)
            self.w[offset:offset + len(response)] = response
            put(self.w, 64, len(response))
        interpreter = _Machine(self.program, STEPS, HEAP, None, DEPTH)
        name = self.program.as_dict()["functions"][0]["name"]
        result = interpreter.invoke(interpreter.functions[name],
                                    [_View(self.source, False), _View(self.output, True),
                                     _View(self.work, True)])
        if len(result) != 1:
            raise AssertionError("one length or dispatch result is required")
        self.steps.append((result[0], tuple(word(self.w, x) for x in range(0, 80, 8))))
        return result[0]

    def to_subject(self):
        assert self.call() == 1
        assert self.call(b"C" * 32) == 1
        assert self.call(b"O" * 32) == 1
        assert self.call(b"E" * 32) == 1
        assert word(self.w, 0) == 4
        return self

    def to_binding(self):
        self.to_subject()
        assert self.call(subject()) == 1
        return self

    def to_text(self):
        self.to_binding()
        assert self.call(binding()) == 1
        return self

    def to_machine(self):
        self.to_text()
        assert self.call(b"L" * 32) == 1
        return self

    def to_projection(self):
        self.to_machine()
        assert self.call(machine()) == 1
        return self

    def to_obligation(self):
        self.to_projection()
        assert self.call(projection()) == 1
        return self

    def to_identity(self):
        self.to_obligation()
        for role in range(5):
            assert self.call(obligation(role, 1 if role == 0 else 2)) == 1
        assert word(self.w, 0) == 10
        return self


class NativeProofCoordinatorSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.legacy_raw = (ROOT / author.LEGACY_PATH).read_bytes()
        cls.legacy = assemble_program(cls.legacy_raw)
        cls.document, cls.relation = author.composition(cls.legacy_raw)
        cls.generated = render_assembly(cls.document).encode()
        cls.program = assemble_program(cls.generated)

    def h(self, *args, **kwargs):
        return Harness(self.program, *args, **kwargs)

    def assertFailure(self, h, length, status, phase, reason=0):
        self.assertEqual(length, author.RECEIPT_HEAD)
        self.assertEqual(h.o[:8], b"HIAPRX04")
        self.assertEqual([word(h.o, at) for at in (8, 16, 24, 32)], [status, 7, phase, reason])
        self.assertEqual(h.o[40:80], bytes(40))
        self.assertEqual(h.o[176:author.RECEIPT_HEAD], bytes(author.RECEIPT_HEAD - 176))
        self.assertEqual(h.o[80:176], b"C" * 32 + b"O" * 32 + b"E" * 32)

    def test_complete_legacy_identity_and_retained_bodies(self):
        self.assertEqual(sha256(self.legacy_raw).hexdigest(), author.LEGACY_SHA256)
        old = {fn["name"]: fn for fn in self.legacy.as_dict()["functions"]}
        new = {fn["name"]: fn for fn in self.document["functions"]}
        self.assertEqual(len(old), 97)
        self.assertEqual(len(author.RETAINED_NAMES), 35)
        for name in author.RETAINED_NAMES:
            self.assertEqual(new[name], old[name])
        self.assertNotIn("f0", new)
        self.assertEqual(self.relation["retained_names"], list(author.RETAINED_NAMES))

    def test_actual_closed_graph_and_unchanged_compiler_capacities(self):
        functions = self.document["functions"]
        by_name = {fn["name"]: fn for fn in functions}
        self.assertEqual(set(by_name), author._closure(by_name, {functions[0]["name"]}))
        counts = (len(functions), sum(len(fn["blocks"]) for fn in functions),
                  sum(len(b["ops"]) for fn in functions for b in fn["blocks"]))
        for count, bound in zip(counts, (MAX_FUNCTIONS, MAX_BLOCKS, MAX_INSTRUCTIONS)):
            self.assertLessEqual(count, bound)
        self.assertEqual(self.document["schema"], "hepta.hia.program.v8")
        self.assertFalse(self.relation["legacy_profile_admission_widened"])
        self.assertFalse(self.relation["native_execution_qualified"])

    def test_complete_retained_source_drift_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "complete retained"):
            author.document(self.legacy_raw + b"\n")
        with self.assertRaisesRegex(ValueError, "complete retained"):
            author.document(bytearray(self.legacy_raw))

    def test_exact_profile_four_frame_admission(self):
        h = self.h()
        self.assertEqual(h.call(), 1)
        self.assertEqual([word(h.w, at) for at in (0, 8, 16, 24, 32, 40)],
                         [1, 6, 48, 1, author.DIGEST, 32])
        self.assertEqual(word(h.w, 160), 7)
        self.assertEqual(word(h.w, author.MODE_SLOT), author.MODE_MAGIC)
        self.assertEqual(word(h.w, 128), 1_000_000_000)

    def test_old_request_magics_and_all_old_profiles_are_refused(self):
        for magic in (b"HIAPRF01", b"HIAPRF02", b"HIAPRF03", b"HIASP001", b"HIASP002"):
            self.assertEqual(self.h(raw=frame(magic=magic)).call(), 0)
        for profile in (*range(7), 8, (1 << 64) - 1):
            self.assertEqual(self.h(raw=frame(profile=profile)).call(), 0)

    def test_request_size_budget_and_file_boundaries(self):
        good = frame()
        for raw in (good[:47], good[:-1], good + b"x", frame(core=b""), frame(obj=bytes(63)),
                    frame(final=bytes(63)), frame(budget=99), frame(budget=60001)):
            self.assertEqual(self.h(raw=raw).call(), 0)
        for budget in (100, 60000):
            self.assertEqual(self.h(raw=frame(budget=budget)).call(), 1)
        bad = bytearray(good)
        put(bad, 24, author.FILE_LIMIT + 1)
        self.assertEqual(self.h(raw=bad).call(), 0)

    def test_output_and_workspace_capacities_are_exact(self):
        for output, work in ((author.OUTPUT_LIMIT - 1, author.WORK_LIMIT),
                             (author.OUTPUT_LIMIT + 1, author.WORK_LIMIT),
                             (author.OUTPUT_LIMIT, author.WORK_LIMIT - 1),
                             (author.OUTPUT_LIMIT, author.WORK_LIMIT + 1)):
            self.assertEqual(self.h(output_bytes=output, work_bytes=work).call(), 0)

    def test_clock_nanoseconds_overflow_and_deadline_addition_are_rejected(self):
        h = self.h()
        put(h.w, 120, 1_000_000_000)
        self.assertEqual(h.call(), 0)
        h = self.h()
        put(h.w, 112, author.MAX_SECONDS + 1)
        self.assertEqual(h.call(), 0)
        h = self.h()
        h.clock(author.MAX_U64 - 50_000_000)
        self.assertEqual(h.call(), 0)
        h = self.h(raw=frame(budget=100))
        h.clock(author.MAX_U64 - 100_000_000)
        self.assertEqual(h.call(), 1)
        self.assertEqual(word(h.w, 128), author.MAX_U64)

    def test_backward_clock_cannot_keep_a_positive_result(self):
        h = self.h()
        h.clock(10)
        h.to_subject()
        h.clock(9)
        self.assertFailure(h, h.call(), author.INCOMPLETE, 4, author.BAD_CLOCK)

    def test_deadline_before_three_hashes_has_no_typed_receipt(self):
        h = self.h(raw=frame(budget=100))
        self.assertEqual(h.call(), 1)
        h.clock(100_000_000)
        self.assertEqual(h.call(b"C" * 32), 0)
        self.assertEqual(h.o[:8], bytes(8))

    def test_deadline_after_three_hashes_preserves_only_all_raw_identities(self):
        h = self.h(raw=frame(budget=100)).to_subject()
        h.o[176:author.RECEIPT_HEAD] = b"X" * (author.RECEIPT_HEAD - 176)
        h.clock(100_000_000)
        self.assertFailure(h, h.call(), author.DEADLINE, 4)

    def test_child_failure_is_typed_incomplete_after_all_hashes(self):
        h = self.h().to_subject()
        put(h.w, 72, 1)
        self.assertFailure(h, h.call(), author.INCOMPLETE, 4, author.CHILD_FAILURE)

    def test_three_raw_hashes_are_ordered_and_subject_uses_exact_core_extent(self):
        h = self.h().to_subject()
        self.assertEqual(h.o[80:176], b"C" * 32 + b"O" * 32 + b"E" * 32)
        self.assertEqual([word(h.w, at) for at in (0, 8, 16, 24, 32, 40)],
                         [4, 1, 48, 1, author.SUBJECT, author.SUBJECT_CAP])
        h = self.h()
        h.call()
        self.assertEqual(h.call(bytes(31)), 0)

    def test_subject_requires_exact_new_magic_and_profile(self):
        for offset, value in ((0, int.from_bytes(b"HIAPSU01", "little")), (16, 6), (16, 8)):
            h = self.h().to_subject()
            data = subject()
            put(data, offset, value)
            self.assertFailure(h, h.call(data), author.INCOMPLETE, 4)

    def test_subject_all_limits_reserved_words_and_graph_partition(self):
        for offset, value in ((8, 7), (24, 0), (24, 1025), (32, 39), (40, 0),
                              (40, 257), (48, 1), (56, 1)):
            h = self.h().to_subject()
            data = subject()
            put(data, offset, value)
            self.assertFailure(h, h.call(data), author.INCOMPLETE, 4)

    def test_export_binding_retains_full_object_final_and_symbol_relations(self):
        h = self.h().to_binding()
        self.assertEqual(h.o[208:209], b"f")
        self.assertEqual(word(h.o, 64), 1)
        self.assertEqual(h.w[author.HEADER:author.HEADER + 8], b"HIAEBND2")
        self.assertEqual([word(h.w, author.HEADER + at) for at in (8, 16, 24)], [512, 128, 1])
        self.assertEqual([word(h.w, at) for at in (0, 8, 16, 24, 48, 56)],
                         [5, 2, author.WORK_OFFSET + author.HEADER, 288, 49, 640])

    def test_loader_diagnostic_preserves_exact_refusal_and_never_success(self):
        h = self.h().to_binding()
        data = bytearray(40)
        data[:8] = b"HIAEBNX1"
        put(data, 8, 2)
        put(data, 16, author.LOADER_SECTION_REFUSAL)
        self.assertFailure(h, h.call(data), author.OUTSIDE_PROFILE, 5, author.LOADER_SECTION_REFUSAL)
        h = self.h().to_binding()
        put(data, 24, 1)
        self.assertFailure(h, h.call(data), author.INCOMPLETE, 5)

    def test_binding_extent_is_complete_and_bounds_final_text(self):
        for offset, value in ((8, 129), (24, 0), (24, 65)):
            h = self.h().to_binding()
            data = binding()
            put(data, offset, value)
            self.assertFailure(h, h.call(data), author.INCOMPLETE, 5)
        h = self.h().to_text()
        self.assertEqual([word(h.w, at) for at in (0, 8, 16, 24)],
                         [6, 6, 48 + 1 + 512 + 64, 16])

    def test_machine_flag_is_explicit_unsigned_shift_bit_not_profile_formula(self):
        h = self.h().to_machine()
        self.assertEqual(h.o[176:208], b"L" * 32)
        self.assertEqual(h.w[author.HEADER:author.HEADER + 8], b"HIAMOP01")
        self.assertEqual([word(h.w, author.HEADER + at) for at in (8, 16)], [2, 1])
        self.assertNotEqual(word(h.w, author.HEADER + 16), (1 << (7 - 2)) - 1)
        self.assertEqual([word(h.w, at) for at in (8, 48, 56)],
                         [3, author.WORK_OFFSET + author.BINDING, 136])

    def test_machine_and_subject_graphs_are_joined_without_relabeling(self):
        h = self.h().to_projection()
        self.assertEqual(h.w[author.FRAME:author.FRAME + 8], b"HIAOBV01")
        self.assertEqual([word(h.w, author.FRAME + at) for at in (8, 16)], [40, 72])
        self.assertEqual(h.w[author.FRAME + 24:author.FRAME + 64], subject()[320:])
        self.assertEqual(h.w[author.FRAME + 64:author.FRAME + 136], machine())
        self.assertEqual(word(h.w, author.REGISTER_DEPTH_SLOT), 2)

    def test_projection_full_extent_and_request_magic_are_required(self):
        for data in (bytes(119), bytearray(b"NOPE0000" + bytes(112)), bytes(author.PROJECTION_OUTPUT + 1)):
            h = self.h().to_projection()
            self.assertFailure(h, h.call(data), author.INCOMPLETE, 8)
        h = self.h().to_obligation()
        self.assertEqual(word(h.w, 216), 0)
        self.assertEqual(word(h.w, 224), author.RECEIPT_HEAD)
        self.assertEqual(h.w[author.HEADER:author.HEADER + 8], b"HIAPROQ1")

    def test_all_five_obligations_are_ordered_and_success_waits_for_two_identity_hashes(self):
        h = self.h().to_obligation()
        for role in range(5):
            self.assertEqual(word(h.w, 216), role)
            self.assertEqual(word(h.w, author.HEADER + 8), role)
            self.assertEqual(word(h.w, 56), 0 if role < 3 else 120)
            self.assertEqual(h.call(obligation(role, 1 if role == 0 else 2)), 1)
        self.assertEqual(word(h.w, 0), 10)
        self.assertEqual(word(h.w, 8), 7)
        self.assertEqual(h.call(b"K" * 32), 1)
        self.assertEqual(word(h.w, 0), 11)
        self.assertEqual(word(h.w, 8), 6)
        length = h.call(b"T" * 32)
        self.assertEqual(length, 464 + 5 * 128 + 72)
        self.assertEqual(h.o[:8], b"HIAPRR04")
        self.assertEqual([word(h.o, at) for at in (8, 16, 24, 32, 40, 48, 56, 64, 72)],
                         [1, 7, 2, 2, 5, 64, 16, 1, 2])
        end = length - 72
        self.assertEqual(word(h.o, end), 128)
        self.assertEqual(h.o[end + 8:end + 40], b"T" * 32)
        self.assertEqual(h.o[end + 40:end + 72], b"K" * 32)

    def test_unknown_timeout_wrong_role_and_wrong_early_status_never_become_proof(self):
        cases = ((0, 0), (0, 2), (0, 3), (1, 0), (1, 1), (2, 1), (3, 0), (4, 3))
        for target, observed in cases:
            h = self.h().to_obligation()
            for role in range(target):
                self.assertEqual(h.call(obligation(role, 1 if role == 0 else 2)), 1)
            self.assertFailure(h, h.call(obligation(target, observed)), author.INCOMPLETE, 9)
        h = self.h().to_obligation()
        self.assertFailure(h, h.call(obligation(1, 1)), author.INCOMPLETE, 9)

    def test_counterexample_roles_three_and_four_do_not_get_success_or_identity_tail(self):
        for target in (3, 4):
            h = self.h().to_obligation()
            for role in range(target):
                self.assertEqual(h.call(obligation(role, 1 if role == 0 else 2)), 1)
            length = h.call(obligation(target, 1))
            self.assertEqual(length, 464 + 128 * (target + 1))
            self.assertEqual(h.o[:8], b"HIAPRR04")
            self.assertEqual([word(h.o, at) for at in (8, 16, 40)], [2, 7, target + 1])
            self.assertEqual(word(h.w, 0), 9)

    def test_obligation_formula_witness_table_partition_is_exact(self):
        for offset, value in ((48, 41), (56, 1), (64, 1)):
            h = self.h().to_obligation()
            data = obligation(0, 1)
            put(data, offset, value)
            self.assertFailure(h, h.call(data), author.INCOMPLETE, 9)

    def test_obligation_output_cursor_and_role_bounds_fail_closed(self):
        for offset, value in ((216, 5), (224, 0), (224, author.OUTPUT_LIMIT - 7),
                              (224, author.OUTPUT_LIMIT - 127)):
            h = self.h().to_obligation()
            put(h.w, offset, value)
            self.assertFailure(h, h.call(obligation(0, 1)), author.INCOMPLETE, 9)

    def test_remaining_solver_budget_is_not_reset_between_obligations(self):
        h = self.h(raw=frame(budget=1000)).to_obligation()
        self.assertEqual(word(h.w, author.HEADER + 16), 1000)
        h.clock(500_000_000)
        self.assertEqual(h.call(obligation(0, 1)), 1)
        self.assertEqual(word(h.w, author.HEADER + 16), 500)
        h.clock(950_000_000)
        self.assertFailure(h, h.call(obligation(1, 2)), author.INCOMPLETE, 9)

    def test_final_identity_hash_length_and_object_extent_are_mandatory(self):
        h = self.h().to_identity()
        self.assertFailure(h, h.call(bytes(31)), author.INCOMPLETE, 10)
        h = self.h().to_identity()
        put(h.w, 144, 70)
        self.assertFailure(h, h.call(b"K" * 32), author.INCOMPLETE, 10)
        h = self.h().to_identity()
        h.call(b"K" * 32)
        self.assertFailure(h, h.call(bytes(31)), author.INCOMPLETE, 11)

    def test_final_deadline_clears_prepared_success_before_any_receipt_can_return(self):
        h = self.h(raw=frame(budget=100)).to_identity()
        self.assertEqual(h.o[:8], b"HIAPRR04")
        self.assertEqual(word(h.o, 8), 1)
        h.clock(100_000_000)
        self.assertFailure(h, h.call(b"K" * 32), author.DEADLINE, 10)
        h = self.h(raw=frame(budget=100)).to_identity()
        h.call(b"K" * 32)
        h.clock(100_000_000)
        self.assertFailure(h, h.call(b"T" * 32), author.DEADLINE, 11)

    def test_state_cannot_switch_to_legacy_or_simd_profile(self):
        for offset, value in ((160, 6), (author.TYPED_REQUEST_SLOT, 0),
                              (author.REGISTER_MODE_SLOT, 0), (author.SIMD_ISA_SLOT, 1),
                              (author.MODE_SLOT, 0)):
            h = self.h().to_subject()
            put(h.w, offset, value)
            self.assertEqual(h.call(subject()), 0)

    def test_canonical_entry_retains_exact_current_canonicalizer_body(self):
        old = {fn["name"]: fn for fn in self.legacy.as_dict()["functions"]}
        new = {fn["name"]: fn for fn in self.document["functions"]}
        closure = author._closure(old, {"f24"})
        for name in closure:
            self.assertEqual(new[name], old[name])
        self.assertEqual(self.relation["symbols"]["canonical_wire"], "f24")

    def test_failure_magic_is_distinct_and_never_legacy_receipt_adoption(self):
        h = self.h().to_subject()
        self.assertFailure(h, h.call(bytes(360)), author.INCOMPLETE, 4)
        self.assertNotIn(bytes(h.o[:8]), (b"HIAPRR01", b"HIAPRR03", b"HIAPRX01"))
        self.assertEqual(self.relation["request_magic"], "HIAPRF04")
        self.assertEqual(self.relation["receipt_magic"], "HIAPRR04")
        self.assertFalse(self.relation["installed_worker_profile_qualified"])


    def test_object_text_hash_uses_admitted_section_offset_and_exact_complete_span(self):
        for offset in (64, 128, 496):
            with self.subTest(offset=offset):
                obj = object_file(text_offset=offset)
                h = self.h(raw=frame(obj=obj)).to_identity()
                self.assertEqual(word(h.w, author.OBJECT_TEXT_OFFSET_SLOT), offset)
                self.assertEqual(h.call(b"K" * 32), 1)
                self.assertEqual([word(h.w, at) for at in (0, 8, 16, 24)],
                                 [11, 6, 48 + 1 + offset, 16])
                start = word(h.w, 16)
                bound_text = bytes(h.source.data[start:start + word(h.w, 24)])
                self.assertEqual(bound_text, bytes(obj[offset:offset + 16]))
                if offset != 64:
                    self.assertNotEqual(bound_text, bytes(obj[64:80]))
                digest = sha256(bound_text).digest()
                size = h.call(digest)
                end = size - 72
                self.assertEqual(h.o[:8], b"HIAPRR04")
                self.assertEqual(word(h.o, 8), 1)
                self.assertEqual(h.o[end + 8:end + 40], digest)
                self.assertEqual(h.o[end + 40:end + 72], b"K" * 32)
        self.assertFalse(self.relation["object_text_offset_assumed"])

    def test_object_text_identity_requires_complete_elf_header_fields(self):
        cases = ((0, 1, 0), (7, 1, 3), (8, 8, 1), (16, 2, 3),
                 (18, 2, 183), (20, 4, 0), (52, 2, 63), (58, 2, 63))
        for at, width, value in cases:
            with self.subTest(at=at, value=value):
                obj = object_file()
                obj[at:at + width] = value.to_bytes(width, "little")
                h = self.h(raw=frame(obj=obj)).to_binding()
                self.assertFailure(h, h.call(binding()), author.INCOMPLETE, 5)

    def test_object_section_table_count_index_and_extent_are_bounded(self):
        cases = ((40, 8, 513), (40, 8, 400), (40, 8, (1 << 64) - 1),
                 (60, 2, 0), (60, 2, 65), (62, 2, 0), (62, 2, 3))
        for at, width, value in cases:
            with self.subTest(at=at, value=value):
                obj = object_file()
                obj[at:at + width] = value.to_bytes(width, "little")
                h = self.h(raw=frame(obj=obj)).to_binding()
                self.assertFailure(h, h.call(binding()), author.INCOMPLETE, 5)

    def test_object_section_name_table_and_exact_name_are_required(self):
        cases = ((388, 4, 1), (408, 8, 513), (408, 8, (1 << 64) - 1),
                 (416, 8, 5), (416, 8, 321), (320, 4, 17), (320, 4, 7))
        for at, width, value in cases:
            with self.subTest(at=at, value=value):
                obj = object_file()
                obj[at:at + width] = value.to_bytes(width, "little")
                h = self.h(raw=frame(obj=obj)).to_binding()
                self.assertFailure(h, h.call(binding()), author.INCOMPLETE, 5)
        obj = object_file()
        obj[198] = ord("x")
        h = self.h(raw=frame(obj=obj)).to_binding()
        self.assertFailure(h, h.call(binding()), author.INCOMPLETE, 5)

    def test_duplicate_object_text_sections_are_refused(self):
        obj = object_file()
        struct.pack_into("<H", obj, 60, 4)
        obj[448:512] = obj[320:384]
        h = self.h(raw=frame(obj=obj)).to_binding()
        self.assertFailure(h, h.call(binding()), author.INCOMPLETE, 5)

    def test_object_text_geometry_matches_binding_without_borrowing_final_bytes(self):
        cases = ((324, 4, 3), (328, 8, 2), (336, 8, 1), (344, 8, 63),
                 (344, 8, 513), (344, 8, (1 << 64) - 1), (344, 8, 497),
                 (352, 8, 0), (352, 8, 15), (352, 8, 17))
        for at, width, value in cases:
            with self.subTest(at=at, value=value):
                obj = object_file()
                obj[at:at + width] = value.to_bytes(width, "little")
                h = self.h(raw=frame(obj=obj)).to_binding()
                self.assertFailure(h, h.call(binding()), author.INCOMPLETE, 5)
        # The full request still contains a following 128-byte ELF region.
        # It cannot complete an object extent that ends one byte too early.
        obj = object_file(text_offset=496)[:-1]
        h = self.h(raw=frame(obj=obj)).to_binding()
        self.assertFailure(h, h.call(binding()), author.INCOMPLETE, 5)

    def test_final_object_text_offset_is_rechecked_before_positive_return(self):
        for offset in (0, 63, 80, 128, 497, 513, (1 << 64) - 1):
            with self.subTest(offset=offset):
                h = self.h().to_identity()
                put(h.w, author.OBJECT_TEXT_OFFSET_SLOT, offset)
                self.assertFailure(h, h.call(b"K" * 32), author.INCOMPLETE, 10)


if __name__ == "__main__":
    unittest.main()
