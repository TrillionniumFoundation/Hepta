"""Actual composite expansion, retained refusals and object-location joins."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from hashlib import sha256
import json
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from hepta.hia_composite_origin import (
    CompositeOriginRejected, _ElaborationOriginCapture, composite_origin_profile,
    validate_composite_origin, verify_composite_with_origin)
from hepta.hia_composite_source_map import (
    emit_composite_machine_with_map, locate_composite_object_instruction)
from hepta.hia_diagnostics import program_diagnostic
from hepta.hia_program import HIAProgramRejected, _decode, verify_program
from hepta.hia_program_composite import _Elaborator, elaborate_program
from hepta.hia_program_native import emit_program_machine
from hepta.hia_program_runtime import execute_program
from hepta.hia_schema import COMPOSITE_SCHEMAS
from tests.test_hia_program import b, c, f, i, ret
from tests.test_hia_program_composite import (
    enum_owner_program, module, record, stored_loan_program, task_program)
from tests.test_hia_partial_record import roundtrip_program, task_partial_program


def alias_program(value=1):
    return module([record("Box", [("value", "u8")])],
        f("main", [("x", "u8")], ["u8"], [], [
            b("entry", [("x", "u8")], [
                i("record.make", ["x"], [("box", "Box")]),
                i("record.get", ["box"], [("value", "u8")], field="value"),
                c("one", "u8", value),
                i("int.add.wrap", ["value", "one"], [("answer", "u8")]),
            ], ret("answer"))]))


def wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False).encode("utf-8")


class CompositeSourceOriginTests(unittest.TestCase):
    def test_partial_record_state_and_cancellation_keep_actual_expansion_results(self):
        for builder in (roundtrip_program, task_partial_program):
            with self.subTest(corpus=builder.__name__):
                source = builder()
                checked, origin = verify_composite_with_origin(source)
                self.assertEqual(checked, verify_program(source))
                self.assertTrue(origin["complete_structural_inventory"])
                source_ops = {row["source_path"]: row for row in origin["source_operations"]}
                for fi, function in enumerate(source["functions"]):
                    for bi, block in enumerate(function["blocks"]):
                        for oi, operation in enumerate(block["ops"]):
                            row = source_ops[f"/functions/{fi}/blocks/{bi}/ops/{oi}"]
                            if operation["op"] == "record.insert":
                                self.assertEqual(row["status"], "no_primitive_operations")
                            elif operation["op"] == "record.begin":
                                self.assertGreater(len(row["primitive_paths"]), 1)
        checked, _ = verify_composite_with_origin(roundtrip_program())
        self.assertEqual(execute_program(checked, "roundtrip", [3, False])["values"], [23])
        self.assertEqual(execute_program(checked, "roundtrip", [3, True])["values"], [33])

    def test_returned_loan_projection_preserves_original_v4_field_contract_and_refusal(self):
        function = f("view", [("pair", "Views")], ["readbuf"], [], [
            b("entry", [("pair", "Views")], [
                i("record.unpack", ["pair"], [("first", "readbuf"), ("second", "readbuf")]),
            ], ret("first"))])
        function["return_loans"] = [{"param": "pair", "fields": ["first"]}]
        source = module([record("Views", [("first", "readbuf"), ("second", "readbuf")])], function)
        source["schema"] = "hepta.hia.composite.v4"
        checked, origin = verify_composite_with_origin(source)
        self.assertEqual(checked, verify_program(source))
        self.assertEqual(origin["source_operations"][0]["status"], "no_primitive_operations")
        source["functions"][0]["return_loans"][0]["fields"] = ["second"]
        with self.assertRaises(HIAProgramRejected) as ordinary:
            verify_program(source)
        with self.assertRaises(HIAProgramRejected) as mapped:
            verify_composite_with_origin(source)
        self.assertEqual((mapped.exception.code, str(mapped.exception)),
                         (ordinary.exception.code, str(ordinary.exception)))
        self.assertEqual(mapped.exception.location["composite_origin"]["source_paths"],
                         ["/functions/0/blocks/0/term"])

    def test_all_composite_versions_keep_exact_core_and_complete_structural_inventory(self):
        for schema in sorted(COMPOSITE_SCHEMAS):
            with self.subTest(schema=schema):
                source = alias_program()
                source["schema"] = schema
                before = deepcopy(source)
                checked, origin = verify_composite_with_origin(source)
                self.assertEqual(checked, verify_program(source))
                self.assertEqual(source, before)
                self.assertEqual(execute_program(checked, "main", [255])["values"], [0])
                expected = set()
                for fi, function in enumerate(checked.as_dict()["functions"]):
                    fp = f"/functions/{fi}"
                    expected.add(fp)
                    for bi, block in enumerate(function["blocks"]):
                        bp = f"{fp}/blocks/{bi}"
                        expected.update((bp, bp + "/term"))
                        expected.update(f"{bp}/ops/{oi}" for oi in range(len(block["ops"])))
                self.assertEqual({row["primitive_path"] for row in origin["nodes"]}, expected)
                self.assertEqual(len(origin["nodes"]), len(expected))
                self.assertTrue(origin["complete_structural_inventory"])
                self.assertFalse(origin["mapping_grants_admission"])
                self.assertFalse(origin["source_byte_spans"])
                self.assertEqual([row["status"] for row in origin["source_operations"]],
                                 ["no_primitive_operations", "no_primitive_operations", "expanded", "expanded"])

    def test_actual_enum_padding_and_match_keep_one_to_many_and_synthetic_origins(self):
        source = enum_owner_program()
        checked, origin = verify_composite_with_origin(source)
        self.assertEqual(checked, verify_program(source))
        expansions = {row["source_path"]: row["primitive_paths"] for row in origin["source_operations"]}
        self.assertGreater(len(expansions["/functions/0/blocks/1/ops/0"]), 1)
        synthetic = [row for row in origin["nodes"] if row["synthetic"]]
        self.assertTrue(synthetic)
        for row in synthetic:
            self.assertEqual(row["reason"], "terminator_expansion")
            self.assertEqual(row["source_paths"], ["/functions/0/blocks/3/term"])
        self.assertEqual(execute_program(checked, "choose", [False, 2])["values"], [12])

    def test_shared_task_helpers_keep_all_triggers_without_choosing_a_source_point(self):
        source = task_program()
        duplicate = deepcopy(source["functions"][-1])
        duplicate["name"] += "_again"
        source["functions"].append(duplicate)
        checked, origin = verify_composite_with_origin(source)
        self.assertEqual(checked, verify_program(source))
        helpers = [row for row in origin["nodes"] if row["reason"] == "task_helper"]
        self.assertTrue(helpers)
        for row in helpers:
            self.assertTrue(row["synthetic"])
            self.assertEqual(row["source_paths"], [])
            self.assertGreaterEqual(len(row["related_source_paths"]), 2)
            self.assertEqual(len(row["related_source_paths"]), len(set(row["related_source_paths"])))
        functions = [row for row in helpers if row["kind"] == "function"]
        for function in functions:
            prefix = function["primitive_path"] + "/"
            for row in helpers:
                if row["primitive_path"].startswith(prefix):
                    self.assertEqual(row["related_source_paths"], function["related_source_paths"])

    def test_primitive_refusal_keeps_original_error_and_follows_erased_operation_offsets(self):
        source = alias_program(256)
        with self.assertRaises(HIAProgramRejected) as ordinary:
            verify_program(source)
        with self.assertRaises(HIAProgramRejected) as mapped:
            verify_composite_with_origin(source)
        self.assertEqual((mapped.exception.code, str(mapped.exception)),
                         (ordinary.exception.code, str(ordinary.exception)))
        location = dict(mapped.exception.location)
        origin = location.pop("composite_origin")
        self.assertEqual(location, ordinary.exception.location)
        self.assertEqual(origin["primitive_path"], "/functions/0/blocks/0/ops/0")
        self.assertEqual(origin["source_paths"], ["/functions/0/blocks/0/ops/2"])
        self.assertEqual(origin["stage"], "primitive_admission")

    def test_elaboration_refusals_preserve_the_existing_first_failure_order(self):
        malformed = alias_program(256)
        malformed["functions"][0]["blocks"][0]["ops"][3]["extra"] = True
        later_function = alias_program(256)
        other = f("other", [], [], [], [b("entry", [], [], ret())])
        other["blocks"] = "invalid"
        later_function["functions"].append(other)
        for source, expected in ((malformed, "/functions/0/blocks/0/ops/3"),
                                 (later_function, "/functions/1")):
            with self.subTest(path=expected):
                before = deepcopy(source)
                with self.assertRaises(HIAProgramRejected) as ordinary:
                    verify_program(source)
                with self.assertRaises(HIAProgramRejected) as mapped:
                    verify_composite_with_origin(source)
                self.assertEqual((mapped.exception.code, str(mapped.exception)),
                                 (ordinary.exception.code, str(ordinary.exception)))
                self.assertEqual(mapped.exception.location["composite_origin"]["source_paths"], [expected])
                self.assertEqual(source, before)

    def test_unicode_crlf_input_identity_is_exact_without_invented_token_positions(self):
        raw = json.dumps(alias_program("雪"), ensure_ascii=False, indent=2).replace("\n", "\r\n").encode("utf-8")
        with self.assertRaises(HIAProgramRejected) as ordinary:
            verify_program(raw)
        with self.assertRaises(HIAProgramRejected) as mapped:
            verify_composite_with_origin(raw)
        self.assertEqual((mapped.exception.code, str(mapped.exception)),
                         (ordinary.exception.code, str(ordinary.exception)))
        diagnostic = program_diagnostic(mapped.exception)
        self.assertEqual(diagnostic["source_sha256"], sha256(raw).hexdigest())
        self.assertEqual(diagnostic["source_bytes"], len(raw))
        self.assertIsNone(diagnostic["line"])
        self.assertIsNone(diagnostic["column"])
        self.assertIsNone(diagnostic["span"])
        self.assertFalse(diagnostic["core_location"]["composite_origin"]["source_byte_spans"])

    def test_repeated_ssa_refusal_names_the_actual_earlier_output_not_the_last_operation(self):
        source = alias_program()
        source["functions"][0]["blocks"][0]["ops"][0]["out"][0]["name"] = "x"
        with self.assertRaises(HIAProgramRejected) as ordinary:
            verify_program(source)
        with self.assertRaises(HIAProgramRejected) as mapped:
            verify_composite_with_origin(source)
        self.assertEqual(str(mapped.exception), str(ordinary.exception))
        self.assertEqual(mapped.exception.location["composite_origin"]["source_paths"],
                         ["/functions/0/blocks/0/ops/0"])

    def test_unknown_checker_context_and_inconsistent_indexes_do_not_guess_from_messages(self):
        document, canonical = _decode(alias_program())
        capture = _ElaborationOriginCapture(document, canonical, canonical)
        lowered = elaborate_program(document, _origin_capture=capture)
        contexts = [None, {"function": "main", "kind": "unknown"},
                    {"function": "main", "kind": "function", "function_index": True},
                    {"function": "main", "kind": "function", "function_index": 99},
                    {"function": "main", "kind": "instruction", "operation": 0},
                    {"function": "main", "block": "entry", "kind": "instruction", "operation": 99},
                    {"function": "main", "block": "entry", "kind": "terminator", "block_index": 99}]
        for context in contexts:
            with self.subTest(context=context):
                error = HIAProgramRejected("main entry h2internal_7 operation 0", "E_TEST", location=context)
                capture.primitive_refusal(error, lowered)
                self.assertEqual(error.location, context)
                self.assertEqual(error.code, "E_TEST")

    def test_malformed_generated_containers_keep_original_core_refusals_unlocated(self):
        ordinary_lower = _Elaborator._reference_lower
        def malformed(mode):
            def run(owner):
                result = ordinary_lower(owner)
                if mode == "missing_blocks":
                    del result["functions"][0]["blocks"]
                elif mode == "null_blocks":
                    result["functions"][0]["blocks"] = None
                else:
                    result["functions"][0]["blocks"][0]["ops"] = None
                return result
            return run
        for mode in ("missing_blocks", "null_blocks", "null_operations"):
            with self.subTest(mode=mode), patch.object(_Elaborator, "_reference_lower", malformed(mode)):
                with self.assertRaises(HIAProgramRejected) as ordinary:
                    verify_program(alias_program())
                with self.assertRaises(HIAProgramRejected) as mapped:
                    verify_composite_with_origin(alias_program())
                self.assertEqual((mapped.exception.code, str(mapped.exception), mapped.exception.location),
                                 (ordinary.exception.code, str(ordinary.exception), ordinary.exception.location))
                self.assertNotIn("composite_origin", mapped.exception.location)

    def test_supplied_sidecars_are_rederived_and_have_no_mutable_aliases(self):
        source = alias_program()
        checked, original = verify_composite_with_origin(source)
        admitted, validated = validate_composite_origin(source, original)
        self.assertEqual(admitted, checked)
        validated["nodes"][0]["source_paths"].clear()
        self.assertTrue(original["nodes"][0]["source_paths"])
        changed = deepcopy(original)
        changed["nodes"][0]["source_paths"] = ["/functions/99"]
        with self.assertRaises(CompositeOriginRejected):
            validate_composite_origin(source, changed)
        changed = deepcopy(original)
        changed["nodes"].append(deepcopy(changed["nodes"][0]))
        with self.assertRaises(CompositeOriginRejected):
            validate_composite_origin(source, changed)
        pretty = json.dumps(source, indent=2).replace("\n", "\r\n")
        pretty_checked, pretty_origin = verify_composite_with_origin(pretty)
        self.assertEqual(pretty_checked, checked)
        self.assertNotEqual(pretty_origin["input_sha256"], original["input_sha256"])
        with self.assertRaises(CompositeOriginRejected):
            validate_composite_origin(pretty, original)

    def test_changed_source_or_primitive_objects_during_elaboration_refuse(self):
        ordinary_function = _Elaborator._reference_function
        ordinary_lower = _Elaborator._reference_lower
        def change_source(owner, function):
            result = ordinary_function(owner, function)
            owner.document["module"] = "changed_after_capture"
            return result
        def change_primitive(owner):
            result = ordinary_lower(owner)
            result["functions"][0]["blocks"][0]["ops"][0]["attrs"]["value"] = 2
            return result
        for name, replacement in (("_reference_function", change_source), ("_reference_lower", change_primitive)):
            with self.subTest(boundary=name), patch.object(_Elaborator, name, replacement):
                with self.assertRaises(CompositeOriginRejected):
                    verify_composite_with_origin(alias_program())

    def test_unobserved_but_valid_primitive_function_cannot_receive_a_source_origin(self):
        ordinary_lower = _Elaborator._reference_lower
        def append_unobserved(owner):
            result = ordinary_lower(owner)
            foreign = deepcopy(result["functions"][0])
            foreign["name"] = "unobserved"
            result["functions"].append(foreign)
            return result
        with patch.object(_Elaborator, "_reference_lower", append_unobserved):
            with self.assertRaises(CompositeOriginRejected):
                verify_composite_with_origin(alias_program())

    def test_selected_owners_without_origin_protocol_refuse_without_hosted_fallback(self):
        # Protocol-boundary unit controls only: these mocks are not native
        # owner construction, installation or machine qualification evidence.
        session = SimpleNamespace(function=Mock(side_effect=AssertionError("native function must not run")), close=Mock())
        selection = SimpleNamespace(session=lambda owner, legacy=False: session)
        with patch("hepta.hia_composite_functions_native.selected_composite_functions", return_value=selection), \
                patch.object(_Elaborator, "_reference_function", side_effect=AssertionError("hosted fallback must not run")):
            with self.assertRaisesRegex(CompositeOriginRejected, "native function owner"):
                verify_composite_with_origin(alias_program())
        session.function.assert_not_called()
        session.close.assert_called_once_with()
        outer = SimpleNamespace(lower=Mock(side_effect=AssertionError("native outer must not run")))
        with patch("hepta.hia_composite_outer_native.selected_composite_outer", return_value=outer), \
                patch.object(_Elaborator, "_reference_lower", side_effect=AssertionError("hosted fallback must not run")):
            with self.assertRaisesRegex(CompositeOriginRejected, "native outer owner"):
                verify_composite_with_origin(alias_program())
        outer.lower.assert_not_called()

    def test_profile_and_existing_module_gate_remain_explicit(self):
        from hepta.hia_core_api import describe_module_interface, verify_composite_with_origin as lazy_verify
        profile = composite_origin_profile()
        self.assertFalse(profile["native_function_or_outer_origins"])
        self.assertFalse(profile["nominal_cross_module_linking"])
        self.assertFalse(profile["MCP_available"])
        checked, _ = lazy_verify(alias_program())
        with self.assertRaisesRegex(ValueError, "primitive"):
            describe_module_interface(checked, exports=["main"], targets=["x86_64-unknown-linux-gnu"])
        for schema in ("unknown", [], True):
            source = alias_program()
            source["schema"] = schema
            with self.assertRaises(CompositeOriginRejected):
                verify_composite_with_origin(source)

    def test_observation_byte_limit_does_not_change_ordinary_core_admission(self):
        source = alias_program()
        expected = verify_program(source)
        with patch("hepta.hia_composite_origin.MAX_BYTES", 64):
            with self.assertRaisesRegex(CompositeOriginRejected, "finite byte budget"):
                verify_composite_with_origin(source)
            self.assertEqual(verify_program(source), expected)


class CompositeObjectSourceMapTests(unittest.TestCase):
    def test_original_full_resource_corpus_has_identical_actual_object_bytes(self):
        for builder in (stored_loan_program, enum_owner_program, task_program,
                        roundtrip_program, task_partial_program):
            with self.subTest(corpus=builder.__name__):
                source = builder()
                original = emit_program_machine(verify_program(source))
                image, mapping = emit_composite_machine_with_map(source)
                self.assertEqual(image.object_bytes, original.object_bytes)
                self.assertEqual(image.text_bytes, original.text_bytes)
                self.assertEqual(image.core_sha256, original.core_sha256)
                self.assertEqual(mapping["canonical_input_sha256"], original.input_sha256)
                self.assertEqual(mapping["machine_input_sha256"], image.input_sha256)
                self.assertEqual(image.input_sha256, image.core_sha256)
                for row in mapping["nodes"]:
                    for location in row["locations"]:
                        a, z = location["object_file_offset_start"], location["object_file_offset_end"]
                        self.assertEqual(sha256(image.object_bytes[a:z]).hexdigest(), location["bytes_sha256"])
                self.assertTrue(mapping["operation_inventory_complete"])
                self.assertFalse(mapping["all_machine_bytes_mapped"])
                self.assertFalse(mapping["mapping_grants_admission"])

    def test_query_returns_every_actual_expansion_and_refuses_changed_object_or_no_code(self):
        source = enum_owner_program()
        image, mapping = emit_composite_machine_with_map(source)
        path = "/functions/0/blocks/1/ops/0"
        located = locate_composite_object_instruction(source, image.object_bytes, path)
        expansion = next(row for row in mapping["source_operations"] if row["source_path"] == path)
        self.assertGreater(len(located["nodes"]), 1)
        self.assertEqual([row["primitive_path"] for row in located["nodes"]], expansion["primitive_paths"])
        with self.assertRaises(CompositeOriginRejected):
            locate_composite_object_instruction(source, image.object_bytes + b"x", path)
        alias = alias_program()
        alias_image, _ = emit_composite_machine_with_map(alias)
        with self.assertRaises(CompositeOriginRejected):
            locate_composite_object_instruction(alias, alias_image.object_bytes, "/functions/0/blocks/0/ops/0")
        stored = stored_loan_program()
        stored_image, stored_map = emit_composite_machine_with_map(stored)
        no_code = next(row for row in stored_map["nodes"] if row["status"] == "no_code")
        self.assertEqual(no_code["locations"], [])
        with self.assertRaises(CompositeOriginRejected):
            locate_composite_object_instruction(stored, stored_image.object_bytes, no_code["source_paths"][0])

    def test_equivalent_json_retains_current_raw_identity_and_generated_spans_stay_distinct(self):
        source = alias_program()
        raw = json.dumps(source, indent=2).replace("\n", "\r\n").replace('"main"', '"m\\u0061in"').encode()
        image, mapping = emit_composite_machine_with_map(source)
        actual, observed = emit_composite_machine_with_map(raw)
        self.assertEqual(actual.object_bytes, image.object_bytes)
        self.assertEqual(observed["canonical_input_sha256"], mapping["canonical_input_sha256"])
        self.assertEqual(observed["input_sha256"], sha256(raw).hexdigest())
        self.assertNotEqual(observed["input_sha256"], mapping["input_sha256"])
        for row in observed["nodes"]:
            self.assertEqual(row["generated_assembly_span"]["path"], row["primitive_path"])
        self.assertFalse(observed["source_byte_spans"])

    def test_incomplete_or_relabelled_actual_emission_observations_refuse(self):
        from hepta.hia_program_native import emit_assembly_machine_with_map
        def altered(mode):
            def run(*args, **kwargs):
                image, observed = emit_assembly_machine_with_map(*args, **kwargs)
                if mode == "missing":
                    observed["nodes"].pop()
                else:
                    observed["nodes"][0]["path"] = "/functions/99/blocks/0/ops/0"
                return image, observed
            return run
        for mode in ("missing", "foreign"):
            with self.subTest(mode=mode), patch("hepta.hia_program_native.emit_assembly_machine_with_map", altered(mode)):
                with self.assertRaises(CompositeOriginRejected):
                    emit_composite_machine_with_map(alias_program())

    def test_unsupported_target_and_mutable_query_bytes_refuse_before_elaboration(self):
        with patch("hepta.hia_composite_source_map.verify_composite_with_origin", side_effect=AssertionError("must not admit")):
            with self.assertRaises(CompositeOriginRejected):
                emit_composite_machine_with_map(alias_program(), target="aarch64-unknown-linux-gnu")
            with self.assertRaises(CompositeOriginRejected):
                locate_composite_object_instruction(alias_program(), bytearray(), "/functions/0/blocks/0/ops/0")

    def test_concurrent_invocations_keep_separate_source_events_and_machine_observers(self):
        sources = [alias_program(value) for value in (1, 2, 3)]
        with ThreadPoolExecutor(max_workers=3) as pool:
            results = list(pool.map(emit_composite_machine_with_map, sources))
        for source, (image, mapping) in zip(sources, results):
            self.assertEqual(mapping["input_sha256"], sha256(wire(source)).hexdigest())
            self.assertEqual(image.object_bytes, emit_program_machine(verify_program(source)).object_bytes)
        self.assertEqual(len({mapping["input_sha256"] for _, mapping in results}), 3)


if __name__ == "__main__":
    unittest.main()
