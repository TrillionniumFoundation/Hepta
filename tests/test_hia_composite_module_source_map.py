"""Actual composite/module/object joins and independently checked refusal boundaries."""
from copy import deepcopy
from hashlib import sha256
import json
import platform
import shutil
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from hepta import hia_composite_module_source_map as joined
from hepta import hia_program_native as backend
from hepta.hia_composite_origin import CompositeOriginRejected, composite_origin_profile, verify_composite_with_origin
from hepta.hia_core_api import adapt_workspace_interfaces, describe_module_interface, link_module_workspace
from hepta.hia_module_source_map import emit_module_workspace_machine_with_map
from hepta.hia_program import HIAProgramRejected, verify_program
from hepta.hia_program_composite import _Elaborator
from hepta.hia_source_map import MachineSourceMapRejected
from tests.test_hia_composite_source_origins import alias_program, wire
from tests.test_hia_core_module_graph_native import project
from tests.test_hia_machine_plan import explicit_plan
from tests.test_hia_machine_source_map import independent_text
from tests import test_hia_module_origin as origin_tests
from tests.test_hia_module_origin import node_at
from tests.test_hia_partial_record import roundtrip_program, task_partial_program
from tests.test_hia_program import b, c, f, i, ret
from tests.test_hia_program_composite import enum_owner_program, stored_loan_program, task_program

TARGET = joined.TARGET


def closed_workspace(source):
    checked, _ = verify_composite_with_origin(source)
    primitive = checked.as_dict()
    core = {key: primitive[key] for key in ("schema", "module", "functions")}
    interface = describe_module_interface(
        core, exports=primitive["exports"], targets=[TARGET])
    return {"schema": "hepta.hia.module-workspace.v1", "target": TARGET,
            "entry": core["module"], "modules": [{"core": core, "interface": interface}]}


class CompositeModuleSelectionTests(unittest.TestCase):
    def test_discovery_keeps_new_mapping_opt_in_and_outside_existing_mcp(self):
        from hepta import hia_core_api
        profile = composite_origin_profile()["module_object_source_map"]
        self.assertEqual(profile["schema"], joined.SCHEMA)
        self.assertEqual(profile["targets"], [TARGET])
        for key, name in (("api", "emit_composite_module_workspace_machine_with_map"),
                          ("query_api", "locate_composite_module_object_instruction")):
            self.assertTrue(callable(getattr(hia_core_api, name)))
            self.assertEqual(profile[key], "hepta.hia_core_api." + name)
        for field in ("default_enabled", "MCP_available", "source_byte_spans",
                      "loaded_addresses", "mapping_grants_admission", "mapping_grants_execution"):
            self.assertIs(profile[field], False)
        self.assertTrue(profile["closed_composite_providers_only"])
        profile["targets"].append("unknown")
        self.assertEqual(composite_origin_profile()["module_object_source_map"]["targets"], [TARGET])

    def test_invalid_target_index_and_query_types_never_enter_graph(self):
        source = alias_program()
        workspace = closed_workspace(source)
        native = Mock()
        with patch.object(joined, "verify_composite_with_origin",
                          side_effect=AssertionError("invalid selection elaborated")):
            for target in (None, True, [], "aarch64-unknown-linux-gnu"):
                with self.subTest(target=target), self.assertRaises(CompositeOriginRejected):
                    joined.emit_composite_module_workspace_machine_with_map(
                        workspace, composite_sources={0: source}, native=native, target=target)
            for selection in ({}, [], {False: source}, {"0": source}, {-1: source}, {1: source}):
                with self.subTest(selection=selection), self.assertRaises(CompositeOriginRejected):
                    joined.emit_composite_module_workspace_machine_with_map(
                        workspace, composite_sources=selection, native=native, target=TARGET)
            for raw, index, path in ((bytearray(), 0, "/functions/0"), (b"", False, "/functions/0"),
                                     (b"", 1, "/functions/0"), (b"", 0, None)):
                with self.subTest(index=index), self.assertRaises(CompositeOriginRejected):
                    joined.locate_composite_module_object_instruction(
                        workspace, raw, index, path, composite_sources={0: source}, native=native, target=TARGET)
        native.run.assert_not_called()

    def test_primitive_input_and_forged_verified_input_do_not_claim_composite_origins(self):
        source = alias_program()
        workspace = closed_workspace(source)
        checked = verify_program(source)
        native = Mock()
        for fake in (checked.as_dict(), checked, {"schema": "hepta.hia.composite.unknown"}):
            with self.subTest(fake=type(fake).__name__), self.assertRaises(CompositeOriginRejected):
                joined.emit_composite_module_workspace_machine_with_map(
                    workspace, composite_sources={0: fake}, native=native, target=TARGET)
        native.run.assert_not_called()

    def test_different_primitive_projection_refuses_before_graph_or_emission(self):
        source = alias_program()
        workspace = closed_workspace(source)
        native = Mock()
        changed = deepcopy(workspace)
        changed["modules"][0]["core"]["functions"][0]["blocks"][0]["ops"][0]["attrs"]["value"] = 2
        with patch.object(backend, "emit_assembly_machine_with_map") as emit:
            with self.assertRaisesRegex(CompositeOriginRejected, "primitive projection differs"):
                joined.emit_composite_module_workspace_machine_with_map(
                    changed, composite_sources={0: source}, native=native, target=TARGET)
        native.run.assert_not_called()
        emit.assert_not_called()

    def test_open_composite_provider_does_not_gain_module_import_semantics(self):
        source = alias_program()
        workspace = closed_workspace(source)
        workspace["modules"][0]["interface"]["imports"] = [{
            "alias": "use", "namespace": "other", "symbol": "value",
            "params": [], "results": ["u8"], "effects": [], "return_loans": [None]}]
        native = Mock()
        with patch.object(joined, "verify_composite_with_origin") as elaborate:
            with self.assertRaisesRegex(CompositeOriginRejected, "closed provider"):
                joined.emit_composite_module_workspace_machine_with_map(
                    workspace, composite_sources={0: source}, native=native, target=TARGET)
        native.run.assert_not_called()
        elaborate.assert_not_called()

    def test_total_input_bound_is_checked_before_elaboration(self):
        source = alias_program()
        workspace = closed_workspace(source)
        native = Mock()
        with patch.object(joined, "MAX_BYTES", len(wire(source)) - 1), \
                patch.object(joined, "verify_composite_with_origin") as elaborate:
            with self.assertRaisesRegex(CompositeOriginRejected, "byte limit"):
                joined.emit_composite_module_workspace_machine_with_map(
                    workspace, composite_sources={0: source}, native=native, target=TARGET)
        elaborate.assert_not_called()
        native.run.assert_not_called()

    def test_unicode_crlf_refusal_keeps_actual_core_error_and_original_identity(self):
        workspace = closed_workspace(alias_program())
        raw = json.dumps(alias_program("雪"), ensure_ascii=False, indent=2).replace("\n", "\r\n").encode()
        with self.assertRaises(HIAProgramRejected) as ordinary:
            verify_composite_with_origin(raw)
        native = Mock()
        with self.assertRaises(HIAProgramRejected) as mapped:
            joined.emit_composite_module_workspace_machine_with_map(
                workspace, composite_sources={0: raw}, native=native, target=TARGET)
        self.assertEqual((mapped.exception.code, str(mapped.exception), mapped.exception.location),
                         (ordinary.exception.code, str(ordinary.exception), ordinary.exception.location))
        self.assertEqual(mapped.exception.source_sha256, sha256(raw).hexdigest())
        self.assertEqual(mapped.exception.source_bytes, len(raw))
        native.run.assert_not_called()

    def test_native_function_and_outer_selection_without_events_never_falls_back(self):
        source = alias_program()
        workspace = closed_workspace(source)
        native = Mock()
        session = SimpleNamespace(function=Mock(), close=Mock())
        selection = SimpleNamespace(session=lambda owner, legacy=False: session)
        with patch("hepta.hia_composite_functions_native.selected_composite_functions", return_value=selection), \
                patch.object(_Elaborator, "_reference_function",
                             side_effect=AssertionError("hosted fallback entered")):
            with self.assertRaisesRegex(CompositeOriginRejected, "native function owner"):
                joined.emit_composite_module_workspace_machine_with_map(
                    workspace, composite_sources={0: source}, native=native, target=TARGET)
        session.function.assert_not_called()
        session.close.assert_called_once_with()
        outer = SimpleNamespace(lower=Mock())
        with patch("hepta.hia_composite_outer_native.selected_composite_outer", return_value=outer), \
                patch.object(_Elaborator, "_reference_lower",
                             side_effect=AssertionError("hosted fallback entered")):
            with self.assertRaisesRegex(CompositeOriginRejected, "native outer owner"):
                joined.emit_composite_module_workspace_machine_with_map(
                    workspace, composite_sources={0: source}, native=native, target=TARGET)
        outer.lower.assert_not_called()
        native.run.assert_not_called()

    def test_missing_or_foreign_origin_is_rejected_before_native_graph(self):
        source = alias_program()
        workspace = closed_workspace(source)
        original = joined.verify_composite_with_origin
        changes = [
            lambda x: x["nodes"].pop(),
            lambda x: x["nodes"][0].update(primitive_node_sha256="0" * 64),
            lambda x: x["source_operations"].pop(),
            lambda x: x["source_operations"][-1]["primitive_paths"].clear(),
            lambda x: x["nodes"][0].update(source_paths=["/functions/99"]),
        ]
        for change in changes:
            def changed(value):
                checked, origin = original(value)
                change(origin)
                return checked, origin
            native = Mock()
            with patch.object(joined, "verify_composite_with_origin", side_effect=changed):
                with self.assertRaises(CompositeOriginRejected):
                    joined.emit_composite_module_workspace_machine_with_map(
                        workspace, composite_sources={0: source}, native=native, target=TARGET)
            native.run.assert_not_called()


_NATIVE = platform.system() == "Linux" and platform.machine() == "x86_64" and shutil.which("ld")


@unittest.skipUnless(_NATIVE, "actual composite module map requires Linux x86-64 and ld")
class NativeCompositeModuleMapTests(unittest.TestCase):
    setUpClass = classmethod(origin_tests.NativeStructuralOriginTests.setUpClass.__func__)
    tearDownClass = classmethod(origin_tests.NativeStructuralOriginTests.tearDownClass.__func__)

    def emit(self, workspace, sources, **options):
        return joined.emit_composite_module_workspace_machine_with_map(
            workspace, composite_sources=sources, native=self.native, target=TARGET, **options)

    def query(self, workspace, image, index, path, sources, **options):
        return joined.locate_composite_module_object_instruction(
            workspace, image.object_bytes, index, path, composite_sources=sources,
            native=self.native, target=TARGET, **options)

    def imported(self):
        source = alias_program()
        source["module"] = "lib"
        legacy = project(7)
        primitive, _ = verify_composite_with_origin(source)
        doc = primitive.as_dict()
        legacy["modules"][1]["core"] = {key: doc[key] for key in ("schema", "module", "functions")}
        legacy["modules"][1]["exports"] = ["main"]
        legacy["modules"][0]["imports"][0]["symbol"] = "main"
        legacy["modules"][0]["core"] = {
            "schema": doc["schema"], "module": "app",
            "functions": [f("main", [], ["u8"], [], [b("entry", [], [
                c("x", "u8", 7), i("call", ["x"], [("answer", "u8")], function="use")], ret("answer"))])]}
        legacy["modules"][0]["exports"] = ["main"]
        typed, _ = adapt_workspace_interfaces(legacy, native=self.native, target=TARGET)
        return source, typed

    def test_real_imported_graph_once_and_original_core_object_map_bytes_unchanged(self):
        source, workspace = self.imported()
        before = deepcopy((source, workspace))
        with patch.object(self.native, "run", wraps=self.native.run) as graph, \
                patch.object(backend, "emit_assembly_machine_with_map",
                             wraps=backend.emit_assembly_machine_with_map) as emit:
            image, mapping = self.emit(workspace, {1: source})
        self.assertEqual((graph.call_count, emit.call_count), (1, 1))
        plain, plain_map = emit_module_workspace_machine_with_map(
            workspace, native=self.native, target=TARGET)
        checked, receipt = link_module_workspace(workspace, native=self.native, target=TARGET, include_provenance=True)
        self.assertEqual((image.object_bytes, image.text_bytes, image.core_sha256),
                         (plain.object_bytes, plain.text_bytes, checked.sha256))
        self.assertEqual(image.object_bytes, backend.emit_program_machine(checked).object_bytes)
        self.assertEqual(mapping["module_object_map"], plain_map)
        self.assertEqual(mapping["module_object_map_sha256"], sha256(wire(plain_map)).hexdigest())
        self.assertEqual(mapping["module_object_map"]["calls"], receipt["structural_origin"]["calls"])
        self.assertEqual((source, workspace), before)
        self.assertTrue(mapping["selected_composite_inventory_complete"])
        self.assertFalse(mapping["mapping_grants_admission"])
        self.assertFalse(mapping["mapping_grants_execution"])
        self.assertIn("loaded addresses", mapping["unsupported"])

    def test_original_erased_offsets_reach_the_actual_linked_object_range(self):
        source, workspace = self.imported()
        image, mapping = self.emit(workspace, {1: source})
        path = "/functions/0/blocks/0/ops/3"
        location = self.query(workspace, image, 1, path, {1: source})
        row, = location["nodes"]
        self.assertEqual(row["primitive_path"], "/functions/0/blocks/0/ops/1")
        self.assertEqual(row["workspace_path"], "/modules/1/core/functions/0/blocks/0/ops/1")
        self.assertEqual(row["source_paths"], [path])
        self.assertNotEqual(row["linked_path"], row["primitive_path"])
        self.assertEqual(row["generated_assembly_span"]["path"], row["linked_path"])
        self.assertEqual(row["canonical_generated_assembly_span"]["path"], row["linked_path"])
        section, offset, size = independent_text(image)
        for node in mapping["nodes"]:
            for actual in node["locations"]:
                self.assertEqual(actual["section_index"], section)
                a, z = actual["object_file_offset_start"], actual["object_file_offset_end"]
                self.assertTrue(offset <= a < z <= offset + size)
                self.assertEqual(actual["bytes_sha256"], sha256(image.object_bytes[a:z]).hexdigest())
        self.assertFalse(mapping["source_byte_spans"])

    def test_one_to_many_enum_and_match_synthetic_origins_are_not_collapsed(self):
        source = enum_owner_program()
        workspace = closed_workspace(source)
        image, mapping = self.emit(workspace, {0: source})
        path = "/functions/0/blocks/1/ops/0"
        location = self.query(workspace, image, 0, path, {0: source})
        actual = next(row for row in mapping["source_operations"] if row["source_path"] == path)
        self.assertGreater(len(location["nodes"]), 1)
        self.assertEqual([row["workspace_path"] for row in location["nodes"]], actual["workspace_paths"])
        synthetic = [row for row in mapping["structural_nodes"] if row["synthetic"]]
        self.assertTrue(synthetic)
        for row in synthetic:
            self.assertEqual(row["reason"], "terminator_expansion")
            self.assertEqual(row["source_paths"], ["/functions/0/blocks/3/term"])

    def test_shared_helpers_retain_all_triggers_and_never_choose_a_primary_point(self):
        source = task_program()
        duplicate = deepcopy(source["functions"][-1])
        duplicate["name"] += "_again"
        source["functions"].append(duplicate)
        workspace = closed_workspace(source)
        _, mapping = self.emit(workspace, {0: source})
        helpers = [row for row in mapping["structural_nodes"] if row["reason"] == "task_helper"]
        self.assertTrue(helpers)
        for row in helpers:
            self.assertTrue(row["synthetic"])
            self.assertEqual(row["source_paths"], [])
            self.assertGreaterEqual(len(row["related_source_paths"]), 2)
        helper_operations = [row for row in mapping["nodes"] if row["reason"] == "task_helper"]
        self.assertTrue(any(row["status"] == "mapped" for row in helper_operations))
        image, _ = self.emit(workspace, {0: source})
        trigger = helper_operations[0]["related_source_paths"][0]
        location = self.query(workspace, image, 0, trigger, {0: source})
        self.assertTrue(location["related_nodes"])
        for row in location["related_nodes"]:
            self.assertEqual(row["source_paths"], [])
            self.assertGreaterEqual(len(row["related_source_paths"]), 2)

    def test_resource_corpus_keeps_complete_linked_core_and_default_object(self):
        for builder in (stored_loan_program, roundtrip_program, task_partial_program):
            with self.subTest(corpus=builder.__name__):
                source = builder()
                workspace = closed_workspace(source)
                image, mapping = self.emit(workspace, {0: source})
                checked, _ = link_module_workspace(workspace, native=self.native, target=TARGET)
                self.assertEqual(image.object_bytes, backend.emit_program_machine(checked).object_bytes)
                self.assertEqual(mapping["linked_core_sha256"], checked.sha256)
                self.assertEqual(mapping["node_count"], len(mapping["nodes"]))

    def test_module_order_and_explicit_machine_plan_keep_actual_occurrences(self):
        source, workspace = self.imported()
        for reverse in (False, True):
            value = deepcopy(workspace)
            if reverse:
                value["modules"].reverse()
            index = 0 if reverse else 1
            checked, _ = link_module_workspace(value, native=self.native, target=TARGET)
            plan = explicit_plan(checked, function_order=[fn["name"] for fn in checked.as_dict()["functions"]][::-1],
                                 function_alignment=64)
            image, mapping = self.emit(value, {index: source}, machine_plan=plan)
            self.assertEqual(image.object_bytes, backend.emit_program_machine(checked, machine_plan=plan).object_bytes)
            self.assertEqual(mapping["module_object_map"]["text_section"]["alignment"], 64)
            for row in mapping["nodes"]:
                self.assertTrue(row["workspace_path"].startswith(f"/modules/{index}/core/"))
                self.assertEqual(node_at(value, row["workspace_path"])["op"],
                                 node_at(checked.as_dict(), row["linked_path"])["op"])
            self.assertTrue(mapping["module_object_map"]["rel32_fixups"])

    def test_crlf_and_escaped_unicode_identity_does_not_become_a_json_token_span(self):
        source, workspace = self.imported()
        image, original = self.emit(workspace, {1: source})
        raw = json.dumps(source, indent=2).replace("\n", "\r\n").replace('"main"', '"m\\u0061in"').encode()
        workspace_raw = json.dumps(workspace, indent=4).replace("\n", "\r\n").encode()
        same, mapping = self.emit(workspace_raw, {1: raw})
        self.assertEqual(same.object_bytes, image.object_bytes)
        self.assertEqual(mapping["workspace_input_sha256"], sha256(workspace_raw).hexdigest())
        metadata, = mapping["composite_modules"]
        self.assertEqual(metadata["input_sha256"], sha256(raw).hexdigest())
        self.assertEqual(metadata["canonical_input_sha256"], original["composite_modules"][0]["canonical_input_sha256"])
        self.assertNotEqual(metadata["input_sha256"], original["composite_modules"][0]["input_sha256"])
        self.assertFalse(mapping["source_byte_spans"])
        self.assertEqual(mapping["normalization"]["source_name"], "<linked-module-core>")
        self.assertEqual(mapping["normalization"]["canonical_source_name"], "<canonical>")

    def test_query_rejects_other_object_source_module_and_unmapped_operations(self):
        source, workspace = self.imported()
        image, _ = self.emit(workspace, {1: source})
        for raw in (image.object_bytes + b"x", bytes([image.object_bytes[0] ^ 1]) + image.object_bytes[1:]):
            with self.assertRaisesRegex(CompositeOriginRejected, "object bytes differ"):
                joined.locate_composite_module_object_instruction(
                    workspace, raw, 1, "/functions/0/blocks/0/ops/3",
                    composite_sources={1: source}, native=self.native, target=TARGET)
        for path in ("/functions/0/blocks/0/ops/0", "/functions/99", "/functions/0/blocks/0/term"):
            with self.assertRaisesRegex(CompositeOriginRejected, "no emitted"):
                self.query(workspace, image, 1, path, {1: source})
        with patch.object(self.native, "run", wraps=self.native.run) as graph:
            with self.assertRaisesRegex(CompositeOriginRejected, "closed provider"):
                self.emit(workspace, {0: source})
            wrong_closed_module = deepcopy(workspace)
            wrong_closed_module["modules"][0] = deepcopy(workspace["modules"][1])
            wrong_closed_module["modules"][0]["core"]["module"] = "other"
            wrong_closed_module["modules"][0]["interface"]["namespace"] = "other"
            wrong_closed_module["entry"] = "other"
            with self.assertRaisesRegex(CompositeOriginRejected, "primitive projection differs"):
                self.emit(wrong_closed_module, {0: source})
        graph.assert_not_called()

    def test_missing_object_nodes_and_false_normalization_records_are_rejected(self):
        source, workspace = self.imported()
        original = backend.emit_assembly_machine_with_map
        changes = [
            lambda x: x["nodes"].pop(),
            lambda x: x["nodes"][0]["locations"][0].update(object_file_offset_start=0),
            lambda x: x.update(normalization_provenance_sha256="0" * 64),
            lambda x: x.update(canonical_source_sha256="0" * 64),
            lambda x: x["nodes"][0]["canonical"].update(byte_start=0),
        ]
        for change in changes:
            def altered(*args, **kwargs):
                image, observed = original(*args, **kwargs)
                change(observed)
                return image, observed
            with patch.object(backend, "emit_assembly_machine_with_map", side_effect=altered):
                with self.assertRaises((CompositeOriginRejected, MachineSourceMapRejected)):
                    self.emit(workspace, {1: source})

    def test_multiple_selected_modules_keep_distinct_origins_and_export_domains(self):
        first = alias_program(1)
        second = alias_program(2)
        second["module"] = "another"
        workspace = closed_workspace(first)
        other = closed_workspace(second)["modules"][0]
        other["interface"]["exports"] = []
        workspace["modules"].append(other)
        image, mapping = self.emit(workspace, {1: second, 0: first})
        checked, _ = link_module_workspace(workspace, native=self.native, target=TARGET)
        self.assertEqual(image.object_bytes, backend.emit_program_machine(checked).object_bytes)
        self.assertEqual([row["module_index"] for row in mapping["composite_modules"]], [0, 1])
        self.assertEqual(mapping["composite_modules"][1]["foreign_abi_exports"], ["main"])
        self.assertEqual(mapping["composite_modules"][1]["module_visibility_exports"], [])
        self.assertEqual({row["module_index"] for row in mapping["nodes"]}, {0, 1})
        for index, source in enumerate((first, second)):
            metadata = mapping["composite_modules"][index]
            self.assertEqual(metadata["input_sha256"], sha256(wire(source)).hexdigest())
            location = self.query(workspace, image, index, "/functions/0/blocks/0/ops/3",
                                  {0: first, 1: second})
            self.assertEqual(location["composite_input_sha256"], metadata["input_sha256"])
            self.assertTrue(all(row["module_index"] == index for row in location["nodes"]))

    def test_returned_metadata_and_caller_mutation_cannot_change_the_frozen_selection(self):
        source, workspace = self.imported()
        reference, _ = self.emit(workspace, {1: source})
        original = deepcopy(source)
        run = self.native.run
        def mutate_after_capture(packet):
            source["functions"][0]["blocks"][0]["ops"][2]["attrs"]["value"] = 9
            return run(packet)
        with patch.object(self.native, "run", side_effect=mutate_after_capture):
            image, mapping = self.emit(workspace, {1: source})
        self.assertEqual(image.object_bytes, reference.object_bytes)
        self.assertEqual(mapping["composite_modules"][0]["input_sha256"], sha256(wire(original)).hexdigest())
        mapping["nodes"].clear()
        mapping["module_object_map"]["nodes"].clear()
        fresh, fresh_map = self.emit(workspace, {1: original})
        self.assertEqual(fresh.object_bytes, reference.object_bytes)
        self.assertTrue(fresh_map["nodes"])
        self.assertTrue(fresh_map["module_object_map"]["nodes"])


if __name__ == "__main__":
    unittest.main()
