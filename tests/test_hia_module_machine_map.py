"""One real native module link joined to one real object-emission capture."""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import shutil
import unittest
from unittest.mock import Mock, patch

from hepta import hia_module_source_map as module_map
from hepta import hia_program_native as backend
from hepta.hia_agent_assembly import render_assembly
from hepta.hia_core_api import adapt_workspace_interfaces, link_module_workspace
from hepta.hia_program import HIAProgramRejected
from hepta.hia_source_map import MachineSourceMapRejected
from tests.test_hia_core_module_graph_native import project
from tests.test_hia_machine_plan import explicit_plan
from tests.test_hia_machine_source_map import independent_text
from tests.test_hia_module_interface import returned_loan_workspace
from tests import test_hia_module_origin as origin_tests
from tests.test_hia_module_origin import node_at
from tests.test_hia_program import b, c, f, jump, ret

TARGET = module_map.TARGET


class ModuleMapSelectionTests(unittest.TestCase):
    def test_live_discovery_uses_the_same_schema_target_and_explicit_entrypoints(self):
        from hepta.hia_agent_contract import catalog, validate
        from hepta.hia_module_interface import module_interface_profile
        profile = module_interface_profile()
        entry = profile["object_source_map"]
        self.assertEqual(entry["schema"], module_map.SCHEMA)
        self.assertEqual(entry["targets"], [module_map.TARGET])
        for name, function in (("api", module_map.emit_module_workspace_machine_with_map),
                               ("query_api", module_map.locate_module_object_instruction)):
            self.assertEqual(entry[name], function.__module__ + "." + function.__name__)
        self.assertFalse(entry["default_enabled"])
        self.assertFalse(entry["source_byte_spans"])
        self.assertFalse(entry["loaded_addresses"])
        self.assertFalse(entry["mapping_grants_admission"])
        self.assertTrue(entry["machine_locations"])
        self.assertTrue(entry["generated_assembly_spans"])
        self.assertFalse(profile["structural_origin"]["machine_locations"])
        # The explicit Typed scalar producer already accepts this wrapper and
        # publishes original JSON positions. Object locations remain SDK-only.
        self.assertTrue(profile["MCP_available"])
        self.assertEqual(profile["MCP_producer"]["input_format"], "module-workspace-json.v1")
        self.assertTrue(profile["source_maps"]["mcp_typed_producer_map_enabled"])
        self.assertFalse(entry["MCP_available"])
        self.assertTrue(profile["MCP_import"]["compile_only"])
        self.assertEqual(entry["selection"], "explicit API call")
        # The declared workspace import is an MCP route; object-map selection
        # and execution authority remain outside its actual request contract.
        tools, digest = catalog()
        candidate = next(tool for tool in tools["tools"] if tool["name"] == "hia_candidate")
        request = {"catalog_sha256": digest, "request_key": "module-map-boundary",
            "context": {"id": "context", "sha256": "a" * 64},
            "change": {"kind": "import", "format": profile["MCP_import"]["format"],
                "source": {"id": "source", "sha256": "b" * 64,
                           "uri": "hia://artifacts/source"}}}
        validate(request, candidate["inputSchema"])
        for field, value in (("include_provenance", True), ("include_machine_map", True),
                             ("execute", True), ("typed_scalar_workspace_profile",
                              profile["MCP_import"]["producer_profile"])):
            changed = deepcopy(request)
            changed["change"][field] = value
            with self.subTest(unavailable_selection=field), self.assertRaises(ValueError):
                validate(changed, candidate["inputSchema"])

    def test_unsupported_target_and_mutable_query_bytes_refuse_before_native(self):
        native = Mock()
        native.run.side_effect = AssertionError("invalid selection entered native graph")
        for target in (None, False, [], "aarch64-unknown-linux-gnu", "x86_64-pc-windows-msvc"):
            with self.subTest(target=target), self.assertRaises(MachineSourceMapRejected):
                module_map.emit_module_workspace_machine_with_map({}, native=native, target=target)
        for raw, path in ((bytearray(), "/modules/0"), (b"", None), (b"", 7)):
            with self.subTest(path=path), self.assertRaises(MachineSourceMapRejected):
                module_map.locate_module_object_instruction({}, raw, path, native=native, target=TARGET)
        native.run.assert_not_called()


_NATIVE = platform.system() == "Linux" and platform.machine() == "x86_64" and shutil.which("ld")


@unittest.skipUnless(_NATIVE, "actual native module map requires Linux x86-64 and ld")
class NativeModuleMachineMapTests(unittest.TestCase):
    setUpClass = classmethod(origin_tests.NativeStructuralOriginTests.setUpClass.__func__)
    tearDownClass = classmethod(origin_tests.NativeStructuralOriginTests.tearDownClass.__func__)

    def typed(self, value=None):
        return adapt_workspace_interfaces(
            project(7) if value is None else value, native=self.native, target=TARGET)[0]

    def emit(self, source, **kwargs):
        return module_map.emit_module_workspace_machine_with_map(
            source, native=self.native, target=TARGET, **kwargs)

    def observations(self):
        source = self.typed()
        checked, receipt = link_module_workspace(
            source, native=self.native, target=TARGET, include_provenance=True)
        assembly = render_assembly(checked)
        image, observed = backend.emit_assembly_machine_with_map(
            assembly, source_name="<linked-module-core>", target=TARGET)
        return source, checked, receipt["structural_origin"], assembly, image, observed

    def test_real_graph_once_and_default_object_bytes_unchanged(self):
        source = self.typed()
        original = deepcopy(source)
        with patch.object(self.native, "run", wraps=self.native.run) as graph:
            image, mapping = self.emit(source)
        self.assertEqual(graph.call_count, 1)
        checked, receipt = link_module_workspace(
            source, native=self.native, target=TARGET, include_provenance=True)
        plain = backend.emit_program_machine(checked)
        self.assertEqual((image.object_bytes, image.text_bytes, image.core_sha256),
                         (plain.object_bytes, plain.text_bytes, plain.core_sha256))
        self.assertEqual(source, original)
        self.assertEqual(mapping["linked_core_sha256"], checked.sha256)
        self.assertEqual(mapping["calls"], receipt["structural_origin"]["calls"])
        self.assertEqual(mapping["node_count"], 3)
        self.assertFalse(mapping["source_byte_spans"])
        self.assertFalse(mapping["mapping_grants_admission"])
        self.assertFalse(mapping["all_machine_bytes_mapped"])
        self.assertIn("loaded addresses", mapping["unsupported"])
        mapping["nodes"].clear()
        self.assertEqual(self.emit(source)[1]["node_count"], 3)

    def test_actual_elf_intervals_and_generated_spans_remain_distinct_from_json(self):
        source = self.typed()
        raw = (json.dumps(source, indent=3).replace("\n", "\r\n") + "\r\n").encode()
        image, mapping = self.emit(raw)
        self.assertEqual(mapping["workspace_input_sha256"], sha256(raw).hexdigest())
        checked, _ = link_module_workspace(raw, native=self.native, target=TARGET)
        assembly = render_assembly(checked).encode()
        self.assertEqual(mapping["generated_assembly"]["sha256"], sha256(assembly).hexdigest())
        self.assertNotEqual(mapping["workspace_input_sha256"], mapping["generated_assembly"]["sha256"])
        section, file_offset, text_size = independent_text(image)
        self.assertEqual(image.object_bytes[file_offset:file_offset + text_size], image.text_bytes)
        for row in mapping["nodes"]:
            self.assertIsInstance(node_at(source, row["source_path"]), dict)
            self.assertIsInstance(node_at(checked.as_dict(), row["linked_path"]), dict)
            span = row["generated_assembly_span"]
            self.assertEqual(span["path"], row["linked_path"])
            self.assertIn(b" = ", assembly[span["byte_start"]:span["byte_end"]])
            loc, = row["locations"]
            a, z = loc["section_offset_start"], loc["section_offset_end"]
            self.assertEqual(loc["section_index"], section)
            self.assertEqual(loc["object_file_offset_start"], file_offset + a)
            self.assertEqual(loc["object_file_offset_end"], file_offset + z)
            actual = image.object_bytes[file_offset + a:file_offset + z]
            self.assertEqual(actual, image.text_bytes[a:z])
            self.assertEqual(loc["bytes_sha256"], sha256(actual).hexdigest())

    def test_array_order_native_dependency_order_and_machine_order_stay_separate(self):
        workspace = project()
        app = workspace["modules"][0]["core"]["functions"][0]
        app["blocks"][0]["term"] = jump("done", "result")
        app["blocks"].insert(0, b("done", [("answer", "u32")], [], ret("answer")))
        for reverse in (False, True):
            value = deepcopy(workspace)
            if reverse:
                value["modules"].reverse()
            source = self.typed(value)
            checked, _ = link_module_workspace(source, native=self.native, target=TARGET)
            names = [fn["name"] for fn in checked.as_dict()["functions"]]
            plan = explicit_plan(checked, function_order=names[::-1], function_alignment=64)
            image, mapping = self.emit(source, machine_plan=plan)
            self.assertEqual(image.object_bytes,
                             backend.emit_program_machine(checked, machine_plan=plan).object_bytes)
            self.assertEqual(mapping["machine_plan_sha256"], image.machine_plan_sha256)
            self.assertEqual(mapping["text_section"]["alignment"], 64)
            call, = mapping["calls"]
            app_index = 1 if reverse else 0
            self.assertEqual(call["source_path"],
                             f"/modules/{app_index}/core/functions/0/blocks/1/ops/0")
            self.assertEqual(call["native_target_function_index"], 0 if reverse else 1)
            self.assertTrue(mapping["emission_order"][0].startswith(
                "/modules/1/core/functions/0/"))
            self.assertTrue(mapping["rel32_fixups"])

    def test_same_function_spellings_use_native_provider_indexes(self):
        value = project()
        app = value["modules"][0]
        app["core"]["functions"][0]["name"] = "f1"
        app["exports"] = ["f1"]
        app["core"]["functions"].append(f(
            "work", [], ["u32"], [], [b("entry", [], [c("v", "u32", 12)], ret("v"))]))
        value["modules"][1]["core"]["functions"].insert(0, f(
            "unused", [], ["u32"], [], [b("entry", [], [c("v", "u32", 5)], ret("v"))]))
        _, mapping = self.emit(self.typed(value))
        call, = mapping["calls"]
        self.assertEqual(call["native_target_function_index"], 3)
        self.assertEqual(call["provider_source_path"], "/modules/1/core/functions/1")
        self.assertEqual(call["provider_linked_path"], "/functions/3")
        self.assertEqual(len({n["source_path"] for n in mapping["nodes"]}), mapping["node_count"])

    def test_zero_byte_loan_end_has_no_machine_address(self):
        source = self.typed(returned_loan_workspace(9))
        image, mapping = self.emit(source)
        ended = [n for n in mapping["nodes"] if node_at(source, n["source_path"])["op"] == "loan.end"]
        self.assertTrue(ended)
        for row in ended:
            self.assertEqual((row["status"], row["locations"]), ("no_code", []))
            with self.assertRaisesRegex(MachineSourceMapRejected, "no observed"):
                module_map.locate_module_object_instruction(
                    source, image.object_bytes, row["source_path"], native=self.native, target=TARGET)

    def test_query_relinks_and_reemits_before_accepting_actual_bytes(self):
        source = self.typed()
        image, mapping = self.emit(source)
        path = mapping["nodes"][0]["source_path"]
        with patch.object(self.native, "run", wraps=self.native.run) as graph:
            location = module_map.locate_module_object_instruction(
                source, image.object_bytes, path, native=self.native, target=TARGET)
        self.assertEqual(graph.call_count, 1)
        self.assertEqual(location["node"], mapping["nodes"][0])
        corrupted = bytearray(image.object_bytes)
        corrupted[mapping["nodes"][0]["locations"][0]["object_file_offset_start"]] ^= 1
        with self.assertRaisesRegex(MachineSourceMapRejected, "object bytes differ"):
            module_map.locate_module_object_instruction(
                source, bytes(corrupted), path, native=self.native, target=TARGET)
        for missing in ("/modules/0/core/functions/0", "/module", path + "/args/0"):
            with self.assertRaisesRegex(MachineSourceMapRejected, "no observed"):
                module_map.locate_module_object_instruction(
                    source, image.object_bytes, missing, native=self.native, target=TARGET)
        changed = self.typed(project(8))
        with self.assertRaisesRegex(MachineSourceMapRejected, "object bytes differ"):
            module_map.locate_module_object_instruction(
                changed, image.object_bytes, path, native=self.native, target=TARGET)

    def test_query_accepts_equivalent_json_and_reports_the_current_input_identity(self):
        source = self.typed()
        image, original = self.emit(source)
        raw = (json.dumps(source, indent=4) + "\n").encode()
        self.assertNotEqual(sha256(raw).hexdigest(), original["workspace_input_sha256"])
        path = original["nodes"][0]["source_path"]
        actual = module_map.locate_module_object_instruction(
            raw, image.object_bytes, path, native=self.native, target=TARGET)
        self.assertEqual(actual["workspace_input_sha256"], sha256(raw).hexdigest())
        self.assertEqual(actual["object_sha256"], original["object_sha256"])
        self.assertEqual(actual["node"], original["nodes"][0])

    def test_failed_core_admission_cannot_reach_emission(self):
        source = self.typed()
        source["modules"][1]["core"]["functions"][0]["blocks"][0]["term"] = ret("missing")
        before = deepcopy(source)
        with patch.object(backend, "emit_assembly_machine_with_map") as emit:
            with self.assertRaises(HIAProgramRejected):
                self.emit(source)
        emit.assert_not_called()
        self.assertEqual(source, before)

    def test_incomplete_foreign_and_relabelled_structural_records_refuse(self):
        _, checked, origin, assembly, image, observed = self.observations()
        changes = [
            lambda x: x["nodes"].pop(),
            lambda x: x["nodes"].append(deepcopy(x["nodes"][0])),
            lambda x: x["nodes"][1].update(source_path="/modules/8/core/functions/0/blocks/0"),
            lambda x: x.update(linked_core_sha256="0" * 64),
            lambda x: x["inventory"].update(call_sites=True),
            lambda x: x["claims"].update(whole_core_admission_checked=1),
            lambda x: x["calls"][0].update(native_target_function_index=0),
            lambda x: x["calls"][0].update(provider_source_path="/modules/0/core/functions/0"),
        ]
        for change in changes:
            invalid = deepcopy(origin)
            change(invalid)
            with self.assertRaises(MachineSourceMapRejected):
                module_map._join_object_map(checked, invalid, assembly, image, observed, "0" * 64)

    def test_wrong_object_ranges_and_missing_operation_capture_refuse(self):
        _, checked, origin, assembly, image, observed = self.observations()
        changes = [
            lambda x: x.update(core_sha256="0" * 64),
            lambda x: x.update(object_sha256="0" * 64),
            lambda x: x["nodes"].pop(),
            lambda x: x["nodes"].append(deepcopy(x["nodes"][0])),
            lambda x: x["nodes"][0]["locations"][0].update(object_file_offset_start=1),
            lambda x: x["nodes"][0]["locations"][0].update(section_offset_start=True),
            lambda x: x["nodes"][0]["locations"][0].update(bytes_sha256="0" * 64),
            lambda x: x["nodes"][0].update(status="no_code"),
            lambda x: x["text_section"].update(file_offset=1),
            lambda x: x["emission_order"].append(x["emission_order"][0]),
        ]
        for change in changes:
            invalid = deepcopy(observed)
            change(invalid)
            with self.assertRaises(MachineSourceMapRejected):
                module_map._join_object_map(checked, origin, assembly, image, invalid, "0" * 64)


@unittest.skipUnless(_NATIVE, "actual native module map requires Linux x86-64 and ld")
class NativeLoweringModuleMapTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        value = os.environ.get("HEPTA_HIA_CORE_LOWERING_DEVELOPMENT_MANIFEST")
        if not value:
            raise unittest.SkipTest("requires an explicit source-bound native lowering fixture")
        cls.lowering_manifest = Path(value).resolve(strict=True)
        origin_tests.NativeStructuralOriginTests.setUpClass.__func__(cls)

    tearDownClass = classmethod(origin_tests.NativeStructuralOriginTests.tearDownClass.__func__)

    def test_actual_native_lowering_joins_the_same_ranges_without_host_fallback(self):
        from hepta.hia_core_lowering_native import NativeCoreLowering
        from tests.test_hia_core_lowering_native import selected_guard
        source = adapt_workspace_interfaces(project(7), native=self.native, target=TARGET)[0]
        checked, _ = link_module_workspace(source, native=self.native, target=TARGET)
        names = [fn["name"] for fn in checked.as_dict()["functions"]]
        reordered = explicit_plan(checked, function_order=names[::-1], function_alignment=64)
        for plan in (None, reordered):
            with self.subTest(reordered=plan is not None):
                reference, reference_map = module_map.emit_module_workspace_machine_with_map(
                    source, native=self.native, target=TARGET, machine_plan=plan)
                calls = []
                original = NativeCoreLowering.invoke

                def observed(owner, name, arguments):
                    calls.append(name)
                    return original(owner, name, arguments)

                with selected_guard(self.lowering_manifest), patch.object(
                        NativeCoreLowering, "invoke", observed), patch.object(
                        self.native, "run", wraps=self.native.run) as graph:
                    image, mapping = module_map.emit_module_workspace_machine_with_map(
                        source, native=self.native, target=TARGET, machine_plan=plan)
                    self.assertEqual(graph.call_count, 1)
                    self.assertIn("_Function.render", calls)
                    self.assertEqual(calls.count("_Function.operation"), mapping["node_count"])
                self.assertEqual(image.object_bytes, reference.object_bytes)
                self.assertEqual(image.text_bytes, reference.text_bytes)
                self.assertEqual(mapping["nodes"], reference_map["nodes"])
                self.assertEqual(mapping["calls"], reference_map["calls"])
                self.assertEqual(mapping["rel32_fixups"], reference_map["rel32_fixups"])


if __name__ == "__main__":
    unittest.main()
