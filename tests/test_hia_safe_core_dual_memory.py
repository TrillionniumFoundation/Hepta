"""Behavioral SMT controls for the unregistered dual-borrow memory foundation.

No AST, compiler, native artifact, model or foreign allocation is invoked.
Missing/wrong Z3 fails; a skipped or unknown query cannot be reported as a pass.
"""
import unittest

import z3

from hepta.hia_safe_core_dual_memory import (
    BorrowedRange, DualBorrowedMemory, DualMemoryRejected,
)


class DualBorrowedMemoryTests(unittest.TestCase):
    def setUp(self):
        self.assertEqual(z3.get_version_string(), "4.15.4")
        self.ctx = z3.Context()
        self.memory = z3.Array("caller_bytes", z3.BitVecSort(64, self.ctx),
                               z3.BitVecSort(8, self.ctx))

    def word(self, value):
        return z3.BitVecVal(value, 64, ctx=self.ctx)

    def symbolic(self, name):
        return z3.BitVec(name, 64, ctx=self.ctx)

    def model(self, pi=4096, ni=88, po=8192, no=80, extent=88):
        values = [self.word(v) if type(v) is int else v for v in (pi, ni, po, no)]
        return DualBorrowedMemory(z3, self.ctx, (
            BorrowedRange(values[0], values[1], False),
            BorrowedRange(values[2], values[3], True),
        ), extent=extent)

    def query(self, expected, *conditions):
        solver = z3.Solver(ctx=self.ctx)
        solver.set(timeout=2000)
        solver.add(*conditions)
        actual = str(solver.check())
        self.assertEqual(actual, expected,
                         "unknown or incomplete query is not a success: " + solver.reason_unknown())
        return solver

    def equivalent(self, left, right):
        self.query("unsat", left != right)

    def test_raw_abi_partition_is_total_and_disjoint(self):
        pi, ni, po, no = [self.symbolic(name) for name in ("pi", "ni", "po", "no")]
        model = self.model(pi, ni, po, no)
        guards = [r.condition for r in model.partition.rejections] + [model.partition.accepted]
        overlap = [z3.And(left, right) for i, left in enumerate(guards) for right in guards[:i]]
        self.query("unsat", z3.Or(z3.Not(z3.Or(*guards)), z3.Or(*overlap)))

    def test_guard_priority_and_packed_status_are_exact(self):
        # The input's null error precedes the output's extent error.
        cases = [
            ((0, 89, 0, 89), 1), ((0, 1, 8192, 89), 2),
            (((1 << 64) - 4, 8, 8192, 89), 3),
            ((4096, 88, 0, 89), 1), ((4096, 88, 0, 1), 2),
            ((4096, 88, (1 << 64) - 4, 8), 3),
            ((4096, 88, 4096, 80), 4), ((4096, 88, 8192, 80), 0),
        ]
        for arguments, status in cases:
            with self.subTest(arguments=arguments):
                self.equivalent(self.model(*arguments).guard_status_word(), self.word(status << 32))

    def test_empty_ranges_do_not_require_a_nonzero_pointer(self):
        model = self.model(0, 0, 0, 0)
        self.query("unsat", z3.Not(model.partition.accepted))
        self.query("unsat", model.access_allowed(self.word(0), 1, write=False))
        model = self.model((1 << 64) - 1, 0, 8192, 80)
        self.query("unsat", z3.Not(model.partition.accepted))

    def test_adjacent_ranges_are_allowed_but_cross_range_access_is_not(self):
        model = self.model(4096, 4, 4100, 4)
        self.query("unsat", z3.Not(model.partition.accepted))
        self.query("unsat", model.access_allowed(self.word(4096), 8, write=False))
        # Negative control: byte-by-byte union membership admits the wrong load.
        wrong_byte_union = z3.And(*[
            z3.Or(z3.And(z3.UGE(self.word(4096 + i), self.word(4096)),
                        z3.ULT(self.word(4096 + i), self.word(4100))),
                  z3.And(z3.UGE(self.word(4096 + i), self.word(4100)),
                        z3.ULT(self.word(4096 + i), self.word(4104))))
            for i in range(8)
        ])
        self.query("sat", wrong_byte_union,
                   z3.Not(model.access_allowed(self.word(4096), 8, write=False)))

    def test_permissions_and_complete_word_bounds_are_enforced(self):
        model = self.model()
        for address, size, write, expected in [
            (4096, 8, False, True), (4176, 8, False, True),
            (4177, 8, False, False), (4096, 1, True, False),
            (8192, 8, True, True), (8264, 8, True, True),
            (8265, 8, True, False), (8271, 1, True, True),
            (8272, 1, True, False), ((1 << 64) - 4, 8, False, False),
        ]:
            with self.subTest(address=address, size=size, write=write):
                self.equivalent(model.access_allowed(self.word(address), size, write=write),
                                z3.BoolVal(expected, ctx=self.ctx))

    def test_nonempty_aliases_reject_in_both_directions(self):
        for pi, ni, po, no in [(4096, 88, 4096, 80), (4096, 88, 4100, 4),
                               (4100, 4, 4096, 88), (4096, 88, 4183, 1)]:
            with self.subTest(pi=pi, ni=ni, po=po, no=no):
                model = self.model(pi, ni, po, no)
                self.equivalent(model.guard_status_word(), self.word(4 << 32))
                allowed, changed = model.store(self.memory, self.word(po), 1,
                                               z3.BitVecVal(1, 8, ctx=self.ctx))
                self.query("unsat", z3.Or(allowed, changed != self.memory))

    def test_denied_store_preserves_the_entire_initial_array(self):
        model = self.model()
        value = self.symbolic("stored_word")
        for address in (4096, 8265, 0, (1 << 64) - 4):
            with self.subTest(address=address):
                allowed, changed = model.store(self.memory, self.word(address), 8, value)
                self.query("unsat", z3.Or(allowed, changed != self.memory))

    def test_store_and_load_preserve_endianness_and_other_bytes(self):
        model = self.model()
        value, probe = self.symbolic("stored_word"), self.symbolic("probe")
        allowed, changed = model.store(self.memory, self.word(8193), 8, value)
        readable, loaded = model.load(changed, self.word(8193), 8)
        self.query("unsat", z3.Or(z3.Not(allowed), z3.Not(readable), loaded != value))
        outside = z3.Or(z3.ULT(probe, self.word(8193)), z3.UGE(probe, self.word(8201)))
        self.query("unsat", outside,
                   z3.Select(changed, probe) != z3.Select(self.memory, probe))
        _, concrete = model.store(self.memory, self.word(8193), 8,
                                   self.word(0x0123456789abcdef))
        expected = (0xef, 0xcd, 0xab, 0x89, 0x67, 0x45, 0x23, 0x01)
        self.query("unsat", z3.Or(*[
            z3.Select(concrete, self.word(8193 + index)) != z3.BitVecVal(byte, 8, ctx=self.ctx)
            for index, byte in enumerate(expected)
        ]))

    def test_one_shared_array_exposes_read_only_corruption(self):
        model = self.model()
        # Negative control: a wrong implementation's input write must be observable.
        original = z3.Select(self.memory, self.word(4096))
        corrupted = z3.Store(self.memory, self.word(4096),
                             original ^ z3.BitVecVal(1, 8, ctx=self.ctx))
        self.query("sat", corrupted != self.memory)
        self.query("unsat", model.access_allowed(self.word(4096), 1, write=True))

    def test_stack_premises_do_not_assume_away_alias_errors(self):
        pi, po, sp = self.symbolic("pi"), self.symbolic("po"), self.symbolic("sp")
        model = self.model(pi, 88, po, 80)
        constraints = [*model.stack_disjoint_assumptions(sp),
                       sp == self.word(65544), pi == self.word(4096), po == pi]
        self.query("sat", *constraints)
        self.query("unsat", *constraints, model.guard_status_word() != self.word(4 << 32))

    def test_word_range_wrap_and_extent_refusal_precede_any_access(self):
        for args in [((1 << 64) - 7, 8, 8192, 80), (4096, 89, 8192, 80),
                     (4096, 88, (1 << 64) - 7, 8)]:
            with self.subTest(args=args):
                model = self.model(*args)
                self.query("unsat", model.access_allowed(self.word(4096), 1, write=False))
                self.query("unsat", model.access_allowed(self.word(8192), 1, write=True))

    def test_malformed_contract_and_access_types_reject(self):
        good = (BorrowedRange(self.word(4096), self.word(88), False),
                BorrowedRange(self.word(8192), self.word(80), True))
        for ranges, extent in [(list(good), 88), ((good[0],), 88),
                               ((good[1], good[0]), 88), (good, True), (good, 0),
                               (good, (1 << 20) + 1)]:
            with self.subTest(extent=extent, ranges=ranges), self.assertRaises(DualMemoryRejected):
                DualBorrowedMemory(z3, self.ctx, ranges, extent=extent)
        model = self.model()
        for size in (True, 0, 2, 7, 9):
            with self.subTest(size=size), self.assertRaises(DualMemoryRejected):
                model.access_allowed(self.word(8192), size, write=False)
        with self.assertRaises(DualMemoryRejected):
            model.access_allowed(z3.BitVecVal(8192, 32, ctx=self.ctx), 8, write=False)
        with self.assertRaises(DualMemoryRejected):
            model.access_allowed(self.word(8192), 8, write=1)
        with self.assertRaises(DualMemoryRejected):
            model.store(self.memory, self.word(8192), 8, z3.BitVecVal(1, 8, ctx=self.ctx))
        with self.assertRaises(DualMemoryRejected):
            model.load(z3.Array("wrong", z3.BitVecSort(32, self.ctx),
                                z3.BitVecSort(8, self.ctx)), self.word(8192), 8)


if __name__ == "__main__":
    unittest.main()
