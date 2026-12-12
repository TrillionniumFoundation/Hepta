"""Explicit immediate admission and real independent byte/ABI controls.

Rejected plans and policies are never loaded. Positive calls observe full RAX
with uint64 arguments, including dirty high bits; a narrow ABI cannot mask errors.
"""
from contextlib import contextmanager
from copy import deepcopy
import ctypes
import _ctypes
import os
from pathlib import Path
import tempfile
import unittest

from hepta.hia_native_differential import _pin_native_artifact
from hepta.hia_program import verify_program
from hepta.hia_safe_core import (
    LEAF_IMMEDIATE_ARTIFACT_PROFILE, LEAF_IMMEDIATE_POLICY, SafeCoreRejected,
    validate_safe_core_artifact,
)
from hepta.hia_safe_core_leaf_elf import LEAF_LAYOUT
from hepta.hia_safe_core_loaded import bind_loaded_safe_core_artifact
from hepta.hia_safe_core_selfhost_elf import SELFHOST_SCALAR_LAYOUT
from hepta.hia_safe_core_x64 import decode
from hepta.hia_scalar_leaf import (
    PLAN_SCHEMA, PLAN_SCHEMA_V2, PROFILE, PROFILE_V2, ScalarLeafRejected,
    build_verified_scalar_leaf, emit_scalar_leaf,
)
from tests.test_hia_scalar_leaf import AVAILABLE, plan_for, scalar_core


IMMEDIATE_ACTIONS = {
    "int.add.wrap": "add", "int.sub.wrap": "sub",
    "bit.and": "and", "bit.or": "or", "bit.xor": "xor",
}


def immediate_plan(core, mapping, *, constants=None, operations=None):
    block = core["functions"][0]["blocks"][0]
    return {
        "schema": PLAN_SCHEMA_V2,
        "profile": PROFILE_V2,
        "core_sha256": verify_program(core).sha256,
        "value_registers": deepcopy(mapping),
        "constant_forms": ({
            op["out"][0]["name"]: "materialize64"
            for op in block["ops"] if op["op"] == "const"
        } if constants is None else deepcopy(constants)),
        "operation_forms": ({
            op["out"][0]["name"]: "register"
            for op in block["ops"] if op["op"] != "const"
        } if operations is None else deepcopy(operations)),
    }


def selected_binary(op="int.add.wrap", value=7, form="rhs_simm8",
                    materialization="embedded_only"):
    core, mapping = scalar_core(op, value)
    return core, mapping, immediate_plan(
        core, mapping, constants={"factor": materialization},
        operations={"answer": form},
    )


def repeated_constant():
    core, _ = scalar_core("int.add.wrap", 7)
    block = core["functions"][0]["blocks"][0]
    block["ops"][1]["out"][0]["name"] = "first"
    block["ops"].append({
        "op": "bit.xor", "args": ["first", "factor"],
        "out": [{"name": "answer", "type": "u8"}], "attrs": {},
    })
    return core, {"x": "r8", "factor": "r9", "first": "rdx", "answer": "r8"}


def composite_core():
    params = [{"name": "x", "type": "u8"}]
    operations, mapping, constants, forms = [], {"x": "r8"}, {}, {}
    previous = "x"
    rows = (
        ("c_add", 7, "int.add.wrap", "a", "r9", "rdx", "rhs_simm8"),
        ("c_xor", 165, "bit.xor", "b", "r8", "r9", "rhs_simm32"),
        ("c_and", 191, "bit.and", "c", "rdx", "r8", "rhs_simm32"),
        ("c_or", 128, "bit.or", "d", "r9", "rdx", "rhs_simm32"),
        ("c_sub", 127, "int.sub.wrap", "e", "r8", "r9", "rhs_simm8"),
    )
    for name, value, op, out, constant_reg, out_reg, form in rows:
        operations.extend([
            {"op": "const", "args": [], "out": [{"name": name, "type": "u8"}],
             "attrs": {"value": value}},
            {"op": op, "args": [previous, name], "out": [{"name": out, "type": "u8"}],
             "attrs": {}},
        ])
        mapping[name], mapping[out] = constant_reg, out_reg
        constants[name], forms[out] = "embedded_only", form
        previous = out
    operations.append({
        "op": "bit.not", "args": [previous],
        "out": [{"name": "answer", "type": "u8"}], "attrs": {},
    })
    mapping["answer"], forms["answer"] = "rdx", "register"
    core = {
        "schema": "hepta.hia.program.v1", "module": "scalar_immediate_controls",
        "functions": [{
            "name": "calculate", "params": deepcopy(params), "returns": ["u8"],
            "effects": [], "entry": "entry", "blocks": [{
                "id": "entry", "params": deepcopy(params), "ops": operations,
                "term": {"op": "ret", "values": ["answer"]},
            }],
        }],
    }
    return core, immediate_plan(core, mapping, constants=constants, operations=forms)


def composite_expected(value):
    value = (value + 7) & 255
    value = (value ^ 165) & 255
    value &= 191
    value |= 128
    value = (value - 127) & 255
    return (~value) & 255


class ScalarLeafImmediateAdmissionTests(unittest.TestCase):
    def test_immediate_policy_stays_separate_from_selfhost_and_ordinary_layouts(self):
        core, _ = scalar_core("int.add.wrap", 7)
        for layout in (None, SELFHOST_SCALAR_LAYOUT):
            with self.subTest(layout=layout):
                with self.assertRaisesRegex(SafeCoreRejected, "requires the explicit leaf layout"):
                    validate_safe_core_artifact(
                        core, b"", b"", artifact_layout=layout,
                        scalar_instruction_profile=LEAF_IMMEDIATE_POLICY,
                    )

    def test_v1_retains_exact_prior_machine_bytes_and_default_policy(self):
        core, mapping = scalar_core("int.add.wrap", 7)
        plan = plan_for(core, mapping)
        self.assertEqual((plan["schema"], plan["profile"]), (PLAN_SCHEMA, PROFILE))
        image = emit_scalar_leaf(core, machine_plan=plan)
        # Fixed 63eb v1 vector: MOVABS constant, register ADD, full-RAX mask.
        expected = bytes.fromhex(
            "49 89 f8 49 b9 07 00 00 00 00 00 00 00 "
            "4c 89 c2 4c 01 ca 48 89 d0 48 81 e0 ff 00 00 00 c3"
        )
        self.assertEqual(image.text_bytes, expected)
        self.assertEqual(image.profile, PROFILE)
        self.assertIsNone(image.scalar_instruction_profile)

    def test_v2_register_choices_preserve_v1_bytes_without_implicit_rewriting(self):
        core, mapping = scalar_core("int.add.wrap", 7)
        old = emit_scalar_leaf(core, machine_plan=plan_for(core, mapping))
        plan = immediate_plan(core, mapping)
        original = deepcopy(plan)
        selected = emit_scalar_leaf(core, machine_plan=plan)
        self.assertEqual(plan, original)
        self.assertEqual(selected.profile, PROFILE_V2)
        self.assertEqual(selected.text_bytes, old.text_bytes)
        self.assertEqual(selected.object_bytes, old.object_bytes)

    def test_each_alu_action_honors_explicit_width_and_exact_literal(self):
        for op, action in IMMEDIATE_ACTIONS.items():
            for form, values, opcode in (
                ("rhs_simm8", (0, 127), 0x83),
                ("rhs_simm32", (0, 127, 128, 255), 0x81),
            ):
                for value in values:
                    with self.subTest(op=op, form=form, value=value):
                        core, _, plan = selected_binary(op, value, form)
                        image = emit_scalar_leaf(core, machine_plan=plan)
                        rows = list(decode(image.text_bytes).items())
                        body = [(pc, instruction) for pc, instruction in rows[:-2]
                                if instruction.op == "immediate_alu"]
                        self.assertEqual(len(body), 1)
                        pc, instruction = body[0]
                        self.assertEqual(instruction.args, (action, 2, value))
                        self.assertEqual(image.text_bytes[pc + 1], opcode)
                        self.assertEqual(instruction.size, 4 if form == "rhs_simm8" else 7)
                        self.assertFalse(any(i.op == "imm" for _, i in rows))
                        self.assertEqual(rows[-2][1].args, ("and", 0, 255))
                        self.assertEqual(rows[-1][1].op, "ret")
                        self.assertEqual(image.scalar_instruction_profile, LEAF_IMMEDIATE_POLICY)

    def test_forms_are_complete_typed_and_bound_to_the_declared_schema(self):
        core, _, plan = selected_binary()
        variants = []
        for name in ("constant_forms", "operation_forms"):
            item = deepcopy(plan); item.pop(name); variants.append(item)
            item = deepcopy(plan); item[name] = {}; variants.append(item)
            item = deepcopy(plan); item[name] = []; variants.append(item)
        item = deepcopy(plan); item["constant_forms"]["answer"] = "materialize64"; variants.append(item)
        item = deepcopy(plan); item["operation_forms"]["factor"] = "register"; variants.append(item)
        for value in ("automatic", True):
            item = deepcopy(plan); item["constant_forms"]["factor"] = value; variants.append(item)
            item = deepcopy(plan); item["operation_forms"]["answer"] = value; variants.append(item)
        item = deepcopy(plan); item["schema"] = PLAN_SCHEMA; variants.append(item)
        item = deepcopy(plan); item["profile"] = PROFILE; variants.append(item)
        item = deepcopy(plan); item["instruction_search"] = True; variants.append(item)
        for number, variant in enumerate(variants):
            with self.subTest(case=number), self.assertRaises(ScalarLeafRejected):
                emit_scalar_leaf(core, machine_plan=variant)

    def test_simm8_never_reinterprets_high_u8_literals_as_negative_values(self):
        for value in (128, 255):
            core, _, plan = selected_binary(value=value)
            with self.subTest(value=value), self.assertRaises(ScalarLeafRejected):
                emit_scalar_leaf(core, machine_plan=plan)

    def test_immediate_selection_requires_a_supported_binary_rhs_constant(self):
        core, _, plan = selected_binary("int.mul.wrap")
        with self.assertRaises(ScalarLeafRejected):
            emit_scalar_leaf(core, machine_plan=plan)
        core, mapping = scalar_core("bit.not")
        plan = immediate_plan(core, mapping, constants={}, operations={"answer": "rhs_simm8"})
        with self.assertRaises(ScalarLeafRejected):
            emit_scalar_leaf(core, machine_plan=plan)
        core, mapping = scalar_core("int.add.wrap", 7)
        core["functions"][0]["blocks"][0]["ops"][1]["args"] = ["factor", "x"]
        plan = immediate_plan(core, mapping, operations={"answer": "rhs_simm8"})
        with self.assertRaises(ScalarLeafRejected):
            emit_scalar_leaf(core, machine_plan=plan)

    def test_embedded_constant_requires_every_use_to_be_an_immediate_rhs(self):
        core, mapping = repeated_constant()
        forms = {"first": "rhs_simm8", "answer": "rhs_simm8"}
        accepted = immediate_plan(core, mapping, constants={"factor": "embedded_only"},
                                  operations=forms)
        image = emit_scalar_leaf(core, machine_plan=accepted)
        body = [i for _, i in list(decode(image.text_bytes).items())[:-2]]
        self.assertEqual(sum(i.op == "immediate_alu" for i in body), 2)
        self.assertFalse(any(i.op == "imm" for i in body))
        register_use = deepcopy(accepted)
        register_use["operation_forms"]["answer"] = "register"
        with self.assertRaises(ScalarLeafRejected):
            emit_scalar_leaf(core, machine_plan=register_use)
        left_use = deepcopy(core)
        left_use["functions"][0]["blocks"][0]["ops"][2]["args"] = ["factor", "first"]
        plan = immediate_plan(left_use, mapping, constants={"factor": "embedded_only"},
                              operations={"first": "rhs_simm8", "answer": "register"})
        with self.assertRaises(ScalarLeafRejected):
            emit_scalar_leaf(left_use, machine_plan=plan)
        returned, registers = scalar_core("const", 7)
        plan = immediate_plan(returned, registers, constants={"answer": "embedded_only"},
                              operations={})
        with self.assertRaises(ScalarLeafRejected):
            emit_scalar_leaf(returned, machine_plan=plan)

    def test_embedded_values_still_require_complete_inclusive_register_lifetimes(self):
        core, _, plan = selected_binary()
        variants = []
        item = deepcopy(plan); item["value_registers"].pop("factor"); variants.append(item)
        item = deepcopy(plan); item["value_registers"]["answer"] = "r8"; variants.append(item)
        item = deepcopy(plan); item["value_registers"]["factor"] = "r8"; variants.append(item)
        for number, variant in enumerate(variants):
            with self.subTest(case=number), self.assertRaises(ScalarLeafRejected):
                emit_scalar_leaf(core, machine_plan=variant)


    def test_decoded_immediate_policy_refuses_unreviewed_actions_destinations_and_literals(self):
        from types import SimpleNamespace
        from hepta.hia_machine_x64 import Code
        from hepta.hia_safe_core import _leaf_machine_profile
        for action, destination, value in (
            ("cmp", "rax", 7), ("add", "rdi", 7), ("add", "rbx", 7),
            ("add", "r12", 7), ("add", "rax", -1), ("add", "rax", 256),
        ):
            code = Code()
            code.mov_rr("rax", "rdi")
            code.alu_imm(action, destination, value)
            code.alu_imm("and", "rax", 255)
            code.ret()
            text, relocations = code.finalize()
            self.assertEqual(relocations, [])
            machine = SimpleNamespace(code=decode(text))
            with self.subTest(action=action, destination=destination, value=value):
                with self.assertRaises(SafeCoreRejected):
                    _leaf_machine_profile(machine, {"text": text},
                                          scalar_instruction_profile=LEAF_IMMEDIATE_POLICY)

    def test_internal_policy_tuple_is_typed_before_register_membership(self):
        from dataclasses import replace
        from types import SimpleNamespace
        from hepta.hia_safe_core import _leaf_machine_profile
        # First obtain real decoder boundaries, then exercise only the static
        # instruction-shape consumer. No object, SMT execution or native load.
        text = bytes.fromhex("48 89 f8 48 83 c0 07 48 81 e0 ff 00 00 00 c3")
        decoded = decode(text)
        pc, instruction = list(decoded.items())[1]
        _leaf_machine_profile(SimpleNamespace(code=decoded), {"text": text},
                              scalar_instruction_profile=LEAF_IMMEDIATE_POLICY)
        for arguments in ((True, 0, 7), ("add", True, 7), ("add", 0, True),
                          ("add", 0, "7"), ("add", 0), ("add", 0, 7, 9)):
            altered = dict(decoded)
            altered[pc] = replace(instruction, args=arguments)
            with self.subTest(arguments=arguments), self.assertRaises(SafeCoreRejected):
                _leaf_machine_profile(SimpleNamespace(code=altered), {"text": text},
                                      scalar_instruction_profile=LEAF_IMMEDIATE_POLICY)


@unittest.skipUnless(AVAILABLE, "Linux x86-64, GNU ld and pinned Z3 are required")
class ScalarLeafImmediateActualTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory(prefix="hia-scalar-immediates-")
        cls.addClassCleanup(cls.temporary.cleanup)
        cls.root = Path(cls.temporary.name)
        cls.core, cls.plan = composite_core()
        cls.image = emit_scalar_leaf(cls.core, machine_plan=cls.plan)
        cls.path, cls.queries = cls.root / "composite.so", cls.root / "composite-queries"
        cls.commands = []
        cls.build = build_verified_scalar_leaf(
            cls.core, cls.path, machine_plan=cls.plan,
            query_directory=cls.queries, command_log=cls.commands,
        )
        cls.data = cls.path.read_bytes()

    def assert_validation(self, validation, queries):
        from hashlib import sha256
        self.assertEqual(validation["profile"], LEAF_IMMEDIATE_ARTIFACT_PROFILE)
        self.assertEqual(validation["artifact_input_profile"], LEAF_IMMEDIATE_ARTIFACT_PROFILE)
        self.assertEqual(validation["subject"]["scalar_instruction_profile"], LEAF_IMMEDIATE_POLICY)
        self.assertTrue(validation["ok"] and validation["complete"])
        self.assertEqual([row["result"] for row in validation["obligations"]],
                         ["sat", "unsat", "unsat", "unsat", "unsat"])
        self.assertEqual(validation["model_counts"]["maximum_observed_stack_bytes"], 0)
        self.assertEqual(validation["image_binding"]["relocations"], [])
        self.assertEqual(validation["image_binding"]["dynamic_imports"], [])
        self.assertTrue(validation["claims"]["no_explicit_stack_or_caller_memory_access"])
        self.assertFalse(validation["claims"]["machine_checked_isa_refinement_proved"])
        self.assertFalse(validation["checker"]["producer_reemission_used"])
        retained = sorted(queries.glob("*.smt2"))
        self.assertEqual(len(retained), 5)
        for path, row in zip(retained, validation["obligations"]):
            self.assertEqual(path.name, row["query_file"])
            self.assertEqual(sha256(path.read_bytes()).hexdigest(), row["query_sha256"])
        return validation

    def assert_complete_proof(self, build, queries):
        self.assertEqual(build["schema"], "hepta.hia.scalar-leaf-build.v2")
        self.assertEqual(build["profile"], PROFILE_V2)
        self.assertEqual(build["scalar_instruction_profile"], LEAF_IMMEDIATE_POLICY)
        return self.assert_validation(build["validation"], queries)

    @contextmanager
    def loaded(self, path, image, data, validation):
        self.assertTrue(validation["ok"])
        original, _, descriptor = _pin_native_artifact(path)
        self.assertEqual(original, data)
        library, function = None, None
        try:
            library = ctypes.CDLL("/proc/self/fd/" + str(descriptor),
                                  mode=os.RTLD_LOCAL | os.RTLD_NOW)
            function = getattr(library, image.export)
            function.argtypes, function.restype = [ctypes.c_uint64], ctypes.c_uint64
            before = bind_loaded_safe_core_artifact(
                image.object_bytes, data, image.export, descriptor, function,
                artifact_layout=LEAF_LAYOUT,
            )
            self.assertEqual(before["image_binding"], validation["image_binding"])
            self.assertTrue(before["exact_sealed_file_bytes_observed"])
            self.assertTrue(before["exact_live_executable_bytes_observed"])
            self.assertFalse(before["semantic_validation_performed"])
            yield function
            after = bind_loaded_safe_core_artifact(
                image.object_bytes, data, image.export, descriptor, function,
                artifact_layout=LEAF_LAYOUT,
            )
            self.assertEqual(after["image_binding"], before["image_binding"])
            self.assertEqual(after["loaded_executable_sha256"], before["loaded_executable_sha256"])
            self.assertEqual(after["loaded_mapping"], before["loaded_mapping"])
        finally:
            try:
                function = None
                if library is not None:
                    if image.export in vars(library):
                        delattr(library, image.export)
                    _ctypes.dlclose(library._handle)
            finally:
                os.close(descriptor)

    def test_all_alu_forms_have_fresh_proof_and_full_RAX_observations(self):
        self.assertEqual(self.image.scalar_instruction_profile, LEAF_IMMEDIATE_POLICY)
        validation = self.assert_complete_proof(self.build, self.queries)
        self.assertEqual(len(self.commands), 2)
        self.assertNotIn("-lc", self.commands[1]["argv"])
        with self.loaded(self.path, self.image, self.data, validation) as function:
            for high in (0, 0xffffffffffffff00, 0x8000000000000000, 0x123456789abcde00):
                for low in range(256):
                    self.assertEqual(function(high | low), composite_expected(low))

    def test_materialized_constant_supports_both_immediate_and_register_uses(self):
        core, mapping = repeated_constant()
        plan = immediate_plan(
            core, mapping, constants={"factor": "materialize64"},
            operations={"first": "rhs_simm8", "answer": "register"},
        )
        image = emit_scalar_leaf(core, machine_plan=plan)
        body = [i for _, i in list(decode(image.text_bytes).items())[:-2]]
        self.assertEqual(sum(i.op == "imm" for i in body), 1)
        self.assertEqual(sum(i.op == "immediate_alu" for i in body), 1)
        path, queries = self.root / "materialized.so", self.root / "materialized-queries"
        build = build_verified_scalar_leaf(core, path, machine_plan=plan, query_directory=queries)
        validation = self.assert_complete_proof(build, queries)
        with self.loaded(path, image, path.read_bytes(), validation) as function:
            for high in (0, 0xffffffffffffff00):
                for low in range(256):
                    self.assertEqual(function(high | low), ((low + 7) & 255) ^ 7)

    def test_body_immediates_require_explicit_leaf_policy_without_default_widening(self):
        variants = [{"artifact_layout": LEAF_LAYOUT}]
        variants.extend({"artifact_layout": LEAF_LAYOUT, "scalar_instruction_profile": value}
                        for value in ("unreviewed", True, 7, {}, []))
        variants.append({"scalar_instruction_profile": LEAF_IMMEDIATE_POLICY})
        for number, arguments in enumerate(variants):
            queries = self.root / ("rejected-policy-" + str(number))
            with self.subTest(policy=arguments), self.assertRaises(SafeCoreRejected):
                validate_safe_core_artifact(self.core, self.image.object_bytes, self.data,
                                           query_directory=queries, **arguments)
            self.assertEqual(list(queries.glob("*.smt2")), [])

    def test_independent_noncanonical_supplied_bytes_do_not_rerun_the_producer(self):
        from shutil import which
        from unittest.mock import patch
        from hepta.clang_capture import run_bounded
        from hepta.hia_machine_elf import write_elf_object
        core, _, plan = selected_binary()
        # Independent supplied instruction order: use RAX directly, with no
        # producer-assigned r8/rdx copies. This method never loads or calls it.
        text = bytes.fromhex("48 89 f8 48 83 c0 07 48 81 e0 ff 00 00 00 c3")
        self.assertNotEqual(text, emit_scalar_leaf(core, machine_plan=plan).text_bytes)
        obj = write_elf_object(text, [{"name": "calculate", "offset": 0,
                                     "size": len(text), "global": True}], [])
        object_path, final_path = self.root / "independent.o", self.root / "independent.so"
        object_path.write_bytes(obj)
        linked = run_bounded([
            which("ld"), "-m", "elf_x86_64", "-shared", "-z", "defs", "-z", "noexecstack",
            "-z", "relro", "-z", "now", "--build-id=none", "--hash-style=both",
            str(object_path), "-o", str(final_path),
        ], timeout=15, stdout_limit=65536, stderr_limit=65536)
        self.assertEqual(linked.returncode, 0, linked.stderr)
        queries = self.root / "independent-queries"
        with patch("hepta.hia_scalar_leaf.emit_scalar_leaf",
                   side_effect=AssertionError("independent checker must not invoke producer")):
            validation = validate_safe_core_artifact(
                core, obj, final_path.read_bytes(), query_directory=queries,
                artifact_layout=LEAF_LAYOUT, scalar_instruction_profile=LEAF_IMMEDIATE_POLICY,
            )
        self.assert_validation(validation, queries)

        # The identical +7 bytes cannot establish the independently admitted
        # Core +8 result. This is a solver refutation, never a native invocation.
        wrong_core = deepcopy(core)
        wrong_core["functions"][0]["blocks"][0]["ops"][0]["attrs"]["value"] = 8
        with self.assertRaises(SafeCoreRejected) as rejected:
            validate_safe_core_artifact(
                wrong_core, obj, final_path.read_bytes(),
                query_directory=self.root / "wrong-core-queries",
                artifact_layout=LEAF_LAYOUT, scalar_instruction_profile=LEAF_IMMEDIATE_POLICY,
            )
        self.assertEqual(rejected.exception.validation["status"], "refuted")
        self.assertIsNotNone(rejected.exception.counterexample)
        self.assertEqual(rejected.exception.counterexample["obligation"],
                         "core_to_final_image_return_abort_and_caller_bytes")


if __name__ == "__main__":
    unittest.main()
