"""Original JSON token positions and actual module/composite object joins."""
from copy import deepcopy
from hashlib import sha256
import json
import platform
import shutil
import unittest
from unittest.mock import Mock, patch

from hepta import hia_json_source_spans as spans
from hepta import hia_core_api as core_api
from hepta.hia_source_map import MachineSourceMapRejected
from tests.test_hia_composite_source_origins import alias_program, wire
from tests.test_hia_partial_record import roundtrip_program
from tests.test_hia_program_composite import task_program


def value_at(document, pointer):
    value = document
    for part in pointer.split("/")[1:]:
        part = part.replace("~1", "/").replace("~0", "~")
        value = value[int(part)] if type(value) is list else value[part]
    return value


def original(document):
    return json.dumps(document, ensure_ascii=False, indent=2).replace("\n", "\r\n").encode("utf-8")


class JsonPositionsTests(unittest.TestCase):
    def assert_positions(self, raw, mapping):
        document = json.loads(raw)
        for row in mapping["nodes"]:
            left, right = row["byte_start"], row["byte_end"]
            self.assertEqual(json.loads(raw[left:right]), value_at(document, row["path"]))
            for offset, line_field, column_field in (
                    (left, "line", "column"), (right, "end_line", "end_column")):
                prefix = raw[:offset].decode("utf-8")
                self.assertEqual(row[line_field], prefix.count("\n") + 1)
                self.assertEqual(row[column_field], len(prefix.rsplit("\n", 1)[-1]) + 1)
        self.assertEqual(mapping["source_sha256"], sha256(raw).hexdigest())
        self.assertEqual(mapping["source_bytes"], len(raw))
        self.assertFalse(mapping["mapping_grants_admission"])

    def test_utf8_crlf_multiline_and_escaped_pointer_components(self):
        raw = '{\r\n  "雪/": {"~key": ["相同", "相同", "\\ud83d\\ude00"]},\r\n  "z": false\r\n}\r\n'.encode()
        paths = ["", "/雪~1", "/雪~1/~0key", "/雪~1/~0key/0", "/雪~1/~0key/1", "/雪~1/~0key/2", "/z"]
        mapping = spans.json_source_map(raw, paths, source_name="模块.json")
        self.assert_positions(raw, mapping)
        by_path = {row["path"]: row for row in mapping["nodes"]}
        self.assertNotEqual(by_path[paths[3]]["byte_start"], by_path[paths[4]]["byte_start"])
        emoji = by_path[paths[5]]
        self.assertEqual(emoji["end_column"] - emoji["column"], 14)
        self.assertEqual(by_path[""]["end_line"], 4)

    def test_escaped_key_and_same_spelling_use_occurrences(self):
        raw = b'{"\\u0061": [{"value": 7}, {"value": 7}], "": {"a/b~c": null}}'
        mapping = spans.json_source_map(raw, ["/a/0/value", "/a/1/value", "//a~1b~0c"])
        self.assert_positions(raw, mapping)
        self.assertEqual([json.loads(raw[r["byte_start"]:r["byte_end"]]) for r in mapping["nodes"]],
                         [7, 7, None])
        self.assertEqual(mapping, spans.json_source_map(raw.decode(), ["/a/0/value", "/a/1/value", "//a~1b~0c"]))

    def test_malformed_ambiguous_and_nonfinite_json_refuses(self):
        cases = [b'{"a":1,"a":2}', b'{"a":1,"\\u0061":2}', b'{"a":1,}',
                 b'[1,]', b'{"a" 1}', b'{"a": NaN}', b'{"a": Infinity}',
                 b'{"a": 1e999}', b'{"a":"\\ud800"}', b'{"a":01}',
                 b'{"a":1} false', b'\xef\xbb\xbf{"a":1}', b'{"a":"\xff"}', b'']
        for raw in cases:
            with self.subTest(raw=raw), self.assertRaises(MachineSourceMapRejected):
                spans.json_source_map(raw, [])

    def test_missing_noncanonical_or_duplicate_requested_paths_refuse(self):
        for paths in (["/absent"], ["/a/00"], ["/a/0", "/a/0"], ["a"], ["/~2"], [True]):
            with self.subTest(paths=paths), self.assertRaises(MachineSourceMapRejected):
                spans.json_source_map(b'{"a":[1]}', paths)

    def test_original_text_and_bounded_display_name_are_required(self):
        class Text(str):
            pass
        for value in ({}, [], bytearray(b"{}"), Text("{}")):
            with self.subTest(value=type(value)), self.assertRaises(MachineSourceMapRejected):
                spans.json_source_map(value, [])
        for label in ("", "\nfile", "x" * 4097, None):
            with self.subTest(label=repr(label)[:20]), self.assertRaises(ValueError):
                spans.json_source_map(b"{}", [], source_name=label)

    def test_pointer_budget_is_checked_before_tokenization(self):
        with patch.object(spans, "MAX_BYTES", 8), \
                patch.object(spans, "_pointer_parts",
                             side_effect=AssertionError("oversized pointer reached tokenization")) as parse:
            with self.assertRaisesRegex(MachineSourceMapRejected, "path inventory"):
                spans.json_source_map(b"{}", ["/" + "x" * 9])
        parse.assert_not_called()

    def test_structural_and_byte_bounds_are_enforced_during_observation(self):
        with patch.object(spans, "MAX_DEPTH", 2):
            with self.assertRaisesRegex(MachineSourceMapRejected, "depth"):
                spans.json_source_map(b'[[[0]]]', [])
        with patch.object(spans, "MAX_NODES", 3):
            with self.assertRaisesRegex(MachineSourceMapRejected, "node bound"):
                spans.json_source_map(b'[0,1,2]', [])
        with patch.object(spans, "MAX_BYTES", 3):
            with self.assertRaisesRegex(MachineSourceMapRejected, "byte bound"):
                spans.json_source_map(b'{"a":1}', [])


class CompositeOriginalTextTests(unittest.TestCase):
    def assert_companion(self, image, mapping, sources):
        self.assertEqual(mapping["object_sha256"], sha256(image.object_bytes).hexdigest())
        self.assertEqual(mapping["object_map_sha256"], sha256(wire(mapping["object_map"])).hexdigest())
        self.assertEqual(set(mapping["source_maps"]), set(sources))
        index = {}
        for identifier, raw in sources.items():
            document = mapping["source_maps"][identifier]
            JsonPositionsTests().assert_positions(raw, document)
            index[identifier] = {row["path"]: row for row in document["nodes"]}
        for link in mapping["links"]:
            origin = value_at(mapping["object_map"], link["object_map_path"])
            if link["relation"] == "source_operation":
                self.assertEqual(link["source_paths"], [origin["source_path"]])
            else:
                self.assertIn("locations", origin)
            for field in ("source_paths", "related_source_paths"):
                for path in link[field]:
                    self.assertIn(path, index[link["source_id"]])
        self.assertTrue(mapping["operation_origin_inventory_complete"])
        for field in ("mapping_grants_admission", "mapping_grants_execution",
                      "backend_refinement_proved", "loaded_addresses", "second_name_resolution"):
            self.assertFalse(mapping[field])

    def test_public_discovery_lists_explicit_original_text_apis(self):
        from hepta.hia_composite_origin import composite_origin_profile
        from hepta.hia_module_interface import module_interface_profile
        profile = spans.json_source_span_profile()
        self.assertEqual(composite_origin_profile()["original_json_source_spans"], profile)
        self.assertEqual(module_interface_profile()["original_json_source_spans"], profile)
        for name in profile["apis"].values():
            self.assertTrue(callable(getattr(core_api, name.rsplit(".", 1)[-1])))
        self.assertTrue(profile["original_json_required"])
        self.assertTrue(profile["source_byte_spans"])
        for field in ("default_enabled", "dictionary_positions_available", "loaded_addresses",
                      "MCP_available", "mapping_grants_admission", "mapping_grants_execution"):
            self.assertFalse(profile[field])

    def test_actual_composite_emits_once_and_keeps_original_object_map(self):
        from hepta import hia_composite_source_map as existing
        raw = original(alias_program())
        baseline_image, baseline_map = existing.emit_composite_machine_with_map(raw)
        with patch.object(existing, "emit_composite_machine_with_map",
                          wraps=existing.emit_composite_machine_with_map) as emit:
            image, mapping = core_api.emit_composite_machine_with_source_spans(raw, source_name="input.json")
        self.assertEqual(emit.call_count, 1)
        self.assertEqual(image.object_bytes, baseline_image.object_bytes)
        self.assertEqual(mapping["object_map"], baseline_map)
        self.assert_companion(image, mapping, {"composite": raw})

    def test_no_output_source_operations_and_shared_helpers_keep_original_relationships(self):
        for builder in (roundtrip_program, task_program):
            with self.subTest(corpus=builder.__name__):
                raw = original(builder())
                image, mapping = spans.emit_composite_machine_with_source_spans(raw)
                self.assert_companion(image, mapping, {"composite": raw})
                for link in mapping["links"]:
                    base = value_at(mapping["object_map"], link["object_map_path"])
                    if base.get("reason") == "task_helper":
                        self.assertTrue(link["synthetic"])
                        self.assertEqual(link["source_paths"], [])
                        self.assertEqual(link["related_source_paths"], base["related_source_paths"])
                if builder is roundtrip_program:
                    empty = [row for row in mapping["object_map"]["source_operations"]
                             if not row["primitive_paths"]]
                    self.assertTrue(empty)
                    paths = {row["path"] for row in mapping["source_maps"]["composite"]["nodes"]}
                    self.assertTrue(all(row["source_path"] in paths for row in empty))

    def test_dictionary_input_and_changed_source_binding_are_not_original_positions(self):
        from hepta import hia_composite_source_map as existing
        with patch.object(existing, "emit_composite_machine_with_map") as emit:
            with self.assertRaisesRegex(MachineSourceMapRejected, "original JSON"):
                spans.emit_composite_machine_with_source_spans(alias_program())
        emit.assert_not_called()
        raw = original(alias_program())
        image, mapping = existing.emit_composite_machine_with_map(raw)
        for change in (
                lambda value: value.update(input_sha256="0" * 64),
                lambda value: value.update(object_sha256="0" * 64),
                lambda value: value["nodes"][0].update(source_paths=["/functions/999"])):
            altered = deepcopy(mapping)
            change(altered)
            with patch.object(existing, "emit_composite_machine_with_map", return_value=(image, altered)):
                with self.assertRaises(MachineSourceMapRejected):
                    spans.emit_composite_machine_with_source_spans(raw)


_NATIVE = platform.system() == "Linux" and platform.machine() == "x86_64" and shutil.which("ld")


@unittest.skipUnless(_NATIVE, "actual native module graph requires Linux x86-64 and ld")
class ModuleOriginalTextTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tests.test_hia_module_origin import NativeStructuralOriginTests
        NativeStructuralOriginTests.setUpClass.__func__(cls)

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()

    def imported(self):
        from tests.test_hia_composite_module_source_map import NativeCompositeModuleMapTests
        return NativeCompositeModuleMapTests.imported(self)

    def test_actual_primitive_workspace_graph_and_object_emit_each_once(self):
        from hepta import hia_program_native as backend
        from hepta.hia_module_source_map import emit_module_workspace_machine_with_map
        _, workspace = self.imported()
        raw = original(workspace).replace(b'"schema"', b'"\\u0073chema"', 1)
        with patch.object(self.native, "run", wraps=self.native.run) as graph, \
                patch.object(backend, "emit_assembly_machine_with_map",
                             wraps=backend.emit_assembly_machine_with_map) as emit:
            image, mapping = core_api.emit_module_workspace_machine_with_source_spans(
                raw, native=self.native, target=spans.TARGET)
        self.assertEqual((graph.call_count, emit.call_count), (1, 1))
        base_image, base_map = emit_module_workspace_machine_with_map(raw, native=self.native, target=spans.TARGET)
        self.assertEqual((image.object_bytes, mapping["object_map"]), (base_image.object_bytes, base_map))
        CompositeOriginalTextTests().assert_companion(image, mapping, {"workspace": raw})

    def test_actual_composite_module_preserves_both_original_text_domains(self):
        from hepta import hia_program_native as backend
        source, workspace = self.imported()
        raw, composite = original(workspace), original(source)
        with patch.object(self.native, "run", wraps=self.native.run) as graph, \
                patch.object(backend, "emit_assembly_machine_with_map",
                             wraps=backend.emit_assembly_machine_with_map) as emit:
            image, mapping = core_api.emit_composite_module_workspace_machine_with_source_spans(
                raw, composite_sources={1: composite}, native=self.native, target=spans.TARGET,
                source_name="workspace.json", composite_source_names={1: "provider.json"})
        self.assertEqual((graph.call_count, emit.call_count), (1, 1))
        CompositeOriginalTextTests().assert_companion(image, mapping, {"workspace": raw, "composite:1": composite})
        self.assertEqual(mapping["source_maps"]["composite:1"]["source_name"], "provider.json")
        self.assertTrue(any(link["source_id"] == "workspace" for link in mapping["links"]))
        self.assertTrue(any(link["source_id"] == "composite:1" for link in mapping["links"]))

    def test_missing_original_selected_text_and_invalid_names_stop_before_native_graph(self):
        source, workspace = self.imported()
        native = Mock()
        for selection, labels in (({1: source}, None), ({True: original(source)}, None),
                                  ({1: original(source)}, {0: "wrong.json"}),
                                  ({1: original(source)}, {1: "\nfile"})):
            with self.subTest(labels=labels), self.assertRaises(ValueError):
                core_api.emit_composite_module_workspace_machine_with_source_spans(
                    original(workspace), composite_sources=selection, native=native,
                    target=spans.TARGET, composite_source_names=labels)
        native.run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
