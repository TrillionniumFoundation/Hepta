"""Actual leaf component controls with the original independent ELF/SMT checker.

An explicitly pinned prior compiler may build components here. Such observations
are not a matching-source cold report, installed qualification or Agent lifecycle
authority. The original eight frame test bodies are inherited without changes;
their normal full-source fixture remains independently available in its module.
"""
from __future__ import annotations

from copy import deepcopy
import ctypes
import _ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest

from hepta.hia_safe_core import SafeCoreRejected, validate_safe_core_artifact
from hepta.hia_safe_core_leaf_elf import LEAF_LAYOUT, bind_scalar_leaf_artifact
from tests import test_hia_scalar_leaf_frame_native as original
from tools.generate_hia_scalar_leaf_shared import INPUT_BYTES, OUTPUT_BYTES, WORKSPACE_BYTES

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ("examples/hia_bootstrap/scalar_leaf_native.hepta",
           "examples/hia_bootstrap/scalar_leaf_shared.hepta")
_COMPONENTS = None


def components():
    global _COMPONENTS
    if _COMPONENTS is not None:
        return _COMPONENTS
    from tools.qualify_hia_selfhost import compile_stage
    selected = os.environ.get("HEPTA_HIA_LEAF_COMPONENT_EVIDENCE")
    temporary = None if selected else tempfile.TemporaryDirectory(prefix="hia-leaf-components-")
    folder = Path(selected) if selected else Path(temporary.name)
    if selected:
        folder.mkdir(mode=0o700)
    compiler = Path(os.environ["HEPTA_HIA_LEAF_COMPONENT_COMPILER"])
    expected = os.environ["HEPTA_HIA_LEAF_COMPONENT_COMPILER_SHA256"]
    raw = compiler.read_bytes()
    if len(expected) != 64 or sha256(raw).hexdigest() != expected:
        raise AssertionError("explicit original compiler identity differs")
    source_bytes = {name: (ROOT / name).read_bytes() for name in SOURCES}
    images, receipts = {}, {}
    for role, name in zip(("producer", "linker"), SOURCES):
        source = source_bytes[name]
        path, receipt = compile_stage(folder, role, compiler, source)
        images[role], receipts[role] = path.read_bytes(), receipt
        print("native leaf component", role, len(images[role]), sha256(images[role]).hexdigest(), flush=True)
    if compiler.read_bytes() != raw or any((ROOT / name).read_bytes() != data for name, data in source_bytes.items()):
        raise AssertionError("component compiler or source changed")
    value = {"schema": "hepta.hia.leaf-component-observation.v1",
        "compiler_sha256": expected,
        "component_source_sha256": {name: sha256(data).hexdigest() for name, data in source_bytes.items()},
        "native_compile_receipts": receipts,
        "original_frame_test_sha256": sha256(Path(original.__file__).read_bytes()).hexdigest(),
        "current_aggregate_source_qualified": False, "whole_native_delivery_qualified": False,
        "agent_leaf_lifecycle_qualified": False}
    (folder / "component-observation.json").write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")
    _COMPONENTS = folder, images, temporary
    return _COMPONENTS


def image(raw):
    from hepta.hia_json_preflight_native import NativeHiaJsonImage
    return NativeHiaJsonImage(raw, sha256(raw).hexdigest())


def close_image(value):
    value._entry = None
    value._mapping.close()


def operation_fixture(operation):
    output = lambda name: [{"name": name, "type": "u8"}]
    params = output("x")
    opcodes = {"int.add.wrap": 2, "int.sub.wrap": 3, "int.mul.wrap": 4,
               "bit.and": 5, "bit.or": 6, "bit.xor": 7}
    if operation == "identity":
        ops, returned, records, result_id = [], "x", [], 0
    elif operation == "const":
        ops = [{"op": "const", "args": [], "out": output("answer"), "attrs": {"value": 3}}]
        returned, records, result_id = "answer", [(1, 9, 0, 0, 3, 0, 0, 0)], 1
    elif operation == "bit.not":
        ops = [{"op": operation, "args": ["x"], "out": output("answer"), "attrs": {}}]
        returned, records, result_id = "answer", [(8, 9, 0, 0, 0, 0, 0, 0)], 1
    else:
        ops = [{"op": "const", "args": [], "out": output("factor"), "attrs": {"value": 3}},
               {"op": operation, "args": ["x", "factor"], "out": output("answer"), "attrs": {}}]
        records = [(1, 9, 0, 0, 3, 0, 0, 0), (opcodes[operation], 2, 0, 1, 0, 0, 0, 0)]
        returned, result_id = "answer", 2
    core = {"schema": "hepta.hia.program.v8", "module": "native_leaf_linker_control", "functions": [{
        "name": "calculate", "params": deepcopy(params), "returns": ["u8"], "effects": [], "entry": "entry",
        "blocks": [{"id": "entry", "params": params, "ops": ops, "term": {"op": "ret", "values": [returned]}}]}]}
    return original.frame(records, returned=result_id, name=b"calculate"), core


class ScalarLeafLinkerSourceTests(unittest.TestCase):
    def test_authored_image_preserves_original_limits_and_checker(self):
        from hepta.hia_agent_assembly import render_assembly
        from tools.generate_hia_scalar_leaf_shared import document, SOURCE_PATH
        value = document()
        self.assertEqual(SOURCE_PATH.read_bytes(), render_assembly(value).encode())
        self.assertLessEqual(len(value["functions"]), 128)
        self.assertLessEqual(sum(len(f["blocks"]) for f in value["functions"]), 1536)
        self.assertLessEqual(sum(len(b["ops"]) for f in value["functions"] for b in f["blocks"]), 8192)
        for function in value["functions"]:
            self.assertLessEqual(len(function["blocks"]), 256, function["name"])
            definitions = [p["name"] for b in function["blocks"] for p in b["params"]]
            definitions += [p["name"] for b in function["blocks"] for op in b["ops"] for p in op["out"]]
            self.assertLess(max(int(name[1:]) for name in definitions), 2048)
        self.assertEqual(LEAF_LAYOUT, "hia.safe-core.pure-u8-scalar-leaf.elf.x86_64.v1")
        current_frame = Path(original.__file__).read_bytes()
        self.assertEqual(sha256(current_frame).hexdigest(),
                         "e76f4eaea72748776facbaf4a5f717f7d4c1152494c28309ddde0b11a28c7c66")
        retained_frame = current_frame
        for current, retained in (
                (b"        from tools.build_hia_scalar_leaf_native import build_component\n",
                 b"        from tools.build_hia_scalar_leaf_native import build\n"),
                (b"        manifest = build_component(cls.root / \"producer\", compiler, Path(cold), kind=\"producer\")\n        metadata = json.loads(manifest.read_bytes())\n        if (metadata.get(\"schema\") != \"hepta.hia.native-leaf-component-build.v1\"\n                or metadata.get(\"component\") != \"producer\"):\n            raise AssertionError(\"the frame consumer requires an explicit producer component receipt\")\n",
                 b"        manifest = build(cls.root / \"producer\", compiler, Path(cold))\n        metadata = json.loads(manifest.read_bytes())\n")):
            self.assertEqual(retained_frame.count(current), 1)
            retained_frame = retained_frame.replace(current, retained, 1)
        self.assertEqual(sha256(retained_frame).hexdigest(),
                         "1be1af73b9fefbe90d26c1e443a292c87127fea9859e743d9830ceb103bded66")


class NativeLeafOriginalFrameComponentTests(original.NativeScalarLeafFrameTests):
    @classmethod
    def setUpClass(cls):
        _folder, images, _temporary = components()
        cls.native = image(images["producer"])
        cls.image_sha256 = sha256(images["producer"]).hexdigest()


class NativeScalarLeafLinkerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder, images, _temporary = components()
        cls.producer, cls.linker = image(images["producer"]), image(images["linker"])
        cls.addClassCleanup(close_image, cls.producer)
        cls.addClassCleanup(close_image, cls.linker)

    def observe(self, owner, raw, capacity=OUTPUT_BYTES, workspace=WORKSPACE_BYTES):
        source = ctypes.create_string_buffer(raw, max(1, len(raw)) + 64)
        output = ctypes.create_string_buffer(bytes([0xa5]) * (capacity + 64), capacity + 64)
        scratch = ctypes.create_string_buffer(bytes([0x5a]) * (workspace + 64), workspace + 64)
        before = bytes(source), bytes(output), bytes(scratch)
        result = owner._entry(source, len(raw), output, capacity, scratch, workspace)
        self.assertEqual(bytes(source), before[0])
        self.assertEqual(bytes(output)[capacity:], before[1][capacity:])
        self.assertEqual(bytes(scratch)[min(workspace, WORKSPACE_BYTES):], before[2][min(workspace, WORKSPACE_BYTES):])
        if result in (original.wire.BAD, original.wire.ABI):
            self.assertEqual(bytes(output), before[1])
            if result == original.wire.ABI:
                self.assertEqual(bytes(scratch), before[2])
            return result, b""
        self.assertGreaterEqual(result, 64)
        self.assertLessEqual(result, capacity)
        self.assertEqual(bytes(output)[result:], before[1][result:])
        return result, bytes(output)[:result]

    def build(self, raw):
        result, obj = self.observe(self.producer, raw, capacity=original.wire.OUTPUT_BYTES)
        self.assertNotIn(result, (original.wire.BAD, original.wire.ABI))
        result, final = self.observe(self.linker, obj)
        self.assertNotIn(result, (original.wire.BAD, original.wire.ABI))
        return obj, final

    def test_all_operations_have_fresh_final_byte_proof_and_full_rax(self):
        expected = {"identity": lambda x: x, "const": lambda x: 3,
            "int.add.wrap": lambda x: x + 3, "int.sub.wrap": lambda x: x - 3,
            "int.mul.wrap": lambda x: x * 3, "bit.and": lambda x: x & 3,
            "bit.or": lambda x: x | 3, "bit.xor": lambda x: x ^ 3, "bit.not": lambda x: ~x}
        for operation, reference in expected.items():
            with self.subTest(operation=operation):
                raw, core = operation_fixture(operation)
                obj, final = self.build(raw)
                binding = bind_scalar_leaf_artifact(obj, final, "calculate")
                queries = self.folder / ("queries-" + operation)
                proof = validate_safe_core_artifact(core, obj, final, artifact_layout=LEAF_LAYOUT,
                                                     query_directory=queries)
                self.assertEqual(proof["image_binding"], binding["binding"])
                self.assertEqual([row["result"] for row in proof["obligations"]], ["sat"] + ["unsat"] * 4)
                self.assertEqual(len(list(queries.glob("*.smt2"))), 5)
                self.assertFalse(proof["checker"]["producer_reemission_used"])
                path = self.folder / ("leaf-" + operation + ".so")
                path.write_bytes(final)
                library = ctypes.CDLL(str(path.resolve()), mode=os.RTLD_LOCAL | os.RTLD_NOW)
                try:
                    function = library.calculate
                    function.argtypes, function.restype = [ctypes.c_uint64], ctypes.c_uint64
                    for high in (0, 0xffffffffffffff00, 0x8000000000000000, 0x123456789abcde00):
                        for low in range(256):
                            self.assertEqual(function(high | low), reference(low) & 255)
                    del function
                finally:
                    _ctypes.dlclose(library._handle)
                self.assertEqual(path.read_bytes(), final)

    def test_complete_object_inventory_and_names_refuse_before_output(self):
        obj, _final = self.build(original.frame(name=b"calculate"))
        sections = struct.unpack_from("<Q", obj, 40)[0]
        symbols = struct.unpack_from("<Q", obj, sections + 216)[0]
        strings = struct.unpack_from("<Q", obj, sections + 280)[0]
        mutations = [b"", obj[:511], obj[:-1], obj + b"\0", b"x" * (INPUT_BYTES + 1)]
        words = [(0, 0), (8, 1), (16, 0), (24, 1), (32, 64), (40, 0), (48, 0), (56, 0),
            (sections, 1), (sections + 72, 7), (sections + 80, 1), (sections + 88, 65),
            (sections + 96, 0), (sections + 96, (1 << 64) - 1),
            (sections + 112, 8), (sections + 120, 8), (sections + 160, 24),
            (sections + 168, 0), (sections + 224, 96), (sections + 232, 0),
            (sections + 288, 2), (sections + 288, 195), (sections + 352, 0),
            (symbols, 1), (symbols + 24, 0), (symbols + 48, 1),
            (symbols + 56, 1), (symbols + 64, 1)]
        for at, value in words:
            changed = bytearray(obj); struct.pack_into("<Q", changed, at, value); mutations.append(bytes(changed))
        for at, value in ((strings, 1), (strings + 1, ord("1")), (strings + 2, 0),
                          (strings + 10, 1)):
            changed = bytearray(obj); changed[at] = value; mutations.append(bytes(changed))
        reserved, _ = self.build(original.frame(name=b"abcdefgh"))
        header = struct.unpack_from("<Q", reserved, 40)[0]
        string_at = struct.unpack_from("<Q", reserved, header + 280)[0]
        changed = bytearray(reserved); changed[string_at + 1:string_at + 9] = b"_DYNAMIC"
        mutations.append(bytes(changed))
        for index, raw in enumerate(mutations):
            with self.subTest(case=index):
                result, _ = self.observe(self.linker, raw)
                self.assertEqual(result, original.wire.BAD)

    def test_original_checker_rejects_changed_loader_hash_and_relro_authorities(self):
        obj, final = self.build(original.frame(name=b"calculate"))
        mutations = [(120 + 4, 7, 4), (120 + 32, 1, 8), (400 + 32, 143, 8),
                     (456 + 8, 0, 4), (496, (1 << 64) - 1, 8), (508, 0, 4),
                     (540, 16, 1), (544, 4097, 8), (12144, 1, 8), (12264, 0, 8)]
        for at, value, size in mutations:
            with self.subTest(at=at):
                changed = bytearray(final); changed[at:at + size] = value.to_bytes(size, "little")
                with self.assertRaises(ValueError):
                    bind_scalar_leaf_artifact(obj, bytes(changed), "calculate")

    def test_private_buffer_limits_and_larger_tails(self):
        obj, expected = self.build(original.frame())
        for capacity, workspace in ((0, WORKSPACE_BYTES), (OUTPUT_BYTES - 1, WORKSPACE_BYTES),
                                    (OUTPUT_BYTES, 0), (OUTPUT_BYTES, WORKSPACE_BYTES - 1)):
            for raw in (obj, b""):
                with self.subTest(capacity=capacity, workspace=workspace, input_bytes=len(raw)):
                    result, _ = self.observe(self.linker, raw, capacity, workspace)
                    self.assertEqual(result, original.wire.ABI)
        for capacity, workspace in ((OUTPUT_BYTES + 1, WORKSPACE_BYTES + 1), (32768, 8192)):
            result, actual = self.observe(self.linker, obj, capacity, workspace)
            self.assertEqual((result, actual), (len(expected), expected))

    def test_maximum_leaf_object_and_wrong_core_independent_refutation(self):
        records = [(8, 9 if index % 2 else 8, index - 1, 0, 0, 0, 0, 0) for index in range(1, 65)]
        obj, final = self.build(original.frame(records, returned=64, name=b"x" * 192))
        binding = bind_scalar_leaf_artifact(obj, final, "x" * 192)
        self.assertEqual(binding["binding"]["dynamic_imports"], [])
        self.assertEqual(binding["binding"]["relocations"], [])
        raw, core = operation_fixture("int.add.wrap")
        obj, final = self.build(raw)
        wrong = deepcopy(core)
        wrong["functions"][0]["blocks"][0]["ops"][0]["attrs"]["value"] = 4
        with self.assertRaises(SafeCoreRejected) as caught:
            validate_safe_core_artifact(wrong, obj, final, artifact_layout=LEAF_LAYOUT)
        self.assertEqual(caught.exception.validation["status"], "refuted")
        self.assertIsNotNone(caught.exception.counterexample)

    def test_syscall_only_delivery_emits_same_bytes_and_refuses_bad_inputs(self):
        from tools.build_hia_scalar_leaf_native import component_executable_source
        from tools.qualify_hia_selfhost import compile_stage
        from tools.qualify_hia_selfhost_cli import inspect_executable
        compiler = Path(os.environ["HEPTA_HIA_LEAF_COMPONENT_COMPILER"])
        expected = os.environ["HEPTA_HIA_LEAF_COMPONENT_COMPILER_SHA256"]
        self.assertEqual(sha256(compiler.read_bytes()).hexdigest(), expected)
        frame, _core = operation_fixture("int.add.wrap")
        obj, final = self.build(frame)
        observations = {}
        for role, source_name, module, source_input, expected_output in (
                ("producer", SOURCES[0], "scalar_leaf_native", frame, obj),
                ("linker", SOURCES[1], "scalar_leaf_shared", obj, final)):
            source = (ROOT / source_name).read_bytes()
            delivery = component_executable_source(source, module)
            executable, receipt = compile_stage(self.folder, role + "-exec", compiler, delivery,
                                                  output_extension=".elf")
            executable_raw = executable.read_bytes()
            inspection = inspect_executable(executable_raw)
            executable.chmod(0o500)
            runs = []
            for label, supplied in (("positive", source_input), ("refusal", b"invalid")):
                process = subprocess.run([str(executable.resolve())], input=supplied,
                    capture_output=True, timeout=10, cwd=self.folder,
                    env={"PATH": "/nonexistent", "LC_ALL": "C"})
                (self.folder / (role + "-exec-" + label + ".stdout.bin")).write_bytes(process.stdout)
                (self.folder / (role + "-exec-" + label + ".stderr.bin")).write_bytes(process.stderr)
                if label == "positive":
                    self.assertEqual((process.returncode, process.stdout, process.stderr),
                                     (0, expected_output, b""))
                else:
                    self.assertNotEqual(process.returncode, 0)
                    self.assertEqual(process.stdout, b"")
                runs.append({"case": label, "returncode": process.returncode,
                    "stdin_sha256": sha256(supplied).hexdigest(),
                    "stdout_sha256": sha256(process.stdout).hexdigest(),
                    "stderr_sha256": sha256(process.stderr).hexdigest()})
            self.assertEqual((ROOT / source_name).read_bytes(), source)
            self.assertEqual(executable.read_bytes(), executable_raw)
            observations[role] = {"native_compile_receipt": receipt, "inspection": inspection,
                "source_sha256": sha256(source).hexdigest(),
                "delivery_source_sha256": sha256(delivery).hexdigest(), "runs": runs}
        self.assertEqual(sha256(compiler.read_bytes()).hexdigest(), expected)
        value = {"schema": "hepta.hia.leaf-executable-component-observation.v1",
                 "components": observations, "external_linker_used": False,
                 "runtime_python_required": False, "current_aggregate_source_qualified": False,
                 "agent_leaf_lifecycle_qualified": False, "whole_native_delivery_qualified": False}
        (self.folder / "exec-observation.json").write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    unittest.main()
