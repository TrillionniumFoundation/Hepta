"""Issuer selection controls with fixture and real benign process receipts.

Structural controls use explicit fixtures. The owner regression launches two
short Python processes through the real run_owned protocol with fixture tool
envelopes; it creates no installed Worker, native mapping or HIA target call.
"""
from __future__ import annotations
from contextlib import ExitStack
from copy import deepcopy
import importlib.util
import json
import os
import sys
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_compiler_object_service import CHILD, CompilerObjectServiceRejected, EXPORTS
from hepta.hia_program_selfhost import _read


# Load this new file without replacing the repository tools namespace. The
# original module import-custody guard remains enabled, including for tests.
spec = importlib.util.spec_from_file_location(
    "compiler_object_service_cli_test_subject", CHILD.with_name("qualify_hia_compiler_object_service.py"))
cli = importlib.util.module_from_spec(spec)
cli.__package__ = "tools"
spec.loader.exec_module(cli)


def fixture_owner():
    return {"status": "OWNED_PROCESS_COMPLETED", "returncode": 0,
        "exit_observed_before_deadline": True, "timed_out": False,
        "qualification_seconds": 45, "cleanup_seconds": 3,
        "cleanup": {"complete": True, "observed_echild": True, "leader_reaped": True,
                    "remaining_direct_children": [], "errors": []}}


def fixture_report():
    installation = {"worker_sha256": "a" * 64, "backend_sha256": "b" * 64,
                    "catalog_sha256": "c" * 64}
    pin = "d" * 64
    profile = {"schema": "hepta.audit.local-owned-module-worker-profile.v1",
        "profile": cli.module.WORKER_PROFILE, "module_manifest_sha256": pin,
        "installation": installation, "state_root": "/explicit-nonexecuted-fixture/agent-state"}
    candidate = {"kind": "program", "sha256": "1" * 64}
    emitted = {"candidate": candidate, "native_artifact": {"kind": "native", "sha256": "2" * 64},
               "build_receipt": {"kind": "build-receipt", "sha256": "3" * 64}}
    arguments = {"context": {"kind": "context", "sha256": "4" * 64}, "candidate": candidate,
        "output_kind": "object", "codegen": {"kind": "canonical"},
        "request_key": "explicit-nonexecuted-fixture-original-request"}
    tool = {"tool": "hia_emit", "arguments": arguments,
            "response": {"status": "completed", "result": emitted}, "elapsed_ns": "0"}
    body = {"schema": "hia-agent-worker-request-v1", "tool": "hia_emit", "arguments": arguments,
        "profile_sha256": cli.digest(cli.wire(profile)), "catalog_sha256": installation["catalog_sha256"]}
    request = {**body, "request_sha256": cli.digest(cli.wire(body))}
    request_raw = cli.wire(request)
    envelope = {"schema": "hia-agent-worker-report-v1", "complete": True,
        **{key: request[key] for key in ("tool", "request_sha256", "profile_sha256", "catalog_sha256")},
        "worker_sha256": installation["worker_sha256"], "backend_sha256": installation["backend_sha256"],
        "response": tool["response"]}
    response_raw = cli.wire(envelope) + b"\n"
    workers = [{"name": "installation-manifest", "directory": "worker-000"},
               {"name": "hia_emit", "directory": "worker-001"},
               {"name": "hia_emit", "directory": "worker-002", "stdin_sha256": "e" * 64},
               {"name": "hia_emit", "directory": "worker-003"}]
    for index in (1, 3):
        persisted = fixture_owner()
        returned = {**persisted, "supervisor_returncode": 0,
                    "receipt_sha256": cli.digest(cli.wire(persisted) + b"\n")}
        workers[index].update(stdin_sha256=cli.digest(request_raw), owner=returned,
                              stdout_sha256=cli.digest(response_raw))
    complete = {"source_sha256": cli.module.SOURCE_SHA, "functions": 126, "blocks": 1520,
        "operations": 8057, "all_original_function_bodies_retained": True,
        "explicit_exports_added_to_positive_input": False, "complete_compiler_object_emitted": True,
        "fresh_worker_request_replay_equal": True, "context_workload_only": True,
        "context_helper": "f66", "native_target_executions": 0, "full_compiler_execution_claimed": False,
        "compiler_entry_f0_exported": False, "implicit_scalar_exports": list(EXPORTS),
        "canonical_core_sha256": candidate["sha256"], "candidate": candidate, "emission": emitted,
        "object_sha256": emitted["native_artifact"]["sha256"],
        "borrowed_export_refusal": {"status": "rejected", "error": {
            "code": "E_HIA_TYPE", "phase": "core_verification",
            "message": "E_HIA_TYPE: public exports cannot carry resource descriptors"}}}
    scope = {"actual_installed_worker": True, "rust_mcp_exercised": False, "ssh_exercised": False,
        "generated_object_invocations": 0, "full_cold_qualification_passed": False,
        "default_selected": False, "object_only": True, "copied_state_restores_physical_custody": False,
        "local_worker_owner_seconds": 45, "frozen_context_total_wall_ms": 600000,
        "frozen_context_native_wall_ms": 10000, "native_compiler_uses_remaining_context_deadline": True,
        "cleanup_seconds": 3}
    report = {"schema": cli.ISSUER_SCHEMA, "status": cli.ISSUER_STATUS, "manifest_sha256": pin,
        "checks": {"explicit_nonexecuted_fixture_only": True}, "scope": scope,
        "local_observer_profile": profile, "installation": installation, "complete_compiler": complete,
        "tool_calls": [deepcopy(tool), deepcopy(tool)], "worker_calls": workers}
    return report, pin, request_raw, response_raw


class IssuerControls(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        for target in ("subprocess.Popen", "ctypes.CFUNCTYPE", "mmap.mmap",
                       "tools.hia_selfhost_process_owner.run_owned"):
            stack.enter_context(patch(target, side_effect=AssertionError("native/process effect forbidden")))

    def test_original_references_and_noncontiguous_workers_are_retained_without_mutation(self):
        report, pin, _, _ = fixture_report()
        before = deepcopy(report)
        subject = cli.extract_issuer(report, pin)
        self.assertEqual(subject["tool_indices"], [0, 1])
        # Discovery and an injected-field refusal are not ToolClient records.
        self.assertEqual(subject["worker_indices"], [1, 3])
        self.assertEqual(subject["references"]["candidate"], report["complete_compiler"]["candidate"])
        self.assertEqual(subject["references"]["build_receipt"],
                         report["complete_compiler"]["emission"]["build_receipt"])
        self.assertEqual(report, before)
        subject["references"]["candidate"]["sha256"] = "0" * 64
        self.assertEqual(report, before)

    def test_incomplete_wrong_pair_or_changed_complete_subject_is_rejected(self):
        original, pin, _, _ = fixture_report()
        changes = [
            (("status",), "PENDING"), (("manifest_sha256",), "0" * 64), (("checks",), {}),
            (("checks",), {"not_completed": False}),
            (("scope", "local_worker_owner_seconds"), 46),
            (("scope", "generated_object_invocations"), False),
            (("scope", "copied_state_restores_physical_custody"), True),
            (("local_observer_profile", "profile"), "different-profile"),
            (("complete_compiler", "functions"), 125),
            (("complete_compiler", "all_original_function_bodies_retained"), False),
            (("complete_compiler", "native_target_executions"), 1),
            (("complete_compiler", "compiler_entry_f0_exported"), True),
            (("complete_compiler", "implicit_scalar_exports"), ["f0"]),
            (("complete_compiler", "borrowed_export_refusal", "error", "phase"), "other"),
            (("complete_compiler", "canonical_core_sha256"), "0" * 64),
            (("complete_compiler", "object_sha256"), "0" * 64),
        ]
        for keys, value in changes:
            with self.subTest(keys=keys):
                report = deepcopy(original)
                target = report
                for key in keys[:-1]:
                    target = target[key]
                target[keys[-1]] = value
                with self.assertRaises(CompilerObjectServiceRejected):
                    cli.extract_issuer(report, pin)

    def test_replay_and_actual_worker_correspondence_cannot_be_missing_or_ambiguous(self):
        original, pin, _, _ = fixture_report()
        for mutation in (
                lambda r: r["tool_calls"][1]["arguments"].update(request_key="different-request"),
                lambda r: r["worker_calls"][3].update(stdin_sha256="0" * 64),
                lambda r: r["worker_calls"][2].update(stdin_sha256=r["worker_calls"][1]["stdin_sha256"]),
                lambda r: r["worker_calls"].pop(),
                lambda r: r["worker_calls"][0].update(name="not-installation-discovery")):
            with self.subTest(mutation=mutation):
                report = deepcopy(original)
                mutation(report)
                with self.assertRaises(CompilerObjectServiceRejected):
                    cli.extract_issuer(report, pin)

    def test_original_owner_keeps_exact_45_3_deadline_and_full_cleanup(self):
        original = fixture_owner()
        cli.check_issuer_owner(original)
        changes = [(("returncode",), True), (("returncode",), 1), (("status",), "UNKNOWN"),
                   (("exit_observed_before_deadline",), False), (("timed_out",), True),
                   (("qualification_seconds",), 45.0), (("qualification_seconds",), 46),
                   (("cleanup_seconds",), 4), (("cleanup", "complete"), False),
                   (("cleanup", "observed_echild"), False), (("cleanup", "leader_reaped"), False),
                   (("cleanup", "remaining_direct_children"), [123]),
                   (("cleanup", "errors"), ["fixture cleanup failure"])]
        for keys, value in changes:
            with self.subTest(keys=keys):
                owner = deepcopy(original)
                target = owner
                for key in keys[:-1]:
                    target = target[key]
                target[keys[-1]] = value
                with self.assertRaises(CompilerObjectServiceRejected):
                    cli.check_issuer_owner(owner)

    def test_saved_original_request_response_and_owner_are_cross_bound(self):
        report, pin, request_raw, response_raw = fixture_report()
        subject = cli.extract_issuer(report, pin)
        with tempfile.TemporaryDirectory(prefix="hia-compiler-issuer-controls-") as temporary:
            folder = Path(temporary)
            paths = []
            for index in (1, 3):
                where = folder / ("worker-%03d" % index)
                where.mkdir(mode=0o700)
                for name, raw in (("owner.json", cli.wire(fixture_owner()) + b"\n"),
                                  ("stdin.bin", request_raw), ("stdout.raw", response_raw)):
                    path = where / name
                    path.write_bytes(raw)
                    path.chmod(0o600)
                    paths.append(path)
            captures = []
            def take(path, limit):
                captured = _read(path, limit)
                captures.append((captured, limit))
                return captured.raw
            rows = cli.capture_emissions(report, subject, folder, take)
            self.assertEqual([row["worker_directory"] for row in rows], ["worker-001", "worker-003"])
            self.assertEqual(len(captures), 6)
            self.assertTrue(all(_read(item.path, limit) == item for item, limit in captures))
            for path in paths:
                with self.subTest(path=path.name, worker=path.parent.name):
                    before = path.read_bytes()
                    value = json.loads(before)
                    if path.name == "owner.json":
                        value["timed_out"] = True
                    elif path.name == "stdin.bin":
                        value["request_sha256"] = "0" * 64
                    else:
                        value["complete"] = False
                    path.write_bytes(cli.wire(value))
                    try:
                        with self.assertRaises(CompilerObjectServiceRejected):
                            cli.capture_emissions(report, subject, folder, take)
                    finally:
                        path.write_bytes(before)

    def test_original_envelope_is_checked_even_if_outer_log_digest_is_updated(self):
        report, pin, request_raw, response_raw = fixture_report()
        subject = cli.extract_issuer(report, pin)
        with tempfile.TemporaryDirectory(prefix="hia-compiler-issuer-envelope-") as temporary:
            folder = Path(temporary)
            for index in (1, 3):
                where = folder / ("worker-%03d" % index)
                where.mkdir(mode=0o700)
                data = json.loads(response_raw)
                data["backend_sha256"] = "0" * 64
                modified = cli.wire(data)
                report["worker_calls"][index]["stdout_sha256"] = cli.digest(modified)
                for name, raw in (("owner.json", cli.wire(fixture_owner()) + b"\n"),
                                  ("stdin.bin", request_raw), ("stdout.raw", modified)):
                    path = where / name
                    path.write_bytes(raw); path.chmod(0o600)
            with self.assertRaisesRegex(CompilerObjectServiceRejected, "response envelope differs"):
                cli.capture_emissions(report, subject, folder, lambda p, bound: _read(p, bound).raw)

    def test_duplicate_issuer_json_fields_are_refused(self):
        with self.assertRaisesRegex(CompilerObjectServiceRejected, "duplicate issuer record field"):
            json.loads('{"complete":false,"complete":true}', object_pairs_hook=cli.pairs)



class RealIssuerOwnerControls(unittest.TestCase):
    """Use genuine owner receipts around harmless Python, not a Worker claim."""

    @classmethod
    def setUpClass(cls):
        from tools.hia_selfhost_process_owner import run_owned
        cls.temporary = tempfile.TemporaryDirectory(prefix="hia-real-issuer-owner-")
        cls.addClassCleanup(cls.temporary.cleanup)
        cls.folder = Path(cls.temporary.name)
        cls.report, cls.pin, cls.request_raw, cls.response_raw = fixture_report()
        cls.requests = []
        for index in (1, 3):
            where = cls.folder / ("worker-%03d" % index)
            where.mkdir(mode=0o700)
            for name, raw in (("stdin.bin", cls.request_raw), ("fixture-response.bin", cls.response_raw)):
                path = where / name
                path.write_bytes(raw); path.chmod(0o600)
            command = [sys.executable, "-I", "-B", "-c",
                "import hashlib,pathlib,sys; "
                "raw=pathlib.Path(sys.argv[1]).read_bytes(); "
                "assert hashlib.sha256(raw).hexdigest()==sys.argv[2]; "
                "sys.stdout.buffer.write(pathlib.Path(sys.argv[3]).read_bytes())",
                str(where / "stdin.bin"), cli.digest(cls.request_raw),
                str(where / "fixture-response.bin")]
            explicit_env = {"PATH": os.defpath}
            returned = run_owned(command, cwd=where, env=explicit_env,
                stdout_path=where / "stdout.raw", stderr_path=where / "stderr.raw",
                receipt_path=where / "owner.json", qualification_seconds=45, cleanup_seconds=3)
            cli.check_issuer_owner(returned)
            persisted_raw = (where / "owner.json").read_bytes()
            persisted = json.loads(persisted_raw)
            request_raw = (where / "owner.json.request.json").read_bytes()
            request = json.loads(request_raw)
            assert returned["supervisor_returncode"] == 0
            assert returned["receipt_sha256"] == cli.digest(persisted_raw)
            assert set(returned) - set(persisted) == {"supervisor_returncode", "receipt_sha256"}
            assert persisted["request_sha256"] == cli.digest(request_raw)
            assert request["command"] == command and request["env"] == explicit_env
            assert request["cwd"] == str(where)
            assert request["qualification_seconds"] == 45 and request["cleanup_seconds"] == 3
            assert request["deadline_ns"] - request["started_ns"] == 45_000_000_000
            assert (where / "stdout.raw").read_bytes() == cls.response_raw
            assert (where / "stderr.raw").read_bytes() == b""
            cls.report["worker_calls"][index]["owner"] = returned
            cls.requests.append(request)
        cls.subject = cli.extract_issuer(cls.report, cls.pin)

    def capture(self, report=None):
        return cli.capture_emissions(
            self.report if report is None else report, self.subject, self.folder,
            lambda path, bound: _read(path, bound).raw)

    def test_real_owner_receipts_and_return_envelopes_bind_without_mutation(self):
        before = deepcopy(self.report)
        rows = self.capture()
        self.assertEqual([row["worker_directory"] for row in rows], ["worker-001", "worker-003"])
        for row in rows:
            raw = (self.folder / row["worker_directory"] / "owner.json").read_bytes()
            self.assertEqual(row["owner_sha256"], cli.digest(raw))
        self.assertEqual(self.report, before)

    def test_real_return_envelope_requires_exact_digest_and_integer_zero(self):
        changes = [
            lambda owner: owner.pop("receipt_sha256"),
            lambda owner: owner.update(receipt_sha256="0" * 64),
            lambda owner: owner.pop("supervisor_returncode"),
            lambda owner: owner.update(supervisor_returncode=False),
            lambda owner: owner.update(supervisor_returncode=0.0),
            lambda owner: owner.update(supervisor_returncode=1),
            lambda owner: owner.update(unexpected_owner_field=True),
            lambda owner: owner.update(request_sha256="0" * 64),
        ]
        for mutation in changes:
            with self.subTest(mutation=mutation):
                changed = deepcopy(self.report)
                mutation(changed["worker_calls"][1]["owner"])
                with self.assertRaises(CompilerObjectServiceRejected):
                    self.capture(changed)

    def test_persisted_receipt_cannot_shadow_derived_envelope_fields(self):
        path = self.folder / "worker-001/owner.json"
        original = path.read_bytes()
        for key, value in (("supervisor_returncode", 0), ("receipt_sha256", "0" * 64)):
            with self.subTest(key=key):
                modified = json.loads(original)
                modified[key] = value
                raw = cli.wire(modified)
                changed = deepcopy(self.report)
                changed["worker_calls"][1]["owner"] = {
                    **modified, "supervisor_returncode": 0, "receipt_sha256": cli.digest(raw)}
                path.write_bytes(raw)
                try:
                    with self.assertRaisesRegex(CompilerObjectServiceRejected, "return envelope differs"):
                        self.capture(changed)
                finally:
                    path.write_bytes(original)

    def test_real_receipt_still_requires_original_budget_and_complete_cleanup(self):
        path = self.folder / "worker-001/owner.json"
        original = path.read_bytes()
        changes = [("qualification_seconds", 46), ("cleanup_seconds", 4),
                   ("timed_out", True), ("returncode", True)]
        for key, value in changes + [("cleanup", {
                "complete": False, "observed_echild": False, "leader_reaped": False,
                "remaining_direct_children": [123], "errors": ["explicit negative control"]})]:
            with self.subTest(key=key):
                modified = json.loads(original)
                modified[key] = value
                raw = cli.wire(modified)
                changed = deepcopy(self.report)
                changed["worker_calls"][1]["owner"] = {
                    **modified, "supervisor_returncode": 0, "receipt_sha256": cli.digest(raw)}
                path.write_bytes(raw)
                try:
                    with self.assertRaisesRegex(CompilerObjectServiceRejected, "owner or cleanup is incomplete"):
                        self.capture(changed)
                finally:
                    path.write_bytes(original)


if __name__ == "__main__":
    unittest.main()
