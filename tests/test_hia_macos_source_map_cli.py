"""CLI metadata wiring; mocked host predicates do not qualify a real Mac."""
from contextlib import ExitStack, redirect_stdout
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import Mock, patch

from hepta import cli
from hepta import hia_core_api as api
from hepta import hia_complete_source_map as maps
from hepta import hia_context_source_map as context_maps
from hepta import hia_macos_scalar_scope as mac
from hepta import hia_macos_scalar_execution as mac_execution
from hepta.hia_program import verify_program
from tests.test_hia_complete_source_map import (
    composite_returned_loan_program, returned_loan_program, relations, rows,
)
from tests.test_hia_core_json_source_map import simple_program
from tests.test_hia_program import b, f, jump, m, ret
from tests.test_hia_typed_workspace_installed_pipeline import no_target_processes


class MacContextSourceMapCliTests(unittest.TestCase):
    def setUp(self):
        guard = no_target_processes()
        guard.__enter__()
        self.addCleanup(guard.__exit__, None, None, None)
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-mac-map-cli-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.clang = self.root / "compiler-fixture"
        self.clang.write_bytes(b"metadata identity fixture; never executed\n")
        self.clang.chmod(0o600)
        self.sdk = self.root / "SDK"
        self.sdk.mkdir()
        self.assertIsNone(mac._SELECTED.get())

    def argv(self, source, *extra):
        return ["source-map", str(source), "--format", "core-json",
                "--context", "macos-execution",
                "--macos-clang", str(self.clang), "--macos-sdk", str(self.sdk), *extra]

    def call(self, argv, *, mock_host=True):
        output = io.StringIO()
        with ExitStack() as stack:
            if mock_host:
                stack.enter_context(patch.object(mac_execution, "_host", return_value=None))
            stack.enter_context(redirect_stdout(output))
            code = cli.hia_main(argv)
        return code, json.loads(output.getvalue())

    def source(self, document, name="input.json"):
        raw = ("\r\n" + json.dumps(document, ensure_ascii=False, indent=2).replace("\n", "\r\n")
               + "\r\n").encode("utf-8")
        source = self.root / name
        source.write_bytes(raw)
        return source, raw

    def sdk_map(self, raw, source):
        with (patch.object(mac_execution, "_host", return_value=None),
              mac.macos_scalar_execution_scope(mac.MODE, clang=self.clang, sdk=self.sdk)):
            return api.verify_macos_core_with_complete_map(raw, source_name=str(source))

    def assert_metadata(self, checked, raw, mapping):
        self.assertEqual(mapping["schema"], maps.SCHEMA)
        self.assertTrue(mapping["complete"])
        self.assertTrue(mapping["whole_core_admission_checked"])
        self.assertEqual(mapping["source_sha256"], sha256(raw).hexdigest())
        self.assertEqual(mapping["core_sha256"], checked.sha256)
        for key in ("canonical_core_changed", "mapping_grants_admission",
                    "mapping_grants_execution", "machine_locations"):
            self.assertIs(mapping[key], False)
        self.assertIs(mapping["metadata_owner"]["compiler_or_target_invoked"], False)
        self.assertIsNone(mac._SELECTED.get())

    def test_all_primitive_versions_use_the_same_sdk_map_and_canonical_core(self):
        for version in range(1, 10):
            with self.subTest(version=version):
                source, raw = self.source(simple_program(version), "v" + str(version) + ".json")
                checked, expected = self.sdk_map(raw, source)
                ordinary = verify_program(raw)
                code, actual = self.call(self.argv(source))
                self.assertEqual(code, 0, actual)
                self.assertEqual(actual, expected)
                self.assertEqual(checked.canonical_bytes, ordinary.canonical_bytes)
                self.assertEqual(checked.structured_bytes, ordinary.structured_bytes)
                self.assert_metadata(checked, raw, actual)
                self.assertEqual(source.read_bytes(), raw)

    def test_v8_v9_returned_loans_are_metadata_without_resource_execution_authority(self):
        for version in (8, 9):
            with self.subTest(version=version):
                document = returned_loan_program()
                document["schema"] = "hepta.hia.program.v" + str(version)
                source, raw = self.source(document, "loan" + str(version) + ".json")
                checked, expected = self.sdk_map(raw, source)
                code, actual = self.call(self.argv(source))
                self.assertEqual(code, 0, actual)
                self.assertEqual(actual, expected)
                self.assert_metadata(checked, raw, actual)
                edge, = relations(actual, "call_returned_loan")
                self.assertEqual(edge["from"], "core:/functions/1/blocks/0/ops/0/out/0")
                self.assertEqual(edge["to"], "core:/functions/1/blocks/0/params/0")
                # Metadata does not widen the original scalar executable producer.
                with self.assertRaises(ValueError):
                    mac_execution._checked_scalar(checked)

    def test_duplicate_value_names_crlf_and_escaped_tokens_keep_original_locations(self):
        document = m(*[f(name, [("x", "u8")], ["u8"], [], [
            b("entry", [("x", "u8")], [], jump("tail", "x")),
            b("tail", [("y", "u8")], [], ret("y")),
        ]) for name in ("left", "right")])
        source, raw = self.source(document, "original-\u00e9.json")
        raw = raw.replace(b'"entry"', b'"\\u0065ntry"')
        source.write_bytes(raw)
        checked, expected = self.sdk_map(raw, source)
        code, actual = self.call(self.argv(source))
        self.assertEqual(code, 0, actual)
        self.assertEqual(actual, expected)
        self.assert_metadata(checked, raw, actual)
        index = rows(actual)
        span = index["source-token:/functions/0/blocks/0/id"]["span"]
        self.assertEqual(raw[span["byte_start"]:span["byte_end"]], b'"\\u0065ntry"')
        for edge in relations(actual, "definition_use"):
            self.assertEqual(edge["from"].split("/blocks/")[0],
                             edge["to"].split("/blocks/")[0])
        self.assertEqual(span["line"], raw[:span["byte_start"]].count(b"\n") + 1)

    def test_default_and_explicit_hosted_context_keep_the_existing_route(self):
        source, raw = self.source(simple_program())
        _, expected = api.verify_source_with_map(raw, source_name=str(source))
        for suffix in ([], ["--context", "hosted"]):
            with self.subTest(suffix=suffix), patch.object(
                    mac, "macos_scalar_execution_scope", side_effect=AssertionError("Mac scope entered")):
                code, actual = self.call(
                    ["source-map", str(source), "--format", "core-json", *suffix])
                self.assertEqual(code, 0, actual)
                self.assertEqual(actual, expected)

    def test_incomplete_mixed_or_non_json_options_refuse_before_owner_or_input(self):
        base = ["source-map", "/missing-input", "--format", "core-json"]
        cases = [
            [*base, "--context", "macos-execution"],
            [*base, "--context", "macos-execution", "--macos-clang", str(self.clang)],
            [*base, "--context", "macos-execution", "--macos-sdk", str(self.sdk)],
            [*base, "--context", "macos-execution", "--macos-clang", "", "--macos-sdk", str(self.sdk)],
            [*base, "--macos-clang", str(self.clang), "--macos-sdk", str(self.sdk)],
            [*base, "--context", "hosted", "--macos-sdk", str(self.sdk)],
            ["source-map", "/missing-input", "--format", "hia-asm.v1",
             "--context", "macos-execution", "--macos-clang", str(self.clang), "--macos-sdk", str(self.sdk)],
            ["source-map", "/missing-input", "--format", "hia-asm.v2",
             "--context", "macos-execution", "--macos-clang", str(self.clang), "--macos-sdk", str(self.sdk)],
        ]
        for argv in cases:
            with (self.subTest(argv=argv),
                  patch.object(mac, "macos_scalar_execution_scope",
                               side_effect=AssertionError("owner entered")),
                  patch("hepta.hia_program_tools.read_bounded",
                        side_effect=AssertionError("input read"))):
                code, actual = self.call(argv)
                self.assertEqual(code, 2, actual)
                self.assertIsNone(mac._SELECTED.get())

    def test_non_mac_host_refuses_before_reading_the_input(self):
        with (patch.object(mac_execution, "_host", side_effect=ValueError("actual Darwin arm64 required")),
              patch("hepta.hia_program_tools.read_bounded", side_effect=AssertionError("input read")),
              patch("hepta.hia_core_api.verify_macos_core_with_complete_map",
                    side_effect=AssertionError("Core entry"))):
            code, actual = self.call(self.argv("/missing-input"), mock_host=False)
        self.assertEqual(code, 2, actual)
        self.assertIsNone(mac._SELECTED.get())

    def test_selected_helpers_or_unknown_environment_never_load_mac_owner(self):
        for name in ("HEPTA_HIA_JSON_DECODE_MANIFEST", "HEPTA_HIA_UNDECLARED_METADATA_ROUTE"):
            with (self.subTest(name=name), patch.dict(os.environ, {name: ""}),
                  patch.object(mac, "macos_scalar_execution_scope",
                               side_effect=AssertionError("owner entered")),
                  patch("hepta.hia_program_tools.read_bounded",
                        side_effect=AssertionError("input read"))):
                code, actual = self.call(self.argv("/missing-input"))
                self.assertEqual(code, 2, actual)

    def test_existing_mac_and_producer_scopes_are_not_suspended_or_replaced(self):
        from hepta.hia_producer_scope_state import COMPILER_PRODUCER
        selected = mac.MacOSScalarSelection(
            mac.MODE, Path("/missing-clang"), Path("/missing-sdk"), (1, "0" * 64, ()),
            os.getpid(), threading.get_ident())
        for variable, value in ((mac._SELECTED, selected), (COMPILER_PRODUCER, object())):
            token = variable.set(value)
            try:
                with (self.subTest(variable=variable.name),
                      patch.object(mac_execution, "_capture", side_effect=AssertionError("owner read")),
                      patch("hepta.hia_program_tools.read_bounded",
                            side_effect=AssertionError("input read"))):
                    code, actual = self.call(self.argv("/missing-input"))
                    self.assertEqual(code, 2, actual)
                    self.assertIs(variable.get(), value)
            finally:
                variable.reset(token)

    def test_selected_native_cli_keeps_dispatch_before_the_context_parser(self):
        selected = Mock()
        selected.run.return_value = 2
        argv = self.argv("/missing-input")
        with (patch.dict(os.environ, {"HEPTA_HIA_CLI_MANIFEST": "/selected-native-cli"}),
              patch("hepta.hia_cli_native.installed_cli", return_value=selected),
              patch.object(cli, "_source_map_main", side_effect=AssertionError("native CLI fallback"))):
            self.assertEqual(cli.hia_main(argv), 2)
        selected.run.assert_called_once_with(argv, cli)

    def test_composite_unknown_version_and_invalid_loan_never_publish_a_map(self):
        future = simple_program()
        future["schema"] = "hepta.hia.program.v10"
        invalid_loan = returned_loan_program()
        invalid_loan["functions"][0]["return_loans"] = ["missing"]
        for index, document in enumerate((composite_returned_loan_program(), future, invalid_loan)):
            with self.subTest(index=index):
                source, raw = self.source(document, str(index) + ".json")
                target = self.root / (str(index) + ".map.json")
                code, actual = self.call(self.argv(source, "--output", str(target)))
                self.assertEqual(code, 2, actual)
                self.assertNotEqual(actual.get("schema"), maps.SCHEMA)
                self.assertFalse(target.exists())
                self.assertEqual(source.read_bytes(), raw)
                self.assertIsNone(mac._SELECTED.get())

    def test_compiler_drift_during_input_read_refuses_before_core_entry(self):
        from hepta.hia_program_tools import read_bounded
        source, _ = self.source(simple_program())
        target = self.root / "map.json"
        def read_then_change(path):
            raw = read_bounded(path)
            self.clang.write_bytes(b"changed compiler identity before Core admission\n")
            return raw
        with (patch("hepta.hia_program_tools.read_bounded", side_effect=read_then_change),
              patch("hepta.hia_core_api.verify_core", side_effect=AssertionError("stale Core entry"))):
            code, actual = self.call(self.argv(source, "--output", str(target)))
        self.assertEqual(code, 2, actual)
        self.assertFalse(target.exists())
        self.assertIsNone(mac._SELECTED.get())

    def test_compiler_drift_after_projection_is_checked_before_publication(self):
        source, _ = self.source(simple_program())
        target = self.root / "map.json"
        original = api.verify_macos_core_with_complete_map
        def map_then_change(*args, **kwargs):
            result = original(*args, **kwargs)
            self.clang.write_bytes(b"changed compiler identity after metadata projection\n")
            return result
        with patch.object(api, "verify_macos_core_with_complete_map", side_effect=map_then_change):
            code, actual = self.call(self.argv(source, "--output", str(target)))
        self.assertEqual(code, 2, actual)
        self.assertFalse(target.exists())
        self.assertIsNone(mac._SELECTED.get())

    def test_finite_map_refusal_does_not_publish_or_leak_a_scope(self):
        source, _ = self.source(returned_loan_program())
        target = self.root / "map.json"
        with patch.object(context_maps, "MAX_MAP_BYTES", 1):
            code, actual = self.call(self.argv(source, "--output", str(target)))
        self.assertEqual(code, 2, actual)
        self.assertFalse(target.exists())
        self.assertIsNone(mac._SELECTED.get())

    def test_publication_is_noreplace_and_occurs_after_explicit_scope_closure(self):
        source, raw = self.source(simple_program())
        _, expected = self.sdk_map(raw, source)
        target = self.root / "published.json"
        original = cli.publish_json_view
        def closed_scope_publish(value, destination):
            self.assertIsNone(mac._SELECTED.get())
            self.assertEqual(value, expected)
            return original(value, destination)
        with patch.object(cli, "publish_json_view", side_effect=closed_scope_publish):
            code, actual = self.call(self.argv(source, "--output", str(target)))
        self.assertEqual(code, 0, actual)
        self.assertEqual(json.loads(target.read_bytes()), expected)
        retained = target.read_bytes()
        code, actual = self.call(self.argv(source, "--output", str(target)))
        self.assertEqual(code, 2, actual)
        self.assertEqual(target.read_bytes(), retained)

    def test_registry_and_help_declare_only_the_real_metadata_context(self):
        from hepta.hia_language_registry import language_registry
        declaration = maps.complete_source_map_profile()
        self.assertEqual(language_registry()["complete_source_maps"], declaration)
        self.assertEqual(cli.agent_capabilities()["complete_source_maps"], declaration)
        profile = declaration["explicit_context_maps"]["macos_execution_context"]
        self.assertEqual(profile["cli_context"], "macos-execution")
        self.assertEqual(profile["cli_entry"], "hia source-map --context macos-execution")
        self.assertEqual(profile["cli_required_options"], ["--macos-clang", "--macos-sdk"])
        self.assertIsNone(profile["mcp_entry"])
        self.assertIs(profile["compilation_or_execution_performed"], False)
        self.assertIs(profile["default_verify_source_with_map_accepts_selection"], False)
        output = io.StringIO()
        with redirect_stdout(output), self.assertRaises(SystemExit) as done:
            cli.hia_main(["source-map", "--help"])
        self.assertEqual(done.exception.code, 0)
        for option in ("--context", "--macos-clang", "--macos-sdk", "macos-execution"):
            self.assertIn(option, output.getvalue())
        profile["cli_required_options"].clear()
        self.assertEqual(context_maps.context_source_map_profile()["macos_execution_context"][
            "cli_required_options"], ["--macos-clang", "--macos-sdk"])


if __name__ == "__main__":
    unittest.main()
