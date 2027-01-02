"""Complete provenance follows actual syntax/admission without changing Core."""
from contextlib import redirect_stdout
from copy import deepcopy
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from hepta import cli
from hepta.hia_agent_assembly import assemble_program, assemble_program_with_map
from hepta.hia_complete_source_map import (
    SCHEMA, CompleteSourceMapUnavailable, complete_source_map_profile,
    complete_source_map_available,
)
from hepta.hia_core_api import verify_source_with_map, validate_complete_source_map
from hepta.hia_diagnostics import program_diagnostic
from hepta.hia_program import HIAProgramRejected, verify_program
from hepta.hia_schema import COMPOSITE_SCHEMAS
from tests.test_hia_agent_native_tools import AgentToolCase
from tests.test_hia_core_json_source_map import simple_program
from tests.test_hia_composite_source_origins import alias_program
from tests.test_hia_program import b, f, i, jump, m, ret, resource_program, joined_loan_program
from tests.test_hia_program_composite import (
    module, record, enum_owner_program, stored_loan_program, task_program,
)
from tests.test_hia_partial_record import roundtrip_program, task_partial_program
from tests.test_hia_source_map import (
    SOURCE, structural_refusal_sources, loan_refusal_sources, returned_loan_span_sources,
)
from tests.test_hia_typed_workspace_installed_pipeline import no_target_processes


def wire(document):
    return json.dumps(document, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def rows(mapping):
    return {row["id"]: row for row in mapping["nodes"]}


def relations(mapping, name):
    return [row for row in mapping["nodes"] if row["kind"] == "relation"
            and row["relation"] == name]


def components(mapping, source_path):
    return [row for row in relations(mapping, "elaborated_component")
            if row["from"] == "source:" + source_path]


def returned_loan_program():
    view = f("view", [("input", "readbuf")], ["readbuf"], [], [
        b("entry", [("input", "readbuf")], [], ret("input"))])
    view["return_loans"] = ["input"]
    call = f("main", [("root", "readbuf")], ["readbuf"], [], [
        b("entry", [("root", "readbuf")], [
            i("call", ["root"], [("result", "readbuf")], function="view")
        ], ret("result"))])
    call["return_loans"] = ["root"]
    value = m(view, call)
    value["schema"] = "hepta.hia.program.v9"
    return value


def composite_returned_loan_program():
    view = f("view", [("pair", "Views")], ["readbuf"], [], [
        b("entry", [("pair", "Views")], [
            i("record.unpack", ["pair"], [("first", "readbuf"), ("second", "readbuf")]),
        ], ret("first"))])
    view["return_loans"] = [{"param": "pair", "fields": ["first"]}]
    value = module([record("Views", [("first", "readbuf"), ("second", "readbuf")])], view)
    value["schema"] = "hepta.hia.composite.v4"
    return value


class CompleteSourceMapTests(unittest.TestCase):
    def setUp(self):
        guard = no_target_processes()
        guard.__enter__()
        self.addCleanup(guard.__exit__, None, None, None)

    def checked_map(self, document):
        raw = wire(document)
        checked, mapping = verify_source_with_map(raw)
        self.assertEqual(checked.canonical_bytes, verify_program(raw).canonical_bytes)
        self.assertEqual(checked.structured_bytes, verify_program(raw).structured_bytes)
        self.assertEqual(mapping["schema"], SCHEMA)
        self.assertTrue(mapping["complete"])
        self.assertTrue(mapping["whole_core_admission_checked"])
        self.assertFalse(mapping["canonical_core_changed"])
        self.assertFalse(mapping["mapping_grants_admission"])
        self.assertFalse(mapping["mapping_grants_execution"])
        self.assertFalse(mapping["machine_locations"])
        self.assertEqual(mapping["source_sha256"], sha256(raw).hexdigest())
        self.assertEqual(mapping["core_sha256"], checked.sha256)
        return checked, mapping

    def assert_declaration_refusal(self, document, path, related=()):
        text = json.dumps(document, ensure_ascii=False, indent=2)
        text = text.replace('"functions"', r'"\u0066unctions"')
        text = text.replace('"return_loans"', r'"\u0072eturn_loans"')
        raw = ("\r\n" + text.replace("\n", "\r\n") + "\r\n").encode("utf-8")
        with self.assertRaises(HIAProgramRejected) as ordinary:
            verify_program(raw)
        with self.assertRaises(HIAProgramRejected) as mapped:
            verify_source_with_map(raw, source_name="declaration-é.json")
        self.assertEqual((type(mapped.exception), mapped.exception.code, str(mapped.exception)),
                         (type(ordinary.exception), ordinary.exception.code, str(ordinary.exception)))
        self.assertEqual(mapped.exception.related_values, ordinary.exception.related_values)
        context = dict(mapped.exception.location)
        origin = context.pop("composite_origin")
        self.assertEqual(context, {} if ordinary.exception.location is None else ordinary.exception.location)
        self.assertEqual(origin["source_paths"], [path])
        self.assertEqual(origin["related_source_paths"], list(related))
        self.assertEqual(origin["kind"], "declaration")
        self.assertEqual(origin["stage"], "elaboration")
        self.assertFalse(origin["synthetic"])
        diagnostic = program_diagnostic(mapped.exception)
        self.assertEqual(diagnostic["source_name"], "declaration-é.json")
        self.assertEqual(diagnostic["source_sha256"], sha256(raw).hexdigest())
        self.assertEqual(diagnostic["source_bytes"], len(raw))
        mapping = diagnostic["source_mapping"]
        self.assertEqual((mapping["status"], mapping["location_status"]), ("partial", "located"))
        self.assertFalse(mapping["complete"])
        self.assertFalse(mapping["whole_core_admission_checked"])
        self.assertFalse(mapping["mapping_grants_admission"])
        self.assertEqual([row["path"] for row in diagnostic["related"]], list(related))
        spans = [(path, diagnostic["span"])] + [
            (row["path"], row["span"]) for row in diagnostic["related"]]
        for pointer, span in spans:
            value = document
            for part in pointer.split("/")[1:]:
                part = part.replace("~1", "/").replace("~0", "~")
                value = value[int(part)] if type(value) is list else value[part]
            self.assertEqual(json.loads(raw[span["byte_start"]:span["byte_end"]]), value)
            for byte_key, line_key, column_key in (
                    ("byte_start", "line", "column"), ("byte_end", "end_line", "end_column")):
                prefix = raw[:span[byte_key]].decode("utf-8")
                self.assertEqual(span[line_key], prefix.count("\n") + 1)
                self.assertEqual(span[column_key], len(prefix.rsplit("\n", 1)[-1]) + 1)
        return diagnostic

    def test_early_composite_signatures_locate_original_fields_without_changing_valid_core(self):
        for schema in sorted(COMPOSITE_SCHEMAS):
            value = alias_program()
            value["schema"] = schema
            original = deepcopy(value)
            with self.subTest(schema=schema, case="valid"):
                self.checked_map(value)
                self.assertEqual(value, original)
            for field, invalid in (
                    ("name", False), ("params", False), ("params", [{"name": "x", "type": "不存在"}]),
                    ("returns", False), ("returns", ["不存在"]), ("effects", False),
                    ("effects", ["not_an_effect"])):
                bad = deepcopy(value)
                bad["functions"][0][field] = invalid
                with self.subTest(schema=schema, field=field, value=invalid):
                    self.assert_declaration_refusal(bad, "/functions/0/" + field)

    def test_early_returned_loan_refusals_bind_actual_annotations_and_related_declarations(self):
        value = composite_returned_loan_program()
        self.checked_map(value)
        result = "/functions/0/returns/0"
        formal = "/functions/0/params/0"
        cases = [
            ("arity-type", False, "return_loans", ("/functions/0/returns",)),
            ("arity-count", [], "return_loans", ("/functions/0/returns",)),
            ("annotation-type", [False], "return_loans/0", (result,)),
            ("missing-param", [{"fields": ["first"]}], "return_loans/0", (result,)),
            ("param-type", [{"param": False, "fields": ["first"]}],
             "return_loans/0/param", (result, "/functions/0/params")),
            ("unknown-param", [{"param": "absent", "fields": ["first"]}],
             "return_loans/0/param", (result, "/functions/0/params")),
            ("path-type", [{"param": "pair", "fields": False}],
             "return_loans/0/fields", (result, formal)),
            ("field-type", [{"param": "pair", "fields": [False]}],
             "return_loans/0/fields/0", (result, formal)),
            ("unknown-field", [{"param": "pair", "fields": ["absent"]}],
             "return_loans/0/fields/0", (result, formal)),
        ]
        for label, loans, suffix, related in cases:
            bad = deepcopy(value)
            bad["functions"][0]["return_loans"] = loans
            with self.subTest(case=label):
                self.assert_declaration_refusal(bad, "/functions/0/" + suffix, related)
        bad = deepcopy(value)
        bad["functions"][0]["returns"] = ["mutbuf"]
        with self.subTest(case="insufficient-permission"):
            self.assert_declaration_refusal(bad, "/functions/0/return_loans/0", (result, formal))
        bad = deepcopy(value)
        del bad["functions"][0]["return_loans"]
        with self.subTest(case="missing-origin-has-no-token"):
            self.assert_declaration_refusal(bad, "/functions/0", (result,))
        bad = alias_program()
        bad["schema"] = "hepta.hia.composite.v4"
        bad["functions"][0]["return_loans"] = [False]
        with self.subTest(case="nonloan-annotation"):
            self.assert_declaration_refusal(bad, "/functions/0/return_loans/0", (result,))

    def test_signature_capture_does_not_locate_later_unobserved_task_protocol_checks(self):
        bad = alias_program()
        bad["functions"][0]["effects"] = False
        self.assert_declaration_refusal(bad, "/functions/0/effects")
        task = task_program()
        task["types"][2]["cancel"] = "not_found"
        raw = wire(task)
        with self.assertRaises(HIAProgramRejected) as ordinary:
            verify_program(raw)
        with self.assertRaises(HIAProgramRejected) as mapped:
            verify_source_with_map(raw)
        self.assertEqual((mapped.exception.code, str(mapped.exception)),
                         (ordinary.exception.code, str(ordinary.exception)))
        self.assertEqual(mapped.exception.location, ordinary.exception.location)
        diagnostic = program_diagnostic(mapped.exception)
        self.assertEqual(diagnostic["source_mapping"]["status"], "partial")
        self.assertEqual(diagnostic["source_mapping"]["location_status"], "unlocated")
        self.assertFalse(diagnostic["source_mapping"]["complete"])
        self.assertIsNone(diagnostic["span"])
        self.assertEqual(diagnostic["related"], [])
        self.checked_map(alias_program())
        self.checked_map(composite_returned_loan_program())

    def test_all_primitive_versions_keep_exact_core_and_complete_identities(self):
        for version in range(1, 10):
            with self.subTest(version=version):
                checked, mapping = self.checked_map(simple_program(version))
                inventory = rows(mapping)
                for domain in ("source", "core"):
                    for path in ("/functions/0", "/functions/0/blocks/0",
                                 "/functions/0/params/0", "/functions/0/blocks/0/params/0",
                                 "/functions/0/blocks/0/term/values/0"):
                        self.assertIn(domain + ":" + path, inventory)
                use = next(row for row in relations(mapping, "definition_use")
                           if row["from"] == "core:/functions/0/blocks/0/term/values/0")
                self.assertEqual(use["to"], "core:/functions/0/blocks/0/params/0")
                self.assertEqual(json.loads(checked.canonical_bytes), simple_program(version))

    def test_same_spelling_in_distinct_functions_and_edges_never_cross_binds(self):
        functions = [f(name, [("x", "u8")], ["u8"], [], [
            b("entry", [("x", "u8")], [], jump("tail", "x")),
            b("tail", [("y", "u8")], [], ret("y")),
        ]) for name in ("left", "right")]
        _, mapping = self.checked_map(m(*functions))
        for edge in relations(mapping, "definition_use"):
            self.assertEqual(edge["from"].split("/blocks/")[0],
                             edge["to"].split("/blocks/")[0])
        for domain in ("source", "core"):
            for fi in range(2):
                fp = domain + f":/functions/{fi}"
                self.assertTrue(any(edge["from"] == fp + "/blocks/0/term/args/0"
                                    and edge["to"] == fp + "/blocks/1/params/0"
                                    for edge in relations(mapping, "edge_argument")))

    def test_original_json_escaped_keys_and_crlf_have_exact_byte_spans(self):
        text = json.dumps(simple_program(), indent=2).replace('"module"', r'"\u006dodule"')
        raw = ("\r\n" + text.replace("\n", "\r\n") + "\r\n").encode("utf-8")
        _, mapping = verify_source_with_map(raw, source_name="original.json")
        index = rows(mapping)
        key = index["source-key:/module"]["span"]
        self.assertEqual(raw[key["byte_start"]:key["byte_end"]], br'"\u006dodule"')
        self.assertEqual(key["byte_start"], raw.index(br'"\u006dodule"'))
        value = index["source-token:/functions/0/blocks/0/params/0/name"]["span"]
        self.assertEqual(json.loads(raw[value["byte_start"]:value["byte_end"]]), "x")
        self.assertEqual(value["line"], raw[:value["byte_start"]].count(b"\n") + 1)
        self.assertEqual(mapping["source_bytes"], len(raw))

    def test_nested_borrows_end_and_drop_keep_related_definition_positions(self):
        _, mapping = self.checked_map(stored_loan_program())
        index = rows(mapping)
        parents = relations(mapping, "loan_parent")
        self.assertGreaterEqual(len(parents), 2)
        for edge in parents:
            self.assertEqual(index[edge["from"]]["kind"], "value_definition")
            self.assertEqual(index[edge["to"]]["kind"], "value_definition")
            self.assertEqual(index[edge["use_id"]]["kind"], "value_use")
        self.assertTrue(any(index[edge["to"]]["declared_type"] == "mutbuf" for edge in parents))
        self.assertTrue(relations(mapping, "loan_end"))
        drops = [row for row in mapping["nodes"] if row["kind"] == "resource_transition"
                 and row["transition"] == "drop_owner"]
        self.assertTrue(drops)
        for drop in drops:
            self.assertTrue(drop["operand_definition_ids"])
            self.assertTrue(all(index[value]["kind"] == "value_definition"
                                for value in drop["operand_definition_ids"]))
        for edge in relations(mapping, "definition_use"):
            if edge["from"].startswith("source:"):
                definition = index[edge["to"]]
                self.assertIn("span", definition)
                self.assertLess(definition["span"]["byte_start"], definition["span"]["byte_end"])

    def test_cfg_loan_transport_uses_exact_target_parameter_ids(self):
        _, mapping = self.checked_map(joined_loan_program())
        edges = relations(mapping, "edge_argument")
        for domain in ("source", "core"):
            self.assertEqual(sum(edge["from"].startswith(domain + ":") for edge in edges), 6)
            for arm in ("then", "else"):
                self.assertTrue(any(
                    edge["from"] == domain + ":/functions/0/blocks/0/term/" + arm + "/args/2"
                    and edge["to"] == domain + ":/functions/0/blocks/1/params/2"
                    for edge in edges))

    def test_returned_loan_contract_and_call_alias_name_the_original_formal(self):
        _, mapping = self.checked_map(returned_loan_program())
        edge, = relations(mapping, "call_returned_loan")
        self.assertEqual(edge["from"], "core:/functions/1/blocks/0/ops/0/out/0")
        self.assertEqual(edge["to"], "core:/functions/1/blocks/0/params/0")
        self.assertEqual(edge["contract_id"], "core:/functions/0/return_loans/0")
        self.assertTrue(any(row["from"] == "source:/functions/0/return_loans/0"
                            and row["to"] == "source:/functions/0/params/0"
                            for row in relations(mapping, "returned_loan_origin")))

    def test_all_composite_versions_keep_actual_zero_operation_alias_bindings(self):
        for schema in sorted(COMPOSITE_SCHEMAS):
            with self.subTest(schema=schema):
                value = alias_program()
                value["schema"] = schema
                _, mapping = self.checked_map(value)
                prefix = "/functions/0/blocks/0"
                target = "core:" + prefix + "/params/0"
                for suffix in ("/ops/0/out/0", "/ops/1/out/0"):
                    edge, = components(mapping, prefix + suffix)
                    self.assertEqual(edge["to"], target)
                    self.assertEqual(edge["component_type"], "u8")
                expansions = [row for row in mapping["nodes"] if row["kind"] == "operation_expansion"]
                self.assertEqual([row["status"] for row in expansions],
                                 ["no_primitive_operations", "no_primitive_operations", "expanded", "expanded"])

    def test_observed_flat_components_do_not_decode_generated_names(self):
        from hepta.hia_program_composite import _Elaborator
        value = module([record("Pair", [("left", "u8"), ("right", "u8")])],
            f("sum_pair", [("pair", "Pair")], ["u8"], [], [
                b("entry", [("pair", "Pair")], [
                    i("record.unpack", ["pair"], [("left", "u8"), ("right", "u8")]),
                    i("int.add.wrap", ["left", "right"], [("answer", "u8")]),
                ], ret("answer"))]))
        fresh = _Elaborator.fresh

        def renamed(owner):
            return "observed_component_" + fresh(owner)

        with patch.object(_Elaborator, "fresh", renamed):
            _, mapping = self.checked_map(value)
        index = rows(mapping)
        edges = components(mapping, "/functions/0/blocks/0/params/0")
        self.assertEqual(len(edges), 2)
        self.assertEqual([edge["component_index"] for edge in edges], [0, 1])
        self.assertTrue(all(index[edge["to"]]["name"].startswith("observed_component_") for edge in edges))

    def test_enum_match_synthetic_blocks_keep_trigger_and_payload_relations(self):
        _, mapping = self.checked_map(enum_owner_program())
        index = rows(mapping)
        synthetic = [row for row in relations(mapping, "expansion_origin")
                     if row["synthetic"] and row["reason"] == "terminator_expansion"]
        self.assertTrue(synthetic)
        for edge in synthetic:
            self.assertEqual(index[edge["to"]]["kind"], "terminator")
            self.assertIn("span", index[edge["to"]])
        self.assertTrue(relations(mapping, "match_payload"))

    def test_task_helpers_keep_all_actual_triggers_without_choosing_one_span(self):
        value = task_program()
        duplicate = deepcopy(value["functions"][-1])
        duplicate["name"] += "_again"
        value["functions"].append(duplicate)
        _, mapping = self.checked_map(value)
        index = rows(mapping)
        helpers = [row for row in mapping["nodes"] if row["domain"] == "core" and row["kind"] == "function"]
        found = 0
        for helper in helpers:
            edges = [edge for edge in relations(mapping, "expansion_origin")
                     if edge["from"] == helper["id"] and edge["reason"] == "task_helper"]
            if not edges:
                continue
            found += 1
            self.assertGreaterEqual(len(edges), 2)
            self.assertTrue(all(edge["origin_role"] == "trigger" and edge["synthetic"] for edge in edges))
            self.assertTrue(all(index[edge["to"]]["kind"] == "instruction" for edge in edges))
            self.assertNotIn("span", helper)
        self.assertGreater(found, 0)

    def test_partial_record_and_task_state_maps_preserve_every_original_result(self):
        for builder in (roundtrip_program, task_partial_program):
            with self.subTest(builder=builder.__name__):
                _, mapping = self.checked_map(builder())
                self.assertTrue(relations(mapping, "elaborated_component"))
                self.assertTrue(all(row["complete"] for row in mapping["nodes"]
                                    if row["kind"] in {"operation_expansion", "elaborated_value"}))

    def test_composite_returned_loan_field_contract_is_linked_to_actual_core(self):
        _, mapping = self.checked_map(composite_returned_loan_program())
        edge, = relations(mapping, "expanded_loan_contract")
        self.assertEqual(edge["from"], "core:/functions/0/return_loans/0")
        self.assertEqual(edge["to"], "source:/functions/0/return_loans/0")
        origin = next(row for row in relations(mapping, "returned_loan_origin")
                      if row["from"] == edge["to"])
        self.assertEqual(origin["field_path"], ["first"])
        self.assertIn("source-token:/functions/0/return_loans/0/fields/0", rows(mapping))

    def test_invalid_composite_keeps_original_refusal_and_only_partial_coordinates(self):
        value = alias_program(256)
        with self.assertRaises(HIAProgramRejected) as ordinary:
            verify_program(wire(value))
        with self.assertRaises(HIAProgramRejected) as mapped:
            verify_source_with_map(wire(value), source_name="bad.json")
        self.assertEqual((mapped.exception.code, str(mapped.exception)),
                         (ordinary.exception.code, str(ordinary.exception)))
        context = dict(mapped.exception.location)
        context.pop("composite_origin")
        self.assertEqual(context, ordinary.exception.location)
        diagnostic = program_diagnostic(mapped.exception)
        self.assertEqual(diagnostic["source_mapping"]["status"], "partial")
        self.assertFalse(diagnostic["source_mapping"]["complete"])
        self.assertFalse(diagnostic["source_mapping"]["whole_core_admission_checked"])
        self.assertIsNotNone(diagnostic["span"])
        self.assertEqual(diagnostic["source_name"], "bad.json")

    def test_map_mutation_cannot_modify_core_and_forged_graph_is_rebuilt(self):
        raw = wire(returned_loan_program())
        checked, mapping = verify_source_with_map(raw)
        canonical = bytes(checked.canonical_bytes)
        original = deepcopy(mapping)
        mapping["nodes"][0]["id"] = "forged"
        mapping["mapping_grants_execution"] = True
        self.assertEqual(checked.canonical_bytes, canonical)
        self.assertEqual(checked.as_dict(), json.loads(canonical))
        with self.assertRaises(CompleteSourceMapUnavailable):
            validate_complete_source_map(raw, mapping)
        replayed, actual = validate_complete_source_map(raw, original)
        self.assertEqual(replayed.canonical_bytes, canonical)
        self.assertEqual(actual, original)
        self.assertIsNot(actual, original)
        actual["nodes"].clear()
        self.assertTrue(original["nodes"])

    def test_changed_original_bytes_or_name_cannot_reuse_an_old_map(self):
        raw = wire(simple_program())
        _, mapping = verify_source_with_map(raw, source_name="a.json")
        for altered, name in ((b"\n" + raw, "a.json"), (raw, "b.json")):
            with self.subTest(name=name, raw=altered[:1]):
                with self.assertRaises(CompleteSourceMapUnavailable):
                    validate_complete_source_map(altered, mapping, source_name=name)

    def test_metadata_budget_refuses_without_returning_a_truncated_map(self):
        raw = wire(simple_program())
        canonical = verify_program(raw).canonical_bytes
        for name, limit in (("MAX_MAP_RECORDS", 2), ("MAX_MAP_BYTES", 128)):
            with self.subTest(limit=name), patch("hepta.hia_complete_source_map." + name, limit):
                with self.assertRaises(CompleteSourceMapUnavailable):
                    verify_source_with_map(raw)
        self.assertEqual(verify_program(raw).canonical_bytes, canonical)

    def test_mutable_input_and_nonfinite_or_duplicate_json_are_never_admitted_by_mapping(self):
        with self.assertRaises(TypeError):
            verify_source_with_map(bytearray(wire(simple_program())))
        raw = wire(simple_program())
        duplicate = raw.replace(b'"module":', b'"module":"first","module":', 1)
        for bad in (duplicate, raw.replace(b'"functions":[', b'"functions":NaN,"ignored":[', 1)):
            with self.subTest(source=bad[:30]):
                with self.assertRaises(HIAProgramRejected) as original:
                    verify_program(bad)
                with self.assertRaises(HIAProgramRejected) as mapped:
                    verify_source_with_map(bad)
                self.assertEqual((mapped.exception.code, str(mapped.exception)),
                                 (original.exception.code, str(original.exception)))


class CompleteSourceMapAssemblyTests(unittest.TestCase):
    def setUp(self):
        guard = no_target_processes()
        guard.__enter__()
        self.addCleanup(guard.__exit__, None, None, None)

    def test_v1_and_v2_preserve_original_canonical_core_and_old_map_protocol(self):
        from hepta.hia_agent_assembly import render_assembly
        sources = (("hia-asm.v2", SOURCE.encode("utf-8")),
                   ("hia-asm.v1", render_assembly(assemble_program(SOURCE)).encode("utf-8")))
        for source_format, raw in sources:
            with self.subTest(format=source_format):
                baseline, old_map = assemble_program_with_map(raw, source_name="same.hia")
                checked, complete = verify_source_with_map(raw, source_format=source_format,
                                                          source_name="same.hia")
                replayed, old_replay = assemble_program_with_map(raw, source_name="same.hia")
                self.assertEqual(checked.canonical_bytes, baseline.canonical_bytes)
                self.assertEqual(replayed.canonical_bytes, baseline.canonical_bytes)
                self.assertEqual(old_replay, old_map)
                self.assertEqual(old_map["schema"], "hepta.hia.assembly-source-map.v1")
                self.assertEqual(complete["schema"], SCHEMA)

    def test_entry_star_links_each_expanded_value_to_its_original_formal(self):
        raw = SOURCE.replace("\n", "\r\n").encode("utf-8")
        _, mapping = verify_source_with_map(raw, source_format="hia-asm.v2")
        index = rows(mapping)
        identifier = "source:/functions/0/blocks/0/params/0"
        expanded = index[identifier]
        self.assertEqual(expanded["coordinate_kind"], "expansion_trigger")
        self.assertEqual(raw[expanded["span"]["byte_start"]:expanded["span"]["byte_end"]], b"*")
        edge = next(row for row in relations(mapping, "surface_expansion") if row["from"] == identifier)
        self.assertEqual(edge["to"], "source:/functions/0/params/0")
        formal = index["source-token:/functions/0/params/0/name"]
        self.assertEqual(raw[formal["span"]["byte_start"]:formal["span"]["byte_end"]], b"x")
        self.assertNotIn("source-token:/functions/0/blocks/0/params/0/name", index)
        self.assertTrue(any(row["from"] == "core:/functions/0/blocks/0/params/0"
                            and row["to"] == identifier
                            for row in relations(mapping, "expansion_origin")))

    def test_unicode_codepoint_columns_crlf_and_escaped_returned_loan_tokens(self):
        for case in returned_loan_span_sources():
            version, revision, variant, ending = case["label"]
            with self.subTest(case=case["label"]):
                raw = case["source"]
                checked, mapping = verify_source_with_map(raw, source_format=f"hia-asm.v{version}")
                self.assertEqual(checked.canonical_bytes, assemble_program(raw).canonical_bytes)
                index = rows(mapping)
                name = index["source-token:/functions/0/name"]["span"]
                self.assertEqual(raw[name["byte_start"]:name["byte_end"]], b"identity")
                line_start = raw.rfind(b"\n", 0, name["byte_start"]) + 1
                self.assertEqual(name["column"],
                                 len(raw[line_start:name["byte_start"]].decode("utf-8")) + 1)
                self.assertEqual(name["column"], 5)
                for ri, expected in enumerate(case["tokens"]):
                    span = index[f"source-token:/functions/0/return_loans/{ri}"]["span"]
                    self.assertEqual(raw[span["byte_start"]:span["byte_end"]], expected)
                self.assertEqual(mapping["source_sha256"], sha256(raw).hexdigest())

    def test_typed_const_and_call_keep_actual_literal_callee_and_generated_fields(self):
        raw = (
            "hia-asm.v2 hepta.hia.program.v9 compact\n"
            "fn identity(x:u8) -> (u8) effects() entry(start)\n"
            "block start(*)\nret(x)\nend\n"
            "fn main() -> (u8) effects() entry(start)\n"
            "block start()\nvalue:u8 = const 7\n"
            "answer:u8 = call identity(value)\nret(answer)\nend\n"
        ).encode()
        checked, mapping = verify_source_with_map(raw, source_format="hia-asm.v2")
        self.assertEqual(checked.canonical_bytes, assemble_program(raw).canonical_bytes)
        index = rows(mapping)
        prefix = "source-token:/functions/1/blocks/0/ops/"
        for path, expected in ((prefix + "0/attrs/value", b"7"),
                               (prefix + "1/attrs/function", b"identity")):
            span = index[path]["span"]
            self.assertEqual(raw[span["byte_start"]:span["byte_end"]], expected)
        expansions = [row for row in mapping["nodes"] if row["kind"] == "surface_expansion"]
        self.assertEqual({row["rule"] for row in expansions}, {"typed_const", "typed_call"})
        self.assertTrue(all(row["generated_fields"] == ["attrs"] for row in expansions))
        self.assertNotIn("source-key:/functions/1/blocks/0/ops/0/attrs/value", index)

    def test_explicit_empty_and_escaped_json_attributes_are_not_lost(self):
        source = (
            "hia-asm.v1 hepta.hia.program.v9 attributes\n"
            "fn identity(x:u8) -> (u8) effects() entry(start)\n"
            "block start(x:u8)\nret(x)\nend\n"
            "fn main(x:u8) -> (u8) effects() entry(start)\n"
            "block start(x:u8)\nzero:u8 = const() {\"value\":0}\n"
            "sum:u8 = int.add.wrap(x,zero) {}\n"
            "answer:u8 = call(sum) {\"function\":\"identi\\u0074y\"}\nret(answer)\nend\n"
        ).encode()
        checked, mapping = verify_source_with_map(source, source_format="hia-asm.v1")
        self.assertEqual(checked.canonical_bytes, assemble_program(source).canonical_bytes)
        index = rows(mapping)
        prefix = "source-token:/functions/1/blocks/0/ops/"
        empty = index[prefix + "1/attrs"]["span"]
        self.assertEqual(source[empty["byte_start"]:empty["byte_end"]], b"{}")
        callee = index[prefix + "2/attrs/function"]["span"]
        self.assertEqual(json.loads(source[callee["byte_start"]:callee["byte_end"]]), "identity")
        key = index["source-key:/functions/1/blocks/0/ops/2/attrs/function"]["span"]
        self.assertEqual(source[key["byte_start"]:key["byte_end"]], b'"function"')

    def test_invalid_assembly_keeps_original_first_refusal_and_related_borrow_locations(self):
        cases = [case for version in (1, 2)
                 for case in list(structural_refusal_sources(version)) + list(loan_refusal_sources(version))]
        for case in cases:
            raw = case["source"]
            source_format = "hia-asm.v2" if b"hia-asm.v2" in raw else "hia-asm.v1"
            with self.subTest(case=case["label"], format=source_format):
                with self.assertRaises(HIAProgramRejected) as baseline:
                    assemble_program(raw, source_name="rejected.hia")
                with self.assertRaises(HIAProgramRejected) as mapped:
                    verify_source_with_map(raw, source_format=source_format, source_name="rejected.hia")
                self.assertEqual(program_diagnostic(mapped.exception), program_diagnostic(baseline.exception))
                self.assertIsNotNone(mapped.exception.source_span)
                self.assertFalse(getattr(mapped.exception, "complete", False))

    def test_branch_condition_targets_and_exports_keep_distinct_actual_tokens(self):
        raw = (
            "hia-asm.v2 hepta.hia.program.v9 branch_tokens\r\n"
            "exports(calculate)\r\n"
            "fn calculate(x:u8,flag:bool) -> (u8) effects() entry(start)\r\n"
            "block start(*)\r\nbranch flag left(x) right(x)\r\n"
            "block left(y:u8)\r\nret(y)\r\n"
            "block right(z:u8)\r\nret(z)\r\nend\r\n"
        ).encode()
        checked, mapping = verify_source_with_map(raw, source_format="hia-asm.v2")
        self.assertEqual(checked.canonical_bytes, assemble_program(raw).canonical_bytes)
        index = rows(mapping)
        prefix = "/functions/0/blocks/0/term"
        for path, expected in ((prefix + "/cond", b"flag"),
                               (prefix + "/then/target", b"left"),
                               (prefix + "/else/target", b"right"),
                               ("/exports/0", b"calculate")):
            point = index["source-token:" + path]["span"]
            self.assertEqual(raw[point["byte_start"]:point["byte_end"]], expected)
        self.assertTrue(any(edge["from"] == "source:" + prefix + "/cond"
                            and edge["to"] == "source:/functions/0/blocks/0/params/1"
                            for edge in relations(mapping, "definition_use")))
        self.assertTrue(any(edge["from"] == "source:/exports/0"
                            and edge["to"] == "source:/functions/0"
                            for edge in relations(mapping, "function_reference")))

    def test_format_selection_never_infers_a_different_parser(self):
        with self.assertRaises(HIAProgramRejected):
            verify_source_with_map(SOURCE.encode(), source_format="core-json")
        with self.assertRaises(HIAProgramRejected) as wrong_header:
            verify_source_with_map(SOURCE.encode(), source_format="hia-asm.v1")
        self.assertEqual(wrong_header.exception.code, "E_HIA_ASSEMBLY_FORMAT")
        with self.assertRaises(ValueError):
            verify_source_with_map(SOURCE.encode(), source_format="unknown")


class CompleteSourceMapSelectionTests(unittest.TestCase):
    def test_explicit_native_or_unknown_environment_never_parses_via_reference(self):
        for name in ("HEPTA_HIA_JSON_PREFLIGHT_MANIFEST", "HEPTA_HIA_JSON_DECODE_MANIFEST",
                     "HEPTA_HIA_JSON_CANONICAL_MANIFEST", "HEPTA_HIA_JSON_SOURCE_POSITIONS_MANIFEST",
                     "HEPTA_HIA_CORE_ADMISSION_MANIFEST", "HEPTA_HIA_UNRECOGNIZED_SELECTION"):
            for value in ("", "/missing-owner"):
                with self.subTest(name=name, value=value), patch.dict(os.environ, {name: value}):
                    with patch("hepta.hia_complete_source_map._decode",
                               side_effect=AssertionError("reference parse after selection")):
                        with self.assertRaises(CompleteSourceMapUnavailable):
                            verify_source_with_map(wire(simple_program()))
                    self.assertFalse(complete_source_map_available())

    def test_contextvar_intake_and_producer_selections_refuse_before_parser(self):
        from hepta import hia_producer_scope_state as scopes
        for name in ("COMPILER_PRODUCER", "HOSTED_SCALAR_PRODUCER",
                     "MODULE_CORE_JSON_OWNER", "MODULE_CORE_JSON_INTAKE"):
            state = getattr(scopes, name)
            token = state.set(object())
            try:
                with self.subTest(selection=name), patch("hepta.hia_complete_source_map._decode",
                        side_effect=AssertionError("reference parse under private selection")):
                    with self.assertRaises(CompleteSourceMapUnavailable):
                        verify_source_with_map(wire(simple_program()))
            finally:
                state.reset(token)

    def test_actual_empty_owned_worker_scope_preserves_reference_route_without_reset(self):
        from hepta import hia_native_helpers as helpers
        raw = wire(simple_program())
        baseline, expected = verify_source_with_map(raw)
        with helpers.native_helpers_scope():
            owner = helpers._SCOPE_OWNER
            self.assertTrue(helpers._SCOPE_LOCK.locked())
            checked, mapping = verify_source_with_map(raw)
            self.assertEqual(checked.canonical_bytes, baseline.canonical_bytes)
            self.assertEqual(mapping, expected)
            self.assertEqual(helpers._SCOPE_OWNER, owner)
            self.assertTrue(helpers._SCOPE_LOCK.locked())
        self.assertIsNone(helpers._SCOPE_OWNER)
        self.assertFalse(helpers._SCOPE_LOCK.locked())

    def test_each_active_or_constructing_helper_owner_refuses_without_owner_invocation(self):
        from hepta import hia_native_helpers as helpers
        names = ("_ACTIVE", "_SCHEDULER_BUILD", "_ARM64_OBJECT_BINDING", "_ARM64_OBJECT_BUILD",
                 "_CORE_ARM64_BINDING", "_CORE_ARM64_BUILD",
                 "_TYPED_WORKSPACE_BINDING", "_TYPED_WORKSPACE_BUILD")
        for name in names:
            with self.subTest(owner=name), patch.object(helpers, name, object()):
                with patch("hepta.hia_complete_source_map._decode",
                           side_effect=AssertionError("selected helper fallback")):
                    with self.assertRaises(CompleteSourceMapUnavailable):
                        verify_source_with_map(wire(simple_program()))

    def test_routing_change_during_admission_returns_no_map(self):
        from hepta.hia_core_api import verify_core
        def change_after_verification(raw, *, source_name="<memory>"):
            checked = verify_core(raw, source_name=source_name)
            os.environ["HEPTA_HIA_JSON_SOURCE_POSITIONS_MANIFEST"] = ""
            return checked
        with patch.dict(os.environ, {}, clear=False):
            with patch("hepta.hia_core_api.verify_core", side_effect=change_after_verification):
                with self.assertRaises(ValueError):
                    verify_source_with_map(wire(simple_program()))

    def test_sdk_and_cli_use_the_same_live_profile_and_exact_map(self):
        from hepta.hia_language_registry import language_registry
        raw = wire(simple_program())
        declaration = complete_source_map_profile()
        self.assertEqual(language_registry()["complete_source_maps"], declaration)
        self.assertEqual(cli.agent_capabilities()["complete_source_maps"], declaration)
        self.assertIn(declaration["cli"]["action"], cli.agent_capabilities()["hosted_additional_actions"])
        with tempfile.TemporaryDirectory(prefix="hia-complete-source-map-") as temporary:
            source = Path(temporary) / "input.json"
            source.write_bytes(raw)
            _, expected = verify_source_with_map(raw, source_name=str(source))
            output = io.StringIO()
            with redirect_stdout(output):
                code = cli.hia_main(["source-map", str(source), "--format", "core-json"])
            self.assertEqual(code, 0, output.getvalue())
            self.assertEqual(json.loads(output.getvalue()), expected)

    def test_cli_help_comes_from_the_same_declaration_and_owner_refuses_before_file_read(self):
        declaration = complete_source_map_profile()
        output = io.StringIO()
        with redirect_stdout(output), self.assertRaises(SystemExit) as done:
            cli.hia_main(["source-map", "--help"])
        self.assertEqual(done.exception.code, 0)
        self.assertIn(" ".join(declaration["cli"]["description"].split()),
                      " ".join(output.getvalue().split()))
        output = io.StringIO()
        with (patch.dict(os.environ, {"HEPTA_HIA_JSON_DECODE_MANIFEST": ""}),
              patch("hepta.hia_program_tools.read_bounded",
                    side_effect=AssertionError("read before unsupported owner refusal")),
              redirect_stdout(output)):
            self.assertEqual(cli.hia_main(["source-map", "missing.json", "--format", "core-json"]), 2)

    def test_selected_native_cli_is_never_rerouted_to_hosted_source_map(self):
        selected = Mock()
        selected.run.return_value = 2
        argv = ["source-map", "missing.json", "--format", "core-json"]
        with (patch.dict(os.environ, {"HEPTA_HIA_CLI_MANIFEST": "/native-owner"}),
              patch("hepta.hia_cli_native.installed_cli", return_value=selected),
              patch("hepta.cli._source_map_main", side_effect=AssertionError("native CLI fallback"))):
            self.assertEqual(cli.hia_main(argv), 2)
        selected.run.assert_called_once_with(argv, cli)


    def test_macos_context_selection_refuses_before_owner_or_file_contact(self):
        from contextlib import ExitStack
        from threading import get_ident
        from hepta import hia_complete_source_map as complete
        from hepta import hia_macos_scalar_scope as mac_scope
        from hepta import hia_program as program
        state = mac_scope._SELECTED
        self.assertIsNone(state.get())
        raw = wire(simple_program())
        with no_target_processes():
            baseline, expected = verify_source_with_map(raw)
            # Populate the actual ContextVar without opening an execution scope.
            selected = mac_scope.MacOSScalarSelection(
                mac_scope.MODE, Path("/never-read-source-map/clang"),
                Path("/never-read-source-map/sdk"), (1, "0" * 64, ()),
                os.getpid(), get_ident())
            token = state.set(selected)
            try:
                with ExitStack() as stack:
                    guards = [
                        stack.enter_context(patch.object(
                            program, "_reference_json_wire_unselected",
                            side_effect=AssertionError("Mac refusal reached reference intake"))),
                        stack.enter_context(patch.object(
                            mac_scope, "selected_macos_scalar_execution",
                            side_effect=AssertionError("Mac public selector entered"))),
                        stack.enter_context(patch.object(
                            mac_scope.MacOSScalarSelection, "check_selection",
                            side_effect=AssertionError("Mac execution owner validation entered"))),
                        stack.enter_context(patch.object(
                            complete, "_decode",
                            side_effect=AssertionError("Mac selection used hosted parser"))),
                    ]
                    for name in ("builtins.open", "io.open", "os.open", "os.read",
                                 "os.stat", "os.lstat"):
                        guards.append(stack.enter_context(patch(
                            name, side_effect=AssertionError("selected Mac route touched a file"))))
                    for operation in (
                            complete.require_hosted_source_map,
                            lambda: verify_source_with_map(raw),
                            lambda: complete._source_positions(raw)):
                        with self.assertRaises(CompleteSourceMapUnavailable) as refused:
                            operation()
                        self.assertEqual(
                            str(refused.exception),
                            "complete source maps require the unselected hosted reference entry")
                        self.assertIs(state.get(), selected)
                    self.assertFalse(complete.complete_source_map_available())
                    self.assertIs(state.get(), selected)
                    for guard in guards:
                        guard.assert_not_called()
            finally:
                state.reset(token)
            self.assertIsNone(state.get())
            checked, mapping = verify_source_with_map(raw)
            self.assertEqual(checked.canonical_bytes, baseline.canonical_bytes)
            self.assertEqual(checked.structured_bytes, baseline.structured_bytes)
            self.assertEqual(mapping, expected)

class AgentCompleteSourceMapTests(AgentToolCase):
    def freeze(self, function="calculate"):
        self.session.freeze({
            "schema": "hepta.hia.agent.workload.v1",
            "cases": [{"function": function, "arguments": [0]}],
            "warmup_iterations": 0, "repetitions": 1,
        })

    def read_complete(self, diagnostics):
        index_raw = self.session.read(diagnostics["complete_source_map"])
        self.assertLessEqual(len(index_raw), 256 * 1024)
        index = json.loads(index_raw)
        self.assertEqual(index["schema"], "hepta.hia.complete-source-map-index.v1")
        self.assertTrue(index["complete"])
        nodes = []
        for reference in index["pages"]:
            raw = self.session.read(reference)
            self.assertLessEqual(len(raw), 256 * 1024)
            page = json.loads(raw)
            self.assertEqual(page["schema"], "hepta.hia.complete-source-map-page.v1")
            self.assertEqual(page["source_sha256"], index["source_sha256"])
            self.assertEqual(page["core_sha256"], index["core_sha256"])
            nodes.extend(page["nodes"])
        self.assertEqual(index["node_count"], len(nodes))
        return index, nodes

    def test_ordinary_import_pages_match_the_same_sdk_graph_and_replay(self):
        self.freeze()
        raw = json.dumps(simple_program(operations=80), indent=2).encode()
        source = self.service.store.put(raw, "input")
        request = self.session.arguments(change={
            "kind": "import", "format": "core-json", "source": source,
        })
        with no_target_processes():
            response = self.client.result("hia_candidate", request)
            checked, expected = verify_source_with_map(raw, source_name=source["uri"])
        diagnostics = self.session.read_json(response["diagnostics"])
        self.assertEqual(diagnostics["complete_source_mapping"]["status"], "complete")
        index, nodes = self.read_complete(diagnostics)
        self.assertEqual(nodes, expected["nodes"])
        self.assertEqual(index["source_sha256"], expected["source_sha256"])
        self.assertEqual(index["core_sha256"], checked.sha256)
        self.assertGreater(len(index["pages"]), 1)
        self.assertEqual(self.session.read(response["candidate"]), checked.canonical_bytes)
        self.assertIn("source_map", diagnostics)
        self.assertFalse(response["behavior_equivalence_proved"])
        self.assertFalse(response["adopted"])
        with no_target_processes():
            self.assertEqual(self.client.result("hia_candidate", deepcopy(request)), response)

    def test_composite_import_adds_observed_value_origins_without_changing_candidate(self):
        self.freeze("main")
        raw = wire(alias_program())
        source = self.service.store.put(raw, "input")
        request = self.session.arguments(change={
            "kind": "import", "format": "core-json", "source": source,
        })
        with no_target_processes():
            response = self.client.result("hia_candidate", request)
            checked, expected = verify_source_with_map(raw, source_name=source["uri"])
        diagnostics = self.session.read_json(response["diagnostics"])
        index, nodes = self.read_complete(diagnostics)
        self.assertEqual(nodes, expected["nodes"])
        self.assertEqual(index["core_sha256"], checked.sha256)
        self.assertEqual(self.session.read(response["candidate"]), checked.canonical_bytes)
        self.assertTrue(any(row["kind"] == "operation_expansion"
                            and row["status"] == "no_primitive_operations" for row in nodes))
        self.assertEqual(diagnostics["source_mapping"]["status"], "unavailable")
        self.assertEqual(diagnostics["complete_source_mapping"]["status"], "complete")

    def test_unavailable_optional_map_retains_original_admission_with_explicit_status(self):
        self.freeze()
        raw = wire(simple_program())
        source = self.service.store.put(raw, "input")
        request = self.session.arguments(change={
            "kind": "import", "format": "core-json", "source": source,
        })
        with (no_target_processes(),
              patch("hepta.hia_complete_source_map.verify_source_with_map",
                    side_effect=CompleteSourceMapUnavailable("finite complete metadata budget"))):
            response = self.client.result("hia_candidate", request)
        diagnostics = self.session.read_json(response["diagnostics"])
        self.assertNotIn("complete_source_map", diagnostics)
        self.assertEqual(diagnostics["complete_source_mapping"]["status"], "unavailable")
        self.assertFalse(diagnostics["complete_source_mapping"]["complete"])
        self.assertEqual(self.session.read(response["candidate"]), verify_program(raw).canonical_bytes)
        self.assertIn("source_map", diagnostics)

    def test_nonreference_map_route_is_not_replayed_through_the_hosted_mapper(self):
        self.freeze()
        raw = wire(simple_program())
        source = self.service.store.put(raw, "input")
        request = self.session.arguments(change={
            "kind": "import", "format": "core-json", "source": source,
        })
        with (no_target_processes(),
              patch("hepta.hia_complete_source_map.complete_source_map_available", return_value=False),
              patch("hepta.hia_complete_source_map.verify_source_with_map",
                    side_effect=AssertionError("hosted complete-map fallback"))):
            response = self.client.result("hia_candidate", request)
        diagnostics = self.session.read_json(response["diagnostics"])
        self.assertEqual(diagnostics["complete_source_mapping"]["status"], "unavailable")
        self.assertNotIn("complete_source_map", diagnostics)
        self.assertEqual(self.session.read(response["candidate"]), verify_program(raw).canonical_bytes)


    def test_position_owner_cutover_refuses_before_entry_and_unavailability_stays_optional(self):
        from hepta import hia_core_api, hia_agent_assembly
        from hepta.hia_json_source_positions import SourcePositionsUnavailable
        raw = wire(simple_program())
        assembly = (
            "hia-asm.v2 hepta.hia.program.v9 owner_cutover\n"
            "fn main() -> (u8) effects() entry(start)\n"
            "block start()\nvalue:u8 = const 7\nret(value)\nend\n"
        ).encode()
        routes = (
            (hia_core_api, "verify_core", raw, "core-json"),
            (hia_agent_assembly, "_admit_assembly_document", assembly, "hia-asm.v2"),
        )
        for owner, attribute, original, source_format in routes:
            admit = getattr(owner, attribute)
            for selection in ("", "/selected-position-owner"):
                def cutover(*args, **kwargs):
                    checked = admit(*args, **kwargs)
                    os.environ["HEPTA_HIA_JSON_SOURCE_POSITIONS_MANIFEST"] = selection
                    return checked
                with (self.subTest(format=source_format, selection=selection),
                      patch.dict(os.environ, {}, clear=False),
                      no_target_processes(),
                      patch.object(owner, attribute, side_effect=cutover),
                      patch("hepta.hia_json_source_positions.installed_source_positions",
                            side_effect=AssertionError("unsupported position owner entered")) as selected):
                    with self.assertRaises(CompleteSourceMapUnavailable):
                        verify_source_with_map(original, source_format=source_format)
                    selected.assert_not_called()
        from hepta.hia_composite_origin import _ElaborationOriginCapture
        original_refusal = _ElaborationOriginCapture.primitive_refusal
        invalid = wire(alias_program(256))
        with no_target_processes(), self.assertRaises(HIAProgramRejected) as baseline:
            verify_program(invalid)
        def cutover_after_refusal(capture, error, lowered):
            original_refusal(capture, error, lowered)
            os.environ["HEPTA_HIA_JSON_SOURCE_POSITIONS_MANIFEST"] = "/selected-position-owner"
        with (patch.dict(os.environ, {}, clear=False),
              no_target_processes(),
              patch.object(_ElaborationOriginCapture, "primitive_refusal", cutover_after_refusal),
              patch("hepta.hia_json_source_positions.installed_source_positions",
                    side_effect=AssertionError("diagnostic entered unsupported position owner")) as selected):
            with self.assertRaises(HIAProgramRejected) as refusal:
                verify_source_with_map(invalid, source_name="refused.json")
            self.assertEqual((refusal.exception.code, str(refusal.exception)),
                             (baseline.exception.code, str(baseline.exception)))
            selected.assert_not_called()
        self.freeze()
        source = self.service.store.put(raw, "input")
        request = self.session.arguments(change={
            "kind": "import", "format": "core-json", "source": source,
        })
        with (no_target_processes(),
              patch("hepta.hia_json_source_positions.source_positions",
                    side_effect=SourcePositionsUnavailable("explicit position owner unavailable"))):
            with self.assertRaises(CompleteSourceMapUnavailable):
                verify_source_with_map(raw)
            response = self.client.result("hia_candidate", request)
        diagnostics = self.session.read_json(response["diagnostics"])
        self.assertTrue(diagnostics["whole_program_checked"])
        self.assertNotIn("complete_source_map", diagnostics)
        self.assertEqual(diagnostics["complete_source_mapping"]["status"], "unavailable")
        self.assertFalse(diagnostics["complete_source_mapping"]["complete"])
        self.assertEqual(self.session.read(response["candidate"]), verify_program(raw).canonical_bytes)
        with (no_target_processes(),
              patch("hepta.hia_json_source_positions.source_positions",
                    side_effect=ValueError("unexpected position invariant failure"))):
            with self.assertRaises(ValueError) as failure:
                verify_source_with_map(raw)
            self.assertNotIsInstance(failure.exception, CompleteSourceMapUnavailable)
            self.assertEqual(str(failure.exception), "unexpected position invariant failure")


    def test_composite_origin_budget_is_optional_but_semantic_and_closure_failures_are_not(self):
        from hepta import hia_composite_origin as origin
        raw = wire(alias_program())
        with no_target_processes():
            expected = verify_program(raw).canonical_bytes
        budget_message = "E_HIA_COMPOSITE_ORIGIN: composite origin exceeds its finite byte budget"
        with no_target_processes(), patch.object(origin, "MAX_BYTES", 1):
            with self.assertRaises(origin.CompositeOriginRejected) as original:
                origin.verify_composite_with_origin(raw)
            self.assertEqual(str(original.exception), budget_message)
            with self.assertRaises(CompleteSourceMapUnavailable) as unavailable:
                verify_source_with_map(raw)
            self.assertEqual(str(unavailable.exception), budget_message)
        self.freeze("main")
        source = self.service.store.put(raw, "input")
        request = self.session.arguments(change={
            "kind": "import", "format": "core-json", "source": source,
        })
        with no_target_processes(), patch.object(origin, "MAX_BYTES", 1):
            response = self.client.result("hia_candidate", request)
        diagnostics = self.session.read_json(response["diagnostics"])
        self.assertTrue(diagnostics["whole_program_checked"])
        self.assertEqual(self.session.read(response["candidate"]), expected)
        self.assertNotIn("complete_source_map", diagnostics)
        self.assertEqual(diagnostics["complete_source_mapping"]["status"], "unavailable")
        self.assertIn(budget_message, diagnostics["complete_source_mapping"]["reason"])
        real_document = origin._ElaborationOriginCapture.document
        real_implementation = origin._implementation
        for mutation in ("source", "implementation"):
            changed = {"implementation": False}
            def after_document(capture, checked, lowered, implementation):
                try:
                    return real_document(capture, checked, lowered, implementation)
                except origin.CompositeOriginRejected as error:
                    self.assertEqual(str(error), budget_message)
                    if mutation == "source":
                        capture.source["module"] = "different_source"
                    else:
                        changed["implementation"] = True
                    raise
            def current_implementation():
                return "changed" if changed["implementation"] else real_implementation()
            with (self.subTest(mutation=mutation), no_target_processes(),
                  patch.object(origin, "MAX_BYTES", 1),
                  patch.object(origin._ElaborationOriginCapture, "document", after_document),
                  patch.object(origin, "_implementation", side_effect=current_implementation)):
                with self.assertRaises(origin.CompositeOriginRejected) as refused:
                    verify_source_with_map(raw)
                message = ("composite input changed during observed elaboration" if mutation == "source"
                           else "origin implementation changed during generation")
                self.assertEqual(str(refused.exception), "E_HIA_COMPOSITE_ORIGIN: " + message)
        failure = origin.CompositeOriginRejected("origin events and primitive inventory differ")
        with (no_target_processes(),
              patch.object(origin._ElaborationOriginCapture, "document", side_effect=failure)):
            with self.assertRaises(origin.CompositeOriginRejected) as refused:
                verify_source_with_map(raw)
            self.assertIs(refused.exception, failure)
        invalid = wire(alias_program(256))
        with no_target_processes(), self.assertRaises(HIAProgramRejected) as baseline:
            verify_program(invalid)
        with no_target_processes(), patch.object(origin, "MAX_BYTES", 1):
            with self.assertRaises(HIAProgramRejected) as refused:
                verify_source_with_map(invalid)
            self.assertEqual((refused.exception.code, str(refused.exception)),
                             (baseline.exception.code, str(baseline.exception)))


if __name__ == "__main__":
    unittest.main()
