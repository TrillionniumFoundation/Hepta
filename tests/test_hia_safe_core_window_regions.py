"""Prepared pure-model controls for the explicit three-window-region component.

No compiler, loader, native function or actual checkpoint is used here. These
tests are source-prepared and unexecuted at immutable bundle publication.
"""
from __future__ import annotations

import unittest

import z3

from hepta.hia_safe_core import _Theory
from hepta.hia_safe_core_window_regions import (
    MAX_EXTENT, ROLE_PERMISSIONS, STACK_BYTES, WindowRegionRejected, WindowRegions,
)
from hepta.hia_safe_core_x64 import Executor, SafeCoreMachineRejected, State


MASK64 = (1 << 64) - 1
BASE = (0x1000, 64, 0x2000, 64, 0x3000, 64)


def context(words=None, *, extent=MAX_EXTENT):
    theory = _Theory(z3, 15000)
    values = (tuple(z3.BitVec("region_word_" + str(index), 64, ctx=theory.ctx)
                    for index in range(6)) if words is None else
              tuple(theory.bv(word) for word in words))
    regions = WindowRegions(z3, theory.ctx, values, extent)
    return theory, regions


def wide_status(theory, words, extent=MAX_EXTENT):
    """Independent 65-bit arithmetic and forward first-failure accumulation."""
    z, ctx = theory.z, theory.ctx
    wide = [z.ZeroExt(1, word) for word in words]
    maximum = z.BitVecVal(MASK64, 65, ctx=ctx)
    limit = z.BitVecVal(extent, 65, ctx=ctx)
    status = theory.bv(0)
    for index in range(0, 6, 2):
        pointer, length = wide[index:index + 2]
        code = z.If(z.UGT(length, limit), theory.bv(1),
                    z.If(z.And(length != 0, pointer == 0), theory.bv(2),
                         z.If(z.UGT(pointer + length, maximum), theory.bv(3),
                              theory.bv(0))))
        status = z.If(status == 0, code, status)
    for left, right in ((0, 2), (0, 4), (2, 4)):
        lp, ll, rp, rl = wide[left], wide[left + 1], wide[right], wide[right + 1]
        overlap = z.And(ll != 0, rl != 0, z.ULT(lp, rp + rl), z.ULT(rp, lp + ll))
        status = z.If(z.And(status == 0, overlap), theory.bv(4), status)
    return status


def wide_access(theory, words, address, size, write, *, extent=MAX_EXTENT):
    """Mathematical end-of-access containment using one extra arithmetic bit."""
    z = theory.z
    position = z.ZeroExt(1, address)
    end = position + z.BitVecVal(size, 65, ctx=theory.ctx)
    choices = []
    for index in (0, 2, 4):
        if write and index == 0:
            continue
        pointer = z.ZeroExt(1, words[index])
        length = z.ZeroExt(1, words[index + 1])
        choices.append(z.And(z.UGE(position, pointer), z.ULE(end, pointer + length)))
    return z.And(wide_status(theory, words, extent) == 0, z.Or(*choices))


def concrete_status(words, extent=MAX_EXTENT):
    """Integer oracle with unbounded Python addition and early returns."""
    for pointer, length in zip(words[::2], words[1::2]):
        if length > extent:
            return 1
        if length and pointer == 0:
            return 2
        if pointer + length > MASK64:
            return 3
    for left, right in ((0, 2), (0, 4), (2, 4)):
        lp, ll, rp, rl = words[left], words[left + 1], words[right], words[right + 1]
        if ll and rl and lp < rp + rl and rp < lp + ll:
            return 4
    return 0


def machine_state(theory, regions=None, *, word_memory=False, legacy_loan=None,
                  words=None):
    abi_words = (regions.words if regions is not None else ()) if words is None else words
    machine = Executor(theory, {"text": b"\xc3", "entry": 0, "calls": {}},
                       abi_words, legacy_loan, word_memory_forms=word_memory,
                       window_regions=regions)
    state = State(
        0, z3.BoolVal(True, ctx=theory.ctx), dict(machine.initial),
        {"zf": z3.Bool("prior_zf", ctx=theory.ctx),
         "cf": z3.Bool("prior_cf", ctx=theory.ctx)},
        {}, {}, theory.memory,
    )
    state.registers[4] = machine.sp - theory.bv(64)
    return machine, state


class WindowRegionTests(unittest.TestCase):
    def assert_unsat(self, theory, *expressions):
        solver = z3.Solver(ctx=theory.ctx)
        solver.set(timeout=10000)
        solver.add(*expressions)
        self.assertEqual(str(solver.check()), "unsat")

    def assert_sat(self, theory, *expressions):
        solver = z3.Solver(ctx=theory.ctx)
        solver.set(timeout=10000)
        solver.add(*expressions)
        self.assertEqual(str(solver.check()), "sat")

    def test_exact_descriptor_shape_width_context_and_extent(self):
        theory, regions = context()
        self.assertEqual(ROLE_PERMISSIONS,
                         (("plan", False), ("window", True), ("receipt", True)))
        for words in (list(regions.words), regions.words[:4], regions.words + (theory.bv(0),)):
            with self.subTest(words=words), self.assertRaises(WindowRegionRejected):
                WindowRegions(z3, theory.ctx, words)
        for word in (z3.BitVec("narrow", 32, ctx=theory.ctx),
                     z3.Bool("boolean", ctx=theory.ctx), 0):
            with self.subTest(word=word), self.assertRaises(WindowRegionRejected):
                WindowRegions(z3, theory.ctx, (word,) + regions.words[1:])
        other = z3.Context()
        with self.assertRaises(WindowRegionRejected):
            WindowRegions(z3, theory.ctx,
                          (z3.BitVec("other_context", 64, ctx=other),) + regions.words[1:])
        for extent in (True, False, 0, -1, MAX_EXTENT + 1, 1.0, "1048576"):
            with self.subTest(extent=extent), self.assertRaises(WindowRegionRejected):
                WindowRegions(z3, theory.ctx, regions.words, extent)

    def test_machine_binding_is_exact_and_mutable_list_is_not_retained(self):
        theory, regions = context()
        given = list(regions.words)
        machine, _state = machine_state(theory, regions, words=given)
        given[0] = theory.bv(0)
        self.assertIs(machine.words, regions.words)
        self.assertTrue(z3.eq(machine.initial[7], regions.words[0]))
        self.assertEqual(len(machine.window_region_assumptions), 6)
        with self.assertRaises(WindowRegionRejected):
            machine_state(theory, regions, words=regions.words[::-1])
        with self.assertRaises(SafeCoreMachineRejected):
            machine_state(theory, regions, legacy_loan=(regions.words[0], regions.words[1], "readbuf"))
        with self.assertRaises(SafeCoreMachineRejected):
            Executor(theory, {"text": b"\xc3", "entry": 0, "calls": {}},
                     regions.words, None, window_regions={})

    def test_symbolic_status_matches_independent_wide_arithmetic(self):
        theory, regions = context()
        expected = wide_status(theory, regions.words)
        self.assert_unsat(theory, regions.abi_status() != expected)
        self.assert_unsat(theory, z3.Extract(31, 0, regions.abi_rejection_word()) != 0)
        self.assert_unsat(theory, z3.ZeroExt(32, z3.Extract(
            63, 32, regions.abi_rejection_word())) != expected)

    def test_concrete_priority_overflow_empty_and_alias_controls(self):
        cases = [BASE, (0, 0, 0, 0, 0, 0), (MASK64, 0, MASK64, 0, MASK64, 0)]
        for region in range(3):
            for pointer, length in ((0, 1), (0x1000, MAX_EXTENT + 1),
                                    (MASK64 - 3, 8), (MASK64, 1),
                                    (MASK64 - 1, 1), (0, 0)):
                row = list(BASE)
                row[2 * region:2 * region + 2] = [pointer, length]
                cases.append(tuple(row))
        # First invalid region wins, even when a later region has extent code 1.
        cases.extend(((0, 1, 0x2000, 64, 0x3000, MAX_EXTENT + 1),
                      (0x1000, 64, 0, 1, 0x3000, MAX_EXTENT + 1),
                      (0x1000, 64, 0x1000, 64, 0x3000, MAX_EXTENT + 1)))
        for left, right in ((0, 2), (0, 4), (2, 4)):
            row = list(BASE)
            row[right] = row[left] + 1
            cases.append(tuple(row))
            row[right] = row[left] + row[left + 1]
            cases.append(tuple(row))
        cases.append((0x100000, MAX_EXTENT, 0x200000, MAX_EXTENT, 0x300000, MAX_EXTENT))
        for words in cases:
            theory, regions = context(words)
            with self.subTest(words=words):
                self.assertEqual(z3.simplify(regions.abi_status()).as_long(),
                                 concrete_status(words))
                self.assertEqual(z3.simplify(regions.abi_rejection_word()).as_long(),
                                 concrete_status(words) << 32)

    def test_symbolic_access_permissions_and_full_interval_match_wide_oracle(self):
        theory, regions = context()
        address = z3.BitVec("access_address", 64, ctx=theory.ctx)
        for size in (1, 8):
            for write in (False, True):
                with self.subTest(size=size, write=write):
                    self.assert_unsat(
                        theory,
                        regions.access_allowed(address, size, write=write) !=
                        wide_access(theory, regions.words, address, size, write),
                    )
        for size in (True, 0, 2, 7, 16):
            with self.subTest(size=size), self.assertRaises(WindowRegionRejected):
                regions.access_allowed(address, size)
        with self.assertRaises(WindowRegionRejected):
            regions.access_allowed(address, 1, write=1)

    def test_each_pair_alias_refusal_is_nonvacuous_and_closes_body_access(self):
        for left, right in ((0, 2), (0, 4), (2, 4)):
            theory, regions = context()
            w = regions.words
            valid_ranges = [regions.range_admitted(w[k], w[k + 1]) for k in (0, 2, 4)]
            overlap = z3.And(w[left + 1] != 0, w[right + 1] != 0,
                             z3.ULT(z3.ZeroExt(1, w[left]),
                                    z3.ZeroExt(1, w[right]) + z3.ZeroExt(1, w[right + 1])),
                             z3.ULT(z3.ZeroExt(1, w[right]),
                                    z3.ZeroExt(1, w[left]) + z3.ZeroExt(1, w[left + 1])))
            self.assert_sat(theory, *valid_ranges, overlap)
            self.assert_unsat(theory, *valid_ranges, overlap, regions.abi_status() != 4)
            for write in (False, True):
                self.assert_unsat(theory, *valid_ranges, overlap,
                                  regions.access_allowed(w[2], 1, write=write))

    def test_exact_endpoints_and_cross_region_word_are_refused(self):
        theory, regions = context((0x1000, 64, 0x1040, 64, 0x3000, 64))
        cases = (
            (0x0fff, 1, False, False),
            (0x1000, 1, False, True), (0x1000, 1, True, False),
            (0x103f, 1, False, True), (0x103f, 1, True, False),
            (0x1040, 1, True, True), (0x1078, 8, True, True),
            (0x1079, 8, True, False), (0x1080, 1, False, False),
            (0x103c, 8, False, False), (0x103c, 8, True, False),
            (0x3038, 8, True, True), (0x3039, 8, True, False),
            (MASK64 - 3, 8, False, False),
        )
        for address, size, write, expected in cases:
            with self.subTest(address=hex(address), size=size, write=write):
                self.assertEqual(z3.is_true(z3.simplify(regions.access_allowed(
                    theory.bv(address), size, write=write))), expected)

    def test_stack_separation_has_exact_boundaries_and_is_not_an_abi_code(self):
        stack = 0x100008
        low = stack - STACK_BYTES
        for pointer, length, accepted in (
                (low - 1, 1, True), (low, 1, False),
                (stack + 7, 1, False), (stack + 8, 1, True),
                (stack, 0, True)):
            theory, regions = context((pointer, length, 0, 0, 0, 0))
            self.assertEqual(z3.simplify(regions.abi_status()).as_long(), 0)
            assumptions = z3.And(*regions.caller_assumptions(theory.bv(stack)))
            with self.subTest(pointer=pointer, length=length):
                self.assertEqual(z3.is_true(z3.simplify(assumptions)), accepted)
        # An invalid receipt cannot erase a valid plan's stack premise.
        theory, regions = context((stack, 1, 0, 0, 0x3000, MAX_EXTENT + 1))
        self.assertEqual(z3.simplify(regions.abi_status()).as_long(), 1)
        self.assertTrue(z3.is_false(z3.simplify(z3.And(
            *regions.caller_assumptions(theory.bv(stack))))))

    def test_nonempty_admitted_domain_and_stack_contract_are_satisfiable(self):
        theory, regions = context()
        stack = z3.BitVec("caller_stack", 64, ctx=theory.ctx)
        self.assert_sat(theory, regions.admitted(), *regions.caller_assumptions(stack),
                        *[z3.UGT(regions.words[index], theory.bv(0)) for index in (1, 3, 5)])
        for access_index in (0, 2, 4):
            self.assert_sat(theory, regions.admitted(), *regions.caller_assumptions(stack),
                            regions.access_allowed(regions.words[access_index], 1,
                                                   write=access_index != 0))


    def test_selected_extent_is_exact_without_an_implicit_window_size_change(self):
        for extent in (1, 64, 65536, MAX_EXTENT):
            for extra, expected in ((0, 0), (1, 1)):
                theory, regions = context(
                    (0x100000, extent + extra, 0x300000, 0, 0x500000, 0),
                    extent=extent)
                with self.subTest(extent=extent, extra=extra):
                    self.assertEqual(regions.extent, extent)
                    self.assertEqual(z3.simplify(regions.abi_status()).as_long(), expected)

    def test_symbolic_full_access_is_disjoint_from_the_reserved_stack(self):
        theory, regions = context()
        stack = z3.BitVec("stack_for_access", 64, ctx=theory.ctx)
        address = z3.BitVec("address_for_stack", 64, ctx=theory.ctx)
        premises = regions.caller_assumptions(stack)
        stack_bounds = premises[:3]
        wide_stack = z3.ZeroExt(1, stack)
        wide_address = z3.ZeroExt(1, address)
        low = wide_stack - z3.BitVecVal(STACK_BYTES, 65, ctx=theory.ctx)
        high = wide_stack + z3.BitVecVal(8, 65, ctx=theory.ctx)
        # First prove the exact nonwrapping conversion of the reserved stack
        # endpoints. These are conditional lemmas, never extra caller premises.
        endpoint_equalities = z3.And(
            z3.ZeroExt(1, stack-theory.bv(STACK_BYTES)) == low,
            z3.ZeroExt(1, stack+theory.bv(8)) == high)
        stack_bridge = z3.Implies(z3.And(*stack_bounds), endpoint_equalities)
        self.assert_unsat(theory, z3.Not(stack_bridge))

        # Universal unsigned interval lemma, with independent 65-bit endpoints:
        # [start,end] inside [left,right], and that region below/above the
        # reserved stack, cannot overlap the stack. No address addition or
        # three-region ABI status occurs in this order-only theorem.
        left, right, start, end, bottom, top = (
            z3.BitVec("interval_" + name, 65, ctx=theory.ctx)
            for name in ("left", "right", "start", "end", "bottom", "top"))
        contains = z3.And(z3.ULE(left, start), z3.ULE(end, right))
        separate = z3.Or(z3.ULE(right, bottom), z3.UGE(left, top))
        intersects = z3.And(z3.ULT(start, top), z3.ULT(bottom, end))
        interval_lemma = z3.Implies(z3.And(contains, separate), z3.Not(intersects))
        self.assert_unsat(theory, z3.Not(interval_lemma))

        numeric_lemmas = []
        separation_lemmas = []
        records = regions.regions()
        for index, (_name, pointer, length, _mutable) in enumerate(records):
            numeric = regions.range_admitted(pointer, length)
            numeric_lemma = z3.Implies(regions.admitted(), numeric)
            self.assert_unsat(theory, z3.Not(numeric_lemma))
            numeric_lemmas.append(numeric_lemma)
            region_right = z3.ZeroExt(1, pointer+length)
            region_left = z3.ZeroExt(1, pointer)
            wide_separate = z3.Or(z3.ULE(region_right, low), z3.UGE(region_left, high))
            # Nonempty region: its own original caller implication suffices.
            # Other regions' aliases or stack positions cannot help this proof.
            separation_lemma = z3.Implies(
                z3.And(*stack_bounds, numeric, premises[3+index], length != 0),
                wide_separate)
            self.assert_unsat(theory, stack_bridge, z3.Not(separation_lemma))
            separation_lemmas.append(separation_lemma)

        word_start = z3.BitVec("contained_access_start", 64, ctx=theory.ctx)
        word_end = z3.BitVec("contained_region_end", 64, ctx=theory.ctx)
        for size in (1, 8):
            amount = theory.bv(size)
            wide_amount = z3.BitVecVal(size, 65, ctx=theory.ctx)
            # Unsigned end-start is nonwrapping under start<=end. Prove this
            # two-word bridge independently, then instantiate each actual end.
            difference_lemma = z3.Implies(
                z3.And(z3.ULE(word_start, word_end),
                       z3.UGE(word_end-word_start, amount)),
                z3.ULE(z3.ZeroExt(1, word_start)+wide_amount, z3.ZeroExt(1, word_end)))
            self.assert_unsat(theory, z3.Not(difference_lemma))
            read_allowed = regions.access_allowed(address, size, write=False)
            self.assertTrue(z3.is_and(read_allowed))
            self.assertEqual(read_allowed.num_args(), 2)
            self.assertTrue(z3.eq(read_allowed.arg(0), regions.admitted()))
            self.assertTrue(z3.is_or(read_allowed.arg(1)))
            read_cases = tuple(read_allowed.arg(1).children())
            self.assertEqual(len(read_cases), 3)
            proved = [stack_bridge, *numeric_lemmas, *separation_lemmas]
            for index, (_name, pointer, length, _mutable) in enumerate(records):
                case = read_cases[index]  # the actual model predicate, not a replacement
                region_left = z3.ZeroExt(1, pointer)
                region_right = z3.ZeroExt(1, pointer+length)
                access_end = wide_address+wide_amount
                contained = z3.And(z3.ULE(region_left, wide_address),
                                   z3.ULE(access_end, region_right))
                nonempty = z3.Implies(case, length != 0)
                self.assert_unsat(theory, z3.Not(nonempty))
                instantiated_difference = z3.substitute(
                    difference_lemma, (word_start, address), (word_end, pointer+length))
                containment_lemma = z3.Implies(case, contained)
                self.assert_unsat(theory, instantiated_difference, z3.Not(containment_lemma))
                # Substitution of an already universally proved theorem is
                # exact; no SAT/unknown answer is converted into a proved fact.
                interval_instance = z3.substitute(
                    interval_lemma, (left, region_left), (right, region_right),
                    (start, wide_address), (end, access_end), (bottom, low), (top, high))
                proved.extend((nonempty, containment_lemma, interval_instance))
            for write in (False, True):
                allowed = regions.access_allowed(address, size, write=write)
                self.assertTrue(z3.is_and(allowed))
                self.assertEqual(allowed.num_args(), 2)
                self.assertTrue(z3.eq(allowed.arg(0), regions.admitted()))
                self.assertTrue(z3.is_or(allowed.arg(1)))
                cases = tuple(allowed.arg(1).children())
                selected = read_cases[1:] if write else read_cases
                self.assertEqual(len(cases), len(selected))
                self.assertTrue(all(z3.eq(a, b) for a, b in zip(cases, selected)))
                overlap = z3.And(z3.ULT(wide_address, high),
                                 z3.ULT(low, wide_address+wide_amount))
                with self.subTest(size=size, write=write):
                    # Retain the original nonvacuity check and exact theorem.
                    # Each added lemma was proved above (or universally
                    # instantiated); the original input domain is unchanged.
                    self.assert_sat(theory, *premises, allowed)
                    self.assert_unsat(theory, *premises, allowed, overlap, *proved)

    def test_executor_load_and_store_use_the_shared_byte_array(self):
        for size in (1, 8):
            theory, regions = context()
            index = z3.BitVec("safe_offset", 64, ctx=theory.ctx)
            value = z3.BitVec("stored_word", 64, ctx=theory.ctx)
            address = regions.words[2] + index
            machine, state = machine_state(theory, regions, word_memory=size == 8)
            allowed = regions.access_allowed(address, size, write=True)
            machine.memory(state, address, size, value)
            expected = theory.memory
            for byte in range(size):
                expected = z3.Store(expected, address + theory.bv(byte),
                                    z3.Extract(8 * byte + 7, 8 * byte, value))
            self.assert_unsat(theory, allowed, state.memory != expected)
            self.assert_unsat(theory, allowed, z3.Or(*machine.faults))
            readback = machine.memory(state, address, size)
            self.assert_unsat(theory, allowed,
                              readback != z3.Extract(size * 8 - 1, 0, value))
            # All caller bytes outside this exact interval keep their value.
            elsewhere = z3.BitVec("outside_byte", 64, ctx=theory.ctx)
            distinct = [elsewhere != address + theory.bv(byte) for byte in range(size)]
            self.assert_unsat(theory, allowed, *distinct,
                              z3.Select(state.memory, elsewhere) !=
                              z3.Select(theory.memory, elsewhere))

    def test_executor_denied_plan_write_and_invalid_global_abi_record_faults(self):
        for words, target in ((BASE, 0x1000),
                              ((0x1000, 64, 0x1000, 64, 0x3000, 64), 0x1000),
                              ((0x1000, 64, 0x2000, 64, 0, 1), 0x2000)):
            theory, regions = context(words)
            machine, state = machine_state(theory, regions)
            machine.memory(state, theory.bv(target), 1, theory.bv(0x55))
            self.assertTrue(z3.is_false(z3.simplify(state.path)))
            self.assertTrue(z3.is_true(z3.simplify(z3.Or(*machine.faults))))

    def test_word_width_gate_and_legacy_default_are_unchanged(self):
        theory, regions = context(BASE)
        machine, state = machine_state(theory, regions)
        machine.memory(state, theory.bv(0x2000), 8, theory.bv(1))
        self.assertTrue(z3.is_false(z3.simplify(state.path)))
        self.assertTrue(z3.is_true(z3.simplify(z3.Or(*machine.faults))))
        default, blocked = machine_state(theory)
        self.assertIsNone(default.window_regions)
        self.assertEqual(default.window_region_assumptions, ())
        default.memory(blocked, theory.bv(0x2000), 1)
        self.assertTrue(z3.is_false(z3.simplify(blocked.path)))
        legacy, old_state = machine_state(
            theory, legacy_loan=(theory.bv(0x2000), theory.bv(64), "mutbuf"))
        legacy.memory(old_state, theory.bv(0x2000), 1, theory.bv(7))
        self.assertTrue(z3.is_true(z3.simplify(old_state.path)))
        self.assert_unsat(theory, z3.Select(old_state.memory, theory.bv(0x2000)) != 7)

    def test_stack_path_still_works_when_numeric_caller_abi_is_refused(self):
        theory, regions = context((0x1000, 64, 0x2000, 64, 0, 1))
        machine, state = machine_state(theory, regions)
        address = machine.sp - theory.bv(8)
        value = theory.bv(0x0123456789abcdef)
        machine.memory(state, address, 8, value)
        self.assertTrue(z3.is_true(z3.simplify(state.path)))
        self.assertTrue(z3.eq(machine.memory(state, address, 8), value))
        self.assertTrue(z3.eq(state.memory, theory.memory))
        self.assertEqual(machine.faults, [])

    def test_ignoring_alias_or_plan_permission_has_real_counterexamples(self):
        theory, regions = context()
        w = regions.words
        # A local window bound alone would allow writing a shared plan/window
        # address. The actual contract rejects that alias before body access.
        self.assert_sat(theory,
                        *[regions.range_admitted(w[k], w[k + 1]) for k in (0, 2, 4)],
                        w[0] == w[2], z3.UGT(w[1], theory.bv(0)), z3.UGT(w[3], theory.bv(0)),
                        regions.abi_status() == 4,
                        z3.Not(regions.access_allowed(w[2], 1, write=True)))
        # Numerical admission is compatible with a valid read-only plan; that
        # domain is not vacuous merely because writing the plan is forbidden.
        self.assert_sat(theory, regions.admitted(),
                        regions.access_allowed(w[0], 1),
                        z3.Not(regions.access_allowed(w[0], 1, write=True)))


if __name__ == "__main__":
    unittest.main()
