"""Real file-custody and pure read-job ownership controls, never native qualification."""
from __future__ import annotations

import copy
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import time
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import loaded_agent_artifacts as a
from loaded_agent_io import Capture
from loaded_agent_jobs import read_job_binding, read_report_binding
from test_loaded_agent_inputs import ArtifactInputControls
from test_loaded_agent_transport import TransportInputControls


def read_relation():
    installation = {name: a.pin(name.encode())["sha256"] for name in
                    ("worker_sha256", "backend_sha256", "catalog_sha256", "native_helpers_sha256")}
    arguments = {"catalog_sha256": installation["catalog_sha256"],
                 "artifact": {"id": "mechanical", "uri": "hia://artifacts/other", "sha256": "e" * 64},
                 "max_bytes": 65536}
    body = {"schema": "hia-agent-worker-request-v1", "tool": "hia_read", "arguments": arguments,
            "profile_sha256": "d" * 64, "catalog_sha256": installation["catalog_sha256"]}
    worker = {**body, "request_sha256": a.pin(a.canonical(body))["sha256"]}
    stdin = a.canonical(worker) + b"\n"
    env = {"LC_ALL": "C.UTF-8", "HIA_TRANSPORT_ARGUMENTS_SHA256": a.pin(a.canonical(arguments))["sha256"]}
    record = {"id": "mechanical-no-real-job", "remote_job_dir": "/mechanical-only/jobs/mechanical-no-real-job",
        "unit": "hepta-runtime-job-mechanical-no-real-job", "host": "mechanical-only",
        "executable": "/mechanical-only/worker", "args": ["--request-json-stdin"],
        "cwd": "/mechanical-only", "env_keys": sorted(env), "idempotency_key": "hia-agent-" +
        a.pin(a.canonical({"tool": "hia_read", "readonly_request_sha256": worker["request_sha256"]}))["sha256"]}
    params = {"args": record["args"], "cpu_quota_percent": 100, "cwd": record["cwd"], "env": env,
        "executable": record["executable"], "host": record["host"], "memory_max_bytes": 512 << 20,
        "nice": 0, "stdin": stdin.decode(), "timeout_seconds": 30}
    record["request_digest"] = a.pin(a.canonical(params))["sha256"]
    request = {**{key: value for key, value in params.items() if key not in ("stdin", "host")},
        "job_id": record["id"], "job_dir": record["remote_job_dir"], "unit": record["unit"],
        "request_digest": record["request_digest"], "request_fingerprint": record["request_digest"],
        "stdin_path": record["remote_job_dir"] + "/stdin.bin"}
    response = {"status": "completed", "request_id": "mechanical-not-a-public-response", "result": {"content": "only test"}}
    attempts = [{"tool": "hia_read", "arguments": arguments, "responses": [response]}]
    report = {"schema": "hia-agent-worker-report-v1", "complete": True, "tool": "hia_read",
        "request_sha256": worker["request_sha256"], "profile_sha256": worker["profile_sha256"],
        **installation, "response": response}
    return record, a.canonical(request), stdin, attempts, installation, a.canonical(report)


class ReadJobControls(unittest.TestCase):
    def test_complete_read_identity_allows_observation_but_namespace_alone_never_cancel(self):
        parts = read_relation()
        authority = read_job_binding(*parts[:5])
        self.assertFalse(authority["cancel_authorized_by_original_reply"])
        self.assertFalse(authority["namespace_difference_alone_grants_cancellation"])
        self.assertTrue(read_report_binding(parts[5], authority, parts[3], parts[4])["exact_actual_reply_matched"])

    def test_only_original_operation_reply_authorizes_that_exact_job(self):
        parts = list(read_relation())
        worker = a.strict(parts[2])
        operation = {"host": parts[0]["host"], "job_id": parts[0]["id"],
                     "request_sha256": worker["request_sha256"], "report_artifact": None}
        parts[3][0]["responses"].insert(0, {"status": "accepted", "operation": operation})
        authority = read_job_binding(*parts[:5])
        self.assertTrue(authority["cancel_authorized_by_original_reply"])
        parts[3][0]["responses"][0]["operation"]["job_id"] = "another-job"
        with self.assertRaisesRegex(ValueError, "different original native operation"):
            read_job_binding(*parts[:5])

    def test_no_ack_unknown_has_no_cancel_authority(self):
        parts = list(read_relation())
        parts[3][0]["responses"] = []
        self.assertFalse(read_job_binding(*parts[:5])["cancel_authorized_by_original_reply"])

    def test_original_readonly_key_is_hashed_identity_not_worker_digest(self):
        parts = list(read_relation())
        parts[0]["idempotency_key"] = "hia-agent-" + a.strict(parts[2])["request_sha256"]
        with self.assertRaisesRegex(ValueError, "content-addressed"):
            read_job_binding(*parts[:5])

    def test_other_read_arguments_or_mutation_are_not_owned(self):
        for poison in ("tool", "arguments"):
            with self.subTest(poison=poison):
                parts = list(read_relation())
                if poison == "tool":
                    worker = a.strict(parts[2]); worker["tool"] = "hia_adopt"
                    parts[2] = a.canonical(worker) + b"\n"
                else:
                    parts[3][0]["arguments"] = {"different": "read"}
                with self.assertRaises(ValueError):
                    read_job_binding(*parts[:5])

    def test_full_process_input_digest_is_required(self):
        parts = list(read_relation())
        request = a.strict(parts[1]); request["timeout_seconds"] += 1
        parts[1] = a.canonical(request)
        with self.assertRaisesRegex(ValueError, "full original ProcessStart"):
            read_job_binding(*parts[:5])

    def test_stdin_path_or_argument_transport_hash_cannot_be_substituted(self):
        for field in ("stdin_path", "env"):
            with self.subTest(field=field):
                parts = list(read_relation()); request = a.strict(parts[1])
                if field == "stdin_path": request[field] += ".other"
                else: request[field]["HIA_TRANSPORT_ARGUMENTS_SHA256"] = "f" * 64
                parts[1] = a.canonical(request)
                with self.assertRaises(ValueError): read_job_binding(*parts[:5])

    def test_complete_report_must_match_all_four_actual_installed_identities(self):
        for field in read_relation()[4]:
            with self.subTest(field=field):
                parts = read_relation(); authority = read_job_binding(*parts[:5])
                report = a.strict(parts[5]); report[field] = "f" * 64
                with self.assertRaises(ValueError):
                    read_report_binding(a.canonical(report), authority, parts[3], parts[4])

    def test_complete_report_must_be_the_actual_read_reply(self):
        parts = read_relation(); authority = read_job_binding(*parts[:5])
        report = a.strict(parts[5]); report["response"]["result"]["content"] = "another result"
        with self.assertRaisesRegex(ValueError, "actual readonly extractor response"):
            read_report_binding(a.canonical(report), authority, parts[3], parts[4])

    def test_actual_readonly_candidate_copy_mode_and_descriptor_are_retained(self):
        with tempfile.TemporaryDirectory(prefix="loaded-candidate-custody-", dir=HERE) as temp:
            path = Path(temp) / "candidate.o"; original = b"mechanical-only-not-an-ELF"
            path.write_bytes(original); path.chmod(0o400)
            capture = Capture(); capture.keep(path, expected=a.pin(original), mode=0o400)
            capture.unchanged()
            path.chmod(0o600)
            with self.assertRaises(ValueError): capture.unchanged()


def main():
    started = time.monotonic_ns()
    groups = (ArtifactInputControls, TransportInputControls, ReadJobControls)
    suite = unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromTestCase(group) for group in groups)
    names = [test.id() for group in suite for test in group]
    count = suite.countTestCases()
    stream = io.StringIO()
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    raw = stream.getvalue().encode(); output = HERE / "mechanical-controls-v3"
    output.mkdir(mode=0o700); (output / "unittest.log").write_bytes(raw)
    report = {"schema": "hepta.audit.loaded-agent-input-controls.v3", "scope": "MECHANICAL_INPUT_CUSTODY_ONLY",
        "passed": result.wasSuccessful() and result.testsRun == count and not result.skipped,
        "tests": names, "planned": count, "run": result.testsRun, "failures": len(result.failures),
        "errors": len(result.errors), "skipped": len(result.skipped), "elapsed_ns": time.monotonic_ns() - started,
        "actual_Agent_executed": False, "actual_ELF_loaded": False, "native_checker_executed": False,
        "real_parent_or_C2_operation_created": False, "real_native_job_cancelled": False,
        "log": a.pin(raw), "source": {p.name: a.pin(p.read_bytes()) for p in sorted(HERE.glob("*.py"))}}
    (output / "REPORT.json").write_bytes(a.canonical(report) + b"\n")
    print(stream.getvalue(), end="")
    print(json.dumps({key: report[key] for key in ("passed", "planned", "run", "failures", "errors", "skipped", "scope")}))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
