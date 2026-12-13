"""Independent controls for native Core/plan-to-HIALFV01 admission.

The prior compiler only supplies explicit component evidence. This suite does
not turn its reference VM or Python ELF/SMT checks into native byte-proof or
installed Worker lifecycle qualification.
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
import tempfile
import unittest

from hepta.hia_agent_assembly import render_assembly
from hepta.hia_program import HIAProgramRejected, verify_program
from hepta.hia_program_runtime import _Machine, _Owner, _View
from hepta import hia_scalar_leaf_protocol as wire
from hepta.hia_scalar_leaf import _scope, _plan, ScalarLeafRejected
from hepta.hia_safe_core_leaf_elf import LEAF_LAYOUT, bind_scalar_leaf_artifact
from tests.test_hia_scalar_leaf_linker_native import operation_fixture, image, close_image
from tests.test_hia_scalar_leaf_frame_native import frame
from tools import generate_hia_scalar_leaf_input as author

ROOT = Path(__file__).resolve().parents[1]
SOURCES = (author.SOURCE, "examples/hia_bootstrap/scalar_leaf_native.hepta",
           "examples/hia_bootstrap/scalar_leaf_shared.hepta")
_COMPONENTS = None

def fixture(operation="identity"):
    expected, core = operation_fixture(operation)
    names = ["x"] + [item["out"][0]["name"] for item in core["functions"][0]["blocks"][0]["ops"]]
    tags = [struct.unpack_from("<Q", expected, 40)[0]]
    tags.extend(struct.unpack_from("<Q", expected, 72 + index * 64)[0]
                for index in range(len(names) - 1))
    spelling = {2: "rdx", 8: "r8", 9: "r9"}
    plan = {"schema": wire.PLAN_SCHEMA, "profile": wire.PROFILE,
            "core_sha256": verify_program(core).sha256,
            "value_registers": {name: spelling[tag] for name, tag in zip(names, tags)}}
    return core, plan, expected

def packet(core, plan):
    return json.dumps([core, plan], ensure_ascii=False, separators=(",", ":")).encode()

def rebind(core, plan):
    result = deepcopy(plan)
    result["core_sha256"] = sha256(json.dumps(core, sort_keys=True, ensure_ascii=False,
                                             separators=(",", ":"), allow_nan=False).encode()).hexdigest()
    return result

def reference(checked, payload, capacity=author.OUTPUT_BYTES, workspace=author.WORKSPACE_BYTES):
    machine = _Machine(checked, 50000000, 192 << 20, None, 256)
    roots = [_Owner(-1, bytearray(payload)), _Owner(-2, bytearray(capacity)),
             _Owner(-3, bytearray(workspace))]
    result = machine.invoke(checked.as_dict()["functions"][0],
              [_View(roots[0], False), _View(roots[1], True), _View(roots[2], True)])[0]
    assert bytes(roots[0].data) == payload
    return result, bytes(roots[1].data[:result]) if result < 4294967292 else b""

def components():
    global _COMPONENTS
    if _COMPONENTS is not None:
        return _COMPONENTS
    from tools.qualify_hia_selfhost import compile_stage
    selected = os.environ.get("HEPTA_HIA_LEAF_INPUT_EVIDENCE")
    temporary = None if selected else tempfile.TemporaryDirectory(prefix="hia-leaf-input-")
    folder = Path(selected) if selected else Path(temporary.name)
    if selected:
        folder.mkdir(mode=0o700)
    compiler = Path(os.environ["HEPTA_HIA_LEAF_COMPONENT_COMPILER"])
    expected = os.environ["HEPTA_HIA_LEAF_COMPONENT_COMPILER_SHA256"]
    compiler_raw = compiler.read_bytes()
    if len(expected) != 64 or sha256(compiler_raw).hexdigest() != expected:
        raise AssertionError("explicit compiler identity differs")
    captured = {name: (ROOT / name).read_bytes() for name in SOURCES}
    images, receipts = {}, {}
    for role, name in zip(("input", "producer", "linker"), SOURCES):
        path, receipt = compile_stage(folder, role, compiler, captured[name])
        images[role], receipts[role] = path.read_bytes(), receipt
        print("native leaf input component", role, len(images[role]),
              sha256(images[role]).hexdigest(), flush=True)
    if compiler.read_bytes() != compiler_raw or any((ROOT / n).read_bytes() != b for n, b in captured.items()):
        raise AssertionError("component inputs changed")
    value = {"schema": "hepta.hia.leaf-input-component-observation.v1",
             "compiler_sha256": expected,
             "source_sha256": {n: sha256(b).hexdigest() for n, b in captured.items()},
             "native_compile_receipts": receipts,
             "current_aggregate_source_qualified": False,
             "whole_native_delivery_qualified": False,
             "native_leaf_byte_proof_qualified": False,
             "agent_leaf_lifecycle_qualified": False}
    (folder / "component-observation.json").write_text(json.dumps(value, sort_keys=True, indent=2) + "\n")
    _COMPONENTS = folder, images, temporary
    return _COMPONENTS

class ScalarLeafInputSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.document = author.document()
        cls.checked = verify_program(cls.document)

    def test_committed_source_and_original_compiler_limits(self):
        self.assertEqual((ROOT / author.SOURCE).read_bytes(), render_assembly(self.document).encode())
        functions = self.document["functions"]
        self.assertLessEqual(len(functions), 128)
        self.assertLessEqual(sum(len(fn["blocks"]) for fn in functions), 1536)
        self.assertLessEqual(sum(len(b["ops"]) for fn in functions for b in fn["blocks"]), 8192)
        for fn in functions:
            self.assertLessEqual(len(fn["blocks"]), 256)
            names = [p["name"] for block in fn["blocks"] for p in block["params"]]
            names += [p["name"] for block in fn["blocks"] for op in block["ops"] for p in op["out"]]
            self.assertLess(max(int(name[1:]) for name in names), 2048)
        self.assertEqual((author.MAX_BYTES, author.MAX_NODES, author.MAX_DEPTH), (8388608, 262144, 64))
        self.assertEqual(LEAF_LAYOUT, "hia.safe-core.pure-u8-scalar-leaf.elf.x86_64.v1")

    def test_actual_core_vm_canonicalizes_subject_and_binds_digest(self):
        core, plan, expected = fixture("identity")
        _scope(verify_program(core))
        _plan(verify_program(core), plan, core["functions"][0]["blocks"][0])
        payload = json.dumps([core, plan], indent=2).encode()
        self.assertEqual(reference(self.checked, payload), (len(expected), expected))
        plan["core_sha256"] = "0" * 64
        self.assertEqual(reference(self.checked, packet(core, plan)), (wire.BAD, b""))

class NativeScalarLeafInputTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder, raw, cls.temporary = components()
        cls.input, cls.producer, cls.linker = (image(raw[name]) for name in ("input", "producer", "linker"))
        for owner in (cls.input, cls.producer, cls.linker):
            cls.addClassCleanup(close_image, owner)

    def call(self, owner, payload, capacity, workspace):
        source = ctypes.create_string_buffer(payload, max(1, len(payload)) + 64)
        output = (ctypes.c_ubyte * (capacity + 64))()
        scratch = (ctypes.c_ubyte * (workspace + 64))()
        for i in range(64):
            output[capacity + i] = 0xa5
            scratch[workspace + i] = 0x5a
        original = bytes(source)
        status = owner._entry(source, len(payload), output, capacity, scratch, workspace)
        self.assertEqual(bytes(source), original)
        self.assertEqual(bytes(output[capacity:]), b"\xa5" * 64)
        self.assertEqual(bytes(scratch[workspace:]), b"\x5a" * 64)
        if status >= 4294967292:
            return status, b""
        self.assertLessEqual(status, capacity)
        return status, bytes(output[:status])

    def project(self, payload):
        return self.call(self.input, payload, author.OUTPUT_BYTES, author.WORKSPACE_BYTES)

    def reject(self, core, plan):
        status, output = self.project(packet(core, plan))
        self.assertGreaterEqual(status, 4294967292)
        self.assertEqual(output, b"")

    def test_original_frames_all_operations_and_actual_linked_full_rax(self):
        expected_functions = {"identity": lambda x: x, "const": lambda x: 3,
            "int.add.wrap": lambda x: x + 3, "int.sub.wrap": lambda x: x - 3,
            "int.mul.wrap": lambda x: x * 3, "bit.and": lambda x: x & 3,
            "bit.or": lambda x: x | 3, "bit.xor": lambda x: x ^ 3, "bit.not": lambda x: ~x}
        for operation, expected_function in expected_functions.items():
            with self.subTest(operation=operation):
                core, plan, expected = fixture(operation)
                checked = verify_program(core)
                _scope(checked); _plan(checked, plan, core["functions"][0]["blocks"][0])
                status, projected = self.project(packet(core, plan))
                self.assertEqual((status, projected), (len(expected), expected))
                status, obj = self.call(self.producer, projected, wire.OUTPUT_BYTES, wire.WORKSPACE_BYTES)
                self.assertLess(status, 4294967292)
                status, final = self.call(self.linker, obj, 16384, 4096)
                self.assertLess(status, 4294967292)
                binding = bind_scalar_leaf_artifact(obj, final, "calculate")
                self.assertTrue(binding)
                path = self.folder / ("projected-" + operation + ".so")
                path.write_bytes(final)
                library = ctypes.CDLL(str(path.resolve()), mode=os.RTLD_LOCAL | os.RTLD_NOW)
                try:
                    fn = library.calculate
                    fn.argtypes, fn.restype = [ctypes.c_uint64], ctypes.c_uint64
                    for high in (0, 0xffffffffffffff00, 0x8000000000000000, 0x123456789abcde00):
                        for low in range(256):
                            self.assertEqual(fn(high | low), expected_function(low) & 255)
                    del fn
                finally:
                    _ctypes.dlclose(library._handle)
                self.assertEqual(path.read_bytes(), final)

    def test_existing_v1_through_v8_exports_and_null_return_loan_domain(self):
        for version in range(1, 9):
            for exports in (None, [], ["calculate"]):
                core, plan, expected = fixture()
                core["schema"] = "hepta.hia.program.v" + str(version)
                if exports is not None:
                    core["exports"] = exports
                if version == 8:
                    core["functions"][0]["return_loans"] = [None]
                plan = rebind(core, plan)
                checked = verify_program(core); _scope(checked)
                self.assertEqual(checked.sha256, plan["core_sha256"])
                self.assertEqual(self.project(packet(core, plan)), (len(expected), expected))
        core, plan, _ = fixture()
        core["schema"] = "hepta.hia.program.v7"
        core["functions"][0]["return_loans"] = [None]
        self.reject(core, rebind(core, plan))
        core["schema"] = "hepta.hia.program.v9"
        self.reject(core, rebind(core, plan))

    def test_canonical_key_order_escaped_ascii_and_negative_zero(self):
        core, plan, expected = fixture("const")
        block = core["functions"][0]["blocks"][0]
        block["ops"][0]["attrs"]["value"] = 0
        plan = rebind(core, plan)
        expected = bytearray(expected); struct.pack_into("<Q", expected, 96, 0)
        variants = [json.dumps([core, plan], indent=3).encode(),
                    json.dumps([core, plan], sort_keys=True, separators=(",", ":")).encode()]
        variants.append(variants[0].replace(b'"calculate"', b'"calc\\u0075late"').replace(b'"value": 0', b'"value": -0'))
        for payload in variants:
            self.assertEqual(self.project(payload), (len(expected), bytes(expected)))
        for literal in (b"0.0", b"0e0", b"true", b"-1", b"256"):
            payload = packet(core, plan).replace(b'"value":0', b'"value":' + literal)
            self.assertGreaterEqual(self.project(payload)[0], 4294967292)

    def test_wrong_core_and_incomplete_or_unreviewed_plan_refuse(self):
        core, plan, _ = fixture("int.add.wrap")
        cases = []
        value = deepcopy(plan); value["core_sha256"] = "0" * 64; cases.append(value)
        value = deepcopy(plan); value["core_sha256"] = value["core_sha256"].upper(); cases.append(value)
        value = deepcopy(plan); del value["value_registers"]["factor"]; cases.append(value)
        value = deepcopy(plan); value["value_registers"]["extra"] = "rdx"; cases.append(value)
        for register in ("rax", "r10", "", 8, None):
            value = deepcopy(plan); value["value_registers"]["x"] = register; cases.append(value)
        for field, value in (("schema", "hepta.hia.scalar-leaf-plan.v2"), ("profile", "automatic"), ("forms", {})):
            candidate = deepcopy(plan); candidate[field] = value; cases.append(candidate)
        for candidate in cases:
            self.reject(core, candidate)
        changed = deepcopy(core)
        changed["functions"][0]["blocks"][0]["ops"][0]["attrs"]["value"] = 4
        self.reject(changed, plan)

    def test_closed_core_fields_types_references_and_names_refuse(self):
        base, plan, _ = fixture("int.add.wrap")
        edits = (
            lambda c: c.update(extra=True),
            lambda c: c.update(module="__hia_private"),
            lambda c: c.update(functions=[]),
            lambda c: c.update(exports=["missing"]),
            lambda c: c.update(exports=["calculate", "calculate"]),
            lambda c: c["functions"][0].update(effects=["read"]),
            lambda c: c["functions"][0].update(returns=["u64"]),
            lambda c: c["functions"][0].update(return_loans=["x"]),
            lambda c: c["functions"][0].update(entry="missing"),
            lambda c: c["functions"][0].update(name="_init"),
            lambda c: c["functions"][0].update(name="malloc"),
            lambda c: c["functions"][0].update(name="x" * 129),
            lambda c: c["functions"][0]["blocks"][0].update(extra=0),
            lambda c: c["functions"][0]["blocks"][0]["params"][0].update(name="other"),
            lambda c: c["functions"][0]["blocks"][0]["ops"][0].update(op="call"),
            lambda c: c["functions"][0]["blocks"][0]["ops"][0]["attrs"].update(extra=0),
            lambda c: c["functions"][0]["blocks"][0]["ops"][0]["out"][0].update(name="x"),
            lambda c: c["functions"][0]["blocks"][0]["ops"][1].update(args=["answer", "factor"]),
            lambda c: c["functions"][0]["blocks"][0]["ops"][1].update(args=["x"]),
            lambda c: c["functions"][0]["blocks"][0]["ops"][1]["out"][0].update(type="u64"),
            lambda c: c["functions"][0]["blocks"][0]["term"].update(values=["missing"]),
        )
        for index, edit in enumerate(edits):
            core = deepcopy(base); edit(core)
            with self.subTest(index=index):
                self.reject(core, rebind(core, plan))
                with self.assertRaises((HIAProgramRejected, ScalarLeafRejected)):
                    _scope(verify_program(core))

    def test_duplicate_keys_raw_framing_and_abi_refusals(self):
        core, plan, _ = fixture()
        raw = packet(core, plan)
        bad = (b"", raw[:-1], raw + b"x", raw + b"[]", b"{}", b"null", b"[" + raw + b"]",
               raw.replace(b'"module":', b'"module":"other","module":', 1),
               raw.replace(b'"schema":', b'"\\u0073chema":"wrong","schema":', 1))
        for payload in bad:
            self.assertGreaterEqual(self.project(payload)[0], 4294967292)
        self.assertEqual(self.call(self.input, raw, 0, 0), (wire.ABI, b""))
        self.assertEqual(self.call(self.input, raw, author.OUTPUT_BYTES - 1, author.WORKSPACE_BYTES),
                         (wire.ABI, b""))
        self.assertEqual(self.call(self.input, raw, author.OUTPUT_BYTES, author.WORKSPACE_BYTES - 1),
                         (wire.ABI, b""))

    def test_liveness_remains_owned_by_original_native_frame_producer(self):
        core, plan, _ = fixture("int.add.wrap")
        plan["value_registers"]["answer"] = "r9"
        with self.assertRaises(ScalarLeafRejected):
            _plan(verify_program(core), plan, core["functions"][0]["blocks"][0])
        status, projected = self.project(packet(core, plan))
        self.assertLess(status, 4294967292)
        status, obj = self.call(self.producer, projected, wire.OUTPUT_BYTES, wire.WORKSPACE_BYTES)
        self.assertEqual((status, obj), (wire.BAD, b""))

    def test_maximum_closed_core_operation_and_identifier_bounds(self):
        core, plan, _ = fixture()
        fn = core["functions"][0]
        fn["name"] = "x" * 128
        fn["blocks"][0]["ops"] = [{"op": "const", "args": [],
            "out": [{"name": "value" + str(i), "type": "u8"}], "attrs": {"value": i}} for i in range(64)]
        fn["blocks"][0]["term"]["values"] = ["value63"]
        plan["value_registers"] = {"x": "r8", **{"value" + str(i): "rdx" for i in range(64)}}
        plan = rebind(core, plan)
        _scope(verify_program(core)); _plan(verify_program(core), plan, fn["blocks"][0])
        expected = frame([(1, 2, 0, 0, i, 0, 0, 0) for i in range(64)],
                         returned=64, name=b"x" * 128)
        self.assertEqual(self.project(packet(core, plan)), (len(expected), expected))
        fn["blocks"][0]["ops"].append({"op": "const", "args": [],
            "out": [{"name": "value64", "type": "u8"}], "attrs": {"value": 64}})
        plan["value_registers"]["value64"] = "rdx"
        self.reject(core, rebind(core, plan))

    def test_both_original_eight_mib_subject_bounds_are_real_inputs(self):
        core, plan, expected = fixture()
        core_wire = json.dumps(core, separators=(",", ":")).encode()
        plan_wire = json.dumps(plan, separators=(",", ":")).encode()
        padded_core = b"{" + b" " * (author.MAX_BYTES - len(core_wire)) + core_wire[1:]
        padded_plan = b"{" + b" " * (author.MAX_BYTES - len(plan_wire)) + plan_wire[1:]
        self.assertEqual((len(padded_core), len(padded_plan)), (author.MAX_BYTES, author.MAX_BYTES))
        payload = b"[" + padded_core + b"," + padded_plan + b"]"
        self.assertEqual(len(payload), author.INPUT_BYTES)
        self.assertEqual(self.project(payload), (len(expected), expected))
        self.assertGreaterEqual(self.project(b"[{ " + padded_core[1:] + b"," + plan_wire + b"]")[0],
                                4294967292)
        self.assertGreaterEqual(self.project(b"[" + core_wire + b",{ " + padded_plan[1:] + b"]")[0],
                                4294967292)
        self.assertEqual(self.project(b" " * (author.INPUT_BYTES + 1)), (wire.BAD, b""))

if __name__ == "__main__":
    unittest.main()
