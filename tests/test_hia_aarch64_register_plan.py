"""Explicit AAPCS64 saved-register assignments and their refusal boundaries."""
from copy import deepcopy
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_machine_plan_aarch64 import (
    AArch64MachinePlanRejected, SCHEMA, REGISTER_SCHEMA, SCHEMAS, TARGET,
    VALUE_REGISTERS, canonical, register_assignment_witness, validate_plan)
from hepta.hia_machine_aarch64_direct import A64Code, A64EncodingRejected
from hepta.hia_program import verify_program
from hepta.hia_program_aarch64_direct import (
    _Emitter, compile_program_aarch64_direct, emit_program_aarch64_direct)
from tools.qualify_hia_program import block, constant, function, operation, ret

ROOT = Path(__file__).resolve().parents[1]


def scalar_document(*, dead=False):
    params = [("a", "u64"), ("b", "u64")]
    ops = [operation("int.add.wrap", ["a", "b"], [("sum", "u64")]),
           constant("one", "u64", 1),
           operation("int.add.wrap", ["sum", "one"], [("answer", "u64")])]
    if dead:
        ops.insert(0, constant("unused", "u64", 0))
    return {"schema": "hepta.hia.program.v9", "module": "a64_saved_values",
            "functions": [function("add_one", params, ["u64"], [],
                [block("entry", params, ops, ret("answer"))])]}


def plan_for(checked, assignments, *, reverse=False):
    functions = checked.as_dict()["functions"]
    return {"schema": REGISTER_SCHEMA, "target": TARGET,
            "core_sha256": checked.sha256,
            "function_order": [fn["name"] for fn in (reversed(functions) if reverse else functions)],
            "block_order": {fn["name"]: [b["id"] for b in
                (reversed(fn["blocks"]) if reverse else fn["blocks"])] for fn in functions},
            "function_alignment": 64, "value_registers": deepcopy(assignments)}


def loop_call_document():
    document = deepcopy(json.loads((ROOT / "tests/fixtures/hia_aarch64_plan_baseline.json")
                                  .read_bytes())["rows"][-1]["document"])
    # Keep the caller argument live across the callee, which uses the same
    # saved registers. Losing a call-preserved value changes the public result.
    invoke = document["functions"][1]
    invoke["blocks"][0]["ops"].append(operation(
        "int.add.wrap", ["argument", "result"], [("with_argument", "u32")]))
    invoke["blocks"][0]["term"] = ret("with_argument")
    return document


LOOP_ASSIGNMENTS = {
    "sum": {"n": "x19", "zero": "x20", "remaining": "x20",
            "accumulator": "x19", "loop_zero": "x21", "done": "x22",
            "left": "x19", "total": "x20", "one": "x21",
            "next_total": "x22", "next_left": "x20", "answer": "x28"},
    "invoke": {"argument": "x19", "result": "x20", "with_argument": "x28"},
}


class SourceTests(unittest.TestCase):
    def setUp(self):
        self.checked = verify_program(scalar_document())

    def test_all_ten_saved_registers_reach_actual_move_save_and_restore_bytes(self):
        default = emit_program_aarch64_direct(self.checked)
        for register in VALUE_REGISTERS:
            with self.subTest(register=register):
                plan = plan_for(self.checked, {"add_one": {"a": register}})
                image = emit_program_aarch64_direct(self.checked, machine_plan=plan)
                number = int(register[1:])
                words = struct.unpack("<" + "I" * (len(image.text_bytes) // 4), image.text_bytes)
                # STR/LDR use the independent x16 address scratch; MOV aliases
                # ORR with XZR. Read fields directly from actual emitted bytes.
                self.assertIn(0xf9000000 | (16 << 5) | number, words)
                self.assertIn(0xf9400000 | (16 << 5) | number, words)
                self.assertIn(0xaa0003e0 | (9 << 16) | number, words)
                self.assertIn(0xaa0003e0 | (number << 16) | 9, words)
                self.assertNotEqual(image.text_bytes, default.text_bytes)
                self.assertEqual(image.core_sha256, default.core_sha256)
                self.assertEqual(dict(image.function_frames)["add_one"] % 16, 0)

    def test_input_output_and_parameter_aliases_are_rejected(self):
        for mapping in ({"a": "x19", "b": "x19"},
                        {"a": "x19", "sum": "x19"},
                        {"sum": "x19", "answer": "x19"}):
            with self.subTest(mapping=mapping), self.assertRaises(AArch64MachinePlanRejected):
                emit_program_aarch64_direct(self.checked,
                    machine_plan=plan_for(self.checked, {"add_one": mapping}))

    def test_dead_write_still_interferes_with_a_live_parameter(self):
        checked = verify_program(scalar_document(dead=True))
        with self.assertRaisesRegex(AArch64MachinePlanRejected, "interfering values"):
            validate_plan(checked, plan_for(checked, {"add_one": {"a": "x19", "unused": "x19"}}))

    def test_register_can_be_reused_after_its_last_use(self):
        mapping = {"a": "x19", "one": "x19", "b": "x28", "answer": "x28"}
        plan = plan_for(self.checked, {"add_one": mapping})
        snapshot, raw = validate_plan(self.checked, plan)
        self.assertEqual(snapshot, plan)
        self.assertEqual(raw, canonical(plan))
        witness = register_assignment_witness(self.checked, mapping and {"add_one": mapping})
        self.assertEqual(witness["functions"]["add_one"]["callee_saved_registers"], ["x19", "x28"])
        self.assertEqual(len(witness["functions"]["add_one"]["intervals"]), 4)
        emit_program_aarch64_direct(self.checked, machine_plan=plan)

    def test_loop_edges_and_internal_calls_keep_closed_block_lifetimes(self):
        checked = verify_program(loop_call_document())
        for reverse in (False, True):
            with self.subTest(reverse=reverse):
                plan = plan_for(checked, LOOP_ASSIGNMENTS, reverse=reverse)
                image = emit_program_aarch64_direct(checked, machine_plan=plan)
                witness = register_assignment_witness(checked, plan["value_registers"])
                self.assertEqual(len(witness["functions"]["sum"]["intervals"]), 12)
                self.assertEqual(witness["functions"]["invoke"]["callee_saved_registers"],
                                 ["x19", "x20", "x28"])
                self.assertEqual(image.machine_plan_bytes, canonical(plan))
                layout = json.loads(image.machine_layout_bytes)
                self.assertEqual(layout["object_sha256"], image.sha256)
                self.assertEqual(layout["machine_plan_sha256"], sha256(canonical(plan)).hexdigest())

    def test_scalar_types_include_signed_unsigned_widths_and_boolean(self):
        for typ in ("i8", "i16", "i32", "i64", "u8", "u16", "u32", "u64", "isize", "usize", "bool"):
            params = [("value", typ)]
            doc = {"schema": "hepta.hia.program.v9", "module": "a64_scalar_type",
                   "functions": [function("identity", params, [typ], [],
                       [block("entry", params, [], ret("value"))])]}
            with self.subTest(type=typ):
                checked = verify_program(doc)
                emit_program_aarch64_direct(checked,
                    machine_plan=plan_for(checked, {"identity": {"value": "x28"}}))

    def test_resources_and_unit_cannot_be_assigned_to_scalar_registers(self):
        from types import SimpleNamespace
        for typ in ("buffer", "readbuf", "mutbuf", "chain", "unit"):
            document = {"functions": [{"name": "f", "blocks": [{"id": "entry",
                "params": [{"name": "resource", "type": typ}], "ops": [],
                "term": {"op": "trap"}}]}]}
            # This isolated witness input tests type refusal without granting
            # Core admission or execution to the intentionally incomplete body.
            checked = SimpleNamespace(as_dict=lambda: document)
            with self.subTest(type=typ), self.assertRaises(AArch64MachinePlanRejected):
                register_assignment_witness(checked, {"f": {"resource": "x19"}})

    def test_reserved_scratch_and_abi_registers_are_never_assignable(self):
        for register in [*(f"x{i}" for i in range(19)), "x29", "x30", "x31",
                         "sp", "w19", "X19", "rbx", "x029", 19, True, None]:
            with self.subTest(register=register), self.assertRaises(AArch64MachinePlanRejected):
                validate_plan(self.checked, plan_for(self.checked, {"add_one": {"a": register}}))

    def test_unknown_function_value_and_nonmapping_assignments_are_rejected(self):
        for assignments in ([], None, {"missing": {}}, {"add_one": []},
                            {"add_one": {"missing": "x19"}}, {"add_one": {1: "x19"}}):
            with self.subTest(assignments=assignments), self.assertRaises(AArch64MachinePlanRejected):
                validate_plan(self.checked, plan_for(self.checked, assignments))

    def test_v1_keeps_exact_objects_and_cannot_accept_register_fields(self):
        plan = plan_for(self.checked, {})
        plan["schema"] = SCHEMA
        with self.assertRaises(AArch64MachinePlanRejected):
            validate_plan(self.checked, plan)
        del plan["value_registers"]
        old = emit_program_aarch64_direct(self.checked, machine_plan=plan)
        new_plan = dict(plan, schema=REGISTER_SCHEMA, value_registers={})
        new = emit_program_aarch64_direct(self.checked, machine_plan=new_plan)
        self.assertEqual(old.object_bytes, new.object_bytes)
        self.assertEqual(old.text_bytes, new.text_bytes)
        self.assertEqual(old.function_frames, new.function_frames)

    def test_snapshot_is_detached_from_caller_register_mutation(self):
        plan = plan_for(self.checked, {"add_one": {"a": "x19", "b": "x20"}})
        expected = deepcopy(plan)
        original = _Emitter.render
        def mutate(emitter):
            plan["value_registers"]["add_one"].clear()
            return original(emitter)
        with patch.object(_Emitter, "render", mutate):
            image = emit_program_aarch64_direct(self.checked, machine_plan=plan)
        self.assertEqual(image.machine_plan_bytes, canonical(expected))
        self.assertEqual(image, emit_program_aarch64_direct(self.checked, machine_plan=expected))

    def test_public_receipt_binds_lifetimes_plan_and_final_object(self):
        from hepta.hia_core_api import build_core
        plan = plan_for(self.checked, {"add_one": {"a": "x19", "one": "x19"}})
        with tempfile.TemporaryDirectory() as directory, patch(
                "subprocess.Popen", side_effect=AssertionError("object emission launched a tool")):
            output = Path(directory).resolve() / "program.o"
            receipt = build_core(scalar_document(), output, backend="aarch64-direct", machine_plan=plan)
            self.assertEqual(receipt["machine_plan"], plan)
            self.assertEqual(receipt["artifact_sha256"], sha256(output.read_bytes()).hexdigest())
            checks = receipt["machine_plan_preservation_checks"]
            self.assertEqual(checks[-1]["choice"], "value_registers")
            self.assertEqual(checks[-1]["witness"], register_assignment_witness(self.checked, plan["value_registers"]))
            self.assertFalse(receipt["claims"]["backend_refinement_proved"])
            self.assertFalse(receipt["claims"]["native_execution_qualified"])

    def test_rewritten_plan_without_reemitted_object_is_rejected(self):
        plan = plan_for(self.checked, {"add_one": {"a": "x19"}})
        image = emit_program_aarch64_direct(self.checked, machine_plan=plan)
        plan["value_registers"]["add_one"]["a"] = "x28"
        raw = canonical(plan)
        forged = replace(image, machine_plan_bytes=raw, machine_plan_sha256=sha256(raw).hexdigest())
        with tempfile.TemporaryDirectory() as directory, self.assertRaises(ValueError):
            compile_program_aarch64_direct(forged, program=self.checked,
                                          output=Path(directory).resolve() / "refused.o")

    def test_complete_saved_set_gets_ten_disjoint_frame_slots(self):
        params = [("arg" + str(i), "u64") for i in range(10)]
        fn = function("ten", params, ["u64"], [], [block("entry", params, [], ret("arg9"))])
        checked = verify_program({"schema": "hepta.hia.program.v9", "module": "ten_saved", "functions": [fn]})
        original = emit_program_aarch64_direct(checked)
        mapping = {name: register for (name, _), register in zip(params, VALUE_REGISTERS)}
        planned = emit_program_aarch64_direct(checked, machine_plan=plan_for(checked, {"ten": mapping}))
        self.assertEqual(dict(planned.function_frames)["ten"] - dict(original.function_frames)["ten"], 80)
        witness = register_assignment_witness(checked, {"ten": mapping})
        self.assertEqual(witness["functions"]["ten"]["callee_saved_registers"], list(VALUE_REGISTERS))

    def test_discovery_uses_the_register_contract_and_returns_detached_data(self):
        from hepta.hia_core_api import build_profiles
        descriptor = build_profiles()["aarch64-direct"]["machine_plan"]
        self.assertEqual(descriptor["schemas"], list(SCHEMAS))
        self.assertEqual(descriptor["value_registers"], list(VALUE_REGISTERS))
        self.assertEqual(descriptor["register_schema"], REGISTER_SCHEMA)
        self.assertTrue(descriptor["register_assignment"])
        self.assertFalse(descriptor["register_allocation_search"])
        descriptor["value_registers"].clear()
        self.assertEqual(build_profiles()["aarch64-direct"]["machine_plan"]["value_registers"],
                         list(VALUE_REGISTERS))

    def test_encoder_still_rejects_private_scratch_and_platform_registers(self):
        for register in ("x14", "x15", "x16", "x17", "x18", "x31", "w19"):
            with self.subTest(register=register), self.assertRaises(A64EncodingRejected):
                A64Code().mov_imm(register, 1)


if __name__ == "__main__":
    unittest.main()
