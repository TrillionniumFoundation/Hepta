"""Explicit address arithmetic, closed byte semantics and actual full-RAX checks."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from shutil import which
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_program import verify_program
from hepta.hia_safe_core import (
    LEAF_IMMEDIATE_POLICY, LEAF_SCALED_ADDRESS_POLICY,
    LEAF_SCALED_ADDRESS_ARTIFACT_PROFILE, SafeCoreRejected,
    _leaf_machine_profile, validate_safe_core_artifact,
)
from hepta.hia_safe_core_leaf_elf import LEAF_LAYOUT
from hepta.hia_safe_core_x64 import SafeCoreMachineRejected, decode
from hepta.hia_scalar_leaf import (
    PLAN_SCHEMA_V2, PROFILE_V2, PLAN_SCHEMA_V3, PROFILE_V3,
    ScalarLeafRejected, build_verified_scalar_leaf, emit_scalar_leaf,
)
from tests.test_hia_scalar_leaf import AVAILABLE, scalar_core
from tests import test_hia_scalar_leaf_immediates as immediate_controls

immediate_plan = immediate_controls.immediate_plan


def scaled_plan(core, mapping, *, constants, operations):
    plan = immediate_plan(core, mapping, constants=constants, operations=operations)
    plan.update(schema=PLAN_SCHEMA_V3, profile=PROFILE_V3)
    return plan


def multiplication(factor=5, mapping=None):
    core, original = scalar_core("int.mul.wrap", factor)
    plan = scaled_plan(core, original if mapping is None else mapping,
                       constants={"factor": "embedded_only"},
                       operations={"answer": "rhs_scale_lea"})
    return core, plan


def quadratic():
    core, _ = scalar_core()
    core["module"] = "scaled_address_controls"
    block = core["functions"][0]["blocks"][0]
    rows = [
        ("int.mul.wrap", "square", ["x", "x"], {}),
        ("int.add.wrap", "sum", ["square", "x"], {}),
        ("const", "factor", [], {"value": 5}),
        ("int.mul.wrap", "product", ["sum", "factor"], {}),
        ("const", "bias", [], {"value": 7}),
        ("int.add.wrap", "answer", ["product", "bias"], {}),
    ]
    block["ops"] = [{"op": op, "out": [{"name": out, "type": "u8"}],
                     "args": args, "attrs": attrs} for op, out, args, attrs in rows]
    mapping = {"x": "r8", "square": "r9", "sum": "rdx", "factor": "r8",
               "product": "r9", "bias": "r8", "answer": "rdx"}
    plan = scaled_plan(core, mapping, constants={"factor": "embedded_only", "bias": "embedded_only"},
                       operations={"square": "register", "sum": "sum_lea",
                                   "product": "rhs_scale_lea", "answer": "rhs_simm8"})
    return core, plan


class ScalarLeafScaledAddressAdmissionTests(unittest.TestCase):
    def test_existing_register_forms_keep_identical_bytes(self):
        core, mapping = scalar_core("int.mul.wrap", 5)
        old = immediate_plan(core, mapping)
        new = deepcopy(old)
        new.update(schema=PLAN_SCHEMA_V3, profile=PROFILE_V3)
        before = emit_scalar_leaf(core, machine_plan=old)
        after = emit_scalar_leaf(core, machine_plan=new)
        self.assertEqual(before.text_bytes, after.text_bytes)
        self.assertEqual(before.object_bytes, after.object_bytes)
        self.assertFalse(any(i.op == "lea_scaled" for i in
                             decode(after.text_bytes, leaf_scaled_lea_forms=True).values()))
        self.assertEqual(after.profile, PROFILE_V3)
        self.assertEqual(after.scalar_instruction_profile, LEAF_SCALED_ADDRESS_POLICY)

    def test_three_multipliers_use_selected_exact_golden_encodings(self):
        for factor, encoded in ((3, "4b8d1440"), (5, "4b8d1480"), (9, "4b8d14c0")):
            with self.subTest(factor=factor):
                core, plan = multiplication(factor)
                image = emit_scalar_leaf(core, machine_plan=plan)
                expected = bytes.fromhex("4989f8" + encoded + "4889d04881e0ff000000c3")
                self.assertEqual(image.text_bytes, expected)
                instructions = list(decode(image.text_bytes, leaf_scaled_lea_forms=True).values())
                self.assertEqual(sum(i.op == "lea_scaled" for i in instructions), 1)
                self.assertFalse(any(i.op in {"imm", "imul"} for i in instructions))

    def test_explicit_physical_register_choices_are_honored(self):
        cases = [
            ({"x": "r9", "factor": "r8", "answer": "rdx"}, "4b8d1489", (2, 9, 9, 4)),
            ({"x": "rdx", "factor": "r9", "answer": "r8"}, "4c8d0492", (8, 2, 2, 4)),
            ({"x": "r8", "factor": "rdx", "answer": "r9"}, "4f8d0c80", (9, 8, 8, 4)),
        ]
        for mapping, encoded, operands in cases:
            with self.subTest(mapping=mapping):
                core, plan = multiplication(mapping=mapping)
                image = emit_scalar_leaf(core, machine_plan=plan)
                self.assertEqual(image.text_bytes[3:7], bytes.fromhex(encoded))
                self.assertEqual(decode(image.text_bytes, leaf_scaled_lea_forms=True)[3].args, operands)

    def test_new_forms_require_v3_and_exact_core_operations(self):
        core, plan = multiplication()
        old = deepcopy(plan)
        old.update(schema=PLAN_SCHEMA_V2, profile=PROFILE_V2)
        with self.assertRaises(ScalarLeafRejected):
            emit_scalar_leaf(core, machine_plan=old)
        for factor in (0, 1, 2, 4, 8, 13, 127, 255):
            with self.subTest(factor=factor), self.assertRaises(ScalarLeafRejected):
                bad_core, bad_plan = multiplication(factor)
                emit_scalar_leaf(bad_core, machine_plan=bad_plan)
        for operation in ("int.sub.wrap", "bit.xor", "int.add.wrap"):
            bad_core, mapping = scalar_core(operation, 5)
            bad_plan = scaled_plan(bad_core, mapping, constants={"factor": "embedded_only"},
                                   operations={"answer": "rhs_scale_lea"})
            with self.subTest(operation=operation), self.assertRaises(ScalarLeafRejected):
                emit_scalar_leaf(bad_core, machine_plan=bad_plan)
        wrong_sum = deepcopy(plan)
        wrong_sum["operation_forms"]["answer"] = "sum_lea"
        with self.assertRaises(ScalarLeafRejected):
            emit_scalar_leaf(core, machine_plan=wrong_sum)

    def test_embedded_constants_cannot_feed_a_register_sum(self):
        core, mapping = scalar_core("int.add.wrap", 5)
        plan = scaled_plan(core, mapping, constants={"factor": "embedded_only"},
                           operations={"answer": "sum_lea"})
        with self.assertRaisesRegex(ScalarLeafRejected, "every embedded constant use"):
            emit_scalar_leaf(core, machine_plan=plan)
        plan["constant_forms"]["factor"] = "materialize64"
        image = emit_scalar_leaf(core, machine_plan=plan)
        rows = list(decode(image.text_bytes, leaf_scaled_lea_forms=True).values())
        self.assertEqual(sum(i.op == "imm" for i in rows), 1)
        self.assertEqual(sum(i.op == "lea_scaled" for i in rows), 1)

    def test_complete_mapping_and_inclusive_lifetimes_are_unchanged(self):
        core, plan = multiplication()
        invalid = []
        missing = deepcopy(plan); missing["value_registers"].pop("factor"); invalid.append(missing)
        alias = deepcopy(plan); alias["value_registers"]["answer"] = "r8"; invalid.append(alias)
        unbound = deepcopy(plan); unbound["core_sha256"] = "0" * 64; invalid.append(unbound)
        unknown = deepcopy(plan); unknown["choose_fastest"] = True; invalid.append(unknown)
        for wrong in invalid:
            with self.subTest(plan=wrong), self.assertRaises(ScalarLeafRejected):
                emit_scalar_leaf(core, machine_plan=wrong)


class ScalarLeafScaledAddressDecoderTests(unittest.TestCase):
    def test_independent_golden_sib_decoding_includes_aliases(self):
        cases = {
            "4b8d1440": (2, 8, 8, 2), "4b8d1489": (2, 9, 9, 4),
            "4c8d0492": (8, 2, 2, 4), "4f8d0c80": (9, 8, 8, 4),
            "4f8d0489": (8, 9, 9, 4), "4d8d0c10": (9, 8, 2, 1),
            "4f8d0480": (8, 8, 8, 4),
        }
        for text, operands in cases.items():
            with self.subTest(text=text):
                instruction = decode(bytes.fromhex(text), leaf_scaled_lea_forms=True)[0]
                self.assertEqual((instruction.op, instruction.args, instruction.size),
                                 ("lea_scaled", operands, 4))

    def test_ordinary_and_other_explicit_profiles_stay_closed(self):
        raw = bytes.fromhex("4b8d1480")
        for arguments in ({}, {"selfhost_scalar_forms": True}, {"word_memory_forms": True},
                          {"leaf_scaled_lea_forms": 1},
                          {"leaf_scaled_lea_forms": True, "word_memory_forms": True},
                          {"leaf_scaled_lea_forms": True, "selfhost_scalar_forms": True}):
            with self.subTest(arguments=arguments), self.assertRaises(SafeCoreMachineRejected):
                decode(raw, **arguments)

    def test_unreviewed_width_address_memory_and_truncation_are_rejected(self):
        variants = ["8d1480", "438d1480", "674b8d1480", "664b8d1480", "f04b8d1480",
                    "4b8bd480", "4b89d0", "4b8dd0", "4b8d548000", "4b8d948000000000",
                    "488d1424", "488d1425", "488d1445", "4b8d2480"]
        variants += ["4b8d1480"[:length] for length in (0, 2, 4, 6)]
        for raw in variants:
            with self.subTest(raw=raw), self.assertRaises(SafeCoreMachineRejected):
                decode(bytes.fromhex(raw), leaf_scaled_lea_forms=True)

    def test_leaf_policy_checks_all_scaled_operands_before_membership(self):
        trailer = {
            4: SimpleNamespace(op="immediate_alu", args=("and", 0, 255)),
            11: SimpleNamespace(op="ret", args=()),
        }
        for operands in ((2, 8, 8, 4), (2, 8, 8, 3), (2, 8, [], 4),
                         (True, 8, 8, 4), (2, 8, 8, True), [2, 8, 8, 4]):
            machine = SimpleNamespace(code={0: SimpleNamespace(op="lea_scaled", args=operands), **trailer})
            if operands == (2, 8, 8, 4):
                _leaf_machine_profile(machine, {"text": b""}, scalar_instruction_profile=LEAF_SCALED_ADDRESS_POLICY)
            else:
                with self.assertRaises(SafeCoreRejected):
                    _leaf_machine_profile(machine, {"text": b""}, scalar_instruction_profile=LEAF_SCALED_ADDRESS_POLICY)
            with self.assertRaises(SafeCoreRejected):
                _leaf_machine_profile(machine, {"text": b""}, scalar_instruction_profile=LEAF_IMMEDIATE_POLICY)


@unittest.skipUnless(AVAILABLE, "Linux x86-64, GNU ld and pinned Z3 are required")
class ScalarLeafScaledAddressActualTests(unittest.TestCase):
    loaded = immediate_controls.ScalarLeafImmediateActualTests.loaded

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="hia-scaled-address-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def assert_validation(self, validation, queries):
        self.assertTrue(validation["ok"] and validation["complete"])
        self.assertEqual(validation["profile"], LEAF_SCALED_ADDRESS_ARTIFACT_PROFILE)
        self.assertEqual(validation["artifact_input_profile"], LEAF_SCALED_ADDRESS_ARTIFACT_PROFILE)
        self.assertEqual(validation["subject"]["scalar_instruction_profile"], LEAF_SCALED_ADDRESS_POLICY)
        self.assertEqual([r["result"] for r in validation["obligations"]],
                         ["sat", "unsat", "unsat", "unsat", "unsat"])
        self.assertEqual(validation["model_counts"]["maximum_observed_stack_bytes"], 0)
        self.assertEqual(validation["image_binding"]["relocations"], [])
        self.assertEqual(validation["image_binding"]["dynamic_imports"], [])
        self.assertTrue(validation["claims"]["no_explicit_stack_or_caller_memory_access"])
        self.assertFalse(validation["claims"]["machine_checked_isa_refinement_proved"])
        self.assertFalse(validation["checker"]["producer_reemission_used"])
        self.assertEqual(len(list(queries.glob("*.smt2"))), 5)
        for obligation in validation["obligations"]:
            raw = (queries / obligation["query_file"]).read_bytes()
            self.assertEqual(sha256(raw).hexdigest(), obligation["query_sha256"])

    def build_and_observe(self, name, core, plan, expected):
        image = emit_scalar_leaf(core, machine_plan=plan)
        path, queries = self.root / (name + ".so"), self.root / (name + "-queries")
        report = build_verified_scalar_leaf(core, path, machine_plan=plan, query_directory=queries)
        self.assertEqual(report["schema"], "hepta.hia.scalar-leaf-build.v3")
        self.assertEqual(report["profile"], PROFILE_V3)
        self.assertFalse(report["claims"]["implicit_profitability_optimizer_used"])
        self.assert_validation(report["validation"], queries)
        with self.loaded(path, image, path.read_bytes(), report["validation"]) as function:
            for high in (0, 0xffffffffffffff00, 0x8000000000000000, 0x123456789abcde00):
                for low in range(256):
                    self.assertEqual(function(high | low), expected(low))
        return image, path.read_bytes()

    def test_all_three_scale_choices_have_fresh_proofs_and_full_rax_calls(self):
        for factor in (3, 5, 9):
            with self.subTest(factor=factor):
                core, plan = multiplication(factor)
                self.build_and_observe("multiply-" + str(factor), core, plan,
                                       lambda x, factor=factor: (x * factor) & 255)

    def test_sum_scaled_multiply_and_immediate_compose_in_actual_quadratic(self):
        core, plan = quadratic()
        image, _ = self.build_and_observe("quadratic", core, plan,
                                          lambda x: ((x * x + x) * 5 + 7) & 255)
        rows = list(decode(image.text_bytes, leaf_scaled_lea_forms=True).values())
        self.assertEqual(sum(i.op == "imul" for i in rows), 1)
        self.assertEqual(sum(i.op == "lea_scaled" for i in rows), 2)

    def test_old_instruction_policies_do_not_admit_new_bytes(self):
        core, plan = multiplication()
        image, data = self.build_and_observe("old-policy-control", core, plan, lambda x: (x * 5) & 255)
        for number, policy in enumerate((None, LEAF_IMMEDIATE_POLICY)):
            queries = self.root / ("old-policy-queries-" + str(number))
            with self.subTest(policy=policy), self.assertRaises((SafeCoreRejected, SafeCoreMachineRejected)):
                validate_safe_core_artifact(core, image.object_bytes, data, artifact_layout=LEAF_LAYOUT,
                                           scalar_instruction_profile=policy, query_directory=queries)
            self.assertEqual(list(queries.glob("*.smt2")), [])

    def test_independent_aliasing_bytes_prove_and_wrong_core_is_refuted(self):
        from hepta.clang_capture import run_bounded
        from hepta.hia_machine_elf import write_elf_object
        core, _ = multiplication()
        # R8 is both the input and destination of LEA. This deliberately differs
        # from the producer's inclusive SSA lifetime rule, but is legal ISA.
        text = bytes.fromhex("4989f8 4f8d0480 4c89c0 4881e0ff000000 c3")
        obj = write_elf_object(text, [{"name": "calculate", "offset": 0,
                                      "size": len(text), "global": True}], [])
        object_path, path = self.root / "independent.o", self.root / "independent.so"
        object_path.write_bytes(obj)
        linked = run_bounded([
            which("ld"), "-m", "elf_x86_64", "-shared", "-z", "defs", "-z", "noexecstack",
            "-z", "relro", "-z", "now", "--build-id=none", "--hash-style=both",
            str(object_path), "-o", str(path),
        ], timeout=15, stdout_limit=65536, stderr_limit=65536)
        self.assertEqual(linked.returncode, 0, linked.stderr)
        queries = self.root / "independent-queries"
        with patch("hepta.hia_scalar_leaf.emit_scalar_leaf", side_effect=AssertionError("producer forbidden")), \
                patch("hepta.hia_scalar_leaf._emit_scaled_lea", side_effect=AssertionError("encoder forbidden")):
            validation = validate_safe_core_artifact(core, obj, path.read_bytes(),
                artifact_layout=LEAF_LAYOUT, scalar_instruction_profile=LEAF_SCALED_ADDRESS_POLICY,
                query_directory=queries)
        self.assert_validation(validation, queries)
        image = SimpleNamespace(object_bytes=obj, export="calculate")
        with self.loaded(path, image, path.read_bytes(), validation) as function:
            for high in (0, 0xffffffffffffff00, 0x8000000000000000, 0x123456789abcde00):
                for low in range(256):
                    self.assertEqual(function(high | low), (low * 5) & 255)
        wrong_core, _ = multiplication(3)
        with self.assertRaises(SafeCoreRejected) as refused:
            validate_safe_core_artifact(wrong_core, obj, path.read_bytes(), artifact_layout=LEAF_LAYOUT,
                scalar_instruction_profile=LEAF_SCALED_ADDRESS_POLICY,
                query_directory=self.root / "wrong-scale-queries")
        self.assertEqual(refused.exception.validation["status"], "refuted")
        self.assertEqual(refused.exception.counterexample["obligation"],
                         "core_to_final_image_return_abort_and_caller_bytes")


if __name__ == "__main__":
    unittest.main()
