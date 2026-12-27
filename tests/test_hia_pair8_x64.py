"""Closed instruction inventory and symbolic ABI checks for short u32 pairs."""
import unittest

import z3

from hepta.hia_safe_core import _Theory
from hepta.hia_safe_core_x64 import Executor, Instruction, SafeCoreMachineRejected, State, decode


# Independent unsigned predicates for CMOVB, AE, E, NE, BE and A.
PREDICATES = {2: z3.ULT, 3: z3.UGE, 4: lambda x, y: x == y,
              5: lambda x, y: x != y, 6: z3.ULE, 7: z3.UGT}
LEAVES = {
    bytes((0x89, mov, 0x39, 0xf7, 0x0f, 0x40 + cc, cmov, 0xc3)): (cc, fallback, selected)
    for cc in PREDICATES
    for mov, cmov, fallback, selected in ((0xf0, 0xc7, 6, 7), (0xf8, 0xc6, 7, 6))
}


class Pair8DecoderTests(unittest.TestCase):
    def test_only_explicit_complete_leaves(self):
        self.assertEqual(len(LEAVES), 12)
        for body, (cc, fallback, selected) in LEAVES.items():
            with self.subTest(body=body.hex()):
                self.assertEqual(decode(body, pair8_forms=True), {
                    0: Instruction("mov_u32", (0, fallback), 2),
                    2: Instruction("cmp_u32", (7, 6), 2),
                    4: Instruction("cmovcc_u32", (cc, 0, selected), 3),
                    7: Instruction("ret", (), 1)})
                for options in ({}, {"word_memory_forms": True},
                                {"selfhost_scalar_forms": True, "selfhost_u32_forms": True,
                                 "selfhost_u32_arithmetic_forms": True}):
                    with self.assertRaises(SafeCoreMachineRejected):
                        decode(body, **options)
                for other in (body[:-1], body[1:], body + b"\x90", b"\x48" + body, bytearray(body)):
                    with self.assertRaises(SafeCoreMachineRejected):
                        decode(other, pair8_forms=True)

    def test_every_single_byte_substitution_stays_within_the_twelve_forms(self):
        for body in LEAVES:
            for pos in range(8):
                for byte in range(256):
                    candidate = body[:pos] + bytes((byte,)) + body[pos + 1:]
                    if candidate not in LEAVES:
                        with self.assertRaises(SafeCoreMachineRejected, msg=candidate.hex()):
                            decode(candidate, pair8_forms=True)

    def test_profile_and_entry_are_closed(self):
        body = next(iter(LEAVES))
        for options in ({"pair8_forms": 1}, {"pair8_forms": None}, {"pair8_forms": "true"},
                        {"pair8_forms": True, "word_memory_forms": True},
                        {"pair8_forms": True, "selfhost_scalar_forms": True}):
            with self.assertRaises(SafeCoreMachineRejected):
                decode(body, **options)
        t = _Theory(z3, 15000)
        words = [t.bv(1), t.bv(2)]
        for entry, calls, args, loan, nested in (
                (2, {}, words, None, False), (False, {}, words, None, False),
                (0, {2: "abort"}, words, None, False), (0, {}, words[:1], None, False),
                (0, {}, [words[0], z3.BitVecVal(2, 32, ctx=t.ctx)], None, False),
                (0, {}, words, (*words, "readbuf"), False), (0, {}, words, None, True)):
            with self.assertRaises(SafeCoreMachineRejected):
                Executor(t, {"text": body, "entry": entry, "calls": calls}, args, loan,
                         pair8_forms=True, acyclic_scalar_calls=nested)

    def test_full_symbolic_result_and_abi_for_all_leaves(self):
        t = _Theory(z3, 15000)
        words = z3.BitVecs("x y", 64, ctx=t.ctx)
        x, y = (word & t.bv(0xffffffff) for word in words)
        for body, (cc, _, selected) in LEAVES.items():
            with self.subTest(body=body.hex()):
                machine = Executor(t, {"text": body, "entry": 0, "calls": {}},
                                   words, None, pair8_forms=True)
                coverage, aborted, observed, memory = t.merge(machine.run())
                self.assertEqual(machine.steps, 4)
                self.assertEqual(machine.minimum_stack_offset, 0)
                expected = z3.If(PREDICATES[cc](x, y), x if selected == 7 else y,
                                 y if selected == 7 else x)
                solver = z3.Solver(ctx=t.ctx)
                solver.set(timeout=3000)
                solver.add(z3.Or(z3.Not(coverage), aborted, observed != expected,
                                 memory != t.memory, *machine.faults, *machine.abi_faults))
                self.assertEqual(solver.check(), z3.unsat)

    def test_cmp_flags_even_when_equal_operands_hide_the_selection(self):
        t = _Theory(z3, 15000)
        x, y = z3.BitVecs("x y", 64, ctx=t.ctx)
        machine = Executor(t, {"text": next(iter(LEAVES)), "entry": 0, "calls": {}},
                           [x, y], None, pair8_forms=True)
        zf, cf = z3.Bools("zf cf", ctx=t.ctx)
        state = State(2, z3.BoolVal(True, ctx=t.ctx), {7: x, 6: y}, {"zf": zf, "cf": cf},
                      {}, {}, t.memory)
        machine._cmp_u32(state, 7, 6)
        a, b = x & t.bv(0xffffffff), y & t.bv(0xffffffff)
        solver = z3.Solver(ctx=t.ctx)
        solver.add(z3.Or(state.flags["cf"] != z3.ULT(a, b), state.flags["zf"] != (a == b),
                         state.registers[7] != x, state.registers[6] != y))
        self.assertEqual(solver.check(), z3.unsat)

    def test_untaken_cmov_clears_rax_high_bits_independently_of_prior_mov(self):
        t = _Theory(z3, 15000)
        x, y, old = z3.BitVecs("x y old", 64, ctx=t.ctx)
        machine = Executor(t, {"text": next(iter(LEAVES)), "entry": 0, "calls": {}},
                           [x, y], None, pair8_forms=True)
        zf, cf = z3.Bools("zf cf", ctx=t.ctx)
        state = State(4, z3.BoolVal(True, ctx=t.ctx), {0: old, 7: x}, {"zf": zf, "cf": cf},
                      {}, {}, t.memory)
        machine._cmovcc_u32(state, 2, 0, 7)
        solver = z3.Solver(ctx=t.ctx)
        solver.add(z3.Or(state.registers[0] != (z3.If(cf, x, old) & t.bv(0xffffffff)),
                         state.flags["cf"] != cf, state.flags["zf"] != zf,
                         state.registers[7] != x))
        self.assertEqual(solver.check(), z3.unsat)
