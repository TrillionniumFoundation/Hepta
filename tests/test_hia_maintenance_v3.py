"""Boundary controls; the stdio fixture is not a native-release qualification."""
from copy import deepcopy
from hashlib import sha256
from fractions import Fraction
import json
import os
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from tools import hia_maintenance_mcp as mcp
from tools import hia_maintenance_provider as provider
from tools import hia_maintenance_strategy as strategy


def row(cid, future, *, transition=0, uncertainty=0, remaining=1, good=True):
    return {
        "id": cid, "public_quality_complete": good, "artifact_sha256": "1" * 64,
        "artifact_bytes": 64, "support_sha256": "2" * 64, "immediate_ns": future,
        "transition_ns": transition, "future_use_ns": future,
        "uncertainty_ns": uncertainty, "remaining_execution_ns": remaining,
    }


class StrategyControls(unittest.TestCase):
    def setUp(self):
        # Pure selector boundary controls use the independently exact integer
        # oracle. Production still requires its original admitted native r9.
        self.converter = patch.object(strategy, "ns_to_ms_q32",
            side_effect=lambda value: round(Fraction(value * (1 << 32), 1_000_000)))
        self.native_conversion_fixture = self.converter.start()
        self.addCleanup(self.converter.stop)

    def choose(self, arm, pool, remaining=1000):
        return strategy.select(arm, pool, remaining_wall_ns=remaining,
                               objective_sha256="a" * 64, generation=1)

    def test_baseline_is_actual_retain_not_a_renamed_proposal(self):
        for arm in ("fixed", "greedy", "ordinary"):
            result = self.choose(arm, [row("retain", 100), row("candidate.1", 101)])
            self.assertEqual((result["decision"], result["selected_id"]), ("retain", "retain"))

    def test_strong_ordinary_enumerates_whole_pool_and_uncertainty(self):
        pool = [row("retain", 100), row("candidate.1", 10, uncertainty=95),
                row("candidate.2", 30, transition=10), row("candidate.3", 20, remaining=1001)]
        self.assertEqual(self.choose("ordinary", pool)["selected_id"], "candidate.2")

    def test_equal_objective_retains_incumbent(self):
        self.assertEqual(self.choose("ordinary", [row("retain", 100), row("candidate.1", 100)])[
            "selected_id"], "retain")

    def test_unknown_cost_boolean_counter_and_missing_fields_refuse(self):
        for key, value in (("future_use_ns", None), ("remaining_execution_ns", True),
                           ("transition_ns", -1), ("public_quality_complete", 1)):
            pool = [row("retain", 100), row("candidate.1", 10)]
            pool[1][key] = value
            with self.assertRaises(ValueError):
                self.choose("ordinary", pool)
        pool = [row("retain", 100)]
        del pool[0]["uncertainty_ns"]
        with self.assertRaises(ValueError):
            self.choose("ordinary", pool)

    def test_no_budget_is_not_a_successful_retention(self):
        result = self.choose("ordinary", [row("retain", 100)], remaining=0)
        self.assertEqual(result["decision"], "unsettled")
        self.assertIsNone(result["selected_id"])
        self.native_conversion_fixture.assert_not_called()

    def test_native_is_required_and_same_scalar_pool_is_sent(self):
        pool = [row("retain", 100), row("candidate.1", 20)]
        with self.assertRaises(ValueError):
            self.choose("ndu", pool)
        ordinary = self.choose("ordinary", pool)
        request = ordinary["identical_scalar_request"]
        response = {
            "request_sha256": sha256(strategy.encoded(request)).hexdigest(),
            "objective_sha256": request["objective_sha256"], "generation": 1,
            "advisory_recommendation": "candidate.1", "pareto_frontier": ["candidate.1"],
            "rejected": [], "disposition": "UniqueParetoRecommendation",
        }
        # This verifies the call boundary only; it makes no native execution claim.
        with patch.object(strategy, "_native_rank", return_value=(response, {"fixture": True})) as call:
            result = strategy.select("ndu", pool, remaining_wall_ns=1000,
                objective_sha256="a" * 64, generation=1, bridge="/fixture/not-executed")
        self.assertEqual(call.call_args.args[1], request)
        self.assertEqual(result["selected_id"], ordinary["selected_id"])

    def test_scalar_overflow_and_nonsequential_ids_refuse(self):
        for pool in (
            [row("retain", strategy.MAX_NS + 1)],
            [row("retain", 10), row("candidate.3", 5)],
            [row("retain", 10), row("candidate.1", strategy.MAX_NS, uncertainty=1)],
        ):
            with self.assertRaises(ValueError):
                self.choose("ordinary", pool)


def stream(answer, usage=None, extra=()):
    if usage is None:
        usage = {"input_tokens": 10, "cached_input_tokens": 4, "cache_write_input_tokens": 3,
                 "output_tokens": 7, "reasoning_output_tokens": 2}
    rows = [
        {"type": "thread.started", "thread_id": "fixture-thread"},
        {"type": "turn.started"},
        *extra,
        {"type": "item.completed", "item": {"id": "a", "type": "agent_message", "text": json.dumps(answer)}},
        {"type": "turn.completed", "usage": usage},
    ]
    return b"\n".join(provider.encoded(item) for item in rows) + b"\n"


class ProviderControls(unittest.TestCase):
    def test_original_five_counters_with_inclusive_input_and_output(self):
        result = provider.parse_stream(stream({"assembly": None, "reason": "retain"}))
        self.assertEqual(result["charged_model_tokens"], 17)
        self.assertTrue(result["stream_valid"])
        self.assertIsNone(result["answer"]["assembly"])

    def test_malformed_answer_retains_settled_actual_usage(self):
        result = provider.parse_stream(stream({"assembly": ""}))
        self.assertTrue(result["content_rejected_with_known_usage"])
        self.assertEqual(result["charged_model_tokens"], 17)

    def test_unknown_usage_is_never_zero(self):
        result = provider.parse_stream(stream({"assembly": None, "reason": ""}, usage={}))
        self.assertIsNone(result["charged_model_tokens"])
        self.assertFalse(result["stream_valid"])

    def test_boolean_negative_and_cache_exceeds_input_refuse(self):
        base = {"input_tokens": 10, "cached_input_tokens": 4, "cache_write_input_tokens": 3,
                "output_tokens": 7, "reasoning_output_tokens": 2}
        for key, value in (("input_tokens", True), ("output_tokens", -1), ("cached_input_tokens", 11)):
            bad = {**base, key: value}
            self.assertIsNone(provider.parse_stream(stream({"assembly": None, "reason": ""}, bad))[
                "charged_model_tokens"])

    def test_tool_attempt_is_rejected_but_final_usage_retained(self):
        tool = {"type": "item.completed", "item": {
            "id": "tool", "type": "command_execution", "command": "false", "status": "completed"}}
        result = provider.parse_stream(stream({"assembly": None, "reason": ""}, extra=[tool]))
        self.assertFalse(result["stream_valid"])
        self.assertEqual(result["charged_model_tokens"], 17)

    def test_public_allowlist_excludes_hidden_labels_and_arm(self):
        public = {key: {} for key in provider.PUBLIC_FIELDS}
        public.update(hidden={"answer": "secret"}, expected_decision="retain", arm="ndu")
        request = provider.request_document(public, [], {}, "grammar")
        text = provider.prompt_bytes(request).decode()
        self.assertNotIn('"hidden"', text)
        self.assertNotIn("secret", text)
        self.assertNotIn("expected_decision", text)
        self.assertNotIn('"arm":"ndu"', text)

    def test_launch_has_strict_no_user_config_and_no_mcp_proposer(self):
        command = provider.command("/frozen/codex", "gpt-6.1-sol", Path("/private/provider"))
        self.assertIn("--ignore-user-config", command)
        self.assertIn("--strict-config", command)
        self.assertIn("mcp_servers={}", command)
        self.assertIn('approval_policy="never"', command)


FIXTURE = r'''
import json,sys,time
from pathlib import Path
root=Path(sys.argv[1]);mode=sys.argv[2]
catalog=json.loads((root/"catalog.json").read_bytes())
auxiliary=json.loads((root/"auxiliary.json").read_bytes()) if (root/"auxiliary.json").exists() else []
for line in sys.stdin:
 q=json.loads(line)
 if "id" not in q:continue
 method=q["method"]
 if method=="initialize":result={"protocolVersion":"2025-03-26","capabilities":{"tools":{}},"serverInfo":{"name":"boundary-fixture","version":"1"}}
 elif method=="tools/list":result={"tools":catalog["tools"]+auxiliary}
 elif method=="tools/call":
  with (root/"calls.jsonl").open("ab") as f:f.write(json.dumps(q["params"],sort_keys=True).encode()+b"\n")
  count=len((root/"calls.jsonl").read_bytes().splitlines())
  if mode=="disconnect-once" and count==1:raise SystemExit(0)
  status="accepted" if mode=="accepted" and count<3 else "unknown" if mode=="unknown" else "completed"
  result={"structuredContent":{"contract_version":"fixture.v1","status":status,"result":{"observed":True}}}
 else:raise SystemExit(3)
 if mode=="strict-ids":
  print(json.dumps({"jsonrpc":"2.0","id":True,"result":{"wrong":True}}),flush=True)
  print(json.dumps({"jsonrpc":"2.0","id":float(q["id"]),"result":{"wrong":True}}),flush=True)
  print(json.dumps({"jsonrpc":"2.0","method":"notifications/progress","params":{}}),flush=True)
 if mode=="bad-notification" and method=="tools/call":
  print(json.dumps({"jsonrpc":"2.0","method":False}),flush=True)
 print(json.dumps({"jsonrpc":"2.0","id":q["id"],"result":result}),flush=True)
 if mode=="backpressure" and method=="tools/list":
  # Real pipe backpressure: this child never reads another input byte.
  (root/"backpressure-ready").write_text("ready")
  while True:time.sleep(1)
'''


class MCPControls(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        os.chmod(self.root, 0o700)
        self.origin = time.monotonic_ns()
        input_schema = {"type": "object", "properties": {
            "request_key": {"type": "string"}, "payload": {"type": "string"}},
            "required": ["request_key", "payload"], "additionalProperties": False}
        output_schema = {"type": "object", "properties": {
            "contract_version": {"const": "fixture.v1"},
            "status": {"enum": ["accepted", "completed", "rejected", "unknown"]},
            "result": {"type": "object"}}, "required": ["contract_version", "status", "result"],
            "additionalProperties": False}
        self.catalog = provider.encoded({"tools": [
            {"name": name, "inputSchema": input_schema, "outputSchema": output_schema}
            for name in sorted(mcp.TOOLS)]})
        (self.root / "catalog.json").write_bytes(self.catalog)
        (self.root / "server.py").write_text(FIXTURE)
        self.parent = {"scope": "fixture-not-qualified-release", "auxiliary_inventory": []}
        self.clients = []

    def tearDown(self):
        for client in self.clients:
            if client.fd is not None:
                client.close()
        self.temp.cleanup()

    def client(self, mode="accepted", resume=False, extra_deadline=0, duration_ns=10_000_000_000):
        client = mcp.DurableMCP(
            command=[sys.executable, "-B", str(self.root / "server.py"), str(self.root), mode],
            cwd=self.root, env={"PATH": "", "LANG": "C"},
            catalog_raw=self.catalog, journal_path=self.root / "journal.jsonl",
            origin_ns=self.origin, deadline_ns=self.origin + duration_ns + extra_deadline,
            parent_binding=deepcopy(self.parent),
            check_parent=lambda: deepcopy(self.parent), resume=resume)
        self.clients.append(client)
        return client

    def test_real_stdio_accepted_replays_identical_request_three_times(self):
        client = self.client()
        client.connect()
        result = client.call("hia_artifact", {"request_key": "original/1", "payload": "original"})
        rows = [json.loads(line) for line in (self.root / "calls.jsonl").read_bytes().splitlines()]
        self.assertEqual(result["status"], "completed")
        self.assertEqual(len(rows), 3)
        self.assertTrue(all(row == rows[0] for row in rows))
        self.assertEqual(client.calls, 1)
        self.assertEqual(client.wire_calls, 3)
        self.assertIsNone(client.pending)

    def test_unknown_status_cannot_clear_original_request(self):
        client = self.client("unknown")
        client.connect()
        with self.assertRaises(mcp.PendingOutcome):
            client.call("hia_artifact", {"request_key": "original/1", "payload": "original"})
        self.assertIsNotNone(client.pending)
        with self.assertRaises(ValueError):
            client.call("hia_artifact", {"request_key": "replacement/2", "payload": "replacement"})
        self.assertEqual(len((self.root / "calls.jsonl").read_bytes().splitlines()), 1)

    def test_disconnect_resume_same_persisted_request_without_new_budget(self):
        client = self.client("disconnect-once")
        client.connect()
        with self.assertRaises(mcp.PendingOutcome):
            client.call("hia_artifact", {"request_key": "original/1", "payload": "original"})
        client.close()
        with self.assertRaises(ValueError):
            self.client("disconnect-once", resume=True, extra_deadline=1)
        recovered = self.client("disconnect-once", resume=True)
        recovered.connect()
        result = recovered.resume_pending()
        self.assertEqual(result["status"], "completed")
        rows = [json.loads(line) for line in (self.root / "calls.jsonl").read_bytes().splitlines()]
        self.assertEqual(rows[0], rows[1])
        self.assertEqual(recovered.calls, 1)
        self.assertEqual(recovered.wire_calls, 2)

    def test_changed_body_after_completed_key_refuses_before_dispatch(self):
        client = self.client("complete")
        client.connect()
        client.call("hia_artifact", {"request_key": "original/1", "payload": "original"})
        with self.assertRaises(ValueError):
            client.call("hia_artifact", {"request_key": "original/1", "payload": "other"})
        self.assertEqual(len((self.root / "calls.jsonl").read_bytes().splitlines()), 1)

    def test_conflicting_typed_mcp_wrappers_refuse(self):
        first = {"contract_version": "fixture", "status": "completed"}
        second = {**first, "status": "unknown"}
        with self.assertRaises(ValueError):
            mcp.domain_result({"structuredContent": first,
                               "content": [{"type": "text", "text": json.dumps(second)}]})

    def test_partial_journal_cannot_be_discarded_or_reopened(self):
        client = self.client("complete")
        client.close()
        with (self.root / "journal.jsonl").open("ab") as stream:
            stream.write(b'{"partial":')
        with self.assertRaises(ValueError):
            self.client("complete", resume=True)

    def test_parent_drift_prevents_request_dispatch(self):
        client = self.client("complete")
        client.connect()
        client.check_parent = lambda: {"scope": "changed"}
        with self.assertRaises(ValueError):
            client.call("hia_artifact", {"request_key": "original/1", "payload": "original"})
        self.assertFalse((self.root / "calls.jsonl").exists())
        with self.assertRaises(ValueError):
            client.close()

    def test_exact_parent_qualified_auxiliary_inventory_and_only_eleven_calls(self):
        auxiliary = [{"name": "runtime_describe", "description": "frozen metadata",
                      "inputSchema": {"type": "object", "additionalProperties": False}},
                     {"name": "process_status", "inputSchema": {"type": "object"},
                      "annotations": {"readOnlyHint": True}}]
        self.parent["auxiliary_inventory"] = deepcopy(auxiliary)
        (self.root / "auxiliary.json").write_bytes(mcp.encoded(auxiliary))
        client = self.client("complete")
        client.connect()
        self.assertEqual(client.call("hia_describe", {
            "request_key": "original/1", "payload": "original"})["status"], "completed")
        for tool in ("runtime_describe", "process_status", "hia_foreign"):
            with self.assertRaises(ValueError):
                client.call(tool, {"request_key": "foreign", "payload": "original"})
        self.assertEqual(len((self.root / "calls.jsonl").read_bytes().splitlines()), 1)
        client.close()
        self.parent["auxiliary_inventory"][0]["description"] = "changed"
        with self.assertRaises(ValueError):
            self.client("complete", resume=True)

    def test_undeclared_auxiliary_including_unknown_hia_tool_refuses(self):
        (self.root / "auxiliary.json").write_bytes(mcp.encoded([
            {"name": "hia_unknown", "inputSchema": {"type": "object"}}]))
        client = self.client("complete")
        with self.assertRaises(ValueError):
            client.connect()
        self.assertFalse((self.root / "calls.jsonl").exists())

    def test_explicitly_declared_unknown_hia_auxiliary_refuses_before_journal(self):
        self.parent["auxiliary_inventory"] = [{"name": "hia_unknown",
            "inputSchema": {"type": "object"}}]
        (self.root / "auxiliary.json").write_bytes(mcp.encoded(self.parent["auxiliary_inventory"]))
        with self.assertRaisesRegex(ValueError, "auxiliary tool row"):
            self.client("complete")
        self.assertFalse((self.root / "journal.jsonl").exists())
        self.assertFalse((self.root / "calls.jsonl").exists())

    def test_auxiliary_row_type_difference_cannot_pass_coercive_equality(self):
        self.parent["auxiliary_inventory"] = [{"name": "runtime_describe",
            "inputSchema": {"type": "object"}, "annotations": {"readOnlyHint": True}}]
        actual = deepcopy(self.parent["auxiliary_inventory"])
        actual[0]["annotations"]["readOnlyHint"] = 1
        (self.root / "auxiliary.json").write_bytes(mcp.encoded(actual))
        client = self.client("complete")
        with self.assertRaises(ValueError):
            client.connect()
        self.assertFalse((self.root / "calls.jsonl").exists())

    def test_missing_auxiliary_and_duplicated_business_tool_refuse(self):
        self.parent["auxiliary_inventory"] = [{"name": "runtime_describe",
            "inputSchema": {"type": "object"}}]
        client = self.client("complete")
        with self.assertRaises(ValueError):
            client.connect()
        client.close()
        original = json.loads(self.catalog)["tools"][0]
        (self.root / "auxiliary.json").write_bytes(mcp.encoded([
            *self.parent["auxiliary_inventory"], original]))
        recovered = self.client("complete", resume=True)
        with self.assertRaises(ValueError):
            recovered.connect()

    def test_original_192_calls_then_193rd_intent_does_not_modify_journal(self):
        client = self.client("complete")
        client.connect()
        for index in range(192):
            client.call("hia_artifact", {"request_key": "original/" + str(index),
                                         "payload": "original"})
        before = (self.root / "journal.jsonl").read_bytes()
        with self.assertRaises(ValueError):
            client.call("hia_artifact", {"request_key": "original/192", "payload": "original"})
        self.assertEqual((self.root / "journal.jsonl").read_bytes(), before)
        self.assertEqual((client.calls, client.wire_calls, client.pending), (192, 192, None))
        self.assertEqual(len((self.root / "calls.jsonl").read_bytes().splitlines()), 192)
        client.close()
        recovered = self.client("complete", resume=True)
        self.assertEqual((recovered.calls, recovered.wire_calls, recovered.pending), (192, 192, None))

    def test_partial_append_blocks_all_followup_records_and_resume(self):
        client = self.client("unknown")
        client.connect()
        with self.assertRaises(mcp.PendingOutcome):
            client.call("hia_artifact", {"request_key": "original/1", "payload": "original"})
        request, previous = deepcopy(client.pending), (self.root / "journal.jsonl").read_bytes()
        real_write, writes = os.write, []
        def partial(descriptor, data):
            if descriptor == client.fd:
                writes.append(len(data))
                if len(writes) == 1:
                    return real_write(descriptor, data[:5])
                raise OSError("controlled journal write interruption")
            return real_write(descriptor, data)
        with patch.object(mcp.os, "write", side_effect=partial):
            with self.assertRaises(mcp.PendingOutcome):
                client.resume_pending()
        failed = (self.root / "journal.jsonl").read_bytes()
        self.assertEqual(failed[:len(previous)], previous)
        self.assertEqual(len(failed), len(previous) + 5)
        self.assertTrue(client.journal_broken)
        self.assertEqual(client.pending, request)
        with self.assertRaises(ValueError):
            client.resume_pending()
        with self.assertRaises(ValueError):
            client.call("hia_artifact", {"request_key": "replacement", "payload": "other"})
        client.close()
        self.assertEqual((self.root / "journal.jsonl").read_bytes(), failed)
        with self.assertRaises(ValueError):
            self.client("unknown", resume=True)

    def test_fsync_failure_blocks_writer_and_preserves_pending_identity(self):
        client = self.client("unknown")
        client.connect()
        with self.assertRaises(mcp.PendingOutcome):
            client.call("hia_artifact", {"request_key": "original/1", "payload": "original"})
        request = deepcopy(client.pending)
        real_fsync = os.fsync
        def interrupted(descriptor):
            if descriptor == client.fd:
                raise OSError("controlled journal sync interruption")
            return real_fsync(descriptor)
        with patch.object(mcp.os, "fsync", side_effect=interrupted):
            with self.assertRaises(mcp.PendingOutcome):
                client.resume_pending()
        failed = (self.root / "journal.jsonl").read_bytes()
        self.assertTrue(client.journal_broken)
        self.assertEqual(client.pending, request)
        self.assertEqual(client.wire_calls, 1)
        client.close()
        self.assertEqual((self.root / "journal.jsonl").read_bytes(), failed)
        recovered = self.client("unknown", resume=True)
        self.assertEqual(recovered.pending, request)
        self.assertEqual((recovered.calls, recovered.wire_calls), (1, 2))

    def test_resume_keeps_single_descriptor_and_exclusive_writer(self):
        client = self.client("complete")
        before = (self.root / "journal.jsonl").read_bytes()
        with self.assertRaisesRegex(ValueError, "exclusive writer"):
            self.client("complete", resume=True)
        self.assertEqual((self.root / "journal.jsonl").read_bytes(), before)
        client.close()
        real_open, journal_opens = os.open, []
        def observe(path, flags, *args, **kwargs):
            descriptor = real_open(path, flags, *args, **kwargs)
            if Path(path) == self.root / "journal.jsonl":
                journal_opens.append(descriptor)
            return descriptor
        with patch.object(mcp.os, "open", side_effect=observe):
            recovered = self.client("complete", resume=True)
        self.assertEqual(journal_opens, [recovered.fd])
        recovered.connect()
        recovered.call("hia_artifact", {"request_key": "original/1", "payload": "original"})

    def test_journal_path_replacement_prevents_dispatch(self):
        client = self.client("unknown")
        client.connect()
        with self.assertRaises(mcp.PendingOutcome):
            client.call("hia_artifact", {"request_key": "original/1", "payload": "original"})
        original = (self.root / "journal.jsonl").read_bytes()
        (self.root / "replacement.jsonl").write_bytes(original)
        os.chmod(self.root / "replacement.jsonl", 0o600)
        os.replace(self.root / "replacement.jsonl", self.root / "journal.jsonl")
        with self.assertRaises(mcp.PendingOutcome):
            client.resume_pending()
        self.assertTrue(client.journal_broken)
        self.assertEqual(client.wire_calls, 1)
        self.assertEqual((self.root / "journal.jsonl").read_bytes(), original)
        self.assertEqual(len((self.root / "calls.jsonl").read_bytes().splitlines()), 1)

    def test_parent_drift_on_pending_replay_prevents_second_wire_attempt(self):
        client = self.client("unknown")
        client.connect()
        with self.assertRaises(mcp.PendingOutcome):
            client.call("hia_artifact", {"request_key": "original/1", "payload": "original"})
        pending, before = deepcopy(client.pending), (self.root / "journal.jsonl").read_bytes()
        client.check_parent = lambda: {"scope": "changed"}
        with self.assertRaises(ValueError):
            client.resume_pending()
        self.assertEqual(client.pending, pending)
        self.assertEqual((self.root / "journal.jsonl").read_bytes(), before)
        self.assertEqual(client.wire_calls, 1)
        self.assertEqual(len((self.root / "calls.jsonl").read_bytes().splitlines()), 1)
        with self.assertRaises(ValueError):
            client.close()

    def test_parent_admission_time_is_charged_before_pending_dispatch(self):
        client = self.client("unknown", duration_ns=500_000_000)
        client.connect()
        with self.assertRaises(mcp.PendingOutcome):
            client.call("hia_artifact", {"request_key": "original/1", "payload": "original"})
        before = (self.root / "journal.jsonl").read_bytes()
        def consume_remaining():
            time.sleep(client.remaining_ns() / 1e9 + 0.01)
            return deepcopy(self.parent)
        client.check_parent = consume_remaining
        with self.assertRaises(mcp.PendingOutcome):
            client.resume_pending()
        self.assertEqual((self.root / "journal.jsonl").read_bytes(), before)
        self.assertEqual(client.wire_calls, 1)
        self.assertEqual(len((self.root / "calls.jsonl").read_bytes().splitlines()), 1)

    def test_real_pipe_backpressure_uses_original_absolute_cell_deadline(self):
        # Initialization belongs to the original 180-second cell interval.
        # This control isolates the 700ms write/backpressure sub-interval after
        # discovery; interpreter startup is not the write-saturation event.
        client = self.client("backpressure", duration_ns=180_000_000_000)
        client.connect()
        original_interval = (client.origin_ns, client.deadline_ns)
        original_header = (self.root / "journal.jsonl").read_bytes().splitlines()[0]
        original = {"request_key": "original/1", "payload": "x" * (2 << 20)}
        beginning = time.monotonic_ns()
        write_deadline = min(client.deadline_ns, beginning + 700_000_000)
        transport_deadline = client.transport._deadline_ns
        try:
            # Narrow the real transport deadline only. Do not renew the
            # original cell interval, header or per-request pending identity.
            with patch.object(client.transport, "_deadline_ns", side_effect=lambda:
                              min(transport_deadline(), write_deadline)):
                with self.assertRaises(mcp.PendingOutcome):
                    client.call("hia_artifact", original)
            self.assertLess(time.monotonic_ns() - beginning, 1_500_000_000)
            self.assertEqual((client.origin_ns, client.deadline_ns), original_interval)
            self.assertEqual((self.root / "journal.jsonl").read_bytes().splitlines()[0], original_header)
            self.assertEqual(client.pending, {"tool": "hia_artifact", "arguments": original})
            self.assertTrue(client.transport.write_failed)
            self.assertEqual((client.calls, client.wire_calls), (1, 1))
            self.assertFalse((self.root / "calls.jsonl").exists())
            with self.assertRaises(ValueError):
                client.call("hia_artifact", {"request_key": "replacement", "payload": "other"})
        finally:
            # Kill only this deliberately nonreading fixture. No inference
            # about remote HIA job completion or cancellation is made.
            client.transport.process.kill()
            client.transport.process.wait(timeout=1)

    def test_strict_original_rpc_ids_notifications_and_response_shapes(self):
        client = self.client("strict-ids")
        client.connect()
        self.assertEqual(client.transport.initialized["protocolVersion"], "2025-03-26")
        self.assertEqual(client.call("hia_artifact", {
            "request_key": "original/1", "payload": "original"})["status"], "completed")
        self.assertTrue(any(type(row["response"].get("id")) is bool
                            for row in client.transport.protocol_records))

    def test_malformed_notification_keeps_original_pending(self):
        client = self.client("bad-notification")
        client.connect()
        with self.assertRaises(mcp.PendingOutcome):
            client.call("hia_artifact", {"request_key": "original/1", "payload": "original"})
        self.assertEqual(client.pending["arguments"]["request_key"], "original/1")
        self.assertEqual(client.wire_calls, 1)


if __name__ == "__main__":
    unittest.main()
