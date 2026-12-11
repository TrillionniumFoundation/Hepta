"""Real zero-import ELF, independent SMT and sealed loaded-byte leaf controls."""
from contextlib import contextmanager
from copy import deepcopy
import ctypes
import _ctypes
import importlib.util
import os
from pathlib import Path
import platform
import shutil
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_machine_elf import write_elf_object
from hepta.hia_machine_x64 import Code
from hepta.hia_native_differential import _pin_native_artifact
from hepta.hia_program import verify_program
from hepta.hia_program_native import compile_program_machine, emit_program_machine
from hepta.hia_safe_core import LEAF_ARTIFACT_PROFILE, SafeCoreRejected, validate_safe_core_artifact
from hepta.hia_safe_core_elf import _ELF, SafeCoreELFRejected, bind_final_artifact
from hepta.hia_safe_core_leaf_elf import LEAF_LAYOUT, bind_scalar_leaf_artifact
from hepta.hia_safe_core_loaded import SafeCoreLoadedRejected, bind_loaded_safe_core_artifact
from hepta.hia_safe_core_x64 import decode
from hepta.hia_scalar_leaf import (OPERATIONS, PLAN_SCHEMA, PROFILE, ScalarLeafRejected,
                                    build_verified_scalar_leaf, emit_scalar_leaf)


def scalar_core(op="int.mul.wrap", constant=3):
    params = [{"name": "x", "type": "u8"}]
    outputs = lambda name: [{"name": name, "type": "u8"}]
    if op == "bit.not":
        ops = [{"op": op, "args": ["x"], "out": outputs("answer"), "attrs": {}}]
        mapping = {"x": "r8", "answer": "r9"}
    elif op == "const":
        ops = [{"op": "const", "args": [], "out": outputs("answer"), "attrs": {"value": constant}}]
        mapping = {"x": "r8", "answer": "r9"}
    else:
        ops = [{"op": "const", "args": [], "out": outputs("factor"), "attrs": {"value": constant}},
               {"op": op, "args": ["x", "factor"], "out": outputs("answer"), "attrs": {}}]
        mapping = {"x": "r8", "factor": "r9", "answer": "rdx"}
    core = {"schema": "hepta.hia.program.v1", "module": "scalar_leaf_tests", "functions": [{
        "name": "calculate", "params": deepcopy(params), "returns": ["u8"], "effects": [], "entry": "entry",
        "blocks": [{"id": "entry", "params": deepcopy(params), "ops": ops,
                    "term": {"op": "ret", "values": ["answer"]}}]}]}
    return core, mapping


def affine_core():
    core, _ = scalar_core()
    block = core["functions"][0]["blocks"][0]
    block["ops"][1]["out"][0]["name"] = "product"
    block["ops"].extend([
        {"op": "const", "args": [], "out": [{"name": "one", "type": "u8"}], "attrs": {"value": 1}},
        {"op": "int.add.wrap", "args": ["product", "one"],
         "out": [{"name": "answer", "type": "u8"}], "attrs": {}}])
    return core, {"x": "r8", "factor": "r9", "product": "rdx", "one": "r8", "answer": "r9"}


def plan_for(core, mapping):
    return {"schema": PLAN_SCHEMA, "profile": PROFILE, "core_sha256": verify_program(core).sha256,
            "value_registers": deepcopy(mapping)}


class ScalarLeafAdmissionTests(unittest.TestCase):
    def test_complete_explicit_plan_and_inclusive_lifetimes(self):
        core, mapping = affine_core()
        plan = plan_for(core, mapping)
        image = emit_scalar_leaf(core, machine_plan=plan)
        self.assertEqual(image.profile, PROFILE)
        self.assertEqual(len(decode(image.text_bytes)), 10)
        self.assertEqual(plan["value_registers"], mapping)
        variants = []
        missing = deepcopy(plan); missing["value_registers"].pop("factor"); variants.append(missing)
        interference = deepcopy(plan); interference["value_registers"]["product"] = "r8"; variants.append(interference)
        saved = deepcopy(plan); saved["value_registers"]["product"] = "rbx"; variants.append(saved)
        unknown = deepcopy(plan); unknown["implicit_optimizer"] = True; variants.append(unknown)
        wrong_core = deepcopy(plan); wrong_core["core_sha256"] = "0" * 64; variants.append(wrong_core)
        for variant in variants:
            with self.subTest(plan=variant), self.assertRaises(ScalarLeafRejected):
                emit_scalar_leaf(core, machine_plan=variant)

    def test_scoped_types_effects_and_selected_helpers_fail_closed(self):
        core, mapping = scalar_core("int.add.checked")
        core["functions"][0]["effects"] = ["trap"]
        with self.assertRaises(ScalarLeafRejected):
            emit_scalar_leaf(core, machine_plan=plan_for(core, mapping))
        core, mapping = scalar_core()
        wide = deepcopy(core)
        fn = wide["functions"][0]
        fn["params"][0]["type"] = fn["returns"][0] = fn["blocks"][0]["params"][0]["type"] = "u32"
        for op in fn["blocks"][0]["ops"]:
            op["out"][0]["type"] = "u32"
        with self.assertRaises(ScalarLeafRejected):
            emit_scalar_leaf(wide, machine_plan=plan_for(wide, mapping))
        plan = plan_for(core, mapping)
        with patch.dict(os.environ, {"HEPTA_HIA_CORE_EMITTER_MANIFEST": "explicit-unsupported-selection"}):
            with self.assertRaisesRegex(ScalarLeafRejected, "no native-helper composition"):
                emit_scalar_leaf(core, machine_plan=plan)


AVAILABLE = (platform.system() == "Linux" and platform.machine().lower() in {"x86_64", "amd64"}
             and shutil.which("ld") is not None and importlib.util.find_spec("z3") is not None)


@unittest.skipUnless(AVAILABLE, "Linux x86-64, GNU ld and pinned Z3 are required")
class ScalarLeafActualTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory(prefix="hia-scalar-leaf-")
        cls.addClassCleanup(cls.temporary.cleanup)
        cls.root = Path(cls.temporary.name)
        cls.core, mapping = affine_core()
        cls.plan = plan_for(cls.core, mapping)
        cls.image = emit_scalar_leaf(cls.core, machine_plan=cls.plan)
        cls.path = cls.root / "affine.so"
        cls.commands = []
        cls.build = build_verified_scalar_leaf(cls.core, cls.path, machine_plan=cls.plan,
                                               command_log=cls.commands)
        cls.data = cls.path.read_bytes()

    @contextmanager
    def loaded(self, path, image, data, validation):
        self.assertTrue(validation["ok"])
        self.assertEqual(validation["profile"], LEAF_ARTIFACT_PROFILE)
        original, _, descriptor = _pin_native_artifact(path)
        self.assertEqual(original, data)
        library = None
        try:
            library = ctypes.CDLL("/proc/self/fd/" + str(descriptor), mode=os.RTLD_LOCAL | os.RTLD_NOW)
            function = getattr(library, image.export)
            # Deliberately pass dirty high bits and observe ALL of RAX. This
            # is stronger than a C uint8 return/argument observation alone.
            function.argtypes, function.restype = [ctypes.c_uint64], ctypes.c_uint64
            binding = bind_loaded_safe_core_artifact(image.object_bytes, data, image.export,
                                                     descriptor, function, artifact_layout=LEAF_LAYOUT)
            self.assertEqual(binding["image_binding"], validation["image_binding"])
            self.assertTrue(binding["exact_live_executable_bytes_observed"])
            self.assertFalse(binding["semantic_validation_performed"])
            self.assertFalse(binding["native_function_invoked"])
            yield descriptor, function, binding
        finally:
            try:
                if library is not None:
                    _ctypes.dlclose(library._handle)
            finally:
                os.close(descriptor)

    def link_supplied(self, text, name):
        obj = write_elf_object(text, [{"name": "calculate", "offset": 0, "size": len(text), "global": True}], [])
        object_path, final_path = self.root / (name + ".o"), self.root / (name + ".so")
        object_path.write_bytes(obj)
        result = subprocess.run(["ld", "-m", "elf_x86_64", "-shared", "-z", "defs", "-z", "noexecstack",
            "-z", "relro", "-z", "now", "--build-id=none", "--hash-style=both", str(object_path),
            "-o", str(final_path)], capture_output=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        return obj, final_path.read_bytes()

    def test_affine_actual_elf_smt_and_loaded_bytes_all_u8_inputs(self):
        validation = self.build["validation"]
        self.assertEqual([r["result"] for r in validation["obligations"]], ["sat"] + ["unsat"] * 4)
        self.assertEqual(validation["model_counts"]["maximum_observed_stack_bytes"], 0)
        self.assertEqual(validation["model_counts"]["decoded_instructions"], 10)
        self.assertEqual(validation["image_binding"]["relocations"], [])
        self.assertEqual(validation["image_binding"]["dynamic_imports"], [])
        self.assertTrue(validation["claims"]["no_explicit_stack_or_caller_memory_access"])
        self.assertFalse(validation["claims"]["machine_checked_isa_refinement_proved"])
        self.assertFalse(self.build["claims"]["self_hosted"])
        self.assertEqual(len(self.commands), 2)
        self.assertNotIn("-lc", self.commands[1]["argv"])
        with self.loaded(self.path, self.image, self.data, validation) as (_, function, _):
            for high in (0, 0xffffffffffffff00, 0x8000000000000000, 0x123456789abcde00):
                for low in range(256):
                    self.assertEqual(function(high | low), (3 * low + 1) & 255)

    def test_each_admitted_operation_has_real_proof_and_loaded_results(self):
        expected = {"const": lambda x: 3, "int.add.wrap": lambda x: x + 3,
                    "int.sub.wrap": lambda x: x - 3, "int.mul.wrap": lambda x: x * 3,
                    "bit.and": lambda x: x & 3, "bit.or": lambda x: x | 3,
                    "bit.xor": lambda x: x ^ 3, "bit.not": lambda x: ~x}
        self.assertEqual(set(expected), set(OPERATIONS))
        for op in sorted(expected):
            with self.subTest(operation=op):
                core, mapping = scalar_core(op)
                plan = plan_for(core, mapping)
                image = emit_scalar_leaf(core, machine_plan=plan)
                path = self.root / (op + ".so")
                report = build_verified_scalar_leaf(core, path, machine_plan=plan)
                data = path.read_bytes()
                with self.loaded(path, image, data, report["validation"]) as (_, function, _):
                    for high in (0, 0xffffffffffffff00):
                        for low in range(256):
                            self.assertEqual(function(high | low), expected[op](low) & 255)

    def test_independent_noncanonical_bytes_and_wrong_core_control(self):
        code = Code()
        code.mov_rr("rax", "rdi"); code.mov_imm("r8", 3); code.imul("rax", "r8")
        code.mov_imm("r9", 1); code.add("rax", "r9"); code.alu_imm("and", "rax", 255); code.ret()
        text, relocations = code.finalize()
        self.assertEqual(relocations, [])
        self.assertNotEqual(text, self.image.text_bytes)
        obj, final = self.link_supplied(text, "independent")
        with patch("hepta.hia_scalar_leaf.emit_scalar_leaf", side_effect=AssertionError("producer must not run")):
            validation = validate_safe_core_artifact(self.core, obj, final, artifact_layout=LEAF_LAYOUT)
        self.assertTrue(validation["ok"])
        self.assertFalse(validation["checker"]["producer_reemission_used"])
        wrong = deepcopy(self.core)
        wrong["functions"][0]["blocks"][0]["ops"][0]["attrs"]["value"] = 2
        with self.assertRaises(SafeCoreRejected) as observed:
            validate_safe_core_artifact(wrong, obj, final, artifact_layout=LEAF_LAYOUT)
        self.assertEqual(observed.exception.validation["status"], "refuted")
        self.assertIsNotNone(observed.exception.counterexample)

    def test_old_wrapper_profile_is_unchanged_and_layouts_do_not_alias(self):
        with self.assertRaises(SafeCoreELFRejected):
            bind_final_artifact(self.image.object_bytes, self.data, "calculate")
        checked = verify_program(self.core)
        old = emit_program_machine(checked)
        path = self.root / "old-wrapper.so"
        compile_program_machine(old, program=checked, output=path, linker="ld")
        data = path.read_bytes()
        self.assertTrue(validate_safe_core_artifact(self.core, old.object_bytes, data)["ok"])
        with self.assertRaises(SafeCoreELFRejected):
            bind_scalar_leaf_artifact(old.object_bytes, data, "calculate")
        with self.assertRaisesRegex(SafeCoreRejected, "unknown supplied-artifact layout"):
            validate_safe_core_artifact(self.core, self.image.object_bytes, self.data, artifact_layout="unreviewed")

    def test_nonleaf_instruction_shapes_are_refused_before_loading(self):
        for name in ("stack", "missing-mask"):
            code = Code()
            if name == "stack":
                code.push("rax"); code.pop("rax")
            code.mov_rr("rax", "rdi")
            if name != "missing-mask":
                code.alu_imm("and", "rax", 255)
            code.ret()
            obj, final = self.link_supplied(code.finalize()[0], name)
            with self.subTest(shape=name), self.assertRaisesRegex(SafeCoreRejected, "leaf machine"):
                validate_safe_core_artifact(self.core, obj, final, artifact_layout=LEAF_LAYOUT)

    def test_loader_authorities_and_permissions_have_static_rejection_controls(self):
        # These immutable metadata-only controls are NEVER loaded or executed.
        elf = _ELF(self.data, 3)
        phoff = struct.unpack_from("<Q", self.data, 32)[0]
        shoff = struct.unpack_from("<Q", self.data, 40)[0]
        changes = []
        for index, segment in enumerate(elf.segments):
            at = phoff + index * 56
            if segment["type"] == 2:
                changes.append(("dynamic-table", at + 8, "<Q", segment["offset"] + 8))
            if segment["type"] == 0x6474E552:
                changes.append(("relro-range", at + 32, "<Q", segment["filesz"] - 1))
            if segment["type"] == 1 and segment["flags"] == 5:
                changes.append(("writable-executable", at + 4, "<I", 7))
                changes.append(("executable-extent", at + 32, "<Q", segment["filesz"] - 1))
        symbols = elf.section(".dynsym")
        changes.append(("symbol-allocation", shoff + symbols["index"] * 64 + 8, "<Q", 0))
        changes.append(("entry-offset", symbols["offset"] + 24 + 8, "<Q", elf.section(".text")["addr"] + 1))
        dynamic = elf.section(".dynamic")
        for at in range(dynamic["offset"], dynamic["offset"] + dynamic["size"], 16):
            tag, value = struct.unpack_from("<QQ", self.data, at)
            if tag == 4:
                changes.append(("hash-pointer", at + 8, "<Q", value + 8))
            if tag == 30:
                changes.append(("dependency-tag", at, "<Q", 1))
        for label, at, fmt, value in changes:
            candidate = bytearray(self.data)
            struct.pack_into(fmt, candidate, at, value)
            with self.subTest(authority=label), self.assertRaises(ValueError):
                bind_scalar_leaf_artifact(self.image.object_bytes, bytes(candidate), "calculate")

    def test_loaded_bytes_require_the_owned_sealed_mapping_and_explicit_layout(self):
        with self.loaded(self.path, self.image, self.data, self.build["validation"]) as (descriptor, function, _):
            _, _, other = _pin_native_artifact(self.path)
            try:
                with self.assertRaises(SafeCoreLoadedRejected):
                    bind_loaded_safe_core_artifact(self.image.object_bytes, self.data, "calculate",
                                                  other, function, artifact_layout=LEAF_LAYOUT)
                with self.assertRaisesRegex(SafeCoreLoadedRejected, "unknown loaded-artifact layout"):
                    bind_loaded_safe_core_artifact(self.image.object_bytes, self.data, "calculate",
                                                  descriptor, function, artifact_layout="unreviewed")
            finally:
                os.close(other)
            self.assertEqual(function(255), 254)

    def test_proof_failure_cannot_publish_an_artifact(self):
        destination = self.root / "must-not-publish.so"
        with patch("hepta.hia_safe_core.validate_safe_core_artifact", side_effect=SafeCoreRejected("controlled rejection")):
            with self.assertRaisesRegex(SafeCoreRejected, "controlled rejection"):
                build_verified_scalar_leaf(self.core, destination, machine_plan=self.plan)
        self.assertFalse(destination.exists())


if __name__ == "__main__":
    unittest.main()
