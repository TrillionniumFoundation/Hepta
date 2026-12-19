"""Source-prepared controls for the internal three-region Core reference.

No actual window Core/ELF, checkpoint, compiler or transaction is used.
At publication these tests and all SMT queries remain unexecuted.
"""
from __future__ import annotations

from copy import deepcopy
import json
import unittest

import z3

from hepta.hia_program import HIAProgramRejected, VerifiedProgram, verify_program
from hepta.hia_safe_core import SafeCoreRejected, _Theory, _profile
from hepta.hia_safe_core_window_reference import (
    CORE_LOAN_TYPES, WindowCoreReference, WindowCoreReferenceRejected,
)
from hepta.hia_safe_core_window_regions import MAX_EXTENT, WindowRegions


MASK64 = (1 << 64) - 1
BASE = (0x1000, 64, 0x2000, 64, 0x3000, 64)


def parameter(name, typ):
    return {"name": name, "type": typ}


def operation(name, args=(), out=None, attrs=None):
    return {"op": name, "args": list(args), "out": [] if out is None else [parameter(*out)],
            "attrs": {} if attrs is None else dict(attrs)}


def constant(name, value, typ="u32"):
    return operation("const", out=(name, typ), attrs={"value": value})


def program(ops=None, *, params=None, blocks=None):
    params = ([parameter("plan", "readbuf"), parameter("window", "mutbuf"),
               parameter("receipt", "mutbuf")] if params is None else deepcopy(params))
    if blocks is None:
        blocks = [{"id": "entry", "params": deepcopy(params),
                   "ops": [constant("status", 64)] if ops is None else deepcopy(ops),
                   "term": {"op": "ret", "values": ["status"]}}]
    return {
        "schema": "hepta.hia.program.v9", "module": "window_reference_component",
        # Borrowed parameters are internal; omitted exports infer no scalar entrypoint.
        "functions": [{"name": "window_fragment", "params": params, "returns": ["u32"],
                       "effects": ["read", "write", "trap"], "entry": "entry",
                       "blocks": deepcopy(blocks)}],
    }


def bound(document=None, words=None, *, extent=MAX_EXTENT):
    theory = _Theory(z3, 60000)
    values = (tuple(z3.BitVec("core_word_" + str(i), 64, ctx=theory.ctx) for i in range(6))
              if words is None else tuple(theory.bv(word) for word in words))
    regions = WindowRegions(z3, theory.ctx, values, extent)
    reference = theory.window_arguments(program() if document is None else document, regions)
    return theory, regions, reference


def merged(theory, reference):
    fn, blocks = reference.body()
    outcomes = theory.reference(fn, blocks, reference.regions.extent,
                                window_reference=reference)
    return theory.merge(outcomes)


def integer_status(words, extent=MAX_EXTENT):
    for pointer, length in zip(words[::2], words[1::2]):
        if length > extent:
            return 1
        if length and pointer == 0:
            return 2
        if pointer + length > MASK64:
            return 3
    for left, right in ((0, 2), (0, 4), (2, 4)):
        lp, ll, rp, rl = words[left], words[left + 1], words[right], words[right + 1]
        if ll and rl and max(lp, rp) < min(lp + ll, rp + rl):
            return 4
    return 0


def copying_program(*, renamed=False):
    ops = [
        constant("zero", 0, "usize"),
        operation("buffer.load", ["plan" if not renamed else "plan_next", "zero"], ("byte", "u8")),
        operation("buffer.store", ["window" if not renamed else "window_next", "zero", "byte"]),
        operation("buffer.store", ["receipt" if not renamed else "receipt_next", "zero", "byte"]),
        constant("status", 64),
    ]
    if not renamed:
        return program(ops)
    initial = [parameter("plan", "readbuf"), parameter("window", "mutbuf"),
               parameter("receipt", "mutbuf")]
    target = [parameter("plan_next", "readbuf"), parameter("window_next", "mutbuf"),
              parameter("receipt_next", "mutbuf")]
    return program(blocks=[
        {"id": "entry", "params": initial, "ops": [],
         "term": {"op": "jump", "target": "body", "args": ["plan", "window", "receipt"]}},
        {"id": "body", "params": target, "ops": ops,
         "term": {"op": "ret", "values": ["status"]}},
    ])


def writing_then_trapping_program():
    return program([
        constant("zero", 0, "usize"), constant("first", 0x11, "u8"),
        operation("buffer.store", ["window", "zero", "first"]),
        constant("word", 0xaabbccdd11223344, "u64"),
        operation("buffer.store.u64.le", ["window", "zero", "word"]),
        constant("later", 0x22, "u8"),
        operation("buffer.store", ["receipt", "zero", "later"]),
        constant("status", 64),
    ])


def looping_program():
    params = [parameter("plan", "readbuf"), parameter("window", "mutbuf"),
              parameter("receipt", "mutbuf")]
    middle = [parameter("plan_loop", "readbuf"), parameter("window_loop", "mutbuf"),
              parameter("receipt_loop", "mutbuf"), parameter("status_loop", "u32")]
    return program(blocks=[
        {"id": "entry", "params": params, "ops": [constant("initial", 0)],
         "term": {"op": "jump", "target": "loop",
                  "args": ["plan", "window", "receipt", "initial"]}},
        {"id": "loop", "params": middle,
         "ops": [constant("zero_loop", 0),
                 operation("compare.eq", ["status_loop", "zero_loop"], ("again", "bool"))],
         "term": {"op": "branch", "cond": "again",
                  "then": {"target": "loop",
                           "args": ["plan_loop", "window_loop", "receipt_loop", "status_loop"]},
                  "else": {"target": "done", "args": ["status_loop"]}}},
        {"id": "done", "params": [parameter("final", "u32")], "ops": [],
         "term": {"op": "ret", "values": ["final"]}},
    ])


class WindowCoreReferenceTests(unittest.TestCase):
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

    def test_explicit_binding_preserves_six_words_and_three_origins(self):
        theory, regions, reference = bound()
        self.assertIs(type(reference), WindowCoreReference)
        self.assertIs(theory.words, regions.words)
        self.assertIsNone(theory.loan)
        self.assertIs(theory._window_core_reference, reference)
        self.assertEqual(reference.names, ("plan", "window", "receipt"))
        self.assertEqual(tuple(loan[2] for loan in reference.loans), CORE_LOAN_TYPES)
        for index, name in enumerate(reference.names):
            self.assertIs(theory.inputs[name], reference.loans[index])
            self.assertTrue(z3.eq(reference.loans[index][0], regions.words[2 * index]))
            self.assertTrue(z3.eq(reference.loans[index][1], regions.words[2 * index + 1]))
            length, memory, trap = reference.operation(
                "buffer.len", [reference.loans[index]], theory.memory)
            self.assertTrue(z3.eq(length, regions.words[2 * index + 1]))
            self.assertIs(memory, theory.memory)
            self.assertIsNone(trap)
        with self.assertRaises(SafeCoreRejected):
            theory.arguments(reference.body()[0])
        with self.assertRaises(WindowCoreReferenceRejected):
            theory.window_arguments(program(), regions)

    def test_reference_requires_exact_binding_body_extent_words_and_memory(self):
        theory, regions, reference = bound()
        fn, blocks = reference.body()
        with self.assertRaises(SafeCoreRejected):
            theory.reference(fn, blocks, regions.extent)
        with self.assertRaises(SafeCoreRejected):
            theory.reference(fn, blocks, regions.extent, window_reference=object())
        for extent in (True, regions.extent - 1, regions.extent + 1):
            with self.subTest(extent=extent), self.assertRaises(WindowCoreReferenceRejected):
                theory.reference(fn, blocks, extent, window_reference=reference)
        changed = deepcopy(fn)
        changed["blocks"][0]["ops"][0]["attrs"]["value"] = 63
        with self.assertRaises(WindowCoreReferenceRejected):
            theory.reference(changed, {b["id"]: b for b in changed["blocks"]},
                             regions.extent, window_reference=reference)
        mutations = (
            lambda t, r: setattr(t, "words", list(r.words)),
            lambda t, r: t.inputs.__setitem__("plan", r.loans[1]),
            lambda t, r: t.widths.__setitem__("u32", 64),
            lambda t, r: setattr(t, "memory", z3.Store(t.memory, t.bv(0),
                                                       z3.BitVecVal(1, 8, ctx=t.ctx))),
        )
        for mutate in mutations:
            other, region, ref = bound()
            body, mapping = ref.body()
            mutate(other, ref)
            with self.assertRaises(WindowCoreReferenceRejected):
                other.reference(body, mapping, region.extent, window_reference=ref)

    def test_binding_rejects_wrong_roles_nonfresh_theory_and_foreign_context(self):
        for role in range(3):
            params = [parameter("plan", "readbuf"), parameter("window", "mutbuf"),
                      parameter("receipt", "mutbuf")]
            params[role]["type"] = "mutbuf" if role == 0 else "readbuf"
            with self.subTest(role=role), self.assertRaises(WindowCoreReferenceRejected):
                bound(program(params=params))
        theory = _Theory(z3, 60000)
        words = tuple(theory.bv(word) for word in BASE)
        regions = WindowRegions(z3, theory.ctx, words)
        theory.arguments({"params": [parameter("scalar", "u64")]})
        with self.assertRaises(WindowCoreReferenceRejected):
            theory.window_arguments(program(), regions)
        foreign = _Theory(z3, 60000)
        foreign_regions = WindowRegions(z3, foreign.ctx, tuple(foreign.bv(w) for w in BASE))
        with self.assertRaises(WindowCoreReferenceRejected):
            _Theory(z3, 60000).window_arguments(program(), foreign_regions)

    def test_existing_public_profile_and_internal_finite_acyclic_gates_stay_closed(self):
        internal = program()
        checked = verify_program(internal)
        self.assertNotIn("exports", checked.as_dict())
        self.assertEqual(checked.scalar_entrypoints, frozenset())
        # Preserve the original public resource-signature refusal. A manually
        # constructed VerifiedProgram is reverified at the internal entry too.
        exported = deepcopy(internal)
        exported["exports"] = ["window_fragment"]
        with self.assertRaisesRegex(HIAProgramRejected, "public exports cannot carry resource descriptors"):
            verify_program(exported)
        forged_export = VerifiedProgram(
            json.dumps(exported, sort_keys=True, separators=(",", ":")).encode())
        for public_form in (exported, forged_export):
            with self.subTest(public_form=type(public_form).__name__):
                with self.assertRaisesRegex(HIAProgramRejected, "public exports cannot carry resource descriptors"):
                    bound(public_form, BASE)
        with self.assertRaises(SafeCoreRejected):
            _profile(checked, foreign_buffer_exports=(("window_fragment", MAX_EXTENT),),
                     profile_version=3)
        with self.assertRaisesRegex(WindowCoreReferenceRejected, "loops"):
            bound(looping_program())
        too_many = program([constant("unused_" + str(i), i) for i in range(64)] +
                           [constant("status", 64)])
        with self.assertRaisesRegex(WindowCoreReferenceRejected, "budget"):
            bound(too_many)
        shift = program([
            constant("source", 1, "u64"), constant("count", 0, "u64"),
            operation("int.shl.checked", ["source", "count"], ("shifted", "u64")),
            operation("int.cast", ["shifted"], ("status", "u32"), {"mode": "wrap"}),
        ])
        with self.assertRaisesRegex(WindowCoreReferenceRejected, "inventory"):
            bound(shift)
        multiple = program()
        extra = deepcopy(multiple["functions"][0])
        extra["name"] = "another_fragment"
        multiple["functions"].append(extra)
        with self.assertRaisesRegex(WindowCoreReferenceRejected, "one primitive"):
            bound(multiple)

    def test_refusal_prefix_matches_independent_machine_model_for_all_inputs(self):
        theory, regions, reference = bound()
        coverage, abort, result, memory = merged(theory, reference)
        expected = z3.If(regions.admitted(), theory.bv(64), regions.abi_rejection_word())
        self.assert_unsat(theory, z3.Not(coverage))
        self.assert_unsat(theory, abort)
        self.assert_unsat(theory, result != expected)
        self.assert_unsat(theory, memory != theory.memory)
        _refusals, body = reference.wrapper_prefix(theory.memory)
        self.assert_unsat(theory, body != regions.admitted())
        self.assert_sat(theory, body)
        for code in (1, 2, 3, 4):
            self.assert_sat(theory, regions.abi_status() == code, z3.Not(body))

    def test_concrete_refusal_priority_empty_and_adjacent_ranges_keep_memory(self):
        cases = [
            BASE, (0, 0, 0, 0, 0, 0), (MASK64, 0, MASK64, 0, MASK64, 0),
            (0x1000, 64, 0x1040, 64, 0x1080, 64),
            (0, 1, 0x2000, 64, 0x3000, MAX_EXTENT + 1),
            (0x1000, 64, 0x1000, 64, 0x3000, MAX_EXTENT + 1),
            (MASK64, 1, 0x2000, 64, 0x3000, 64),
            (0x1000, 64, 0x2000, 64, MASK64 - 1, 1),
            (0x1000, 64, 0x2000, 64, 0x1001, 1),
        ]
        for words in cases:
            theory, _regions, reference = bound(words=words)
            coverage, abort, result, memory = merged(theory, reference)
            code = integer_status(words)
            with self.subTest(words=words):
                self.assertTrue(z3.is_true(z3.simplify(coverage)))
                self.assertTrue(z3.is_false(z3.simplify(abort)))
                self.assertEqual(z3.simplify(result).as_long(), code << 32 if code else 64)
                self.assert_unsat(theory, memory != theory.memory)

    def test_Core_index_bounds_match_original_rules_and_imply_machine_permission(self):
        theory, regions, reference = bound()
        index = z3.BitVec("Core_index", 64, ctx=theory.ctx)
        _refusals, body = reference.wrapper_prefix(theory.memory)
        for origin, loan in enumerate(reference.loans):
            for size in (1, 8):
                _value, _memory, trap = reference.access(theory.memory, loan, index, size)
                length = loan[1]
                old_rule = (z3.UGE(index, length) if size == 1 else
                            z3.Or(z3.UGT(index, length),
                                  z3.ULT(length - index, theory.bv(8))))
                self.assert_unsat(theory, trap != old_rule)
                allowed = regions.access_allowed(loan[0] + index, size)
                self.assert_unsat(theory, body, z3.Not(trap), z3.Not(allowed))
                self.assert_sat(theory, body, z3.Not(trap))
                if origin != 0:
                    _value, _memory, write_trap = reference.access(
                        theory.memory, loan, index, size, write=True, value=theory.bv(1))
                    self.assert_unsat(theory, trap != write_trap)
                    self.assert_unsat(theory, body, z3.Not(trap),
                                      z3.Not(regions.access_allowed(loan[0] + index, size,
                                                                   write=True)))

    def test_access_endpoints_widths_contexts_and_forged_origins_are_refused(self):
        theory, _regions, reference = bound(words=BASE)
        for size, index, trapped in ((1, 63, False), (1, 64, True),
                                    (8, 56, False), (8, 57, True),
                                    (1, MASK64, True), (8, MASK64, True)):
            _value, _memory, trap = reference.access(
                theory.memory, reference.loans[1], theory.bv(index), size)
            with self.subTest(size=size, index=index):
                self.assertEqual(z3.is_true(z3.simplify(trap)), trapped)
        with self.assertRaises(WindowCoreReferenceRejected):
            reference.access(theory.memory, reference.loans[0], theory.bv(0), 1,
                             write=True, value=theory.bv(1))
        forged = tuple(list(reference.loans[1]))
        with self.assertRaises(WindowCoreReferenceRejected):
            reference.access(theory.memory, forged, theory.bv(0), 1)
        forged_plan_write = (reference.words[0], reference.words[1], "mutbuf")
        with self.assertRaises(WindowCoreReferenceRejected):
            reference.operation("buffer.store", [forged_plan_write, theory.bv(0), theory.bv(1)],
                                theory.memory)
        other = z3.Context()
        for index in (0, z3.BitVec("narrow_index", 32, ctx=theory.ctx),
                      z3.BitVec("foreign_index", 64, ctx=other)):
            with self.subTest(index=index), self.assertRaises(WindowCoreReferenceRejected):
                reference.access(theory.memory, reference.loans[1], index, 1)
        for size in (True, 0, 2, 16):
            with self.subTest(size=size), self.assertRaises(WindowCoreReferenceRejected):
                reference.access(theory.memory, reference.loans[1], theory.bv(0), size)
        wrong_memory = z3.Array("wrong_range", z3.BitVecSort(64, theory.ctx),
                                z3.BitVecSort(16, theory.ctx))
        with self.assertRaises(WindowCoreReferenceRejected):
            reference.access(wrong_memory, reference.loans[1], theory.bv(0), 1)
        with self.assertRaises(WindowCoreReferenceRejected):
            reference.access(theory.memory, reference.loans[1], theory.bv(0), 1,
                             order="big")
        with self.assertRaises(WindowCoreReferenceRejected):
            reference.access(theory.memory, reference.loans[1], theory.bv(0), 1,
                             value=theory.bv(1))

    def test_CFG_renaming_preserves_three_formal_origins_and_shared_Array_effects(self):
        theory, regions, reference = bound(copying_program(renamed=True))
        coverage, abort, result, memory = merged(theory, reference)
        nonempty = [z3.UGT(regions.words[i], theory.bv(0)) for i in (1, 3, 5)]
        premise = z3.And(regions.admitted(), *nonempty)
        byte = z3.Select(theory.memory, regions.words[0])
        expected = z3.Store(z3.Store(theory.memory, regions.words[2], byte),
                            regions.words[4], byte)
        self.assert_sat(theory, premise)
        self.assert_unsat(theory, premise, z3.Not(coverage))
        self.assert_unsat(theory, premise, abort)
        self.assert_unsat(theory, premise, result != 64)
        self.assert_unsat(theory, premise, memory != expected)
        self.assert_unsat(theory, premise,
                          z3.Select(memory, regions.words[0]) !=
                          z3.Select(theory.memory, regions.words[0]))

    def test_abort_retains_prior_writes_and_excludes_trapped_and_later_writes(self):
        theory, regions, reference = bound(
            writing_then_trapping_program(), (0x1000, 64, 0x2000, 7, 0x3000, 64))
        coverage, abort, _result, memory = merged(theory, reference)
        self.assertTrue(z3.is_true(z3.simplify(regions.admitted())))
        self.assertTrue(z3.is_true(z3.simplify(coverage)))
        self.assertTrue(z3.is_true(z3.simplify(abort)))
        expected = z3.Store(theory.memory, theory.bv(0x2000),
                            z3.BitVecVal(0x11, 8, ctx=theory.ctx))
        self.assert_unsat(theory, memory != expected)
        self.assert_unsat(theory, z3.Select(memory, theory.bv(0x3000)) !=
                          z3.Select(theory.memory, theory.bv(0x3000)))
        empty, _empty_regions, empty_ref = bound(
            copying_program(), (0, 0, 0x2000, 64, 0x3000, 64))
        covered, aborted, _value, unchanged = merged(empty, empty_ref)
        self.assertTrue(z3.is_true(z3.simplify(covered)))
        self.assertTrue(z3.is_true(z3.simplify(aborted)))
        self.assert_unsat(empty, unchanged != empty.memory)

    def test_numeric_ABI_refusal_precedes_all_writing_body_effects(self):
        cases = [
            (0x1000, 64, 0x2000, 64, 0, 1),
            (0x1000, 64, 0x1000, 64, 0x3000, 64),
            (0x1000, MAX_EXTENT + 1, 0x2000, 64, 0x3000, 64),
            (0x1000, 64, 0x2000, 64, MASK64 - 2, 8),
        ]
        for words in cases:
            theory, regions, reference = bound(writing_then_trapping_program(), words)
            coverage, abort, result, memory = merged(theory, reference)
            with self.subTest(words=words):
                self.assertTrue(z3.is_true(z3.simplify(coverage)))
                self.assertTrue(z3.is_false(z3.simplify(abort)))
                self.assertEqual(z3.simplify(result).as_long(), integer_status(words) << 32)
                self.assert_unsat(theory, memory != theory.memory)
                self.assertTrue(z3.is_false(z3.simplify(regions.admitted())))

    def test_word_orders_roundtrip_byte_zero_extension_and_frame_property(self):
        theory, _regions, reference = bound(words=BASE)
        value = z3.BitVec("value_to_store", 64, ctx=theory.ctx)
        elsewhere = z3.BitVec("elsewhere", 64, ctx=theory.ctx)
        for origin in (1, 2):
            for order in ("little", "big"):
                loan, index = reference.loans[origin], theory.bv(1)
                suffix = "le" if order == "little" else "be"
                _none, after, trap = reference.operation(
                    "buffer.store.u64." + suffix, [loan, index, value], theory.memory)
                readback, _same, read_trap = reference.operation(
                    "buffer.load.u64." + suffix, [loan, index], after)
                self.assert_unsat(theory, trap)
                self.assert_unsat(theory, read_trap)
                self.assert_unsat(theory, readback != value)
                opposite, _same, _trap = reference.access(
                    after, loan, index, 8, order="big" if order == "little" else "little")
                reversed_bytes = z3.Concat(*[z3.Extract(8 * i + 7, 8 * i, value)
                                             for i in range(8)])
                self.assert_unsat(theory, opposite != reversed_bytes)
                untouched = [elsewhere != loan[0] + index + theory.bv(i) for i in range(8)]
                self.assert_unsat(theory, *untouched,
                                  z3.Select(after, elsewhere) !=
                                  z3.Select(theory.memory, elsewhere))
        byte, _same, trap = reference.access(theory.memory, reference.loans[0], theory.bv(0), 1)
        self.assert_unsat(theory, trap)
        self.assert_unsat(theory, z3.Extract(63, 8, byte) != 0)

    def test_machine_union_permission_cannot_replace_Core_loan_bounds(self):
        theory, regions, reference = bound(words=BASE)
        # A malformed lowering can leave the window and land in the receipt.
        # The machine's union of permitted ranges alone cannot catch that.
        index = theory.bv(0x1000)
        _value, _memory, trap = reference.access(
            theory.memory, reference.loans[1], index, 1, write=True, value=theory.bv(1))
        machine_allowed = regions.access_allowed(reference.loans[1][0] + index, 1, write=True)
        self.assertTrue(z3.is_true(z3.simplify(regions.admitted())))
        self.assertTrue(z3.is_true(z3.simplify(trap)))
        self.assertTrue(z3.is_true(z3.simplify(machine_allowed)))
        self.assert_sat(theory, trap, machine_allowed)

    def test_access_helper_requires_wrapper_path_and_abort_path_composition(self):
        theory, _regions, reference = bound(words=(0x1000, 64, 0x2000, 64, 0, 1))
        _failures, body = reference.wrapper_prefix(theory.memory)
        _value, _after, local_trap = reference.access(
            theory.memory, reference.loans[1], theory.bv(0), 1,
            write=True, value=theory.bv(1))
        # Local Core bounds are valid while the whole-call ABI refuses.
        # Only reference composition supplies the correct packed-return path.
        self.assertTrue(z3.is_false(z3.simplify(body)))
        self.assertTrue(z3.is_false(z3.simplify(local_trap)))
        coverage, abort, result, memory = merged(theory, reference)
        self.assertTrue(z3.is_true(z3.simplify(coverage)))
        self.assertTrue(z3.is_false(z3.simplify(abort)))
        self.assertEqual(z3.simplify(result).as_long(), 2 << 32)
        self.assert_unsat(theory, memory != theory.memory)

    def test_original_single_loan_reference_path_remains_selected_by_default(self):
        document = program(params=[parameter("window", "mutbuf")])
        checked = verify_program(document)
        fn, blocks = _profile(checked, foreign_buffer_exports=(("window_fragment", MAX_EXTENT),),
                              profile_version=3)
        theory = _Theory(z3, 60000)
        self.assertIsNone(theory.arguments(fn))
        self.assertIsNone(theory._window_core_reference)
        coverage, abort, result, memory = theory.merge(theory.reference(fn, blocks, MAX_EXTENT))
        pointer, length, _permission = theory.loan
        admitted = z3.And(z3.ULE(length, MAX_EXTENT),
                          z3.Or(length == 0, z3.And(pointer != 0,
                                                   z3.UGE(pointer + length, pointer))))
        self.assert_unsat(theory, z3.Not(coverage))
        self.assert_unsat(theory, abort)
        self.assert_unsat(theory, admitted, result != 64)
        self.assert_unsat(theory, memory != theory.memory)

    def test_general_Core_reverification_and_detached_body_binding_are_preserved(self):
        original = program()
        theory, regions, reference = bound(original, BASE)
        original["functions"][0]["blocks"][0]["ops"][0]["attrs"]["value"] = 63
        fn, blocks = reference.body()
        self.assertEqual(fn["blocks"][0]["ops"][0]["attrs"]["value"], 64)
        private_fn, private_blocks = reference.bind_reference(theory, fn, blocks, regions.extent)
        self.assertIsNot(private_fn, fn)
        self.assertIsNot(private_blocks, blocks)
        self.assertIsNot(private_blocks["entry"], blocks["entry"])
        fn["blocks"][0]["ops"][0]["attrs"]["value"] = 62
        self.assertEqual(private_fn["blocks"][0]["ops"][0]["attrs"]["value"], 64)
        fn, blocks = reference.body()
        coverage, abort, result, _memory = theory.merge(
            theory.reference(fn, blocks, regions.extent, window_reference=reference))
        self.assertTrue(z3.is_true(z3.simplify(coverage)))
        self.assertTrue(z3.is_false(z3.simplify(abort)))
        self.assertEqual(z3.simplify(result).as_long(), 64)
        illegal = program([
            constant("zero", 0, "usize"), constant("byte", 1, "u8"),
            operation("buffer.store", ["plan", "zero", "byte"]),
            constant("status", 64),
        ])
        forged = VerifiedProgram(json.dumps(illegal, sort_keys=True, separators=(",", ":")).encode())
        with self.assertRaises(HIAProgramRejected):
            bound(forged, BASE)


if __name__ == "__main__":
    unittest.main()
