"""HIA-produced v3 objects, independent supplied-byte proofs and real ABI calls.

Native tests require the complete current-source cold report. Neither a
predecessor compiler nor a development-only fixed point qualifies this suite.
Malformed plans/frames are refused without executing any emitted payload.
"""
import ast
from copy import deepcopy
from hashlib import sha256
import itertools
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

from hepta import hia_scalar_leaf_scaled_address_protocol as wire
from hepta.hia_agent_assembly import render_assembly
from hepta.hia_program import verify_program
from hepta.hia_safe_core import (LEAF_SCALED_ADDRESS_ARTIFACT_PROFILE, SafeCoreRejected,
    validate_safe_core_artifact)
from hepta.hia_safe_core_leaf_elf import LEAF_LAYOUT, bind_scalar_leaf_artifact
from hepta.hia_safe_core_x64 import decode
from hepta.hia_scalar_leaf import emit_scalar_leaf
from hepta.hia_scalar_leaf_scaled_address_native import emit_native_scalar_leaf_scaled_address
from tests import test_hia_scalar_leaf_native as previous
from tests import test_hia_scalar_leaf_frame_native as previous_frames
from tests.test_hia_scalar_leaf_immediates import (
    immediate_plan as v2_immediate_plan, repeated_constant,
    composite_core as v2_composite_core, composite_expected,
)

from tests import test_hia_scalar_leaf_scaled_address as scaled_controls

def immediate_plan(core, mapping, **kwargs):
    plan = v2_immediate_plan(core, mapping, **kwargs)
    plan.update(schema=wire.PLAN_SCHEMA, profile=wire.PROFILE)
    return plan

def composite_core():
    core, plan = v2_composite_core()
    plan.update(schema=wire.PLAN_SCHEMA, profile=wire.PROFILE)
    return core, plan

ROOT = Path(__file__).resolve().parents[1]
ACTIONS = {
    "int.add.wrap": lambda x, c: x + c,
    "int.sub.wrap": lambda x, c: x - c,
    "bit.and": lambda x, c: x & c,
    "bit.or": lambda x, c: x | c,
    "bit.xor": lambda x, c: x ^ c,
}

INSTALLED_SCRIPT = r'''
import importlib.abc, json, os, sys
from pathlib import Path
installed, manifest, pin, core_path, plan_path, expected_path, output = sys.argv[1:]
sys.path.insert(0, installed)
class NoTools(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname == 'tools' or fullname.startswith('tools.'):
            raise AssertionError('installed emitter borrowed authoring tools')
sys.meta_path.insert(0, NoTools())
import ctypes, _ctypes, shutil, subprocess
from unittest.mock import patch
from hepta.hia_scalar_leaf_scaled_address_native import emit_native_scalar_leaf_scaled_address
from hepta.hia_scalar_leaf_native import _source_path
from hepta.hia_scalar_leaf_scaled_address_protocol import INSTRUCTION_PROFILE
from hepta.hia_safe_core import validate_safe_core_artifact
from hepta.hia_safe_core_leaf_elf import LEAF_LAYOUT
from hepta.hia_safe_core_loaded import bind_loaded_safe_core_artifact
from hepta.hia_native_differential import _pin_native_artifact
core, plan = json.loads(Path(core_path).read_bytes()), json.loads(Path(plan_path).read_bytes())
resource = _source_path('examples/hia_bootstrap/scalar_leaf_scaled_address_native.hepta')
assert resource.resolve().is_relative_to(Path(installed).resolve())
with patch('hepta.hia_scalar_leaf.emit_scalar_leaf', side_effect=AssertionError('hosted emitter')), \
     patch('hepta.hia_program_native.emit_program_machine', side_effect=AssertionError('hosted backend')), \
     patch('hepta.hia_machine_elf.write_elf_object', side_effect=AssertionError('hosted ELF writer')):
    image = emit_native_scalar_leaf_scaled_address(core, machine_plan=plan,
        manifest=manifest, manifest_sha256=pin)
assert image.object_bytes == Path(expected_path).read_bytes()
directory = Path(output)
directory.mkdir()
obj, final = directory / 'installed.o', directory / 'installed.so'
obj.write_bytes(image.object_bytes)
subprocess.run([shutil.which('ld'), '-m', 'elf_x86_64', '-shared', '-z', 'defs',
    '-z', 'noexecstack', '-z', 'relro', '-z', 'now', '--build-id=none',
    '--hash-style=both', str(obj), '-o', str(final)], check=True,
    capture_output=True, timeout=10)
data = final.read_bytes()
validation = validate_safe_core_artifact(core, image.object_bytes, data,
    artifact_layout=LEAF_LAYOUT, scalar_instruction_profile=INSTRUCTION_PROFILE,
    query_directory=directory / 'queries')
assert validation['ok']
raw, _, fd = _pin_native_artifact(final)
assert raw == data
library = None
calls = 0
try:
    library = ctypes.CDLL('/proc/self/fd/' + str(fd), mode=os.RTLD_LOCAL | os.RTLD_NOW)
    function = getattr(library, image.export)
    function.argtypes, function.restype = [ctypes.c_uint64], ctypes.c_uint64
    before = bind_loaded_safe_core_artifact(image.object_bytes, data, image.export,
        fd, function, artifact_layout=LEAF_LAYOUT)
    assert before['image_binding'] == validation['image_binding']
    assert before['exact_live_executable_bytes_observed']
    for high in (0, 0xffffffffffffff00, 0x8000000000000000, 0x123456789abcde00):
        for low in range(256):
            assert function(high | low) == ((low * 5) & 255)
            calls += 1
    after = bind_loaded_safe_core_artifact(image.object_bytes, data, image.export,
        fd, function, artifact_layout=LEAF_LAYOUT)
    assert before == after
finally:
    if library is not None:
        _ctypes.dlclose(library._handle)
    os.close(fd)
for name, module in tuple(sys.modules.items()):
    if name == 'hepta' or name.startswith('hepta.'):
        assert Path(module.__file__).resolve().is_relative_to(Path(installed).resolve())
(directory / 'validation.json').write_text(json.dumps(validation, indent=2) + '\n')
print(json.dumps({'installed_modules_only': True, 'actual_calls': calls,
    'independent_final_byte_proof': validation['ok'], 'same_object_bytes': True,
    'live_bytes_stable': before == after}))
'''


def selected(operation="int.add.wrap", literal=7, form="rhs_simm8", embedded=True):
    core, mapping = previous.fixture(operation, literal)
    return core, mapping, immediate_plan(core, mapping,
        constants={"factor": "embedded_only" if embedded else "materialize64"},
        operations={"answer": form})


class NativeScaledAddressSourceTests(unittest.TestCase):
    def test_generated_source_and_unmodified_v1_fit_the_original_limits(self):
        from tools import generate_hia_scalar_leaf_native as v1
        from tools import generate_hia_scalar_leaf_scaled_address_native as v3
        for module in (v1, v3):
            value = module.document()
            self.assertEqual(module.SOURCE_PATH.read_bytes(), render_assembly(value).encode())
            self.assertLessEqual(len(value["functions"]), 128)
            self.assertLessEqual(sum(len(f["blocks"]) for f in value["functions"]), 1536)
            self.assertLessEqual(sum(len(b["ops"]) for f in value["functions"]
                                     for b in f["blocks"]), 8192)
            for function in value["functions"]:
                self.assertLessEqual(len(function["blocks"]), 256)
                names = [p["name"] for b in function["blocks"] for p in b["params"]]
                names += [p["name"] for b in function["blocks"] for op in b["ops"]
                          for p in op["out"]]
                self.assertLess(max(int(name[1:]) for name in names), 2048)

    def test_object_and_encoding_helpers_retain_identical_author_asts(self):
        from tools import generate_hia_scalar_leaf_native as v1
        from tools import generate_hia_scalar_leaf_scaled_address_native as v3
        before = {node.name: ast.dump(node) for node in ast.parse(v1.source_program()).body}
        after = {node.name: ast.dump(node) for node in ast.parse(v3.source_program()).body}
        self.assertEqual(set(after) - set(before), {"embedded"})
        for name in set(before) - v3.REPLACED_FUNCTIONS:
            self.assertEqual(before[name], after[name], name)

    def test_v1_frames_and_manifests_remain_distinct(self):
        from hepta import hia_scalar_leaf_protocol as v1
        from hepta.hia_scalar_leaf_native import _frame
        core, _, plan = selected()
        self.assertNotEqual(wire.MAGIC, v1.MAGIC)
        self.assertNotEqual(wire.MANIFEST_SCHEMA, v1.MANIFEST_SCHEMA)
        self.assertNotEqual(wire.PRODUCER_PROFILE, v1.PRODUCER_PROFILE)
        with self.assertRaises(ValueError):
            _frame(verify_program(core), plan)


@unittest.skipUnless(previous.AVAILABLE, "Linux x86-64, GNU ld and pinned Z3 required")
class NativeScaledAddressTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools.build_hia_scalar_leaf_scaled_address_native import build
        from tools.build_hia_scalar_leaf_native import build as build_v1
        from tools.build_hia_scalar_leaf_immediates_native import build as build_v2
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
        cls.serial = 0

    @classmethod
    def tearDownClass(cls):
        if hasattr(cls, "native"):
            cls.native._entry = None
            cls.native._mapping.close()

    observe = previous_frames.NativeScalarLeafFrameTests.observe
    reject = previous_frames.NativeScalarLeafFrameTests.reject
    loaded = previous.NativeScalarLeafConsumerTests.loaded

    def emit(self, core, plan):
        with patch("hepta.hia_scalar_leaf.emit_scalar_leaf", side_effect=AssertionError("hosted leaf emitter")), \
             patch("hepta.hia_program_native.emit_program_machine", side_effect=AssertionError("hosted emitter")), \
             patch("hepta.hia_machine_elf.write_elf_object", side_effect=AssertionError("hosted ELF writer")):
            return emit_native_scalar_leaf_scaled_address(core, machine_plan=plan,
                manifest=self.manifest, manifest_sha256=self.pin)

    def linked(self, core, image, label):
        self.__class__.serial += 1
        label = str(self.serial) + "-" + label
        obj, final = self.root / (label + ".o"), self.root / (label + ".so")
        obj.write_bytes(image.object_bytes)
        result = subprocess.run([str(Path(shutil.which("ld")).resolve()), "-m", "elf_x86_64",
            "-shared", "-z", "defs", "-z", "noexecstack", "-z", "relro", "-z", "now",
            "--build-id=none", "--hash-style=both", str(obj), "-o", str(final)],
            capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        data = final.read_bytes()
        bound = bind_scalar_leaf_artifact(image.object_bytes, data, image.export)
        self.assertEqual(bound["text"], image.text_bytes)
        with patch("hepta.hia_scalar_leaf_scaled_address_native.emit_native_scalar_leaf_scaled_address",
                   side_effect=AssertionError("producer rerun by independent checker")), \
             patch("hepta.hia_scalar_leaf.emit_scalar_leaf", side_effect=AssertionError("reference re-emission")), \
             patch("hepta.hia_program_native.emit_program_machine", side_effect=AssertionError("general re-emission")):
            validation = validate_safe_core_artifact(core, image.object_bytes, data,
                artifact_layout=LEAF_LAYOUT, scalar_instruction_profile=wire.INSTRUCTION_PROFILE,
                query_directory=self.root / (label + "-queries"))
        self.assertTrue(validation["ok"])
        self.assertEqual(validation["profile"], LEAF_SCALED_ADDRESS_ARTIFACT_PROFILE)
        self.assertEqual([row["result"] for row in validation["obligations"]], ["sat"] + ["unsat"] * 4)
        self.assertEqual(validation["image_binding"], bound["binding"])
        self.assertFalse(validation["checker"]["producer_reemission_used"])
        (self.root / (label + "-validation.json")).write_text(json.dumps(validation, indent=2) + "\n")
        (self.root / (label + "-emission.json")).write_text(json.dumps(image.producer_receipt, indent=2) + "\n")
        return final, data, validation

    def assert_all(self, core, plan, expected, label):
        before = deepcopy(core), deepcopy(plan)
        image = self.emit(core, plan)
        self.assertEqual((core, plan), before)
        reference = emit_scalar_leaf(core, machine_plan=plan)
        self.assertEqual(image.object_bytes, reference.object_bytes)
        self.assertEqual(image.text_bytes, reference.text_bytes)
        self.assertEqual(image.profile, wire.PROFILE)
        self.assertEqual(image.scalar_instruction_profile, wire.INSTRUCTION_PROFILE)
        self.assertEqual(image.producer_receipt["profile"], wire.PRODUCER_PROFILE)
        self.assertFalse(image.producer_receipt["claims"]["independent_final_byte_proof"])
        self.assertFalse(image.producer_receipt["claims"]["production_mcp_activated"])
        path, data, validation = self.linked(core, image, label)
        with self.loaded(path, image, data, validation) as function:
            for high in (0, 0xffffffffffffff00, 0x8000000000000000, 0x123456789abcde00):
                for low in range(256):
                    self.assertEqual(function(high | low), expected(low) & 255,
                                     (label, high, low))
        return image

    def test_all_immediate_actions_width_boundaries_and_full_rax(self):
        for operation, expected in ACTIONS.items():
            for form, values in (("rhs_simm8", (0, 1, 127)),
                                 ("rhs_simm32", (0, 127, 128, 255))):
                for literal in values:
                    with self.subTest(operation=operation, form=form, literal=literal):
                        core, _, plan = selected(operation, literal, form)
                        image = self.assert_all(core, plan, lambda x: expected(x, literal),
                            operation + "-" + form + "-" + str(literal))
                        instructions = list(decode(image.text_bytes).items())
                        body = [(pc, instruction) for pc, instruction in instructions[:-2]
                                if instruction.op == "immediate_alu"]
                        self.assertEqual(len(body), 1)
                        pc, instruction = body[0]
                        self.assertEqual(instruction.size, 4 if form == "rhs_simm8" else 7)
                        self.assertEqual(image.text_bytes[pc + 1], 0x83 if form == "rhs_simm8" else 0x81)
                        self.assertFalse(any(i.op == "imm" for _, i in instructions))

    def test_every_register_permutation_and_explicit_materialization(self):
        for regs in itertools.permutations(("r8", "r9", "rdx")):
            core, _, plan = selected("bit.xor", 255, "rhs_simm32")
            plan["value_registers"] = dict(zip(("x", "factor", "answer"), regs))
            self.assert_all(core, plan, lambda x: x ^ 255, "perm-" + "-".join(regs))
        for embedded in (True, False):
            core, _, plan = selected("int.add.wrap", 127, "rhs_simm8", embedded)
            self.assert_all(core, plan, lambda x: x + 127, "materialize-" + str(embedded))

    def test_register_only_v3_keeps_real_v1_bytes_and_semantics(self):
        from hepta.hia_scalar_leaf_native import emit_native_scalar_leaf
        examples = {"identity": lambda x: x, "const": lambda x: 3,
                    "bit.not": lambda x: ~x, "int.mul.wrap": lambda x: 3 * x}
        for operation, expected in examples.items():
            core, mapping = previous.fixture(operation)
            plan = immediate_plan(core, mapping)
            current = self.assert_all(core, plan, expected, "register-" + operation)
            old = emit_native_scalar_leaf(core, machine_plan=previous.plan_for(core, mapping),
                manifest=self.manifest_v1, manifest_sha256=self.pin_v1)
            self.assertEqual(current.object_bytes, old.object_bytes)
            self.assertEqual(current.text_bytes, old.text_bytes)

    def test_repeated_mixed_and_maximum_length_programs(self):
        core, mapping = repeated_constant()
        plan = immediate_plan(core, mapping, constants={"factor": "embedded_only"},
            operations={"first": "rhs_simm8", "answer": "rhs_simm8"})
        self.assert_all(core, plan, lambda x: (x + 7) ^ 7, "repeated")
        core, plan = composite_core()
        self.assert_all(core, plan, composite_expected, "mixed")
        core, mapping = previous.bounded_chain(64)
        plan = immediate_plan(core, mapping, constants={"one": "embedded_only"},
            operations={"step_" + str(i): "rhs_simm8" for i in range(1, 64)})
        self.assert_all(core, plan, lambda x: x + 63, "maximum")

    def test_native_policy_refuses_unsupported_immediates_and_embedded_uses(self):
        from hepta.hia_scalar_leaf_scaled_address_native import _frame
        cases = []
        for literal in (128, 255):
            core, _, plan = selected(literal=literal)
            cases.append((core, plan))
        core, _, plan = selected("int.mul.wrap")
        cases.append((core, plan))
        core, _, plan = selected()
        reversed_core = deepcopy(core)
        reversed_core["functions"][0]["blocks"][0]["ops"][1]["args"] = ["factor", "x"]
        plan["core_sha256"] = verify_program(reversed_core).sha256
        cases.append((reversed_core, plan))
        core, mapping = repeated_constant()
        cases.append((core, immediate_plan(core, mapping, constants={"factor": "embedded_only"},
            operations={"first": "rhs_simm8", "answer": "register"})))
        core, mapping = previous.fixture("const", 7)
        cases.append((core, immediate_plan(core, mapping, constants={"answer": "embedded_only"})))
        core, mapping = previous.fixture("bit.not")
        cases.append((core, immediate_plan(core, mapping, operations={"answer": "rhs_simm8"})))
        core, _, plan = selected()
        plan["value_registers"]["answer"] = "r8"
        cases.append((core, plan))
        for core, plan in cases:
            with self.subTest(plan=plan):
                raw, _, _ = _frame(verify_program(core), plan)
                self.reject(raw)
                with self.assertRaises(ValueError):
                    self.emit(core, plan)

    def test_native_frame_versions_reserved_fields_and_form_tags_are_closed(self):
        from hepta.hia_scalar_leaf_scaled_address_native import _frame
        core, _, plan = selected()
        raw, _, _ = _frame(verify_program(core), plan)
        self.observe(raw)
        for word, value in ((0, 0), (1, 1), (6, 1), (7, 1), (8 + 5, 2),
                            (16 + 5, 5), (8 + 6, 1), (16 + 7, 1),
                            (16 + 2, 2), (16 + 3, 2), (16 + 3, 0)):
            with self.subTest(word=word, value=value):
                self.reject(previous_frames.changed(raw, word, value))
        for short in (b"", raw[:64], raw[:-1], raw + b"\0"):
            self.reject(short)
        for output, scratch in ((4095, 4096), (4096, 4095)):
            self.reject(raw, wire.ABI, capacity=output, workspace=scratch)
        self.observe(raw, capacity=8192, workspace=8192)

    def test_cross_version_manifests_and_unknown_forms_cannot_select_a_fallback(self):
        from hepta.hia_scalar_leaf_native import emit_native_scalar_leaf
        core, mapping, plan = selected()
        with self.assertRaises(ValueError):
            emit_native_scalar_leaf_scaled_address(core, machine_plan=plan,
                manifest=self.manifest_v1, manifest_sha256=self.pin_v1)
        with self.assertRaises(ValueError):
            emit_native_scalar_leaf(core, machine_plan=previous.plan_for(core, mapping),
                manifest=self.manifest, manifest_sha256=self.pin)
        for field, name in (("constant_forms", "factor"), ("operation_forms", "answer")):
            for form in ("automatic", True):
                invalid = deepcopy(plan)
                invalid[field][name] = form
                with self.subTest(field=field, form=form), self.assertRaises(ValueError):
                    self.emit(core, invalid)

    def test_independent_wrong_core_is_refuted_without_loading_a_candidate(self):
        core, _, plan = selected()
        image = self.emit(core, plan)
        _, data, _ = self.linked(core, image, "wrong-core-source")
        wrong, _, _ = selected(literal=8)
        with self.assertRaises(SafeCoreRejected) as caught:
            validate_safe_core_artifact(wrong, image.object_bytes, data,
                artifact_layout=LEAF_LAYOUT, scalar_instruction_profile=wire.INSTRUCTION_PROFILE)
        self.assertEqual(caught.exception.validation["status"], "refuted")

    def test_sdist_wheel_and_installed_v3_emit_prove_and_execute_without_checkout(self):
        from tools.hia_selfhost_contract import CONTRACT_PATH, file_digests
        packaging = self.root / "packaging"
        packaging.mkdir()
        source = packaging / "source"
        source.mkdir()
        for name in {*file_digests(), CONTRACT_PATH, "pyproject.toml", "setup.py", "MANIFEST.in"}:
            path = source / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes((ROOT / name).read_bytes())
        for name, args in (
            ("sdist", ["setup.py", "sdist", "--dist-dir", str(packaging / "sdist")]),
        ):
            result = subprocess.run([sys.executable, "-B", *args], cwd=source,
                capture_output=True, timeout=60)
            (packaging / (name + ".log")).write_bytes(result.stdout + result.stderr)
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
        core, _, plan = selected("int.mul.wrap", 5, "rhs_scale_lea")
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
        observed = json.loads(result.stdout)
        self.assertEqual(observed, {"installed_modules_only": True, "actual_calls": 1024,
            "independent_final_byte_proof": True, "same_object_bytes": True, "live_bytes_stable": True})


    def test_three_lea_multipliers_and_explicit_materialization(self):
        for factor, encoding in ((3, "4b8d1440"), (5, "4b8d1480"), (9, "4b8d14c0")):
            for embedded in (True, False):
                with self.subTest(factor=factor, embedded=embedded):
                    core, _, plan = selected("int.mul.wrap", factor, "rhs_scale_lea", embedded)
                    image = self.assert_all(core, plan, lambda x, c=factor: x * c,
                        "scale-" + str(factor) + "-embedded-" + str(embedded))
                    rows = list(decode(image.text_bytes, leaf_scaled_lea_forms=True).values())
                    self.assertEqual(sum(i.op == "lea_scaled" for i in rows), 1)
                    self.assertFalse(any(i.op == "imul" for i in rows))
                    self.assertEqual(sum(i.op == "imm" for i in rows), 0 if embedded else 1)
                    if embedded:
                        self.assertEqual(image.text_bytes, bytes.fromhex(
                            "4989f8" + encoding + "4889d04881e0ff000000c3"))

    def test_scaled_lea_honors_all_physical_register_permutations(self):
        for factor in (3, 5, 9):
            for registers in itertools.permutations(("r8", "r9", "rdx")):
                with self.subTest(factor=factor, registers=registers):
                    core, _, plan = selected("int.mul.wrap", factor, "rhs_scale_lea")
                    plan["value_registers"] = dict(zip(("x", "factor", "answer"), registers))
                    image = self.assert_all(core, plan, lambda x, c=factor: x * c,
                        "scale-permutation-" + str(factor) + "-" + "-".join(registers))
                    rows = [i for i in decode(image.text_bytes,
                        leaf_scaled_lea_forms=True).values() if i.op == "lea_scaled"]
                    self.assertEqual(len(rows), 1)
                    self.assertEqual(rows[0].args, (wire.VALUE_REGISTERS[registers[2]],
                        wire.VALUE_REGISTERS[registers[0]],
                        wire.VALUE_REGISTERS[registers[0]], factor - 1))

    def test_quadratic_and_register_sum_preserve_full_u64_abi(self):
        core, plan = scaled_controls.quadratic()
        image = self.assert_all(core, plan, lambda x: (x * x + x) * 5 + 7, "quadratic")
        rows = list(decode(image.text_bytes, leaf_scaled_lea_forms=True).values())
        self.assertEqual(sum(i.op == "imul" for i in rows), 1)
        self.assertEqual(sum(i.op == "lea_scaled" for i in rows), 2)
        self.assertEqual(len(image.text_bytes), 36)
        core, _, plan = selected("int.add.wrap", 7, "sum_lea", embedded=False)
        self.assert_all(core, plan, lambda x: x + 7, "materialized-register-sum")
        duplicate, _ = previous.fixture("int.add.wrap", 7)
        block = duplicate["functions"][0]["blocks"][0]
        block["ops"] = [block["ops"][-1]]
        block["ops"][0]["args"] = ["x", "x"]
        plan = immediate_plan(duplicate, {"x": "r8", "answer": "r9"},
            operations={"answer": "sum_lea"})
        self.assert_all(duplicate, plan, lambda x: x + x, "duplicate-input-register-sum")

    def test_native_rejects_wrong_scaled_forms_before_object_emission(self):
        from hepta.hia_scalar_leaf_scaled_address_native import _frame
        cases = []
        for factor in (0, 1, 2, 4, 8, 13, 127, 255):
            core, _, plan = selected("int.mul.wrap", factor, "rhs_scale_lea")
            cases.append((core, plan))
        for operation in ("int.add.wrap", "int.sub.wrap", "bit.and", "bit.or", "bit.xor"):
            core, _, plan = selected(operation, 5, "rhs_scale_lea")
            cases.append((core, plan))
        core, _, plan = selected("int.add.wrap", 5, "sum_lea")
        cases.append((core, plan))
        core, _, plan = selected("int.mul.wrap", 5, "sum_lea", embedded=False)
        cases.append((core, plan))
        for core, plan in cases:
            with self.subTest(plan=plan):
                raw, _, _ = _frame(verify_program(core), plan)
                self.reject(raw)
                with self.assertRaises(ValueError):
                    self.emit(core, plan)

    def test_v1_v2_frames_and_v2_manifests_cannot_widen_to_v3(self):
        from hepta import hia_scalar_leaf_protocol as wire_v1
        from hepta import hia_scalar_leaf_immediates_protocol as wire_v2
        from hepta.hia_scalar_leaf_immediates_native import emit_native_scalar_leaf_immediates
        from hepta.hia_scalar_leaf_scaled_address_native import _frame
        core, _, plan = selected("int.mul.wrap", 5, "rhs_scale_lea")
        raw, _, _ = _frame(verify_program(core), plan)
        self.observe(raw)
        for old_wire in (wire_v1, wire_v2):
            invalid = previous_frames.changed(raw, 0, old_wire.MAGIC)
            invalid = previous_frames.changed(invalid, 1, old_wire.FRAME_VERSION)
            self.reject(invalid)
        for form in (5, 255, (1 << 64) - 1):
            self.reject(previous_frames.changed(raw, 16 + 5, form))
        with self.assertRaises(ValueError):
            emit_native_scalar_leaf_scaled_address(core, machine_plan=plan,
                manifest=self.manifest_v2, manifest_sha256=self.pin_v2)
        old_plan = deepcopy(plan)
        old_plan["schema"] = wire_v2.PLAN_SCHEMA
        old_plan["profile"] = wire_v2.PROFILE
        old_plan["constant_forms"]["factor"] = "materialize64"
        old_plan["operation_forms"]["answer"] = "register"
        with self.assertRaises(ValueError):
            emit_native_scalar_leaf_immediates(core, machine_plan=old_plan,
                manifest=self.manifest, manifest_sha256=self.pin)

    def test_independent_proof_refutes_a_different_multiplier(self):
        core, _, plan = selected("int.mul.wrap", 5, "rhs_scale_lea")
        image = self.emit(core, plan)
        _, data, _ = self.linked(core, image, "wrong-scaled-multiplier")
        wrong, _, _ = selected("int.mul.wrap", 3, "rhs_scale_lea")
        with patch("hepta.hia_scalar_leaf_scaled_address_native.emit_native_scalar_leaf_scaled_address",
                   side_effect=AssertionError("producer rerun by independent checker")), \
             patch("hepta.hia_scalar_leaf.emit_scalar_leaf",
                   side_effect=AssertionError("reference re-emission")), \
             patch("hepta.hia_program_native.emit_program_machine",
                   side_effect=AssertionError("general re-emission")), \
             self.assertRaises(SafeCoreRejected) as caught:
            validate_safe_core_artifact(wrong, image.object_bytes, data,
                artifact_layout=LEAF_LAYOUT, scalar_instruction_profile=wire.INSTRUCTION_PROFILE)
        self.assertEqual(caught.exception.validation["status"], "refuted")


if __name__ == "__main__":
    unittest.main()
