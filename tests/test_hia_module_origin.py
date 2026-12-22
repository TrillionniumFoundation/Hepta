"""Structural origins retained from one actual native module materialization."""
from copy import deepcopy
from hashlib import sha256
import builtins
import json
from pathlib import Path
import platform
import shutil
import struct
import tempfile
import unittest
from unittest.mock import Mock, patch

from hepta.hia_core_api import adapt_workspace_interfaces, link_module_workspace
from hepta.hia_core_module_graph_native import (
    CoreModuleRejected, NativeCoreModuleGraph, SOURCE, WORKSPACE_SCHEMA,
    encode_workspace, link_workspace,
)
from hepta.hia_module_interface import (
    ModuleInterfaceRejected, TARGET, WORKSPACE_SCHEMA as TYPED_SCHEMA,
    module_interface_profile,
)
from hepta.hia_program import HIAProgramRejected
from hepta.hia_program_runtime import execute_program
from tests.test_hia_core_module_graph_native import project
from tests.test_hia_module_interface import returned_loan_workspace
from tests.test_hia_program import b, c, f, jump, ret


def node_at(document, path):
    value = document
    for part in path.lstrip("/").split("/"):
        value = value[int(part)] if isinstance(value, list) else value[part]
    return value


class StructuralOriginSelectionTests(unittest.TestCase):
    def test_selection_requires_a_real_bool_before_any_native_invocation(self):
        native = Mock()
        native.run.side_effect = AssertionError("invalid selection reached native policy")
        for value in (None, 0, 1, "true", [], {}):
            with self.subTest(value=value):
                with self.assertRaisesRegex(CoreModuleRejected, "must be a bool"):
                    link_workspace({}, native=native, include_provenance=value)
                with self.assertRaisesRegex(ModuleInterfaceRejected, "must be a bool"):
                    link_module_workspace({}, native=native, target=TARGET,
                                          include_provenance=value)
        native.run.assert_not_called()

    def test_discovery_declares_only_the_explicit_structural_api(self):
        selected = module_interface_profile()["structural_origin"]
        self.assertEqual(selected["api"], "hepta.hia_core_api.link_module_workspace")
        self.assertEqual(selected["schema"], "hepta.hia.core-workspace-origin.v1")
        self.assertEqual(selected["selection"], "include_provenance=True")
        self.assertFalse(selected["default_enabled"])
        self.assertTrue(selected["structural_only"])
        self.assertFalse(selected["source_byte_spans"])
        self.assertFalse(selected["machine_locations"])


_NATIVE = platform.system() == "Linux" and platform.machine() == "x86_64" and shutil.which("ld")


@unittest.skipUnless(_NATIVE, "actual native module graph requires Linux x86-64 and ld")
class NativeStructuralOriginTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools.qualify_hia_selfhost import build_seed, compile_stage
        cls.temporary = tempfile.TemporaryDirectory(prefix="hia-module-origins-")
        folder = Path(cls.temporary.name)
        seed, _ = build_seed(folder)
        image, cls.compiler_receipt = compile_stage(
            folder, "origin-graph", seed, SOURCE.read_bytes(), image_format="seed-shared")
        raw = image.read_bytes()
        cls.native = NativeCoreModuleGraph(raw, sha256(raw).hexdigest())

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()

    def observed_link(self, document, *, typed=False):
        original_run = self.native.run
        observations = []

        def observe(packet):
            result = original_run(packet)
            observations.append((packet, result))
            return result

        with patch.object(self.native, "run", side_effect=observe):
            if typed:
                checked, receipt = link_module_workspace(
                    document, native=self.native, target=TARGET, include_provenance=True)
            else:
                checked, receipt = link_workspace(
                    document, native=self.native, include_provenance=True)
        self.assertEqual(len(observations), 1)
        origin = receipt["structural_origin"]
        packet, result = observations[0]
        self.assertEqual(origin["native_graph_input_sha256"], sha256(packet).hexdigest())
        self.assertEqual(origin["native_graph_result_sha256"], sha256(result).hexdigest())
        self.assertEqual(origin["native_image_sha256"], self.native.image_sha256)
        self.assertEqual(origin["linked_core_sha256"], checked.sha256)
        _, modules, _, imports, calls, *_ = struct.unpack_from("<10Q", packet)
        targets = struct.unpack_from("<" + str(calls) + "Q", result,
                                     64 + 8 * (modules + imports))
        self.assertEqual([row["native_target_function_index"] for row in origin["calls"]],
                         list(targets))
        self.assertEqual([row["native_call_index"] for row in origin["calls"]],
                         list(range(calls)))
        return checked, receipt

    def test_complete_inventory_keeps_default_receipt_and_encoder_wire(self):
        document = project(7)
        original = deepcopy(document)
        encoded = encode_workspace(document)
        self.assertEqual(len(encoded), 5)
        ordinary, plain = link_workspace(document, native=self.native)
        explicit, disabled = link_workspace(document, native=self.native,
                                             include_provenance=False)
        checked, report = self.observed_link(document)
        origin = report.pop("structural_origin")
        self.assertEqual(report, plain)
        self.assertEqual(disabled, plain)
        self.assertEqual(checked.canonical_bytes, ordinary.canonical_bytes)
        self.assertEqual(explicit.canonical_bytes, ordinary.canonical_bytes)
        self.assertEqual(document, original)
        self.assertEqual(encode_workspace(document), encoded)
        self.assertEqual(origin["source_schema"], WORKSPACE_SCHEMA)
        self.assertEqual(origin["workspace_input_sha256"], sha256(encoded[4]).hexdigest())
        self.assertEqual(origin["materialization_workspace_sha256"],
                         origin["workspace_input_sha256"])
        self.assertEqual(origin["inventory"], {
            "functions": 2, "blocks": 2, "operations": 3, "terminators": 2,
            "call_sites": 1, "nodes": 9})
        pairs = {(row["source_path"], row["linked_path"]) for row in origin["nodes"]}
        self.assertEqual(len(pairs), 9)
        self.assertIn(("/modules/1/core/functions/0/blocks/0/ops/1",
                       "/functions/1/blocks/0/ops/1"), pairs)
        self.assertIn(("/modules/0/core/functions/0/blocks/0/term",
                       "/functions/0/blocks/0/term"), pairs)
        for row in origin["nodes"]:
            self.assertIsInstance(node_at(document, row["source_path"]), dict)
            self.assertIsInstance(node_at(checked.as_dict(), row["linked_path"]), dict)
        self.assertEqual(execute_program(checked, "work", [41])["result"], 48)
        self.assertEqual(self.compiler_receipt["forbidden_compiler_modules_loaded"], [])
        self.assertFalse(origin["claims"]["source_byte_spans"])
        self.assertFalse(origin["claims"]["machine_locations"])
        self.assertFalse(origin["claims"]["second_name_resolution"])
        origin["nodes"].clear()
        self.assertEqual(checked.canonical_bytes, ordinary.canonical_bytes)

    def test_public_name_capture_and_same_names_keep_actual_provider_indexes(self):
        document = project()
        app = document["modules"][0]
        app["core"]["functions"][0]["name"] = "f1"
        app["exports"] = ["f1"]
        app["core"]["functions"].append(f(
            "work", [], ["u32"], [],
            [b("entry", [], [c("value", "u32", 12)], ret("value"))]))
        document["modules"][1]["core"]["functions"].insert(0, f(
            "unused", [], ["u32"], [],
            [b("entry", [], [c("value", "u32", 5)], ret("value"))]))
        original_import = builtins.__import__

        def guarded(name, *args, **kwargs):
            if name in {"hepta.modules", "hepta.packages", "hepta.pipeline",
                        "hepta.parser", "hepta.semantics"}:
                raise AssertionError("high-level resolver reached")
            return original_import(name, *args, **kwargs)

        with patch("builtins.__import__", side_effect=guarded):
            checked, report = self.observed_link(document)
        self.assertEqual([fn["name"] for fn in checked.as_dict()["functions"]],
                         ["f1", "f2", "f3", "f4"])
        self.assertEqual(report["structural_origin"]["calls"], [{
            "native_call_index": 0, "native_target_function_index": 3,
            "source_path": "/modules/0/core/functions/0/blocks/0/ops/0",
            "linked_path": "/functions/0/blocks/0/ops/0",
            "provider_source_path": "/modules/1/core/functions/1",
            "provider_linked_path": "/functions/3",
        }])
        self.assertEqual(execute_program(checked, "f1", [41])["result"], 42)

    def test_module_and_block_arrays_are_not_native_topological_order(self):
        for reverse in (False, True):
            with self.subTest(reverse=reverse):
                document = project()
                app = document["modules"][0]["core"]["functions"][0]
                app["blocks"][0]["term"] = jump("done", "result")
                app["blocks"].insert(0, b("done", [("answer", "u32")], [], ret("answer")))
                if reverse:
                    document["modules"].reverse()
                checked, receipt = self.observed_link(document)
                source_module = 1 if reverse else 0
                source_function = source_module
                call = receipt["structural_origin"]["calls"][0]
                self.assertEqual(call["source_path"],
                    f"/modules/{source_module}/core/functions/0/blocks/1/ops/0")
                self.assertEqual(call["linked_path"],
                    f"/functions/{source_function}/blocks/1/ops/0")
                self.assertEqual(call["native_target_function_index"], 0 if reverse else 1)
                self.assertEqual(receipt["module_order"], [0, 1] if reverse else [1, 0])
                self.assertEqual(execute_program(checked, "work", [41])["result"], 42)

    def test_typed_input_and_legacy_projection_have_distinct_bound_identities(self):
        wrapper, _ = adapt_workspace_interfaces(project(), native=self.native, target=TARGET)
        raw = (json.dumps(wrapper, indent=2) + "\n").encode()
        plain_checked, plain = link_module_workspace(raw, native=self.native, target=TARGET)
        checked, report = self.observed_link(raw, typed=True)
        origin = report.pop("structural_origin")
        self.assertEqual(report, plain)
        self.assertEqual(checked.canonical_bytes, plain_checked.canonical_bytes)
        self.assertEqual(origin["source_schema"], TYPED_SCHEMA)
        self.assertEqual(origin["workspace_input_sha256"], sha256(raw).hexdigest())
        self.assertEqual(origin["workspace_input_sha256"], report["workspace_input_sha256"])
        self.assertEqual(origin["materialization_workspace_schema"], WORKSPACE_SCHEMA)
        self.assertEqual(origin["materialization_workspace_sha256"],
                         report["legacy_workspace_sha256"])
        self.assertNotEqual(origin["workspace_input_sha256"],
                            origin["materialization_workspace_sha256"])
        for key in ("native_graph_input_sha256", "native_graph_result_sha256"):
            self.assertEqual(origin[key], report["graph"][key])
        for row in origin["nodes"]:
            self.assertIsInstance(node_at(wrapper, row["source_path"]), dict)

    def test_returned_loans_keep_operation_identity_and_contract_refusals(self):
        for version in (8, 9):
            with self.subTest(version=version):
                wrapper, _ = adapt_workspace_interfaces(
                    returned_loan_workspace(version), native=self.native, target=TARGET)
                checked, report = self.observed_link(wrapper, typed=True)
                result = execute_program(checked, "entrypoint", [])
                self.assertEqual(result["result"], 17)
                self.assertEqual(result["resources"]["live_owners"], 0)
                loan_nodes = [row for row in report["structural_origin"]["nodes"]
                              if row["kind"] == "operation"
                              and node_at(wrapper, row["source_path"])["op"] == "loan.end"]
                self.assertTrue(loan_nodes)
                for row in loan_nodes:
                    self.assertEqual(node_at(checked.as_dict(), row["linked_path"])["op"], "loan.end")
                provider = wrapper["modules"][1]["core"]["functions"][0]
                provider["return_loans"] = ["right"]
                provider["blocks"][0]["term"] = ret("right")
                wrapper["modules"][1]["interface"]["exports"][0]["return_loans"] = [1]
                with self.assertRaisesRegex(ModuleInterfaceRejected, "imports.*return_loans") as caught:
                    link_module_workspace(wrapper, native=self.native, target=TARGET,
                                          include_provenance=True)
                self.assertFalse(hasattr(caught.exception, "structural_origin"))
                wrapper["modules"][0]["interface"]["imports"][0]["return_loans"] = [1]
                changed, _ = self.observed_link(wrapper, typed=True)
                self.assertEqual(execute_program(changed, "entrypoint", [])["result"], 29)

    def test_native_and_core_failures_never_publish_provenance_or_change_input(self):
        cases = []
        missing = project()
        missing["modules"][0]["core"]["functions"][0]["blocks"][0]["ops"][0]["attrs"]["function"] = "missing"
        cases.append(missing)
        private = project()
        private["modules"][1]["exports"] = []
        cases.append(private)
        cycle = project()
        cycle["modules"][1]["imports"] = [{"alias": "back", "module": "app", "symbol": "work"}]
        cases.append(cycle)
        invalid_core = project()
        invalid_core["modules"][1]["core"]["functions"][0]["blocks"][0]["term"] = ret("absent")
        cases.append(invalid_core)
        no_term = project()
        del no_term["modules"][1]["core"]["functions"][0]["blocks"][0]["term"]
        cases.append(no_term)
        for index, document in enumerate(cases):
            with self.subTest(case=index):
                original = deepcopy(document)
                failures = []
                for include in (False, True):
                    with patch.object(self.native, "run", wraps=self.native.run) as run:
                        with self.assertRaises((CoreModuleRejected, HIAProgramRejected)) as caught:
                            link_workspace(document, native=self.native, include_provenance=include)
                    self.assertEqual(run.call_count, 1)
                    self.assertFalse(hasattr(caught.exception, "structural_origin"))
                    failures.append((type(caught.exception), str(caught.exception)))
                self.assertEqual(failures[0], failures[1])
                self.assertEqual(document, original)


if __name__ == "__main__":
    unittest.main()
