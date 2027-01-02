"""Real modern Core semantics, scalar-call composition and direct-byte builds.

These are functional equivalence checks of admitted programs. Native execution
uses bounded arithmetic and borrowed word-memory examples; trap outcomes use
Core, the independent final-byte model or the explicit foreign status ABI.
"""
from copy import deepcopy
import ctypes
from hashlib import sha256
from pathlib import Path
import platform
import shutil
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_optimization import (
    DEFAULT_POLICY, RESOURCE_CFG_PROFILE, SCALAR_CFG_PROFILE, OptimizationRejected,
    _Encoder, build_optimized_direct, fold_constants, optimization_profiles,
    verify_optimization,
)
from hepta.hia_program import WIDTHS, integer_range, verify_program
from hepta.hia_program_runtime import HIAProgramTrap, execute_program
from tests.test_hia_program import arithmetic, b, branch, c, f, i, jump, m, ret, resource_program
from tests.test_hia_returned_loan_interfaces import choose_loan

try:
    import z3
except ImportError:
    z3 = None


def modern(document, version):
    document = deepcopy(document)
    document["schema"] = "hepta.hia.program.v" + str(version)
    for function in document["functions"]:
        function.setdefault("return_loans", [None] * len(function["returns"]))
    return document


def affine(version=9, typ="u32"):
    return modern(m(f("calculate", [("a", typ)], [typ], ["trap"], [
        b("entry", [("a", typ)], [c("six", typ, 6), c("seven", typ, 7),
            i("int.mul.checked", ["six", "seven"], [("product", typ)]),
            i("int.add.wrap", ["a", "product"], [("r", typ)])], ret("r")),
    ])), version)


def observe(document, function, arguments):
    try:
        row = execute_program(document, function, arguments, max_steps=10000)
        return row["status"], row["values"], row["resources"]
    except HIAProgramTrap as error:
        return "trapped", error.code, error.report["resources"]


def trap_observation_program(code):
    """A nonvacuous return/trap program; the trap code is a Core observable."""
    params = [("x", "u32")]
    return m(f("calculate", params, ["u32"], ["trap"], [
        b("entry", params, [
            c("zero", "u32", 0),
            i("compare.eq", ["x", "zero"], [("fails", "bool")]),
        ], branch("fails", ("failed",), ("returned", "x"))),
        b("failed", [], [], {"op": "trap", "code": code}),
        b("returned", [("answer", "u32")], [], ret("answer")),
    ]))


def scalar_calls(version):
    mix = f("mix", [("x", "u32"), ("y", "u32")], ["u32"], ["trap"], [
        b("entry", [("x", "u32"), ("y", "u32")], [
            i("int.add.checked", ["x", "y"], [("sum", "u32")])], ret("sum"))])
    pair = f("pair", [("a", "u32"), ("z", "u32")], ["u32", "u32"], ["trap"], [
        b("entry", [("a", "u32"), ("z", "u32")], [
            i("call", ["a", "z"], [("first", "u32")], function="mix"),
            c("zero", "u32", 0),
            i("call", ["z", "zero"], [("second", "u32")], function="mix"),
        ], ret("first", "second"))])
    run = f("calculate", [("a", "u32"), ("z", "u32")], ["u32"], ["trap"], [
        b("entry", [("a", "u32"), ("z", "u32")], [
            i("call", ["a", "z"], [("first", "u32"), ("second", "u32")], function="pair"),
            i("int.sub.wrap", ["first", "second"], [("r", "u32")]),
        ], ret("r"))])
    document = modern(m(run, pair, mix), version)
    document["exports"] = ["calculate"]
    return document


def foldable_scalar_calls(version=9, typ="u32"):
    params = [("x", typ)]
    helper = f("helper", params, [typ], [], [b("entry", params, [
        c("six", typ, 6), c("seven", typ, 7),
        i("int.mul.wrap", ["six", "seven"], [("constant", typ)]),
        i("int.add.wrap", ["x", "constant"], [("v", typ)]),
    ], ret("v"))])
    entry = f("entry", params, [typ], [], [b("entry", params, [
        i("call", ["x"], [("first", typ)], function="helper"),
        i("call", ["first"], [("v", typ)], function="helper"),
    ], ret("v"))])
    document = modern(m(entry, helper), version)
    document["exports"] = ["entry"]
    return document


def swapping_loop(version):
    return modern(m(f("swap", [("n", "u32"), ("a", "u32"), ("z", "u32")],
        ["u32", "u32"], ["trap"], [
            b("entry", [("n", "u32"), ("a", "u32"), ("z", "u32")], [],
              jump("head", "n", "a", "z")),
            b("head", [("count", "u32"), ("left", "u32"), ("right", "u32")], [
                c("zero", "u32", 0), i("compare.ne", ["count", "zero"], [("more", "bool")])],
                branch("more", ("body", "count", "left", "right"), ("done", "left", "right"))),
            b("body", [("remaining", "u32"), ("old_left", "u32"), ("old_right", "u32")], [
                c("one", "u32", 1), c("nothing", "u32", 0),
                i("int.sub.checked", ["remaining", "one"], [("next", "u32")]),
                i("int.add.wrap", ["old_right", "nothing"], [("new_left", "u32")]),
                i("int.sub.wrap", ["old_left", "nothing"], [("new_right", "u32")]),
            ], jump("head", "next", "new_left", "new_right")),
            b("done", [("answer_left", "u32"), ("answer_right", "u32")], [],
              ret("answer_left", "answer_right")),
        ])), version)


@unittest.skipUnless(z3 is not None, "pinned Z3 is required")
class ModernScalarOptimizationTests(unittest.TestCase):
    def test_changed_constant_programs_have_distinct_core_and_modern_scope(self):
        for version in (8, 9):
            with self.subTest(version=version):
                original = affine(version)
                candidate, proposal = fold_constants(original)
                self.assertEqual(proposal["replacements"], 1)
                proof = verify_optimization(original, candidate)
                self.assertEqual(proof["status"], "verified", proof)
                self.assertEqual(proof["profile"], SCALAR_CFG_PROFILE)
                self.assertNotEqual(proof["base_sha256"], proof["candidate_sha256"])
                self.assertIn("v8/v9", proof["domain"])
                self.assertTrue(proof["claims"]["all_scalar_inputs_in_declared_widths"])
                self.assertFalse(proof["claims"]["termination_proved"])
                for argument in (0, 1, (1 << 32) - 43, (1 << 32) - 1):
                    self.assertEqual(observe(original, "calculate", [argument]),
                                     observe(candidate, "calculate", [argument]))

    def test_signed_unsigned_checked_and_wrapping_semantics_at_all_widths(self):
        for version in (8, 9):
            for typ in WIDTHS:
                with self.subTest(version=version, typ=typ):
                    original = modern(arithmetic(typ=typ), version)
                    candidate = deepcopy(original)
                    candidate["functions"][0]["blocks"][0]["ops"][0]["args"].reverse()
                    proof = verify_optimization(original, candidate)
                    self.assertEqual(proof["status"], "verified", proof)
                    lo, hi = integer_range(typ)
                    for arguments in ((lo, 0), (hi, 0), (hi, 1), (lo, lo)):
                        self.assertEqual(observe(original, "calculate", list(arguments)),
                                         observe(candidate, "calculate", list(arguments)))
                    wrapping = modern(arithmetic("int.add.wrap", typ), version)
                    self.assertEqual(verify_optimization(original, wrapping)["status"], "rejected")

    def test_division_and_overflow_keep_the_first_trap(self):
        for version in (8, 9):
            original = modern(m(f("calculate", [("a", "u8"), ("divisor", "u8")], ["u8"], ["trap"], [
                b("entry", [("a", "u8"), ("divisor", "u8")], [
                    c("one", "u8", 1),
                    i("int.add.checked", ["a", "one"], [("sum", "u8")]),
                    i("int.div.checked", ["a", "divisor"], [("r", "u8")]),
                ], ret("r"))])), version)
            candidate = deepcopy(original)
            operations = candidate["functions"][0]["blocks"][0]["ops"]
            operations[1], operations[2] = operations[2], operations[1]
            self.assertEqual(observe(original, "calculate", [255, 0])[1], "overflow")
            self.assertEqual(observe(candidate, "calculate", [255, 0])[1], "division_by_zero")
            self.assertEqual(verify_optimization(original, candidate)["status"], "rejected")

    def test_cast_encoder_matches_actual_modern_core_at_sign_and_width_boundaries(self):
        cases = (("i8", "u8", (-128, -1, 0, 127)),
                 ("u8", "i8", (0, 127, 128, 255)),
                 ("i64", "u64", (-(1 << 63), -1, 0, (1 << 63) - 1)),
                 ("u64", "i64", (0, (1 << 63) - 1, 1 << 63, (1 << 64) - 1)),
                 ("isize", "u16", (-1, 0, 65535, 65536)),
                 ("u64", "i16", (0, 32767, 32768, 65535, 65536, (1 << 64) - 1)))
        for version in (8, 9):
            for source, target, values in cases:
                for mode in ("wrap", "checked"):
                    instruction = i("int.cast", ["a"], [("r", target)], mode=mode)
                    document = modern(m(f("calculate", [("a", source)], [target], ["trap"], [
                        b("entry", [("a", source)], [instruction], ret("r"))])), version)
                    checked = verify_program(document)
                    for value in values:
                        with self.subTest(version=version, source=source, target=target, mode=mode, value=value):
                            encoder = _Encoder(z3, {"a": (z3.BitVecVal(value, WIDTHS[source]), source)})
                            encoder.operation(instruction)
                            trap = z3.simplify(encoder.trap).as_long()
                            actual = observe(checked, "calculate", [value])
                            self.assertEqual(trap != 0, actual[0] == "trapped")
                            if trap:
                                self.assertEqual(actual[1], "overflow")
                            else:
                                symbolic = z3.simplify(encoder.env["r"][0]).as_long()
                                if target.startswith("i") and symbolic >= 1 << (WIDTHS[target] - 1):
                                    symbolic -= 1 << WIDTHS[target]
                                self.assertEqual(symbolic, actual[1][0])

    def test_shift_rewrite_preserves_wrapping_bits_but_signed_rounding_matters(self):
        for version in (8, 9):
            for typ in ("u8", "i8", "u64", "isize"):
                original = modern(m(f("calculate", [("a", typ)], [typ], ["trap"], [
                    b("entry", [("a", typ)], [c("one", typ, 1),
                        i("int.shl.checked", ["a", "one"], [("r", typ)])], ret("r"))])), version)
                candidate = deepcopy(original)
                candidate["functions"][0]["blocks"][0]["ops"][-1] = i("int.add.wrap", ["a", "a"], [("r", typ)])
                self.assertEqual(verify_optimization(original, candidate)["status"], "verified")
                for value in integer_range(typ):
                    self.assertEqual(observe(original, "calculate", [value]),
                                     observe(candidate, "calculate", [value]))
            right = modern(m(f("calculate", [("a", "i8")], ["i8"], ["trap"], [
                b("entry", [("a", "i8")], [c("one", "i8", 1), c("two", "i8", 2),
                    i("int.shr.checked", ["a", "one"], [("r", "i8")])], ret("r"))])), version)
            divided = deepcopy(right)
            divided["functions"][0]["blocks"][0]["ops"][-1] = i("int.div.checked", ["a", "two"], [("r", "i8")])
            self.assertEqual(observe(right, "calculate", [-3])[1], [-2])
            self.assertEqual(observe(divided, "calculate", [-3])[1], [-1])
            self.assertEqual(verify_optimization(right, divided)["status"], "rejected")

    def test_boolean_and_unit_values_have_real_scalar_semantics(self):
        for version in (8, 9):
            original = modern(m(f("boolean", [("a", "bool"), ("z", "bool")], ["bool"], [], [
                b("entry", [("a", "bool"), ("z", "bool")], [
                    i("bool.and", ["a", "z"], [("r", "bool")])], ret("r"))])), version)
            candidate = deepcopy(original)
            candidate["functions"][0]["blocks"][0]["ops"][0]["args"].reverse()
            self.assertEqual(verify_optimization(original, candidate)["status"], "verified")
            for a in (False, True):
                for z in (False, True):
                    self.assertEqual(observe(original, "boolean", [a, z]),
                                     observe(candidate, "boolean", [a, z]))
            unit = modern(m(f("unit_value", [("choose", "bool")], ["unit"], [], [
                b("entry", [("choose", "bool")], [c("left", "unit", None), c("right", "unit", None),
                    i("select", ["choose", "left", "right"], [("r", "unit")])], ret("r"))])), version)
            constant = deepcopy(unit)
            constant["functions"][0]["blocks"][0]["ops"][-1] = c("r", "unit", None)
            self.assertEqual(verify_optimization(unit, constant)["status"], "verified")
            for choice in (False, True):
                self.assertEqual(observe(unit, "unit_value", [choice]),
                                 observe(constant, "unit_value", [choice]))

    def test_loop_edges_bind_all_values_simultaneously(self):
        for version in (8, 9):
            original = swapping_loop(version)
            candidate = deepcopy(original)
            candidate["functions"][0]["blocks"][2]["ops"][3]["op"] = "int.sub.wrap"
            proof = verify_optimization(original, candidate)
            self.assertEqual(proof["status"], "verified", proof)
            self.assertEqual(len(proof["obligations"]), 4)
            self.assertFalse(proof["claims"]["termination_proved"])
            for count in range(5):
                actual = observe(candidate, "swap", [count, 17, 29])
                self.assertEqual(actual[1], [29, 17] if count % 2 else [17, 29])
                self.assertEqual(actual, observe(original, "swap", [count, 17, 29]))
            changed = deepcopy(candidate)
            changed["functions"][0]["blocks"][2]["ops"][3]["args"][0] = "old_left"
            self.assertEqual(verify_optimization(original, changed)["status"], "rejected")
            changed_edge = deepcopy(candidate)
            changed_edge["functions"][0]["blocks"][2]["term"]["args"][-2:] = ["new_right", "new_left"]
            self.assertEqual(verify_optimization(original, changed_edge)["status"], "unknown")

    def test_callee_bodies_shared_calls_and_multiple_results_compose(self):
        for version in (8, 9):
            original = scalar_calls(version)
            candidate = deepcopy(original)
            candidate["functions"][2]["blocks"][0]["ops"][0]["args"].reverse()
            proof = verify_optimization(original, candidate)
            self.assertEqual(proof["status"], "verified", proof)
            self.assertEqual(proof["core_profile_selection"]["base"]["callee_order"], ["mix", "pair", "calculate"])
            self.assertEqual(proof["core_profile_selection"]["base"]["call_sites"], 3)
            first_occurrence = list(dict.fromkeys(row["function"] for row in proof["obligations"]))
            self.assertEqual(first_occurrence, ["mix", "pair", "calculate"])
            for arguments in ([0, 0], [17, 29], [(1 << 32) - 1, 1]):
                self.assertEqual(observe(original, "calculate", arguments),
                                 observe(candidate, "calculate", arguments))
            changed = deepcopy(original)
            changed["functions"][2]["blocks"][0]["ops"][0]["op"] = "int.sub.checked"
            self.assertEqual(verify_optimization(original, changed)["status"], "rejected")

    def test_resource_relations_are_separate_and_scalar_recursion_remains_outside(self):
        from hepta.hia_optimization import RESOURCE_V89_PROFILE
        for version in (8, 9):
            for document in (modern(resource_program(), version), modern(choose_loan(), version)):
                verify_program(document)
                proof = verify_optimization(document, document)
                self.assertEqual(proof["status"], "verified", proof)
                self.assertEqual(proof["profile"], RESOURCE_V89_PROFILE)
                self.assertNotEqual(proof["profile"], SCALAR_CFG_PROFILE)
                self.assertFalse(proof["claims"]["resource_operation_rewrites_proved"])
            recursive = modern(m(f("calculate", [("a", "u32")], ["u32"], [], [
                b("entry", [("a", "u32")], [
                    i("call", ["a"], [("r", "u32")], function="calculate")], ret("r"))])), version)
            verify_program(recursive)
            proof = verify_optimization(recursive, recursive)
            self.assertEqual(proof["status"], "unknown")
            self.assertIn("acyclic scalar call graph", proof["reason"])
        word = modern(m(f("word", [], ["u64"], ["alloc", "read", "write", "trap"], [
            b("entry", [], [c("size", "usize", 8), c("index", "usize", 0), c("value", "u64", 123),
                i("buffer.new", ["size"], [("owner", "buffer")]),
                i("borrow.mut", ["owner"], [("view", "mutbuf")]),
                i("buffer.store.u64.le", ["view", "index", "value"]),
                i("buffer.load.u64.le", ["view", "index"], [("result", "u64")]),
                i("loan.end", ["view"]), i("owner.drop", ["owner"]),
            ], ret("result"))])), 9)
        self.assertEqual(observe(word, "word", [])[1], [123])
        proof = verify_optimization(word, word)
        self.assertEqual(proof["status"], "verified", proof)
        self.assertEqual(proof["profile"], RESOURCE_V89_PROFILE)
        self.assertTrue(proof["claims"]["word_memory_model_relations_checked"])

    def test_versions_effects_and_return_contracts_are_checked_before_proof(self):
        self.assertEqual(verify_optimization(affine(8), affine(9))["status"], "unknown")
        changed_effects = affine(9)
        changed_effects["functions"][0]["effects"].append("read")
        verify_program(changed_effects)
        self.assertEqual(verify_optimization(changed_effects, changed_effects)["status"], "unknown")
        invalid_loan = affine(9)
        invalid_loan["functions"][0]["return_loans"] = ["a"]
        self.assertEqual(verify_optimization(invalid_loan, invalid_loan)["status"], "rejected")
        legacy = arithmetic()
        self.assertEqual(verify_optimization(legacy, legacy)["profile"], RESOURCE_CFG_PROFILE)
        metadata = {row["profile"]: row for row in optimization_profiles()}
        self.assertEqual(metadata[SCALAR_CFG_PROFILE]["resource_types"], [])
        self.assertEqual(metadata[SCALAR_CFG_PROFILE]["effects"], ["trap"])
        self.assertTrue(metadata[SCALAR_CFG_PROFILE]["calls"]["acyclic"])

    def test_solver_budget_is_still_required_for_modern_admission(self):
        document = affine(9)
        for change, expected in (({"timeout_ms": 0}, "timeout"),
                                 ({"max_scalar_operations": 0}, "unknown"),
                                 ({"max_obligations": 0}, "unknown")):
            proof = verify_optimization(document, document, {**DEFAULT_POLICY, **change})
            self.assertEqual(proof["status"], expected)
            self.assertNotIn("scalar_only_cfg_composition_checked", proof["claims"])


    def test_modern_selected_function_receipts_cannot_cross_the_legacy_profile(self):
        from hepta.hia_program import HIAProgramRejected
        from hepta.hia_translation_validation import (
            validate_translation, verify_translation_receipt,
        )
        legacy = trap_observation_program("overflow")
        original = validate_translation(legacy, legacy, function="calculate")
        self.assertEqual(original["status"], "proved", original)
        for version in (8, 9):
            current = verify_program(modern(legacy, version))
            structural = verify_optimization(current, current)
            self.assertEqual(structural["status"], "verified", structural)
            self.assertEqual(structural["profile"], SCALAR_CFG_PROFILE)
            self.assertFalse(structural["claims"]["backend_refinement_proved"])
            # Even exact current Core/input hashes do not extend a profile.
            rebound = deepcopy(original)
            for side in ("before", "after"):
                rebound[side + "_sha256"] = current.sha256
                rebound[side + "_input_sha256"] = current.input_sha256
            self.assertNotEqual(rebound["before_sha256"], original["before_sha256"])
            with self.subTest(version=version), patch(
                    "hepta.hia_translation_validation._z3_module",
                    side_effect=AssertionError("unqualified schema reached the scalar solver")):
                unsupported = validate_translation(current, current, function="calculate")
                self.assertEqual(unsupported["status"], "unknown", unsupported)
                self.assertEqual(unsupported["reason"],
                                 "core_schema_outside_qualified_v1_v7_profile")
                self.assertEqual(unsupported["structural_verification"],
                                 {"before": True, "after": True})
                self.assertFalse(unsupported["claims"]["all_input_behavior_equivalence_proved"])
                self.assertFalse(unsupported["claims"]["backend_refinement_proved"])
                with self.assertRaises(HIAProgramRejected) as caught:
                    verify_translation_receipt(current, current, rebound, function="calculate")
                self.assertEqual(caught.exception.code, "E_HIA_TRANSLATION_UNPROVED")

    def test_abort_projection_does_not_erase_first_trap_at_core_publication(self):
        from hepta.hia_translation_validation import validate_translation
        before = trap_observation_program("overflow")
        after = trap_observation_program("division_by_zero")
        selected = validate_translation(before, after, function="calculate")
        self.assertEqual(selected["status"], "disproved", selected)
        self.assertEqual(selected["counterexample"]["arguments"], [0])
        self.assertEqual(selected["counterexample"]["before"],
                         {"status": "trapped", "code": "overflow"})
        self.assertEqual(selected["counterexample"]["after"],
                         {"status": "trapped", "code": "division_by_zero"})
        for version in (8, 9):
            left, right = modern(before, version), modern(after, version)
            self.assertEqual(observe(left, "calculate", [0])[:2], ("trapped", "overflow"))
            self.assertEqual(observe(right, "calculate", [0])[:2],
                             ("trapped", "division_by_zero"))
            for argument in (1, (1 << 32) - 1):
                returned = observe(left, "calculate", [argument])
                self.assertNotEqual(returned[0], "trapped")
                self.assertEqual(returned[1], [argument])
                self.assertEqual(observe(left, "calculate", [argument]),
                                 observe(right, "calculate", [argument]))
            relation = verify_optimization(left, right)
            self.assertEqual(relation["status"], "unknown", relation)
            self.assertEqual(relation["profile"], SCALAR_CFG_PROFILE)
            self.assertEqual(relation["reason"],
                             "CFG, interface, ordered effects or resource operations differ")
            self.assertFalse(relation["claims"]["backend_refinement_proved"])
            with self.subTest(version=version), tempfile.TemporaryDirectory() as directory:
                destination = Path(directory) / "unproved.so"
                with patch("hepta.hia_program_native.emit_program_machine",
                           side_effect=AssertionError("unproved Core reached emission")), \
                     patch("hepta.hia_program_native.compile_program_machine",
                           side_effect=AssertionError("unproved Core reached the linker")), \
                     patch("hepta.hia_safe_core.validate_safe_core_artifact",
                           side_effect=AssertionError("machine relation cannot replace Core proof")), \
                     patch("hepta.artifact_publication.publish_verified",
                           side_effect=AssertionError("unproved Core reached publication")), \
                     self.assertRaisesRegex(OptimizationRejected, "NOT_VERIFIED: unknown"):
                    build_optimized_direct(left, right, destination, kind="shared",
                                           machine_validation="safe-core")
                self.assertEqual(list(Path(directory).iterdir()), [])


_NATIVE = (z3 is not None and platform.system() == "Linux"
           and platform.machine().lower() in {"x86_64", "amd64"} and shutil.which("ld"))


@unittest.skipUnless(_NATIVE, "Linux x86-64, GNU ld and pinned Z3 are required")
class OptimizedDirectBuildTests(unittest.TestCase):
    def test_object_build_uses_direct_encoder_and_exact_proved_core(self):
        document = affine(9)
        candidate, _ = fold_constants(document)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "result.o"
            with patch("hepta.hia_program_llvm.build_program_native", side_effect=AssertionError("LLVM compilation")), \
                 patch("hepta.hia_program_native._run_logged", side_effect=AssertionError("external command")):
                report = build_optimized_direct(document, candidate, path)
            self.assertEqual(path.read_bytes()[:4], b"\x7fELF")
            self.assertEqual(report["native"]["core_sha256"], report["verification"]["candidate_sha256"])
            self.assertEqual(report["binding"]["artifact_sha256"], sha256(path.read_bytes()).hexdigest())
            self.assertEqual(report["binding"]["object_sha256"], report["binding"]["artifact_sha256"])
            self.assertIsNone(report["native"]["toolchain"])
            self.assertFalse(report["claims"]["llvm_codegen_used"])
            self.assertFalse(report["claims"]["backend_refinement_proved"])
            self.assertFalse(report["claims"]["independent_final_image_refinement_checked"])

    def test_real_unsigned_images_get_independent_all_input_validation(self):
        for version in (8, 9):
            document = affine(version)
            candidate, _ = fold_constants(document)
            with self.subTest(version=version), tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / "result.so"
                report = build_optimized_direct(document, candidate, path, kind="shared",
                                                machine_validation="safe-core")
                self.assertTrue(report["claims"]["independent_final_image_refinement_checked"])
                self.assertTrue(report["machine_validation"]["complete"])
                self.assertEqual(report["machine_validation"]["status"], "smt_validated")
                self.assertFalse(report["machine_validation"]["checker"]["producer_reemission_used"])
                self.assertEqual(report["machine_validation"]["core_sha256"], report["verification"]["candidate_sha256"])
                self.assertEqual(report["machine_validation"]["subject"]["object_sha256"],
                                 report["binding"]["object_sha256"])
                self.assertEqual(report["machine_validation"]["subject"]["final_image_sha256"],
                                 report["binding"]["artifact_sha256"])
                self.assertEqual(report["native"]["toolchain"]["role"], "link_generated_object_only")
                self.assertEqual(report["binding"]["artifact_sha256"], sha256(path.read_bytes()).hexdigest())
                function = ctypes.CDLL(str(path)).calculate
                function.argtypes, function.restype = [ctypes.c_uint32], ctypes.c_uint32
                for argument in (0, 1, (1 << 32) - 43, (1 << 32) - 1):
                    self.assertEqual(function(argument), observe(document, "calculate", [argument])[1][0])

    def test_signed_and_call_dag_direct_execution_keep_machine_proof_boundary(self):
        programs = [(affine(9, "i32"), [ctypes.c_int32], ctypes.c_int32,
                     [[-(1 << 31)], [-42], [0], [(1 << 31) - 1]]),
                    (scalar_calls(8), [ctypes.c_uint32, ctypes.c_uint32], ctypes.c_uint32,
                     [[0, 0], [17, 29], [123456, 7]])]
        for document, parameters, result, arguments in programs:
            candidate = deepcopy(document)
            if len(document["functions"]) == 1:
                candidate, _ = fold_constants(document)
            else:
                candidate["functions"][2]["blocks"][0]["ops"][0]["args"].reverse()
            with tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / "result.so"
                report = build_optimized_direct(document, candidate, path, kind="shared")
                self.assertIsNone(report["machine_validation"])
                self.assertFalse(report["claims"]["backend_refinement_proved"])
                function = ctypes.CDLL(str(path)).calculate
                function.argtypes, function.restype = parameters, result
                for args in arguments:
                    self.assertEqual(function(*args), observe(document, "calculate", args)[1][0])

    def test_required_machine_validation_and_failed_core_proof_never_publish(self):
        with tempfile.TemporaryDirectory() as directory:
            signed = affine(9, "i32")
            candidate, _ = fold_constants(signed)
            path = Path(directory) / "unsupported.so"
            with self.assertRaisesRegex(OptimizationRejected, "final-image validation did not qualify"):
                build_optimized_direct(signed, candidate, path, kind="shared", machine_validation="safe-core")
            self.assertFalse(path.exists())
            self.assertEqual(list(Path(directory).iterdir()), [])
            changed = candidate.as_dict()
            changed["functions"][0]["blocks"][0]["ops"][-1]["op"] = "int.sub.wrap"
            with self.assertRaisesRegex(OptimizationRejected, "NOT_VERIFIED"):
                build_optimized_direct(signed, changed, path, kind="shared")
            self.assertFalse(path.exists())
            with self.assertRaisesRegex(OptimizationRejected, "DIRECT_TARGET"):
                build_optimized_direct(signed, candidate, path,
                    policy={**DEFAULT_POLICY, "target": "aarch64-unknown-linux-gnu"})
            self.assertFalse(path.exists())


    def test_same_final_elf_can_refine_distinct_core_trap_codes_without_equivalence(self):
        from hepta.hia_program_native import emit_program_machine, compile_program_machine
        from hepta.hia_safe_core import ARTIFACT_OBLIGATIONS, validate_safe_core_artifact
        for version in (8, 9):
            originals = [modern(trap_observation_program(code), version)
                         for code in ("overflow", "division_by_zero")]
            cores = [verify_program(document) for document in originals]
            self.assertNotEqual(cores[0].sha256, cores[1].sha256)
            with self.subTest(version=version), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                image = emit_program_machine(cores[0])
                path = root / "abort-projection.so"
                built = compile_program_machine(image, program=cores[0], output=path,
                                                kind="shared", linker="ld")
                object_bytes, final_bytes = image.object_bytes, path.read_bytes()
                object_digest = sha256(object_bytes).hexdigest()
                final_digest = sha256(final_bytes).hexdigest()
                self.assertEqual(built["core_sha256"], cores[0].sha256)
                self.assertEqual(built["artifact_sha256"], final_digest)
                proofs = []
                # One actual image is supplied twice. The consumer must derive
                # each relation from bytes; no second producer is consulted.
                with patch("hepta.hia_program_native.emit_program_machine",
                           side_effect=AssertionError("consumer reemitted a Core")), \
                     patch("hepta.hia_program_native.compile_program_machine",
                           side_effect=AssertionError("consumer rebuilt a Core")):
                    for index, core in enumerate(cores):
                        proof = validate_safe_core_artifact(
                            core, object_bytes, final_bytes,
                            profile_version=2 if version == 8 else 3,
                            query_directory=root / ("queries-" + str(index)))
                        self.assertIs(proof["ok"], True)
                        self.assertIs(proof["complete"], True)
                        self.assertEqual(proof["status"], "smt_validated")
                        self.assertEqual(proof["validation_mode"], "independent_supplied_bytes")
                        self.assertEqual(
                            [(row["name"], row["result"], row["expected"])
                             for row in proof["obligations"]],
                            [(name, expected, expected) for name, expected in ARTIFACT_OBLIGATIONS])
                        self.assertEqual(proof["subject"]["core_sha256"], core.sha256)
                        self.assertEqual(proof["subject"]["input_sha256"], core.input_sha256)
                        self.assertEqual(proof["subject"]["object_sha256"], object_digest)
                        self.assertEqual(proof["subject"]["final_image_sha256"], final_digest)
                        self.assertFalse(proof["checker"]["producer_reemission_used"])
                        self.assertTrue(proof["claims"]["all_input_refinement_in_independent_model"])
                        self.assertFalse(proof["claims"]["machine_checked_isa_refinement_proved"])
                        self.assertFalse(proof["claims"]["whole_language_soundness_proved"])
                        self.assertFalse(proof["claims"]["serialized_receipt_authorizes_execution"])
                        self.assertTrue(any("distinct HIA trap codes" in item
                                            for item in proof["assumptions"]))
                        proofs.append(proof)
                self.assertEqual(proofs[0]["subject"]["object_sha256"],
                                 proofs[1]["subject"]["object_sha256"])
                self.assertEqual(proofs[0]["subject"]["final_image_sha256"],
                                 proofs[1]["subject"]["final_image_sha256"])
                self.assertNotEqual(proofs[0]["subject"]["core_sha256"],
                                    proofs[1]["subject"]["core_sha256"])
                self.assertEqual(observe(originals[0], "calculate", [0])[:2],
                                 ("trapped", "overflow"))
                self.assertEqual(observe(originals[1], "calculate", [0])[:2],
                                 ("trapped", "division_by_zero"))
                relation = verify_optimization(*cores)
                self.assertEqual(relation["status"], "unknown", relation)
                self.assertFalse(relation["claims"]["backend_refinement_proved"])
                # Rebind the actual pair through the publication entry after
                # both independent machine relations have succeeded.
                rejected_path = root / "not-core-equivalent.so"
                with patch("hepta.hia_program_native.emit_program_machine",
                           side_effect=AssertionError("two model proofs replaced the Core proof")), \
                     patch("hepta.artifact_publication.publish_verified",
                           side_effect=AssertionError("trap quotient authorized publication")), \
                     self.assertRaisesRegex(OptimizationRejected, "NOT_VERIFIED: unknown"):
                    build_optimized_direct(*cores, rejected_path, kind="shared",
                                           machine_validation="safe-core")
                self.assertFalse(rejected_path.exists())
                self.assertEqual(path.read_bytes(), final_bytes)


    def test_single_function_publication_rebinds_the_complete_fresh_machine_relation(self):
        from hepta.hia_safe_core import (
            ARTIFACT_OBLIGATIONS, ARTIFACT_PROFILE_V2, ARTIFACT_PROFILE_V3,
            validate_safe_core_artifact,
        )

        def schema(row):
            row["schema"] = "hepta.hia.safe-core-machine-validation.unreviewed"
        def profile(row):
            row["profile"] = (ARTIFACT_PROFILE_V3 if row["profile"] == ARTIFACT_PROFILE_V2
                              else ARTIFACT_PROFILE_V2)
        def input_profile(row):
            row["artifact_input_profile"] = "hia.safe-core.unreviewed-input-profile"
        def core_schema(row):
            row["core_schema"] = ("hepta.hia.program.v9"
                                  if row["core_schema"] == "hepta.hia.program.v8"
                                  else "hepta.hia.program.v8")
        def core_identity(row):
            row["core_sha256"] = row["input_sha256"] = "0" * 64
        def function(row):
            row["function"] = "another_function"
        def entry(row):
            row["subject"]["entry_symbol"] = "another_function"
        def layout(row):
            row["subject"]["artifact_layout"] = "hia.scalar-calls.elf.v1"
        def ranges(row):
            row["foreign_buffer_exports"] = [["calculate", 8]]
            row["subject"]["foreign_buffer_exports"] = [["calculate", 8]]
        def limits(row):
            # Python dictionary equality alone would accept True == 1.
            row["limits"]["functions"] = True
        def claims(row):
            row["claims"]["whole_language_soundness_proved"] = True
        def missing(row):
            row["obligations"].pop()
        def unknown(row):
            row["obligations"][-1]["result"] = "unknown"
        def reordered(row):
            row["obligations"].reverse()

        mutations = (schema, profile, input_profile, core_schema, core_identity,
                     function, entry, layout, ranges, limits, claims, missing,
                     unknown, reordered)
        for version in (8, 9):
            original = affine(version)
            candidate, _ = fold_constants(original)
            for mutation in mutations:
                calls = []

                def validate_then_change(*args, **options):
                    result = validate_safe_core_artifact(*args, **options)
                    self.assertTrue(result["ok"])
                    self.assertTrue(result["complete"])
                    self.assertEqual(result["status"], "smt_validated")
                    self.assertEqual(result["profile"],
                                     ARTIFACT_PROFILE_V2 if version == 8 else ARTIFACT_PROFILE_V3)
                    self.assertEqual(
                        [(row["name"], row["result"], row["expected"])
                         for row in result["obligations"]],
                        [(name, expected, expected) for name, expected in ARTIFACT_OBLIGATIONS])
                    self.assertEqual(result["subject"]["core_sha256"], candidate.sha256)
                    self.assertEqual(result["subject"]["input_sha256"], candidate.input_sha256)
                    self.assertEqual(result["subject"]["object_sha256"], sha256(args[1]).hexdigest())
                    self.assertEqual(result["subject"]["final_image_sha256"], sha256(args[2]).hexdigest())
                    self.assertFalse(result["checker"]["producer_reemission_used"])
                    calls.append(result["status"])
                    mutation(result)
                    return result

                with self.subTest(version=version, change=mutation.__name__), \
                        tempfile.TemporaryDirectory() as directory:
                    destination = Path(directory) / "wrong-scope.so"
                    with patch("hepta.hia_safe_core.validate_safe_core_artifact",
                               side_effect=validate_then_change), \
                         self.assertRaisesRegex(OptimizationRejected,
                                                "single-function scope or obligation inventory differs"):
                        build_optimized_direct(original, candidate, destination, kind="shared",
                                               machine_validation="safe-core")
                    self.assertEqual(calls, ["smt_validated"])
                    self.assertEqual(list(Path(directory).iterdir()), [])


    def _check_final_delivery_deadline(self, trigger):
        import json
        import os
        import time
        import types
        from hepta import artifact_publication, hia_optimization, hia_program_native
        from hepta import hia_safe_core
        from tests.test_hia_safe_core_checked_shifts import shift_document
        from tests.test_hia_safe_core_word_calls import document as word_document

        scopes = (
            ("none-object", affine(9), {"kind": "object"}),
            ("none-shared", affine(9), {"kind": "shared"}),
            ("safe-core", affine(8), {"kind": "shared", "machine_validation": "safe-core"}),
            ("scalar-calls", foldable_scalar_calls(9),
             {"kind": "shared", "machine_validation": "safe-core-scalar-calls"}),
            ("word64-calls", word_document("load", "le", depth=2),
             {"kind": "shared", "machine_validation": "safe-core-word64-calls",
              "foreign_buffer_exports": (("entry", 32),)}),
            ("checked-shifts", shift_document(version=9),
             {"kind": "shared", "machine_validation": "safe-core-checked-shifts"}),
        )
        real_digest = hia_optimization._digest
        real_require = hia_optimization.require_verified
        real_compile = hia_program_native.compile_program_machine
        real_machine_proof = hia_safe_core.validate_safe_core_artifact
        real_publish = artifact_publication.publish_verified
        real_verify = artifact_publication.verify_published
        real_withdraw = artifact_publication.withdraw_own_link
        real_temporary = tempfile.TemporaryDirectory
        real_open, real_close = os.open, os.close
        root = os.environ.get("HIA_OPT_DIRECT_DEADLINE_EVIDENCE_DIR")
        for scope, source, options in scopes:
            candidate, _ = fold_constants(source)
            for boundary, tick in (("before", 9.999), ("exact", 10.0), ("after", 10.001)):
                with self.subTest(trigger=trigger, scope=scope, boundary=boundary), \
                        tempfile.TemporaryDirectory() as directory:
                    output = Path(directory) / "qualified-output"
                    events = []
                    state = {"clock": 0.0, "triggers": 0, "publishes": 0, "withdrawals": 0}
                    retained = {}
                    held = set()
                    stage_directory = None
                    class ActualTemporaryDirectory:
                        def __init__(self, *args, **kwargs):
                            self.original = real_temporary(*args, **kwargs)
                        def __enter__(self):
                            nonlocal stage_directory
                            stage_directory = self.original.__enter__()
                            return stage_directory
                        def __exit__(self, *args):
                            result = self.original.__exit__(*args)
                            retained["real_cleanup_completed"] = not Path(stage_directory).exists()
                            self_test.assertTrue(retained["real_cleanup_completed"])
                            if trigger == "cleanup":
                                expire_after_work("complete-real-temporary-cleanup")
                            return result
                    self_test = self
                    def open_actual(path, *args, **kwargs):
                        descriptor = real_open(path, *args, **kwargs)
                        if stage_directory is not None and isinstance(path, (str, os.PathLike))                                 and Path(path).parent == Path(stage_directory):
                            held.add(descriptor)
                        return descriptor
                    def close_actual(descriptor):
                        result = real_close(descriptor)
                        held.discard(descriptor)
                        return result
                    case = None
                    if root is not None:
                        case = Path(root) / (trigger + "-" + scope + "-" + boundary)
                        case.mkdir(parents=True, exist_ok=False)

                    def clock():
                        return state["clock"]

                    def expire_after_work(label):
                        events.append(label)
                        state["triggers"] += 1
                        state["clock"] = tick

                    def digest(value):
                        result = real_digest(value)
                        if type(value) is dict and {"base_core_sha256", "candidate_core_sha256",
                                "artifact_sha256", "machine_validation"} <= set(value):
                            retained["binding"] = deepcopy(value)
                            retained["binding_sha256"] = result
                            if trigger == "binding":
                                expire_after_work("complete-binding-digest")
                        return result

                    def require(*args, **kwargs):
                        result = real_require(*args, **kwargs)
                        retained["core_verification"] = deepcopy(result)
                        return result

                    def compile_actual(image, **kwargs):
                        result = real_compile(image, **kwargs)
                        payload = Path(kwargs["output"]).read_bytes()
                        self.assertEqual(sha256(image.object_bytes).hexdigest(), result["object_sha256"])
                        self.assertEqual(sha256(payload).hexdigest(), result["artifact_sha256"])
                        self.assertTrue(payload.startswith(b"\x7fELF"))
                        retained["native"] = deepcopy(result)
                        if case is not None:
                            (case / "OBJECT.bin").write_bytes(image.object_bytes)
                            (case / "FINAL_IMAGE.bin").write_bytes(payload)
                        return result

                    def prove_actual(*args, **kwargs):
                        result = real_machine_proof(*args, **kwargs)
                        retained["machine_verification"] = deepcopy(result)
                        return result

                    def publish(*args, **kwargs):
                        result = real_publish(*args, **kwargs)
                        if Path(args[1]).absolute() == output.absolute():
                            state["publishes"] += 1
                            events.append("target-published")
                        return result

                    def verify(*args, **kwargs):
                        result = real_verify(*args, **kwargs)
                        # Compilation has its own publication. Only the exact
                        # caller destination is the final optimized delivery.
                        if Path(args[1]).absolute() == output.absolute() and trigger == "published":
                            retained["published_verification"] = deepcopy(result)
                            expire_after_work("complete-target-byte-verification")
                        return result

                    def withdraw(*args, **kwargs):
                        result = real_withdraw(*args, **kwargs)
                        if Path(args[1]).absolute() == output.absolute():
                            state["withdrawals"] += 1
                            retained["withdrawal_result"] = result
                        return result

                    try:
                        with patch.object(hia_optimization, "time", types.SimpleNamespace(
                                monotonic=clock, monotonic_ns=time.monotonic_ns)), \
                             patch.object(hia_optimization, "tempfile", types.SimpleNamespace(
                                 TemporaryDirectory=ActualTemporaryDirectory)), \
                             patch.object(os, "open", side_effect=open_actual), \
                             patch.object(os, "close", side_effect=close_actual), \
                             patch.object(hia_optimization, "_digest", side_effect=digest), \
                             patch.object(hia_optimization, "require_verified", side_effect=require), \
                             patch.object(hia_program_native, "compile_program_machine", side_effect=compile_actual), \
                             patch.object(hia_safe_core, "validate_safe_core_artifact", side_effect=prove_actual), \
                             patch.object(artifact_publication, "publish_verified", side_effect=publish), \
                             patch.object(artifact_publication, "verify_published", side_effect=verify), \
                             patch.object(artifact_publication, "withdraw_own_link", side_effect=withdraw):
                            if boundary == "before":
                                result = build_optimized_direct(source, candidate, output, timeout_seconds=10.0, **options)
                                retained["returned"] = deepcopy(result)
                                self.assertEqual(result["status"], "verified_core_direct_native_bound")
                                self.assertEqual(result["binding_sha256"], real_digest(result["binding"]))
                                self.assertEqual(sha256(output.read_bytes()).hexdigest(), result["native"]["artifact_sha256"])
                                self.assertEqual(state["publishes"], 1)
                                self.assertEqual(state["withdrawals"], 0)
                            else:
                                with self.assertRaisesRegex(OptimizationRejected, "E_HIA_OPT_DIRECT_BUDGET"):
                                    build_optimized_direct(source, candidate, output, timeout_seconds=10.0, **options)
                                self.assertFalse(output.exists())
                                self.assertEqual(list(Path(directory).iterdir()), [])
                                self.assertEqual(state["publishes"], 0 if trigger == "binding" else 1)
                                self.assertEqual(state["withdrawals"], 1 if trigger == "published" else 0)
                                if trigger == "published":
                                    self.assertIs(retained["withdrawal_result"], True)
                        self.assertEqual(state["triggers"], 1)
                        self.assertEqual(held, set())
                        self.assertTrue(retained["real_cleanup_completed"])
                        if trigger == "cleanup" and boundary == "before":
                            self.assertEqual(retained["returned"]["elapsed_seconds"], tick)
                        self.assertEqual(retained["core_verification"]["status"], "verified")
                        self.assertIn("native", retained)
                        if options.get("machine_validation", "none") != "none":
                            self.assertEqual(retained["machine_verification"]["status"], "smt_validated")
                            self.assertTrue(retained["machine_verification"]["complete"])
                    finally:
                        if case is not None:
                            retained.update(state=state, events=events, output_exists=output.exists(),
                                            scope=scope, trigger=trigger, boundary=boundary,
                                            timeout_seconds=10.0, injected_observation_seconds=tick)
                            (case / "OBSERVATION.json").write_text(
                                json.dumps(retained, sort_keys=True, indent=2, allow_nan=False) + "\n", encoding="utf-8")

    def test_complete_binding_digest_precedes_the_original_publication_deadline(self):
        self._check_final_delivery_deadline("binding")

    def test_final_target_verification_preserves_the_original_delivery_deadline(self):
        self._check_final_delivery_deadline("published")


    def test_original_withdrawal_refusal_or_error_is_not_replayed_after_cleanup(self):
        import time
        import types
        from hepta import artifact_publication, hia_optimization
        real_verify = artifact_publication.verify_published
        real_withdraw = artifact_publication.withdraw_own_link
        source = affine(9)
        candidate, _ = fold_constants(source)
        for outcome in ("refused", "error-before-effect", "error-after-effect"):
            with self.subTest(outcome=outcome), tempfile.TemporaryDirectory() as directory:
                output = Path(directory) / "result.o"
                state = {"clock": 0.0, "withdrawals": 0}
                def verify(*args, **kwargs):
                    value = real_verify(*args, **kwargs)
                    if Path(args[1]).absolute() == output.absolute():
                        state["clock"] = 10.0
                    return value
                def withdraw(*args, **kwargs):
                    self.assertEqual(Path(args[1]).absolute(), output.absolute())
                    state["withdrawals"] += 1
                    if outcome == "refused":
                        return False
                    if outcome == "error-after-effect":
                        self.assertIs(real_withdraw(*args, **kwargs), True)
                    raise artifact_publication.PublicationRejected(
                        "E_PUBLISH_IO: original withdrawal outcome; no automatic replay")
                with patch.object(hia_optimization, "time", types.SimpleNamespace(
                        monotonic=lambda: state["clock"], monotonic_ns=time.monotonic_ns)), \
                     patch.object(artifact_publication, "verify_published", side_effect=verify), \
                     patch.object(artifact_publication, "withdraw_own_link", side_effect=withdraw):
                    error = OptimizationRejected if outcome == "refused" else artifact_publication.PublicationRejected
                    message = "E_HIA_OPT_DIRECT_BUDGET" if outcome == "refused" else "E_PUBLISH_IO: original withdrawal outcome"
                    with self.assertRaisesRegex(error, message):
                        build_optimized_direct(source, candidate, output, timeout_seconds=10.0)
                self.assertEqual(state["withdrawals"], 1)
                self.assertEqual(output.exists(), outcome != "error-after-effect")
                self.assertEqual(list(Path(directory).iterdir()), [] if outcome == "error-after-effect" else [output])
                if output.exists():
                    self.assertTrue(output.read_bytes().startswith(b"\x7fELF"))

    def _check_selected_publication_cleanup(self, *, cleanup_error=False):
        """Selection controls use real hosted bytes, not a native executor."""
        import os
        import time
        import types
        from hepta import artifact_publication, artifact_publication_native, hia_optimization

        variable = "HEPTA_HIA_ARTIFACT_PUBLICATION_MANIFEST"
        selected = "selection-control-only-not-an-executable.manifest.json"
        real_publish = artifact_publication.publish_verified
        real_verify = artifact_publication.verify_published
        real_temporary = tempfile.TemporaryDirectory
        real_open, real_close = os.open, os.close
        source = affine(9)
        candidate, _ = fold_constants(source)
        boundaries = (("error", 10.001),) if cleanup_error else (
            ("before", 9.999), ("exact", 10.0), ("after", 10.001))
        for selection in ("kept", "cleared", "verification", "cleanup"):
            for boundary, tick in boundaries:
                with self.subTest(selection=selection, boundary=boundary), \
                        real_temporary() as directory, patch.dict(os.environ):
                    os.environ.pop(variable, None)
                    if selection in {"kept", "cleared"}:
                        os.environ[variable] = selected
                    output = Path(directory) / "result.o"
                    state = {"clock": 0.0, "cleanups": 0, "target_dispatches": []}
                    held = set()
                    stage_directory = None
                    self_test = self

                    class ActualTemporaryDirectory:
                        def __init__(self, *args, **kwargs):
                            self.original = real_temporary(*args, **kwargs)
                        def __enter__(self):
                            nonlocal stage_directory
                            stage_directory = self.original.__enter__()
                            return stage_directory
                        def __exit__(self, *args):
                            result = self.original.__exit__(*args)
                            state["cleanups"] += 1
                            self_test.assertFalse(Path(stage_directory).exists())
                            if selection in {"cleared", "verification"}:
                                os.environ.pop(variable, None)
                            elif selection == "cleanup":
                                os.environ[variable] = selected
                            state["clock"] = tick
                            if cleanup_error:
                                raise OSError("E_TEST_SELECTED_CLEANUP_AFTER_REAL_EXIT")
                            return result

                    def open_actual(path, *args, **kwargs):
                        descriptor = real_open(path, *args, **kwargs)
                        if (stage_directory is not None and isinstance(path, (str, os.PathLike))
                                and Path(path).parent == Path(stage_directory)):
                            held.add(descriptor)
                        return descriptor

                    def close_actual(descriptor):
                        result = real_close(descriptor)
                        held.discard(descriptor)
                        return result

                    def selected_dispatch(manifest, operation, stage, destination, expected=b""):
                        self.assertEqual(manifest, selected)
                        self.assertIn(operation, {"publish", "verify"})
                        if Path(destination).absolute() == output.absolute():
                            state["target_dispatches"].append(operation)
                        # Exercise the real dispatch boundary and real files.
                        # No selected binary, sealed descriptor or namespace is
                        # executed or qualified by this selection-only control.
                        with patch.dict(os.environ):
                            os.environ.pop(variable, None)
                            function = real_publish if operation == "publish" else real_verify
                            return function(stage, destination, expected)

                    def publish(stage, destination, expected):
                        result = real_publish(stage, destination, expected)
                        if Path(destination).absolute() == output.absolute():
                            state["identity"] = (output.stat().st_dev, output.stat().st_ino)
                            state["payload"] = output.read_bytes()
                            self.assertTrue(state["payload"].startswith(b"\x7fELF"))
                            if selection == "verification":
                                os.environ[variable] = selected
                        return result

                    with patch.object(hia_optimization, "time", types.SimpleNamespace(
                            monotonic=lambda: state["clock"], monotonic_ns=time.monotonic_ns)), \
                         patch.object(hia_optimization, "tempfile", types.SimpleNamespace(
                             TemporaryDirectory=ActualTemporaryDirectory)), \
                         patch.object(os, "open", side_effect=open_actual), \
                         patch.object(os, "close", side_effect=close_actual), \
                         patch.object(artifact_publication_native, "invoke_native", side_effect=selected_dispatch), \
                         patch.object(artifact_publication, "publish_verified", side_effect=publish), \
                         patch.object(artifact_publication, "withdraw_own_link",
                                      side_effect=AssertionError("no withdrawal replay after cleanup")) as withdrawal:
                        if boundary == "before":
                            result = build_optimized_direct(source, candidate, output, timeout_seconds=10.0)
                            self.assertEqual(result["status"], "verified_core_direct_native_bound")
                            self.assertEqual(result["elapsed_seconds"], tick)
                            self.assertEqual(result["native"]["artifact_sha256"],
                                             sha256(state["payload"]).hexdigest())
                        else:
                            error = OSError if cleanup_error else OptimizationRejected
                            message = ("E_TEST_SELECTED_CLEANUP_AFTER_REAL_EXIT" if cleanup_error
                                       else "E_HIA_OPT_DIRECT_BUDGET")
                            with self.assertRaisesRegex(error, message):
                                build_optimized_direct(source, candidate, output, timeout_seconds=10.0)
                        withdrawal.assert_not_called()
                    self.assertEqual(state["cleanups"], 1)
                    self.assertEqual(held, set())
                    self.assertEqual(output.read_bytes(), state["payload"])
                    self.assertEqual((output.stat().st_dev, output.stat().st_ino), state["identity"])
                    self.assertEqual(list(Path(directory).iterdir()), [output])
                    expected_dispatches = (["publish", "verify"] if selection in {"kept", "cleared"}
                                           else ["verify"] if selection == "verification" else [])
                    self.assertEqual(state["target_dispatches"], expected_dispatches)

    def test_selected_native_publication_never_falls_back_to_hosted_cleanup_withdrawal(self):
        self._check_selected_publication_cleanup()

    def test_selected_native_cleanup_error_retains_the_original_failure_and_publication(self):
        self._check_selected_publication_cleanup(cleanup_error=True)

    def test_real_staging_cleanup_precedes_the_original_delivery_deadline(self):
        self._check_final_delivery_deadline("cleanup")

    def test_cleanup_failure_and_replacement_preserve_original_error_and_foreign_inode(self):
        import os
        import time
        import types
        from hepta import hia_optimization
        real_temporary = tempfile.TemporaryDirectory
        source = affine(9)
        candidate, _ = fold_constants(source)
        for cleanup_failure in (False, True):
            for replacement in (False, True):
                with self.subTest(cleanup_failure=cleanup_failure, replacement=replacement), \
                        real_temporary() as directory:
                    output = Path(directory) / "result.o"
                    state = {"clock": 0.0, "cleanup_calls": 0}
                    foreign = b"a different writer's complete artifact"
                    class ActualTemporaryDirectory:
                        def __init__(self, *args, **kwargs):
                            self.original = real_temporary(*args, **kwargs)
                        def __enter__(self):
                            self.name = self.original.__enter__()
                            return self.name
                        def __exit__(self, *args):
                            result = self.original.__exit__(*args)
                            state["cleanup_calls"] += 1
                            state["removed"] = not Path(self.name).exists()
                            if replacement:
                                other = Path(directory) / "other.o"
                                other.write_bytes(foreign)
                                os.replace(other, output)
                                state["foreign_inode"] = (output.stat().st_dev, output.stat().st_ino)
                            state["clock"] = 10.001
                            if cleanup_failure:
                                raise OSError("E_TEST_CLEANUP_AFTER_REAL_EXIT")
                            return result
                    with patch.object(hia_optimization, "time", types.SimpleNamespace(
                            monotonic=lambda: state["clock"], monotonic_ns=time.monotonic_ns)), \
                         patch.object(hia_optimization, "tempfile", types.SimpleNamespace(
                            TemporaryDirectory=ActualTemporaryDirectory)):
                        error = OSError if cleanup_failure else OptimizationRejected
                        message = "E_TEST_CLEANUP_AFTER_REAL_EXIT" if cleanup_failure else "E_HIA_OPT_DIRECT_BUDGET"
                        with self.assertRaisesRegex(error, message):
                            build_optimized_direct(source, candidate, output, timeout_seconds=10.0)
                    self.assertEqual(state["cleanup_calls"], 1)
                    self.assertTrue(state["removed"])
                    if replacement:
                        self.assertEqual(output.read_bytes(), foreign)
                        self.assertEqual((output.stat().st_dev, output.stat().st_ino), state["foreign_inode"])
                        self.assertEqual(list(Path(directory).iterdir()), [output])
                    else:
                        self.assertFalse(output.exists())
                        self.assertEqual(list(Path(directory).iterdir()), [])

    def test_actual_post_close_publication_changes_keep_their_full_identity(self):
        import errno
        import os
        import stat
        import time
        import types
        from hepta import hia_optimization

        real_close = os.close
        real_cleanup = tempfile.TemporaryDirectory.cleanup
        source = affine(9)
        candidate, _ = fold_constants(source)
        fields = ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink",
                  "st_size", "st_mtime_ns", "st_ctime_ns")
        for kind in ("object", "shared"):
            for change in ("inplace", "mode", "regular", "symlink"):
                for boundary in (10.0, 10.001):
                    with self.subTest(kind=kind, change=change, boundary=boundary), \
                            tempfile.TemporaryDirectory() as directory:
                        output = Path(directory) / "result"
                        foreign = Path(directory) / "foreign"
                        state = {"clock": 0.0}
                        cleaned, replaced = [], []

                        def cleanup(temporary):
                            result = real_cleanup(temporary)
                            if Path(temporary.name).name.startswith(".hia-optimized-direct-"):
                                self.assertFalse(Path(temporary.name).exists())
                                cleaned.append(True)
                            return result

                        def close(descriptor):
                            held = os.fstat(descriptor)
                            current = output.lstat() if cleaned and output.exists() else None
                            selected = (current is not None and stat.S_ISREG(held.st_mode)
                                        and (held.st_dev, held.st_ino) == (current.st_dev, current.st_ino))
                            result = real_close(descriptor)
                            if selected:
                                with self.assertRaises(OSError) as failure:
                                    os.fstat(descriptor)
                                self.assertEqual(failure.exception.errno, errno.EBADF)
                                payload = output.read_bytes()
                                self.assertTrue(payload.startswith(b"\x7fELF"))
                                attempts = 1
                                if change == "inplace":
                                    payload += b"\nforeign post-close modification\n"
                                    output.write_bytes(payload)
                                elif change == "mode":
                                    os.chmod(output, stat.S_IMODE(held.st_mode) ^ stat.S_IRGRP)
                                else:
                                    output.unlink()
                                    if change == "symlink":
                                        foreign.write_bytes(payload)
                                        output.symlink_to(foreign)
                                    else:
                                        # Real allocation only: record reuse without
                                        # assuming it or fabricating any stat field.
                                        for attempts in range(1, 65):
                                            output.write_bytes(payload)
                                            os.chmod(output, stat.S_IMODE(held.st_mode))
                                            os.utime(output, ns=(held.st_mtime_ns, held.st_mtime_ns))
                                            info = output.lstat()
                                            if ((info.st_dev, info.st_ino) == (held.st_dev, held.st_ino)
                                                    or attempts == 64):
                                                break
                                            output.unlink()
                                replacement = output.lstat()
                                self.assertNotEqual(
                                    tuple(getattr(replacement, field) for field in fields),
                                    tuple(getattr(held, field) for field in fields))
                                replaced.append((held, replacement, attempts, payload))
                                state["clock"] = boundary
                            return result

                        with patch.object(hia_optimization, "time", types.SimpleNamespace(
                                monotonic=lambda: state["clock"], monotonic_ns=time.monotonic_ns)), \
                                patch.object(os, "close", close), \
                                patch.object(tempfile.TemporaryDirectory, "cleanup", cleanup):
                            with self.assertRaisesRegex(
                                    OptimizationRejected, "E_HIA_OPT_DIRECT_BUDGET: total build deadline exhausted"):
                                build_optimized_direct(
                                    source, candidate, output, timeout_seconds=10.0, kind=kind)
                        self.assertEqual(cleaned, [True])
                        self.assertEqual(len(replaced), 1)
                        held, replacement, attempts, payload = replaced[0]
                        reused = (held.st_dev, held.st_ino) == (replacement.st_dev, replacement.st_ino)
                        with self.subTest(inode_reused=reused, attempts=attempts):
                            current = output.lstat()
                            self.assertEqual(tuple(getattr(current, field) for field in fields),
                                             tuple(getattr(replacement, field) for field in fields))
                            self.assertEqual(output.is_symlink(), change == "symlink")
                            self.assertEqual(output.read_bytes(), payload)
                            if change == "symlink":
                                self.assertEqual(foreign.read_bytes(), payload)



@unittest.skipUnless(_NATIVE, "Linux x86-64, GNU ld and pinned Z3 are required")
class OptimizedDirectScalarCallBuildTests(unittest.TestCase):
    def test_explicit_call_profile_binds_actual_v8_v9_images_and_live_calls(self):
        import _ctypes
        import os
        from contextlib import ExitStack
        from hepta.hia_core_api import build_optimized_core_direct
        from hepta.hia_native_differential import _pin_native_artifact
        from hepta.hia_program_native import compile_program_machine
        from hepta.hia_safe_core import ARTIFACT_OBLIGATIONS, SCALAR_CALL_ARTIFACT_PROFILE, SCALAR_CALL_LAYOUT
        from hepta.hia_safe_core_loaded import validate_loaded_scalar_call_artifact
        for version in (8, 9):
            document = foldable_scalar_calls(version)
            candidate, changes = fold_constants(document)
            self.assertEqual(changes["replacements"], 1)
            actual = {}
            def compile_actual(image, **options):
                actual["object"] = image.object_bytes
                return compile_program_machine(image, **options)
            with self.subTest(version=version), tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / "calls.so"
                with patch("hepta.hia_program_native.compile_program_machine", side_effect=compile_actual):
                    report = build_optimized_core_direct(document, candidate, path, kind="shared",
                        machine_validation="safe-core-scalar-calls")
                proof = report["machine_validation"]
                self.assertNotEqual(report["verification"]["base_sha256"], candidate.sha256)
                self.assertEqual(report["binding"]["machine_validation"], "safe-core-scalar-calls")
                self.assertEqual(proof["profile"], SCALAR_CALL_ARTIFACT_PROFILE)
                self.assertEqual(proof["subject"]["artifact_layout"], SCALAR_CALL_LAYOUT)
                self.assertEqual(proof["subject"]["core_sha256"], candidate.sha256)
                self.assertEqual(proof["subject"]["input_sha256"], candidate.input_sha256)
                self.assertEqual(proof["subject"]["object_sha256"], sha256(actual["object"]).hexdigest())
                self.assertEqual(proof["subject"]["final_image_sha256"], sha256(path.read_bytes()).hexdigest())
                self.assertEqual([(row["name"], row["result"]) for row in proof["obligations"]],
                                 list(ARTIFACT_OBLIGATIONS))
                self.assertFalse(proof["checker"]["producer_reemission_used"])
                self.assertTrue(report["claims"]["independent_final_image_refinement_checked"])
                for claim in ("backend_refinement_proved", "whole_language_soundness_proved",
                              "native_execution_qualified", "loaded_bytes_bound", "fallback_used"):
                    self.assertFalse(report["claims"][claim])
                final, _, fd = _pin_native_artifact(path)
                with ExitStack() as custody:
                    custody.callback(os.close, fd)
                    library = ctypes.CDLL("/proc/self/fd/" + str(fd), mode=os.RTLD_LOCAL | os.RTLD_NOW)
                    custody.callback(_ctypes.dlclose, library._handle)
                    function = library.entry
                    function.argtypes, function.restype = [ctypes.c_uint64], ctypes.c_uint64
                    try:
                        before = validate_loaded_scalar_call_artifact(candidate, actual["object"], final, fd, function)
                        self.assertEqual(before["subject"], proof["subject"])
                        for argument in (0, 1, (1 << 32) - 85, (1 << 32) - 43, (1 << 32) - 1):
                            expected = observe(document, "entry", [argument])[1][0]
                            self.assertEqual(function(argument), expected)
                            self.assertEqual(function(argument | 0xffffffff00000000), expected)
                        after = validate_loaded_scalar_call_artifact(candidate, actual["object"], final, fd, function)
                        self.assertEqual(before["loaded_binding"], after["loaded_binding"])
                        self.assertTrue(after["loaded_binding"]["exact_live_executable_bytes_observed"])
                    finally:
                        del function
                        del library.entry
                with self.assertRaises(OSError):
                    os.fstat(fd)

    def test_four_functions_use_the_original_bounded_call_model(self):
        from tests.test_hia_safe_core_calls import depth_document
        document = depth_document(4)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "depth.so"
            report = build_optimized_direct(document, document, path, kind="shared",
                machine_validation="safe-core-scalar-calls")
            self.assertEqual(report["machine_validation"]["scalar_call_profile"]["functions"],
                             ["fn0", "fn1", "fn2", "fn3"])
            self.assertEqual(report["machine_validation"]["scalar_call_profile"]["expanded_calls"], 3)

    def test_default_and_single_function_modes_do_not_silently_select_calls(self):
        original = foldable_scalar_calls()
        candidate, _ = fold_constants(original)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "default.so"
            report = build_optimized_direct(original, candidate, path, kind="shared")
            self.assertIsNone(report["machine_validation"])
            self.assertEqual(report["binding"]["machine_validation"], "none")
            path.unlink()
            with self.assertRaisesRegex(OptimizationRejected, "exactly one primitive function"):
                build_optimized_direct(original, candidate, path, kind="shared",
                    machine_validation="safe-core")
            self.assertEqual(list(Path(directory).iterdir()), [])
            for mode, kind in (("safe-core-scalar-calls", "object"), (True, "shared"),
                               ("scalar-calls", "shared")):
                with self.subTest(mode=mode, kind=kind), \
                        patch("hepta.hia_program_native.emit_program_machine",
                              side_effect=AssertionError("invalid selection reached emission")), \
                        self.assertRaises(OptimizationRejected):
                    build_optimized_direct(original, candidate, path, kind=kind, machine_validation=mode)
                self.assertEqual(list(Path(directory).iterdir()), [])

    def test_outside_original_call_domain_refuses_without_publication(self):
        from tests.test_hia_safe_core_calls import depth_document
        branching = foldable_scalar_calls()
        branching["functions"][1] = f("helper", [("x", "u32")], ["u32"], [], [
            b("entry", [("x", "u32")], [c("yes", "bool", True)],
              branch("yes", ("left", "x"), ("right", "x"))),
            b("left", [("a", "u32")], [], ret("a")),
            b("right", [("z", "u32")], [], ret("z")),
        ])
        looping = foldable_scalar_calls()
        looping["functions"][1]["blocks"] = [
            b("entry", [("x", "u32")], [], jump("head", "x")),
            b("head", [("n", "u32")], [c("zero", "u32", 0),
              i("compare.eq", ["n", "zero"], [("done", "bool")])],
              branch("done", ("exit", "n"), ("step", "n"))),
            b("step", [("remaining", "u32")], [c("one", "u32", 1),
              i("int.sub.wrap", ["remaining", "one"], [("next", "u32")])], jump("head", "next")),
            b("exit", [("result", "u32")], [], ret("result")),
        ]
        documents = [affine(9), foldable_scalar_calls(9, "i32"), branching,
                     looping, scalar_calls(8), depth_document(5)]
        for document in documents:
            proof = verify_optimization(document, document)
            self.assertEqual(proof["status"], "verified", proof)
            with self.subTest(module=document["module"]), tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / "refused.so"
                with self.assertRaisesRegex(OptimizationRejected, "final-image validation did not qualify"):
                    build_optimized_direct(document, document, path, kind="shared",
                        machine_validation="safe-core-scalar-calls")
                self.assertEqual(list(Path(directory).iterdir()), [])

    def test_wrong_profile_subject_and_obligations_never_publish(self):
        from hepta.hia_safe_core import validate_safe_core_artifact
        original = foldable_scalar_calls()
        candidate, _ = fold_constants(original)
        def profile(report): report["profile"] = "a-different-valid-profile"
        def layout(report): report["subject"]["artifact_layout"] = "a-different-layout"
        def functions(report): report["scalar_call_profile"]["functions"].reverse()
        def missing(report): report["obligations"].pop()
        def unknown(report): report["obligations"][-1]["result"] = "unknown"
        def incomplete(report): report["complete"] = False
        for mutation in (profile, layout, functions, missing, unknown, incomplete):
            def validate_then_change(*args, **options):
                report = validate_safe_core_artifact(*args, **options)
                mutation(report)
                return report
            with self.subTest(change=mutation.__name__), tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / "wrong-proof.so"
                with patch("hepta.hia_safe_core.validate_safe_core_artifact", side_effect=validate_then_change), \
                        self.assertRaisesRegex(OptimizationRejected, "DIRECT_PROOF"):
                    build_optimized_direct(original, candidate, path, kind="shared",
                        machine_validation="safe-core-scalar-calls")
                self.assertEqual(list(Path(directory).iterdir()), [])

    def test_changed_final_bytes_with_a_matching_claimed_digest_still_refuse(self):
        from hepta.hia_program_native import compile_program_machine
        from hepta.hia_safe_core_elf import _ELF, SafeCoreELFRejected
        original = foldable_scalar_calls()
        candidate, _ = fold_constants(original)
        def compile_then_change(image, **options):
            report = compile_program_machine(image, **options)
            path = Path(options["output"])
            final = bytearray(path.read_bytes())
            text = _ELF(bytes(final), 3).section(".text")
            final[text["offset"] + text["size"] - 1] ^= 1
            path.write_bytes(final)
            report["artifact_sha256"] = sha256(final).hexdigest()
            return report
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "changed.so"
            with patch("hepta.hia_program_native.compile_program_machine", side_effect=compile_then_change), \
                    self.assertRaises(SafeCoreELFRejected):
                build_optimized_direct(original, candidate, path, kind="shared",
                    machine_validation="safe-core-scalar-calls")
            self.assertEqual(list(Path(directory).iterdir()), [])

    def test_late_original_model_proof_keeps_the_absolute_build_deadline(self):
        import time
        from hepta.hia_safe_core import validate_safe_core_artifact
        monotonic = time.monotonic
        late = False
        def clock(): return monotonic() + (61 if late else 0)
        def validate_then_expire(*args, **options):
            nonlocal late
            report = validate_safe_core_artifact(*args, **options)
            late = True
            return report
        original = foldable_scalar_calls()
        candidate, _ = fold_constants(original)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "late.so"
            with patch("hepta.hia_optimization.time.monotonic", side_effect=clock), \
                    patch("hepta.hia_safe_core.validate_safe_core_artifact", side_effect=validate_then_expire), \
                    patch("hepta.artifact_publication.publish_verified", side_effect=AssertionError("late publication")), \
                    self.assertRaisesRegex(OptimizationRejected, "DIRECT_BUDGET"):
                build_optimized_direct(original, candidate, path, kind="shared",
                    machine_validation="safe-core-scalar-calls", timeout_seconds=60)
            self.assertEqual(list(Path(directory).iterdir()), [])

    def test_a_changed_callee_cannot_reach_emission(self):
        original = foldable_scalar_calls()
        candidate, _ = fold_constants(original)
        changed = candidate.as_dict()
        changed["functions"][1]["blocks"][0]["ops"][2]["attrs"]["value"] = 43
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "changed-callee.so"
            with patch("hepta.hia_program_native.emit_program_machine", side_effect=AssertionError("unproved emission")), \
                    self.assertRaisesRegex(OptimizationRejected, "NOT_VERIFIED"):
                build_optimized_direct(original, changed, path, kind="shared",
                    machine_validation="safe-core-scalar-calls")
            self.assertEqual(list(Path(directory).iterdir()), [])


@unittest.skipUnless(_NATIVE, "Linux x86-64, GNU ld and pinned Z3 are required")
class OptimizedDirectWord64CallBuildTests(unittest.TestCase):
    """Compose the existing Core relation and borrowed-call ELF model explicitly."""

    def build(self, original, candidate, path, **options):
        return build_optimized_direct(original, candidate, path, kind="shared",
            machine_validation="safe-core-word64-calls",
            foreign_buffer_exports=(("entry", 32),), **options)

    def test_discovery_uses_the_existing_exact_model_without_agent_authority(self):
        from hepta.hia_optimization import optimized_direct_build_profile
        from hepta.hia_safe_core_discovery import borrowed_word64_call_validation_description
        description = optimized_direct_build_profile()
        rows = {row["machine_validation"]: row for row in description["selections"]}
        self.assertEqual(set(rows), {"none", "safe-core", "safe-core-scalar-calls",
                                     "safe-core-word64-calls", "safe-core-checked-shifts"})
        row = rows["safe-core-word64-calls"]
        self.assertEqual(row["model"], borrowed_word64_call_validation_description())
        self.assertEqual(row["required_keyword_argument"], "foreign_buffer_exports")
        self.assertEqual(row["kinds"], ["shared"])
        self.assertTrue(row["independent_final_image_check_required"])
        self.assertEqual(description["default"], "none")
        self.assertFalse(description["selection_by_program_shape"])
        self.assertFalse(description["receipt_grants_execution"])
        row["model"]["limits"]["functions"] = 999
        fresh = optimized_direct_build_profile()
        fresh_rows = {item["machine_validation"]: item for item in fresh["selections"]}
        self.assertEqual(fresh_rows["safe-core-word64-calls"]["model"]["limits"]["functions"], 4)

    def test_changed_word_candidates_bind_all_queries_and_actual_sealed_calls(self):
        import _ctypes
        import os
        from contextlib import ExitStack
        from hepta.hia_core_api import build_optimized_core_direct
        from hepta.hia_native_differential import _pin_native_artifact
        from hepta.native_mapping_identity import verify_loaded_symbols
        from hepta.hia_optimization import RESOURCE_V89_PROFILE
        from hepta.hia_program_native import compile_program_machine
        from hepta.hia_safe_core import ARTIFACT_OBLIGATIONS, WORD64_CALL_ARTIFACT_PROFILE, WORD64_CALL_LAYOUT
        from tests.test_hia_safe_core_word_calls import document
        from tests.test_hia_optimization_v89 import equivalent_literal
        for kind in ("load", "store"):
            for order in ("le", "be"):
                original = document(kind, order, depth=3)
                candidate = equivalent_literal(original)
                actual = {}
                def compile_actual(image, **options):
                    actual["object"] = image.object_bytes
                    return compile_program_machine(image, **options)
                with self.subTest(kind=kind, order=order), tempfile.TemporaryDirectory() as directory:
                    path = Path(directory) / "word-calls.so"
                    with patch("hepta.hia_program_native.compile_program_machine", side_effect=compile_actual):
                        result = build_optimized_core_direct(original, candidate, path, kind="shared",
                            machine_validation="safe-core-word64-calls", foreign_buffer_exports=(("entry", 32),),
                            required_profile=RESOURCE_V89_PROFILE)
                    proof, relation = result["machine_validation"], result["verification"]
                    self.assertEqual(relation["profile"], RESOURCE_V89_PROFILE)
                    self.assertNotEqual(relation["base_sha256"], relation["candidate_sha256"])
                    self.assertEqual(result["binding"]["verification_sha256"], relation["verification_sha256"])
                    self.assertEqual(proof["profile"], WORD64_CALL_ARTIFACT_PROFILE)
                    self.assertEqual(proof["subject"]["artifact_layout"], WORD64_CALL_LAYOUT)
                    self.assertEqual(proof["subject"]["core_sha256"], relation["candidate_sha256"])
                    self.assertEqual(proof["subject"]["input_sha256"], relation["candidate_input_sha256"])
                    self.assertEqual(proof["subject"]["object_sha256"], sha256(actual["object"]).hexdigest())
                    self.assertEqual(proof["subject"]["final_image_sha256"], sha256(path.read_bytes()).hexdigest())
                    self.assertEqual([(r["name"], r["result"]) for r in proof["obligations"]],
                                     list(ARTIFACT_OBLIGATIONS))
                    self.assertEqual(result["binding"]["foreign_buffer_exports"], [["entry", 32]])
                    self.assertEqual(proof["word64_call_profile"]["expanded_calls"], 2)
                    self.assertTrue(proof["claims"]["per_callee_data_permissions_checked"])
                    self.assertFalse(proof["checker"]["producer_reemission_used"])
                    for claim in ("backend_refinement_proved", "whole_language_soundness_proved",
                                  "native_execution_qualified", "loaded_bytes_bound", "fallback_used"):
                        self.assertFalse(result["claims"][claim])
                    final, _, fd = _pin_native_artifact(path)
                    self.assertEqual(sha256(final).hexdigest(), result["binding"]["artifact_sha256"])
                    with ExitStack() as custody:
                        custody.callback(os.close, fd)
                        library = ctypes.CDLL("/proc/self/fd/" + str(fd), mode=os.RTLD_LOCAL | os.RTLD_NOW)
                        custody.callback(_ctypes.dlclose, library._handle)
                        function = library.entry
                        function.argtypes = [ctypes.c_void_p, ctypes.c_uint64, ctypes.c_uint64, ctypes.c_uint64]
                        function.restype = ctypes.c_uint64
                        try:
                            before = verify_loaded_symbols(fd, {"entry": function})
                            self.assertEqual(os.pread(fd, len(final), 0), final)
                            buffer = (ctypes.c_ubyte * 16).from_buffer_copy(bytes(range(16)))
                            value = (int.from_bytes(bytes(buffer)[1:9], "little" if order == "le" else "big")
                                     if kind == "load" else 0xFEDCBA9876543210)
                            self.assertEqual(function(buffer, 16, 1, value), 1 if kind == "load" else 0)
                            expected = (bytes(range(16)) if kind == "load" else
                                        b"\x00" + value.to_bytes(8, "little" if order == "le" else "big") + bytes(range(9, 16)))
                            self.assertEqual(bytes(buffer), expected)
                            self.assertEqual(function(buffer, 33, 1, value), 1 << 32)
                            self.assertEqual(function(None, 1, 0, value), 2 << 32)
                            self.assertEqual(bytes(buffer), expected)
                            self.assertEqual(verify_loaded_symbols(fd, {"entry": function}), before)
                            self.assertEqual(os.pread(fd, len(final), 0), final)
                        finally:
                            del function
                            del library.entry
                    with self.assertRaises(OSError):
                        os.fstat(fd)

    def test_repeated_calls_and_entry_order_use_the_complete_existing_call_graph(self):
        from tests.test_hia_safe_core_word_calls import document, repeated_document
        from tests.test_hia_optimization_v89 import equivalent_literal
        reordered = document("load", "be", depth=4)
        reordered["functions"].reverse()
        for original in (reordered, repeated_document()):
            candidate = equivalent_literal(original)
            with self.subTest(module=original["module"]), tempfile.TemporaryDirectory() as directory:
                result = self.build(original, candidate, Path(directory) / "calls.so")
                call = result["machine_validation"]["word64_call_profile"]
                self.assertEqual(call["functions"], [f["name"] for f in original["functions"]])
                self.assertEqual(call["expanded_calls"], 3)
                self.assertEqual(set(call["call_graph"]), set(call["functions"]))
                self.assertTrue(result["machine_validation"]["claims"]["same_borrowed_range_across_calls_checked"])

    def test_explicit_manifest_is_exact_and_other_modes_never_infer_borrowed_ranges(self):
        from tests.test_hia_safe_core_word_calls import document
        original = document()
        manifests = ((), [], (("entry", True),), (("entry", 0),), (("entry", 1048577),),
                     (("entry", 32), ("helper1", 32)), (["entry", 32],), (("absent", 32),))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "absent.so"
            for manifest in manifests:
                with self.subTest(manifest=manifest), patch("hepta.hia_program_native.emit_program_machine",
                        side_effect=AssertionError("invalid manifest reached emission")), self.assertRaises(OptimizationRejected):
                    build_optimized_direct(original, original, path, kind="shared",
                        machine_validation="safe-core-word64-calls", foreign_buffer_exports=manifest)
                self.assertFalse(path.exists())
            for mode in ("none", "safe-core", "safe-core-scalar-calls"):
                with self.subTest(mode=mode), patch("hepta.hia_program_native.emit_program_machine",
                        side_effect=AssertionError("unselected borrowed emission")), self.assertRaises(OptimizationRejected):
                    build_optimized_direct(original, original, path, kind="shared",
                        machine_validation=mode, foreign_buffer_exports=(("entry", 32),))
            with patch("hepta.hia_program_native.emit_program_machine",
                    side_effect=AssertionError("object-only proof selection")), self.assertRaises(OptimizationRejected):
                build_optimized_direct(original, original, path, kind="object",
                    machine_validation="safe-core-word64-calls", foreign_buffer_exports=(("entry", 32),))

    def test_resource_core_equivalence_does_not_expand_the_finite_machine_domain(self):
        from tests.test_hia_safe_core_word_calls import document
        cases = [document(depth=1), document(depth=5)]
        recursive = document()
        recursive["functions"][1]["blocks"][0]["ops"].insert(0,
            i("call", ["buffer", "offset", "expected"], [("again", "u32")], function="entry"))
        cases.append(recursive)
        dead = document()
        dead["functions"].append(deepcopy(dead["functions"][-1]))
        dead["functions"][-1]["name"] = "unreachable"
        cases.append(dead)
        owned = document()
        for fn in owned["functions"]:
            fn["effects"].append("alloc")
        leaf = owned["functions"][-1]["blocks"][0]
        leaf["ops"][:0] = [c("size", "usize", 8), i("buffer.new", ["size"], [("owned", "buffer")]),
                          i("owner.drop", ["owned"])]
        cases.append(owned)
        branching = document()
        fn = branching["functions"][-1]
        params = [(p["name"], p["type"]) for p in fn["params"]]
        fn["blocks"] = [b("entry", params, [c("yes", "bool", True)],
            branch("yes", ("left", *[p[0] for p in params]), ("right", *[p[0] for p in params]))),
            deepcopy(fn["blocks"][0]), deepcopy(fn["blocks"][0])]
        for block, label in zip(fn["blocks"][1:], ("left", "right")):
            block["id"] = label
            values = block["params"] + [v for op in block["ops"] for v in op["out"]]
            names = {v["name"]: label + "_" + v["name"] for v in values}
            for value in values:
                value["name"] = names[value["name"]]
            for op in block["ops"]:
                op["args"] = [names[n] for n in op["args"]]
            block["term"]["values"] = [names[n] for n in block["term"]["values"]]
        cases.append(branching)
        looping = deepcopy(branching)
        loop_function = looping["functions"][-1]
        entry_params = [(p["name"], p["type"]) for p in loop_function["params"]]
        head_params = [("head_" + name, typ) for name, typ in entry_params]
        head_names = [name for name, _ in head_params]
        left, right = loop_function["blocks"][1:]
        left["term"] = jump("head", *[p["name"] for p in left["params"]])
        loop_function["blocks"] = [
            b("entry", entry_params, [], jump("head", *[name for name, _ in entry_params])),
            b("head", head_params, [c("again", "bool", True)],
              branch("again", ("left", *head_names), ("right", *head_names))),
            left, right,
        ]
        cases.append(looping)
        for index, original in enumerate(cases):
            relation = verify_optimization(original, original)
            self.assertEqual(relation["status"], "verified", (index, relation))
            with self.subTest(case=index), tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / "unsupported.so"
                with patch("hepta.hia_program_native.emit_program_machine",
                           side_effect=AssertionError("unsupported machine domain reached emission")), \
                        self.assertRaisesRegex(OptimizationRejected, "borrowed-word64 source domain"):
                    self.build(original, original, path)
                self.assertEqual(list(Path(directory).iterdir()), [])


    def test_proof_subject_range_call_scope_claims_and_complete_obligations_are_rebound(self):
        from hepta.hia_safe_core import validate_safe_core_artifact
        from tests.test_hia_safe_core_word_calls import document
        original = document("load", "le")
        def extent(r): r["subject"]["foreign_buffer_exports"][0][1] = 31
        def input_identity(r): r["subject"]["input_sha256"] = "0" * 64
        def calls(r): r["word64_call_profile"]["call_graph"]["entry"] = []
        def permission(r): r["word64_call_profile"]["signatures"]["helper1"]["parameter_types"][0] = "mutbuf"
        def claim(r): r["claims"]["returned_borrowed_values_proved"] = True
        def limits(r): r["limits"]["functions"] = 5
        def missing(r): r["obligations"].pop()
        def unknown(r): r["obligations"][-1]["result"] = "unknown"
        def profile(r): r["artifact_input_profile"] = "another-profile"
        for mutation in (extent, input_identity, calls, permission, claim, limits, missing, unknown, profile):
            def validate_then_change(*args, **options):
                result = validate_safe_core_artifact(*args, **options)
                mutation(result)
                return result
            with self.subTest(mutation=mutation.__name__), tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / "wrong.so"
                with patch("hepta.hia_safe_core.validate_safe_core_artifact", side_effect=validate_then_change), \
                        self.assertRaisesRegex(OptimizationRejected, "DIRECT_PROOF"):
                    self.build(original, original, path)
                self.assertEqual(list(Path(directory).iterdir()), [])

    def test_coherent_wrong_word_backend_is_refuted_before_any_publication(self):
        import hepta.hia_program_native as native
        from tests.test_hia_safe_core_word_calls import document
        operation = native._Function.operation
        def wrong_order(function, op):
            if op["op"] == "buffer.load.u64.be":
                op = {**op, "op": "buffer.load.u64.le"}
            return operation(function, op)
        original = document("load", "be")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "wrong-backend.so"
            with patch.object(native._Function, "operation", wrong_order), \
                    self.assertRaisesRegex(OptimizationRejected, "final-image validation") as failed:
                self.build(original, original, path)
            self.assertEqual(failed.exception.__cause__.validation["status"], "refuted")
            self.assertEqual(failed.exception.__cause__.validation["obligations"][-1]["result"], "sat")
            self.assertEqual(list(Path(directory).iterdir()), [])

    def test_rehashed_changed_final_bytes_do_not_substitute_for_the_independent_model(self):
        from hepta.hia_program_native import compile_program_machine
        from hepta.hia_safe_core_elf import _ELF, SafeCoreELFRejected
        from tests.test_hia_safe_core_word_calls import document
        def change_final(image, **options):
            result = compile_program_machine(image, **options)
            path = Path(options["output"])
            final = bytearray(path.read_bytes())
            text = _ELF(bytes(final), 3).section(".text")
            final[text["offset"] + text["size"] - 1] ^= 1
            path.write_bytes(final)
            result["artifact_sha256"] = sha256(final).hexdigest()
            return result
        original = document()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "changed.so"
            with patch("hepta.hia_program_native.compile_program_machine", side_effect=change_final), \
                    self.assertRaises(SafeCoreELFRejected):
                self.build(original, original, path)
            self.assertEqual(list(Path(directory).iterdir()), [])

    def test_unproved_core_and_late_valid_machine_proof_never_publish(self):
        import time
        from hepta.hia_safe_core import validate_safe_core_artifact
        from tests.test_hia_safe_core_word_calls import document
        original = document("store", "le")
        changed = deepcopy(original)
        changed["functions"][-1]["blocks"][0]["ops"][-1]["attrs"]["value"] = 1
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "unproved.so"
            with patch("hepta.hia_program_native.emit_program_machine",
                       side_effect=AssertionError("unproved Core reached emission")), \
                    self.assertRaisesRegex(OptimizationRejected, "NOT_VERIFIED"):
                self.build(original, changed, path)
            with patch("hepta.hia_program_native.emit_program_machine",
                       side_effect=AssertionError("unknown Core reached emission")), \
                    self.assertRaisesRegex(OptimizationRejected, "NOT_VERIFIED"):
                self.build(original, original, path, policy={**DEFAULT_POLICY, "max_obligations": 0})
        monotonic = time.monotonic
        expired = False
        def clock(): return monotonic() + (61 if expired else 0)
        def validate_then_expire(*args, **options):
            nonlocal expired
            result = validate_safe_core_artifact(*args, **options)
            expired = True
            return result
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "late.so"
            with patch("hepta.hia_optimization.time.monotonic", side_effect=clock), \
                    patch("hepta.hia_safe_core.validate_safe_core_artifact", side_effect=validate_then_expire), \
                    patch("hepta.artifact_publication.publish_verified", side_effect=AssertionError("late publication")), \
                    self.assertRaisesRegex(OptimizationRejected, "DIRECT_BUDGET"):
                self.build(original, original, path, timeout_seconds=60)
            self.assertEqual(list(Path(directory).iterdir()), [])


if __name__ == "__main__":
    unittest.main()
