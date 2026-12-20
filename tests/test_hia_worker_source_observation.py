"""Offline rejection controls; protocol fixtures are not installation evidence."""
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest import mock

from tools import hia_worker_source_observer as O
from tools import hia_worker_source_evidence as E
from tools import hia_candidate_cross_host as X


def binding():
    return {"schema": E.REQUEST_SCHEMA, "observation_id": "offline-fixture", "phase": "before",
            "controller": {"system": "Darwin", "machine": "arm64", "runtime_root": "/fixture/controller/source",
                "runtime_tree": "1" * 40, "runtime_binary": "/fixture/controller/runtime", "runtime_binary_sha256": "2" * 64,
                "configuration_sha256": "3" * 64, "transport_sha256": E.TRANSPORT_SHA256},
            "worker": {"host": "fixture-worker", "root": "/fixture/worker/source",
                "python_executable": "/fixture/worker/python", "host_policy_sha256": "4" * 64},
            "source_pair": {"hepta_commit": "5" * 40, "runtime_commit": "6" * 40,
                "installation": {"worker_sha256": "7" * 64, "backend_sha256": "8" * 64, "catalog_sha256": "9" * 64}},
            "hepta_tree": "a" * 40, "selection": dict(zip(E.PIPELINE, (E.PROFILE, "/fixture/worker/source",
                "/fixture/worker/producer/build.json", "b" * 64, "/fixture/worker/cold.json", "c" * 64)))}


class ActualPrivateSource(unittest.TestCase):
    """Measure real files and original Git objects in an ephemeral test checkout."""
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="source-observer-offline-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.root.chmod(0o700)
        self.git("init", "--quiet")
        for name, raw, mode in (("ordinary.py", b"VALUE = 1\n", 0o644),
                ("nested/entry.py", b"print('fixture')\n", 0o755),
                ("dir.name/item", b"retained\0bytes", 0o644),
                ("dir-name", b"sorting boundary", 0o644)):
            p = self.root / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(raw)
            p.chmod(mode)
        self.git("add", ".")
        self.git("-c", "user.name=Offline control", "-c", "user.email=fixture@example.invalid",
                 "commit", "--quiet", "-m", "ephemeral observation fixture, never production")
        self.commit = self.git("rev-parse", "HEAD").strip()
        self.tree = self.git("rev-parse", "HEAD^{tree}").strip()

    def git(self, *args):
        return subprocess.check_output(["/usr/bin/git", "-C", str(self.root), *args], text=True)

    def test_actual_full_files_modes_and_original_tree_are_reconstructed(self):
        before = O.source_snapshot(self.root, self.commit, self.tree)
        self.assertEqual(before["file_count"], 4)
        self.assertEqual(before["files"]["nested/entry.py"]["mode"], "100755")
        self.assertEqual(before["files"]["nested/entry.py"]["source_mode"], "0755")
        self.assertEqual(before["tree"], O.tree_id(before["files"]))
        self.assertEqual(before, E.source(before, root=str(self.root), commit=self.commit, tree=self.tree))
        self.assertEqual(before, O.source_snapshot(self.root, self.commit, self.tree))

    def test_assume_unchanged_cannot_hide_different_actual_bytes(self):
        self.git("update-index", "--assume-unchanged", "ordinary.py")
        (self.root / "ordinary.py").write_bytes(b"VALUE = 2\n")
        with self.assertRaisesRegex(ValueError, "actual source bytes"):
            O.source_snapshot(self.root, self.commit, self.tree)

    def test_git_filemode_false_cannot_hide_executable_permission_change(self):
        self.git("config", "core.filemode", "false")
        (self.root / "ordinary.py").chmod(0o755)
        with self.assertRaisesRegex(ValueError, "actual source bytes or executable mode"):
            O.source_snapshot(self.root, self.commit, self.tree)

    def test_wrong_commit_tree_and_root_refuse_without_substitution(self):
        for root, commit, tree in ((self.root, "0" * 40, self.tree),
                                  (self.root, self.commit, "0" * 40),
                                  (self.root / "nested", self.commit, self.tree)):
            with self.subTest(root=root, commit=commit, tree=tree), self.assertRaises(ValueError):
                O.source_snapshot(root, commit, tree)

    def test_dirty_or_untracked_source_is_rejected(self):
        (self.root / "new.py").write_bytes(b"untracked")
        with self.assertRaisesRegex(ValueError, "dirty"):
            O.source_snapshot(self.root, self.commit, self.tree)

    def test_symlink_ancestor_hardlink_fifo_and_other_writes_refuse(self):
        original = self.root / "ordinary.py"
        hard = self.root / "hard"
        os.link(original, hard)
        with self.assertRaisesRegex(ValueError, "single-link"):
            O.snapshot(original)
        hard.unlink()
        link = self.root / "link"
        link.symlink_to(self.root / "nested", target_is_directory=True)
        with self.assertRaises(OSError):
            O.snapshot(link / "entry.py")
        fifo = self.root / "fifo"
        os.mkfifo(fifo)
        with self.assertRaisesRegex(ValueError, "ordinary"):
            O.snapshot(fifo)
        original.chmod(0o666)
        with self.assertRaisesRegex(ValueError, "trusted"):
            O.snapshot(original)

    def test_changed_descriptor_metadata_refuses(self):
        actual = O.os.fstat
        calls = 0
        def changed(fd):
            nonlocal calls
            value = actual(fd)
            calls += 1
            if calls == 2:
                class Altered:
                    def __getattr__(self, name):
                        return getattr(value, name) + (1 if name == "st_mtime_ns" else 0)
                return Altered()
            return value
        with mock.patch.object(O.os, "fstat", side_effect=changed), self.assertRaisesRegex(ValueError, "changed"):
            O.snapshot(self.root / "ordinary.py")

    def test_reconstructed_tree_rejects_omission_substitution_and_collision(self):
        observed = O.source_snapshot(self.root, self.commit, self.tree)
        for mutate in (
            lambda d: d["files"].pop("ordinary.py"),
            lambda d: d["files"]["ordinary.py"].update(git_blob="0" * 40),
            lambda d: d["files"].update({"nested": dict(d["files"]["ordinary.py"])}),
        ):
            broken = copy.deepcopy(observed)
            mutate(broken)
            broken["files_sha256"] = E.sha(E.canonical(broken["files"]))
            broken["file_count"] = len(broken["files"])
            broken["total_bytes"] = sum(row["size"] for row in broken["files"].values())
            with self.assertRaises(ValueError):
                E.source(broken, root=str(self.root), commit=self.commit, tree=self.tree)


class BindingAndByteBoundary(unittest.TestCase):
    def test_fixed_payload_request_and_original_owner_digest(self):
        raw = (Path(O.__file__)).read_bytes()
        request = E.process_request(binding(), raw)
        self.assertEqual(request["args"][:3], ["-I", "-B", "-"])
        self.assertEqual(request["timeout_seconds"], 120)
        self.assertEqual(request["memory_max_bytes"], 1024 ** 3)
        self.assertEqual(request["stdin"].encode(), raw)
        changed = copy.deepcopy(request)
        changed["idempotency_key"] += "-changed"
        self.assertEqual(E.request_digest(request), E.request_digest(changed))
        for field, value in (("host", "another"), ("stdin", "replacement"), ("timeout_seconds", 121)):
            changed = copy.deepcopy(request)
            changed[field] = value
            self.assertNotEqual(E.request_digest(request), E.request_digest(changed))

    def test_observer_and_verifier_reject_same_binding_substitutions(self):
        for mutate in (
            lambda b: b.update(schema="hepta.hia.unified-candidate.v3"),
            lambda b: b["worker"].update(root="/fixture/controller/source"),
            lambda b: b["worker"].update(host="uncfg/host"),
            lambda b: b["controller"].update(runtime_binary_sha256="0" * 63),
            lambda b: b["source_pair"].update(runtime_commit="main"),
            lambda b: b["selection"].update(complete_pipeline_source_cold_report="/tmp/../cold"),
            lambda b: b.update(phase="retry"),
            lambda b: b.update(command="unreviewed"),
        ):
            value = binding()
            mutate(value)
            for validate in (O.validate_request, E.validate_binding):
                with self.subTest(mutate=mutate, validator=validate.__name__), self.assertRaises(ValueError):
                    validate(value)

    def test_nonreviewed_payload_cannot_become_an_observation(self):
        with self.assertRaisesRegex(ValueError, "reviewed read-only"):
            E.process_request(binding(), b"print('pretend observation')")

    def test_lossless_read_requires_canonical_hex_progress_size_and_eof(self):
        base = {"offset": 0, "next_offset": 2, "size": 2, "eof": True, "bytes_hex": "00ff"}
        self.assertEqual(E.page(base, "stdout", 0, 2), b"\0\xff")
        for field, value in (("offset", 1), ("next_offset", 1), ("size", 3), ("eof", False),
                             ("bytes_hex", "00FF"), ("bytes_hex", "00f"), ("offset", False)):
            row = {**base, field: value}
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                E.page(row, "stdout", 0, 2)
        with self.assertRaises(ValueError):
            E.page({"offset": 0, "next_offset": 0, "size": 1, "eof": False, "bytes_hex": ""}, "stdout", 0, 1)

    def test_missing_duplicate_or_nonfinite_json_is_not_retained_evidence(self):
        for raw in (b'{"a":1,"a":2}', b'{"a":NaN}', b'{"a":1e10000}'):
            for decoder in (O.decode, E.decode):
                with self.assertRaises(ValueError):
                    decoder(raw)

    def test_legacy_state_success_is_insufficient_without_all_original_terminal_fields(self):
        base = terminal_fixture()
        E.terminal(base, "offline-original")
        for key in ("launch_nonce", "terminal_publication_confirmed", "terminal_publication_protocol",
                    "output_complete", "output_durable", "log_synced", "log_errors", "log_truncated", "log_bytes"):
            value = copy.deepcopy(base)
            del value[key]
            with self.subTest(key=key), self.assertRaises(ValueError):
                E.terminal(value, "offline-original")
        for key, value in (("exit_code", False), ("terminal_publication_protocol", True),
                           ("launch_nonce", "A" * 32), ("cancelled", True), ("timed_out", True)):
            with self.subTest(key=key), self.assertRaises(ValueError):
                E.terminal({**base, key: value}, "offline-original")


def terminal_fixture(stdout=0):
    return {"job_id": "offline-original", "state": "succeeded", "exit_code": 0,
            "timed_out": False, "cancelled": False, "output_complete": True, "output_durable": True,
            "terminal_publication_confirmed": True, "terminal_publication_protocol": 1,
            "launch_nonce": "d" * 32, "audit_recorded": True,
            "log_bytes": {"stdout": {"seen": stdout, "stored": stdout}, "stderr": {"seen": 0, "stored": 0}},
            "log_errors": {"stdout": None, "stderr": None}, "log_synced": {"stdout": True, "stderr": True},
            "log_truncated": {"stdout": False, "stderr": False}}


class OriginalRPCBoundary(unittest.TestCase):
    def record(self, *, request_id=1, response_id=1, tool="process_status", arguments=None, data=None):
        arguments = arguments or {"host": "fixture-worker", "job_id": "offline-original"}
        data = data or terminal_fixture()
        return {"request": {"jsonrpc": "2.0", "id": request_id, "method": "tools/call",
                            "params": {"name": tool, "arguments": arguments}},
                "response": {"jsonrpc": "2.0", "id": response_id,
                             "result": {"content": [{"type": "text", "text": json.dumps(data)}]}}}

    def test_exact_original_rpc_can_be_parsed_without_granting_qualification(self):
        record = self.record()
        self.assertEqual(E.rpc_result(record, "process_status", record["request"]["params"]["arguments"]), terminal_fixture())

    def test_wrong_rpc_id_type_arguments_or_ambiguous_domain_refuse(self):
        for record in (self.record(response_id="1"), self.record(response_id=True), self.record(response_id=2),
                       self.record(tool="process_start"), self.record(arguments={"host": "another", "job_id": "offline-original"})):
            with self.assertRaises(ValueError):
                E.rpc_result(record, "process_status", {"host": "fixture-worker", "job_id": "offline-original"})
        record = self.record()
        record["response"]["result"]["structuredContent"] = {"state": "failed"}
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            E.rpc_result(record, "process_status", record["request"]["params"]["arguments"])

    def test_rpc_or_tool_errors_never_become_source_success(self):
        for mutation in (lambda r: r["response"].update(error={"code": -32000}),
                         lambda r: r["response"]["result"].update(isError=True)):
            record = self.record()
            mutation(record)
            with self.assertRaises(ValueError):
                E.rpc_result(record, "process_status", record["request"]["params"]["arguments"])


def owner_protocol_fixture():
    """Lower-layer wire fixture; report validation is never a product receipt."""
    bound = binding()
    payload = Path(O.__file__).read_bytes()
    request = E.process_request(bound, payload)
    digest = E.request_digest(request)
    started = {"job": {"id": "offline-original", "host": request["host"], "request_digest": digest,
                        "idempotency_key": request["idempotency_key"], "executable": request["executable"],
                        "args": request["args"], "cwd": request["cwd"], "execution_mode": "operator",
                        "launch_state": "launched"}, "launch": {"backend": "systemd", "ok": True},
               "reused": False, "local_record_pending": False, "audit_recorded": True}
    counter = 0
    def rpc(tool, args, result):
        nonlocal counter
        counter += 1
        return {"request": {"jsonrpc": "2.0", "id": counter, "method": "tools/call",
                            "params": {"name": tool, "arguments": copy.deepcopy(args)}},
                "response": {"jsonrpc": "2.0", "id": counter,
                             "result": {"content": [{"type": "text", "text": json.dumps(result)}]}}}
    ref = {"host": request["host"], "job_id": "offline-original"}
    output = b'{"offline_protocol_fixture":true}'
    final = terminal_fixture(len(output))
    page = {"job_id": "offline-original", "audit_recorded": True,
            "stdout": {"offset": 0, "next_offset": len(output), "size": len(output), "eof": True, "bytes_hex": output.hex()},
            "stderr": {"offset": 0, "next_offset": 0, "size": 0, "eof": True, "bytes_hex": ""}}
    value = {"schema": E.SCHEMA, "request": request, "request_digest": digest,
             "start": rpc("process_start", request, started), "statuses": [],
             "terminal_before": rpc("process_status", ref, final),
             "pages": [rpc("process_read", {**ref, "stdout_offset": 0, "stderr_offset": 0, "limit": E.PAGE_BYTES}, page)],
             "terminal_after": rpc("process_status", ref, final),
             "stdout_sha256": E.sha(output), "stderr_sha256": E.sha(b"")}
    return value, bound, payload


class OwnerChainBoundary(unittest.TestCase):
    def rewrite(self, record, **changes):
        raw = record["response"]["result"]["content"][0]
        value = json.loads(raw["text"])
        value.update(changes)
        raw["text"] = json.dumps(value)

    def test_complete_owner_wire_reaches_separate_report_validation(self):
        value, bound, payload = owner_protocol_fixture()
        with mock.patch.object(E, "report", side_effect=ValueError("offline report is not product evidence")) as validate:
            with self.assertRaisesRegex(ValueError, "not product evidence"):
                E.verify(value, bound, payload)
        validate.assert_called_once_with({"offline_protocol_fixture": True}, bound)

    def test_different_host_config_source_phase_or_runtime_binary_cannot_rebind_owner(self):
        value, bound, payload = owner_protocol_fixture()
        for mutate in (lambda b: b["worker"].update(host="another-configured-host"),
                       lambda b: b["controller"].update(configuration_sha256="d" * 64),
                       lambda b: b["controller"].update(runtime_binary_sha256="d" * 64),
                       lambda b: b["source_pair"].update(hepta_commit="d" * 40),
                       lambda b: b.update(phase="after")):
            changed = copy.deepcopy(bound)
            mutate(changed)
            with self.assertRaisesRegex(ValueError, "request differs"):
                E.verify(value, changed, payload)

    def test_reused_or_unknown_launch_does_not_become_fresh_source_observation(self):
        for mode in ("reused", "unknown", "detached"):
            value, bound, payload = owner_protocol_fixture()
            record = value["start"]["response"]["result"]["content"][0]
            started = json.loads(record["text"])
            if mode == "reused":
                started["reused"] = True
            elif mode == "unknown":
                started["job"]["launch_state"] = "launch_unknown"
            else:
                started["launch"]["backend"] = "detached"
            record["text"] = json.dumps(started)
            with self.subTest(mode=mode), self.assertRaisesRegex(ValueError, "fresh original"):
                E.verify(value, bound, payload)

    def test_request_digest_changed_page_owner_and_final_nonce_are_refused(self):
        for mode in ("digest", "page_job", "nonce", "truncated"):
            value, bound, payload = owner_protocol_fixture()
            if mode == "digest":
                value["request_digest"] = "d" * 64
            elif mode == "page_job":
                self.rewrite(value["pages"][0], job_id="replacement")
            elif mode == "nonce":
                self.rewrite(value["terminal_after"], launch_nonce="e" * 32)
            else:
                self.rewrite(value["terminal_before"], log_truncated={"stdout": True, "stderr": False})
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                E.verify(value, bound, payload)

    def test_missing_replayed_or_skipped_byte_pages_refuse(self):
        for mode in ("missing", "duplicate", "skip"):
            value, bound, payload = owner_protocol_fixture()
            if mode == "missing":
                value["pages"] = []
            elif mode == "duplicate":
                value["pages"] *= 2
            else:
                value["pages"][0]["request"]["params"]["arguments"]["stdout_offset"] = 1
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                E.verify(value, bound, payload)

    def test_no_operator_wire_fixture_can_pass_as_a_source_report(self):
        value, bound, payload = owner_protocol_fixture()
        with self.assertRaisesRegex(ValueError, "source report required"):
            E.verify(value, bound, payload)

    def test_unknown_unaudited_weak_or_changed_intermediate_terminal_refuses(self):
        for mode in ("unknown", "missing", "unaudited", "weak", "other_nonce"):
            value, bound, payload = owner_protocol_fixture()
            row = copy.deepcopy(value["terminal_before"])
            raw = row["response"]["result"]["content"][0]
            status = json.loads(raw["text"])
            if mode == "unknown":
                status["state"] = "unknown"
            elif mode == "missing":
                status.pop("state")
            elif mode == "unaudited":
                status["audit_recorded"] = False
            elif mode == "weak":
                status.pop("output_durable")
            else:
                status["launch_nonce"] = "e" * 32
            raw["text"] = json.dumps(status)
            value["statuses"] = [row]
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                E.verify(value, bound, payload)


class MemoryRetention:
    def __init__(self):
        self.records = {}
    def write(self, name, raw):
        if name in self.records:
            raise AssertionError("record overwrite")
        self.records[name] = json.loads(raw)
        return Path("/offline-private-evidence") / name


class ScriptedOwnerClient:
    def __init__(self, records):
        self.records = list(records)
        self.protocol_records = []
        self.calls = []
    def rpc(self, method, params, *, deadline):
        self.calls.append(copy.deepcopy(params))
        if not self.records:
            raise AssertionError("unexpected additional owner call")
        item = self.records.pop(0)
        if isinstance(item, BaseException):
            raise item
        if item["request"]["params"] != params:
            raise AssertionError("scripted fixture request differs")
        self.protocol_records.append(copy.deepcopy(item))
        return item["response"]["result"]


class UnknownNeverRelaunches(unittest.TestCase):
    def test_lost_start_reply_keeps_exact_request_and_never_starts_again(self):
        value, bound, payload = owner_protocol_fixture()
        client, retained = ScriptedOwnerClient([TimeoutError("original reply lost")]), MemoryRetention()
        with self.assertRaises(X.IncompleteSource) as caught:
            X.owner_observation(client, bound, payload, E, retained)
        self.assertEqual([row["name"] for row in client.calls], ["process_start"])
        self.assertIsNone(caught.exception.recovery["job_id"])
        self.assertEqual(caught.exception.recovery["request_digest"], value["request_digest"])
        self.assertFalse(caught.exception.recovery["replacement_launch_authorized"])
        partial = retained.records["source-before-partial.json"]
        self.assertEqual(partial["original"]["request"], value["request"])

    def test_unknown_start_keeps_original_job_and_has_no_fallback(self):
        value, bound, payload = owner_protocol_fixture()
        original = value["start"]["response"]["result"]["content"][0]
        changed = json.loads(original["text"])
        changed["job"]["launch_state"] = "launch_unknown"
        original["text"] = json.dumps(changed)
        client, retained = ScriptedOwnerClient([value["start"]]), MemoryRetention()
        with self.assertRaises(X.IncompleteSource) as caught:
            X.owner_observation(client, bound, payload, E, retained)
        self.assertEqual(len(client.calls), 1)
        self.assertEqual(caught.exception.recovery["job_id"], "offline-original")

    def test_failed_page_preserves_original_offset_and_never_retries(self):
        value, bound, payload = owner_protocol_fixture()
        client = ScriptedOwnerClient([value["start"], value["terminal_before"], TimeoutError("page transport unknown")])
        retained = MemoryRetention()
        with self.assertRaises(X.IncompleteSource) as caught:
            X.owner_observation(client, bound, payload, E, retained)
        self.assertEqual([row["name"] for row in client.calls], ["process_start", "process_status", "process_read"])
        self.assertEqual(client.calls[-1]["arguments"]["stdout_offset"], 0)
        self.assertEqual(caught.exception.recovery["job_id"], "offline-original")
        self.assertIn("source-before-003-process_read-intent.json", retained.records)

    def test_final_terminal_drift_never_creates_a_candidate(self):
        value, bound, payload = owner_protocol_fixture()
        raw = value["terminal_after"]["response"]["result"]["content"][0]
        final = json.loads(raw["text"])
        final["launch_nonce"] = "e" * 32
        raw["text"] = json.dumps(final)
        client = ScriptedOwnerClient([value["start"], value["terminal_before"], value["pages"][0], value["terminal_after"]])
        retained = MemoryRetention()
        with self.assertRaises(X.IncompleteSource):
            X.owner_observation(client, bound, payload, E, retained)
        self.assertNotIn("source-before-owner.json", retained.records)
        self.assertEqual(sum(row["name"] == "process_start" for row in client.calls), 1)


class ControllerOrdering(unittest.TestCase):
    def fixture(self):
        owners = {"before": {"job_id": "offline-before", "request_digest": "1" * 64},
                  "after": {"job_id": "offline-after", "request_digest": "2" * 64}}
        sessions = [{"phase": "source_before", "job_id": "offline-before", "started_monotonic_ns": 1, "completed_monotonic_ns": 2},
                    {"phase": "discovery", "stdio_transcript_sha256": "3" * 64, "started_monotonic_ns": 3, "completed_monotonic_ns": 4},
                    {"phase": "source_after", "job_id": "offline-after", "started_monotonic_ns": 5, "completed_monotonic_ns": 6}]
        return sessions, owners

    def test_order_uses_one_controller_clock_without_cross_host_clock_assumptions(self):
        sessions, owners = self.fixture()
        self.assertIsNone(E.ordered_sessions(sessions, owners, "3" * 64))

    def test_reordered_overlapping_missing_or_boolean_sequence_is_rejected(self):
        for mode in ("reordered", "overlap", "missing", "boolean", "transcript", "job"):
            sessions, owners = self.fixture()
            if mode == "reordered":
                sessions.reverse()
            elif mode == "overlap":
                sessions[1]["started_monotonic_ns"] = 2
            elif mode == "missing":
                sessions.pop()
            elif mode == "boolean":
                sessions[0]["started_monotonic_ns"] = True
            elif mode == "transcript":
                sessions[1]["stdio_transcript_sha256"] = "4" * 64
            else:
                sessions[2]["job_id"] = "offline-before"
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                E.ordered_sessions(sessions, owners, "3" * 64)

    def test_same_owner_cannot_impersonate_both_source_observation_phases(self):
        sessions, owners = self.fixture()
        owners["after"] = dict(owners["before"])
        with self.assertRaisesRegex(ValueError, "distinct explicitly phased"):
            E.ordered_sessions(sessions, owners, "3" * 64)


if __name__ == "__main__":
    unittest.main()
