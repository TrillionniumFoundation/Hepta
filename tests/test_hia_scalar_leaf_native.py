"""Independent final-byte consumers of HIA-owned v1 scalar leaf objects.

Positive API cases require the existing source-build cold-report fixture. A
predecessor compiler or development image is not source qualification.
"""
from contextlib import contextmanager
from copy import deepcopy
import ctypes
import _ctypes
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import platform
import shutil
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_native_differential import _pin_native_artifact
from hepta.hia_program import verify_program
from hepta.hia_safe_core import LEAF_ARTIFACT_PROFILE, SafeCoreRejected, validate_safe_core_artifact
from hepta.hia_safe_core_leaf_elf import LEAF_LAYOUT, bind_scalar_leaf_artifact
from hepta.hia_safe_core_loaded import bind_loaded_safe_core_artifact
from hepta.hia_scalar_leaf import PLAN_SCHEMA, PLAN_SCHEMA_V2, PROFILE, PROFILE_V2, emit_scalar_leaf


def fixture(operation="identity", literal=3, *, name="calculate"):
    params = [{"name": "x", "type": "u8"}]
    output = lambda value: [{"name": value, "type": "u8"}]
    mapping = {"x": "r8"}
    if operation == "identity":
        ops, returned = [], "x"
    elif operation == "const":
        ops = [{"op": "const", "args": [], "out": output("answer"), "attrs": {"value": literal}}]
        mapping["answer"], returned = "r9", "answer"
    elif operation == "bit.not":
        ops = [{"op": "bit.not", "args": ["x"], "out": output("answer"), "attrs": {}}]
        mapping["answer"], returned = "r9", "answer"
    else:
        ops = [
            {"op": "const", "args": [], "out": output("factor"), "attrs": {"value": literal}},
            {"op": operation, "args": ["x", "factor"], "out": output("answer"), "attrs": {}},
        ]
        mapping.update(factor="r9", answer="rdx")
        returned = "answer"
    core = {"schema": "hepta.hia.program.v8", "module": "native_leaf_consumer", "functions": [{
        "name": name, "params": deepcopy(params), "returns": ["u8"], "effects": [], "entry": "entry",
        "blocks": [{"id": "entry", "params": deepcopy(params), "ops": ops,
                    "term": {"op": "ret", "values": [returned]}}],
    }]}
    return core, mapping


def plan_for(core, mapping):
    return {"schema": PLAN_SCHEMA, "profile": PROFILE,
            "core_sha256": verify_program(core).sha256, "value_registers": deepcopy(mapping)}


def affine_fixture():
    core, _ = fixture("int.mul.wrap")
    block = core["functions"][0]["blocks"][0]
    block["ops"][1]["out"][0]["name"] = "product"
    block["ops"].extend([
        {"op": "const", "args": [], "out": [{"name": "one", "type": "u8"}], "attrs": {"value": 1}},
        {"op": "int.add.wrap", "args": ["product", "one"],
         "out": [{"name": "answer", "type": "u8"}], "attrs": {}},
    ])
    return core, {"x": "r8", "factor": "r9", "product": "rdx", "one": "r8", "answer": "r9"}


def bounded_chain(count=64):
    core, mapping = fixture()
    block = core["functions"][0]["blocks"][0]
    block["ops"] = [{"op": "const", "args": [], "out": [{"name": "one", "type": "u8"}],
                     "attrs": {"value": 1}}]
    mapping["one"] = "r9"
    previous = "x"
    for index in range(1, count):
        value = "step_" + str(index)
        block["ops"].append({"op": "int.add.wrap", "args": [previous, "one"],
                            "out": [{"name": value, "type": "u8"}], "attrs": {}})
        mapping[value] = "rdx" if index % 2 else "r8"
        previous = value
    block["term"]["values"] = [previous]
    return core, mapping


AVAILABLE = (platform.system() == "Linux"
             and platform.machine().lower() in {"x86_64", "amd64"}
             and shutil.which("ld") is not None
             and importlib.util.find_spec("z3") is not None)


@unittest.skipUnless(AVAILABLE, "Linux x86-64, GNU ld and pinned Z3 are required")
class NativeScalarLeafConsumerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from hepta.hia_scalar_leaf_native import emit_native_scalar_leaf
        cls.native_emit = staticmethod(emit_native_scalar_leaf)
        cls.temporary = tempfile.TemporaryDirectory(prefix="hia-native-leaf-consumer-")
        cls.addClassCleanup(cls.temporary.cleanup)
        cls.root = Path(cls.temporary.name)
        cold = os.environ.get("HEPTA_HIA_SOURCE_BUILD_COLD_REPORT")
        if not cold:
            raise ValueError("a matching HEPTA_HIA_SOURCE_BUILD_COLD_REPORT is required")
        outer = json.loads(Path(cold).read_bytes())
        if outer["status"] != "COLD_SELFHOST_REPLAY_PASS":
            raise ValueError("source cold report did not pass")
        inner = json.loads(Path(outer["nested_report"]).read_bytes())
        compiler = Path(inner["generations"][-1]["produced_image"])
        from tools.build_hia_scalar_leaf_native import build
        cls.manifest = Path(build(cls.root / "producer", compiler, Path(cold)))
        cls.manifest_pin = sha256(cls.manifest.read_bytes()).hexdigest()
        cls.manifest_value = json.loads(cls.manifest.read_bytes())
        cls.cold_report_sha256 = sha256(Path(cold).read_bytes()).hexdigest()
        cls.images = {}

    def emit(self, core, plan):
        return self.native_emit(core, machine_plan=plan, manifest=self.manifest,
                                manifest_sha256=self.manifest_pin, timeout_seconds=10.0)

    def image(self, core, mapping):
        plan = plan_for(core, mapping)
        key = (verify_program(core).sha256, json.dumps(plan, sort_keys=True))
        if key not in self.images:
            before = deepcopy(core), deepcopy(plan)
            with patch("hepta.hia_scalar_leaf.emit_scalar_leaf",
                       side_effect=AssertionError("native producer must not call the hosted leaf emitter")), \
                 patch("hepta.hia_program_native.emit_program_machine",
                       side_effect=AssertionError("native producer must not call the hosted backend")), \
                 patch("hepta.hia_machine_elf.write_elf_object",
                       side_effect=AssertionError("native producer must write its own ET_REL bytes")):
                image = self.emit(core, plan)
            self.assertEqual((core, plan), before)
            self.assertEqual(image.core_sha256, verify_program(core).sha256)
            self.assertEqual(image.input_sha256, verify_program(core).input_sha256)
            self.assertEqual(json.loads(image.plan_bytes), plan)
            self.assertEqual(image.profile, PROFILE)
            self.assertEqual(image.target, "x86_64-unknown-linux-gnu")
            self.assertEqual(image.export, core["functions"][0]["name"])
            receipt = image.producer_receipt
            expected_receipt = {
                "schema": "hepta.hia.native-scalar-leaf-emission.v1",
                "status": "native_emitted_not_executed",
                "profile": "hepta.hia.native-pure-u8-leaf-producer.x86_64.v1",
                "core_sha256": image.core_sha256, "input_sha256": image.input_sha256,
                "machine_plan_sha256": sha256(image.plan_bytes).hexdigest(),
                "producer_manifest_sha256": self.manifest_pin,
                "cold_report_sha256": self.cold_report_sha256,
                "producer_source_sha256": self.manifest_value["source_sha256"],
                "producer_executable_sha256": self.manifest_value["executable_sha256"],
                "object_sha256": sha256(image.object_bytes).hexdigest(),
                "object_bytes": len(image.object_bytes),
            }
            for key, value in expected_receipt.items():
                self.assertEqual(receipt[key], value, key)
            self.assertTrue(receipt["capture"]["leader_reaped"])
            self.assertTrue(receipt["capture"]["stdout_complete"])
            for claim in ("native_frame_and_plan_admission", "native_instruction_and_elf_bytes",
                          "compiler_executed"):
                self.assertIs(receipt["claims"][claim], True)
            for claim in ("python_emitter_used", "external_assembler_used", "external_linker_used",
                          "fallback_used", "generated_program_executed", "independent_final_byte_proof",
                          "operator_pin_is_correctness_proof", "whole_language_soundness_proved",
                          "production_mcp_activated"):
                self.assertIs(receipt["claims"][claim], False)
            self.assertRegex(image.implementation_sha256, r"^[0-9a-f]{64}$")
            self.assertEqual(image.object_bytes[:4], b"\x7fELF")
            self.assertEqual(struct.unpack_from("<HH", image.object_bytes, 16), (1, 62))
            self.images[key] = image
        return self.images[key]

    def linked(self, core, image, label):
        obj, final = self.root / (label + ".o"), self.root / (label + ".so")
        obj.write_bytes(image.object_bytes)
        result = subprocess.run([
            str(Path(shutil.which("ld")).resolve()), "-m", "elf_x86_64", "-shared",
            "-z", "defs", "-z", "noexecstack", "-z", "relro", "-z", "now",
            "--build-id=none", "--hash-style=both", str(obj), "-o", str(final),
        ], capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
        data = final.read_bytes()
        bound = bind_scalar_leaf_artifact(image.object_bytes, data, image.export)
        self.assertEqual(bound["text"], image.text_bytes)
        self.assertEqual(bound["binding"]["relocations"], [])
        self.assertEqual(bound["binding"]["dynamic_imports"], [])
        with patch("hepta.hia_scalar_leaf_native.emit_native_scalar_leaf",
                   side_effect=AssertionError("independent verifier must not run native producer")), \
             patch("hepta.hia_scalar_leaf.emit_scalar_leaf",
                   side_effect=AssertionError("independent verifier must not re-emit the leaf")), \
             patch("hepta.hia_program_native.emit_program_machine",
                   side_effect=AssertionError("independent verifier must not re-emit general code")):
            validation = validate_safe_core_artifact(
                core, image.object_bytes, data, artifact_layout=LEAF_LAYOUT,
                query_directory=self.root / (label + "-queries"),
            )
        self.assertTrue(validation["ok"])
        self.assertEqual(validation["profile"], LEAF_ARTIFACT_PROFILE)
        self.assertEqual(validation["image_binding"], bound["binding"])
        self.assertEqual([row["result"] for row in validation["obligations"]], ["sat"] + ["unsat"] * 4)
        self.assertEqual(len(list((self.root / (label + "-queries")).glob("*.smt2"))), 5)
        self.assertFalse(validation["checker"]["producer_reemission_used"])
        self.assertFalse(validation["claims"]["machine_checked_isa_refinement_proved"])
        return final, data, validation

    @contextmanager
    def loaded(self, path, image, data, validation):
        original, _, descriptor = _pin_native_artifact(path)
        self.assertEqual(original, data)
        library = None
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
            self.assertTrue(before["exact_live_executable_bytes_observed"])
            self.assertFalse(before["native_function_invoked"])
            yield function
            after = bind_loaded_safe_core_artifact(
                image.object_bytes, data, image.export, descriptor, function,
                artifact_layout=LEAF_LAYOUT,
            )
            self.assertEqual(before, after)
        finally:
            try:
                if library is not None:
                    _ctypes.dlclose(library._handle)
            finally:
                os.close(descriptor)

    def assert_all_u8(self, core, mapping, expected, label):
        image = self.image(core, mapping)
        reference = emit_scalar_leaf(core, machine_plan=plan_for(core, mapping))
        self.assertEqual(image.text_bytes, reference.text_bytes)
        self.assertEqual(image.object_bytes, reference.object_bytes)
        path, data, validation = self.linked(core, image, label)
        with self.loaded(path, image, data, validation) as function:
            for high in (0, 0xffffffffffffff00, 0x8000000000000000, 0x123456789abcde00):
                for low in range(256):
                    self.assertEqual(function(high | low), expected(low) & 255,
                                     (label, hex(high), low))

    def test_every_admitted_operation_has_real_final_bytes_proof_and_full_rax(self):
        expected = {
            "identity": lambda value: value,
            "const": lambda value: 3,
            "int.add.wrap": lambda value: value + 3,
            "int.sub.wrap": lambda value: value - 3,
            "int.mul.wrap": lambda value: value * 3,
            "bit.and": lambda value: value & 3,
            "bit.or": lambda value: value | 3,
            "bit.xor": lambda value: value ^ 3,
            "bit.not": lambda value: ~value,
        }
        for operation, reference in expected.items():
            with self.subTest(operation=operation):
                core, mapping = fixture(operation)
                self.assert_all_u8(core, mapping, reference, "op-" + operation)

    def test_reused_dead_registers_keep_inclusive_lifetimes_and_affine_semantics(self):
        core, mapping = affine_fixture()
        self.assert_all_u8(core, mapping, lambda value: 3 * value + 1, "affine-reuse")
        bad = plan_for(core, mapping)
        bad["value_registers"]["product"] = "r8"
        with self.assertRaises(ValueError):
            self.emit(core, bad)

    def test_maximum_operation_and_export_name_boundaries_are_actual_objects(self):
        core, mapping = bounded_chain(64)
        self.assert_all_u8(core, mapping, lambda value: value + 63, "maximum-operations")
        # Core identifiers stop at 128 bytes; the raw HIA frame separately
        # admits 192 and is exercised without Core by the frame test module.
        named, registers = fixture(name="x" * 128)
        image = self.image(named, registers)
        self.assertEqual(image.export, "x" * 128)
        self.assertEqual(image.object_bytes, emit_scalar_leaf(
            named, machine_plan=plan_for(named, registers)).object_bytes)
        overlong, overlong_mapping = fixture(name="x" * 129)
        with self.assertRaisesRegex(ValueError, "E_HIA_NAME"):
            plan_for(overlong, overlong_mapping)
        too_many, too_many_mapping = bounded_chain(65)
        with self.assertRaises(ValueError):
            self.emit(too_many, plan_for(too_many, too_many_mapping))

    def test_valid_v2_instruction_choices_remain_outside_native_v1(self):
        core, mapping = fixture("int.add.wrap")
        plan = plan_for(core, mapping)
        plan.update(schema=PLAN_SCHEMA_V2, profile=PROFILE_V2,
                    constant_forms={"factor": "materialize64"},
                    operation_forms={"answer": "register"})
        self.assertEqual(emit_scalar_leaf(core, machine_plan=plan).profile, PROFILE_V2)
        with self.assertRaises(ValueError):
            self.emit(core, plan)

    def test_unsupported_scope_incomplete_plans_and_other_registers_refuse(self):
        core, mapping = fixture("int.add.wrap")
        original = plan_for(core, mapping)
        variants = []
        missing = deepcopy(original); missing["value_registers"].pop("factor"); variants.append(missing)
        other = deepcopy(original); other["value_registers"]["answer"] = "rbx"; variants.append(other)
        changed = deepcopy(original); changed["core_sha256"] = "0" * 64; variants.append(changed)
        inferred = deepcopy(original); inferred["implicit_optimizer"] = True; variants.append(inferred)
        for plan in variants:
            with self.subTest(plan=plan), self.assertRaises(ValueError):
                self.emit(core, plan)
        wide = deepcopy(core)
        fn = wide["functions"][0]
        fn["params"][0]["type"] = fn["returns"][0] = fn["blocks"][0]["params"][0]["type"] = "u32"
        for op in fn["blocks"][0]["ops"]:
            op["out"][0]["type"] = "u32"
        with self.assertRaises(ValueError):
            self.emit(wide, plan_for(wide, mapping))
        checked, registers = fixture("int.add.checked")
        checked["functions"][0]["effects"] = ["trap"]
        with self.assertRaises(ValueError):
            self.emit(checked, plan_for(checked, registers))

    def test_independent_wrong_core_refutes_before_any_consumer_load(self):
        core, mapping = fixture("int.add.wrap")
        image = self.image(core, mapping)
        _, data, _ = self.linked(core, image, "refutation-source")
        wrong, _ = fixture("int.add.wrap", literal=4)
        with patch("hepta.hia_scalar_leaf_native.emit_native_scalar_leaf",
                   side_effect=AssertionError("verifier must not invoke producer")), \
             patch("hepta.hia_scalar_leaf.emit_scalar_leaf",
                   side_effect=AssertionError("verifier must not re-emit a reference")), \
             self.assertRaises(SafeCoreRejected) as caught:
            validate_safe_core_artifact(wrong, image.object_bytes, data, artifact_layout=LEAF_LAYOUT)
        self.assertEqual(caught.exception.validation["status"], "refuted")
        self.assertIsNotNone(caught.exception.counterexample)

    def test_timeout_and_manifest_identity_cannot_be_implicitly_replaced(self):
        core, mapping = fixture()
        plan = plan_for(core, mapping)
        for timeout in (0, -1, True, float("nan"), float("inf")):
            with self.subTest(timeout=timeout), self.assertRaises(ValueError):
                self.native_emit(core, machine_plan=plan, manifest=self.manifest,
                                 manifest_sha256=self.manifest_pin, timeout_seconds=timeout)
        wrong_pin = "0" * 64 if self.manifest_pin != "0" * 64 else "1" * 64
        with self.assertRaises(ValueError):
            self.native_emit(core, machine_plan=plan, manifest=self.manifest,
                             manifest_sha256=wrong_pin, timeout_seconds=10.0)


if __name__ == "__main__":
    unittest.main()
