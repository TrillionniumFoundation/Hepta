"""Actual v8 loan and v9 word semantics on the scalar-rewrite proof path."""
from copy import deepcopy
import ctypes
from hashlib import sha256
import os
from pathlib import Path
import resource
import shutil
import signal
import tempfile
import unittest
from unittest.mock import patch

from hepta import hia_optimization_models as models
from hepta.hia_optimization import (
    DEFAULT_POLICY, PURE, OptimizationRejected, build_optimized_native,
    fold_constants, verify_optimization,
)
from hepta.hia_program import WIDTHS, verify_program
from hepta.hia_program_runtime import HIAProgramTrap, execute_program
from tests.test_hia_optimization import constant_program
from tests.test_hia_program import b, c, f, i, ret
from tests.test_hia_returned_loan_interfaces import choose_loan
from tests.test_hia_returned_loans import loan_program, multiple_shared, swapped_mutable
from tools.hia_word_memory_cases import acyclic_program, owned_program, expected

try:
    import z3
except ImportError:
    z3 = None

CLANG = os.environ.get("CLANG", "clang")


def equivalent_literal(source):
    """Create a real scalar rewrite while retaining all barrier names/args."""
    result = deepcopy(source)
    for fn in result["functions"]:
        for block in fn["blocks"]:
            for index, op in enumerate(block["ops"]):
                if op["op"] == "const" and op["out"][0]["type"] in WIDTHS:
                    name, typ = op["out"][0]["name"], op["out"][0]["type"]
                    left, right = "opt_literal_left", "opt_literal_right"
                    block["ops"][index:index + 1] = [
                        c(left, typ, op["attrs"]["value"]), c(right, typ, 0),
                        i("int.add.wrap", [left, right], [(name, typ)])]
                    return result
    raise AssertionError("fixture has no integer literal")


def coupled_word_loan():
    params = [("input", "mutbuf"), ("offset", "usize"), ("word", "u64"), ("delta", "u64")]
    helper = f("write_and_borrow", params, ["mutbuf", "u64"], ["read", "write", "trap"], [
        b("entry", params, [
            c("zero", "u64", 0),
            i("int.add.checked", ["word", "delta"], [("changed", "u64")]),
            i("int.add.wrap", ["changed", "zero"], [("stored", "u64")]),
            i("buffer.store.u64.be", ["input", "offset", "stored"]),
            i("borrow.mut", ["input"], [("child", "mutbuf")]),
            i("buffer.load.u64.le", ["child", "offset"], [("seen", "u64")]),
        ], ret("child", "seen"))])
    helper["return_loans"] = ["input", None]
    args = params[1:]
    caller = f("entrypoint", args, ["u64"], ["alloc", "read", "write", "trap"], [
        b("entry", args, [
            c("size", "usize", 17),
            i("buffer.new", ["size"], [("owner", "buffer")]),
            i("borrow.mut", ["owner"], [("view", "mutbuf")]),
            i("call", ["view", "offset", "word", "delta"], [("returned", "mutbuf"), ("reported", "u64")], function="write_and_borrow"),
            i("buffer.load.u64.le", ["returned", "offset"], [("answer", "u64")]),
            i("loan.end", ["returned"]),
            i("loan.end", ["view"]),
            i("owner.drop", ["owner"]),
        ], ret("answer"))])
    return {"schema": "hepta.hia.program.v9", "module": "word_loan_review",
            "exports": ["entrypoint"], "functions": [helper, caller]}


def observe(program, args, **kwargs):
    try:
        result = execute_program(program, "entrypoint", args, **kwargs)
        return "returned", result["result"], result["resources"]
    except HIAProgramTrap as exc:
        return "trapped", exc.code, exc.report["resources"]


class OptimizationResourceSourceTests(unittest.TestCase):
    def test_v8_formal_origins_and_v9_barriers_have_explicit_models(self):
        source = choose_loan()
        model = models.resource_model(verify_program(source).as_dict(), PURE)
        self.assertEqual(model["returned_loan_contracts"][1]["return_loans"], ["left"])
        model = models.resource_model(verify_program(owned_program()).as_dict(), PURE)
        self.assertEqual(set(model["word_operations"]), models.WORD_OPS)
        self.assertFalse(model["resource_rewrites_supported"])
        self.assertFalse(model["implementation_refinement_proved"])

    def test_registry_growth_cannot_silently_inherit_a_barrier_model(self):
        table = dict(models.BARRIER_RULES)
        table.pop("buffer.store.u64.le")
        with patch.object(models, "BARRIER_RULES", table):
            report = verify_optimization(acyclic_program(), acyclic_program())
        self.assertEqual(report["status"], "unknown")
        self.assertIn("no qualified resource relation", report["reason"])


@unittest.skipUnless(z3 is not None, "pinned Z3 required")
class V89OptimizationTests(unittest.TestCase):
    def test_scalar_rewrites_in_both_new_schemas_are_proved(self):
        for version in (8, 9):
            source = constant_program()
            source["schema"] = f"hepta.hia.program.v{version}"
            candidate, proposal = fold_constants(source)
            report = verify_optimization(source, candidate)
            self.assertGreater(proposal["replacements"], 0)
            self.assertEqual(report["status"], "verified", report)
            self.assertFalse(report["claims"]["backend_refinement_proved"])
            self.assertNotEqual(report["base_sha256"], report["candidate_sha256"])

    def test_returned_loans_cfg_recursion_and_aliases_keep_actual_resources(self):
        sources = [loan_program(mode, kind) for mode in ("read", "mut")
                   for kind in ("forward", "child", "cfg", "recursive")]
        sources += [multiple_shared(kind) for kind in ("forward", "children", "mixed")]
        sources += [swapped_mutable()]
        for source in sources:
            candidate = equivalent_literal(source)
            report = verify_optimization(source, candidate)
            self.assertEqual(report["status"], "verified", report)
            self.assertTrue(report["claims"]["returned_loan_contracts_preserved"])
            function = source["exports"][0]
            args = [3, 253] if function.startswith("entry_") else [213] if function == "shared" else []
            before, after = [execute_program(p, function, args) for p in (source, candidate)]
            self.assertEqual(before["result"], after["result"])
            self.assertEqual(before["resources"], after["resources"])
            self.assertEqual(after["resources"]["live_local_loans"], 0)

    def test_changed_return_origin_is_never_scalar_equivalence(self):
        source = choose_loan()
        candidate = deepcopy(source)
        helper = candidate["functions"][1]
        helper["return_loans"] = ["right"]
        helper["blocks"][0]["term"]["values"] = ["right"]
        self.assertNotEqual(execute_program(source, "entrypoint", [])["result"],
                            execute_program(candidate, "entrypoint", [])["result"])
        self.assertEqual(verify_optimization(source, candidate)["status"], "unknown")
        helper["blocks"][0]["term"]["values"] = ["left"]
        self.assertEqual(verify_optimization(source, candidate)["status"], "rejected")

    def test_all_word_operations_have_replayed_universal_relations(self):
        source = owned_program()
        report = verify_optimization(source, equivalent_literal(source))
        self.assertEqual(report["status"], "verified", report)
        self.assertEqual(len(report["model_obligations"]), 7)
        self.assertTrue(all(o["result"] == "unsat" for o in report["model_obligations"]))
        self.assertTrue(report["claims"]["word_memory_model_relations_checked"])
        for order in ("le", "be"):
            for mode in ("load", "store"):
                args = [17, 1, 0xFEDCBA9876543210, 8]
                actual = execute_program(equivalent_literal(source), mode + "_" + order, args)
                self.assertEqual(actual["result"], expected(mode, order, *args))

    def test_changed_word_scalar_operands_are_rejected(self):
        source = acyclic_program()
        for literal, value in (("offset", 2), ("value", 0)):
            candidate = deepcopy(source)
            operation = next(op for op in candidate["functions"][0]["blocks"][0]["ops"]
                             if op["out"] and op["out"][0]["name"] == literal)
            operation["attrs"]["value"] = value
            report = verify_optimization(source, candidate)
            self.assertEqual(report["status"], "rejected", report)

    def test_word_order_changes_remain_outside_scalar_rewrite_profile(self):
        source = acyclic_program()
        candidate = deepcopy(source)
        candidate["functions"][0]["blocks"][0]["ops"][5]["op"] = "buffer.store.u64.be"
        self.assertEqual(verify_optimization(source, candidate)["status"], "unknown")

    def test_model_obligations_share_budget_and_unknown_never_builds(self):
        source = owned_program()
        policy = {**DEFAULT_POLICY, "max_obligations": 3}
        report = verify_optimization(source, source, policy)
        self.assertEqual(report["status"], "unknown")
        self.assertEqual(len(report["model_obligations"]), 3)
        with tempfile.TemporaryDirectory() as directory:
            with patch("hepta.hia_program_llvm.build_program_native", side_effect=AssertionError("build")):
                with self.assertRaises(OptimizationRejected):
                    build_optimized_native(source, source, Path(directory) / "never.so", policy=policy)
        with patch.object(z3.Solver, "check", return_value=z3.unknown), \
                patch.object(z3.Solver, "reason_unknown", return_value="incomplete"):
            report = verify_optimization(source, source)
        self.assertEqual(report["status"], "unknown")
        self.assertNotIn("core_scalar_effect_equivalence_checked", report["claims"])

    def test_word_model_matches_independent_vm_on_bounds_endian_and_atomic_failure(self):
        from hepta.hia_program_runtime import _Machine, _Owner, _View
        from tools.hia_word_memory_cases import instruction
        checked = verify_program(owned_program())
        for size in (0, 7, 8, 9, 17):
            data = bytearray((index * 17 + 91) & 255 for index in range(size))
            heap = z3.K(z3.BitVecSort(64), z3.BitVecVal(0, 8))
            for index, value in enumerate(data):
                heap = z3.Store(heap, index, z3.BitVecVal(value, 8))
            for offset in {0, 1, max(0, size - 8), size, (1 << 32) + 1, (1 << 64) - 1}:
                for opcode in models.WORD_OPS:
                    value = 0xFEDCBA9876543210
                    is_load = ".load." in opcode
                    owner = _Owner(1, bytearray(data))
                    machine = _Machine(checked, 100, 100, None, 10)
                    env = {"view": _View(owner, not is_load), "offset": offset, "value": value}
                    op = instruction(opcode, ["view", "offset"] if is_load else ["view", "offset", "value"],
                                     [("result", "u64")] if is_load else [])
                    actual_trap = False
                    try:
                        machine.operation(op, env, 0)
                    except HIAProgramTrap as exc:
                        actual_trap = True
                        self.assertEqual(exc.code, "bounds")
                    trapped, result, updated = models.word_model(
                        z3, heap, z3.BitVecVal(offset, 64), z3.BitVecVal(size, 64),
                        z3.BitVecVal(value, 64), opcode)
                    self.assertEqual(z3.is_true(z3.simplify(trapped)), actual_trap)
                    if is_load and not actual_trap:
                        self.assertEqual(z3.simplify(result).as_long(), env["result"])
                    for index, actual in enumerate(owner.data):
                        self.assertEqual(z3.simplify(z3.Select(updated, index)).as_long(), actual)


    def test_combined_real_word_returned_mutable_loan_equivalence(self):
        source = coupled_word_loan()
        candidate = deepcopy(source)
        candidate["functions"][0]["blocks"][0]["ops"][2]["op"] = "bit.or"
        report = verify_optimization(source, candidate)
        self.assertEqual(report["status"], "verified", report)
        self.assertEqual(report["profile"], "hia.optimization.scalar-resource-relations.v8-v9.v1")
        self.assertTrue(report["claims"]["returned_loan_contracts_preserved"])
        self.assertTrue(report["claims"]["word_memory_model_relations_checked"])
        self.assertFalse(report["claims"]["backend_refinement_proved"])
        self.assertFalse(report["claims"]["native_execution_qualified"])
        for offset in (0, 1, 9, 10, (1 << 64) - 1):
            for word, delta in ((0, 0), (0xFEDCBA9876543210, 0), ((1 << 64) - 1, 0), ((1 << 64) - 1, 1)):
                self.assertEqual(observe(source, [offset, word, delta]), observe(candidate, [offset, word, delta]))
        self.assertEqual(observe(source, [1, 3, 1], allocation_fail_at=1),
                         observe(candidate, [1, 3, 1], allocation_fail_at=1))


    def test_checked_to_wrap_in_returned_loan_callee_is_rejected(self):
        source = coupled_word_loan()
        candidate = deepcopy(source)
        candidate["functions"][0]["blocks"][0]["ops"][1]["op"] = "int.add.wrap"
        self.assertNotEqual(observe(source, [0, (1 << 64) - 1, 1])[:2],
                            observe(candidate, [0, (1 << 64) - 1, 1])[:2])
        report = verify_optimization(source, candidate)
        self.assertEqual(report["status"], "rejected", report)
        self.assertIn("counterexample", report["obligations"][-1])


    def test_callee_memory_change_is_rejected_even_when_call_is_unchanged(self):
        source = coupled_word_loan()
        candidate = deepcopy(source)
        candidate["functions"][0]["blocks"][0]["ops"][2]["op"] = "int.sub.wrap"
        candidate["functions"][0]["blocks"][0]["ops"][0]["attrs"]["value"] = 1
        self.assertNotEqual(observe(source, [1, 15, 0])[:2], observe(candidate, [1, 15, 0])[:2])
        self.assertEqual(verify_optimization(source, candidate)["status"], "rejected")


    def test_first_trap_in_resource_callee_is_preserved(self):
        source = coupled_word_loan()
        ops = source["functions"][0]["blocks"][0]["ops"]
        ops.insert(2, i("int.div.checked", ["word", "zero"], [("unused_division", "u64")]))
        candidate = deepcopy(source)
        ops = candidate["functions"][0]["blocks"][0]["ops"]
        ops[1], ops[2] = ops[2], ops[1]
        self.assertEqual(observe(source, [0, (1 << 64) - 1, 1])[1], "overflow")
        self.assertEqual(observe(candidate, [0, (1 << 64) - 1, 1])[1], "division_by_zero")
        self.assertEqual(verify_optimization(source, candidate)["status"], "rejected")


    def test_alias_and_parent_lifetime_are_not_hidden_by_barriers(self):
        source = swapped_mutable()
        source["schema"] = "hepta.hia.program.v9"
        candidate = deepcopy(source)
        call = next(op for op in candidate["functions"][1]["blocks"][0]["ops"] if op["op"] == "call")
        call["args"] = ["left", "left"]
        self.assertEqual(verify_optimization(source, candidate)["status"], "rejected")
        source = coupled_word_loan()
        candidate = deepcopy(source)
        ops = candidate["functions"][1]["blocks"][0]["ops"]
        ops[5], ops[6] = ops[6], ops[5]
        self.assertEqual(verify_optimization(source, candidate)["status"], "rejected")



@unittest.skipUnless(z3 is not None and shutil.which(CLANG), "pinned Z3 and Clang 20+ required")
class V89OptimizationNativeTests(unittest.TestCase):
    def test_combined_word_returned_loan_and_checked_callee_bytes_execute(self):
        source = coupled_word_loan()
        candidate = deepcopy(source)
        candidate["functions"][0]["blocks"][0]["ops"][2]["op"] = "bit.or"
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "combined.so"
            report = build_optimized_native(source, candidate, output, clang=CLANG)
            self.assertEqual(sha256(output.read_bytes()).hexdigest(), report["native"]["artifact_sha256"])
            self.assertFalse(report["claims"]["backend_refinement_proved"])
            function = ctypes.CDLL(str(output)).entrypoint
            function.argtypes, function.restype = [ctypes.c_uint64] * 3, ctypes.c_uint64
            for offset in (0, 1, 9):
                for word, delta in ((0, 0), (0xFEDCBA9876543210, 0),
                                    ((1 << 64) - 1, 0), (100, 27)):
                    result = int.from_bytes((word + delta).to_bytes(8, "big"), "little")
                    self.assertEqual(function(offset, word, delta), result)
            for arguments in ((10, 1, 0), ((1 << 64) - 1, 1, 0), (0, (1 << 64) - 1, 1)):
                child = os.fork()
                if child == 0:
                    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
                    function(*arguments)
                    os._exit(42)
                _, status = os.waitpid(child, 0)
                self.assertTrue(os.WIFSIGNALED(status), (arguments, status))
                self.assertEqual(os.WTERMSIG(status), signal.SIGABRT)

    def test_real_returned_loan_and_word_candidate_bytes_execute(self):
        for source in (loan_program("mut", "recursive"), owned_program()):
            candidate = equivalent_literal(source)
            with tempfile.TemporaryDirectory() as directory:
                output = Path(directory) / "candidate.so"
                report = build_optimized_native(source, candidate, output, clang=CLANG)
                self.assertEqual(report["native"]["profile"], models.expected_new_native_profile(
                    source["schema"], DEFAULT_POLICY["target"]))
                library = ctypes.CDLL(str(output))
                if source["schema"].endswith("v8"):
                    function = getattr(library, source["exports"][0])
                    function.argtypes, function.restype = [ctypes.c_uint64, ctypes.c_uint8], ctypes.c_uint8
                    for value in (0, 1, 250, 255):
                        self.assertEqual(function(3, value), (value + 5) & 255)
                else:
                    for mode in ("load", "store"):
                        for order in ("le", "be"):
                            function = getattr(library, mode + "_" + order)
                            function.argtypes, function.restype = [ctypes.c_uint64] * 4, ctypes.c_uint64
                            for offset in (0, 1, 9):
                                for value in (0, 0xFEDCBA9876543210, (1 << 64) - 1):
                                    args = [17, offset, value, offset + 7]
                                    self.assertEqual(function(*args), expected(mode, order, *args))

    def test_real_word_out_of_range_native_calls_abort(self):
        source = owned_program()
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "candidate.so"
            build_optimized_native(source, equivalent_literal(source), output, clang=CLANG)
            library = ctypes.CDLL(str(output))
            for name in ("load_le", "load_be", "store_le", "store_be"):
                function = getattr(library, name)
                function.argtypes, function.restype = [ctypes.c_uint64] * 4, ctypes.c_uint64
                for size, offset in ((7, 0), (8, 1), (17, 10), (17, (1 << 64) - 1)):
                    child = os.fork()
                    if child == 0:
                        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
                        function(size, offset, 91, 0)
                        os._exit(42)
                    _, status = os.waitpid(child, 0)
                    self.assertTrue(os.WIFSIGNALED(status), (name, size, offset, status))
                    self.assertEqual(os.WTERMSIG(status), signal.SIGABRT)

    def test_new_schema_objects_bind_each_actual_target_profile(self):
        for source in (loan_program("read", "child"), acyclic_program()):
            for target in ("x86_64-unknown-linux-gnu", "aarch64-unknown-linux-gnu",
                           "riscv64-unknown-linux-gnu"):
                with tempfile.TemporaryDirectory() as directory:
                    report = build_optimized_native(source, equivalent_literal(source),
                        Path(directory) / "candidate.o", policy={**DEFAULT_POLICY, "target": target},
                        clang=CLANG, kind="object")
                    self.assertEqual(report["native"]["target"], target)
                    self.assertEqual(report["native"]["profile"],
                                     models.expected_new_native_profile(source["schema"], target))
                    self.assertFalse(report["native"]["claims"]["cross_target_execution_qualified"])

    def test_mismatched_native_profile_cannot_publish(self):
        from hepta.hia_program_llvm import build_program_native
        source = acyclic_program()
        def wrong_profile(*args, **kwargs):
            report = build_program_native(*args, **kwargs)
            report["profile"] = "unqualified"
            return report
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "never.so"
            with patch("hepta.hia_program_llvm.build_program_native", side_effect=wrong_profile):
                with self.assertRaisesRegex(OptimizationRejected, "E_HIA_OPT_BACKEND"):
                    build_optimized_native(source, source, output, clang=CLANG)
            self.assertFalse(output.exists())
            self.assertEqual(list(Path(directory).iterdir()), [])


if __name__ == "__main__":
    unittest.main()
