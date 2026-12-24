"""Cross-host role separation using the original committed protocol fixtures.

These tests start real local MCP subprocesses and use real Git objects. The
fixture worker and server do not qualify a production backend or installation.
The Runtime checkout and exact commit are explicit, read-only test inputs.
"""
from __future__ import annotations

import argparse
import copy
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import hia_cross_host_preflight as cross

spec = importlib.util.spec_from_file_location("original_preflight_protocol_fixtures",
                                             ROOT / "tests/hia_candidate_preflight_integration.py")
fixtures = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fixtures)
preflight = fixtures.preflight


class CrossHostIntegration(fixtures.CandidateIntegration):
    def setUp(self):
        super().setUp()
        # The original fixture did not need its own CLI source in its Git tree.
        # The cross-host role explicitly measures that same original CLI blob.
        self.write(self.source / cross.ORIGINAL, (ROOT / cross.ORIGINAL).read_bytes())
        self.git("add", cross.ORIGINAL)
        self.git("-c", "user.name=Protocol fixture", "-c", "user.email=fixture@example.invalid",
                 "commit", "--quiet", "-m", "retain original preflight observer fixture")
        self.revision = self.git("rev-parse", "HEAD").strip()

    def subject(self, *, selected=True, pending=False, suffix=""):
        if selected:
            self.select_complete_pipeline()
        self.candidate, self.directory, self.candidate_sha = self.retained_candidate()
        self.mirror = self.root / "controller-hepta-mirror"
        subprocess.run(["git", "clone", "--quiet", "--no-local", str(self.source), str(self.mirror)],
                       check=True, timeout=30)
        self.binary = self.stdio_fixture(self.candidate["source_pair"]["installation"],
                                          pending=pending, resources=True)
        if suffix:
            self.write(self.binary, self.binary.read_bytes() + suffix.encode(), 0o700)
        self.binary_sha = preflight.sha256(self.binary.read_bytes())
        self.output = self.root / "controller-capture"
        self.common = dict(runtime_root=fixtures.RUNTIME_CHECKOUT,
            candidate_path=self.directory / "candidate.json", candidate_sha=self.candidate_sha,
            config_path=self.directory / "runtime-config.json", contract_path=self.contract_file,
            contract_sha=preflight.sha256(self.contract_file.read_bytes()), binary_sha=self.binary_sha)

    def capture(self, **overrides):
        options = dict(self.common, hepta_root=self.mirror, binary=self.binary, output=self.output, timeout=3)
        options.update(overrides)
        return cross.capture(**options)

    def join(self, **overrides):
        options = dict(self.common, hepta_root=self.source, capture_directory=self.output,
            capture_sha=preflight.sha256((self.output / "capture.json").read_bytes()),
            output=self.root / "remote-joined")
        options.update(overrides)
        return cross.join(**options)

    def change_capture_report(self, edit):
        path = self.output / "capture.json"
        value = json.loads(path.read_bytes())
        edit(value)
        self.write(path, preflight.json_bytes(value))

    def change_capture_file(self, name, edit):
        path = self.output / name
        value = json.loads(path.read_bytes())
        edit(value)
        self.write(path, preflight.json_bytes(value))
        self.change_capture_report(lambda report: report["captures"].update(
            {name: preflight.sha256(path.read_bytes())}))

    def test_recording_result_preserves_fixture_errors_without_case_timing(self):
        class SetupFailure(unittest.TestCase):
            @classmethod
            def setUpClass(cls):
                raise RuntimeError("expected class setup failure")

            def test_unreachable(self):
                self.fail("class setup failure must prevent execution")

        class TeardownFailure(unittest.TestCase):
            def test_normal_case(self):
                pass

            @classmethod
            def tearDownClass(cls):
                raise RuntimeError("expected class teardown failure")

        suite = unittest.TestSuite([SetupFailure("test_unreachable"),
                                    TeardownFailure("test_normal_case")])
        stream = io.StringIO()
        result = unittest.TextTestRunner(stream=stream, resultclass=RecordingResult).run(suite)
        self.assertFalse(result.wasSuccessful())
        self.assertEqual(result.testsRun, 1)
        self.assertEqual(len(result.errors), 2)
        self.assertEqual([row["status"] for row in result.case_records], ["error", "passed", "error"])
        self.assertIsNone(result.case_records[0]["duration_seconds"])
        self.assertGreaterEqual(result.case_records[1]["duration_seconds"], 0)
        self.assertIsNone(result.case_records[2]["duration_seconds"])
        self.assertIn("expected class setup failure", stream.getvalue())
        self.assertIn("expected class teardown failure", stream.getvalue())

    def test_capture_is_complete_but_cannot_claim_remote_source_qualification(self):
        self.subject()
        load = cross.load_original
        def local_only(*args, **kwargs):
            p, candidate, meta = load(*args, **kwargs)
            def forbidden(*_args, **_kwargs):
                raise AssertionError("capture attempted remote source/producer access")
            p.installed_pins = forbidden
            p.validate_selected_manifests = forbidden
            p.load_candidate = forbidden
            return p, candidate, meta
        with mock.patch.object(cross, "load_original", side_effect=local_only):
            report = self.capture()
        self.assertEqual(set(report), cross.CAPTURE_FIELDS)
        self.assertEqual(report["status"], "captured")
        self.assertFalse(report["source_qualified"])
        self.assertFalse(report["remote_source_verified"])
        self.assertFalse(report["outer_owner_terminal_attested"])
        self.assertFalse(report["binary_build_provenance_attested"])
        self.assertTrue(report["requires_remote_join"])
        self.assertTrue(report["close"]["normal_exit"])
        self.assertTrue(report["close"]["stdout_eof"])
        self.assertEqual(report["close"]["waits"][0]["exit_code"], 0)
        self.assertEqual(report["remote_source"], self.candidate["source"])
        self.assertNotEqual(report["local_identity"]["sources"]["hepta"]["root"],
                            report["remote_source"]["hepta"]["root"])
        self.assertEqual(set(report["captures"]), cross.FILES)
        self.assertEqual((self.directory / "candidate.json").read_bytes(), preflight.json_bytes(self.candidate))

    def test_join_replays_all_original_pages_and_preserves_original_verify_scope(self):
        self.subject()
        captured = self.capture()
        report = self.join()
        self.assertEqual(set(report), cross.JOIN_FIELDS)
        self.assertEqual(report["status"], "joined")
        self.assertTrue(report["remote_source_verified_before_and_after"])
        self.assertEqual(report["resources"], {"resource_count": 2, "reference_count": 2,
                         "total_pages": 3, "total_bytes": json.loads(
                             (self.output / "discovery-resources.json").read_bytes())["total_bytes"]})
        self.assertEqual(report["runtime_binary"], captured["runtime_binary"])
        self.assertFalse(report["installation_approved"])
        original_path = self.root / "remote-joined-original-verify/preflight.json"
        retained_path = self.root / "remote-joined/original-verify.json"
        self.assertEqual(original_path.read_bytes(), retained_path.read_bytes())
        original = json.loads(original_path.read_bytes())
        self.assertEqual(original["schema"], "hepta.hia.candidate-preflight.v3")
        self.assertFalse(original["entrypoint_observed"])
        self.assertEqual(original["evidence"]["origin"], "operator_supplied_captures")
        self.assertEqual(json.loads((self.root / "remote-joined/original-verify-stdout.json").read_bytes()), original)

    def test_plain_original_candidate_keeps_its_original_v1_verify_scope(self):
        self.subject(selected=False)
        self.capture()
        self.join()
        original = json.loads((self.root / "remote-joined/original-verify.json").read_bytes())
        self.assertEqual(original["schema"], "hepta.hia.candidate-preflight.v1")
        self.assertFalse(original["entrypoint_observed"])

    def test_wrong_binary_pin_refuses_before_start(self):
        self.subject()
        with self.assertRaises(ValueError):
            self.capture(binary_sha="0" * 64)
        self.assertFalse((self.root / "probe-started").exists())

    def test_changed_host_namespace_configuration_refuses_before_start(self):
        self.subject()
        path = self.directory / "runtime-config.json"
        config = json.loads(path.read_bytes())
        config["hosts"]["fixture"]["ssh_target"] = "a-different-fixture-host"
        self.write(path, preflight.json_bytes(config))
        with self.assertRaises(ValueError):
            self.capture()
        self.assertFalse((self.root / "probe-started").exists())

    def test_local_worker_change_hidden_from_git_status_still_refuses(self):
        self.subject()
        path = self.mirror / "hepta/hia_program_native.py"
        subprocess.run(["git", "-C", str(self.mirror), "update-index", "--assume-unchanged",
                        "hepta/hia_program_native.py"], check=True, timeout=10)
        self.write(path, b"CHANGED_SELF_OWNED_FIXTURE = True\n")
        with self.assertRaises(ValueError):
            self.capture()
        self.assertFalse((self.root / "probe-started").exists())

    def test_local_transport_bytes_must_match_the_original_git_blob(self):
        self.subject()
        path = self.mirror / preflight.TRANSPORT
        subprocess.run(["git", "-C", str(self.mirror), "update-index", "--assume-unchanged",
                        preflight.TRANSPORT], check=True, timeout=10)
        self.write(path, path.read_bytes() + b"\n# altered inert fixture\n")
        with self.assertRaises(ValueError):
            self.capture()
        self.assertFalse((self.root / "probe-started").exists())

    def test_runtime_checkout_cannot_be_substituted_by_the_worker_mirror(self):
        self.subject()
        with self.assertRaises(ValueError):
            self.capture(runtime_root=self.mirror)
        self.assertFalse((self.root / "probe-started").exists())

    def test_whole_contract_pin_refuses_before_start(self):
        self.subject()
        with self.assertRaises(ValueError):
            self.capture(contract_sha="1" * 64)
        self.assertFalse((self.root / "probe-started").exists())

    def test_existing_capture_destination_is_not_repaired_or_overwritten(self):
        self.subject()
        self.output.mkdir(mode=0o700)
        marker = self.write(self.output / "original.json", b"{}\n")
        with self.assertRaises(ValueError):
            self.capture()
        self.assertEqual(marker.read_bytes(), b"{}\n")
        self.assertFalse((self.root / "probe-started").exists())

    def test_pending_original_owner_and_arguments_are_retained_without_a_replacement(self):
        self.subject(pending=True)
        with self.assertRaises(cross.CaptureRejected) as caught:
            self.capture(timeout=1)
        report = caught.exception.report
        self.assertEqual(report["status"], "incomplete")
        self.assertEqual(report["recovery"]["tool"], "hia_describe")
        self.assertEqual(report["recovery"]["arguments"], {"section": "manifest"})
        self.assertEqual(report["recovery"]["response"]["operation"]["job_id"], "original-job")
        self.assertEqual(report["recovery"]["retry_action"], "observe_original")
        transcript = json.loads((self.output / "stdio-transcript.json").read_bytes())
        calls = [row["request"]["params"] for row in transcript
                 if row["request"]["method"] == "tools/call"]
        self.assertTrue(calls)
        self.assertTrue(all(row == {"name": "hia_describe", "arguments": {"section": "manifest"}}
                            for row in calls))
        with self.assertRaises(ValueError):
            self.join()

    def test_nonzero_real_mcp_exit_cannot_be_joined(self):
        self.subject(suffix="\nsys.exit(7)\n")
        with self.assertRaises(cross.CaptureRejected) as caught:
            self.capture()
        self.assertEqual(caught.exception.report["close"]["waits"][0]["exit_code"], 7)
        self.assertFalse(caught.exception.report["close"]["normal_exit"])
        with self.assertRaises(ValueError):
            self.join()

    def test_original_ten_second_normal_eof_timeout_is_not_renewed(self):
        self.subject(suffix="\nimport time\ntime.sleep(11)\n")
        with self.assertRaises(cross.CaptureRejected) as caught:
            self.capture()
        closed = caught.exception.report["close"]
        self.assertTrue(closed["waits"][0]["timed_out"])
        self.assertEqual(closed["waits"][0]["timeout_seconds"], 10)
        self.assertFalse(closed["normal_exit"])
        self.assertGreaterEqual(len(closed["waits"]), 2)

    def test_unconsumed_real_stdout_frame_refuses_clean_eof_claim(self):
        self.subject(suffix="\nprint('{\"jsonrpc\":\"2.0\",\"method\":\"fixture-tail\"}',flush=True)\n")
        with self.assertRaises(cross.CaptureRejected) as caught:
            self.capture()
        closed = caught.exception.report["close"]
        self.assertTrue(closed["stdout_eof"])
        self.assertGreater(closed["unconsumed_non_whitespace_bytes"], 0)
        self.assertFalse(closed["normal_exit"])

    def test_capture_cannot_self_promote_remote_source_qualification(self):
        self.subject()
        self.capture()
        self.change_capture_report(lambda value: value.update(source_qualified=True, remote_source_verified=True))
        with self.assertRaises(ValueError):
            self.join()

    def test_unknown_capture_authority_field_is_rejected(self):
        self.subject()
        self.capture()
        self.change_capture_report(lambda value: value.update(installation_approved=True))
        with self.assertRaises(ValueError):
            self.join()

    def test_join_requires_original_remote_source_root_not_controller_mirror(self):
        self.subject()
        self.capture()
        with self.assertRaises(ValueError):
            self.join(hepta_root=self.mirror)

    def test_original_remote_worker_change_after_capture_is_rejected(self):
        self.subject()
        self.capture()
        self.git("update-index", "--assume-unchanged", "hepta/hia_program_native.py")
        self.write(self.source / "hepta/hia_program_native.py", b"CHANGED_REMOTE_FIXTURE = True\n")
        with self.assertRaises(ValueError):
            self.join()

    def test_original_remote_manifest_change_after_capture_is_rejected(self):
        self.subject()
        self.capture()
        path = Path(self.candidate["worker_selection"]["options"]["complete_pipeline_source_manifest"])
        self.write(path, path.read_bytes() + b"\n")
        with self.assertRaises(ValueError):
            self.join()

    def test_rehashed_resource_missing_a_page_does_not_become_complete(self):
        self.subject()
        self.capture()
        def remove_page(value):
            row = next(row for row in value["resources"] if row["page_count"] > 1)
            row["pages"].pop()
            row["page_count"] -= 1
            value["total_pages"] -= 1
        self.change_capture_file("discovery-resources.json", remove_page)
        with self.assertRaises(ValueError):
            self.join()

    def test_rehashed_resource_without_original_transcript_page_is_rejected(self):
        self.subject()
        self.capture()
        self.change_capture_file("stdio-transcript.json", lambda rows: rows.pop())
        with self.assertRaises(ValueError):
            self.join()

    def test_rehashed_whole_tool_drift_is_not_accepted_by_the_hia_catalog(self):
        self.subject()
        self.capture()
        def change_tool(value):
            next(tool for tool in value["tools"] if tool["name"] == "host_list")["description"] = "drifted fixture"
        self.change_capture_file("native-tools.json", change_tool)
        with self.assertRaises(ValueError):
            self.join()

    def test_observer_hash_and_independent_binary_pin_are_both_required(self):
        self.subject()
        self.capture()
        with self.assertRaises(ValueError):
            self.join(binary_sha="2" * 64)
        self.change_capture_report(lambda value: value.update(observer_sha256="3" * 64))
        with self.assertRaises(ValueError):
            self.join()

    def test_invented_extra_tool_call_is_not_part_of_discovery(self):
        self.subject()
        self.capture()
        def add_call(rows):
            row = copy.deepcopy(next(row for row in rows if row["request"]["method"] == "tools/call"))
            row["request"]["params"]["name"] = "process_start"
            rows.append(row)
        self.change_capture_file("stdio-transcript.json", add_call)
        with self.assertRaises(ValueError):
            self.join()


class RecordingResult(unittest.TextTestResult):
    def startTest(self, test):
        self.active_test = test
        self.started = time.monotonic()
        super().startTest(test)

    def stopTest(self, test):
        super().stopTest(test)
        self.active_test = None
        self.started = None

    def _record(self, test, status):
        # unittest represents class/module fixture errors as synthetic holders.
        # They have no startTest event; do not reuse another case's duration.
        duration = time.monotonic() - self.started if test is self.active_test else None
        self.case_records.append({"case": test.id(), "status": status,
                                  "duration_seconds": duration})

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.case_records = []
        self.active_test = None
        self.started = None

    def addSuccess(self, test):
        self._record(test, "passed")
        super().addSuccess(test)

    def addFailure(self, test, err):
        self._record(test, "failed")
        super().addFailure(test, err)

    def addError(self, test, err):
        self._record(test, "error")
        super().addError(test, err)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime-checkout", type=Path, required=True)
    parser.add_argument("--runtime-revision", required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args(argv)
    if not re.fullmatch(r"[0-9a-f]{40}", args.runtime_revision):
        parser.error("exact immutable Runtime commit required")
    fixtures.RUNTIME_CHECKOUT = args.runtime_checkout
    fixtures.RUNTIME_REVISION = args.runtime_revision
    names = sorted(name for name in CrossHostIntegration.__dict__ if name.startswith("test_"))
    suite = unittest.TestSuite(CrossHostIntegration(name) for name in names)
    source_files = [Path(__file__), ROOT / cross.ORIGINAL, ROOT / preflight.TRANSPORT,
                    ROOT / "tools/hia_cross_host_preflight.py", Path(fixtures.__file__)]
    before = {str(path.relative_to(ROOT)): preflight.sha256(path.read_bytes()) for path in source_files}
    result = unittest.TextTestRunner(verbosity=2, resultclass=RecordingResult).run(suite)
    after = {str(path.relative_to(ROOT)): preflight.sha256(path.read_bytes()) for path in source_files}
    success = result.wasSuccessful() and result.testsRun == len(names) and not result.skipped and before == after
    report = {"schema": "hepta.hia.cross-host-preflight-role-controls.v1", "status": "PASS" if success else "FAIL",
              "runtime_commit": args.runtime_revision, "runtime_checkout": str(args.runtime_checkout),
              "tests_run": result.testsRun, "expected_tests": len(names), "skipped": len(result.skipped),
              "cases": result.case_records, "source_sha256_before": before, "source_sha256_after": after,
              "real_local_mcp_processes": success, "real_git_fixtures": success, "production_qualification": False,
              "source_pair_gate_replaced": False, "production_deployed": False}
    with args.report.open("x") as stream:
        json.dump(report, stream, sort_keys=True, indent=2)
        stream.write("\n")
    print(json.dumps({"status": report["status"], "tests_run": result.testsRun,
                      "expected_tests": len(names), "report": str(args.report)}, sort_keys=True))
    return 0 if success else 1


if __name__ == "__main__":
    raise SystemExit(main())
