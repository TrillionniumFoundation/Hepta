"""Primitive v11 div/sqrt controls; no full HCSN or quality claim."""
from __future__ import annotations

from copy import deepcopy
import unittest

from hepta.hia_f64_reference import F64Trap, div_bits, sqrt_bits
from hepta.hia_program import HIAProgramRejected, execute_program, verify_program
from hepta.hia_program_runtime import HIAProgramTrap
from tests.test_hia_finite_f64 import SIGN, MAX_FINITE, exact_value, nearest_word
from tests.test_hia_program import b, f, i, ret

DIV_CASES = (
    (0, 0x3ff0000000000000, 0),
    (SIGN, 0x3ff0000000000000, SIGN),
    (SIGN, 0xbff0000000000000, 0),
    (0x3ff0000000000000, 0x3ff0000000000000, 0x3ff0000000000000),
    (0x3ff0000000000000, 0x4000000000000000, 0x3fe0000000000000),
    (0xbff0000000000000, 0x4000000000000000, 0xbfe0000000000000),
    (1, 0x4000000000000000, 0),
    (3, 0x4000000000000000, 2),
    (SIGN | 1, 0x4000000000000000, SIGN),
    (0x0010000000000000, 0x4000000000000000, 0x0008000000000000),
    (0x3ff0000000000000, 0x4008000000000000, 0x3fd5555555555555),
    (MAX_FINITE, 0x3ff0000000000000, MAX_FINITE),
)
SQRT_CASES = (
    (0, 0), (SIGN, SIGN),
    (0x3ff0000000000000, 0x3ff0000000000000),
    (0x4010000000000000, 0x4000000000000000),
    (0x3fd0000000000000, 0x3fe0000000000000),
    (1, 0x1e60000000000000),
    (0x0010000000000000, 0x2000000000000000),
    (0x4000000000000000, 0x3ff6a09e667f3bcd),
    (0x4022000000000000, 0x4008000000000000),
    (0x3fe0000000000000, 0x3fe6a09e667f3bcd),
)


def sqrt_neighbor_oracle(word):
    """Independent ordered-word search by exact rational squared midpoints."""
    value = exact_value(word)
    if value == 0:
        return word
    if value < 0:
        raise ValueError("negative square-root domain")
    low, high = 0, MAX_FINITE
    while low < high:
        middle = (low + high + 1) // 2
        candidate = exact_value(middle)
        if candidate * candidate <= value:
            low = middle
        else:
            high = middle - 1
    lower = exact_value(low)
    if lower * lower == value:
        return low
    upper = low + 1
    midpoint = (lower + exact_value(upper)) / 2
    squared = midpoint * midpoint
    return low if value < squared or (value == squared and low % 2 == 0) else upper


def scalar_program():
    params = [("a", "u64"), ("z", "u64")]
    functions = []
    for name, opcode in (("div", "f64.div.rne.checked"), ("sqrt", "f64.sqrt.rne.checked")):
        operations = [i("f64.from_bits.checked", ["a"], [("left", "f64")])]
        arguments = ["left"]
        if name == "div":
            operations.append(i("f64.from_bits.checked", ["z"], [("right", "f64")]))
            arguments.append("right")
        operations += [i(opcode, arguments, [("number", "f64")]),
                       i("f64.to_bits", ["number"], [("bits", "u64")])]
        functions.append(f(name, params, ["u64"], ["trap"],
                           [b("entry", params, operations, ret("bits"))]))
    return {"schema": "hepta.hia.program.v11", "module": "finite_f64_divsqrt_scalar",
            "exports": ["div", "sqrt"], "functions": functions}


class FiniteF64DivSqrtTests(unittest.TestCase):
    def test_schema_separation_and_resource_profiles(self):
        from hepta.hia_opcodes import opcode_catalog
        from hepta.hia_schema import LATEST_CORE_SCHEMA
        from hepta.hia_static_budget import (analyze_static_budget,
            qualify_bounded_resources, qualify_vm_call_depth)
        self.assertEqual(LATEST_CORE_SCHEMA, "hepta.hia.program.v9")
        added = {"f64.div.rne.checked", "f64.sqrt.rne.checked"}
        self.assertEqual({r["name"] for r in opcode_catalog("hepta.hia.program.v11")["instructions"]
                          if r["since"] == 11}, added)
        for version in range(1, 11):
            schema = "hepta.hia.program.v" + str(version)
            self.assertTrue(added.isdisjoint(r["name"] for r in opcode_catalog(schema)["instructions"]))
            invalid = scalar_program(); invalid["schema"] = schema
            with self.subTest(schema=schema), self.assertRaises(HIAProgramRejected):
                verify_program(invalid)
        doc = scalar_program()
        self.assertEqual(qualify_vm_call_depth(doc, max_call_depth=4)["schema"],
                         "hepta.hia.vm-call-depth-budget.v5")
        self.assertEqual(analyze_static_budget(doc, max_live_heap_bytes=0)["schema"],
                         "hepta.hia.static-budget.v6")
        limits = {"max_allocator_interactions": 0,
                  "max_vm_ticks": 64, "max_call_depth": 4, "max_live_heap_bytes": 0}
        composed = qualify_bounded_resources(doc, limits=limits)
        self.assertEqual(composed["schema"], "hepta.hia.bounded-resources.v3")
        self.assertEqual(composed["limits"], limits)
        self.assertEqual({row["function"]: row["max_live_heap_bytes"]
                          for row in composed["exports"]}, {"div": 0, "sqrt": 0})
        events = analyze_static_budget(doc, max_live_heap_bytes=0)
        event_rows = {row["function"]: row for row in events["functions"]}
        for row in composed["exports"]:
            for key in ("max_allocator_interactions", "max_vm_ticks", "max_call_depth",
                        "max_live_heap_bytes"):
                self.assertEqual(row[key], event_rows[row["function"]][key])
        self.assertFalse(composed["claims"]["process_rss_or_native_stack_bytes_bounded"])
        self.assertFalse(composed["claims"]["source_to_core_or_native_backend_refinement_proved"])

        # The composed finite profile must not widen the standalone legacy heap
        # analyzer, hide an uncalled owner, or ignore a caller's smaller budget.
        from hepta.hia_heap_bound import HIAHeapBoundRejected, analyze_constant_live_heap
        from hepta.hia_static_budget import HIAStaticBudgetRejected
        with self.assertRaises(HIAHeapBoundRejected):
            analyze_constant_live_heap(doc)
        with self.assertRaises(HIAStaticBudgetRejected) as raised:
            qualify_bounded_resources(doc, limits={**limits, "max_vm_ticks": 1})
        self.assertEqual(raised.exception.code, "E_HIA_BUDGET_EXCEEDED")
        for bad_limit in (False, -1):
            with self.subTest(payload_limit=bad_limit), self.assertRaises(HIAStaticBudgetRejected) as raised:
                qualify_bounded_resources(doc, limits={**limits, "max_live_heap_bytes": bad_limit})
            self.assertEqual(raised.exception.code, "E_HIA_BUDGET_POLICY")

        hidden_functions = (
            f("hidden_owner", [("owner", "buffer")], ["buffer"], [], [
                b("entry", [("owner", "buffer")], [], ret("owner"))]),
            f("hidden_allocator", [], [], ["alloc", "trap"], [
                b("entry", [], [
                    i("const", out=[("size", "usize")], value=0),
                    i("buffer.new", ["size"], [("owner", "buffer")]),
                    i("owner.drop", ["owner"]),
                ], ret())]),
        )
        for hidden in hidden_functions:
            forbidden = deepcopy(doc)
            forbidden["functions"].append(hidden)
            verify_program(forbidden)  # valid Core is still outside this profile
            with self.subTest(hidden=hidden["name"]), self.assertRaises(HIAStaticBudgetRejected) as raised:
                qualify_bounded_resources(forbidden, limits=limits)
            self.assertEqual(raised.exception.code, "E_HIA_BUDGET_PROFILE")
        future = deepcopy(doc); future["schema"] = "hepta.hia.program.v12"
        with self.assertRaises(HIAProgramRejected):
            qualify_bounded_resources(future, limits=limits)

    def test_fixed_division_bits_and_domain_refusal(self):
        for a, z, expected in DIV_CASES:
            with self.subTest(a=hex(a), z=hex(z)):
                self.assertEqual(div_bits(a, z), expected)
        for a, z in ((0, 0), (0x3ff0000000000000, SIGN), (MAX_FINITE, 0x3fe0000000000000),
                     (0x7ff0000000000000, 0x3ff0000000000000),
                     (0x3ff0000000000000, 0x7ff8000000000001)):
            with self.subTest(a=hex(a), z=hex(z)), self.assertRaises(F64Trap):
                div_bits(a, z)

    def test_fixed_square_root_bits_and_domain_refusal(self):
        for word, expected in SQRT_CASES:
            with self.subTest(word=hex(word)):
                self.assertEqual(sqrt_bits(word), expected)
        for word in (SIGN | 1, 0xbff0000000000000, 0x7ff0000000000000, 0x7ff8000000000001):
            with self.subTest(word=hex(word)), self.assertRaises(F64Trap):
                sqrt_bits(word)

    def test_independent_rational_neighbors(self):
        values = (0, SIGN, 1, SIGN | 3, 0x000fffffffffffff, 0x0010000000000000,
                  0x3fefffffffffffff, 0x3ff0000000000001, 0xbff0000000000000, MAX_FINITE)
        for a in values:
            for z in values:
                if exact_value(z) == 0:
                    continue
                exact = exact_value(a) / exact_value(z)
                try:
                    expected = nearest_word(exact, (a >> 63) ^ (z >> 63))
                except OverflowError:
                    with self.subTest(a=hex(a), z=hex(z)), self.assertRaises(F64Trap):
                        div_bits(a, z)
                else:
                    with self.subTest(a=hex(a), z=hex(z)):
                        self.assertEqual(div_bits(a, z), expected)
        positives = sorted({word & ~SIGN for word in values}
                           | {word for word, _ in SQRT_CASES if word != SIGN}
                           | {0x3ff0000000000000, 0x3ff0000000000002, MAX_FINITE - 1})
        for word in positives:
            with self.subTest(sqrt=hex(word)):
                self.assertEqual(sqrt_bits(word), sqrt_neighbor_oracle(word))

    def test_vm_results_arity_effects_and_original_trap_category(self):
        doc = scalar_program()
        for a, z, expected in DIV_CASES:
            self.assertEqual(execute_program(doc, "div", [a, z])["result"], expected)
        for word, expected in SQRT_CASES:
            self.assertEqual(execute_program(doc, "sqrt", [word, 0])["result"], expected)
        for name, args in (("div", [0x3ff0000000000000, 0]),
                           ("div", [MAX_FINITE, 0x3fe0000000000000]),
                           ("sqrt", [0xbff0000000000000, 0])):
            with self.assertRaises(HIAProgramTrap) as trapped:
                execute_program(doc, name, args)
            self.assertEqual(trapped.exception.code, "overflow")
        bad = deepcopy(doc); bad["functions"][1]["blocks"][0]["ops"][1]["args"].append("left")
        with self.assertRaises(HIAProgramRejected):
            verify_program(bad)
        for opcode, args in (("f64.div.rne.checked", ["x", "x"]),
                             ("f64.sqrt.rne.checked", ["x"])):
            params = [("x", "f64")]
            private = {"schema": "hepta.hia.program.v11", "module": "private_effect",
                       "exports": [], "functions": [f("hidden", params, ["f64"], ["trap"], [
                           b("entry", params, [i(opcode, args, [("number", "f64")])], ret("number"))])]}
            verify_program(private)
            private["functions"][0]["effects"] = []
            with self.subTest(opcode=opcode), self.assertRaises(HIAProgramRejected):
                verify_program(private)


if __name__ == "__main__":
    unittest.main()
