"""Behavioral controls for sharing complete generated return tails."""
from copy import deepcopy
from pathlib import Path
import unittest
from unittest.mock import patch

from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_program import execute_program, HIAProgramRejected
from hepta.hia_program_runtime import HIAProgramTrap, HIAProgramBudgetExceeded, _Machine, _Owner, _View
from tools import hia_authoring_return_tails as sharing

PARALLEL = """hia-asm.v1 hepta.hia.program.v8 parallel_tails
fn f0(which:bool) -> (u64,u64) effects() entry(start)
block start(which:bool)
  one:u64 = const() {"value":1}
  two:u64 = const() {"value":2}
  branch which left(two,one) right(one,two)
block left(a:u64,b:u64)
  ret(a,b)
block right(c:u64,d:u64)
  ret(c,d)
end
"""


class AuthoringReturnTailTests(unittest.TestCase):
    def test_parallel_edge_values_input_immutability_and_fixed_point(self):
        original = assemble_program(PARALLEL).as_dict()
        saved = deepcopy(original)
        candidate = sharing.share_authoring_return_tails(original)
        self.assertEqual(original, saved)
        self.assertEqual(len(candidate["functions"][0]["blocks"]), 2)
        self.assertEqual(candidate, sharing.share_authoring_return_tails(candidate))
        for which, expected in ((True, [2, 1]), (False, [1, 2])):
            observations = [execute_program(doc, "f0", [which]) for doc in (original, candidate)]
            self.assertEqual([row["values"] for row in observations], [expected, expected])
            self.assertEqual(observations[0]["steps"], observations[1]["steps"])
            self.assertEqual(observations[0]["resources"], observations[1]["resources"])

    def test_ordered_memory_effects_and_first_trap_survive_both_edges(self):
        source = """hia-asm.v1 hepta.hia.program.v8 effect_tails
fn f0(which:bool,o:mutbuf) -> (u64) effects(read,write,trap) entry(start)
block start(which:bool,o:mutbuf)
  branch which left(o) right(o)
block left(a:mutbuf)
  p:usize = const() {"value":0}
  v:u8 = const() {"value":7}
  _ = buffer.store(a,p,v)
  z:u64 = const() {"value":0}
  ignored:u64 = int.div.checked(z,z)
  answer:u64 = const() {"value":42}
  ret(answer)
block right(b:mutbuf)
  q:usize = const() {"value":0}
  w:u8 = const() {"value":7}
  _ = buffer.store(b,q,w)
  zero:u64 = const() {"value":0}
  ignored_again:u64 = int.div.checked(zero,zero)
  value:u64 = const() {"value":42}
  ret(value)
end
"""
        original = assemble_program(source).as_dict()
        candidate = sharing.share_authoring_return_tails(original)
        self.assertEqual(len(candidate["functions"][0]["blocks"]), 2)
        for doc in (original, candidate):
            checked = assemble_program(render_assembly(doc))
            for which in (False, True):
                for capacity, error, expected in ((0, "bounds", b""), (1, "division_by_zero", b"\x07")):
                    with self.subTest(which=which, capacity=capacity):
                        owner = _Owner(-1, bytearray(b"\xa5" * capacity))
                        machine = _Machine(checked, 10000, 1 << 20, None, 128)
                        with self.assertRaises(HIAProgramTrap) as trapped:
                            machine.invoke(checked.as_dict()["functions"][0], [which, _View(owner, True)])
                        self.assertEqual(trapped.exception.code, error)
                        self.assertEqual(bytes(owner.data), expected)

    def test_return_positions_and_operation_attributes_remain_distinct(self):
        original = assemble_program(PARALLEL.replace("ret(c,d)", "ret(d,c)")).as_dict()
        self.assertEqual(sharing.share_authoring_return_tails(original), original)
        for constants in ((7, 8), (7, 7)):
            source = """hia-asm.v1 hepta.hia.program.v8 distinct_tails
fn f0(which:bool) -> (u64) effects() entry(start)
block start(which:bool)
  branch which left() right()
block left()
  a:u64 = const() {"value":LEFT}
  ret(a)
block right()
  b:u64 = const() {"value":RIGHT}
  ret(b)
end
""".replace("LEFT", str(constants[0])).replace("RIGHT", str(constants[1]))
            original = assemble_program(source).as_dict()
            candidate = sharing.share_authoring_return_tails(original)
            self.assertEqual(len(candidate["functions"][0]["blocks"]), 2 if constants[0] == constants[1] else 3)
            for which, expected in ((True, constants[0]), (False, constants[1])):
                self.assertEqual(execute_program(candidate, "f0", [which])["values"], [expected])

    def test_call_targets_and_function_interfaces_are_not_alpha_renamed(self):
        source = """hia-asm.v1 hepta.hia.program.v8 call_tails
fn f0(which:bool) -> (u64) effects() entry(start)
block start(which:bool)
  branch which left() right()
block left()
  first:u64 = call() {"function":"first"}
  ret(first)
block right()
  second:u64 = call() {"function":"second"}
  ret(second)
end
fn first() -> (u64) effects() entry(start)
block start()
  value:u64 = const() {"value":17}
  ret(value)
end
fn second() -> (u64) effects() entry(start)
block start()
  value:u64 = const() {"value":73}
  ret(value)
end
"""
        original = assemble_program(source).as_dict()
        candidate = sharing.share_authoring_return_tails(original)
        self.assertEqual(candidate, original)
        for which, expected in ((True, 17), (False, 73)):
            self.assertEqual(execute_program(candidate, "f0", [which])["values"], [expected])

    def test_nonreturn_cycles_and_entry_keep_original_budget_behavior(self):
        source = """hia-asm.v1 hepta.hia.program.v8 cycle
fn f0() -> (u64) effects() entry(start)
block start()
  jump left()
block left()
  jump right()
block right()
  jump left()
end
"""
        original = assemble_program(source).as_dict()
        candidate = sharing.share_authoring_return_tails(original)
        self.assertEqual(candidate, original)
        for doc in (original, candidate):
            with self.assertRaises(HIAProgramBudgetExceeded) as trapped:
                execute_program(doc, "f0", [], max_steps=25)
            self.assertEqual(trapped.exception.code, "steps")

    def test_original_borrow_and_owner_cases_keep_results_bytes_and_lifetimes(self):
        from tools.hia_selfhost_loans import loan_cases, reference_source
        for row in loan_cases():
            with self.subTest(case=row["id"]):
                original = assemble_program(row["source"]).as_dict()
                candidate = sharing.share_authoring_return_tails(original)
                results = []
                for doc in (original, candidate):
                    wrapper = reference_source({**row, "source": render_assembly(doc)})
                    results.append(execute_program(assemble_program(wrapper), "reference_entry", []))
                expected = [row["expected_result"], *bytes.fromhex(row["expected_hex"])]
                self.assertEqual([r["values"] for r in results], [expected, expected])
                self.assertEqual(results[0]["resources"], results[1]["resources"])
                self.assertEqual(results[0]["steps"], results[1]["steps"])
                self.assertEqual(results[1]["resources"]["live_owners"], 0)
                self.assertEqual(results[1]["resources"]["live_local_loans"], 0)

    def test_invalid_original_is_refused_before_tail_inspection(self):
        original = assemble_program(PARALLEL).as_dict()
        original["functions"][0]["blocks"][0]["ops"][0]["attrs"]["value"] = -1
        with patch.object(sharing, "_return_signature", side_effect=AssertionError("invalid input inspected")):
            with self.assertRaises(HIAProgramRejected):
                sharing.share_authoring_return_tails(original)


class CoreLoanAuthoringSourceTests(unittest.TestCase):
    def test_complete_object_source_kernel_and_original_limits(self):
        from tests.test_hia_core_loan_module_object_native import CoreLoanModuleObjectTests
        case = CoreLoanModuleObjectTests("test_generated_source_keeps_original_safety_kernel_and_limits")
        case.source_raw = (Path(__file__).resolve().parents[1] / "examples/hia_bootstrap/core_loan_module_object.hepta").read_bytes()
        case.test_generated_source_keeps_original_safety_kernel_and_limits()

    def test_complete_linker_source_and_original_limits(self):
        from tests.test_hia_core_loan_module_linker_native import CoreLoanModuleLinkerTests
        case = CoreLoanModuleLinkerTests("test_generated_source_preserves_compiler_and_original_linker")
        case.source_raw = (Path(__file__).resolve().parents[1] / "examples/hia_bootstrap/core_loan_module_linker.hepta").read_bytes()
        case.test_generated_source_preserves_compiler_and_original_linker()


if __name__ == "__main__":
    unittest.main()
