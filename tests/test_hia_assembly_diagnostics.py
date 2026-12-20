"""Source-accurate hosted diagnostics and explicit, checked local edits."""
from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from hepta.hia_agent_assembly import (
    EDIT_REQUEST_SCHEMA, HIAAssemblyRejected, apply_assembly_edit, assemble_program,
    assembly_tool_capabilities,
    diagnose_assembly, diagnose_assembly_detailed, render_assembly,
)
from hepta.hia_program_runtime import execute_program


SOURCE = """hia-asm.v1 hepta.hia.program.v6 sums
exports(total)
fn total(a:u32,b:u32) -> (u64) effects() entry(entry)
block entry(a:u32,b:u32)
  a64:u64 = int.cast(a) {"mode":"wrap"}
  b64:u64 = int.cast(b) {"mode":"wrap"}
  answer:u64 = int.add.wrap(a64,b64)
  ret(answer)
end
"""
ROOT = Path(__file__).resolve().parents[1]


class DetailedAssemblyDiagnosticsTests(unittest.TestCase):
    def assert_fragment(self, source, diagnostic, fragment):
        span = diagnostic["source_span"]
        raw = source.encode("utf-8")
        self.assertEqual(raw[span["start_byte"]:span["end_byte"]].decode("utf-8"), fragment)
        self.assertEqual(diagnostic["actual"], fragment)
        self.assertEqual(diagnostic["line"], span["start_line"])
        self.assertEqual(diagnostic["column"], span["start_column"])

    def test_v1_error_object_and_string_are_unchanged(self):
        source = SOURCE.replace("answer:u64 =", "answer =")
        report = diagnose_assembly(source)
        self.assertEqual(report["schema"], "hepta.hia.assembly-diagnostic.v1")
        self.assertEqual(report["diagnostic"], {
            "code": "E_HIA_ASSEMBLY",
            "message": "E_HIA_ASSEMBLY: line 7: expected name:type for every value",
            "phase": "syntax", "line": 7,
        })
        detailed = diagnose_assembly_detailed(source)
        self.assertEqual(detailed["diagnostic"]["message"], report["diagnostic"]["message"])
        self.assert_fragment(source, detailed["diagnostic"], "answer")
        self.assertEqual(detailed["diagnostic"]["expected"], "name:type")

    def test_function_parameter_location_comes_from_header_group(self):
        source = SOURCE.replace("fn total(a:u32", "fn total(a")
        diagnostic = diagnose_assembly_detailed(source)["diagnostic"]
        self.assert_fragment(source, diagnostic, "a")
        self.assertEqual(diagnostic["context"], {
            "function": "total", "block": None, "value": None,
            "values": [], "field": "function.params",
        })
        self.assertEqual(diagnostic["location_precision"], "token")
        self.assertEqual(diagnostic["column"], 10)

    def test_argument_error_identifies_known_result_function_and_block(self):
        source = SOURCE.replace("int.add.wrap(a64,b64)", "int.add.wrap(a64,b 64)")
        report = diagnose_assembly_detailed(source)
        diagnostic = report["diagnostic"]
        self.assert_fragment(source, diagnostic, "b 64")
        self.assertEqual(diagnostic["context"], {
            "function": "total", "block": "entry", "value": "answer",
            "values": ["answer"], "field": "instruction.args",
        })
        self.assertEqual(diagnostic["expected"], "explicit ASCII name")
        self.assertEqual(report["source_sha256"], sha256(source.encode()).hexdigest())

    def test_json_error_marks_the_attribute_field_without_guessing_inner_token(self):
        source = SOURCE.replace('{"mode":"wrap"}', '{"mode":}', 1)
        diagnostic = diagnose_assembly_detailed(source)["diagnostic"]
        self.assert_fragment(source, diagnostic, '{"mode":}')
        self.assertEqual(diagnostic["location_precision"], "field")
        self.assertEqual(diagnostic["context"]["field"], "instruction.attrs")
        self.assertEqual(diagnostic["context"]["value"], "a64")
        self.assertEqual(diagnostic["expected"], "bounded strict JSON object")

    def test_utf8_byte_offsets_crlf_and_codepoint_columns_are_distinct(self):
        source = SOURCE.replace("  answer:u64 = int.add.wrap(a64,b64)",
                                "\tanswer:u64\u2003= int.add.wrap(a64,bλ)").replace("\n", "\r\n")
        diagnostic = diagnose_assembly_detailed(source)["diagnostic"]
        self.assert_fragment(source, diagnostic, "bλ")
        span = diagnostic["source_span"]
        self.assertEqual(span["end_byte"] - span["start_byte"], len("bλ".encode()))
        self.assertEqual(span["end_column"] - span["start_column"], len("bλ"))
        line = source.split("\n")[6]
        self.assertEqual(span["start_column"], line.index("bλ") + 1)
        self.assertEqual(span["start_byte"], source.encode().index("bλ".encode()))

    def test_empty_list_item_is_a_zero_width_insertion_point(self):
        source = SOURCE.replace("int.add.wrap(a64,b64)", "int.add.wrap(a64, ,b64)")
        diagnostic = diagnose_assembly_detailed(source)["diagnostic"]
        self.assert_fragment(source, diagnostic, "")
        span = diagnostic["source_span"]
        self.assertEqual(span["start_byte"], span["end_byte"])
        self.assertEqual(diagnostic["expected"], "nonempty list item")

    def test_bad_schema_marks_only_the_explicit_schema(self):
        source = SOURCE.replace("hepta.hia.program.v6", "hepta.hia.program.v5")
        diagnostic = diagnose_assembly_detailed(source)["diagnostic"]
        self.assert_fragment(source, diagnostic, "hepta.hia.program.v5")
        self.assertEqual(diagnostic["context"]["field"], "schema")
        self.assertIsNone(diagnostic["context"]["function"])
        self.assertIn("hepta.hia.program.v9", diagnostic["expected"])

    def test_missing_end_reports_eof_with_the_known_open_scope(self):
        source = SOURCE.removesuffix("end\n")
        diagnostic = diagnose_assembly_detailed(source)["diagnostic"]
        self.assert_fragment(source, diagnostic, "")
        self.assertEqual(diagnostic["source_span"]["start_byte"], len(source.encode()))
        self.assertEqual(diagnostic["context"]["function"], "total")
        self.assertEqual(diagnostic["context"]["block"], "entry")
        self.assertEqual(diagnostic["expected"], "end")
        self.assertEqual(diagnostic["location_precision"], "eof")

    def test_missing_header_gets_eof_only_in_the_opt_in_report(self):
        self.assertIsNone(diagnose_assembly("")["diagnostic"]["line"])
        diagnostic = diagnose_assembly_detailed("")["diagnostic"]
        self.assertEqual(diagnostic["source_span"], {
            "start_byte": 0, "end_byte": 0, "start_line": 1, "end_line": 1,
            "start_column": 1, "end_column": 1,
        })

    def test_semantic_error_keeps_original_code_and_no_invented_location(self):
        source = SOURCE.replace("answer:u64 =", "answer:u32 =")
        previous = diagnose_assembly(source)["diagnostic"]
        diagnostic = diagnose_assembly_detailed(source)["diagnostic"]
        self.assertEqual(diagnostic["phase"], "core_verification")
        self.assertEqual(diagnostic["code"], previous["code"])
        self.assertEqual(diagnostic["message"], previous["message"])
        for field in ("line", "column", "source_span", "location_precision", "context", "expected", "actual"):
            self.assertIsNone(diagnostic[field], field)

    def test_accepted_profiles_keep_exact_canonical_core_and_no_native_authority(self):
        for version in (6, 7, 8, 9):
            source = SOURCE.replace("hepta.hia.program.v6", f"hepta.hia.program.v{version}")
            with self.subTest(version=version):
                before = assemble_program(source)
                report = diagnose_assembly_detailed(source)
                self.assertTrue(report["accepted"])
                self.assertIsNone(report["diagnostic"])
                self.assertEqual(report["core_sha256"], before.sha256)
                self.assertEqual(render_assembly(before), source)
                self.assertEqual(assemble_program(source.encode()).canonical_bytes, before.canonical_bytes)
                for field in ("deployment_authority", "safety_certificate", "native_artifact_created"):
                    self.assertFalse(report[field])


class AssemblySourceEditTests(unittest.TestCase):
    @staticmethod
    def edit(source, start, end, replacement, digest=None):
        return apply_assembly_edit(source, expected_source_sha256=digest or sha256(source.encode()).hexdigest(),
                                   start_byte=start, end_byte=end, replacement=replacement)

    def test_explicit_formatting_edit_preserves_semantics_and_unselected_bytes(self):
        source = SOURCE.replace("\n", "\r\n")
        raw = source.encode()
        start = raw.index(b"a64:u64")
        end = start + len(b"a64:u64")
        report = self.edit(source, start, end, "a64 : u64")
        expected = raw[:start] + b"a64 : u64" + raw[end:]
        self.assertEqual(report["source"].encode(), expected)
        self.assertEqual(report["source_sha256"], sha256(expected).hexdigest())
        self.assertEqual(report["base_source_sha256"], sha256(raw).hexdigest())
        self.assertEqual(report["core_sha256"], assemble_program(source).sha256)
        self.assertEqual(render_assembly(assemble_program(report["source"])), SOURCE)
        for field in ("deployment_authority", "safety_certificate", "native_artifact_created"):
            self.assertFalse(report[field])

    def test_diagnostic_span_and_hash_support_an_explicit_syntax_repair(self):
        source = SOURCE.replace("int.add.wrap(a64,b64)", "int.add.wrap(a64,b 64)")
        diagnosis = diagnose_assembly_detailed(source)
        span = diagnosis["diagnostic"]["source_span"]
        report = self.edit(source, span["start_byte"], span["end_byte"], "b64", diagnosis["source_sha256"])
        self.assertEqual(report["source"], SOURCE)
        checked = assemble_program(report["source"])
        self.assertEqual(execute_program(checked, "total", [18, 24])["result"], 42)

    def test_changed_source_requires_a_fresh_snapshot(self):
        digest = sha256(SOURCE.encode()).hexdigest()
        changed = SOURCE.replace("v6 sums", "v6 updated_sums")
        with self.assertRaises(HIAAssemblyRejected) as caught:
            self.edit(changed, 0, 0, "", digest)
        self.assertEqual(caught.exception.code, "E_HIA_ASSEMBLY_EDIT_STALE")
        self.assertEqual(caught.exception.phase, "editing")

    def test_edit_rechecks_whole_program_and_does_not_infer_a_type_repair(self):
        start = SOURCE.encode().index(b"answer:u64")
        with self.assertRaises(HIAAssemblyRejected) as caught:
            self.edit(SOURCE, start, start + len(b"answer:u64"), "answer:u32")
        self.assertEqual(caught.exception.phase, "core_verification")

    def test_unicode_edit_boundaries_are_explicit(self):
        source = SOURCE.replace("answer:u64 =", "answer:u64\u2003=")
        start = source.encode().index("\u2003".encode())
        with self.assertRaises(HIAAssemblyRejected) as caught:
            self.edit(source, start + 1, start + 3, " ")
        self.assertEqual(caught.exception.phase, "editing")
        report = self.edit(source, start, start + 3, " ")
        self.assertEqual(report["source"], SOURCE)
        self.assertEqual(report["core_sha256"], assemble_program(SOURCE).sha256)

    def test_unordered_or_noninteger_spans_are_rejected(self):
        for start, end in ((4, 3), (-1, 0), (0, len(SOURCE.encode()) + 1), (False, 0)):
            with self.subTest(start=start, end=end), self.assertRaises(HIAAssemblyRejected) as caught:
                self.edit(SOURCE, start, end, "")
            self.assertEqual(caught.exception.phase, "editing")


class HostedAssemblyCliTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="hia-assembly-cli-")
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)
        self.source = self.folder / "source.hepta"
        self.source.write_bytes(SOURCE.encode())

    def invoke(self, *args):
        environment = {key: value for key, value in os.environ.items()
                       if not key.startswith("HEPTA_") and key != "PYTHONPATH"}
        environment.update(PYTHONDONTWRITEBYTECODE="1", PYTHON_COLORS="0", COLUMNS="80")
        return subprocess.run([sys.executable, "-B", "-m", "hepta", *map(str, args)],
                              cwd=ROOT, env=environment, capture_output=True, text=True, timeout=30)

    def edit_request(self, source, start, end, replacement):
        path = self.folder / "edit.json"
        path.write_text(json.dumps({
            "schema": EDIT_REQUEST_SCHEMA,
            "expected_source_sha256": sha256(source.encode()).hexdigest(),
            "start_byte": start, "end_byte": end, "replacement": replacement,
        }), encoding="utf-8")
        return path

    def test_default_and_explicit_v1_keep_the_original_report(self):
        for source in (SOURCE, SOURCE.replace("answer:u64 =", "answer =")):
            self.source.write_bytes(source.encode())
            expected = diagnose_assembly(source)
            for options in ((), ("--diagnostic-version", "v1")):
                with self.subTest(accepted=expected["accepted"], options=options):
                    result = self.invoke("check-assembly", self.source, *options)
                    self.assertEqual(result.returncode, 0 if expected["accepted"] else 1, result.stderr)
                    self.assertEqual(json.loads(result.stdout), expected)
                    self.assertEqual(result.stderr, "")

    def test_discovery_command_reaches_actual_v2_diagnostic(self):
        discovery = self.invoke("capabilities")
        self.assertEqual(discovery.returncode, 0, discovery.stderr)
        tools = json.loads(discovery.stdout)["authoring"]["assembly_tools"]
        self.assertEqual(tools, assembly_tool_capabilities())
        source = SOURCE.replace("int.add.wrap(a64,b64)", "int.add.wrap(a64,b 64)")
        self.source.write_bytes(source.encode())
        command = [str(self.source) if token == "<source>" else token
                   for token in tools["detailed_diagnostic"]["command"][1:]]
        result = self.invoke(*command)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(json.loads(result.stdout), diagnose_assembly_detailed(source))
        self.assertTrue(tools["detailed_diagnostic"]["hosted_only"])
        self.assertFalse(tools["native_cli_opt_in_options_supported"])

    def test_actual_v2_success_keeps_the_verified_core_hash(self):
        result = self.invoke("check-assembly", self.source, "--diagnostic-version", "v2")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), diagnose_assembly_detailed(SOURCE))

    def test_source_edit_entry_returns_verified_source_without_writing_files(self):
        source = SOURCE.replace("int.add.wrap(a64,b64)", "int.add.wrap(a64,b 64)")
        self.source.write_bytes(source.encode())
        diagnosis = self.invoke("check-assembly", self.source, "--diagnostic-version", "v2")
        span = json.loads(diagnosis.stdout)["diagnostic"]["source_span"]
        request = self.edit_request(source, span["start_byte"], span["end_byte"], "b64")
        before = {path.name: path.read_bytes() for path in self.folder.iterdir()}
        result = self.invoke("check-assembly", self.source, "--edit-request", request)
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["schema"], "hepta.hia.assembly-edit.v1")
        self.assertEqual(report["source"], SOURCE)
        self.assertEqual(report["core_sha256"], assemble_program(SOURCE).sha256)
        self.assertEqual(execute_program(assemble_program(report["source"]), "total", [18, 24])["result"], 42)
        self.assertEqual(before, {path.name: path.read_bytes() for path in self.folder.iterdir()})

    def test_stale_request_returns_nonzero_without_an_edited_source(self):
        request = self.edit_request(SOURCE, 0, 0, "")
        self.source.write_bytes(SOURCE.replace("v6 sums", "v6 changed_sums").encode())
        result = self.invoke("check-assembly", self.source, "--edit-request", request)
        self.assertEqual(result.returncode, 2, result.stderr)
        report = json.loads(result.stdout)
        self.assertFalse(report["ok"])
        self.assertIn("E_HIA_ASSEMBLY_EDIT_STALE", report["diagnostics"][0]["message"])
        self.assertNotIn("source", report)

    def test_edit_request_requires_its_exact_document_contract(self):
        request = self.folder / "edit.json"
        request.write_text(json.dumps({"schema": EDIT_REQUEST_SCHEMA, "replacement": ""}))
        result = self.invoke("check-assembly", self.source, "--edit-request", request)
        self.assertEqual(result.returncode, 2, result.stderr)
        report = json.loads(result.stdout)
        self.assertIn("E_HIA_ASSEMBLY_EDIT", report["diagnostics"][0]["message"])

    def test_hosted_options_are_mutually_exclusive(self):
        result = self.invoke("check-assembly", self.source, "--diagnostic-version", "v2",
                             "--edit-request", self.folder / "unused.json")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertIn("not allowed with argument", result.stderr)

    def test_default_help_and_frozen_native_action_inventory_are_unchanged(self):
        from hepta.cli import HIA_AGENT_ACTIONS
        from tools.generate_hia_cli_control import ACTIONS, TOKENS
        result = self.invoke("check-assembly", "--help")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout,
                         "usage: hia check-assembly [-h] input\n\n"
                         "positional arguments:\n"
                         "  input       Explicit HIA assembly or standalone Core JSON\n\n"
                         "options:\n"
                         "  -h, --help  show this help message and exit\n")
        self.assertEqual(HIA_AGENT_ACTIONS, ACTIONS)
        self.assertEqual(len(HIA_AGENT_ACTIONS), 15)
        native_options = {option for option, _ in TOKENS}
        self.assertNotIn("--diagnostic-version", native_options)
        self.assertNotIn("--edit-request", native_options)


if __name__ == "__main__":
    unittest.main()
