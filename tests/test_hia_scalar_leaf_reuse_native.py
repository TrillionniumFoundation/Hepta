"""HIA-owned v3 admission, supplied-byte proofs and same-mapping ABI calls.

Native tests require the complete current-source cold report. The host only
serializes plans; direct frame observations exercise HIA liveness/admission.
Each admitted payload is independently proved before its full-RAX calls.
"""
import ast
from copy import deepcopy
import ctypes
import _ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from hepta import hia_scalar_leaf_reuse_protocol as wire
from hepta.hia_agent_assembly import render_assembly
from hepta.hia_native_differential import _pin_native_artifact
from hepta.hia_program import execute_program, verify_program
from hepta.hia_safe_core import (LEAF_ABI_REUSE_ARTIFACT_PROFILE, SafeCoreRejected,
    validate_safe_core_artifact)
from hepta.hia_safe_core_leaf_elf import LEAF_LAYOUT, bind_scalar_leaf_artifact
from hepta.hia_safe_core_loaded import bind_loaded_safe_core_artifact
from hepta.hia_safe_core_x64 import decode
from hepta.hia_scalar_leaf import emit_scalar_leaf, OPERATIONS, VALUE_REGISTERS_V3
from hepta.hia_scalar_leaf_reuse_native import _frame, _inspect_object, emit_native_scalar_leaf_reuse
from tests import test_hia_scalar_leaf_native as previous
from tests import test_hia_scalar_leaf_frame_native as previous_frames
from tests import test_hia_scalar_leaf_immediates_native as immediate
from tests.test_hia_scalar_leaf_immediates import immediate_plan
from tests.test_hia_scalar_leaf_reuse import affine_reuse_plan, reuse_plan, same_operand_core

ROOT = Path(__file__).resolve().parents[1]


def identity(register="rdi"):
    core, _ = previous.fixture()
    return core, reuse_plan(core, {"x": register})


def binary(operation="int.add.wrap", literal=7, *, form="register", register="rdi"):
    core, _ = previous.fixture(operation, literal)
    factor = "r9" if register != "r9" else "r8"
    return core, reuse_plan(core, {"x": register, "factor": factor, "answer": register},
        constants={"factor": "materialize64" if form == "register" else "embedded_only"},
        operations={"answer": form}, reuse={"answer": "reuse_dying_lhs"})


# Select the separate v3 module/protocol/resource for the original installed
# consumer. All its proof, same-mapping and full-RAX checks stay unchanged.
INSTALLED_SCRIPT = (immediate.INSTALLED_SCRIPT
    .replace("hia_scalar_leaf_immediates_native", "hia_scalar_leaf_reuse_native")
    .replace("emit_native_scalar_leaf_immediates", "emit_native_scalar_leaf_reuse")
    .replace("hia_scalar_leaf_immediates_protocol", "hia_scalar_leaf_reuse_protocol")
    .replace("scalar_leaf_immediates_native.hepta", "scalar_leaf_reuse_native.hepta"))


class NativeReuseSourceTests(unittest.TestCase):
    def test_generated_v3_and_historical_sources_fit_original_compiler_limits(self):
        from tools import generate_hia_scalar_leaf_native as v1
        from tools import generate_hia_scalar_leaf_immediates_native as v2
        from tools import generate_hia_scalar_leaf_reuse_native as v3
        for module in (v1, v2, v3):
            document = module.document()
            self.assertEqual(module.SOURCE_PATH.read_bytes(), render_assembly(document).encode())
            self.assertLessEqual(len(document["functions"]), 128)
            self.assertLessEqual(sum(len(fn["blocks"]) for fn in document["functions"]), 1536)
            self.assertLessEqual(sum(len(block["ops"]) for fn in document["functions"]
                                     for block in fn["blocks"]), 8192)
            for fn in document["functions"]:
                self.assertLessEqual(len(fn["blocks"]), 256)
                names = [item["name"] for block in fn["blocks"] for item in block["params"]]
                names += [item["name"] for block in fn["blocks"]
                          for operation in block["ops"] for item in operation["out"]]
                self.assertLess(max(int(name[1:]) for name in names), 2048)

    def test_encoding_object_and_embedded_helpers_retain_v2_author_asts(self):
        from tools import generate_hia_scalar_leaf_immediates_native as v2
        from tools import generate_hia_scalar_leaf_reuse_native as v3
        before = {node.name: ast.dump(node) for node in ast.parse(v2.source_program()).body}
        after = {node.name: ast.dump(node) for node in ast.parse(v3.source_program()).body}
        self.assertEqual(set(after) - set(before), {"reuse"})
        for name in set(before) - v3.REPLACED_FUNCTIONS:
            self.assertEqual(before[name], after[name], name)

    def test_serializer_preserves_explicit_choices_without_hosted_admission(self):
        core, plan = affine_reuse_plan()
        checked = verify_program(core)
        original = deepcopy(plan)
        with patch("hepta.hia_scalar_leaf._plan", side_effect=AssertionError("hosted plan admission")), \
             patch("hepta.hia_scalar_leaf._reuse_plan", side_effect=AssertionError("hosted reuse admission")), \
             patch("hepta.hia_scalar_leaf._instruction_choices", side_effect=AssertionError("hosted form admission")):
            raw, plan_bytes, export = _frame(checked, plan)
            invalid = deepcopy(plan)
            invalid["abi_registers"]["parameter"] = "r8"
            invalid["abi_registers"]["result"] = "unknown"
            invalid["value_registers"]["product"] = "unknown"
            invalid["operand_reuse"]["answer"] = "automatic"
            encoded, _, _ = _frame(checked, invalid)
        self.assertEqual(plan, original)
        self.assertEqual(json.loads(plan_bytes), plan)
        self.assertEqual(raw[-len(export):], export.encode())
        self.assertEqual(struct.unpack_from("<8Q", raw),
                         (wire.MAGIC, 3, 4, 4, len(export), 7, 7, 0))
        self.assertEqual(struct.unpack_from("<Q", raw, 64 + 3 * 64 + 48)[0], 1)
        self.assertEqual(struct.unpack_from("<Q", encoded, 48)[0], 8)
        self.assertEqual(struct.unpack_from("<Q", encoded, 56)[0], 16)
        self.assertEqual(struct.unpack_from("<Q", encoded, 64 + 64 + 8)[0], 16)
        self.assertEqual(struct.unpack_from("<Q", encoded, 64 + 3 * 64 + 48)[0], 255)

    def test_incomplete_untyped_and_old_plans_are_not_serialized(self):
        core, accepted = affine_reuse_plan()
        variants = []
        for field in ("abi_registers", "operand_reuse", "constant_forms", "operation_forms"):
            missing = deepcopy(accepted); missing.pop(field); variants.append(missing)
            untyped = deepcopy(accepted); untyped[field] = []; variants.append(untyped)
        for field, key in (("abi_registers", "result"), ("operand_reuse", "answer"),
                           ("operation_forms", "product"), ("constant_forms", "factor")):
            changed = deepcopy(accepted); changed[field][key] = True; variants.append(changed)
        changed = deepcopy(accepted); changed["operand_reuse"]["factor"] = "copy_lhs"; variants.append(changed)
        changed = deepcopy(accepted); changed["core_sha256"] = "0" * 64; variants.append(changed)
        changed = deepcopy(accepted); changed["instruction_search"] = True; variants.append(changed)
        for plan in variants:
            with self.subTest(plan=plan), self.assertRaises(ValueError):
                _frame(verify_program(core), plan)
        from hepta.hia_scalar_leaf_native import _frame as v1_frame
        from hepta.hia_scalar_leaf_immediates_native import _frame as v2_frame
        from hepta import hia_scalar_leaf_protocol as v1_wire
        from hepta import hia_scalar_leaf_immediates_protocol as v2_wire
        self.assertEqual(len({wire.MAGIC, v1_wire.MAGIC, v2_wire.MAGIC}), 3)
        self.assertEqual(len({wire.MANIFEST_SCHEMA, v1_wire.MANIFEST_SCHEMA, v2_wire.MANIFEST_SCHEMA}), 3)
        for old in (v1_frame, v2_frame):
            with self.assertRaises(ValueError):
                old(verify_program(core), accepted)

    def test_v3_identity_shape_is_separate_from_old_object_bounds(self):
        from hepta.hia_scalar_leaf_native import _inspect_object as old_inspect
        core, plan = identity()
        image = emit_scalar_leaf(core, machine_plan=plan)
        self.assertEqual(image.text_bytes.hex(), "4889f84881e0ff000000c3")
        self.assertEqual(_inspect_object(image.object_bytes, image.export), image.text_bytes)
        with self.assertRaises(ValueError):
            old_inspect(image.object_bytes, image.export)
        old_core, mapping = previous.fixture()
        old = emit_scalar_leaf(old_core, machine_plan=previous.plan_for(old_core, mapping))
        self.assertEqual(old_inspect(old.object_bytes, old.export), old.text_bytes)


@unittest.skipUnless(previous.AVAILABLE, "Linux x86-64, GNU ld and pinned Z3 required")
class NativeReuseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools.build_hia_scalar_leaf_reuse_native import build
        from tools.build_hia_scalar_leaf_immediates_native import build as build_v2
        from tools.build_hia_scalar_leaf_native import build as build_v1
        from hepta.hia_json_preflight_native import NativeHiaJsonImage
        cold_name = os.environ.get("HEPTA_HIA_SOURCE_BUILD_COLD_REPORT")
        if not cold_name:
            raise ValueError("a matching HEPTA_HIA_SOURCE_BUILD_COLD_REPORT is required")
        evidence = os.environ.get("HEPTA_HIA_LEAF_V3_EVIDENCE")
        if evidence:
            cls.root = Path(evidence)
            cls.root.mkdir(mode=0o700, parents=True, exist_ok=False)
        else:
            temporary = tempfile.TemporaryDirectory(prefix="hia-native-leaf-v3-tests-")
            cls.addClassCleanup(temporary.cleanup)
            cls.root = Path(temporary.name)
        cold = Path(cold_name)
        outer = json.loads(cold.read_bytes())
        inner = json.loads(Path(outer["nested_report"]).read_bytes())
        compiler = Path(inner["generations"][-1]["produced_image"])
        cls.manifest = build(cls.root / "producer-v3", compiler, cold)
        cls.pin = sha256(cls.manifest.read_bytes()).hexdigest()
        cls.manifest_v1 = build_v1(cls.root / "producer-v1", compiler, cold)
        cls.pin_v1 = sha256(cls.manifest_v1.read_bytes()).hexdigest()
        cls.manifest_v2 = build_v2(cls.root / "producer-v2", compiler, cold)
        cls.pin_v2 = sha256(cls.manifest_v2.read_bytes()).hexdigest()
        metadata = json.loads(cls.manifest.read_bytes())
        flat = (cls.manifest.parent / "leaf-v3-producer-flat.image.bin").read_bytes()
        cls.native = NativeHiaJsonImage(flat, metadata["image_sha256"])

    @classmethod
    def tearDownClass(cls):
        if hasattr(cls, "native"):
            cls.native._entry = None
            cls.native._mapping.close()

    observe = previous_frames.NativeScalarLeafFrameTests.observe
    reject = previous_frames.NativeScalarLeafFrameTests.reject

    def emit(self, core, plan):
        with patch("hepta.hia_scalar_leaf._plan", side_effect=AssertionError("hosted plan admission")), \
             patch("hepta.hia_scalar_leaf._reuse_plan", side_effect=AssertionError("hosted reuse admission")), \
             patch("hepta.hia_scalar_leaf._instruction_choices", side_effect=AssertionError("hosted form admission")), \
             patch("hepta.hia_scalar_leaf.emit_scalar_leaf", side_effect=AssertionError("hosted emitter")), \
             patch("hepta.hia_program_native.emit_program_machine", side_effect=AssertionError("hosted backend")), \
             patch("hepta.hia_machine_elf.write_elf_object", side_effect=AssertionError("hosted ELF writer")):
            return emit_native_scalar_leaf_reuse(core, machine_plan=plan,
                manifest=self.manifest, manifest_sha256=self.pin)

    def assert_all(self, core, plan, label):
        folder = self.root / label
        folder.mkdir()
        before_input = deepcopy(core), deepcopy(plan)
        image = self.emit(core, plan)
        self.assertEqual((core, plan), before_input)
        reference = emit_scalar_leaf(core, machine_plan=plan)
        self.assertEqual(image.object_bytes, reference.object_bytes)
        self.assertEqual(image.text_bytes, reference.text_bytes)
        self.assertEqual(image.profile, wire.PROFILE)
        self.assertEqual(image.scalar_instruction_profile, wire.INSTRUCTION_PROFILE)
        self.assertEqual(json.loads(image.plan_bytes), plan)
        receipt = image.producer_receipt
        self.assertEqual(receipt["profile"], wire.PRODUCER_PROFILE)
        self.assertTrue(receipt["claims"]["native_abi_and_operand_reuse_admission"])
        self.assertFalse(receipt["claims"]["python_register_allocator_used"])
        self.assertFalse(receipt["claims"]["independent_final_byte_proof"])
        self.assertFalse(receipt["claims"]["production_mcp_activated"])
        self.assertTrue(receipt["capture"]["leader_reaped"])
        self.assertTrue(receipt["capture"]["stdout_complete"])
        instructions = list(decode(image.text_bytes).values())
        self.assertEqual(instructions[-2].op, "immediate_alu")
        self.assertEqual(instructions[-2].args, ("and", 0, 255))
        self.assertEqual(instructions[-1].op, "ret")
        obj, final = folder / "object.o", folder / "final.so"
        obj.write_bytes(image.object_bytes)
        (folder / "core.json").write_text(json.dumps(core, sort_keys=True) + "\n")
        (folder / "plan.json").write_bytes(image.plan_bytes)
        result = subprocess.run([str(Path(shutil.which("ld")).resolve()), "-m", "elf_x86_64",
            "-shared", "-z", "defs", "-z", "noexecstack", "-z", "relro", "-z", "now",
            "--build-id=none", "--hash-style=both", str(obj), "-o", str(final)],
            capture_output=True, timeout=10)
        (folder / "link.stdout").write_bytes(result.stdout)
        (folder / "link.stderr").write_bytes(result.stderr)
        self.assertEqual(result.returncode, 0, result.stderr)
        data = final.read_bytes()
        bound = bind_scalar_leaf_artifact(image.object_bytes, data, image.export)
        self.assertEqual(bound["text"], image.text_bytes)
        with patch("hepta.hia_scalar_leaf_reuse_native.emit_native_scalar_leaf_reuse",
                   side_effect=AssertionError("independent verifier reran native producer")), \
             patch("hepta.hia_scalar_leaf.emit_scalar_leaf", side_effect=AssertionError("reference re-emission")), \
             patch("hepta.hia_program_native.emit_program_machine", side_effect=AssertionError("backend re-emission")):
            validation = validate_safe_core_artifact(core, image.object_bytes, data,
                artifact_layout=LEAF_LAYOUT, scalar_instruction_profile=wire.INSTRUCTION_PROFILE,
                query_directory=folder / "fresh-queries")
        self.assertTrue(validation["ok"])
        self.assertTrue(validation["complete"])
        self.assertEqual(validation["profile"], LEAF_ABI_REUSE_ARTIFACT_PROFILE)
        self.assertEqual([row["result"] for row in validation["obligations"]], ["sat"] + ["unsat"] * 4)
        self.assertEqual(validation["image_binding"], bound["binding"])
        self.assertFalse(validation["checker"]["producer_reemission_used"])
        checked = verify_program(core)
        expected = [execute_program(checked, image.export, [value])["result"] for value in range(256)]
        original, _, descriptor = _pin_native_artifact(final)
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
                    self.assertEqual(function(high | low), expected[low], (label, high, low))
            after = bind_loaded_safe_core_artifact(image.object_bytes, data, image.export,
                descriptor, function, artifact_layout=LEAF_LAYOUT)
            self.assertEqual(before, after)
            record = {"schema": "hepta.native-scalar-leaf-reuse.actual-case.v1",
                "case": label, "status": "passed", "full_rax_correctness_cases": 1024,
                "object_sha256": sha256(image.object_bytes).hexdigest(),
                "artifact_sha256": sha256(data).hexdigest(),
                "machine_text_hex": image.text_bytes.hex(), "machine_text_bytes": len(image.text_bytes),
                "producer_receipt": receipt, "fresh_validation": validation,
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
        return image

    def test_affine_native_bytes_and_identity_keep_the_final_full_rax_mask(self):
        core, plan = affine_reuse_plan()
        image = self.assert_all(core, plan, "affine")
        self.assertEqual(len(image.text_bytes), 29)
        for register in ("rdi", "rax"):
            core, plan = identity(register)
            image = self.assert_all(core, plan, "identity-" + register)
            self.assertEqual(len(image.text_bytes), 11)

    def test_every_operation_and_register_binding_has_actual_native_consumption(self):
        for operation in sorted(OPERATIONS):
            core, _ = previous.fixture(operation)
            if operation == "const":
                plan = reuse_plan(core, {"x": "rdi", "answer": "rax"})
            elif operation == "bit.not":
                plan = reuse_plan(core, {"x": "rdi", "answer": "rdi"},
                                  reuse={"answer": "reuse_dying_lhs"})
            else:
                core, plan = binary(operation)
            with self.subTest(operation=operation):
                self.assert_all(core, plan, "operation-" + operation)
        for register in VALUE_REGISTERS_V3:
            core, plan = binary("int.sub.wrap", register=register)
            with self.subTest(register=register):
                self.assert_all(core, plan, "register-" + register)

    def test_same_dying_operand_and_materialized_constant_lhs(self):
        for operation in sorted(OPERATIONS - {"const", "bit.not"}):
            core = same_operand_core(operation)
            plan = reuse_plan(core, {"x": "rdi", "answer": "rdi"},
                              reuse={"answer": "reuse_dying_lhs"})
            with self.subTest(operation=operation):
                self.assert_all(core, plan, "same-" + operation)
        core, _ = previous.fixture("int.sub.wrap")
        core["functions"][0]["blocks"][0]["ops"][-1]["args"] = ["factor", "x"]
        plan = reuse_plan(core, {"x": "rdi", "factor": "rax", "answer": "rax"},
                          reuse={"answer": "reuse_dying_lhs"})
        self.assert_all(core, plan, "materialized-lhs")

    def test_native_immediates_cover_actions_and_both_exact_widths(self):
        for operation in immediate.ACTIONS:
            for form, literals in (("rhs_simm8", (0, 1, 127)), ("rhs_simm32", (0, 127, 128, 255))):
                for literal in literals:
                    core, plan = binary(operation, literal, form=form)
                    with self.subTest(operation=operation, form=form, literal=literal):
                        image = self.assert_all(core, plan, operation + "-" + form + "-" + str(literal))
                        instructions = list(decode(image.text_bytes).values())
                        self.assertEqual(instructions[0].op, "immediate_alu")
                        self.assertEqual(instructions[0].size, 4 if form == "rhs_simm8" else 7)

    def test_native_maximum_chain_uses_only_explicit_dying_endpoints(self):
        core, mapping = previous.bounded_chain()
        mapping = {name: "r8" if name == "one" else "rdi" for name in mapping}
        operations = {"step_" + str(i): "rhs_simm8" for i in range(1, 64)}
        plan = reuse_plan(core, mapping, constants={"one": "embedded_only"},
                          operations=operations, reuse={name: "reuse_dying_lhs" for name in operations})
        self.assert_all(core, plan, "maximum-chain")
        raw, _, _ = _frame(verify_program(core), plan)
        self.reject(previous_frames.changed(raw, 2, 65))

    def test_native_liveness_refuses_rhs_only_and_still_live_lhs(self):
        cases = []
        core = same_operand_core("int.add.wrap")
        cases.append((core, reuse_plan(core, {"x": "rdi", "answer": "rdi"})))
        for reuse in ("copy_lhs", "reuse_dying_lhs"):
            core, _ = previous.fixture("int.sub.wrap")
            cases.append((core, reuse_plan(core, {"x": "rdi", "factor": "rax", "answer": "rax"},
                                          reuse={"answer": reuse})))
        core, _ = previous.fixture("bit.not")
        block = core["functions"][0]["blocks"][0]
        block["ops"][0]["out"][0]["name"] = "first"
        block["ops"].append({"op": "int.add.wrap", "args": ["first", "x"],
            "out": [{"name": "answer", "type": "u8"}], "attrs": {}})
        cases.append((core, reuse_plan(core, {"x": "rdi", "first": "rdi", "answer": "rax"},
            reuse={"first": "reuse_dying_lhs", "answer": "copy_lhs"})))
        core, _ = previous.fixture("bit.not")
        core["functions"][0]["blocks"][0]["term"]["values"] = ["x"]
        cases.append((core, reuse_plan(core, {"x": "rdi", "answer": "rdi"},
                                      reuse={"answer": "reuse_dying_lhs"})))
        core, _ = previous.fixture("int.add.wrap")
        core["functions"][0]["blocks"][0]["term"]["values"] = ["factor"]
        cases.append((core, reuse_plan(core, {"x": "rdi", "factor": "rax", "answer": "rax"})))
        core, _ = previous.fixture("int.sub.wrap")
        core["functions"][0]["blocks"][0]["ops"][-1]["args"] = ["factor", "x"]
        cases.append((core, reuse_plan(core, {"x": "rdi", "factor": "rax", "answer": "rax"},
            constants={"factor": "embedded_only"}, reuse={"answer": "reuse_dying_lhs"})))
        for number, (core, plan) in enumerate(cases):
            with self.subTest(case=number):
                raw, _, _ = _frame(verify_program(core), plan)
                self.reject(raw)
                with self.assertRaises(ValueError):
                    self.emit(core, plan)

    def test_native_abi_reserved_fields_register_and_form_tags_are_closed(self):
        core, plan = binary()
        raw, _, _ = _frame(verify_program(core), plan)
        self.observe(raw)
        for word, value in ((0, 0), (1, 1), (1, 2), (5, 3), (5, 16),
                            (6, 0), (6, 8), (7, 7), (7, 8),
                            (8 + 6, 1), (8 + 6, 255), (8 + 7, 1),
                            (16 + 6, 2), (16 + 7, 1), (16 + 5, 3),
                            (16 + 1, 3), (16 + 1, 16), (16 + 2, 2), (16 + 3, 2)):
            with self.subTest(word=word, value=value):
                self.reject(previous_frames.changed(raw, word, value))
        for name in ("", "_init", "1bad", "bad-name"):
            header = bytearray(raw[:64 + 2 * 64])
            struct.pack_into("<Q", header, 32, len(name))
            self.reject(bytes(header) + name.encode())
        for short in (b"", raw[:64], raw[:-1], raw + b"\0"):
            self.reject(short)
        for output, scratch in ((4095, 4096), (4096, 4095)):
            self.reject(raw, wire.ABI, capacity=output, workspace=scratch)
        self.observe(raw, capacity=8192, workspace=8192)
        for abi in ({"parameter": "r8", "result": "rax"}, {"parameter": "rdi", "result": "rdi"}):
            invalid = deepcopy(plan); invalid["abi_registers"] = abi
            encoded, _, _ = _frame(verify_program(core), invalid)
            self.reject(encoded)
            with self.assertRaises(ValueError):
                self.emit(core, invalid)

    def test_native_immediate_and_embedded_constraints_are_not_inferred(self):
        cases = [binary("int.add.wrap", 128, form="rhs_simm8"),
                 binary("int.add.wrap", 255, form="rhs_simm8"),
                 binary("int.mul.wrap", 7, form="rhs_simm8")]
        core, _ = previous.fixture("const")
        cases.append((core, reuse_plan(core, {"x": "rdi", "answer": "rax"},
                                      constants={"answer": "embedded_only"})))
        core, _ = previous.fixture("bit.not")
        cases.append((core, reuse_plan(core, {"x": "rdi", "answer": "rdi"},
            operations={"answer": "rhs_simm8"}, reuse={"answer": "reuse_dying_lhs"})))
        core, plan = binary()
        for field, name in (("operand_reuse", "answer"), ("operation_forms", "answer"),
                            ("constant_forms", "factor")):
            invalid = deepcopy(plan); invalid[field][name] = "automatic"
            cases.append((core, invalid))
        for core, plan in cases:
            with self.subTest(plan=plan):
                raw, _, _ = _frame(verify_program(core), plan)
                self.reject(raw)
                with self.assertRaises(ValueError):
                    self.emit(core, plan)

    def test_historical_native_objects_and_protocols_are_unchanged(self):
        from hepta.hia_scalar_leaf_native import emit_native_scalar_leaf
        from hepta.hia_scalar_leaf_immediates_native import emit_native_scalar_leaf_immediates
        core, mapping = previous.affine_fixture()
        original = emit_native_scalar_leaf(core, machine_plan=previous.plan_for(core, mapping),
            manifest=self.manifest_v1, manifest_sha256=self.pin_v1)
        plan2 = immediate_plan(core, mapping, constants={"factor": "materialize64", "one": "embedded_only"},
                               operations={"product": "register", "answer": "rhs_simm8"})
        newer = emit_native_scalar_leaf_immediates(core, machine_plan=plan2,
            manifest=self.manifest_v2, manifest_sha256=self.pin_v2)
        self.assertEqual(original.text_bytes.hex(),
            "4989f849b903000000000000004c89c2490fafd149b80100000000000000"
            "4989d14d01c14c89c84881e0ff000000c3")
        self.assertEqual(newer.text_bytes.hex(),
            "4989f849b903000000000000004c89c2490fafd14989d14983c1014c89c8"
            "4881e0ff000000c3")
        core3, plan3 = affine_reuse_plan()
        for manifest, pin in ((self.manifest_v1, self.pin_v1), (self.manifest_v2, self.pin_v2)):
            with self.assertRaises(ValueError):
                emit_native_scalar_leaf_reuse(core3, machine_plan=plan3,
                    manifest=manifest, manifest_sha256=pin)
        for emit, plan in ((emit_native_scalar_leaf, previous.plan_for(core, mapping)),
                           (emit_native_scalar_leaf_immediates, plan2)):
            with self.assertRaises(ValueError):
                emit(core, machine_plan=plan, manifest=self.manifest, manifest_sha256=self.pin)

    def test_wrong_core_is_refuted_without_loading_the_candidate(self):
        core, plan = binary()
        image = self.assert_all(core, plan, "wrong-core-original")
        data = (self.root / "wrong-core-original/final.so").read_bytes()
        wrong, _ = previous.fixture("int.add.wrap", 8)
        with self.assertRaises(SafeCoreRejected) as caught:
            validate_safe_core_artifact(wrong, image.object_bytes, data,
                artifact_layout=LEAF_LAYOUT, scalar_instruction_profile=wire.INSTRUCTION_PROFILE)
        self.assertEqual(caught.exception.validation["status"], "refuted")

    def test_installed_v3_emits_proves_and_executes_without_checkout_tools(self):
        from tools.hia_selfhost_contract import CONTRACT_PATH, file_digests
        packaging = self.root / "packaging"
        packaging.mkdir()
        source = packaging / "source"
        source.mkdir()
        for name in {*file_digests(), CONTRACT_PATH, "pyproject.toml", "setup.py", "MANIFEST.in"}:
            path = source / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes((ROOT / name).read_bytes())
        result = subprocess.run([sys.executable, "-B", "setup.py", "sdist", "--dist-dir", str(packaging / "sdist")],
            cwd=source, capture_output=True, timeout=60)
        (packaging / "sdist.log").write_bytes(result.stdout + result.stderr)
        self.assertEqual(result.returncode, 0, result.stderr[-4000:])
        archive, = (packaging / "sdist").glob("*.tar.gz")
        result = subprocess.run([sys.executable, "-B", "-m", "pip", "wheel", "--no-deps",
            "--no-build-isolation", "--wheel-dir", str(packaging / "wheels"), str(archive)],
            cwd=packaging, capture_output=True, timeout=60)
        (packaging / "wheel.log").write_bytes(result.stdout + result.stderr)
        self.assertEqual(result.returncode, 0, result.stderr[-4000:])
        wheel, = (packaging / "wheels").glob("*.whl")
        installed = packaging / "installed"
        result = subprocess.run([sys.executable, "-B", "-m", "pip", "install", "--no-deps",
            "--no-index", "--target", str(installed), str(wheel)],
            cwd=packaging, capture_output=True, timeout=60)
        (packaging / "install.log").write_bytes(result.stdout + result.stderr)
        self.assertEqual(result.returncode, 0, result.stderr[-4000:])
        core, plan = binary("bit.xor", 255, form="rhs_simm32")
        image = self.emit(core, plan)
        core_path, plan_path, object_path = (packaging / name for name in
            ("core.json", "plan.json", "source-object.o"))
        core_path.write_text(json.dumps(core))
        plan_path.write_text(json.dumps(plan))
        object_path.write_bytes(image.object_bytes)
        result = subprocess.run([sys.executable, "-I", "-B", "-c", INSTALLED_SCRIPT,
            str(installed), str(self.manifest), self.pin, str(core_path), str(plan_path),
            str(object_path), str(packaging / "consumer")], cwd=packaging,
            capture_output=True, timeout=60)
        (packaging / "consumer.log").write_bytes(result.stdout + result.stderr)
        self.assertEqual(result.returncode, 0, result.stderr[-4000:])
        self.assertEqual(json.loads(result.stdout), {"installed_modules_only": True,
            "actual_calls": 1024, "independent_final_byte_proof": True,
            "same_object_bytes": True, "live_bytes_stable": True})


if __name__ == "__main__":
    unittest.main()
