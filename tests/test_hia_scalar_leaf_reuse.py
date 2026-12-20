"""Explicit dying-LHS admission, legacy bytes and real supplied-byte controls.

Source controls never invoke native work. Actual controls retain the final
full-RAX mask, independently prove the supplied bytes and observe one owned
sealed mapping across all input calls.
"""
from copy import deepcopy
import ctypes
import _ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_machine_x64 import Code
from hepta.hia_native_differential import _pin_native_artifact
from hepta.hia_program import verify_program
from hepta.hia_program_runtime import execute_program
from hepta.hia_safe_core import (
    LEAF_ABI_REUSE_ARTIFACT_PROFILE, LEAF_ABI_REUSE_POLICY,
    LEAF_IMMEDIATE_POLICY, SafeCoreRejected, _leaf_machine_profile,
    validate_safe_core_artifact,
)
from hepta.hia_safe_core_leaf_elf import LEAF_LAYOUT
from hepta.hia_safe_core_loaded import bind_loaded_safe_core_artifact
from hepta.hia_safe_core_x64 import decode
from hepta.hia_scalar_leaf import (
    INSTRUCTION_PROFILE_V3, OPERATIONS, PLAN_SCHEMA_V3, PROFILE_V3,
    VALUE_REGISTERS_V3, ScalarLeafRejected, build_verified_scalar_leaf,
    emit_scalar_leaf,
)
from tests.test_hia_scalar_leaf import AVAILABLE, affine_core, plan_for, scalar_core
from tests.test_hia_scalar_leaf_immediates import immediate_plan


def reuse_plan(core, mapping, *, constants=None, operations=None, reuse=None):
    """Test fixture constructor; the product requires all these explicit fields."""
    value = immediate_plan(core, mapping, constants=constants, operations=operations)
    value.update(schema=PLAN_SCHEMA_V3, profile=PROFILE_V3,
                 abi_registers={"parameter": "rdi", "result": "rax"},
                 operand_reuse=({name: "copy_lhs" for name in value["operation_forms"]}
                                if reuse is None else deepcopy(reuse)))
    return value


def affine_reuse_plan():
    core, _ = affine_core()
    plan = reuse_plan(core, {"x": "rdi", "factor": "r9", "product": "rax",
                             "one": "r8", "answer": "rax"},
        constants={"factor": "materialize64", "one": "embedded_only"},
        operations={"product": "register", "answer": "rhs_simm8"},
        reuse={"product": "copy_lhs", "answer": "reuse_dying_lhs"})
    return core, plan


def same_operand_core(operation):
    core, _ = scalar_core(operation)
    block = core["functions"][0]["blocks"][0]
    block["ops"] = [block["ops"][-1]]
    block["ops"][0]["args"] = ["x", "x"]
    return core


class ScalarLeafReuseAdmissionTests(unittest.TestCase):
    def test_original_v1_and_v2_affine_bytes_remain_exact(self):
        core, mapping = affine_core()
        v1 = emit_scalar_leaf(core, machine_plan=plan_for(core, mapping))
        v2 = emit_scalar_leaf(core, machine_plan=immediate_plan(core, mapping,
            constants={"factor": "materialize64", "one": "embedded_only"},
            operations={"product": "register", "answer": "rhs_simm8"}))
        self.assertEqual(v1.text_bytes.hex(),
            "4989f849b903000000000000004c89c2490fafd149b80100000000000000"
            "4989d14d01c14c89c84881e0ff000000c3")
        self.assertEqual(v2.text_bytes.hex(),
            "4989f849b903000000000000004c89c2490fafd14989d14983c1014c89c8"
            "4881e0ff000000c3")
        self.assertIsNone(v1.scalar_instruction_profile)
        self.assertEqual(v2.scalar_instruction_profile, LEAF_IMMEDIATE_POLICY)

    def test_affine_declares_reuse_and_abi_bindings_and_keeps_final_mask(self):
        core, plan = affine_reuse_plan()
        image = emit_scalar_leaf(core, machine_plan=plan)
        rows = list(decode(image.text_bytes).values())
        self.assertEqual(len(image.text_bytes), 29)
        self.assertEqual([r.op for r in rows],
                         ["imm", "mov", "imul", "immediate_alu", "immediate_alu", "ret"])
        self.assertEqual(rows[-2].args, ("and", 0, 255))
        self.assertEqual(image.profile, PROFILE_V3)
        self.assertEqual(image.scalar_instruction_profile, INSTRUCTION_PROFILE_V3)
        self.assertEqual(json.loads(image.plan_bytes), plan)

    def test_input_used_as_both_operands_can_be_reused_at_its_final_use(self):
        for operation in sorted(OPERATIONS - {"const", "bit.not"}):
            core = same_operand_core(operation)
            plan = reuse_plan(core, {"x": "rdi", "answer": "rdi"},
                              reuse={"answer": "reuse_dying_lhs"})
            with self.subTest(operation=operation):
                image = emit_scalar_leaf(core, machine_plan=plan)
                rows = list(decode(image.text_bytes).values())
                self.assertEqual(rows[0].args, (7, 7))
                self.assertEqual(rows[-2].args, ("and", 0, 255))
                _leaf_machine_profile(SimpleNamespace(code=decode(image.text_bytes)),
                                      {"text": image.text_bytes}, scalar_instruction_profile=LEAF_ABI_REUSE_POLICY)

    def test_copy_lhs_cannot_silently_select_same_register_reuse(self):
        core = same_operand_core("int.add.wrap")
        plan = reuse_plan(core, {"x": "rdi", "answer": "rdi"})
        with self.assertRaisesRegex(ScalarLeafRejected, "same-register reuse must be explicit"):
            emit_scalar_leaf(core, machine_plan=plan)

    def test_rhs_only_alias_is_rejected_for_both_destination_forms(self):
        core, _ = scalar_core("int.sub.wrap")
        for form in ("copy_lhs", "reuse_dying_lhs"):
            plan = reuse_plan(core, {"x": "rdi", "factor": "rax", "answer": "rax"},
                              reuse={"answer": form})
            with self.subTest(form=form), self.assertRaises(ScalarLeafRejected):
                emit_scalar_leaf(core, machine_plan=plan)

    def test_lhs_with_a_later_use_is_not_dying(self):
        core, _ = scalar_core("bit.not")
        block = core["functions"][0]["blocks"][0]
        block["ops"][0]["out"][0]["name"] = "first"
        block["ops"].append({"op": "int.add.wrap", "args": ["first", "x"],
            "out": [{"name": "answer", "type": "u8"}], "attrs": {}})
        plan = reuse_plan(core, {"x": "rdi", "first": "rdi", "answer": "rax"},
                          reuse={"first": "reuse_dying_lhs", "answer": "copy_lhs"})
        with self.assertRaisesRegex(ScalarLeafRejected, "LHS's final use"):
            emit_scalar_leaf(core, machine_plan=plan)

    def test_returned_input_stays_live_past_unused_operations(self):
        core, _ = scalar_core("bit.not")
        core["functions"][0]["blocks"][0]["term"]["values"] = ["x"]
        plan = reuse_plan(core, {"x": "rdi", "answer": "rdi"},
                          reuse={"answer": "reuse_dying_lhs"})
        with self.assertRaisesRegex(ScalarLeafRejected, "LHS's final use"):
            emit_scalar_leaf(core, machine_plan=plan)

    def test_returned_constant_cannot_be_overwritten_by_an_unused_output(self):
        core, _ = scalar_core("int.add.wrap")
        core["functions"][0]["blocks"][0]["term"]["values"] = ["factor"]
        plan = reuse_plan(core, {"x": "rdi", "factor": "rax", "answer": "rax"})
        with self.assertRaisesRegex(ScalarLeafRejected, "interfering SSA"):
            emit_scalar_leaf(core, machine_plan=plan)

    def test_materialized_constant_can_be_the_dying_lhs(self):
        core, _ = scalar_core("int.sub.wrap")
        core["functions"][0]["blocks"][0]["ops"][-1]["args"] = ["factor", "x"]
        plan = reuse_plan(core, {"x": "rdi", "factor": "rax", "answer": "rax"},
                          reuse={"answer": "reuse_dying_lhs"})
        rows = list(decode(emit_scalar_leaf(core, machine_plan=plan).text_bytes).values())
        self.assertEqual([row.op for row in rows], ["imm", "sub", "immediate_alu", "ret"])
        self.assertEqual(rows[1].args, (0, 7))

    def test_embedded_constant_cannot_supply_a_reused_lhs(self):
        core, _ = scalar_core("int.sub.wrap")
        core["functions"][0]["blocks"][0]["ops"][-1]["args"] = ["factor", "x"]
        plan = reuse_plan(core, {"x": "rdi", "factor": "rax", "answer": "rax"},
                          constants={"factor": "embedded_only"},
                          reuse={"answer": "reuse_dying_lhs"})
        with self.assertRaisesRegex(ScalarLeafRejected, "explicitly selected immediate RHS"):
            emit_scalar_leaf(core, machine_plan=plan)

    def test_complete_typed_choices_are_bound_to_v3(self):
        core, accepted = affine_reuse_plan()
        variants = []
        for key in ("abi_registers", "operand_reuse"):
            value = deepcopy(accepted); value.pop(key); variants.append(value)
            for bad in ({}, [], True):
                value = deepcopy(accepted); value[key] = bad; variants.append(value)
        for key, bad in (("parameter", "rsi"), ("result", "rdi"), ("parameter", True)):
            value = deepcopy(accepted); value["abi_registers"][key] = bad; variants.append(value)
        value = deepcopy(accepted); value["abi_registers"]["stack"] = "rsp"; variants.append(value)
        for bad in (True, "automatic", "reuse_rhs"):
            value = deepcopy(accepted); value["operand_reuse"]["answer"] = bad; variants.append(value)
        value = deepcopy(accepted); value["operand_reuse"]["factor"] = "copy_lhs"; variants.append(value)
        value = deepcopy(accepted); value["operand_reuse"].pop("product"); variants.append(value)
        value = deepcopy(accepted); value["value_registers"]["product"] = "rbx"; variants.append(value)
        value = deepcopy(accepted); value["value_registers"]["answer"] = "r8"; variants.append(value)
        value = deepcopy(accepted); value["instruction_search"] = True; variants.append(value)
        value = deepcopy(accepted); value["profile"] = "hepta.hia.pure-u8-sysv-leaf.x86_64.v2"; variants.append(value)
        value = deepcopy(accepted); value["core_sha256"] = "0" * 64; variants.append(value)
        for number, value in enumerate(variants):
            with self.subTest(number=number), self.assertRaises(ScalarLeafRejected):
                emit_scalar_leaf(core, machine_plan=value)

    def test_rdi_writes_require_the_new_policy_and_saved_registers_stay_outside(self):
        code = Code(); code.add("rdi", "rdi"); code.mov_rr("rax", "rdi")
        code.alu_imm("and", "rax", 255); code.ret()
        text, relocations = code.finalize()
        self.assertEqual(relocations, [])
        for policy in (None, LEAF_IMMEDIATE_POLICY):
            with self.subTest(policy=policy), self.assertRaises(SafeCoreRejected):
                _leaf_machine_profile(SimpleNamespace(code=decode(text)), {"text": text},
                                      scalar_instruction_profile=policy)
        _leaf_machine_profile(SimpleNamespace(code=decode(text)), {"text": text},
                              scalar_instruction_profile=LEAF_ABI_REUSE_POLICY)
        code = Code(); code.mov_rr("rbx", "rdi"); code.mov_rr("rax", "rbx")
        code.alu_imm("and", "rax", 255); code.ret()
        text = code.finalize()[0]
        with self.assertRaises(SafeCoreRejected):
            _leaf_machine_profile(SimpleNamespace(code=decode(text)), {"text": text},
                                  scalar_instruction_profile=LEAF_ABI_REUSE_POLICY)

    def test_v3_does_not_extend_the_immediate_actions_or_literal_domain(self):
        core, plan = affine_reuse_plan()
        plan["operation_forms"]["product"] = "rhs_simm8"
        with self.assertRaises(ScalarLeafRejected):
            emit_scalar_leaf(core, machine_plan=plan)
        core, _ = scalar_core("int.add.wrap", 255)
        plan = reuse_plan(core, {"x": "rdi", "factor": "r8", "answer": "rdi"},
                          constants={"factor": "embedded_only"}, operations={"answer": "rhs_simm8"},
                          reuse={"answer": "reuse_dying_lhs"})
        with self.assertRaises(ScalarLeafRejected):
            emit_scalar_leaf(core, machine_plan=plan)


@unittest.skipUnless(AVAILABLE, "Linux x86-64, GNU ld and pinned Z3 are required")
class ScalarLeafReuseActualTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        selected = os.environ.get("HEPTA_HIA_LEAF_REUSE_EVIDENCE")
        if selected:
            cls.root = Path(selected)
            cls.root.mkdir(parents=True, exist_ok=False)
        else:
            temporary = tempfile.TemporaryDirectory(prefix="hia-scalar-leaf-reuse-")
            cls.addClassCleanup(temporary.cleanup)
            cls.root = Path(temporary.name)

    def check_actual(self, name, core, plan):
        folder = self.root / name
        folder.mkdir()
        image = emit_scalar_leaf(core, machine_plan=plan)
        (folder / "object.o").write_bytes(image.object_bytes)
        (folder / "core.json").write_text(json.dumps(core, sort_keys=True))
        (folder / "plan.json").write_bytes(image.plan_bytes)
        path = folder / "final.so"
        build = build_verified_scalar_leaf(core, path, machine_plan=plan,
                                          query_directory=folder / "build-queries")
        self.assertEqual(build["schema"], "hepta.hia.scalar-leaf-build.v3")
        self.assertEqual(build["profile"], PROFILE_V3)
        data = path.read_bytes()
        with patch("hepta.hia_scalar_leaf.emit_scalar_leaf", side_effect=AssertionError("independent proof cannot re-emit")):
            validation = validate_safe_core_artifact(core, image.object_bytes, data,
                artifact_layout=LEAF_LAYOUT, scalar_instruction_profile=LEAF_ABI_REUSE_POLICY,
                query_directory=folder / "fresh-queries")
        self.assertTrue(validation["ok"])
        self.assertTrue(validation["complete"])
        self.assertEqual(validation["profile"], LEAF_ABI_REUSE_ARTIFACT_PROFILE)
        self.assertEqual(validation["subject"]["scalar_instruction_profile"], LEAF_ABI_REUSE_POLICY)
        self.assertFalse(validation["checker"]["producer_reemission_used"])
        self.assertEqual([row["result"] for row in validation["obligations"]], ["sat"] + ["unsat"] * 4)
        checked = verify_program(core)
        expected = [execute_program(checked, image.export, [value])["result"] for value in range(256)]
        original, _, descriptor = _pin_native_artifact(path)
        self.assertEqual(original, data)
        library = function = None
        try:
            library = ctypes.CDLL("/proc/self/fd/" + str(descriptor), mode=os.RTLD_LOCAL | os.RTLD_NOW)
            function = getattr(library, image.export)
            function.argtypes, function.restype = [ctypes.c_uint64], ctypes.c_uint64
            before = bind_loaded_safe_core_artifact(image.object_bytes, data, image.export,
                                                    descriptor, function, artifact_layout=LEAF_LAYOUT)
            self.assertEqual(before["image_binding"], validation["image_binding"])
            self.assertTrue(before["exact_live_executable_bytes_observed"])
            for high in (0, 0xffffffffffffff00, 0x8000000000000000, 0x123456789abcde00):
                for low in range(256):
                    self.assertEqual(function(high | low), expected[low])
            after = bind_loaded_safe_core_artifact(image.object_bytes, data, image.export,
                                                   descriptor, function, artifact_layout=LEAF_LAYOUT)
            self.assertEqual(before, after)
            record = {"schema": "hepta.scalar-leaf-reuse.actual-case.v1", "case": name,
                      "status": "passed", "full_rax_correctness_cases": 1024,
                      "artifact_sha256": sha256(data).hexdigest(),
                      "object_sha256": sha256(image.object_bytes).hexdigest(),
                      "machine_text_hex": image.text_bytes.hex(), "machine_text_bytes": len(image.text_bytes),
                      "build": build, "fresh_validation": validation,
                      "function_address": ctypes.cast(function, ctypes.c_void_p).value,
                      "before_binding": before, "after_binding": after}
            (folder / "ACTUAL.json").write_text(json.dumps(record, sort_keys=True, indent=2) + "\n")
        finally:
            function = None
            try:
                if library is not None:
                    if image.export in vars(library):
                        delattr(library, image.export)
                    _ctypes.dlclose(library._handle)
            finally:
                os.close(descriptor)
        return image, data, validation

    def test_affine_actual_bytes_fresh_proof_and_complete_full_rax(self):
        core, plan = affine_reuse_plan()
        image, _, validation = self.check_actual("affine", core, plan)
        self.assertEqual(len(image.text_bytes), 29)
        self.assertEqual(validation["model_counts"]["decoded_instructions"], 6)

    def test_all_admitted_operations_with_explicit_abi_registers(self):
        for operation in sorted(OPERATIONS):
            core, _ = scalar_core(operation)
            if operation == "const":
                mapping, reuse = {"x": "rdi", "answer": "rax"}, {}
            elif operation == "bit.not":
                mapping, reuse = {"x": "rdi", "answer": "rdi"}, {"answer": "reuse_dying_lhs"}
            else:
                mapping = {"x": "rdi", "factor": "r8", "answer": "rdi"}
                reuse = {"answer": "reuse_dying_lhs"}
            with self.subTest(operation=operation):
                self.check_actual("operation-" + operation, core, reuse_plan(core, mapping, reuse=reuse))

    def test_both_operands_are_the_same_dying_input(self):
        for operation in sorted(OPERATIONS - {"const", "bit.not"}):
            core = same_operand_core(operation)
            with self.subTest(operation=operation):
                self.check_actual("same-" + operation, core,
                    reuse_plan(core, {"x": "rdi", "answer": "rdi"}, reuse={"answer": "reuse_dying_lhs"}))

    def test_every_admitted_register_binding_is_observed(self):
        for register in VALUE_REGISTERS_V3:
            core, _ = scalar_core("int.sub.wrap")
            factor = "r9" if register != "r9" else "r8"
            with self.subTest(register=register):
                self.check_actual("register-" + register, core,
                    reuse_plan(core, {"x": register, "factor": factor, "answer": register},
                               reuse={"answer": "reuse_dying_lhs"}))

    def test_immediate_reuse_preserves_each_supported_action(self):
        for operation in ("int.add.wrap", "int.sub.wrap", "bit.and", "bit.or", "bit.xor"):
            core, _ = scalar_core(operation, 255)
            with self.subTest(operation=operation):
                self.check_actual("immediate-" + operation, core,
                    reuse_plan(core, {"x": "rdi", "factor": "r8", "answer": "rdi"},
                        constants={"factor": "embedded_only"}, operations={"answer": "rhs_simm32"},
                        reuse={"answer": "reuse_dying_lhs"}))

    def test_return_identity_and_materialized_constant_lhs(self):
        core, _ = scalar_core("bit.not")
        block = core["functions"][0]["blocks"][0]
        block["ops"] = []; block["term"]["values"] = ["x"]
        self.check_actual("identity", core, reuse_plan(core, {"x": "rdi"}))
        core, _ = scalar_core("int.sub.wrap")
        core["functions"][0]["blocks"][0]["ops"][-1]["args"] = ["factor", "x"]
        self.check_actual("constant-lhs", core,
            reuse_plan(core, {"x": "rdi", "factor": "rax", "answer": "rax"},
                       reuse={"answer": "reuse_dying_lhs"}))


if __name__ == "__main__":
    unittest.main()
