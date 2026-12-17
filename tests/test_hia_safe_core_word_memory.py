"""Supplied-ELF and pure SMT controls for explicit Safe Core word-memory v3.

The linker constructs input data for the checker.  No generated function is
loaded or executed, and no native memory, signal or FFI fixture is installed.
"""
from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import z3

from hepta.hia_machine_x64 import Code
from hepta.hia_program import verify_program
from hepta.hia_program_native import compile_program_machine, emit_program_machine
from hepta.hia_safe_core import (ARTIFACT_PROFILE_V3, ARTIFACT_OBLIGATIONS,
                                SafeCoreRejected, WIDTHS_V2, _profile, _Theory,
                                validate_safe_core_artifact)
from hepta.hia_safe_core_elf import _ELF
from hepta.hia_safe_core_x64 import Executor, SafeCoreMachineRejected, decode
from tests.test_hia_program import b, c, f, i, ret


def word_document(kind, order="le", read_order="le"):
    mutable = kind != "load"
    params = [("buffer", "mutbuf" if mutable else "readbuf"), ("offset", "usize")]
    operations = []
    if mutable:
        params.append(("value", "u64"))
        operations.append(i("buffer.store.u64." + order, ["buffer", "offset", "value"]))
    if kind != "store":
        index = "offset"
        if kind == "overlap":
            params.append(("read_offset", "usize"))
            index = "read_offset"
        params.append(("expected", "u64"))
        operations.extend([
            i("buffer.load.u64." + (order if kind == "load" else read_order),
              ["buffer", index], [("loaded", "u64")]),
            i("compare.eq", ["loaded", "expected"], [("equal", "bool")]),
            c("yes", "u32", 1), c("no", "u32", 0),
            i("select", ["equal", "yes", "no"], [("answer", "u32")]),
        ])
    else:
        operations.append(c("answer", "u32", 0))
    effects = (["write"] if mutable else []) + (["read"] if kind != "store" else []) + ["trap"]
    return {"schema": "hepta.hia.program.v9", "module": "safe_word_memory",
            "functions": [f("word_access", params, ["u32"], effects,
                            [b("entry", params, operations, ret("answer"))])]}


class WordMemoryDecoderTests(unittest.TestCase):
    def test_explicit_profile_decodes_all_bswap_registers_and_rejects_other_forms(self):
        for register in range(16):
            encoded = bytes((0x48 | (register >> 3), 0x0f, 0xc8 | (register & 7)))
            with self.subTest(register=register):
                with self.assertRaises(SafeCoreMachineRejected):
                    decode(encoded)
                instruction = decode(encoded, word_memory_forms=True)[0]
                self.assertEqual((instruction.op, instruction.args, instruction.size),
                                 ("bswap", (register,), 3))
        for encoded in ("0fc8", "400fc8", "410fc8", "660fc8", "66480fc8", "4a0fc8",
                        "4c0fc8", "4d0fc8", "f0480fc8", "48480fc8", "480f", "c30fc8"):
            with self.subTest(encoded=encoded), self.assertRaises(SafeCoreMachineRejected):
                decode(bytes.fromhex(encoded), word_memory_forms=True)
        for value in (None, 1, "true"):
            with self.subTest(profile=value), self.assertRaises(SafeCoreMachineRejected):
                decode(b"\xc3", word_memory_forms=value)

    def test_bswap_preserves_flags_and_exact_all_input_byte_permutation(self):
        # A compare establishes ZF/CF; BSWAP must preserve both, including
        # equality and unsigned-order cases.  This is a pure symbolic model.
        for condition, relation in (("e", lambda a, z: a == z),
                                    ("b", lambda a, z: z3.ULT(a, z))):
            code = Code()
            code.mov_rr("rax", "rdi")
            code.cmp("rsi", "rdx")
            code.emit(bytes.fromhex("480fc8"))
            code.setcc(condition, "rcx")
            code.alu_imm("and", "rcx", 255)
            code.add("rax", "rcx")
            code.ret()
            text, relocations = code.finalize()
            self.assertEqual(relocations, [])
            theory = _Theory(z3, 15000, widths=WIDTHS_V2)
            theory.words = [z3.BitVec("input_" + str(n), 64, ctx=theory.ctx) for n in range(3)]
            machine = Executor(theory, {"text": text, "entry": 0, "calls": {}},
                               theory.words, None, word_memory_forms=True)
            coverage, aborted, observed, _ = theory.merge(machine.run())
            original = theory.words[0]
            expected = z3.Concat(*[z3.Extract(n + 7, n, original) for n in range(0, 64, 8)])
            expected += z3.If(relation(theory.words[1], theory.words[2]), theory.bv(1), theory.bv(0))
            solver = z3.Solver(ctx=theory.ctx)
            solver.add(z3.Or(z3.Not(coverage), aborted, observed != expected))
            self.assertEqual(str(solver.check()), "unsat")

    def test_v3_is_explicit_primitive_v9_and_original_profiles_remain_closed(self):
        checked = verify_program(word_document("load"))
        for version in (1, 2, True, False, "3", 3.0, 0, 4, None):
            with self.subTest(version=version), self.assertRaises(SafeCoreRejected):
                _profile(checked, foreign_buffer_exports=(("word_access", 32),), profile_version=version)
        _profile(checked, foreign_buffer_exports=(("word_access", 32),), profile_version=3)
        old = {"schema": "hepta.hia.program.v8", "module": "old", "functions": [
            f("old", [], ["u32"], [], [b("entry", [], [c("zero", "u32", 0)], ret("zero"))])]}
        for version in (1, 2):
            _profile(verify_program(old), profile_version=version)
        with self.assertRaises(SafeCoreRejected):
            _profile(verify_program(old), profile_version=3)


class WordMemorySuppliedArtifactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        retained = os.environ.get("HIA_SAFE_CORE_WORD_EVIDENCE")
        if retained:
            cls.root = Path(retained)
            cls.root.mkdir(parents=False, exist_ok=False)
        else:
            temporary = tempfile.TemporaryDirectory(prefix="hia-safe-word-data-")
            cls.addClassCleanup(temporary.cleanup)
            cls.root = Path(temporary.name)
        cls.cache = {}

    def artifact(self, kind, order="le", read_order="le"):
        key = (kind, order, read_order)
        if key not in self.cache:
            core = verify_program(word_document(*key))
            image = emit_program_machine(core, foreign_buffer_exports=(("word_access", 32),))
            directory = self.root / "-".join(key)
            directory.mkdir()
            final = directory / "candidate.so"
            compile_program_machine(image, program=core, output=final, linker="ld")
            (directory / "core.json").write_bytes(core.canonical_bytes)
            (directory / "candidate.o").write_bytes(image.object_bytes)
            self.cache[key] = (core, image, final.read_bytes())
        return self.cache[key]

    def validate(self, core, object_bytes, final_bytes, label, *, expected="smt_validated"):
        directory = self.root / label
        directory.mkdir()
        (directory / "supplied.o").write_bytes(object_bytes)
        (directory / "supplied.so").write_bytes(final_bytes)
        (directory / "core.json").write_bytes(core.canonical_bytes)
        # Artifact validation must not use the producer to decide semantics.
        with patch("hepta.hia_program_native.emit_program_machine", side_effect=AssertionError("producer invoked")), \
                patch("hepta.hia_program_native.compile_program_machine", side_effect=AssertionError("producer invoked")):
            try:
                report = validate_safe_core_artifact(core, object_bytes, final_bytes,
                    foreign_buffer_exports=(("word_access", 32),), profile_version=3,
                    timeout_ms=60000, query_directory=directory / "queries")
            except SafeCoreRejected as error:
                if expected != "refuted":
                    raise
                self.assertIsNotNone(error.counterexample)
                self.assertIsNotNone(error.validation)
                report = error.validation
                (directory / "counterexample.json").write_text(json.dumps(error.counterexample, indent=2) + "\n")
        (directory / "validation.json").write_text(json.dumps(report, indent=2) + "\n")
        self.assertEqual(report["status"], expected)
        self.assertEqual(report["profile"], ARTIFACT_PROFILE_V3)
        self.assertEqual(report["subject"]["object_sha256"], sha256(object_bytes).hexdigest())
        self.assertEqual(report["subject"]["final_image_sha256"], sha256(final_bytes).hexdigest())
        self.assertFalse(report["checker"]["producer_reemission_used"])
        if expected == "smt_validated":
            self.assertEqual([(row["name"], row["result"]) for row in report["obligations"]],
                             list(ARTIFACT_OBLIGATIONS))
            self.assertTrue(report["complete"])
            self.assertTrue(report["claims"]["v9_borrowed_word64_le_be_refinement_checked"])
            self.assertFalse(report["claims"]["whole_language_soundness_proved"])
            self.assertFalse(report["claims"]["uninitialized_caller_memory_safety_proved"])
            self.assertFalse(report["claims"]["selfhost_word_memory_lowering_proved"])
        else:
            self.assertFalse(report["complete"])
            self.assertEqual(report["claims"], {})
            self.assertEqual(report["obligations"][-1]["result"], "sat")
        return report

    def mutate(self, image, final_bytes, offset, replacement):
        pair = []
        for original, kind in ((image.object_bytes, 1), (final_bytes, 3)):
            elf = _ELF(original, kind)
            data = bytearray(original)
            start = elf.section(".text")["offset"] + offset
            data[start:start + len(replacement)] = replacement
            pair.append(bytes(data))
        return pair

    def instruction(self, image, predicate):
        matches = [(at, ins) for at, ins in decode(image.text_bytes, word_memory_forms=True).items()
                   if predicate(ins)]
        self.assertEqual(len(matches), 1, matches)
        return matches[0]

    def test_all_four_operations_and_arbitrarily_overlapping_mixed_order_accesses(self):
        for kind in ("load", "store"):
            for order in ("le", "be"):
                core, image, final = self.artifact(kind, order)
                self.validate(core, image.object_bytes, final, "proof-" + kind + "-" + order)
        # Six ABI words cover one mutable range, independent write/read offsets,
        # the stored value and an arbitrary 64-bit comparison value.  SMT ranges
        # over equal, partially overlapping, disjoint and unaligned accesses.
        for write_order in ("le", "be"):
            for read_order in ("le", "be"):
                core, image, final = self.artifact("overlap", write_order, read_order)
                self.validate(core, image.object_bytes, final, "proof-overlap-" + write_order + "-" + read_order)

    def test_wrong_load_and_store_byte_order_are_refuted(self):
        for kind in ("load", "store"):
            core, image, final = self.artifact(kind, "be")
            at, instruction = self.instruction(image, lambda ins: ins.op == "bswap")
            pair = self.mutate(image, final, at, b"\x90" * instruction.size)
            report = self.validate(core, *pair, "wrong-order-" + kind, expected="refuted")
            self.assertEqual(report["obligations"][-1]["name"],
                             "core_to_final_image_return_abort_and_caller_bytes")

    def test_narrow_first_or_last_byte_store_cannot_stand_in_for_a_word(self):
        core, image, final = self.artifact("store", "le")
        at, instruction = self.instruction(image, lambda ins: ins.op == "store" and ins.args == (0, 0, 1))
        for displacement in (0, 7):
            replacement = bytes((0x40, 0x88, 0x88)) + displacement.to_bytes(4, "little", signed=True)
            self.assertEqual(len(replacement), instruction.size)
            pair = self.mutate(image, final, at, replacement)
            report = self.validate(core, *pair, "narrow-store-" + str(displacement), expected="refuted")
            self.assertEqual(report["obligations"][-1]["name"],
                             "core_to_final_image_return_abort_and_caller_bytes")

    def test_complete_bounds_and_offset_overflow_guards_are_required(self):
        core, image, final = self.artifact("store", "le")
        rows = list(decode(image.text_bytes, word_memory_forms=True).items())
        upper = [(rows[n + 1][0], rows[n + 1][1]) for n, (_, ins) in enumerate(rows[:-1])
                 if n and ins.op == "cmp" and ins.args == (1, 2)
                 and rows[n - 1][1].op == "load" and rows[n - 1][1].args[:2] == (1, 5)
                 and rows[n + 1][1].op == "jcc"]
        self.assertEqual(len(upper), 1)
        at, instruction = upper[0]
        pair = self.mutate(image, final, at, b"\x90" * instruction.size)
        report = self.validate(core, *pair, "missing-offset-upper-guard", expected="refuted")
        self.assertEqual(report["obligations"][-1]["name"], "machine_memory_access_bounds")
        at, instruction = self.instruction(image, lambda ins: ins.op == "imm" and ins.args == (11, 8))
        original = image.text_bytes[at:at + instruction.size]
        for width, label, obligation in ((1, "short-range-guard", "machine_memory_access_bounds"),
                                         (9, "premature-abort", "core_to_final_image_return_abort_and_caller_bytes")):
            replacement = original[:-8] + width.to_bytes(8, "little")
            pair = self.mutate(image, final, at, replacement)
            report = self.validate(core, *pair, label, expected="refuted")
            self.assertEqual(report["obligations"][-1]["name"], obligation)

    def test_machine_write_through_readonly_loan_is_refuted(self):
        core, image, final = self.artifact("load", "le")
        at, instruction = self.instruction(image, lambda ins: ins.op == "load" and ins.args == (0, 0, 0))
        original = image.text_bytes[at:at + instruction.size]
        self.assertEqual(original[:2], b"\x48\x8b")
        pair = self.mutate(image, final, at, b"\x48\x89" + original[2:])
        report = self.validate(core, *pair, "write-readonly-loan", expected="refuted")
        self.assertEqual(report["obligations"][-1]["name"], "machine_memory_access_bounds")

    def test_independent_read_offset_cannot_be_replaced_with_write_offset(self):
        core, image, final = self.artifact("overlap", "le", "be")
        rows = list(decode(image.text_bytes, word_memory_forms=True).items())
        index_loads = [(rows[n - 1][0], rows[n - 1][1]) for n, (_, ins) in enumerate(rows)
                       if n and ins.op == "cmp" and ins.args == (1, 2)
                       and rows[n - 1][1].op == "load" and rows[n - 1][1].args[:2] == (1, 5)]
        self.assertEqual(len(index_loads), 2)
        (first_at, first), (second_at, second) = index_loads
        self.assertEqual(first.op, "load")
        self.assertEqual(second.op, "load")
        self.assertEqual(first.args[:2], (1, 5))
        self.assertEqual(second.args[:2], (1, 5))
        self.assertNotEqual(first.args[2], second.args[2])
        replacement = image.text_bytes[first_at:first_at + first.size]
        pair = self.mutate(image, final, second_at, replacement)
        report = self.validate(core, *pair, "conflated-read-write-offsets", expected="refuted")
        self.assertEqual(report["obligations"][-1]["name"],
                         "core_to_final_image_return_abort_and_caller_bytes")


if __name__ == "__main__":
    unittest.main()
