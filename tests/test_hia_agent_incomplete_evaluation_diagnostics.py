"""Offline controls for incomplete-evaluation evidence retention.

Synthetic responses below are contract fixtures, never native qualification.
"""
from copy import deepcopy
from hashlib import sha1, sha256
import base64
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, call, patch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from tools import hia_agent_native_qualification as qualification
from tools import qualify_hia_agent_journal_callers as callers


def raw_json(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


class PageClient:
    def __init__(self, originals, *, page_bytes=65536):
        self.originals, self.page_bytes, self.calls = originals, page_bytes, []

    def result(self, tool, arguments):
        self.calls.append((tool, deepcopy(arguments)))
        if tool != "hia_read":
            raise AssertionError("diagnostics dispatched a non-read tool")
        ref = arguments["artifact"]
        raw = self.originals[ref["id"]]
        offset = int(arguments.get("cursor", "0"))
        body = raw[offset:offset + min(self.page_bytes, arguments["max_bytes"])]
        following = offset + len(body)
        return {"artifact": deepcopy(ref), "encoding": "base64",
                "content": base64.b64encode(body).decode("ascii"),
                "next_cursor": str(following) if following < len(raw) else None}


def diagnostic_fixture(*, page_bytes=65536, measurement=None):
    values = {
        "measurements": measurement if measurement is not None else {
            "native_runs": {"baseline": {"normal": {
                "status": "budget_exceeded", "termination_confirmed": True,
                "returncode": -9, "wall_ns": "10000000000"}}},
            "planned_workload_complete": False},
        "full_cost_ledger": {"native_child_wall_ns": "10000000000",
                            "external_costs_complete": False},
        "evaluation_receipt": {"termination_confirmed": True,
                               "planned_workload_complete": False},
    }
    originals = {name: raw_json(value) for name, value in values.items()}
    refs = {name: {"id": name, "sha256": sha256(raw).hexdigest()}
            for name, raw in originals.items()}
    evaluation = {"planned_workload_complete": False, "outcome": "budget_exceeded",
                  "termination_confirmed": True, **refs}
    client = PageClient(originals, page_bytes=page_bytes)
    return SimpleNamespace(client=client, catalog_sha256="c" * 64), evaluation, originals


def scripted_fixture(*, complete):
    session = Mock()
    session.freeze.return_value = {}
    session.import_program.side_effect = ["baseline", "candidate"]
    session.verify.side_effect = [
        {"verification_receipt": "core-proof"},
        {"checks": [{"status": "proved"}], "verification_receipt": "equivalence-proof"}]
    session.emit.side_effect = [
        {"native_artifact": "baseline-native", "build_receipt": "baseline-build"},
        {"native_artifact": "candidate-native", "build_receipt": "candidate-build"}]
    session.encoding.return_value = {"verification_receipt": "encoding-proof"}
    session.evaluate.return_value = {
        "planned_workload_complete": complete, "outcome": "improved",
        "measurements": "measurements-ref", "full_cost_ledger": "ledger-ref",
        "evaluation_receipt": "evaluation-ref"}
    session.read_json.side_effect = [{}, {"measurements": True}, {"ledger": True}]

    def result(tool, arguments):
        if tool == "hia_inspect":
            return {"view_artifact": "inspection-ref"}
        if tool == "hia_adopt":
            return {"current": {"generation": "1", "epoch": "1"},
                    "previous": {"generation": "0", "epoch": "0"}}
        if tool == "hia_rollback":
            return {"current": {"generation": "0", "epoch": "2"}}
        raise AssertionError("unexpected successful-path tool: " + tool)

    session.client.result.side_effect = result
    session.client.call.return_value = {"status": "rejected"}
    session.arguments.side_effect = lambda **fields: fields
    return session


class IncompleteEvaluationDiagnosticSourceTests(unittest.TestCase):
    def test_complete_capture_keeps_originals_and_the_original_failure_message(self):
        session, evaluation, originals = diagnostic_fixture(page_bytes=7)
        failure = qualification.incomplete_evaluation_failure(session, evaluation)
        self.assertIsInstance(failure, qualification.QualificationFailure)
        self.assertEqual(str(failure), "full u8 workload did not complete")
        diagnostic = failure.hia_evaluation_diagnostic
        self.assertEqual(diagnostic["status"], "COMPLETE")
        self.assertFalse(diagnostic["qualification_pass_claimed"])
        self.assertEqual(diagnostic["evaluation"], evaluation)
        self.assertEqual(diagnostic["evaluation_pin"]["sha256"],
                         sha256(raw_json(evaluation)).hexdigest())
        for name, raw in originals.items():
            row = diagnostic["originals"][name]
            self.assertEqual(row["status"], "COMPLETE_ISSUED_ORIGINAL")
            self.assertTrue(row["body_retained"])
            self.assertTrue(row["issued_identity_matched"])
            self.assertEqual(row["raw_utf8"].encode("utf-8"), raw)
            self.assertEqual(row["pin"], qualification._diagnostic_pin(raw))
            self.assertEqual(row["pin"]["git_blob"],
                             sha1(b"blob " + str(len(raw)).encode("ascii") + bytes((0,)) + raw).hexdigest())
        self.assertEqual({args["artifact"]["id"] for _, args in session.client.calls}, set(originals))
        for tool, args in session.client.calls:
            self.assertEqual(tool, "hia_read")
            self.assertLessEqual(args["max_bytes"], 65536)
            self.assertEqual(set(args) - {"cursor"}, {"catalog_sha256", "artifact", "max_bytes"})

    def test_successful_scripted_loop_has_no_diagnostic_reads(self):
        session = scripted_fixture(complete=True)
        with patch.object(qualification, "incomplete_evaluation_failure",
                          side_effect=AssertionError("success entered diagnostics")) as capture:
            result = qualification.scripted_loop(session, target_slot="source-control")
        capture.assert_not_called()
        self.assertTrue(result["evaluation"]["planned_workload_complete"])
        self.assertEqual(session.read_json.call_args_list,
                         [call("inspection-ref"), call("measurements-ref"), call("ledger-ref")])
        self.assertEqual([item.args[0] for item in session.client.result.call_args_list],
                         ["hia_inspect", "hia_adopt", "hia_rollback"])
        self.assertEqual(session.client.call.call_args.args[0], "hia_adopt")
        self.assertEqual(session.client.call.call_args.kwargs, {"expected_status": "rejected"})

    def test_scripted_failure_raises_the_same_exception_object(self):
        session = scripted_fixture(complete=False)
        original = qualification.QualificationFailure("full u8 workload did not complete")
        with patch.object(qualification, "incomplete_evaluation_failure", return_value=original):
            with self.assertRaises(qualification.QualificationFailure) as caught:
                qualification.scripted_loop(session)
        self.assertIs(caught.exception, original)
        self.assertEqual(session.read_json.call_count, 1)
        self.assertEqual([item.args[0] for item in session.client.result.call_args_list], ["hia_inspect"])

    def test_failed_reads_do_not_invent_original_bodies_or_zero_byte_pins(self):
        session, evaluation, _ = diagnostic_fixture()
        session.client.result = Mock(side_effect=OSError("original store unavailable"))
        failure = qualification.incomplete_evaluation_failure(session, evaluation)
        self.assertEqual(str(failure), "full u8 workload did not complete")
        self.assertEqual(failure.hia_evaluation_diagnostic["status"], "PARTIAL")
        for row in failure.hia_evaluation_diagnostic["originals"].values():
            self.assertEqual(row["status"], "READ_FAILED")
            self.assertEqual(row["pages_requested"], 1)
            self.assertEqual(row["pages_received"], 0)
            self.assertIsNone(row["accepted_prefix_sha256"])
            self.assertIsNone(row["raw_utf8"])
            self.assertIsNone(row["pin"])
            self.assertFalse(row["body_retained"])

    def test_control_signals_from_reads_and_retention_are_not_swallowed(self):
        for signal in (KeyboardInterrupt(), SystemExit(73)):
            with self.subTest(signal=type(signal).__name__):
                session, evaluation, _ = diagnostic_fixture()
                session.client.result = Mock(side_effect=signal)
                with self.assertRaises(type(signal)) as caught:
                    qualification.incomplete_evaluation_failure(session, evaluation)
                self.assertIs(caught.exception, signal)

                class InterruptingFailure:
                    @property
                    def hia_evaluation_diagnostic(self):
                        raise signal

                with self.assertRaises(type(signal)) as retained:
                    callers.retain_incomplete_diagnostic(
                        callers.new_incomplete_diagnostics(), self.id(), InterruptingFailure())
                self.assertIs(retained.exception, signal)

    def test_oversized_evaluation_has_a_pin_but_starts_no_reads(self):
        session, evaluation, _ = diagnostic_fixture()
        evaluation["oversized_fixture"] = "x" * qualification.INCOMPLETE_EVALUATION_MAX_BYTES
        diagnostic = qualification.incomplete_evaluation_failure(session, evaluation).hia_evaluation_diagnostic
        self.assertEqual(diagnostic["status"], "EVALUATION_BYTE_LIMIT")
        self.assertIsNone(diagnostic["evaluation"])
        self.assertEqual(diagnostic["evaluation_pin"]["sha256"], sha256(raw_json(evaluation)).hexdigest())
        self.assertEqual(diagnostic["originals"], {})
        self.assertEqual(session.client.calls, [])

    def test_missing_reference_is_not_an_observed_empty_original(self):
        session, evaluation, _ = diagnostic_fixture()
        del evaluation["full_cost_ledger"]
        diagnostic = qualification.incomplete_evaluation_failure(session, evaluation).hia_evaluation_diagnostic
        row = diagnostic["originals"]["full_cost_ledger"]
        self.assertEqual(row["status"], "REFERENCE_UNAVAILABLE")
        self.assertIsNone(row["pin"])
        self.assertIsNone(row["raw_utf8"])
        self.assertFalse(row["eof_observed"])
        self.assertFalse(row["body_retained"])
        self.assertNotIn("full_cost_ledger", [args["artifact"]["id"] for _, args in session.client.calls])

    def test_byte_limited_prefix_is_never_a_complete_original(self):
        session, evaluation, _ = diagnostic_fixture()
        limits = (("measurements", 16), ("full_cost_ledger", 512), ("evaluation_receipt", 512))
        with patch.object(qualification, "INCOMPLETE_ARTIFACT_LIMITS", limits):
            diagnostic = qualification.incomplete_evaluation_failure(session, evaluation).hia_evaluation_diagnostic
        row = diagnostic["originals"]["measurements"]
        self.assertEqual(row["status"], "BYTE_LIMIT")
        self.assertEqual(row["accepted_prefix_bytes"], 16)
        self.assertFalse(row["eof_observed"])
        self.assertFalse(row["body_retained"])
        self.assertIsNone(row["raw_utf8"])
        self.assertIsNone(row["pin"])
        self.assertEqual(diagnostic["originals"]["full_cost_ledger"]["status"], "COMPLETE_ISSUED_ORIGINAL")

    def test_page_bound_and_nonprogress_are_explicit(self):
        session, evaluation, _ = diagnostic_fixture(page_bytes=1)
        row, used = qualification._read_incomplete_original(session, evaluation["measurements"], 4096)
        self.assertEqual(row["status"], "PAGE_LIMIT")
        self.assertEqual(row["pages_received"], qualification.INCOMPLETE_MAX_PAGES)
        self.assertEqual(used, qualification.INCOMPLETE_MAX_PAGES)
        self.assertIsNone(row["raw_utf8"])
        self.assertFalse(row["body_retained"])
        session, evaluation, _ = diagnostic_fixture()
        original = session.client.result

        def repeated(tool, args):
            value = original(tool, {key: val for key, val in args.items() if key != "cursor"})
            value["content"] = base64.b64encode(b"x").decode("ascii")
            value["next_cursor"] = "same"
            return value

        session.client.result = repeated
        row, _ = qualification._read_incomplete_original(session, evaluation["measurements"], 4096)
        self.assertEqual(row["status"], "READ_FAILED")
        self.assertEqual(row["pages_received"], 2)
        self.assertFalse(row["body_retained"])

    def test_total_raw_bound_prevents_further_reads(self):
        session, evaluation, _ = diagnostic_fixture()
        with patch.object(qualification, "INCOMPLETE_TOTAL_RAW_BYTES", 32):
            diagnostic = qualification.incomplete_evaluation_failure(session, evaluation).hia_evaluation_diagnostic
        self.assertEqual(sum(row["accepted_prefix_bytes"] for row in diagnostic["originals"].values()), 32)
        self.assertEqual(len(session.client.calls), 1)
        for name in ("full_cost_ledger", "evaluation_receipt"):
            self.assertEqual(diagnostic["originals"][name]["status"], "BYTE_LIMIT")
            self.assertIsNone(diagnostic["originals"][name]["pin"])

    def test_digest_and_page_identity_are_required_before_retention(self):
        session, evaluation, _ = diagnostic_fixture()
        changed = deepcopy(evaluation["measurements"])
        changed["sha256"] = "0" * 64
        row, _ = qualification._read_incomplete_original(session, changed, 4096)
        self.assertEqual(row["status"], "IDENTITY_MISMATCH")
        self.assertTrue(row["eof_observed"])
        self.assertFalse(row["issued_identity_matched"])
        self.assertFalse(row["body_retained"])
        self.assertIsNone(row["raw_utf8"])
        self.assertIsNone(row["pin"])
        self.assertIsNotNone(row["accepted_prefix_sha256"])

        session, evaluation, originals = diagnostic_fixture()
        originals["measurements"] = bytes((255,))
        evaluation["measurements"]["sha256"] = sha256(originals["measurements"]).hexdigest()
        row, _ = qualification._read_incomplete_original(session, evaluation["measurements"], 4096)
        self.assertEqual(row["status"], "READ_FAILED")
        self.assertTrue(row["eof_observed"])
        self.assertTrue(row["issued_identity_matched"])
        self.assertFalse(row["body_retained"])
        self.assertIsNone(row["raw_utf8"])
        self.assertIsNone(row["pin"])
        self.assertEqual(row["accepted_prefix_sha256"], evaluation["measurements"]["sha256"])

        session, evaluation, _ = diagnostic_fixture()
        original = session.client.result

        def changed_page(tool, args):
            page = original(tool, args)
            page["artifact"] = {"id": "different", "sha256": "1" * 64}
            return page

        session.client.result = changed_page
        row, _ = qualification._read_incomplete_original(session, evaluation["measurements"], 4096)
        self.assertEqual(row["status"], "READ_FAILED")
        self.assertFalse(row["body_retained"])
        self.assertIsNone(row["pin"])

    def test_serialized_limit_includes_escaping_and_marks_body_omission(self):
        session, evaluation, _ = diagnostic_fixture(measurement={"text": "\\\n" * 5000})
        with patch.object(qualification, "INCOMPLETE_SERIALIZED_BYTES", 8192):
            diagnostic = qualification.incomplete_evaluation_failure(session, evaluation).hia_evaluation_diagnostic
        self.assertEqual(diagnostic["status"], "SERIALIZED_BYTE_LIMIT")
        self.assertLessEqual(len(raw_json(diagnostic)) + 1, 8192)
        for row in diagnostic["originals"].values():
            self.assertEqual(row["status"], "BODY_OMITTED_SERIALIZED_BYTE_LIMIT")
            self.assertIsNone(row["raw_utf8"])
            self.assertFalse(row["body_retained"])

    def test_report_keeps_an_immutable_snapshot_after_test_cleanup(self):
        session, evaluation, originals = diagnostic_fixture()
        failure = qualification.incomplete_evaluation_failure(session, evaluation)
        state = callers.new_incomplete_diagnostics()
        callers.retain_incomplete_diagnostic(state, self.id(), failure)
        failure.hia_evaluation_diagnostic["evaluation"]["outcome"] = "changed later"
        row = state["records"][0]
        self.assertEqual(row["status"], "RETAINED")
        self.assertEqual(row["diagnostic"]["evaluation"]["outcome"], "budget_exceeded")
        self.assertEqual(row["diagnostic"]["originals"]["measurements"]["raw_utf8"].encode("utf-8"),
                         originals["measurements"])
        self.assertEqual(row["diagnostic_pin"]["sha256"],
                         sha256(raw_json(row["diagnostic"]) + b"\n").hexdigest())
        self.assertLessEqual(len(callers.incomplete_diagnostics_wire(state)), callers.INCOMPLETE_REPORT_BYTES)

    def test_report_limit_counts_actual_unicode_escaping(self):
        failure = qualification.QualificationFailure("full u8 workload did not complete")
        failure.hia_evaluation_diagnostic = {"body": "雪" * 300}
        with patch.object(callers, "INCOMPLETE_REPORT_BYTES", 2048):
            state = callers.new_incomplete_diagnostics()
            callers.retain_incomplete_diagnostic(state, self.id(), failure)
            self.assertLessEqual(len(callers.incomplete_diagnostics_wire(state)), 2048)
        row = state["records"][0]
        self.assertEqual(row["status"], "REPORT_BYTE_LIMIT")
        self.assertIsNone(row["diagnostic"])
        self.assertEqual(row["diagnostic_pin"]["bytes"], len(raw_json({"body": "雪" * 300}) + b"\n"))

    def test_diagnostic_errors_do_not_replace_the_qualification_failure(self):
        session, evaluation, _ = diagnostic_fixture()
        with patch.object(qualification, "_capture_incomplete_evaluation",
                          side_effect=RuntimeError("diagnostic unavailable")):
            failure = qualification.incomplete_evaluation_failure(session, evaluation)
        self.assertEqual(str(failure), "full u8 workload did not complete")
        self.assertEqual(failure.hia_evaluation_diagnostic["status"], "CAPTURE_FAILED")
        self.assertEqual(failure.hia_evaluation_diagnostic["error_type"], "RuntimeError")
        failure.hia_evaluation_diagnostic = {"not_json": object()}
        state = callers.new_incomplete_diagnostics()
        callers.retain_incomplete_diagnostic(state, self.id(), failure)
        self.assertEqual(state["retention_failures"], 1)
        self.assertEqual(state["records"][0]["status"], "RETENTION_FAILED")
        self.assertEqual(str(failure), "full u8 workload did not complete")


if __name__ == "__main__":
    unittest.main()
