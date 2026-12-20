"""Finite binary64 v10 semantics; exact bit words, no model-quality claims."""
from __future__ import annotations

from copy import deepcopy
from fractions import Fraction
from pathlib import Path
import unittest

from hepta.hia_f64_reference import F64Trap, add_bits, finite_bits, mul_bits
from hepta.hia_program import HIAProgramRejected, execute_program, verify_program
from hepta.hia_program_runtime import HIAProgramTrap
from tests.test_hia_program import b, branch, c, f, i, jump, ret

ROOT = Path(__file__).resolve().parents[1]
SIGN = 1 << 63
MAX_FINITE = 0x7fefffffffffffff
ADD_CASES = (
    (0, SIGN, 0),
    (SIGN, SIGN, SIGN),
    (0x3ff0000000000000, 0xbff0000000000000, 0),
    (0x3ff0000000000000, 0x3ca0000000000000, 0x3ff0000000000000),
    (0x3ff0000000000001, 0x3ca0000000000000, 0x3ff0000000000002),
    (0x3fffffffffffffff, 0x3ca0000000000000, 0x4000000000000000),
    (1, 1, 2),
    (0x000fffffffffffff, 1, 0x0010000000000000),
    (0x0010000000000000, 0x800fffffffffffff, 1),
    (MAX_FINITE, 1, MAX_FINITE),
    (SIGN | 1, 1, 0),
)
MUL_CASES = (
    (0x3ff0000000000000, 0x3ff0000000000000, 0x3ff0000000000000),
    (SIGN, 0x3ff0000000000000, SIGN),
    (SIGN, 0xbff0000000000000, 0),
    (1, 0x3fe0000000000000, 0),
    (3, 0x3fe0000000000000, 2),
    (SIGN | 1, 0x3fe0000000000000, SIGN),
    (0x000fffffffffffff, 0x3ff0000000000000, 0x000fffffffffffff),
    (0x0010000000000000, 0x3fe0000000000000, 0x0008000000000000),
    (0x3ff0000002000000, 0x3feffffffc000000, 0x3ff0000000000000),
    (0x3ff0000000000001, 0x3ff0000000000001, 0x3ff0000000000002),
    (1, MAX_FINITE, 0x3ccfffffffffffff),
)


def exact_value(bits):
    """Independent rational decoding used only by tests."""
    exponent = (bits >> 52) & 2047
    if exponent == 2047:
        raise ValueError("finite oracle input required")
    coefficient = bits & ((1 << 52) - 1)
    power = -1074
    if exponent:
        coefficient += 1 << 52
        power = exponent - 1075
    value = (Fraction(coefficient << power) if power >= 0
             else Fraction(coefficient, 1 << -power))
    return -value if bits & SIGN else value


def nearest_word(value, zero_sign=0):
    """Independent nearest-neighbor search over ordered finite encodings.

    This does not call the production dyadic normalizer or use a host float.
    Binary search finds the two adjacent representable rationals; midpoint
    ties select the encoding with an even low significand bit.
    """
    if value == 0:
        return SIGN if zero_sign else 0
    sign = SIGN if value < 0 else 0
    value = abs(value)
    maximum = exact_value(MAX_FINITE)
    if value > maximum:
        if value - maximum < Fraction(1 << 970):
            return sign | MAX_FINITE
        raise OverflowError("rounds outside finite binary64")
    low, high = 0, MAX_FINITE
    while low < high:
        middle = (low + high + 1) // 2
        if exact_value(middle) <= value:
            low = middle
        else:
            high = middle - 1
    if exact_value(low) == value or low == MAX_FINITE:
        return sign | low
    upper = low + 1
    below, above = value - exact_value(low), exact_value(upper) - value
    chosen = low if below < above or (below == above and low % 2 == 0) else upper
    return sign | chosen


def scalar_program():
    params = [("a", "u64"), ("z", "u64")]
    functions = []
    for name, opcode in (("add", "f64.add.rne.checked"), ("mul", "f64.mul.rne.checked")):
        functions.append(f(name, params, ["u64"], ["trap"], [
            b("entry", params, [
                i("f64.from_bits.checked", ["a"], [("left", "f64")]),
                i("f64.from_bits.checked", ["z"], [("right", "f64")]),
                i(opcode, ["left", "right"], [("number", "f64")]),
                i("f64.to_bits", ["number"], [("bits", "u64")]),
            ], ret("bits"))]))
    functions.append(f("copy", params, ["u64"], ["trap"], [
        b("entry", params, [
            i("f64.from_bits.checked", ["a"], [("number", "f64")]),
            i("f64.to_bits", ["number"], [("bits", "u64")]),
        ], ret("bits"))]))
    return {"schema": "hepta.hia.program.v10", "module": "finite_f64_scalar",
            "exports": ["add", "mul", "copy"], "functions": functions}


def readout_payload(words, features):
    from tools.generate_hia_f64_readout import MAGIC
    if len(words) != 166 or len(features) != 8:
        raise ValueError("fixed test fixture extent")
    return b"".join(word.to_bytes(8, "little") for word in (MAGIC, 166, 8, 10, *words, *features))


def readout_fixtures():
    """Exact synthetic layouts, not checkpoints or held-out evaluations."""
    words = [0] * 166
    features = [nearest_word(Fraction(1 << feature)) for feature in range(8)]
    for feature in range(8):
        for output in range(10):
            words[76 + 10 * feature + output] = nearest_word(Fraction((feature + 1) * (output + 1)))
    for output in range(10):
        words[156 + output] = nearest_word(Fraction(output - 5))
    expected = [nearest_word(Fraction(output - 5 + 1793 * (output + 1))) for output in range(10)]
    fixtures = [("feature_major", readout_payload(words, features), expected)]

    # Bias-first gives ((1 + 2**53) + (-2**53)) == 0; summing the
    # products first and appending the bias would incorrectly give one.
    words = [0] * 166
    words[156] = 0x3ff0000000000000
    words[76] = 0x4340000000000000
    words[86] = 0xc340000000000000
    features = [0x3ff0000000000000] * 8
    fixtures.append(("bias_first", readout_payload(words, features), [0] * 10))

    words = [0] * 166
    words[156] = 0xbff0000000000000
    words[76] = 0x3ff0000002000000
    features = [0x3feffffffc000000] + [0] * 7
    fixtures.append(("no_fma", readout_payload(words, features), [0] * 10))

    words = [0] * 76 + [SIGN] * 90
    features = [0x3ff0000000000000] * 8
    fixtures.append(("negative_zero", readout_payload(words, features), [SIGN] * 10))
    words = [0] * 76 + [1] * 80 + [0] * 10
    fixtures.append(("gradual_underflow", readout_payload(words, features), [8] * 10))
    return fixtures


def readout_vm(payload, output_bytes=80, scratch=b""):
    from hepta.hia_program_runtime import _Machine, _Owner, _View
    from tools.generate_hia_f64_readout import document
    checked = verify_program(document())
    machine = _Machine(checked, 5000, 0, None, 4)
    roots = [_Owner(-1, bytearray(payload)), _Owner(-2, bytearray(b"\xa5" * output_bytes)),
             _Owner(-3, bytearray(scratch))]
    args = [_View(roots[0], False), _View(roots[1], True), _View(roots[2], True)]
    try:
        values = machine.invoke(checked.as_dict()["functions"][0], args)
        status = ("returned", values[0])
    except HIAProgramTrap as error:
        status = ("trapped", error.code)
    return status, tuple(bytes(root.data) for root in roots)


class FiniteF64ReferenceTests(unittest.TestCase):
    def test_finite_words_preserve_every_boundary_and_reject_nonfinite_or_noninteger(self):
        for word in (0, SIGN, 1, SIGN | 1, 0x000fffffffffffff,
                     0x0010000000000000, MAX_FINITE, SIGN | MAX_FINITE):
            self.assertEqual(finite_bits(word), word)
        for word in (0x7ff0000000000000, 0xfff0000000000000,
                     0x7ff0000000000001, 0x7ff8000000000000, 0xfff8000000000001):
            with self.subTest(word=hex(word)), self.assertRaises(F64Trap):
                finite_bits(word)
        for value in (True, False, -1, 1 << 64, "0", None):
            with self.subTest(value=value), self.assertRaises(ValueError):
                finite_bits(value)

    def test_known_add_rounding_zero_subnormal_and_overflow(self):
        for left, right, expected in ADD_CASES:
            with self.subTest(left=hex(left), right=hex(right)):
                self.assertEqual(add_bits(left, right), expected)
        for left, right in ((MAX_FINITE, MAX_FINITE),
                            (SIGN | MAX_FINITE, SIGN | MAX_FINITE),
                            (MAX_FINITE, 0x7c90000000000000)):
            with self.assertRaises(F64Trap):
                add_bits(left, right)

    def test_known_multiply_rounding_underflow_and_no_fma(self):
        for left, right, expected in MUL_CASES:
            with self.subTest(left=hex(left), right=hex(right)):
                self.assertEqual(mul_bits(left, right), expected)
        with self.assertRaises(F64Trap):
            mul_bits(MAX_FINITE, 0x4000000000000000)
        product = mul_bits(0x3ff0000002000000, 0x3feffffffc000000)
        self.assertEqual(add_bits(0xbff0000000000000, product), 0)
        fused_exact = exact_value(0xbff0000000000000) + exact_value(0x3ff0000002000000) * exact_value(0x3feffffffc000000)
        self.assertEqual(nearest_word(fused_exact), 0xbc90000000000000)

    def test_independent_rational_neighbor_oracle_for_fixed_boundary_cross_product(self):
        values = (0, SIGN, 1, SIGN | 3, 0x000fffffffffffff,
                  0x0010000000000000, 0x3fefffffffffffff,
                  0x3ff0000000000001, 0xbff0000000000000, MAX_FINITE)
        for left in values:
            for right in values:
                for name, operation in (("add", add_bits), ("mul", mul_bits)):
                    a, z = exact_value(left), exact_value(right)
                    exact = a + z if name == "add" else a * z
                    zero_sign = ((left >> 63) ^ (right >> 63)) if name == "mul" else int(left == SIGN and right == SIGN)
                    try:
                        expected = nearest_word(exact, zero_sign)
                    except OverflowError:
                        with self.subTest(op=name, left=hex(left), right=hex(right)), self.assertRaises(F64Trap):
                            operation(left, right)
                    else:
                        with self.subTest(op=name, left=hex(left), right=hex(right)):
                            self.assertEqual(operation(left, right), expected)


class FiniteF64CoreTests(unittest.TestCase):
    def test_explicit_v10_catalog_and_all_older_grammars_remain_closed(self):
        from hepta.hia_opcodes import SCALARS, TYPES, opcode_catalog
        from hepta.hia_schema import LATEST_CORE_SCHEMA, supports_feature
        self.assertEqual(LATEST_CORE_SCHEMA, "hepta.hia.program.v9")
        self.assertNotIn("f64", SCALARS)
        self.assertNotIn("f64", TYPES)
        self.assertNotIn("f64", opcode_catalog()["types"])
        selected = opcode_catalog("hepta.hia.program.v10")
        self.assertIn("f64", selected["types"])
        self.assertEqual({row["name"] for row in selected["instructions"] if row["since"] == 10},
                         {"f64.from_bits.checked", "f64.to_bits", "f64.add.rne.checked", "f64.mul.rne.checked"})
        for version in range(1, 10):
            schema = "hepta.hia.program.v" + str(version)
            self.assertFalse(supports_feature(schema, "finite_f64"))
            changed = scalar_program()
            changed["schema"] = schema
            with self.subTest(schema=schema), self.assertRaises(HIAProgramRejected):
                verify_program(changed)
            # Even an unused private declaration cannot smuggle in a new type.
            doc = {"schema": schema, "module": "old_private", "exports": [],
                   "functions": [f("hidden", [("x", "f64")], ["f64"], [], [
                       b("entry", [("x", "f64")], [], ret("x"))])]}
            with self.subTest(schema=schema, unused=True), self.assertRaises(HIAProgramRejected):
                verify_program(doc)

    def test_native_profile_never_falls_back_from_a_selected_classic_lowering_owner(self):
        from types import SimpleNamespace
        from unittest.mock import Mock, patch
        from hepta import hia_program_native as native
        selected = "hepta.hia_core_lowering_selection.selected_core_lowering"
        parent = SimpleNamespace(document={"schema": "hepta.hia.program.v10"})
        owner = Mock()
        with patch(selected, return_value=owner):
            with self.assertRaisesRegex(native.HIAProgramNativeRejected, "no finite-F64 profile"):
                native._Function.__new__(native._Function, parent, None, 0)
        owner.function_class.assert_not_called()
        with patch(selected, return_value=None):
            self.assertIs(type(native._Function.__new__(native._Function, parent, None, 0)),
                          native._FiniteF64Function)
            parent.document = {"schema": "hepta.hia.program.v9"}
            self.assertIs(type(native._Function.__new__(native._Function, parent, None, 0)),
                          native._Function)

    def test_no_implicit_cast_literal_mixed_arithmetic_or_public_f64_abi(self):
        doc = scalar_program()
        mutations = []
        bad = deepcopy(doc); bad["functions"][0]["blocks"][0]["ops"][2]["args"][1] = "z"; mutations.append(bad)
        bad = deepcopy(doc); bad["functions"][0]["blocks"][0]["ops"][0] = i("int.cast", ["a"], [("left", "f64")], mode="wrap"); mutations.append(bad)
        bad = deepcopy(doc); bad["functions"][0]["blocks"][0]["ops"][0] = c("left", "f64", 0); mutations.append(bad)
        bad = deepcopy(doc); bad["functions"][0]["effects"] = []; mutations.append(bad)
        for changed in mutations:
            with self.assertRaises(HIAProgramRejected):
                verify_program(changed)
        for typ in ("f64", "u64"):
            doc = {"schema": "hepta.hia.program.v10", "module": "closed_abi", "exports": ["bad"],
                   "functions": [f("bad", [("x", "f64")], [typ], [], [
                       b("entry", [("x", "f64")],
                         [] if typ == "f64" else [i("f64.to_bits", ["x"], [("word", "u64")])],
                         ret("x" if typ == "f64" else "word"))])]}
            with self.assertRaises(HIAProgramRejected):
                verify_program(doc)

    def test_vm_results_and_original_overflow_observation(self):
        program = scalar_program()
        for name, cases in (("add", ADD_CASES), ("mul", MUL_CASES)):
            for left, right, expected in cases:
                observed = execute_program(program, name, [left, right])
                self.assertEqual(observed["result"], expected)
                self.assertEqual(observed["status"], "returned")
                self.assertEqual(observed["resources"]["live_owners"], 0)
        for name, args in (("copy", [0x7ff0000000000001, 0]),
                           ("add", [MAX_FINITE, MAX_FINITE]),
                           ("mul", [MAX_FINITE, 0x4000000000000000])):
            with self.assertRaises(HIAProgramTrap) as trapped:
                execute_program(program, name, args)
            self.assertEqual(trapped.exception.code, "overflow")
            self.assertEqual(trapped.exception.report["status"], "trapped")

    def test_f64_internal_calls_and_cfg_edges_do_not_create_capabilities(self):
        params = [("a", "u64"), ("z", "u64"), ("flag", "bool")]
        helper_params = [("x", "f64"), ("y", "f64")]
        document = {"schema": "hepta.hia.program.v10", "module": "typed_edges",
                    "exports": ["entry"], "functions": [
            f("entry", params, ["u64"], ["trap"], [
                b("start", params, [
                    i("f64.from_bits.checked", ["a"], [("left", "f64")]),
                    i("f64.from_bits.checked", ["z"], [("right", "f64")]),
                ], branch("flag", ("yes", "left", "right"), ("no", "right", "left"))),
                b("yes", [("yl", "f64"), ("yr", "f64")], [
                    i("call", ["yl", "yr"], [("result_y", "f64")], function="helper"),
                    i("f64.to_bits", ["result_y"], [("word_y", "u64")]),
                ], ret("word_y")),
                b("no", [("nl", "f64"), ("nr", "f64")], [
                    i("call", ["nl", "nr"], [("result_n", "f64")], function="helper"),
                    i("f64.to_bits", ["result_n"], [("word_n", "u64")]),
                ], ret("word_n")),
            ]),
            f("helper", helper_params, ["f64"], ["trap"], [
                b("start", helper_params, [
                    i("f64.add.rne.checked", ["x", "y"], [("sum", "f64")]),
                ], ret("sum"))])]}
        for flag in (True, False):
            self.assertEqual(execute_program(document, "entry",
                [0x3ff0000000000000, 0x3ff0000000000000, flag])["result"], 0x4000000000000000)

    def test_v10_resource_reports_have_distinct_scope_and_exclude_owned_heap(self):
        from hepta.hia_static_budget import (HIAStaticBudgetRejected, analyze_static_budget,
            qualify_bounded_resources, qualify_vm_call_depth)
        doc = scalar_program()
        call = qualify_vm_call_depth(doc, max_call_depth=4)
        self.assertEqual(call["schema"], "hepta.hia.vm-call-depth-budget.v4")
        self.assertFalse(call["claims"]["allocator_interactions_bounded"])
        events = analyze_static_budget(doc, max_live_heap_bytes=0)
        self.assertEqual(events["schema"], "hepta.hia.static-budget.v5")
        self.assertTrue(all(row["max_live_heap_bytes"] == 0 for row in events["functions"]))
        composed = qualify_bounded_resources(doc, limits={"max_allocator_interactions": 0,
            "max_vm_ticks": 64, "max_call_depth": 4, "max_live_heap_bytes": 0})
        self.assertEqual(composed["schema"], "hepta.hia.bounded-resources.v2")
        owned = deepcopy(doc)
        owned["functions"].append(f("hidden_owner", [("owner", "buffer")], [], ["alloc"], [
            b("entry", [("owner", "buffer")], [i("owner.drop", ["owner"])], ret())]))
        with self.assertRaises(HIAStaticBudgetRejected):
            analyze_static_budget(owned)

    def test_readout_author_and_all_five_exact_layout_cases(self):
        from hepta.hia_agent_assembly import render_assembly
        from tools.generate_hia_f64_readout import document, OUTPUT_PATH
        self.assertEqual(render_assembly(document()).encode(), OUTPUT_PATH.read_bytes())
        for name, payload, expected in readout_fixtures():
            with self.subTest(name=name):
                status, buffers = readout_vm(payload)
                self.assertEqual(status, ("returned", 0))
                self.assertEqual(buffers[0], payload)
                self.assertEqual(buffers[1], b"".join(x.to_bytes(8, "little") for x in expected))
                self.assertEqual(buffers[2], b"")

    def test_readout_refuses_sizes_header_nonfinite_core_and_late_overflow_before_writes(self):
        payload = readout_fixtures()[0][1]
        for source, output_size, scratch in ((payload[:-1], 80, b""), (payload + b"x", 80, b""),
                                             (payload, 79, b""), (payload, 81, b""), (payload, 80, b"x")):
            status, buffers = readout_vm(source, output_size, scratch)
            self.assertEqual(status, ("returned", 1))
            self.assertEqual(buffers, (source, b"\xa5" * output_size, scratch))
        for offset in (0, 8, 16, 24):
            changed = bytearray(payload); changed[offset] ^= 1
            status, buffers = readout_vm(bytes(changed))
            self.assertEqual(status, ("returned", 2))
            self.assertEqual(buffers[1], b"\xa5" * 80)
        words, features = [0] * 166, [0x3ff0000000000000] * 8
        words[0] = 0x7ff8000000000001  # protected core is still validated
        status, buffers = readout_vm(readout_payload(words, features))
        self.assertEqual(status, ("trapped", "overflow"))
        self.assertEqual(buffers[1], b"\xa5" * 80)
        words[0] = 0
        words[76 + 9] = MAX_FINITE
        words[156 + 9] = MAX_FINITE
        status, buffers = readout_vm(readout_payload(words, features))
        self.assertEqual(status, ("trapped", "overflow"))
        self.assertEqual(buffers[1], b"\xa5" * 80)


if __name__ == "__main__":
    unittest.main()
