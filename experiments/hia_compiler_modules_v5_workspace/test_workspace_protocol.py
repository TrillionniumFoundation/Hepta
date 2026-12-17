"""Pure protocol controls with explicitly synthetic graph results; no native call."""
from copy import deepcopy
from dataclasses import replace
import json
import os
from pathlib import Path
import struct
import sys
import unittest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
from hepta.hia_module_import_scope import select_repository_namespaces, check_repository_imports
select_repository_namespaces()
from experiments.hia_compiler_modules_v5.scale_fixture import program, alias_control
from experiments.hia_compiler_modules_v5_workspace.workspace_protocol import (
    capture_workspace, bind_graph_result, wire, WorkspaceRejected, RESULT, NONE,
)
from hepta.hia_program import HIAProgramRejected
from hepta.hia_core_module_graph_native import encode_workspace
from hepta.hia_native_helpers import native_helpers_scope_active


def declared_workspace(count=4, rounds=1):
    original = program(count, rounds)
    original["functions"][0]["name"] = "begin"
    parts = []
    for index, fn in enumerate(original["functions"]):
        deps = [] if index + 1 == count else [{
            "alias": "f" + str(index + 1), "module": "part_" + str(index + 1),
            "symbol": "f" + str(index + 1)}]
        parts.append({"core": {"schema": original["schema"], "module": "part_" + str(index),
                               "functions": [deepcopy(fn)]},
                      "imports": deps, "exports": [fn["name"]]})
    permutation = [0, 2, 3, 1] if count == 4 else list(range(count))
    return {"schema": "hepta.hia.core-workspace.v1", "entry": "part_0",
            "modules": [parts[i] for i in permutation]}


def synthetic_result(workspace, order):
    """A test fixture, never used by the native compiler pipeline."""
    facts, doc, definitions, calls, _raw = encode_workspace(workspace)
    _magic, nm, nf, ni, nc, nx, *_ = struct.unpack_from("<10Q", facts)
    by_name = {fn["name"]: i for i, fn in enumerate(definitions)}
    imports = [by_name[item["symbol"]] for module in doc["modules"] for item in module["imports"]]
    targets = [by_name[definitions[fi]["blocks"][bi]["ops"][oi]["attrs"]["function"]]
               for fi, bi, oi in calls]
    entry = next(i for i, module in enumerate(doc["modules"]) if module["core"]["module"] == doc["entry"])
    exports = [by_name[symbol] if mi == entry else NONE
               for mi, module in enumerate(doc["modules"]) for symbol in module["exports"]]
    return struct.pack("<8Q", RESULT, nm, nf, ni, nc, nx, entry, 0) + b"".join(
        struct.pack("<Q", value) for value in [*order, *imports, *targets, *exports])


class WorkspaceProtocolTests(unittest.TestCase):
    def test_supplied_graph_binding_preserves_bodies_and_uses_result_order(self):
        workspace = declared_workspace()
        capture = capture_workspace(wire(workspace), entry="begin")
        plan = bind_graph_result(capture, synthetic_result(workspace, [2, 1, 3, 0]))
        self.assertEqual([item.source_index for item in plan.modules], [2, 1, 3, 0])
        self.assertEqual([item.module for item in plan.modules], ["part_3", "part_2", "part_1", "part_0"])
        for item in plan.modules:
            value = json.loads(item.wire)
            original = workspace["modules"][item.source_index]
            self.assertEqual(value["core"]["functions"], original["core"]["functions"])
            if item.public:
                self.assertEqual(value["core"]["exports"], ["begin"])
            else:
                self.assertNotIn("exports", value["core"])
        binding = json.loads(plan.binding_json)
        self.assertFalse(binding["supplied_result_binding_is_native_execution_evidence"])
        self.assertTrue(binding["native_operation_and_output_admission_pending"])

    def test_caller_forged_capture_refused(self):
        workspace = declared_workspace()
        capture = capture_workspace(wire(workspace), entry="begin")
        with self.assertRaises(WorkspaceRejected):
            bind_graph_result(replace(capture, facts=b"wrong"), synthetic_result(workspace, [2, 1, 3, 0]))

    def test_wrong_native_call_target_refused(self):
        workspace = declared_workspace()
        capture = capture_workspace(wire(workspace), entry="begin")
        result = bytearray(synthetic_result(workspace, [2, 1, 3, 0]))
        struct.pack_into("<Q", result, 64 + 8 * (4 + 3), 0)
        with self.assertRaises(WorkspaceRejected):
            bind_graph_result(capture, bytes(result))

    def test_dependency_order_must_precede_caller(self):
        workspace = declared_workspace()
        capture = capture_workspace(wire(workspace), entry="begin")
        with self.assertRaises(WorkspaceRejected):
            bind_graph_result(capture, synthetic_result(workspace, [0, 1, 2, 3]))

    def test_public_three_resource_u32_signature_is_explicit(self):
        workspace = declared_workspace()
        workspace["modules"][0]["core"]["functions"][0]["returns"] = ["u64"]
        with self.assertRaises(WorkspaceRejected):
            capture_workspace(wire(workspace), entry="begin")

    def test_import_renaming_is_outside_profile(self):
        workspace = declared_workspace()
        workspace["modules"][0]["imports"][0]["alias"] = "renamed"
        with self.assertRaises(WorkspaceRejected):
            capture_workspace(wire(workspace), entry="begin")

    def test_original_function_and_operation_caps_remain(self):
        for count, rounds in ((129, 1), (112, 19)):
            document = program(count, rounds)
            workspace = {"schema": "hepta.hia.core-workspace.v1", "entry": "oversize",
                         "modules": [{"core": {**document, "module": "oversize"},
                                      "imports": [], "exports": ["f0"]}]}
            with self.subTest(count=count, rounds=rounds), self.assertRaises(WorkspaceRejected):
                capture_workspace(wire(workspace), entry="f0")

    def test_complete_core_rejects_duplicated_mutable_authority(self):
        document = alias_control()
        workspace = {"schema": "hepta.hia.core-workspace.v1", "entry": document["module"],
                     "modules": [{"core": document, "imports": [], "exports": ["f0"]}]}
        capture = capture_workspace(wire(workspace), entry="f0")
        with self.assertRaises(HIAProgramRejected):
            bind_graph_result(capture, synthetic_result(workspace, [0]))

    def test_complete_core_rejects_unknown_operation_fields(self):
        workspace = declared_workspace()
        workspace["modules"][0]["core"]["functions"][0]["blocks"][0]["ops"][0]["unknown"] = True
        capture = capture_workspace(wire(workspace), entry="begin")
        with self.assertRaises(HIAProgramRejected):
            bind_graph_result(capture, synthetic_result(workspace, [2, 1, 3, 0]))

    def test_complete_core_rejects_cross_module_argument_type(self):
        workspace = declared_workspace()
        operations = workspace["modules"][0]["core"]["functions"][0]["blocks"][0]["ops"]
        call = next(row for row in operations if row["op"] == "call")
        call["args"][1] = operations[0]["out"][0]["name"]  # usize, not the original u64 seed
        capture = capture_workspace(wire(workspace), entry="begin")
        with self.assertRaises(HIAProgramRejected):
            bind_graph_result(capture, synthetic_result(workspace, [2, 1, 3, 0]))

    def test_complete_core_rejects_cross_module_effect_mismatch(self):
        workspace = declared_workspace()
        caller = workspace["modules"][1]["core"]["functions"][0]  # f2 calls f3
        caller["effects"] = []
        caller["blocks"][0]["ops"] = [{
            "op": "call", "args": ["v0", "v1"],
            "out": [{"name": "v2", "type": "u64"}], "attrs": {"function": "f3"}}]
        caller["blocks"][0]["term"] = {"op": "ret", "values": ["v2"]}
        capture = capture_workspace(wire(workspace), entry="begin")
        with self.assertRaises(HIAProgramRejected):
            bind_graph_result(capture, synthetic_result(workspace, [2, 1, 3, 0]))

    def test_complete_core_rejects_missing_SSA_result(self):
        workspace = declared_workspace()
        workspace["modules"][0]["core"]["functions"][0]["blocks"][0]["term"]["values"] = ["absent"]
        capture = capture_workspace(wire(workspace), entry="begin")
        with self.assertRaises(HIAProgramRejected):
            bind_graph_result(capture, synthetic_result(workspace, [2, 1, 3, 0]))

    def test_graph_entry_header_cannot_select_another_module(self):
        workspace = declared_workspace()
        capture = capture_workspace(wire(workspace), entry="begin")
        result = bytearray(synthetic_result(workspace, [2, 1, 3, 0]))
        struct.pack_into("<Q", result, 48, 2)
        with self.assertRaises(WorkspaceRejected):
            bind_graph_result(capture, bytes(result))

    def test_private_cross_module_import_cannot_be_forged_public(self):
        workspace = declared_workspace()
        workspace["modules"][2]["exports"] = []
        capture = capture_workspace(wire(workspace), entry="begin")
        with self.assertRaises(WorkspaceRejected):
            bind_graph_result(capture, synthetic_result(workspace, [2, 1, 3, 0]))


if __name__ == "__main__":
    if native_helpers_scope_active() or any(key.startswith("HEPTA_HIA_") for key in os.environ):
        raise ValueError("pure controls refuse ambient native scopes")
    check_repository_imports()
    unittest.main(verbosity=2)
