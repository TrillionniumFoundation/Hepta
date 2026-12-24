"""Source rejection locations through the SDK, hosted CLI and Agent contracts.

The ordinary fixtures are invalid typed programs or syntax errors. They are
never emitted or executed. Native bridge unit checks do not claim an actual
native image; selected native CLI checks use the existing explicit fixture.
"""
from contextlib import redirect_stdout
from copy import deepcopy
from hashlib import sha256
import io
import json
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest

from jsonschema import Draft202012Validator

from hepta import cli
from hepta.hia_agent_assembly import (
    HIAAssemblyRejected, assemble_program, assemble_program_with_map,
    declared_assembly_header, diagnose_assembly, probe_assembly_header, render_assembly,
)
from hepta.hia_cli_native import CliSession
from hepta.hia_diagnostics import program_diagnostic
from hepta.hia_program import HIAProgramRejected, verify_program
from tests.test_hia_agent_native_tools import AgentToolCase
from tests import test_hia_cli_native as native_cli_tests
entry_outcome = native_cli_tests.entry_outcome
from tests.test_hia_program import b, c, f, i, m, ret
from tests.test_hia_source_map import (
    cfg_refusal_sources, duplicate_function_source, loan_refusal_sources, structural_refusal_sources,
)
from tests.test_hia_typed_workspace_installed_pipeline import no_target_processes


def core_refusal_documents():
    function = f("calculate", [("x", "u8")], ["u8"], [], [
        b("entry", [("x", "u8")], [], ret("x"))])
    duplicate = m(function, deepcopy(function))
    value = m(deepcopy(function))
    value["functions"][0]["blocks"][0]["ops"] = [c("x", "u8", 1)]
    loan = m(f("calculate", [("n", "usize")], [], ["alloc", "trap"], [
        b("entry", [("n", "usize")], [
            i("buffer.new", ["n"], [("owner", "buffer")]),
            i("borrow.read", ["owner"], [("reader", "readbuf")]),
            i("owner.drop", ["owner"], [])], ret())]))
    for name, document in (("function", duplicate), ("value", value), ("loan", loan)):
        document["schema"] = "hepta.hia.program.v9"
        yield name, document


def actual_core_refusal(document):
    """Obtain the ordinary checker error; never emit or execute the fixture."""
    with no_target_processes():
        try:
            verify_program(document)
        except HIAProgramRejected as error:
            return error
    raise AssertionError("invalid Core fixture was accepted")


def invalid_scalar_source(version=1, *, many=False, syntax=False):
    if many:
        parameters = [("p" + str(index), "u8") for index in range(16)]
        target = f("callee", parameters, ["u8"], [], [
            b("entry", parameters, [], ret("p0"))])
        function = f("calculate", parameters, ["u8"], [], [
            b("entry", parameters, [c("flag", "bool", True),
              i("call", [name for name, _ in parameters], [("answer", "u8")],
                function="callee")], ret("answer"))])
        document = m(function, target)
    else:
        function = f("calculate", [("a", "u8")], ["u8"], [], [
            b("entry", [("a", "u8")], [c("flag", "bool", True), c("one", "u8", 1),
              i("int.add.wrap", ["a", "one"], [("answer", "u8")])], ret("answer"))])
        document = m(function)
    document["schema"] = "hepta.hia.program.v9"
    for function in document["functions"]:
        function["return_loans"] = [None]
    source = render_assembly(document).replace("hia-asm.v1", "hia-asm.v" + str(version), 1)
    lines = source.splitlines()
    if syntax:
        index = next(index for index, line in enumerate(lines) if "ret(answer)" in line)
        lines[index] = lines[index].replace("ret(answer)", "ret answer")
    elif many:
        index = next(index for index, line in enumerate(lines) if "= call(" in line)
        lines[index] = lines[index].replace("p15", "flag")
    else:
        index = next(index for index, line in enumerate(lines) if "int.add.wrap" in line)
        lines[index] = lines[index].replace("one", "flag")
    # Only v2 admits comments. Both versions retain their actual grammar.
    prefix = "# 原始源码 π\r\n" if version == 2 else ""
    return (prefix + "\r\n".join(lines) + "\r\n").encode("utf-8"), index + 1 + (version == 2)


def sdk_diagnostic(source, source_name):
    result = diagnose_assembly(source, source_name=source_name)
    if result["accepted"]:
        raise AssertionError("ordinary invalid-language fixture was accepted")
    return result["diagnostic"]


def checked_span(test, source, diagnostic, line):
    test.assertEqual(diagnostic["line"], line)
    span = diagnostic["span"]
    test.assertEqual(span["line"], line)
    test.assertEqual(span["end_line"], line)
    selected = source[span["byte_start"]:span["byte_end"]].decode("utf-8")
    original = source.decode("utf-8").splitlines()[line - 1]
    test.assertEqual(selected, original[span["column"] - 1:span["end_column"] - 1])
    test.assertEqual(diagnostic["source_sha256"], sha256(source).hexdigest())


class AssemblyRejectionDiagnosticTests(unittest.TestCase):
    def test_bounded_preflight_refusals_retain_exact_source_identity_and_lf_lines(self):
        cases = (
            (b"\x00", None, None),
            (b"\xff", None, None),
            (b"# " + b"z" * 16384, 2, b"# " + b"z" * 16384),
            (b"ret(\ranswer)\r\n", 2, b"ret(\ranswer)"),
            (b"ret(answer)\r\r\n", 2, b"ret(answer)\r"),
        )
        for version in (1, 2):
            prefix = f"hia-asm.v{version} hepta.hia.program.v9 failed\r\n".encode()
            for suffix, line, span_bytes in cases:
                raw = prefix + suffix
                with self.subTest(version=version, suffix=suffix[:24]):
                    diagnostic = sdk_diagnostic(raw, "source.hia")
                    self.assertEqual(diagnostic["source_sha256"], sha256(raw).hexdigest())
                    self.assertEqual(diagnostic["source_bytes"], len(raw))
                    self.assertEqual(diagnostic["line"], line)
                    if line is None:
                        self.assertIsNone(diagnostic["span"])
                    else:
                        span = diagnostic["span"]
                        self.assertEqual(span["line"], line)
                        self.assertEqual((span["byte_start"], span["byte_end"]),
                                         (len(prefix), len(prefix) + len(span_bytes)))
                        self.assertEqual(raw[span["byte_start"]:span["byte_end"]], span_bytes)
                        self.assertEqual(span["end_column"], len(span_bytes.decode()) + 1)
                    for assembler in (assemble_program, assemble_program_with_map):
                        with self.assertRaises(HIAAssemblyRejected) as caught:
                            assembler(raw, source_name="source.hia")
                        self.assertEqual(program_diagnostic(caught.exception), diagnostic)
                    if b"\xff" not in raw:
                        self.assertEqual(sdk_diagnostic(raw.decode(), "source.hia"), diagnostic)

    def test_preflight_refusals_are_source_bound_through_check_import_verify_and_build(self):
        with tempfile.TemporaryDirectory(prefix="hia-preflight-refusal-") as temporary:
            path = Path(temporary) / "refused.hia"
            output = Path(temporary) / "never.o"
            prefix = b"hia-asm.v2 hepta.hia.program.v9 failed\r\n"
            for suffix in (b"# \xff", b"# \x00", b"ret(\ranswer)\r\n",
                           b"# " + b"x" * 16384, b"\n" * 16384):
                raw = prefix + suffix
                path.write_bytes(raw)
                expected = sdk_diagnostic(raw, str(path))
                self.assertEqual(expected["source_sha256"], sha256(raw).hexdigest())
                self.assertEqual(expected["source_bytes"], len(raw))
                for action in ("check-assembly", "import-assembly", "verify", "build"):
                    arguments = [action, str(path)]
                    if action == "build":
                        arguments += ["--output", str(output)]
                    out = io.StringIO()
                    with redirect_stdout(out):
                        code = cli._reference_hia_main(arguments)
                    result = json.loads(out.getvalue())
                    self.assertEqual(code, 1 if action == "check-assembly" else 2)
                    actual = (result["diagnostic"] if action == "check-assembly" else
                              result["diagnostics"][0])
                    self.assertEqual(actual, expected)
                    self.assertFalse(output.exists())

    def test_unterminated_eof_line_has_an_exact_zero_length_span(self):
        raw = (b"hia-asm.v1 hepta.hia.program.v9 failed\r\n"
               b"fn calculate(x:u8) -> (u8) effects() entry(start)\r\n"
               b"block start(x:u8)\r\nret(x)\r\n")
        diagnostic = sdk_diagnostic(raw, "source.hia")
        self.assertEqual(diagnostic["line"], 5)
        self.assertEqual(diagnostic["span"], {"kind": "source_line", "line": 5,
            "column": 1, "end_line": 5, "end_column": 1,
            "byte_start": len(raw), "byte_end": len(raw)})

    def test_cfg_refusals_keep_original_edge_positions_through_hosted_cli(self):
        with tempfile.TemporaryDirectory(prefix="hia-cfg-refusal-") as temporary:
            path = Path(temporary) / "refused.hia"
            for version in (1, 2):
                for case in cfg_refusal_sources(version):
                    with self.subTest(version=version, case=case["label"]):
                        path.write_bytes(case["source"])
                        expected = sdk_diagnostic(case["source"], str(path))
                        checked_span(self, case["source"], expected, case["line"])
                        for action in ("check-assembly", "import-assembly", "verify"):
                            output = io.StringIO()
                            with redirect_stdout(output):
                                code = cli._reference_hia_main([action, str(path)])
                            result = json.loads(output.getvalue())
                            self.assertEqual(code, 1 if action == "check-assembly" else 2)
                            actual = result["diagnostic"] if action == "check-assembly" else result["diagnostics"][0]
                            self.assertEqual(actual, expected)

    def test_block_value_and_loan_refusals_preserve_exact_sdk_details_in_cli(self):
        with tempfile.TemporaryDirectory(prefix="hia-local-definition-refusal-") as temporary:
            path = Path(temporary) / "refused.hia"
            for version in (1, 2):
                for case in [*structural_refusal_sources(version), *loan_refusal_sources(version)]:
                    with self.subTest(version=version, case=case["label"]):
                        path.write_bytes(case["source"])
                        expected = sdk_diagnostic(case["source"], str(path))
                        self.assertEqual(expected["code"], case["code"])
                        checked_span(self, case["source"], expected, case["line"])
                        for action in ("check-assembly", "import-assembly", "verify"):
                            output = io.StringIO()
                            with redirect_stdout(output):
                                code = cli._reference_hia_main([action, str(path)])
                            result = json.loads(output.getvalue())
                            self.assertEqual(code, 1 if action == "check-assembly" else 2)
                            actual = result["diagnostic"] if action == "check-assembly" else result["diagnostics"][0]
                            self.assertEqual(actual, expected)

    def test_same_named_function_refusals_keep_sdk_positions_through_hosted_cli(self):
        with tempfile.TemporaryDirectory(prefix="hia-repeated-function-refusal-") as temporary:
            for version in (1, 2):
                for invalid_type in (False, True):
                    source, line = duplicate_function_source(version, invalid_type=invalid_type)
                    path = Path(temporary) / "repeated.hia"
                    path.write_bytes(source)
                    expected = sdk_diagnostic(source, str(path))
                    self.assertEqual(expected["code"], "E_HIA_TYPE" if invalid_type else "E_HIA_NAME")
                    checked_span(self, source, expected, line)
                    self.assertEqual(expected["span"]["path"], "/functions/1")
                    for assemble in (assemble_program, assemble_program_with_map):
                        with self.assertRaises(HIAAssemblyRejected) as caught:
                            assemble(source, source_name=str(path))
                        self.assertEqual(program_diagnostic(caught.exception), expected)
                    for action in ("check-assembly", "import-assembly", "verify"):
                        output = io.StringIO()
                        with redirect_stdout(output):
                            code = cli._reference_hia_main([action, str(path)])
                        result = json.loads(output.getvalue())
                        self.assertEqual(code, 1 if action == "check-assembly" else 2)
                        actual = result["diagnostic"] if action == "check-assembly" else result["diagnostics"][0]
                        self.assertEqual(actual, expected)

    def test_header_probe_preserves_json_and_v1_comment_rules(self):
        from tests.test_hia_agent_entry import fixture
        document = fixture()
        canonical = render_assembly(document)
        unknown = canonical.replace("hia-asm.v1", "hia-asm.v999", 1)
        self.assertEqual(probe_assembly_header(unknown),
                         {"assembly_marked": True, "accepted_header": None})
        self.assertIsNone(declared_assembly_header(unknown))
        self.assertEqual(probe_assembly_header(canonical)["accepted_header"], "hia-asm.v1")
        commented_v1 = "# not accepted in v1\n" + canonical
        self.assertEqual(probe_assembly_header(commented_v1),
                         {"assembly_marked": True, "accepted_header": None})
        self.assertIsNone(declared_assembly_header(commented_v1))
        with self.assertRaises(HIAAssemblyRejected) as caught:
            cli._admit_program_input(commented_v1.encode())
        self.assertEqual((caught.exception.phase, caught.exception.line), ("syntax", 1))
        commented_v2 = commented_v1.replace("hia-asm.v1", "hia-asm.v2", 1)
        self.assertEqual(probe_assembly_header(commented_v2)["accepted_header"], "hia-asm.v2")
        self.assertEqual(cli._admit_program_input(commented_v2.encode()).canonical_bytes,
                         assemble_program(canonical).canonical_bytes)
        raw_json = json.dumps(document).encode()
        self.assertEqual(probe_assembly_header(raw_json),
                         {"assembly_marked": False, "accepted_header": None})
        self.assertEqual(cli._admit_program_input(raw_json).canonical_bytes,
                         assemble_program(canonical).canonical_bytes)
        self.assertFalse(probe_assembly_header(b'{"header":"hia-asm.v999"}')["assembly_marked"])

    def test_unknown_header_keeps_the_sdk_syntax_location_through_hosted_cli(self):
        from tests.test_hia_agent_entry import fixture
        source = render_assembly(fixture()).replace("hia-asm.v1", "hia-asm.v999", 1).encode()
        with tempfile.TemporaryDirectory(prefix="hia-unknown-header-") as temporary:
            path = Path(temporary) / "unknown.json"
            output = Path(temporary) / "never.o"
            path.write_bytes(source)
            expected = sdk_diagnostic(source, str(path))
            self.assertEqual((expected["code"], expected["phase"], expected["line"], expected["column"]),
                             ("E_HIA_ASSEMBLY", "syntax", 1, 1))
            self.assertEqual(expected["span"]["kind"], "source_line")
            with self.assertRaises(HIAAssemblyRejected) as caught:
                assemble_program(source, source_name=str(path))
            self.assertEqual(program_diagnostic(caught.exception), expected)
            for action in ("check-assembly", "import-assembly", "verify", "build"):
                arguments = [action, str(path)]
                if action == "build":
                    arguments += ["--output", str(output)]
                out = io.StringIO()
                with redirect_stdout(out):
                    code = cli._reference_hia_main(arguments)
                result = json.loads(out.getvalue())
                self.assertEqual(code, 1 if action == "check-assembly" else 2)
                actual = result["diagnostic"] if action == "check-assembly" else result["diagnostics"][0]
                self.assertEqual(actual, expected)
                self.assertFalse(output.exists())

    def test_sdk_exception_and_diagnose_share_exact_core_locations(self):
        for version in (1, 2):
            with self.subTest(version=version):
                source, line = invalid_scalar_source(version)
                expected = sdk_diagnostic(source, "sdk-source.hia")
                self.assertEqual(expected["code"], "E_HIA_TYPE")
                self.assertEqual(expected["phase"], "core_verification")
                self.assertTrue(expected["related"])
                checked_span(self, source, expected, line)
                for assemble in (assemble_program, assemble_program_with_map):
                    with self.assertRaises(HIAAssemblyRejected) as caught:
                        assemble(source, source_name="sdk-source.hia")
                    self.assertEqual(program_diagnostic(caught.exception), expected)
                    self.assertEqual(caught.exception.column, 3)
                    self.assertEqual(caught.exception.related_locations, expected["related"])

    def test_syntax_refusal_labels_the_known_line_without_guessing_a_token(self):
        for version in (1, 2):
            source, line = invalid_scalar_source(version, syntax=True)
            expected = sdk_diagnostic(source, "syntax-source.hia")
            self.assertEqual(expected["phase"], "syntax")
            self.assertEqual(expected["span"]["kind"], "source_line")
            self.assertEqual(expected["column"], 1)
            self.assertIsNone(expected["core_location"])
            self.assertEqual(expected["related"], [])
            checked_span(self, source, expected, line)
            with self.assertRaises(HIAAssemblyRejected) as caught:
                assemble_program(source, source_name="syntax-source.hia")
            self.assertEqual(program_diagnostic(caught.exception), expected)

    def test_hosted_check_import_and_verify_preserve_the_same_language_refusal(self):
        with tempfile.TemporaryDirectory(prefix="hia-source-refusal-") as temporary:
            folder = Path(temporary)
            for version in (1, 2):
                source, line = invalid_scalar_source(version)
                path = folder / ("input-v" + str(version) + ".hia")
                path.write_bytes(source)
                expected = sdk_diagnostic(source, str(path))
                for action in ("check-assembly", "import-assembly", "verify"):
                    destination = folder / ("output-" + str(version) + "-" + action + ".json")
                    arguments = [action, str(path)]
                    if action == "import-assembly":
                        arguments += ["--output", str(destination)]
                    out = io.StringIO()
                    with redirect_stdout(out):
                        code = cli._reference_hia_main(arguments)
                    result = json.loads(out.getvalue())
                    self.assertEqual(code, 1 if action == "check-assembly" else 2)
                    observed = result["diagnostic"] if action == "check-assembly" else result["diagnostics"][0]
                    self.assertEqual(observed, expected)
                    self.assertFalse(destination.exists())
                    checked_span(self, source, observed, line)

    def test_ordinary_driver_failures_keep_the_existing_shape(self):
        with tempfile.TemporaryDirectory(prefix="hia-missing-source-") as temporary:
            out = io.StringIO()
            with redirect_stdout(out):
                code = cli._reference_hia_main(["verify", str(Path(temporary) / "missing.hia")])
            result = json.loads(out.getvalue())
            self.assertEqual(code, 2)
            self.assertEqual(set(result["diagnostics"][0]), {"code", "message", "phase"})
            self.assertEqual(result["diagnostics"][0]["code"], "E_DRIVER")

    def test_native_bridge_binds_the_exception_to_the_existing_string_handle(self):
        source, _ = invalid_scalar_source()
        try:
            assemble_program(source)
        except HIAAssemblyRejected as refusal:
            error = refusal
        session = CliSession.__new__(CliSession)
        session.handles = [None]
        session.message_diagnostics = {}
        session.namespace = SimpleNamespace(input="native-input.hia")
        calls = []

        def formatter(message):
            calls.append(message)
            return json.dumps({"ok": False, "status": "error", "diagnostics": [
                {"code": "E_DRIVER", "message": message, "phase": "driver"}]},
                ensure_ascii=False, indent=2, sort_keys=True)

        session.owner = SimpleNamespace(driver_error=formatter)
        error_handle = session.register(error)
        string_handle = session._effect(32, error_handle, 0, 0, 0)[0]
        rendered_handle = session._effect(33, string_handle, 0, 0, 0)[0]
        result = json.loads(session.value(rendered_handle))
        self.assertEqual(result["diagnostics"], [
            program_diagnostic(error, source_name="native-input.hia")])
        self.assertEqual(calls, [str(error)])
        self.assertEqual(session.message_diagnostics, {})
        ordinary = ValueError("ordinary driver refusal")
        string_handle = session._effect(32, session.register(ordinary), 0, 0, 0)[0]
        rendered_handle = session._effect(33, string_handle, 0, 0, 0)[0]
        self.assertEqual(json.loads(session.value(rendered_handle))["diagnostics"][0],
                         {"code": "E_DRIVER", "message": str(ordinary), "phase": "driver"})


class AgentRejectionDiagnosticTests(AgentToolCase):
    def rejected_core_import(self, document):
        expected = actual_core_refusal(document)
        self.session.freeze({"schema": "hepta.hia.agent.workload.v1",
            "cases": [{"function": "calculate", "arguments": [0]}],
            "warmup_iterations": 0, "repetitions": 1})
        raw = json.dumps(document, ensure_ascii=False, indent=2).encode()
        artifact = self.service.store.put(raw, "input")
        request = self.session.arguments(change={
            "kind": "import", "format": "core-json", "source": artifact})
        with no_target_processes():
            result = self.client.call("hia_candidate", request, expected_status="rejected")
        Draft202012Validator(self.client.tools["hia_candidate"]["outputSchema"]).validate(result)
        self.assertEqual(set(result["error"]),
                         {"code", "phase", "message", "retry_action", "details_artifact"})
        self.assertEqual(result["error"]["code"], expected.code)
        self.assertEqual(result["error"]["phase"], "core_verification")
        self.assertEqual(result["error"]["message"], str(expected)[:4096])
        self.assertEqual(result["error"]["retry_action"], "correct_input")
        self.assertIsNotNone(result["error"]["details_artifact"])
        details = self.session.read_json(result["error"]["details_artifact"])
        self.assertEqual(details["schema"], "hepta.hia.core-diagnostic.v1")
        self.assertEqual(details["source_format"], "core-json")
        self.assertEqual(details["source_artifact"], artifact)
        self.assertEqual(details["source_sha256"], sha256(raw).hexdigest())
        self.assertEqual(details["source_bytes"], len(raw))
        for field in ("accepted", "native_artifact_created", "deployment_authority", "safety_certificate"):
            self.assertFalse(details[field])
        self.assertNotIn("core_sha256", details)
        diagnostic = details["diagnostic"]
        self.assertEqual(diagnostic["source_name"], artifact["uri"])
        self.assertEqual(diagnostic["source_sha256"], sha256(raw).hexdigest())
        if expected.location is None:
            for field in ("line", "column", "span"):
                self.assertIsNone(diagnostic[field])
            self.assertEqual(diagnostic["related"], [])
        else:
            self.assertEqual(diagnostic["source_mapping"]["status"], "located")
            span = diagnostic["span"]
            self.assertGreaterEqual(span["byte_start"], 0)
            self.assertLessEqual(span["byte_end"], len(raw))
            prefix = raw[:span["byte_start"]]
            self.assertEqual(span["line"], prefix.count(b"\n") + 1)
            self.assertEqual(span["column"], len(prefix.rsplit(b"\n", 1)[-1].decode()) + 1)
            self.assertEqual(diagnostic["line"], span["line"])
            self.assertEqual(diagnostic["column"], span["column"])
            json.loads(raw[span["byte_start"]:span["byte_end"]])
        related = list(diagnostic["related"])
        for reference in details["related_locations"]["pages"]:
            body = self.session.read(reference)
            self.assertLessEqual(len(body), 256 * 1024)
            page = json.loads(body)
            self.assertEqual(page["source_sha256"], sha256(raw).hexdigest())
            self.assertFalse(page["diagnostic_grants_admission"])
            related.extend(page["related"])
        self.assertEqual(details["related_locations"]["total_count"], len(related))
        self.assertTrue(details["related_locations"]["complete"])
        with no_target_processes():
            replay = self.client.call("hia_candidate", deepcopy(request), expected_status="rejected")
        self.assertEqual(replay, result)
        self.assertEqual(self.session.read_json(replay["error"]["details_artifact"]), details)
        return details, expected

    def test_core_json_preserves_actual_function_value_and_loan_contexts(self):
        for name, document in core_refusal_documents():
            with self.subTest(context=name):
                original = deepcopy(document)
                details, expected = self.rejected_core_import(document)
                self.assertEqual(details["diagnostic"]["core_location"], expected.location)
                self.assertEqual(details["diagnostic"]["core_related_values"], list(expected.related_values))
                self.assertEqual(document, original)
                self.assertTrue(details["core_related_values"]["complete"])

    def test_core_json_without_context_keeps_the_original_error_and_null_spans(self):
        document = {"schema": "unknown", "module": "unsupported", "functions": []}
        details, expected = self.rejected_core_import(document)
        self.assertIsNone(expected.location)
        self.assertIsNone(details["diagnostic"]["core_location"])
        self.assertEqual(details["diagnostic"]["core_related_values"], [])
        self.assertEqual(details["core_related_values"], {
            "inline_count": 0, "total_count": 0, "pages": [], "complete": True})

    def test_core_json_actual_live_resource_values_have_separate_bounded_pages(self):
        names = ["owner_" + str(number) for number in range(64)]
        document = m(f("calculate", [("n", "usize")], [], ["alloc", "trap"], [
            b("entry", [("n", "usize")], [
                i("buffer.new", ["n"], [(name, "buffer")]) for name in names], ret())]))
        document["schema"] = "hepta.hia.program.v9"
        details, expected = self.rejected_core_import(document)
        self.assertEqual(set(expected.related_values), set(names))
        self.assertEqual(details["core_related_values"]["inline_count"], 16)
        rows = list(details["diagnostic"]["core_related_values"])
        self.assertTrue(details["core_related_values"]["pages"])
        for reference in details["core_related_values"]["pages"]:
            raw = self.session.read(reference)
            self.assertLessEqual(len(raw), 256 * 1024)
            page = json.loads(raw)
            self.assertEqual(page["schema"], "hepta.hia.core-diagnostic-values.v1")
            self.assertEqual(page["source_sha256"], details["source_sha256"])
            self.assertFalse(page["diagnostic_grants_admission"])
            rows.extend(page["core_related_values"])
        self.assertEqual(rows, list(expected.related_values))
        self.assertEqual(details["core_related_values"]["total_count"], len(rows))

    def test_core_json_long_rejected_name_has_an_explicit_bounded_display(self):
        document = m(f("x" * 300000, [], [], [], [b("entry", [], [], ret())]))
        document["schema"] = "hepta.hia.program.v9"
        details, expected = self.rejected_core_import(document)
        self.assertEqual(len(expected.location["function"]), 300000)
        diagnostic = details["diagnostic"]
        self.assertEqual(diagnostic["core_location"]["function"], "x" * 4096)
        self.assertEqual(diagnostic["core_location_truncated_fields"], {"function": 300000})
        self.assertLessEqual(len(json.dumps(details).encode()), 256 * 1024)

    def test_core_value_serializer_preserves_order_across_multiple_pages(self):
        from hepta.hia_diagnostics import core_rejection
        # Transport fixture only; these names are not a Core-admission claim.
        names = ["v" + str(number).zfill(4) + "_" + "x" * 120 for number in range(5000)]
        error = HIAProgramRejected("value transport fixture", "E_HIA_RESOURCE",
                                   location={"function": "example", "kind": "terminator"},
                                   related_values=names)
        raw = b"{}"
        source = self.service.store.put(raw, "input")
        error.pending_core_diagnostic = core_rejection(error, raw, source_artifact=source)
        response = self.service._error("source-value-pages", error)
        Draft202012Validator(self.client.tools["hia_candidate"]["outputSchema"]).validate(response)
        details = self.session.read_json(response["error"]["details_artifact"])
        self.assertGreaterEqual(len(details["core_related_values"]["pages"]), 2)
        rows = list(details["diagnostic"]["core_related_values"])
        for reference in details["core_related_values"]["pages"]:
            body = self.session.read(reference)
            self.assertLessEqual(len(body), 256 * 1024)
            rows.extend(json.loads(body)["core_related_values"])
        self.assertEqual(rows, names)
        self.assertEqual(error.related_values, tuple(names))

    def rejected_import(self, source, version, *, arguments=None):
        self.session.freeze({"schema": "hepta.hia.agent.workload.v1",
            "cases": [{"function": "calculate", "arguments": arguments or [0]}],
            "warmup_iterations": 0, "repetitions": 1})
        artifact = self.session.artifact(source.decode("utf-8"))
        request = self.session.arguments(change={
            "kind": "import", "format": "hia-asm.v" + str(version), "source": artifact})
        result = self.client.call("hia_candidate", request, expected_status="rejected")
        Draft202012Validator(self.client.tools["hia_candidate"]["outputSchema"]).validate(result)
        self.assertEqual(len(self.client.tools), 12)
        self.assertNotIn("result", result)
        details = self.session.read_json(result["error"]["details_artifact"])
        self.assertFalse(details["accepted"])
        self.assertFalse(details["native_artifact_created"])
        self.assertFalse(details["deployment_authority"])
        self.assertEqual(details["source_artifact"], artifact)
        self.assertEqual(details["source_sha256"], artifact["sha256"])
        self.assertNotIn("core_sha256", details)
        replay = self.client.call("hia_candidate", deepcopy(request), expected_status="rejected")
        self.assertEqual(replay, result)
        self.assertEqual(self.session.read_json(replay["error"]["details_artifact"]), details)
        return result, details, sdk_diagnostic(source, artifact["uri"])

    def test_bounded_preflight_rejection_artifacts_bind_original_mcp_source(self):
        for version in (1, 2):
            prefix = f"hia-asm.v{version} hepta.hia.program.v9 failed\r\n".encode()
            for suffix in (b"# \x00", b"ret(\ranswer)\r\n", b"# " + b"z" * 16384):
                with self.subTest(version=version, suffix=suffix[:24]):
                    raw = prefix + suffix
                    result, details, expected = self.rejected_import(raw, version)
                    self.assertEqual(result["error"]["code"], expected["code"])
                    self.assertEqual(details["diagnostic"], expected)
                    self.assertTrue(details["related_locations"]["complete"])

    def test_core_refusal_details_are_readable_and_replayable_for_both_assembly_versions(self):
        for version in (1, 2):
            source, line = invalid_scalar_source(version)
            result, details, expected = self.rejected_import(source, version)
            self.assertEqual(result["error"]["code"], expected["code"])
            self.assertEqual(result["error"]["phase"], expected["phase"])
            self.assertEqual(details["diagnostic"], expected)
            self.assertTrue(details["related_locations"]["complete"])
            checked_span(self, source, details["diagnostic"], line)

    def test_cfg_refusal_details_bind_original_source_and_replay_the_same_edge(self):
        for version in (1, 2):
            for case in cfg_refusal_sources(version):
                with self.subTest(version=version, case=case["label"]):
                    result, details, expected = self.rejected_import(
                        case["source"], version, arguments=case["arguments"])
                    self.assertEqual(result["error"]["code"], case["code"])
                    self.assertEqual(details["diagnostic"], expected)
                    self.assertEqual(expected["span"]["path"], case["path"])
                    checked_span(self, case["source"], expected, case["line"])
                    self.assertTrue(details["related_locations"]["complete"])

    def test_block_value_and_loan_refusal_details_keep_all_original_positions(self):
        for version in (1, 2):
            for case in [*structural_refusal_sources(version), *loan_refusal_sources(version)]:
                with self.subTest(version=version, case=case["label"]):
                    result, details, expected = self.rejected_import(case["source"], version)
                    self.assertEqual(result["error"]["code"], case["code"])
                    self.assertEqual(details["diagnostic"], expected)
                    checked_span(self, case["source"], details["diagnostic"], case["line"])
                    self.assertEqual(details["related_locations"]["total_count"], len(expected["related"]))
                    self.assertTrue(details["related_locations"]["complete"])

    def test_same_named_function_refusal_keeps_structural_positions_in_agent_details(self):
        for version in (1, 2):
            for invalid_type in (False, True):
                source, line = duplicate_function_source(version, invalid_type=invalid_type)
                result, details, expected = self.rejected_import(source, version)
                self.assertEqual(result["error"]["code"], "E_HIA_TYPE" if invalid_type else "E_HIA_NAME")
                self.assertEqual(details["diagnostic"], expected)
                checked_span(self, source, details["diagnostic"], line)
                self.assertEqual(details["diagnostic"]["span"]["path"], "/functions/1")
                self.assertTrue(details["related_locations"]["complete"])

    def test_all_related_locations_survive_bounded_artifact_pages(self):
        source, _ = invalid_scalar_source(2, many=True)
        result, details, expected = self.rejected_import(source, 2, arguments=list(range(16)))
        self.assertEqual(result["error"]["code"], "E_HIA_CALL")
        self.assertGreater(len(expected["related"]), 16)
        self.assertEqual(details["related_locations"]["inline_count"], 16)
        rows = list(details["diagnostic"]["related"])
        self.assertTrue(details["related_locations"]["pages"])
        for reference in details["related_locations"]["pages"]:
            raw = self.session.read(reference)
            self.assertLessEqual(len(raw), 256 * 1024)
            page = json.loads(raw)
            self.assertEqual(page["source_sha256"], expected["source_sha256"])
            rows.extend(page["related"])
        self.assertEqual(rows, expected["related"])
        self.assertEqual(details["related_locations"]["total_count"], len(rows))
        self.assertTrue(details["related_locations"]["complete"])

    def test_syntax_refusal_reuses_the_same_existing_error_contract(self):
        source, line = invalid_scalar_source(2, syntax=True)
        result, details, expected = self.rejected_import(source, 2)
        self.assertEqual(result["error"]["phase"], "syntax")
        self.assertEqual(details["diagnostic"], expected)
        self.assertEqual(details["diagnostic"]["span"]["kind"], "source_line")
        checked_span(self, source, details["diagnostic"], line)


class SelectedNativeCliDiagnosticTests(unittest.TestCase):
    """Uses the existing explicit development/cold fixture and pinned runtime."""
    setUpClass = classmethod(native_cli_tests.CliNativeTests.setUpClass.__func__)
    tearDownClass = classmethod(native_cli_tests.CliNativeTests.tearDownClass.__func__)

    def test_actual_selected_native_cli_routes_unknown_headers_to_the_same_syntax_refusal(self):
        from tests.test_hia_agent_entry import fixture
        source = render_assembly(fixture()).replace("hia-asm.v1", "hia-asm.v999", 1).encode()
        path, output = self.folder / "unknown-header.json", self.folder / "never.o"
        path.write_bytes(source)
        expected = sdk_diagnostic(source, str(path))
        self.assertEqual((expected["code"], expected["phase"], expected["line"], expected["column"]),
                         ("E_HIA_ASSEMBLY", "syntax", 1, 1))
        for action in ("check-assembly", "import-assembly", "verify", "build"):
            argv = [action, str(path)]
            if action == "build":
                argv += ["--output", str(output)]
            hosted, actual = entry_outcome(argv), entry_outcome(argv, owner=self.owner)
            self.assertEqual(actual, hosted)
            self.assertEqual(actual[0], ("return", 1 if action == "check-assembly" else 2))
            result = json.loads(actual[1])
            diagnostic = result["diagnostic"] if action == "check-assembly" else result["diagnostics"][0]
            self.assertEqual(diagnostic, expected)
            self.assertFalse(output.exists())
            self.observations.append({"test": self.id(), "action": action, "version": "unknown",
                                      "status": "same_syntax_rejection", "source_sha256": sha256(source).hexdigest()})

    def test_actual_selected_native_cli_keeps_sdk_positions_on_all_rejection_actions(self):
        for version in (1, 2):
            source, _ = invalid_scalar_source(version)
            path = self.folder / ("diagnostic-v" + str(version) + ".hia")
            path.write_bytes(source)
            for action in ("check-assembly", "import-assembly", "verify"):
                argv = [action, str(path)]
                expected = entry_outcome(argv)
                actual = entry_outcome(argv, owner=self.owner)
                self.assertEqual(actual, expected)
                result = json.loads(actual[1])
                diagnostic = result["diagnostic"] if action == "check-assembly" else result["diagnostics"][0]
                self.assertEqual(diagnostic, sdk_diagnostic(source, str(path)))
                self.observations.append({"test": self.id(), "action": action, "version": version,
                                          "status": "same_language_rejection", "source_sha256": sha256(source).hexdigest()})


if __name__ == "__main__":
    unittest.main()
