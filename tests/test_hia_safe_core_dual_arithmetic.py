"""Behavioral formulas and fixed-byte controls for the NEW unsigned option.

These tests use no AST, compiler, linker, native loader, FFI or model. They do
not certify an artifact or register an owner. Missing Z3, UNKNOWN and timeout
all fail. The original decoder default remains closed to the added forms.
"""
import unittest

import z3

from hepta.hia_safe_core import WIDTHS_V2, _Theory
from hepta.hia_safe_core_dual_arithmetic import (
    DualArithmeticRejected, checked_mul_u64, checked_shr_u64,
    machine_mul_u64, machine_shr_u64_cl,
)
from hepta.hia_safe_core_x64 import Executor, SafeCoreMachineRejected, decode


class DualArithmeticTests(unittest.TestCase):
    def setUp(self):
        self.assertEqual(z3.get_version_string(), "4.15.4")
        self.ctx = z3.Context()

    def word(self, value):
        return z3.BitVecVal(value, 64, ctx=self.ctx)

    def symbolic(self, name):
        return z3.BitVec(name, 64, ctx=self.ctx)

    def flag(self, value):
        return z3.BoolVal(value, ctx=self.ctx)

    def query(self, expected, *conditions, ctx=None):
        solver = z3.Solver(ctx=self.ctx if ctx is None else ctx)
        solver.set(timeout=2000)
        solver.add(*conditions)
        actual = str(solver.check())
        self.assertEqual(actual, expected,
                         "unknown is not a pass: " + solver.reason_unknown())
        return solver

    def test_unsigned_product_matches_independent_integer_boundaries(self):
        maximum = (1 << 64) - 1
        pairs = [(0, maximum), (1, maximum), (maximum, 2), (maximum, maximum),
                 (1 << 63, 2), ((1 << 32) - 1, 1 << 32), (1 << 32, 1 << 32)]
        for left, right in pairs:
            with self.subTest(left=left, right=right):
                result = machine_mul_u64(z3, self.ctx, self.word(left), self.word(right))
                source = checked_mul_u64(z3, self.ctx, self.word(left), self.word(right))
                product = left * right
                low, high = product & maximum, product >> 64
                self.query("unsat", z3.Or(
                    result.rax != self.word(low), result.rdx != self.word(high),
                    result.cf != self.flag(high != 0),
                    source.value != self.word(low), source.abort != self.flag(high != 0)))

    def test_signed_imul_is_not_the_unsigned_checked_oracle(self):
        left, right = self.word((1 << 32) - 1), self.word(1 << 32)
        source = checked_mul_u64(z3, self.ctx, left, right)
        signed_full = z3.SignExt(64, left) * z3.SignExt(64, right)
        signed_overflow = signed_full != z3.SignExt(64, z3.Extract(63, 0, signed_full))
        self.query("sat", z3.Not(source.abort), signed_overflow)
        self.query("unsat", source.abort)

    def test_mul_undefined_zf_is_adversarial_and_fresh(self):
        first = machine_mul_u64(z3, self.ctx, self.word(0), self.word(0))
        second = machine_mul_u64(z3, self.ctx, self.word(0), self.word(0))
        self.query("sat", first.zf)
        self.query("sat", z3.Not(first.zf))
        self.query("sat", first.zf != second.zf)
        # A violation search can pick the flag that breaks a claimed return.
        claimed_one = z3.If(first.zf, self.word(1), self.word(0))
        self.query("sat", claimed_one != self.word(1))

    def test_checked_shift_and_cl_mask_have_distinct_domains(self):
        value, count = self.symbolic("value"), self.symbolic("count")
        old_cf, old_zf = z3.Bools("old_cf old_zf", ctx=self.ctx)
        source = checked_shr_u64(z3, self.ctx, value, count)
        machine = machine_shr_u64_cl(z3, self.ctx, value, count, old_cf, old_zf)
        self.query("unsat", z3.ULT(count, self.word(64)), source.value != machine.value)
        self.query("unsat", source.abort != z3.UGE(count, self.word(64)))
        # Synthetic variable-count control. The frozen kernel's fixed 32/63
        # guards can be redundant and are not claimed to yield a counterexample.
        self.query("sat", count == self.word(64), value == self.word(1),
                   source.abort, source.value != machine.value)
        self.query("sat", count == self.word(65), value == self.word(2),
                   source.abort, source.value != machine.value)

    def test_cl_flags_and_result_match_integer_boundary_oracle(self):
        maximum = (1 << 64) - 1
        for count in (0, 1, 32, 63, 64, 65, 128, maximum):
            for prior_cf, prior_zf in ((False, True), (True, False)):
                value = 0x8000000100000001
                k = count & 63
                expected = value >> k
                cf = prior_cf if k == 0 else bool((value >> (k - 1)) & 1)
                zf = prior_zf if k == 0 else expected == 0
                with self.subTest(count=count, cf=prior_cf, zf=prior_zf):
                    result = machine_shr_u64_cl(
                        z3, self.ctx, self.word(value), self.word(count),
                        self.flag(prior_cf), self.flag(prior_zf))
                    self.query("unsat", z3.Or(
                        result.value != self.word(expected), result.cf != self.flag(cf),
                        result.zf != self.flag(zf)))

    def test_alias_inputs_are_read_before_output_assignment(self):
        old = self.symbolic("old")
        square = machine_mul_u64(z3, self.ctx, old, old)
        full = z3.ZeroExt(64, old) * z3.ZeroExt(64, old)
        self.query("unsat", z3.Or(square.rax != z3.Extract(63, 0, full),
                                 square.rdx != z3.Extract(127, 64, full)))
        # RCX can also be the SHR destination; use the old RCX both ways.
        shift = machine_shr_u64_cl(z3, self.ctx, old, old, self.flag(True), self.flag(False))
        self.query("unsat", shift.value != z3.LShR(old, old & self.word(63)))

    def test_bad_word_flag_and_context_arguments_are_rejected(self):
        other = z3.Context()
        invalid = [1, True, self.flag(True), z3.BitVecVal(1, 32, ctx=self.ctx),
                   z3.BitVecVal(1, 64, ctx=other)]
        for value in invalid:
            with self.subTest(value=str(value)), self.assertRaises(DualArithmeticRejected):
                checked_mul_u64(z3, self.ctx, self.word(1), value)
        for flag in (1, self.word(1), z3.BoolVal(True, ctx=other)):
            with self.subTest(flag=str(flag)), self.assertRaises(DualArithmeticRejected):
                machine_shr_u64_cl(z3, self.ctx, self.word(1), self.word(0), flag, self.flag(False))

    def test_all_register_forms_are_explicit_and_exact(self):
        for register in range(16):
            for opcode, group, operation in ((0xf7, 4, "dual_mul"), (0xd3, 5, "dual_shr_cl")):
                encoded = bytes((0x48 | (register >> 3), opcode, 0xc0 | (group << 3) | (register & 7)))
                with self.subTest(register=register, operation=operation):
                    with self.assertRaises(SafeCoreMachineRejected):
                        decode(encoded)
                    instruction = decode(encoded, dual_q32_forms=True)[0]
                    self.assertEqual((instruction.op, instruction.args, instruction.size),
                                     (operation, (register,), 3))
        # The default accepted unary NOT retains its exact decoded meaning.
        for register in range(16):
            encoded = bytes((0x48 | (register >> 3), 0xf7, 0xd0 | (register & 7)))
            self.assertEqual(decode(encoded), decode(encoded, dual_q32_forms=True))

    def test_unreviewed_widths_groups_prefixes_and_memory_forms_reject(self):
        bad = ("f7e0", "40f7e0", "44f7e0", "4cf7e0", "66f7e0", "f048f7e0",
               "4848f7e0", "48f7f0", "48f7f8", "48f7a000000000",
               "d3e8", "40d3e8", "4cd3e8", "48d3e0", "48d3f8",
               "48d3a800000000", "48d3", "48f7")
        for encoded in bad:
            with self.subTest(encoded=encoded), self.assertRaises(SafeCoreMachineRejected):
                decode(bytes.fromhex(encoded), dual_q32_forms=True)
        for option in (None, 1, "true"):
            with self.subTest(option=option), self.assertRaises(SafeCoreMachineRejected):
                decode(b"\xc3", dual_q32_forms=option)

    def symbolic_machine(self, encoded):
        theory = _Theory(z3, 15000, widths=WIDTHS_V2)
        theory.words = [z3.BitVec("input_" + str(n), 64, ctx=theory.ctx) for n in range(2)]
        machine = Executor(theory, {"text": bytes.fromhex(encoded), "entry": 0, "calls": {}},
                           theory.words, None, dual_q32_forms=True)
        coverage, aborted, value, memory = theory.merge(machine.run())
        faults = z3.Or(*machine.faults, *machine.abi_faults,
                       z3.BoolVal(False, ctx=theory.ctx))
        return theory, coverage, aborted, value, memory, faults

    def test_fixed_byte_mul_models_low_high_and_register_aliases(self):
        cases = (
            ("4889f848f7e6c3", False, False),
            ("4889f848f7e64889d0c3", True, False),
            ("4889f848f7e0c3", False, True),
            ("4889f84889f248f7e24889d0c3", True, False),
        )
        for encoded, high, square in cases:
            with self.subTest(encoded=encoded):
                theory, covered, aborted, value, memory, faults = self.symbolic_machine(encoded)
                left, right = theory.words
                full = z3.ZeroExt(64, left) * z3.ZeroExt(64, left if square else right)
                expected = z3.Extract(127, 64, full) if high else z3.Extract(63, 0, full)
                self.query("unsat", z3.Or(z3.Not(covered), aborted, faults,
                                         value != expected, memory != theory.memory),
                           ctx=theory.ctx)

    def test_fixed_byte_shr_models_cl_including_rcx_destination(self):
        cases = (("4889f84889f148d3e8c3", False),
                 ("4889f148d3e94889c8c3", True))
        for encoded, self_alias in cases:
            with self.subTest(encoded=encoded):
                theory, covered, aborted, value, memory, faults = self.symbolic_machine(encoded)
                left, right = theory.words
                expected = z3.LShR(right if self_alias else left,
                                   right & z3.BitVecVal(63, 64, ctx=theory.ctx))
                self.query("unsat", z3.Or(z3.Not(covered), aborted, faults,
                                         value != expected, memory != theory.memory),
                           ctx=theory.ctx)


if __name__ == "__main__":
    unittest.main()
