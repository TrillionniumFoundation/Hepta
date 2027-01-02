#!/usr/bin/env python3
"""Complete-source, real HIA-emitter and new selection controls; no native PASS.

Emission controls execute the verified complete HIA owner's real helper through
the reference VM and compare actual bytes to an independent instruction oracle.
Native self-hosting and consumer behavior remain separate acceptance gates.
"""
from __future__ import annotations
import argparse
import ast
import copy
from hashlib import sha256
import json
import importlib.util
import os
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument("--compiler-root", type=Path, required=True)
ARGS = parser.parse_args()
ROOT = ARGS.compiler_root.resolve(strict=True)
if sys.flags.isolated != 1 or not sys.dont_write_bytecode:
    raise ValueError("isolated source tests without bytecode writes required")
sys.path.insert(0, str(ROOT))
spec = importlib.util.spec_from_file_location("_word64_source_test_driver", HERE / "run_word64_consumer.py")
driver = importlib.util.module_from_spec(spec)
spec.loader.exec_module(driver)
w = driver.admission_module()
a = w.current()
from experiments.hia_compiler_modules_v5_workspace import owner_selection as selection
from experiments.hia_compiler_modules_v5_workspace import compile_workspace as observer
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program import HIAProgramRejected, verify_program
from hepta.hia_program_runtime import _Machine, _Owner, _View


BASELINE_NATIVE_CATALOG_SHA256 = "2e235de565e4384e36618590b9c022fd7ee3f8fff697fac04b772e458ba55a80"


def _resource_migration_variant():
    """The one reviewed schema extension, independent of the live declaration."""
    return {
        "type": "object",
        "properties": {
            "kind": {"const": "migrate"},
            "adapter": {"const": "upgrade_core_v8_to_v9"},
            "source": {
                "type": "object",
                "properties": {
                    "id": {"type": "string", "pattern": "^[A-Za-z0-9][A-Za-z0-9_.:/-]{0,191}$"},
                    "sha256": {"type": "string", "pattern": "^[0-9a-f]{64}$"},
                    "uri": {"type": "string", "pattern": "^hia://artifacts/[A-Za-z0-9][A-Za-z0-9._~-]{0,191}$"},
                },
                "required": ["id", "sha256", "uri"],
                "additionalProperties": False,
            },
            "target_core_schema": {"const": "hepta.hia.program.v9"},
            "legacy_profile": {"type": "null"},
            "source_map": {"type": "boolean"},
        },
        "required": ["kind", "adapter", "source", "target_core_schema"],
        "additionalProperties": False,
    }


MODULE_SELFHOST_DESCRIPTIONS = {
    "hia_candidate": (
        " An exclusive operator-pinned module-selfhost-object profile accepts only declared"
        " module-workspace-json.v1. It runs the original native graph and complete"
        " interface/Core checks, retaining the original wrapper and full canonical Core."
        " Tool arguments cannot select either executable."),
    "hia_verify": (
        " Module selfhost supports only fresh graph/interface/Core admission, with"
        " subject.kind=core and no base. No machine-code, equivalence or execution"
        " proof is offered."),
    "hia_emit": (
        " Module selfhost repeats graph/interface/Core admission and compares all issued"
        " canonical bytes before the original pinned selfhost compiler emits an object."
        " No inline, direct-emitter or linker fallback occurs. Replay checks original"
        " bytes without codegen. Source maps are separate from the unimplemented machine"
        " map; execution, adoption and slots remain unavailable."),
}

def _module_selfhost_extension(original):
    """Rebuild only the reviewed layer from its complete historical preimage."""
    actual = copy.deepcopy(original)
    name = actual["name"]
    suffix = MODULE_SELFHOST_DESCRIPTIONS.get(name)
    if suffix is None:
        return actual
    actual["description"] += suffix
    if name == "hia_candidate":
        return actual
    original_result = original["outputSchema"]["properties"]["result"]
    if "module_selfhost_profile" in original_result["properties"]:
        raise AssertionError("the historical result must not already carry module selfhost")
    result = actual["outputSchema"]["properties"]["result"]
    result["properties"]["module_selfhost_profile"] = {
        "const": "hepta.hia.agent.module-selfhost-object.v1"}
    properties = {
        "target_triple": {"const": "x86_64-unknown-linux-gnu"},
        "object_format": {"const": "elf"},
    }
    if name == "hia_emit":
        result["properties"]["codegen_backend"]["enum"].append("hia-selfhost-module")
        properties.update(codegen_backend={"const": "hia-selfhost-module"},
                          linker_used={"const": False})
    else:
        if name != "hia_verify":
            raise AssertionError("only the reviewed verification/emission result layer is allowed")
        properties.update(
            subject={"type": "object", "properties": {"kind": {"const": "core"}},
                     "required": ["kind"], "additionalProperties": False},
            checks={"maxItems": 1, "items": {"properties": {
                "claim": {"const": "core_admission"},
                "subject": {"properties": {"kind": {"const": "core"},
                            "base_program": {"const": None},
                            "base_core_sha256": {"const": None}}},
                "checker": {"properties": {"method": {"const": "core_admission"}}},
            }}})
    result["allOf"] = [{
        "if": {"required": ["module_selfhost_profile"]},
        "then": {
            "required": ["module_selfhost_profile", "target_triple", "object_format"],
            "properties": properties,
            "not": {"anyOf": [{"required": [field]} for field in (
                "hosted_scalar_object_profile", "hosted_scalar_object_owner_profile",
                "hosted_scalar_object_proof_profile", "selfhost_delivery_profile",
                "typed_scalar_workspace_profile", "complete_pipeline_source_profile")]},
        },
        "else": copy.deepcopy(original_result),
    }]
    return actual

def _catalog_wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def _catalog_before_module_selfhost(value):
    """Check the complete new layer before exposing the unchanged historical rules."""
    projected = copy.deepcopy(value)
    for name, suffix in MODULE_SELFHOST_DESCRIPTIONS.items():
        tools = [tool for tool in projected["tools"] if tool["name"] == name]
        if len(tools) != 1:
            raise AssertionError("one complete reviewed module-selfhost tool is required")
        tool = tools[0]
        original = copy.deepcopy(tool)
        description = tool["description"]
        if (type(description) is not str or description.count(suffix) != 1
                or not description.endswith(suffix)):
            raise AssertionError("the exact module-selfhost description suffix is required")
        original["description"] = description[:-len(suffix)]
        if name in ("hia_verify", "hia_emit"):
            result = tool["outputSchema"]["properties"]["result"]
            branches = result.get("allOf")
            if (type(branches) is not list or len(branches) != 1
                    or type(branches[0]) is not dict or type(branches[0].get("else")) is not dict):
                raise AssertionError("one complete module-selfhost result branch is required")
            original["outputSchema"]["properties"]["result"] = copy.deepcopy(branches[0]["else"])
        if _catalog_wire(tool) != _catalog_wire(_module_selfhost_extension(original)):
            raise AssertionError("the complete module-selfhost result or typed declaration changed")
        tool.clear()
        tool.update(original)
    return projected


def _catalog_before_resource_migration(raw):
    """Reconstruct only the pinned parent catalog; never discard an arbitrary rule."""
    projected = _catalog_before_module_selfhost(json.loads(raw))
    candidates = [tool for tool in projected["tools"] if tool["name"] == "hia_candidate"]
    if len(candidates) != 1:
        raise AssertionError("one original hia_candidate schema is required")
    variants = candidates[0]["inputSchema"]["properties"]["change"]["oneOf"]
    canonical = lambda value: json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    if len(variants) != 6 or canonical(variants[-1]) != canonical(_resource_migration_variant()):
        raise AssertionError("the exact appended v8-to-v9 migration schema is required")
    variants.pop()
    historical = (json.dumps(projected, indent=2) + "\n").encode("utf-8")
    if sha256(historical).hexdigest() != BASELINE_NATIVE_CATALOG_SHA256:
        raise AssertionError("an unrelated catalog field or ordered rule changed")
    return historical


def request():
    return {"schema": w.REQUEST_SCHEMA, "source_root": str(ROOT), "driver_root": str(HERE),
        "current_driver_root": str(a.HERE), "entry": "f0", "namespace": "full_source", "parts": 4,
        "budgets": dict(a.BUDGETS), **{key: "1" * 64 for key in w.binding_fields()}}


class Word64Sources(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix="hia-word64-authoring-")
        cls.previous = {key: os.environ.get(key) for key in ("HIA_COMPILER_MODULE_V4_OUTPUT", "HIA_COMPILER_MODULE_V5_OUTPUT")}
        for key in cls.previous:
            os.environ[key] = cls.temp.name
        cls.generator = w.sibling("generate_word64_object")
        cls.raw, cls.core, cls.metadata = cls.generator.document()
        cls.checked = verify_program(cls.core)

    @classmethod
    def tearDownClass(cls):
        for key, value in cls.previous.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        cls.temp.cleanup()

    def test_complete_owner_reproduces_and_retains_original_functions(self):
        self.assertEqual(self.raw, (HERE / w.SOURCE_NAME).read_bytes())
        self.assertEqual(self.metadata, a.document((HERE / w.METADATA_NAME).read_bytes()))
        old = assemble_program((ROOT / "experiments/hia_compiler_owners_modular/object_recursive_bool_ops.hepta").read_bytes()).as_dict()
        old_functions = {fn["name"]: fn for fn in old["functions"]}
        new_functions = {fn["name"]: fn for fn in self.core["functions"]}
        self.assertEqual(set(new_functions) - set(old_functions), {"f88"})
        self.assertEqual({name for name in old_functions if old_functions[name] != new_functions[name]},
                         set(self.metadata["changed_functions"].values()))
        self.assertEqual(self.metadata["counts"]["functions"], 89)
        for key, bound in self.metadata["limits"].items():
            self.assertLessEqual(self.metadata["counts"][key], bound)
        self.assertEqual(assemble_program(self.raw).as_dict(), self.core)

    def test_workspace_derivation_retains_all_original_non_schema_checks(self):
        generated = w.sibling("generate_word64_workspace").documents()
        for name, raw in generated.items():
            self.assertEqual(raw, (HERE / name).read_bytes(), name)
        protocol = w.sibling("word64_workspace_protocol")
        from experiments.hia_compiler_owners_modular import bool_workspace_protocol as original
        for key in ("MAX_WORKSPACE_BYTES", "MAX_MODULES", "MAX_FUNCTION_RECORDS", "MAX_IMPORTS", "MAX_EXPORTS",
                    "MAX_BLOCKS", "MAX_OPERATIONS", "MAX_FUNCTION_BLOCKS", "MAX_PARAMETERS", "MAX_FUNCTION_SSA"):
            self.assertEqual(getattr(protocol, key), getattr(original, key), key)
        self.assertEqual(protocol.TYPES, original.TYPES)
        self.assertEqual(protocol.EFFECTS, original.EFFECTS)

    def comparison(self, version, op, left, right, result=5, arity=2, phase=2):
        output = _Owner(1, bytearray(b"\xa5" * 128))
        workspace = _Owner(2, bytearray(1 << 20))
        struct.pack_into("<Q", workspace.data, 48, phase)
        struct.pack_into("<Q", workspace.data, self.generator.SCHEMA_STATE, version)
        # Synthetic live SSA slots in the entry block, passed to the real f22.
        struct.pack_into("<4Q", workspace.data, 536576, left, 1, right, 1)
        struct.pack_into("<2Q", workspace.data, 569344, 0, 1)
        machine = _Machine(self.checked, 100000, 2 << 20, None, 64)
        status = machine.invoke(machine.functions["f22"],
            [_View(output, True), _View(workspace, True), op, arity, result])
        self.assertEqual(status, [0])
        error, _, size = struct.unpack_from("<3Q", workspace.data, 40)
        self.assertEqual(output.data[size:], b"\xa5" * (128 - size))
        return error, bytes(output.data[:size])

    def test_unsigned_compare_widths_and_condition_codes(self):
        loads = bytes.fromhex("48 8b 85 e0 ff ff ff 48 8b 8d d0 ff ff ff")
        for typ, compare in ((1, "48 39 c8"), (2, "48 39 c8"), (3, "39 c8"), (4, "38 c8"), (5, "48 39 c8")):
            for op, condition in enumerate((0x94, 0x95, 0x92, 0x96, 0x97, 0x93), 345):
                for version in (8, 9):
                    with self.subTest(typ=typ, op=op, version=version):
                        if (typ == 5 and op > 346) or (version == 8 and typ in (2, 3, 4)):
                            self.assertEqual(self.comparison(version, op, typ, typ), (33, b""))
                            continue
                        expected = loads + bytes.fromhex(compare) + bytes([15, condition, 192, 15, 182, 192])
                        self.assertEqual(self.comparison(version, op, typ, typ), (0, expected))
                        self.assertEqual(self.comparison(version, op, typ, typ, phase=1),
                                         (0, b"\xa5" * len(expected)))

    def test_compare_rejects_cross_types_resources_and_non_bool_results(self):
        for left, right in ((2, 1), (1, 2), (3, 4), (4, 3), (5, 1), (6, 6), (7, 7), (10, 10)):
            self.assertEqual(self.comparison(9, 345, left, right), (33, b""))
        for typ in (2, 3, 4):
            self.assertEqual(self.comparison(9, 347, typ, typ, result=typ), (33, b""))
            self.assertEqual(self.comparison(9, 347, typ, typ, arity=3), (32, b""))

    def packet_result(self, params, effects, operations, *, version=9, imports=(), result="u64"):
        # Build actual v5 module packets independently of the native frontend.
        name = b"sample"
        source = (f"hia-asm.v1 hepta.hia.program.v{version} sample\n"
                  f"fn test({params}) -> ({result}) effects({effects}) entry(entry)\n"
                  f"block entry({params})\n{operations}\nend\n").encode("ascii")
        packet = bytearray(struct.pack("<8Q", 3837999600220850504, 5, len(name),
                                      len(imports), 1, len(source), 0, 0) + name)
        for first, second, returned, mask in imports:
            packet += struct.pack("<22Q", 3, 5, 3, 2, returned, first, second, *([0] * 14), mask)
            packet += b"getotherget"
        packet += struct.pack("<2Q", 4, 4) + b"testtest" + source
        input_data = _Owner(0, packet)
        output = _Owner(1, bytearray(1 << 20))
        workspace = _Owner(2, bytearray(1 << 20))
        machine = _Machine(self.checked, 8000000, 4 << 20, None, 128)
        status, = machine.invoke(machine.functions["f0"],
            [_View(input_data, False), _View(output, True), _View(workspace, True)])
        error, = struct.unpack_from("<Q", workspace.data, 40)
        if status == 0xffffffff:
            return False, error
        self.assertTrue(64 < status <= len(output.data))
        self.assertEqual(output.data[:4], b"\x7fELF")
        return True, error

    def test_v9_precise_borrows_keep_signature_operation_and_readonly_checks(self):
        read = "s:readbuf,i:usize"
        write = "s:mutbuf,x:u64"
        load = '  b:u8 = buffer.load(s,i)\n  r:u64 = int.cast(b) {"mode":"wrap"}\n  ret(r)'
        store = ('  i:usize = const() {"value":0}\n  b:u8 = int.cast(x) {"mode":"wrap"}\n'
                 '  _ = buffer.store(s,i,b)\n  ret(x)')
        for params, effects, body in ((read, "read,trap", load), (write, "write,trap", store)):
            self.assertEqual(self.packet_result(params, effects, body), (True, 0))
            self.assertEqual(self.packet_result(params, effects, body, version=8), (False, 65))
            self.assertEqual(self.packet_result(params, "read,write,trap", body, version=8), (True, 0))
            for wrong in ("trap", effects.split(",")[0], effects + ",trap"):
                self.assertEqual(self.packet_result(params, wrong, body), (False, 65))
        for params, effects in (("s:mutbuf,i:usize", "read,trap"), ("s:readbuf,i:u64", "read,trap"),
                                (read, "write,trap"), (write, "read,trap"), ("s:mutbuf,x:u32", "write,trap")):
            self.assertEqual(self.packet_result(params, effects, load), (False, 65))
        self.assertEqual(self.packet_result(read, "read,trap", load, result="u32"), (False, 65))
        self.assertEqual(self.packet_result("s:readbuf,x:u64", "read,write,trap", store), (False, 29))
        self.assertEqual(self.packet_result(write, "write,trap", "  n:usize = buffer.len(s)\n" + store),
                         (False, 65))

    def test_v9_precise_imports_keep_call_effects_and_exact_abi(self):
        params = "s:readbuf,i:usize"
        call = '  r:u64 = call(s,i) {"function":"get"}\n  ret(r)'
        self.assertEqual(self.packet_result(params, "read,trap", call, imports=[(6, 2, 1, 10)]), (True, 0))
        self.assertEqual(self.packet_result(params, "read,trap", call, imports=[(6, 2, 1, 14)]), (False, 65))
        self.assertEqual(self.packet_result(params, "read,write,trap", call, version=8,
                                            imports=[(6, 2, 1, 10)]), (False, 65))
        self.assertEqual(self.packet_result(params, "read,write,trap", call,
                                            imports=[(7, 1, 1, 12)]), (False, 25))
        self.assertEqual(self.packet_result("s:mutbuf,i:u64", "write,trap", call,
                                            imports=[(7, 1, 1, 12)]), (True, 0))
        for sig in ((6, 2, 1, 12), (7, 1, 1, 10), (6, 2, 3, 10), (6, 2, 1, 8), (6, 2, 1, 11)):
            self.assertEqual(self.packet_result(params, "read,write,trap", call, imports=[sig]), (False, 0))

    def emitted(self, operation, version=9, phase=2):
        output = _Owner(1, bytearray(b"\xa5" * 256))
        workspace = _Owner(2, bytearray(1 << 20))
        struct.pack_into("<Q", workspace.data, 48, phase)
        struct.pack_into("<Q", workspace.data, self.generator.SCHEMA_STATE, version)
        machine = _Machine(self.checked, 100000, 2 << 20, None, 64)
        result = machine.invoke(machine.functions["f88"], [_View(output, True), _View(workspace, True), operation, 0, 1, 2])
        self.assertEqual(result, [0])
        return bytes(output.data), struct.unpack_from("<Q", workspace.data, 56)[0], struct.unpack_from("<Q", workspace.data, 40)[0]

    def test_verified_HIA_emits_full_bounds_before_each_single_word_access(self):
        start = bytes.fromhex("48 8b 8d d0 ff ff ff 48 8b 95 e8 ff ff ff")
        bounds = bytes.fromhex("48 39 d1 76 02 0f 0b 48 29 ca 48 83 fa 08 73 02 0f 0b")
        address = bytes.fromhex("48 8b 85 e0 ff ff ff 48 01 c8")
        values = {
            398: bytes.fromhex("48 8b 00"),
            399: bytes.fromhex("48 8b 00 48 0f c8"),
            400: bytes.fromhex("48 8b 95 c0 ff ff ff 48 89 10"),
            401: bytes.fromhex("48 8b 95 c0 ff ff ff 48 0f ca 48 89 10"),
        }
        for operation, memory in values.items():
            with self.subTest(operation=operation):
                expected = start + bounds + address + memory
                actual, length, error = self.emitted(operation)
                self.assertEqual(error, 0)
                self.assertEqual(length, len(expected))
                self.assertEqual(actual, expected + b"\xa5" * (256 - len(expected)))

    def test_v8_refuses_words_before_any_output_or_length_change(self):
        for operation in (398, 399, 400, 401):
            with self.subTest(operation=operation):
                actual, length, error = self.emitted(operation, version=8)
                self.assertEqual((error, length, actual), (68, 0, b"\xa5" * 256))

    def test_sizing_phase_does_not_write_instruction_bytes(self):
        for operation in (398, 399, 400, 401):
            emitted, emitted_length, error = self.emitted(operation)
            sized, sized_length, size_error = self.emitted(operation, phase=1)
            self.assertEqual((sized_length, size_error), (emitted_length, error))
            self.assertEqual(sized, b"\xa5" * 256)
            self.assertNotEqual(emitted, sized)

    def test_current_v8_complete_partition_is_byte_identical(self):
        raw = (ROOT / "examples/hia_bootstrap/agent_response_schema.hepta").read_bytes()
        from experiments.hia_compiler_owners_modular.run_bool_consumer import partition as original
        self.assertEqual(w.sibling("word64_partition_binding").partition(raw, "response", 4), original(raw, "response", 4))

    def test_all_64_current_roles_preserve_each_complete_function_and_word_op(self):
        from tools.hia_mcp_author_closure import ROLE_PATHS
        from collections import Counter
        self.assertEqual((len(ROLE_PATHS), len(set(ROLE_PATHS.values()))), (64, 62))
        binding = w.sibling("word64_partition_binding")
        schemas, words, total_functions = Counter(), Counter(), 0
        diagnostic_words = None
        for index, relative in enumerate(sorted(set(ROLE_PATHS.values()))):
            with self.subTest(source=relative):
                raw = (ROOT / relative).read_bytes()
                complete = assemble_program(raw).as_dict()
                workspace_raw, facts_raw = binding.partition(raw, "role" + str(index), 4)
                workspace, facts = a.document(workspace_raw), a.document(facts_raw)
                binding.bind_partition(workspace_raw, facts_raw, "role" + str(index), 4)
                before = {fn["name"]: observer.canonical(fn) for fn in complete["functions"]}
                after = {fn["name"]: observer.canonical(fn) for module in workspace["modules"]
                         for fn in module["core"]["functions"]}
                self.assertEqual(after, before)
                self.assertTrue(all(module["core"]["schema"] == complete["schema"] for module in workspace["modules"]))
                self.assertIs(facts["original_function_bodies_changed"], False)
                self.assertIs(facts["unreachable_functions_removed"], False)
                schemas[complete["schema"]] += 1
                total_functions += len(before)
                source_words = Counter(op["op"] for fn in complete["functions"] for block in fn["blocks"]
                                       for op in block["ops"] if ".u64." in op["op"])
                words.update(source_words)
                if relative == "examples/hia_bootstrap/mcp_input_diagnostic.hepta":
                    self.assertIsNone(diagnostic_words)
                    diagnostic_words = source_words
        self.assertEqual(schemas["hepta.hia.program.v9"], 57)
        # The same 1365 nonzero cells now use six first-cell stores and
        # one shared wrapping-u64 store helper. The 13 other diagnostic
        # stores and all 252 stores in the other 61 sources remain present.
        # The table VM control below checks every cell and the exact helper;
        # a reduced static store count cannot stand in for that behavior.
        self.assertIsNotNone(diagnostic_words)
        self.assertEqual(diagnostic_words["buffer.store.u64.le"], 6 + 1 + 13)
        self.assertEqual((words - diagnostic_words)["buffer.store.u64.le"], 252)
        self.assertEqual(words, {"buffer.load.u64.le": 48,
                                 "buffer.store.u64.le": 252 + 6 + 1 + 13})
        self.assertGreater(total_functions, 1000)

    def test_v8_profile_still_refuses_real_v9_complete_source(self):
        from experiments.hia_compiler_owners_modular.run_bool_consumer import partition as original
        raw = (ROOT / "examples/hia_bootstrap/mcp_input_diagnostic.hepta").read_bytes()
        with self.assertRaises(ValueError):
            original(raw, "diagnostic", 4)
        workspace, facts = w.sibling("word64_partition_binding").partition(raw, "diagnostic", 4)
        from tools import generate_hia_mcp_input_diagnostic as diagnostic
        from tools.hia_selfhost_limits import MAX_INSTRUCTIONS
        from tests.test_hia_mcp_input_diagnostic import reference_source
        # Preserve the original expanded source count as an independent
        # reference. The current complete source must match the partition
        # and fit the unchanged native instruction bound; it includes the
        # shared table store and the explicit acyclic policy specializations.
        expanded = diagnostic.document(reference_source(diagnostic.CATALOG.read_bytes()),
                                       "mcp_input_diagnostic")
        expanded_ops = sum(len(block["ops"]) for fn in expanded["functions"] for block in fn["blocks"])
        actual_ops = sum(len(block["ops"]) for fn in assemble_program(raw).as_dict()["functions"]
                         for block in fn["blocks"])
        self.assertEqual(expanded_ops, 8928)
        self.assertEqual(a.document(facts)["counts"]["ops"], actual_ops)
        self.assertLessEqual(actual_ops, MAX_INSTRUCTIONS)
        self.assertLess(actual_ops, expanded_ops)
        self.assertEqual(len(a.document(workspace)["modules"]), 4)

    def test_diagnostic_tables_rebuild_exact_catalog_layout_in_reference_vm(self):
        from tools import generate_hia_mcp_input_diagnostic as diagnostic
        from hepta.hia_agent_assembly import render_assembly

        catalog_raw = diagnostic.CATALOG.read_bytes()
        layout = diagnostic.Tables(catalog_raw)
        data = bytes(layout.data)
        # Independently enumerate the nonzero little-endian cells, before
        # looking at generated instructions or the partition's counts.
        cells = [(at, int.from_bytes(data[at:at + 8], "little"))
                 for at in range(0, len(data), 8) if any(data[at:at + 8])]
        self.assertEqual((len(layout.rules), len(data), len(cells)), (104, 22112, 1365))
        source = diagnostic.source_program(catalog_raw)
        nodes = ast.parse(source).body
        names = {node.name: "f" + str(i) for i, node in enumerate(nodes)}
        banks = [node.name for node in nodes if node.name.startswith("table_")
                 and node.name.removeprefix("table_").isdecimal()]
        self.assertEqual(banks, ["table_" + str(i) for i in range(6)])
        self.assertEqual([node.name for node in nodes if node.name.startswith("table_")],
                         [*banks, "table_advance_store"])
        current_raw = (ROOT / "examples/hia_bootstrap/mcp_input_diagnostic.hepta").read_bytes()
        generated = diagnostic.document(source, "mcp_input_diagnostic")
        self.assertEqual(render_assembly(generated).encode("utf-8"), current_raw)
        self.assertEqual(assemble_program(current_raw).as_dict(), generated)
        checked = verify_program(generated)
        functions = {fn["name"]: fn for fn in generated["functions"]}
        shared = functions[names["table_advance_store"]]
        self.assertEqual([parameter["type"] for parameter in shared["params"]],
                         ["mutbuf", "u64", "u64", "u64"])
        self.assertEqual(shared["returns"], ["u64"])
        self.assertEqual(shared["effects"], ["read", "write", "trap"])
        self.assertEqual(len(shared["blocks"]), 1)
        shared_ops = shared["blocks"][0]["ops"]
        self.assertEqual([op["op"] for op in shared_ops],
                         ["int.add.wrap", "int.cast", "buffer.store.u64.le"])
        self.assertEqual(shared_ops[0]["out"][0]["type"], "u64")
        self.assertEqual(shared_ops[0]["attrs"], {})
        self.assertEqual(shared_ops[1]["attrs"], {"mode": "wrap"})

        # Real VM invocation of every complete table bank. A nonzero base and
        # guard regions detect unintended writes outside the fixed table area.
        base = 32
        memory = _Owner(1, bytearray(b"\xa5" * base + bytes(65536) + b"\x5a" * base))
        machine = _Machine(checked, 100000, 2 << 20, None, 64)
        counts = []
        for index, bank in enumerate(banks):
            rows = cells[index * 256:(index + 1) * 256]
            fn = functions[names[bank]]
            self.assertEqual(len(fn["blocks"]), 1)
            ops = fn["blocks"][0]["ops"]
            # The literal pool is unchanged. The first cell still performs
            # add + usize cast + store in the bank; each later cell calls
            # that same three-operation sequence through the shared helper.
            constants = {0, rows[0][0]}
            constants.update(value for _, value in rows)
            constants.update(rows[i][0] - rows[i - 1][0] for i in range(1, len(rows)))
            actual_constants = [op["attrs"]["value"] for op in ops if op["op"] == "const"]
            self.assertEqual(set(actual_constants), constants)
            self.assertEqual(len(actual_constants), len(constants))
            self.assertEqual(len(ops), 3 + len(rows) - 1 + len(constants))
            self.assertEqual(sum(op["op"] == "buffer.store.u64.le" for op in ops), 1)
            calls = [op for op in ops if op["op"] == "call"]
            self.assertEqual(len(calls), len(rows) - 1)
            self.assertTrue(all(op["attrs"] == {"function": names["table_advance_store"]}
                                for op in calls))
            self.assertEqual([op["op"] for op in ops if op["op"] != "const"],
                             ["int.add.wrap", "int.cast", "buffer.store.u64.le"]
                             + ["call"] * (len(rows) - 1))
            self.assertEqual(machine.invoke(machine.functions[names[bank]],
                                            [_View(memory, True), base]), [0])
            # Expanding each verified call restores the original static
            # bank counts, independently of the new whole-policy size.
            counts.append((len(rows), len(ops) + 2 * len(calls)))
        self.assertEqual(counts, [(256, 927), (256, 970), (256, 887),
                                  (256, 905), (256, 867), (85, 290)])
        self.assertEqual(bytes(memory.data), b"\xa5" * base + data
                         + bytes(65536 - len(data)) + b"\x5a" * base)

    def test_resource_migration_extension_preserves_the_exact_historical_catalog_and_policy(self):
        from tools import generate_hia_mcp_input_diagnostic as diagnostic
        from hepta.hia_agent_assembly import render_assembly

        raw = diagnostic.CATALOG.read_bytes()
        current_catalog = json.loads(raw)
        before_catalog = _catalog_wire(current_catalog)
        module_previous = _catalog_before_module_selfhost(current_catalog)
        module_previous_raw = (json.dumps(module_previous, indent=2) + "\n").encode("utf-8")
        self.assertEqual((len(module_previous_raw), sha256(module_previous_raw).hexdigest()),
                         (460430, "c48472aa177ddc81914cc59b10ed7a53d80d64a7aac122ad6ece1b97de0931fb"))
        rebuilt = copy.deepcopy(module_previous)
        rebuilt["tools"] = [_module_selfhost_extension(tool) for tool in rebuilt["tools"]]
        self.assertEqual(_catalog_wire(rebuilt), before_catalog)
        self.assertEqual(_catalog_wire(current_catalog), before_catalog)
        historical = _catalog_before_resource_migration(raw)
        self.assertEqual(sha256(historical).hexdigest(), BASELINE_NATIVE_CATALOG_SHA256)
        layout = diagnostic.Tables(historical)
        cells = [(at, int.from_bytes(layout.data[at:at + 8], "little"))
                 for at in range(0, len(layout.data), 8) if any(layout.data[at:at + 8])]
        self.assertEqual((len(layout.rules), len(layout.data), len(cells)), (101, 21528, 1332))
        from tests.test_hia_mcp_input_diagnostic import reference_source
        # The historical digest belongs to the independent original expanded
        # author, not to a new rendering of the old catalog with today's
        # shared-store/acyclic implementation. Reconstruct and check it in full.
        original_source = reference_source(historical)
        original = diagnostic.document(original_source, "mcp_input_diagnostic")
        verify_program(original)
        original_raw = render_assembly(original).encode("utf-8")
        self.assertEqual((len(original_raw), sha256(original_raw).hexdigest()),
                         (450019, "606e91a08439fbbb1117c4930b671d7320283339bad586fd174a67fffb6ba3db"))
        original_names = [node.name for node in ast.parse(original_source).body]
        original_by_id = {fn["name"]: fn for fn in original["functions"]}
        self.assertEqual(sum(len(block["ops"]) for index, name in enumerate(original_names)
                             if not name.startswith("table_")
                             for block in original_by_id["f" + str(index)]["blocks"]), 4082)
        old_source = diagnostic.source_program(historical)
        old = diagnostic.document(old_source, "mcp_input_diagnostic")
        verify_program(old)
        current = assemble_program((ROOT / "examples/hia_bootstrap/mcp_input_diagnostic.hepta").read_bytes()).as_dict()
        names = [node.name for node in ast.parse(old_source).body]
        self.assertEqual(names, [node.name for node in ast.parse(diagnostic.source_program(raw)).body])
        old_by_id = {fn["name"]: fn for fn in old["functions"]}
        current_by_id = {fn["name"]: fn for fn in current["functions"]}
        old_functions = {name: old_by_id["f" + str(index)] for index, name in enumerate(names)}
        current_functions = {name: current_by_id["f" + str(index)] for index, name in enumerate(names)}
        self.assertEqual({name for name in names if old_functions[name] != current_functions[name]},
                         {"pinned_catalog"} | {"table_" + str(index) for index in range(6)})
        # Every non-bank function, including the shared store, complete
        # acyclic policy and argument decoder, is byte-for-byte identical
        # between the historical and current catalog under the new author.
        unchanged = set(names) - {"pinned_catalog", *("table_" + str(index) for index in range(6))}
        self.assertIn("table_advance_store", unchanged)
        self.assertEqual({name: old_functions[name] for name in unchanged},
                         {name: current_functions[name] for name in unchanged})
        for mutation in ("missing", "duplicate", "target", "extra_permission",
                         "outer_false_is_zero", "source_false_is_zero", "unrelated"):
            changed = json.loads(raw)
            choices = next(tool for tool in changed["tools"] if tool["name"] == "hia_candidate")[
                "inputSchema"]["properties"]["change"]["oneOf"]
            if mutation == "missing":
                choices.pop()
            elif mutation == "duplicate":
                choices.append(copy.deepcopy(choices[-1]))
            elif mutation == "target":
                choices[-1]["properties"]["target_core_schema"] = {"const": "hepta.hia.program.v8"}
            elif mutation == "extra_permission":
                choices[-1]["additionalProperties"] = True
            elif mutation == "outer_false_is_zero":
                choices[-1]["additionalProperties"] = 0
            elif mutation == "source_false_is_zero":
                choices[-1]["properties"]["source"]["additionalProperties"] = 0
            else:
                changed["tools"][0]["inputSchema"]["unreviewed"] = True
            with self.subTest(mutation=mutation), self.assertRaises(AssertionError):
                _catalog_before_resource_migration(json.dumps(changed).encode("utf-8"))
        for name, suffix in MODULE_SELFHOST_DESCRIPTIONS.items():
            mutations = ["description_missing", "description_duplicate", "description_type",
                         "prior_description"]
            if name != "hia_candidate":
                mutations += ["wrapper", "duplicate_wrapper", "profile", "selector", "required",
                              "required_order", "target", "format", "exclusion", "exclusion_order",
                              "extra_branch", "result_false_is_zero", "old_else", "consistent_old_else"]
                mutations += (["count_true_is_one", "subject_false_is_zero", "claim", "checker"]
                              if name == "hia_verify" else
                              ["backend", "linker_false_is_zero", "extra_backend"])
            for mutation in mutations:
                changed = json.loads(raw)
                tool = next(tool for tool in changed["tools"] if tool["name"] == name)
                if mutation == "description_missing":
                    tool["description"] = tool["description"][:-len(suffix)]
                elif mutation == "description_duplicate":
                    tool["description"] += suffix
                elif mutation == "description_type":
                    tool["description"] = True
                elif mutation == "prior_description":
                    tool["description"] = "unreviewed " + tool["description"]
                else:
                    result = tool["outputSchema"]["properties"]["result"]
                    branch = result["allOf"][0]
                    properties = branch["then"]["properties"]
                    if mutation == "wrapper":
                        result.pop("allOf")
                    elif mutation == "duplicate_wrapper":
                        result["allOf"].append(copy.deepcopy(branch))
                    elif mutation == "profile":
                        result["properties"]["module_selfhost_profile"]["const"] += "-other"
                    elif mutation == "selector":
                        branch["if"]["required"] = ["complete_pipeline_source_profile"]
                    elif mutation == "required":
                        branch["then"]["required"].remove("target_triple")
                    elif mutation == "required_order":
                        branch["then"]["required"].reverse()
                    elif mutation == "target":
                        properties["target_triple"]["const"] = "aarch64-unknown-linux-gnu"
                    elif mutation == "format":
                        properties["object_format"]["const"] = "macho"
                    elif mutation == "exclusion":
                        branch["then"]["not"]["anyOf"].pop()
                    elif mutation == "exclusion_order":
                        branch["then"]["not"]["anyOf"].reverse()
                    elif mutation == "extra_branch":
                        branch["unreviewed"] = False
                    elif mutation == "result_false_is_zero":
                        result["additionalProperties"] = 0
                    elif mutation == "old_else":
                        branch["else"]["additionalProperties"] = 0
                    elif mutation == "consistent_old_else":
                        prior = next(item for item in _catalog_before_module_selfhost(changed)["tools"]
                                     if item["name"] == name)
                        prior["outputSchema"]["properties"]["result"]["additionalProperties"] = 0
                        tool.clear()
                        tool.update(_module_selfhost_extension(prior))
                    elif mutation == "count_true_is_one":
                        properties["checks"]["maxItems"] = True
                    elif mutation == "subject_false_is_zero":
                        properties["subject"]["additionalProperties"] = 0
                    elif mutation == "claim":
                        properties["checks"]["items"]["properties"]["claim"]["const"] = "behavior_equivalence"
                    elif mutation == "checker":
                        properties["checks"]["items"]["properties"]["checker"]["properties"][
                            "method"]["const"] = "independent_scalar_call_core_equivalence"
                    elif mutation == "backend":
                        properties["codegen_backend"]["const"] = "hia-direct"
                    elif mutation == "linker_false_is_zero":
                        properties["linker_used"]["const"] = 0
                    else:
                        result["properties"]["codegen_backend"]["enum"].append("unreviewed")
                before_changed = _catalog_wire(changed)
                with self.subTest(tool=name, module_selfhost_mutation=mutation):
                    with self.assertRaises(AssertionError):
                        _catalog_before_resource_migration(json.dumps(changed).encode("utf-8"))
                    self.assertEqual(_catalog_wire(changed), before_changed)
        self.assertEqual(diagnostic.CATALOG.read_bytes(), raw)

    def test_mixed_schema_partition_is_rejected(self):
        raw = (ROOT / "examples/hia_bootstrap/mcp_input_diagnostic.hepta").read_bytes()
        workspace, _facts = w.sibling("word64_partition_binding").partition(raw, "diagnostic", 4)
        value = a.document(workspace)
        value["modules"][0]["core"]["schema"] = "hepta.hia.program.v8"
        protocol = w.sibling("word64_workspace_protocol")
        with self.assertRaises(ValueError):
            protocol.capture_workspace(protocol.wire(value), entry="f0")

    def test_real_v9_borrow_type_effect_and_version_refusals_remain(self):
        raw = (ROOT / "examples/hia_bootstrap/mcp_input_diagnostic.hepta").read_bytes()
        original = assemble_program(raw).as_dict()
        for kind in ("version", "offset", "loan", "effect", "attrs"):
            value = copy.deepcopy(original)
            fn = next(fn for fn in value["functions"] if any(op["op"] == "buffer.store.u64.le"
                for block in fn["blocks"] for op in block["ops"]))
            op = next(op for block in fn["blocks"] for op in block["ops"] if op["op"] == "buffer.store.u64.le")
            if kind == "version":
                value["schema"] = "hepta.hia.program.v8"
            elif kind == "offset":
                op["args"][1] = op["args"][2]
            elif kind == "loan":
                op["args"][0] = op["args"][2]
            elif kind == "effect":
                fn["effects"].remove("write")
            else:
                op["attrs"] = {"unchecked": True}
            with self.subTest(kind=kind), self.assertRaises(HIAProgramRejected):
                verify_program(value)


class Word64Bindings(unittest.TestCase):
    def test_closed_request_and_all_new_digest_bindings(self):
        value = request()
        w.validate_request(value, ROOT)
        for key in value:
            invalid = dict(value)
            del invalid[key]
            with self.subTest(missing=key), self.assertRaises(ValueError):
                w.validate_request(invalid, ROOT)
        for key in w.binding_fields():
            for replacement in (None, True, "A" * 64, "0" * 63, "z" * 64):
                with self.subTest(key=key, replacement=replacement), self.assertRaises(ValueError):
                    w.validate_request({**value, key: replacement}, ROOT)
        with self.assertRaises(ValueError):
            w.validate_request({**value, "ambient_owner": "arbitrary.elf"}, ROOT)

    def test_original_budgets_uniform_inputs_and_paths_remain_strict(self):
        value = request()
        for key, replacement in (("parts", True), ("parts", 1), ("parts", 65), ("entry", "f1"),
                ("namespace", "../source"), ("source_root", str(HERE)), ("driver_root", str(ROOT)),
                ("current_driver_root", str(HERE)), ("budgets", {**a.BUDGETS, "CPU_seconds": 11})):
            with self.subTest(key=key), self.assertRaises(ValueError):
                w.validate_request({**value, key: replacement}, ROOT)

    def test_child_binding_cannot_hide_missing_calls_or_execute_target(self):
        wanted = request()
        raw = observer.canonical(wanted)
        observed = {"schema": w.CHILD_SCHEMA, "status": w.STATUS, "error": None,
            "request_sha256": a.digest(raw), **{key: wanted[key] for key in w.binding_fields()},
            "retained_inputs_unchanged": True, "target_image_loaded": False, "target_image_executed": False,
            "completed_native_calls": 10, "observations": [{}] * 10}
        w.validate_child(observed, wanted, raw)
        for key, replacement in (("completed_native_calls", True), ("completed_native_calls", 8),
                ("target_image_loaded", True), ("target_image_executed", True), ("status", "HOLD"),
                ("object_report_sha256", "9" * 64), ("current_g3_selection_sha256", "9" * 64)):
            with self.subTest(key=key), self.assertRaises(ValueError):
                w.validate_child({**observed, key: replacement}, wanted, raw)

    def test_noncontext_cannot_authorize_a_caller_selected_object(self):
        with self.assertRaises(ValueError):
            w.prepare(object(), Path("/unused"), "1" * 64)

    def test_closed_word64_inventory_includes_complete_HIA_and_rejects_shadows(self):
        actual, kept = w.snapshot(selection, observer)
        self.assertEqual(set(a.document(actual)["files"]), set(w.SOURCE_FILES))
        self.assertIn(w.SOURCE_NAME, a.document(actual)["files"])
        for capture in kept:
            capture.recheck()
        for extra in ("ambient.py", "word64_sources/extra.hepta", "__pycache__/cached.pyc"):
            with self.subTest(extra=extra), tempfile.TemporaryDirectory() as tmp:
                folder = Path(tmp)
                for name in w.SOURCE_FILES:
                    path = folder / name
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes((HERE / name).read_bytes())
                with patch.object(w, "HERE", folder), patch.object(w, "current", lambda: a):
                    _before, captures = w.snapshot(selection, observer)
                    path = folder / extra
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(b"unadmitted")
                    with self.assertRaises(ValueError):
                        w.snapshot(selection, observer)
                    with self.assertRaises(ValueError):
                        captures[-1].recheck()


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0]], verbosity=2)
