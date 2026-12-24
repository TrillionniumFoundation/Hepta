"""Core-formula and literal-byte bridge tests; no artifact/owner is certified."""
import unittest

import z3

from hepta.hia_program import verify_program
from hepta.hia_safe_core import ARTIFACT_OBLIGATIONS, SafeCoreRejected, _profile
from hepta.hia_safe_core_dual_source import DualTheory, dual_profile
from hepta.hia_safe_core_dual_x64 import DualExecutor, dual_obligations


def param(name, typ):
    return {"name": name, "type": typ}


def operation(name, args=(), out=(), **attrs):
    return {"op": name, "args": list(args),
            "out": [param(*item) for item in out], "attrs": attrs}


def constant(name, typ, value):
    return operation("const", out=[(name, typ)], value=value)


def document(ops, *, name="copy_word", params=None):
    params = [param("input", "readbuf"), param("output", "mutbuf")] if params is None else params
    function = {"name": name, "params": params, "returns": ["u32"],
                "effects": ["read", "write", "trap"], "entry": "entry",
                "blocks": [{"id": "entry", "params": params, "ops": ops,
                            "term": {"op": "ret", "values": ["answer"]}}]}
    return {"schema": "hepta.hia.program.v9", "module": "dual_formula_fixture",
            "functions": [function]}


def copy_document():
    return document([
        constant("zero", "usize", 0),
        operation("buffer.load.u64.le", ["input", "zero"], [("value", "u64")]),
        operation("buffer.store.u64.le", ["output", "zero", "value"]),
        constant("answer", "u32", 7),
    ])


class DualSourceBridgeTests(unittest.TestCase):
    def setUp(self):
        self.assertEqual(z3.get_version_string(), "4.15.4")

    def setup_model(self, core=None):
        checked = verify_program(copy_document() if core is None else core)
        name = checked.as_dict()["functions"][0]["name"]
        fn, blocks = dual_profile(checked, foreign_buffer_exports=((name, 88),))
        theory = DualTheory(z3, 15000)
        theory.arguments(fn, extent=88)
        return theory, fn, blocks

    def query(self, theory, expected, *conditions):
        solver = z3.Solver(ctx=theory.ctx)
        solver.set(timeout=2000)
        solver.add(*conditions)
        actual = str(solver.check())
        self.assertEqual(actual, expected, "unknown is not a pass: " + solver.reason_unknown())
        return solver

    def fixed_arguments(self, theory, values=(4096, 8, 8192, 8)):
        return [word == theory.bv(value) for word, value in zip(theory.words, values)]

    def expected_copy(self, theory):
        memory = theory.memory
        for index in range(8):
            memory = z3.Store(memory, theory.words[2] + theory.bv(index),
                              z3.Select(theory.memory, theory.words[0] + theory.bv(index)))
        return memory

    def machine(self, theory, hex_bytes):
        return DualExecutor(theory, {"text": bytes.fromhex(hex_bytes), "entry": 0, "calls": {}})

    def test_explicit_profile_admits_two_loans_and_old_profiles_stay_closed(self):
        checked = verify_program(copy_document())
        dual_profile(checked, foreign_buffer_exports=(("copy_word", 88),))
        for version in (1, 2, 3):
            with self.subTest(version=version), self.assertRaises(SafeCoreRejected):
                _profile(checked, foreign_buffer_exports=(("copy_word", 88),), profile_version=version)
        for exports in ((), [("copy_word", 88)], (("copy_word", True),),
                        (("copy_word", 87),), (("other", 88),), (("copy_word", 89),)):
            with self.subTest(exports=exports), self.assertRaises(SafeCoreRejected):
                dual_profile(checked, foreign_buffer_exports=exports)
        reversed_params = [param("output", "mutbuf"), param("input", "readbuf")]
        wrong_order = document([constant("answer", "u32", 0)], params=reversed_params)
        with self.assertRaises(SafeCoreRejected):
            dual_profile(verify_program(wrong_order), foreign_buffer_exports=(("copy_word", 88),))

    def test_new_checked_operations_require_64_bit_unsigned_results(self):
        for name in ("int.mul.checked", "int.shr.checked"):
            core = document([constant("a", "u32", 1), constant("b", "u32", 1),
                             operation(name, ["a", "b"], [("answer", "u32")])])
            with self.subTest(operation=name), self.assertRaises(SafeCoreRejected):
                dual_profile(verify_program(core), foreign_buffer_exports=(("copy_word", 88),))

    def test_source_copy_preserves_the_whole_remaining_array(self):
        theory, fn, blocks = self.setup_model()
        covered, aborted, value, memory = theory.merge(theory.reference(fn, blocks))
        self.query(theory, "unsat", *self.fixed_arguments(theory),
                   z3.Or(z3.Not(covered), aborted, value != theory.bv(7),
                         memory != self.expected_copy(theory)))
        self.query(theory, "unsat", z3.Not(covered))

    def test_alias_rejection_is_a_return_without_array_changes(self):
        theory, fn, blocks = self.setup_model()
        covered, aborted, value, memory = theory.merge(theory.reference(fn, blocks))
        self.query(theory, "unsat", *self.fixed_arguments(theory, (4096, 8, 4096, 8)),
                   z3.Or(z3.Not(covered), aborted, value != theory.bv(4 << 32),
                         memory != theory.memory))
        machine = self.machine(theory, "b800000000c3")
        self.query(theory, "sat", *machine.caller_assumptions(),
                   *self.fixed_arguments(theory, (4096, 8, 4096, 8)))

    def test_abort_retains_preceding_output_store_exactly(self):
        literal = 0x0102030405060708
        core = document([
            constant("zero", "usize", 0), constant("past", "usize", 8),
            constant("written", "u64", literal),
            operation("buffer.store.u64.le", ["output", "zero", "written"]),
            operation("buffer.load.u64.le", ["input", "past"], [("unread", "u64")]),
            constant("answer", "u32", 7),
        ])
        theory, fn, blocks = self.setup_model(core)
        covered, aborted, _, memory = theory.merge(theory.reference(fn, blocks))
        expected = theory.memory
        for index in range(8):
            expected = z3.Store(expected, theory.words[2] + theory.bv(index),
                                z3.BitVecVal((literal >> (index * 8)) & 255, 8, ctx=theory.ctx))
        self.query(theory, "unsat", *self.fixed_arguments(theory),
                   z3.Or(z3.Not(covered), z3.Not(aborted), memory != expected))
        self.query(theory, "sat", *self.fixed_arguments(theory), aborted, memory != theory.memory)

    def test_checked_multiply_and_shift_abort_before_later_stores(self):
        cases = [("int.mul.checked", (1 << 64) - 1, 2),
                 ("int.shr.checked", 1, 64)]
        for name, left, right in cases:
            core = document([
                constant("zero", "usize", 0), constant("a", "u64", left),
                constant("b", "u64", right),
                operation(name, ["a", "b"], [("result", "u64")]),
                operation("buffer.store.u64.le", ["output", "zero", "result"]),
                constant("answer", "u32", 7),
            ])
            with self.subTest(operation=name):
                theory, fn, blocks = self.setup_model(core)
                covered, aborted, _, memory = theory.merge(theory.reference(fn, blocks))
                self.query(theory, "unsat", *self.fixed_arguments(theory),
                           z3.Or(z3.Not(covered), z3.Not(aborted), memory != theory.memory))

    def test_u16_cast_uses_the_v2_width_table(self):
        core = document([constant("wide", "u64", 0x12345),
                         operation("int.cast", ["wide"], [("narrow", "u16")], mode="wrap"),
                         operation("int.cast", ["narrow"], [("answer", "u32")], mode="wrap")])
        theory, fn, blocks = self.setup_model(core)
        covered, aborted, value, _ = theory.merge(theory.reference(fn, blocks))
        self.query(theory, "unsat", *self.fixed_arguments(theory),
                   z3.Or(z3.Not(covered), aborted, value != theory.bv(0x2345)))

    def test_literal_copy_bridge_has_all_five_obligations_on_admitted_fixture_domain(self):
        theory, fn, blocks = self.setup_model()
        # mov rax,[rdi]; mov [rdx],rax; mov eax,7; ret.
        # This synthetic body has no wrapper, ELF binding or proof receipt.
        machine = self.machine(theory, "488b870000000048898200000000b807000000c3")
        obligations = dual_obligations(theory, machine, theory.reference(fn, blocks), machine.run())
        self.assertEqual(tuple((name, expected) for name, _, expected in obligations),
                         ARTIFACT_OBLIGATIONS)
        for name, violation, expected in obligations:
            with self.subTest(obligation=name):
                self.query(theory, expected, *machine.caller_assumptions(),
                           *self.fixed_arguments(theory), violation)

    def test_denied_store_is_a_machine_violation_not_a_safe_noop(self):
        theory, fn, blocks = self.setup_model()
        # mov eax,1; mov [rdi],rax; ret. The input is read-only.
        machine = self.machine(theory, "b80100000048898700000000c3")
        observed = machine.run()
        obligations = dual_obligations(theory, machine, theory.reference(fn, blocks), observed)
        self.query(theory, "sat", *machine.caller_assumptions(),
                   *self.fixed_arguments(theory), obligations[1][1])
        self.query(theory, "sat", *machine.caller_assumptions(),
                   *self.fixed_arguments(theory), obligations[3][1])

    def test_adjacent_ranges_cannot_jointly_satisfy_one_word_load(self):
        theory, _, _ = self.setup_model()
        machine = self.machine(theory, "488b8700000000c3")
        covered, _, _, _ = theory.merge(machine.run(), allow_empty=True)
        domains = [*machine.caller_assumptions(),
                   *self.fixed_arguments(theory, (4096, 4, 4100, 4))]
        self.query(theory, "sat", *domains, z3.Or(*machine.faults))
        self.query(theory, "unsat", *domains, covered)

    def test_pre_guard_alias_read_is_detected(self):
        theory, _, _ = self.setup_model()
        machine = self.machine(theory, "488b8700000000c3")
        machine.run()
        self.query(theory, "sat", *machine.caller_assumptions(),
                   *self.fixed_arguments(theory, (4096, 8, 4096, 8)),
                   z3.Or(*machine.faults))

    def test_mov8_stores_only_low_byte_of_the_old_full_register(self):
        theory, _, _ = self.setup_model()
        # mov rax,[rdi]; mov byte [rdx],al; ret.
        machine = self.machine(theory, "488b870000000040888200000000c3")
        covered, aborted, _, memory = theory.merge(machine.run(), allow_empty=True)
        expected = z3.Store(theory.memory, theory.words[2],
                            z3.Select(theory.memory, theory.words[0]))
        self.query(theory, "unsat", *machine.caller_assumptions(),
                   *self.fixed_arguments(theory),
                   z3.Or(z3.Not(covered), aborted, *machine.faults,
                         *machine.abi_faults, memory != expected))


if __name__ == "__main__":
    unittest.main()
