"""Explicit-context metadata controls; synthetic v4 fixtures are not native qualification."""
from contextlib import contextmanager, ExitStack
from copy import deepcopy
from dataclasses import replace
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

from hepta import hia_context_source_map as context_maps
from hepta import hia_complete_source_map as maps
from hepta import hia_core_api as api
from hepta import hia_macos_scalar_scope as mac
from hepta import hia_macos_scalar_execution as mac_execution
from hepta import hia_native_helpers as helpers
from hepta.hia_json_source_positions import ReferenceJsonPositions, SourcePositionsUnavailable
from hepta.hia_program import HIAProgramRejected, verify_program
from hepta.hia_module_interface import TARGET, WORKSPACE_SCHEMA, _interface
from tests.test_hia_complete_source_map import returned_loan_program
from tests.test_hia_core_json_source_map import simple_program
from tests.test_hia_core_json_position_intake import synthetic_live_intake
from tests.test_hia_module_source_map import wrapper, wire as workspace_wire
from tests.test_hia_program import resource_program
from tests.test_hia_typed_workspace_installed_pipeline import no_target_processes


def wire(value):
    return ("\r\n" + json.dumps(value, ensure_ascii=False, indent=2).replace("\n", "\r\n")
            + "\r\n").encode("utf-8")


def rows(mapping):
    return {row["id"]: row for row in mapping["nodes"]}


def relations(mapping, name):
    return [row for row in mapping["nodes"]
            if row["kind"] == "relation" and row["relation"] == name]


@contextmanager
def metadata_mac_selection():
    """Real context/descriptor checks, with only the host predicate replaced."""
    with tempfile.TemporaryDirectory(prefix="hia-mac-metadata-context-") as tmp:
        root = Path(tmp).resolve()
        clang = root / "compiler-fixture"
        clang.write_bytes(b"metadata compiler identity fixture; never executed\n")
        clang.chmod(0o600)
        sdk = root / "SDK"
        sdk.mkdir()
        with patch.object(mac_execution, "_host", return_value=None):
            with mac.macos_scalar_execution_scope(mac.MODE, clang=clang, sdk=sdk) as selected:
                yield selected


def synthetic_module_receipt(document):
    """Source-only projection fixture; no native graph invocation is claimed."""
    raw = workspace_wire(document)
    entry = next(module for module in document["modules"]
                 if module["core"]["module"] == document["entry"])
    core = {"schema": entry["core"]["schema"], "module": "linked_fixture",
            "functions": [deepcopy(fn) for module in document["modules"]
                          for fn in module["core"]["functions"]],
            "exports": [row["symbol"] for row in entry["interface"]["exports"]]}
    checked = verify_program(core)
    receipt = {
        "target": TARGET, "workspace_schema": WORKSPACE_SCHEMA,
        "workspace_input_sha256": sha256(raw).hexdigest(),
        "linked_core_sha256": checked.sha256,
        "interfaces": [_interface(module["interface"]) for module in document["modules"]],
        "imports": [],
        "graph": {
            "native_image_sha256": "1" * 64,
            "native_graph_input_sha256": "2" * 64,
            "native_graph_result_sha256": "3" * 64,
            "function_names": [{"module_index": mi, "source_name": fn["name"],
                                "linked_name": fn["name"]} for mi, module in enumerate(document["modules"])
                               for fn in module["core"]["functions"]],
        },
    }
    return checked, receipt, ReferenceJsonPositions(raw)


def loan_workspace():
    document = wrapper(simple_program(), namespace="app")
    document["modules"].extend(wrapper(returned_loan_program(), namespace="library",
                                      exports=["view", "main"])["modules"])
    return document


class ContextCompleteSourceMapTests(unittest.TestCase):
    def setUp(self):
        guard = no_target_processes()
        guard.__enter__()
        self.addCleanup(guard.__exit__, None, None, None)

    def assert_complete(self, checked, raw, mapping):
        self.assertTrue(mapping["complete"])
        self.assertTrue(mapping["whole_core_admission_checked"])
        self.assertEqual(mapping["source_sha256"], sha256(raw).hexdigest())
        self.assertEqual(mapping["core_sha256"], checked.sha256)
        for name in ("canonical_core_changed", "mapping_grants_admission",
                     "mapping_grants_execution", "machine_locations"):
            self.assertIs(mapping[name], False)
        index = rows(mapping)
        self.assertEqual(len(index), len(mapping["nodes"]))
        for row in mapping["nodes"]:
            if row["kind"] == "relation":
                self.assertIn(row["from"], index)
                self.assertIn(row["to"], index)
        return index

    def test_profile_is_detached_and_does_not_expand_default_selection(self):
        first = maps.complete_source_map_profile()["explicit_context_maps"]
        self.assertEqual(first, context_maps.context_source_map_profile())
        self.assertFalse(first["fallback_after_selection"])
        self.assertFalse(first["scope_reset"])
        self.assertFalse(first["macos_execution_context"]["compilation_or_execution_performed"])
        self.assertFalse(first["native_intake"]["additional_native_owner"])
        first["module_workspace"]["contract_locations"].clear()
        self.assertIn("return_loans", context_maps.context_source_map_profile()[
            "module_workspace"]["contract_locations"])

    def test_default_mac_guard_still_refuses_before_compiler_or_input_contact(self):
        selected = mac.MacOSScalarSelection(mac.MODE, Path("/missing-clang"), Path("/missing-sdk"),
            (1, "0" * 64, ()), os.getpid(), threading.get_ident())
        token = mac._SELECTED.set(selected)
        try:
            with (patch.object(mac_execution, "_capture", side_effect=AssertionError("compiler touched")),
                  patch("hepta.hia_core_api.verify_core", side_effect=AssertionError("input touched"))):
                self.assertFalse(maps.complete_source_map_available())
                with self.assertRaises(maps.CompleteSourceMapUnavailable):
                    api.verify_source_with_map(wire(simple_program()))
            self.assertIs(mac._SELECTED.get(), selected)
        finally:
            mac._SELECTED.reset(token)

    def test_explicit_mac_requires_current_selection_before_position_or_core_entry(self):
        with (patch("hepta.hia_json_source_positions.source_positions", side_effect=AssertionError("positions")),
              patch("hepta.hia_core_api.verify_core", side_effect=AssertionError("Core"))):
            with self.assertRaises(maps.CompleteSourceMapUnavailable):
                api.verify_macos_core_with_complete_map(wire(simple_program()))

    def test_explicit_mac_all_primitive_versions_preserve_canonical_core(self):
        for version in range(1, 10):
            raw = wire(simple_program(version))
            ordinary = verify_program(raw)
            with self.subTest(version=version), metadata_mac_selection() as selected:
                checked, mapping = api.verify_macos_core_with_complete_map(raw)
                self.assertIs(mac._SELECTED.get(), selected)
                self.assertEqual(checked.canonical_bytes, ordinary.canonical_bytes)
                self.assertEqual(checked.structured_bytes, ordinary.structured_bytes)
                self.assert_complete(checked, raw, mapping)
                self.assertEqual(mapping["metadata_owner"]["kind"], "macos-explicit-reference-metadata")

    def test_explicit_mac_escaped_utf8_tokens_and_crlf_spans_are_exact(self):
        document = simple_program()
        document["module"] = "mapped"
        raw = wire(document).replace(b'"entry"', b'"\\u0065ntry"')
        expected = ReferenceJsonPositions(raw)
        with metadata_mac_selection():
            checked, mapping = api.verify_macos_core_with_complete_map(raw, source_name="源.json")
        inventory = self.assert_complete(checked, raw, mapping)
        for row in inventory.values():
            if row["domain"] == "source" and row["kind"] != "json_key" and "span" in row:
                token = row.get("token_id", "")
                if token.startswith("source-token:"):
                    self.assertEqual(row["span"], {key: expected.span(token[len("source-token:"):])[key]
                        for key in ("byte_start", "byte_end", "line", "column", "end_line", "end_column")})
        self.assertEqual(mapping["source_name"], "源.json")

    def test_explicit_mac_borrow_and_returned_loan_relations_keep_original_ids(self):
        for document in (resource_program(), returned_loan_program()):
            raw = wire(document)
            with metadata_mac_selection():
                checked, mapping = api.verify_macos_core_with_complete_map(raw)
            index = self.assert_complete(checked, raw, mapping)
            self.assertTrue(relations(mapping, "definition_use"))
            self.assertTrue(any(row["kind"] == "resource_transition" for row in index.values())
                            or any(row["kind"] == "returned_loan_origin" for row in index.values()))
            for edge in relations(mapping, "loan_parent") + relations(mapping, "loan_end"):
                self.assertIn(edge["from"], index)
                self.assertIn(edge["to"], index)

    def test_explicit_mac_invalid_selection_fields_refuse_before_file_or_core(self):
        selected = mac.MacOSScalarSelection(mac.MODE, Path("/missing"), Path("/missing-sdk"),
            (1, "0" * 64, ()), os.getpid(), threading.get_ident())
        for broken in (replace(selected, mode="other"), replace(selected, pid=-1),
                       replace(selected, thread=-1), object()):
            token = mac._SELECTED.set(broken)
            try:
                with (self.subTest(selection=repr(broken)),
                      patch.object(mac_execution, "_capture", side_effect=AssertionError("file touched")),
                      patch("hepta.hia_core_api.verify_core", side_effect=AssertionError("Core touched"))):
                    with self.assertRaises(maps.CompleteSourceMapUnavailable):
                        api.verify_macos_core_with_complete_map(wire(simple_program()))
                self.assertIs(mac._SELECTED.get(), broken)
            finally:
                mac._SELECTED.reset(token)

    def test_explicit_mac_keeps_other_selected_owner_refusal_before_compiler(self):
        from hepta.hia_producer_scope_state import COMPILER_PRODUCER
        with metadata_mac_selection():
            token = COMPILER_PRODUCER.set(object())
            try:
                with patch.object(mac_execution, "_capture", side_effect=AssertionError("compiler")):
                    with self.assertRaises(maps.CompleteSourceMapUnavailable):
                        api.verify_macos_core_with_complete_map(wire(simple_program()))
            finally:
                COMPILER_PRODUCER.reset(token)

    def test_explicit_mac_detects_compiler_drift_before_admission(self):
        with metadata_mac_selection() as selected:
            selected.clang.write_bytes(b"changed compiler fixture")
            with patch("hepta.hia_core_api.verify_core", side_effect=AssertionError("Core")):
                with self.assertRaisesRegex(ValueError, "compiler changed"):
                    api.verify_macos_core_with_complete_map(wire(simple_program()))

    def test_explicit_mac_detects_compiler_drift_after_metadata(self):
        original = context_maps._primitive_map_from_positions
        with metadata_mac_selection() as selected:
            def change(*args, **kwargs):
                result = original(*args, **kwargs)
                selected.clang.write_bytes(b"changed after mapping")
                return result
            with patch.object(context_maps, "_primitive_map_from_positions", side_effect=change):
                with self.assertRaisesRegex(ValueError, "compiler changed"):
                    api.verify_macos_core_with_complete_map(wire(simple_program()))

    def test_explicit_mac_preserves_invalid_core_diagnostic(self):
        document = simple_program()
        document["functions"][0]["blocks"][0]["term"]["values"] = ["missing"]
        raw = wire(document)
        with self.assertRaises(HIAProgramRejected) as original:
            verify_program(raw)
        with metadata_mac_selection():
            with self.assertRaises(HIAProgramRejected) as actual:
                api.verify_macos_core_with_complete_map(raw)
        self.assertEqual((actual.exception.code, str(actual.exception)),
                         (original.exception.code, str(original.exception)))

    def test_explicit_mac_mutable_map_cannot_mutate_verified_core(self):
        raw = wire(returned_loan_program())
        with metadata_mac_selection():
            checked, mapping = api.verify_macos_core_with_complete_map(raw)
        canonical = checked.canonical_bytes
        mapping["nodes"].clear()
        mapping["metadata_owner"]["execution_selection"] = "changed"
        self.assertEqual(checked.canonical_bytes, canonical)
        self.assertEqual(checked.as_dict(), json.loads(canonical))
        with metadata_mac_selection():
            _, fresh = api.verify_macos_core_with_complete_map(raw)
        self.assertTrue(fresh["nodes"])

    def test_explicit_mac_rejects_mutable_wire_before_any_scope_work(self):
        with patch.object(mac_execution, "_capture", side_effect=AssertionError("file")):
            for raw in ({}, "{}", bytearray(b"{}")):
                with self.subTest(raw=type(raw).__name__), self.assertRaises(TypeError):
                    api.verify_macos_core_with_complete_map(raw)

    def test_live_v4_metadata_uses_same_checked_object_and_does_not_parse_raw(self):
        intake, checked, raw = synthetic_live_intake()
        positions = ReferenceJsonPositions(raw)
        with (patch.object(intake, "positions_for_raw", return_value=positions),
              patch("hepta.hia_program.verify_program", side_effect=AssertionError("admission replay")),
              patch("hepta.hia_json_source_positions.source_positions", side_effect=AssertionError("position owner")),
              patch.object(json, "loads", side_effect=AssertionError("raw parser"))):
            payload = context_maps._complete_mapping_bytes_for_live_intake(intake, checked, raw, "original.json")
        mapping = json.loads(payload)
        self.assert_complete(checked, raw, mapping)
        self.assertEqual(mapping["metadata_owner"]["native_intake_positions"],
                         intake._position_binding())
        self.assertEqual(intake.counts, {"json_decode_identity": 3,
            "json_canonical_identity": 1, "core_admission_identity": 1,
            "packet_identity": 0, "lowering_identity": 0, "container_identity": 0})

    def test_live_v4_public_entry_requires_actual_live_type(self):
        with patch.object(helpers, "current_core_json_intake", return_value=None), \
                patch("hepta.hia_json_source_positions.source_positions", side_effect=AssertionError("fallback")):
            with self.assertRaises(maps.CompleteSourceMapUnavailable):
                api.complete_map_for_live_core_intake(verify_program(simple_program()), wire(simple_program()))

    def test_live_v4_public_entry_returns_detached_metadata(self):
        intake, checked, raw = synthetic_live_intake()
        positions = ReferenceJsonPositions(raw)
        with (patch.object(helpers, "current_core_json_intake", return_value=intake),
              patch.object(intake, "positions_for_raw", return_value=positions)):
            mapping = api.complete_map_for_live_core_intake(checked, raw)
            mapping["nodes"].clear()
            fresh = api.complete_map_for_live_core_intake(checked, raw)
        self.assertTrue(fresh["nodes"])
        self.assertEqual(checked.canonical_bytes, intake.canonical)

    def test_live_v4_same_bytes_foreign_verified_object_refuses(self):
        intake, checked, raw = synthetic_live_intake()
        other = verify_program(raw)
        self.assertIsNot(other, checked)
        with patch.object(intake, "positions_for_raw", side_effect=AssertionError("arena")):
            with self.assertRaisesRegex(ValueError, "actual admitted program"):
                context_maps._complete_mapping_bytes_for_live_intake(intake, other, raw, "source")

    def test_live_v4_after_finish_or_abort_cannot_reopen_positions(self):
        for operation in ("finish", "abort"):
            intake, checked, raw = synthetic_live_intake()
            if operation == "finish":
                intake.finish(checked.canonical_bytes, primitive_document=True)
            else:
                intake.abort()
            with self.subTest(operation=operation), \
                    patch.object(intake, "positions_for_raw", side_effect=AssertionError("reopened")):
                with self.assertRaises(ValueError):
                    context_maps._complete_mapping_bytes_for_live_intake(intake, checked, raw, "source")

    def test_live_v4_active_phase_and_missing_stage_are_refused(self):
        for change in ("phase", "event"):
            intake, checked, raw = synthetic_live_intake()
            if change == "phase":
                intake.active_phase = "core_verify"
            else:
                intake.events.pop()
            with self.subTest(change=change), \
                    patch.object(intake, "positions_for_raw", side_effect=AssertionError("arena")):
                with self.assertRaises(ValueError):
                    context_maps._complete_mapping_bytes_for_live_intake(intake, checked, raw, "source")

    def test_live_v4_position_value_or_original_wire_mismatch_is_fatal(self):
        intake, checked, raw = synthetic_live_intake()
        foreign = wire(simple_program(8))
        with patch.object(intake, "positions_for_raw", return_value=ReferenceJsonPositions(foreign)):
            with self.assertRaises(ValueError):
                context_maps._complete_mapping_bytes_for_live_intake(intake, checked, raw, "source")

    def test_live_v4_finite_metadata_budget_is_not_admission_authority(self):
        intake, checked, raw = synthetic_live_intake()
        with (patch.object(intake, "positions_for_raw", return_value=ReferenceJsonPositions(raw)),
              patch("hepta.hia_complete_source_map.MAX_MAP_RECORDS", 1)):
            with self.assertRaises(maps.CompleteSourceMapUnavailable):
                context_maps._complete_mapping_bytes_for_live_intake(intake, checked, raw, "source")
        self.assertIs(intake._verified_program, checked)
        self.assertEqual(intake.canonical, checked.canonical_bytes)
        intake.finish(checked.canonical_bytes, primitive_document=True)

    def test_live_v4_input_release_does_not_import_metadata_consumers(self):
        import builtins
        intake, checked, raw = synthetic_live_intake()
        positions = ReferenceJsonPositions(raw)
        original_import = builtins.__import__

        def import_without_metadata(name, globals=None, locals=None, fromlist=(), level=0):
            if level == 1 and name in {
                    "hia_context_source_map", "hia_complete_source_map", "hia_core_api"}:
                raise AssertionError("admission-side input release imported metadata")
            return original_import(name, globals, locals, fromlist, level)

        with (patch.object(intake, "positions_for_raw", return_value=positions),
              patch.object(builtins, "__import__", side_effect=import_without_metadata),
              patch.object(context_maps, "_primitive_map_from_positions",
                           side_effect=AssertionError("metadata projection during input release"))):
            actual, receipt = intake._complete_mapping_inputs(checked, raw)
        self.assertIs(actual, positions)
        self.assertEqual(receipt, intake._position_binding())
        receipt["arena_sha256"] = "0" * 64
        receipt["decoder_identity"].clear()
        self.assertNotEqual(receipt, intake._position_binding())
        self.assertIs(intake._verified_program, checked)
        self.assertEqual(intake.counts, {"json_decode_identity": 3,
            "json_canonical_identity": 1, "core_admission_identity": 1,
            "packet_identity": 0, "lowering_identity": 0, "container_identity": 0})

    def test_live_v4_metadata_projection_rechecks_owner_before_publication(self):
        intake, checked, raw = synthetic_live_intake()
        original = context_maps._primitive_map_from_positions

        def close_during_projection(*args, **kwargs):
            result = original(*args, **kwargs)
            intake.closed = True
            return result

        with (patch.object(intake, "positions_for_raw", return_value=ReferenceJsonPositions(raw)),
              patch.object(context_maps, "_primitive_map_from_positions",
                           side_effect=close_during_projection)):
            with self.assertRaisesRegex(ValueError, "active composition"):
                context_maps._complete_mapping_bytes_for_live_intake(intake, checked, raw, "source")

    def test_module_complete_metadata_preserves_all_structural_ids(self):
        checked, receipt, positioned = synthetic_module_receipt(loan_workspace())
        mapping = context_maps._complete_mapping_for_module_link(
            checked, receipt, positioned, source_name="modules.json", target=TARGET)
        inventory = self.assert_complete(checked, positioned.wire, mapping)
        self.assertIn("source:/modules/0/core/functions/0", inventory)
        self.assertIn("source:/modules/0/core/functions/0/blocks/0", inventory)
        self.assertTrue(relations(mapping, "definition_use"))
        self.assertTrue(relations(mapping, "module_returned_loan_origin"))
        self.assertTrue(relations(mapping, "module_interface_return_loans"))
        self.assertTrue(relations(mapping, "module_target"))
        self.assertEqual(mapping["metadata_owner"]["additional_graph_or_object_owner"], False)

    def test_module_complete_metadata_refuses_foreign_receipt_inventory(self):
        checked, receipt, positioned = synthetic_module_receipt(wrapper(simple_program()))
        for field, value in (("module_index", True), ("source_name", "other"), ("linked_name", "other")):
            changed = deepcopy(receipt)
            changed["graph"]["function_names"][0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                context_maps._complete_mapping_for_module_link(
                    checked, changed, positioned, source_name="source", target=TARGET)

    def test_module_complete_metadata_refuses_interface_boolean_integer_alias(self):
        checked, receipt, positioned = synthetic_module_receipt(loan_workspace())
        changed = deepcopy(receipt)
        changed["interfaces"][1]["exports"][0]["return_loans"][0] = False
        with self.assertRaises(ValueError):
            context_maps._complete_mapping_for_module_link(
                checked, changed, positioned, source_name="source", target=TARGET)

    def test_module_complete_metadata_keeps_source_and_target_identity(self):
        checked, receipt, positioned = synthetic_module_receipt(wrapper(simple_program()))
        for key, value in (("workspace_input_sha256", "0" * 64), ("linked_core_sha256", "0" * 64),
                           ("target", "aarch64-apple-darwin")):
            changed = deepcopy(receipt)
            changed[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                context_maps._complete_mapping_for_module_link(
                    checked, changed, positioned, source_name="source", target=TARGET)

    def test_module_complete_public_entry_refuses_closed_intake_before_graph(self):
        with (patch.object(helpers, "core_json_arm64_composition_selected", return_value=True),
              patch("hepta.hia_module_source_map._link_adapted_workspace",
                    side_effect=AssertionError("graph replay")),
              patch("hepta.hia_module_source_map.source_positions",
                    side_effect=AssertionError("extra position owner"))):
            with self.assertRaises(SourcePositionsUnavailable):
                api.link_module_workspace_with_complete_map(
                    workspace_wire(wrapper(simple_program())), native=None, target=TARGET)

    def test_module_complete_public_entry_keeps_unavailable_selected_positions(self):
        with (patch.dict(os.environ, {"HEPTA_HIA_JSON_DECODE_MANIFEST": "/missing"}),
              patch("hepta.hia_module_source_map._link_adapted_workspace",
                    side_effect=AssertionError("graph replay")),
              patch("hepta.hia_json_source_positions.ReferenceJsonPositions",
                    side_effect=AssertionError("reference fallback"))):
            with self.assertRaises(SourcePositionsUnavailable):
                api.link_module_workspace_with_complete_map(
                    workspace_wire(wrapper(simple_program())), native=None, target=TARGET)

    def test_module_complete_map_mutation_cannot_change_core_or_receipt(self):
        checked, receipt, positioned = synthetic_module_receipt(loan_workspace())
        original = deepcopy(receipt)
        canonical = checked.canonical_bytes
        mapping = context_maps._complete_mapping_for_module_link(
            checked, receipt, positioned, source_name="source", target=TARGET)
        mapping["nodes"].clear()
        mapping["metadata_owner"].clear()
        self.assertEqual(receipt, original)
        self.assertEqual(checked.canonical_bytes, canonical)

    def test_module_complete_validation_rejects_foreign_whole_map_without_second_link(self):
        checked, receipt, positioned = synthetic_module_receipt(wrapper(simple_program()))
        mapping = context_maps._complete_mapping_for_module_link(
            checked, receipt, positioned, source_name="source", target=TARGET)
        with patch.object(api, "link_module_workspace_with_complete_map",
                          return_value=(checked, receipt, mapping)) as observed:
            detached = api.validate_module_complete_source_map(
                positioned.wire, deepcopy(mapping), native=object(), target=TARGET, source_name="source")
            self.assertEqual(observed.call_count, 1)
            self.assertIs(detached[0], checked)
            self.assertEqual(detached[1], receipt)
            self.assertEqual(detached[2], mapping)
        for field in ("source_sha256", "core_sha256"):
            changed = deepcopy(mapping)
            changed[field] = "0" * 64
            with patch.object(api, "link_module_workspace_with_complete_map",
                              return_value=(checked, receipt, mapping)) as observed:
                with self.subTest(field=field), self.assertRaises(ValueError):
                    api.validate_module_complete_source_map(
                        positioned.wire, changed, native=object(), target=TARGET, source_name="source")
                self.assertEqual(observed.call_count, 1)

    def test_module_resource_transitions_each_have_exact_original_instruction(self):
        for version in (8, 9):
            document = wrapper(simple_program(version), namespace="app")
            resources = resource_program()
            resources["schema"] = "hepta.hia.program.v" + str(version)
            document["modules"].extend(wrapper(resources, namespace="resources")["modules"])
            checked, receipt, positioned = synthetic_module_receipt(document)
            with self.subTest(version=version):
                mapping = context_maps._complete_mapping_for_module_link(
                    checked, receipt, positioned, source_name="resource-modules", target=TARGET)
                inventory = self.assert_complete(checked, positioned.wire, mapping)
                origins = relations(mapping, "module_link")
                transitions = [node for node in mapping["nodes"] if node["kind"] == "resource_transition"]
                self.assertTrue(transitions)
                for node in mapping["nodes"]:
                    if node["domain"] == "core":
                        self.assertTrue(any(edge["from"] == node["id"] for edge in origins), node["id"])
                for node in transitions:
                    origin = next(edge for edge in origins if edge["from"] == node["id"])
                    instruction_origin = next(edge for edge in origins
                                              if edge["from"] == node["instruction_id"])
                    self.assertEqual(origin["to"], instruction_origin["to"])
                    original = inventory[origin["to"]]
                    self.assertEqual(original["kind"], "instruction")
                    self.assertEqual(original["opcode"], inventory[node["instruction_id"]]["opcode"])
                    self.assertEqual(origin["transformation"], "resource_transition_at_original_instruction")
                    self.assertIn("token_id", original)

    def test_explicit_mac_profile_declares_metadata_cli_but_no_mcp_entry(self):
        profile = context_maps.context_source_map_profile()["macos_execution_context"]
        self.assertEqual(profile["sdk_entry"],
                         "hepta.hia_core_api.verify_macos_core_with_complete_map")
        self.assertEqual(profile["cli_entry"], "hia source-map --context macos-execution")
        self.assertEqual(profile["cli_required_options"], ["--macos-clang", "--macos-sdk"])
        self.assertIs(profile["compilation_or_execution_performed"], False)
        self.assertIsNone(profile["mcp_entry"])
        self.assertIs(profile["default_verify_source_with_map_accepts_selection"], False)


if __name__ == "__main__":
    unittest.main()
