"""Contract tests use explicit authored transport fixtures, never live model evidence."""
from copy import deepcopy
from hashlib import sha256
import json
import os
import sys
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_agent_macro_policy import ledger_totals
from tools import hia_macro_codex_provider as macro_provider

from tools.hia_macro_codex_provider import (CodexMacroProvider, INSTRUCTION, REQUEST_SCHEMA, SCHEMA,
    canonical, charged_tokens, parse_stream, prompt_bytes, request_document,
    store_raw, verify_receipt)
from tools.qualify_hia_macro_campaign import CampaignRejected, Evidence, Journal


USAGE = {"input_tokens": 17, "cached_input_tokens": 3, "cache_write_input_tokens": 0,
         "output_tokens": 9, "reasoning_output_tokens": 2}


def stream(answer=None, usage=None, extra=()):
    answer = answer or {"candidate": {"test_fixture_only": True}, "selected_id": "abstain"}
    events = [{"type": "thread.started", "thread_id": "authored-test-fixture"},
        {"type": "turn.started"}, *extra,
        {"type": "item.completed", "item": {"id": "answer", "type": "agent_message", "text": json.dumps(answer)}},
        {"type": "turn.completed", "usage": USAGE if usage is None else usage}]
    return b"".join(canonical(item) + b"\n" for item in events)


class MacroProviderParsingTests(unittest.TestCase):
    def test_original_complete_usage_and_conservative_overlap_charge(self):
        row = parse_stream(stream())
        self.assertTrue(row["stream_valid"])
        self.assertEqual(row["usage"], USAGE)
        self.assertEqual(row["charged_model_tokens"], 28)
        self.assertEqual(charged_tokens(None), None)

    def test_partial_usage_remains_unknown(self):
        row = parse_stream(stream(usage={"input_tokens": 1, "output_tokens": 2}))
        self.assertFalse(row["stream_valid"])
        self.assertIsNone(row["usage"])
        self.assertIsNone(row["charged_model_tokens"])

    def test_tool_violation_does_not_discard_later_original_cost(self):
        row = parse_stream(stream(extra=[{"type": "item.completed", "item": {
            "id": "bad", "type": "command_execution", "command": "test fixture"}}]))
        self.assertFalse(row["stream_valid"])
        self.assertEqual(row["usage"], USAGE)
        self.assertEqual(row["charged_model_tokens"], 28)
        self.assertIsNone(row["answer"])

    def test_quota_cannot_become_zero_tokens_or_answer(self):
        raw = canonical({"type": "turn.failed", "error": {"message": "You've hit your usage limit. fixture"}}) + b"\n"
        row = parse_stream(raw)
        self.assertTrue(row["account_block_observed"])
        self.assertIsNone(row["charged_model_tokens"])
        self.assertIsNone(row["answer"])

    def test_multiple_completions_do_not_pick_favorable_usage(self):
        raw = stream() + canonical({"type": "turn.completed", "usage": USAGE}) + b"\n"
        row = parse_stream(raw)
        self.assertFalse(row["stream_valid"])
        self.assertIsNone(row["usage"])

    def test_reasoning_allowed_but_out_of_turn_reasoning_rejected(self):
        reasoning = {"type": "item.completed", "item": {"id": "r", "type": "reasoning", "text": "test fixture"}}
        self.assertTrue(parse_stream(stream(extra=[reasoning]))["stream_valid"])
        self.assertFalse(parse_stream(canonical(reasoning) + b"\n" + stream())["stream_valid"])

    def test_prompt_has_no_reference_candidate_or_later_observations(self):
        task = {"id": "fixture", "specification": {"test": True}, "baseline": {"source": "public"},
                "candidate": {"secret": "reference answer"}, "workload": {"later": "not in prompt"}}
        request = request_document(task, {"ledger": [], "budget": {"wall_ns": 10, "model_tokens": 5}})
        prompt = prompt_bytes(request)
        self.assertNotIn(b'reference answer', prompt)
        self.assertNotIn(b'not in prompt', prompt)
        self.assertEqual(request["task_input_sha256"], sha256(canonical(task)).hexdigest())


class ProviderOriginalReceiptTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.evidence = Evidence(Path(self.temp.name) / "bundle")
        self.provider = {"cli_identity": {"path": "/authored-fixture", "sha256": "a" * 64, "bytes": 1},
            "requested_model": "authored-test-model", "reasoning_effort": "low", "registered_startup_warnings": [],
            "invocation_path": "/authored-fixture"}
        request = {"schema": REQUEST_SCHEMA, "task_id": "fixture", "task_input_sha256": "b" * 64,
            "task": {}, "state": {}, "instruction": INSTRUCTION, "information_boundary": "test only"}
        raw = {"stdin.raw": prompt_bytes(request), "stdout.raw": stream(), "stderr.raw": b""}
        process = {"cwd": "/authored/cwd", "argv": ["/authored-fixture", "exec", "--json", "--ephemeral",
            "--sandbox", "read-only", "--skip-git-repo-check", "-c", 'sqlite_home="/authored/state"',
            "-c", 'log_dir="/authored/logs"', "-c", 'model_reasoning_effort="low"',
            "-m", "authored-test-model", "-"], "status": "exited", "returncode": 0, "cleanup_confirmed": True, "leader_reaped": True,
            "streams_complete": True, "wall_ns": 50, "files": {name: {
                "sha256": sha256(data).hexdigest(), "bytes": len(data)} for name, data in raw.items()}}
        self.receipt = {"schema": SCHEMA, "provider": "codex_cli", **self.provider,
            "request_sha256": self.evidence.put(request), "remaining_wall_ns": 100, "remaining_tokens": 50,
            "status": "completed", "process": process, "cli_identity_after": self.provider["cli_identity"],
            "raw": {name: store_raw(self.evidence, data) for name, data in raw.items()},
            "monetary_cost": None, "original_receipts_authenticated": False,
            "strong_ordinary_advice_observed": True, **parse_stream(raw["stdout.raw"])}
        self.originals = {item: (self.evidence.root / "objects" / item).read_bytes() for item in self.evidence.inventory}

    def test_authored_fixture_only_checks_byte_consistency_never_authentication(self):
        self.assertEqual(verify_receipt(self.receipt, self.originals, self.provider)["task_id"], "fixture")
        self.assertFalse(self.receipt["original_receipts_authenticated"])
        self.assertIsNone(self.receipt["monetary_cost"])

    def test_retyped_usage_cannot_replace_original_stream(self):
        self.receipt["usage"]["input_tokens"] += 1
        with self.assertRaisesRegex(ValueError, "original stream"):
            verify_receipt(self.receipt, self.originals, self.provider)

    def test_actual_invoked_model_cannot_differ_from_claimed_model(self):
        self.receipt["process"]["argv"][-2] = "another-model"
        with self.assertRaisesRegex(ValueError, "actual provider"):
            verify_receipt(self.receipt, self.originals, self.provider)

    def test_provider_time_overrun_stays_unqualified(self):
        self.receipt["remaining_wall_ns"] = 49
        with self.assertRaisesRegex(ValueError, "bounded originals"):
            verify_receipt(self.receipt, self.originals, self.provider)

    def test_token_overrun_stays_unqualified(self):
        self.receipt["remaining_tokens"] = 27
        with self.assertRaisesRegex(ValueError, "bounded originals"):
            verify_receipt(self.receipt, self.originals, self.provider)

    def test_uncertain_cleanup_stays_unqualified(self):
        self.receipt["process"]["cleanup_confirmed"] = False
        with self.assertRaisesRegex(ValueError, "bounded originals"):
            verify_receipt(self.receipt, self.originals, self.provider)

    def test_unknown_monetary_cost_cannot_be_assigned_zero(self):
        self.receipt["monetary_cost"] = 0
        with self.assertRaisesRegex(ValueError, "monetary"):
            verify_receipt(self.receipt, self.originals, self.provider)

    def test_changed_raw_prompt_rejected_even_when_its_hash_is_recomputed(self):
        original = deepcopy(self.receipt["raw"]["stdin.raw"])
        changed = b"Different actual instruction\n"
        identity = sha256(changed).hexdigest()
        self.originals[identity] = changed
        self.receipt["raw"]["stdin.raw"] = {"sha256": identity, "bytes": len(changed), "chunks": [identity]}
        self.receipt["process"]["files"]["stdin.raw"] = {"sha256": identity, "bytes": len(changed)}
        self.assertNotEqual(original["sha256"], identity)
        with self.assertRaisesRegex(ValueError, "request bytes"):
            verify_receipt(self.receipt, self.originals, self.provider)


@unittest.skipUnless(os.name == "posix" and hasattr(os, "WNOWAIT"),
                     "the existing provider transport requires owned POSIX waitid")
class ProviderAttemptSettlementTests(unittest.TestCase):
    """Real local child processes with authored JSONL, never model/cost evidence."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.evidence = Evidence(self.root / "bundle")
        self.binary = self.root / "authored-provider"
        self.write_stream(stream())
        self.provider = CodexMacroProvider(self.binary, "authored-local-transport-fixture")
        self.task = {"id": "fixture", "specification": {"test_fixture_only": True},
                     "baseline": {}, "candidate": {}}
        self.state = {"ledger": [], "budget": {"wall_ns": 2_000_000_000, "model_tokens": 50}}
        self.original_transport = macro_provider.run_owned

    def write_stream(self, raw):
        # This executable only drains its prompt and prints this test's bytes.
        # No credentials, network, model or account adapter is read or invoked.
        self.binary.write_text("#!" + sys.executable + "\n"
            "import sys\n"
            "sys.stdin.buffer.read()\n"
            "sys.stdout.buffer.write(" + repr(raw) + ")\n"
            "sys.stdout.buffer.flush()\n")
        self.binary.chmod(0o700)

    def invoke(self, name, *, remaining_tokens=50):
        return self.provider.invoke(self.task, self.state, self.evidence,
            self.root / name, remaining_wall_ns=2_000_000_000,
            remaining_tokens=remaining_tokens)

    def assert_no_fresh_dispatch(self):
        with patch.object(macro_provider, "run_owned", wraps=self.original_transport) as dispatched:
            refused = self.invoke("later-cell")
        dispatched.assert_not_called()
        self.assertEqual(refused["status"], "not_attempted")
        self.assertEqual(refused["reason"], self.provider.blocked_reason)
        self.assertIsNone(refused["process"])
        self.assertIsNone(refused["raw"])
        self.assertIsNone(refused["usage"])
        # Only this unattempted request is zero. Prior uncertain cost stays unknown.
        self.assertEqual(refused["charged_model_tokens"], 0)
        self.assertFalse(refused["strong_ordinary_advice_observed"])
        self.assertFalse((self.root / "later-cell").exists())

    def assert_unsettled_exception_freezes_later_cell(self, target):
        journal = Journal(self.evidence, "ordinary", "fixture", self.state["budget"])
        if target == "transport":
            def after_real_child(*args, **kwargs):
                self.original_transport(*args, **kwargs)
                raise OSError("authored failure after completed local child")
            fault = patch.object(macro_provider, "run_owned", side_effect=after_real_child)
        else:
            fault = patch(target, side_effect=OSError("authored post-dispatch evidence failure"))
        with fault, self.assertRaises(CampaignRejected):
            journal.run("model", "authored local provider attempt", lambda: self.invoke("first"), model=True)
        process = json.loads((self.root / "first" / "transport" / "PROCESS.json").read_bytes())
        self.assertEqual(process["status"], "exited")
        self.assertEqual(process["returncode"], 0)
        self.assertTrue(process["cleanup_confirmed"])
        self.assertTrue(process["streams_complete"])
        self.assertEqual(journal.entries[0]["status"], "failed")
        self.assertIsNone(journal.entries[0]["model_tokens"])
        self.assertGreater(journal.entries[0]["wall_ns"], 0)
        totals = ledger_totals(journal.entries)
        self.assertFalse(totals["complete"])
        self.assertIn("event.0000:model_tokens", totals["unknown"])
        first_entry = deepcopy(journal.entries[0])
        self.assert_no_fresh_dispatch()
        self.assertEqual(journal.entries[0], first_entry)

    def test_completed_child_then_transport_exception_freezes_later_cell(self):
        self.assert_unsettled_exception_freezes_later_cell("transport")

    def test_original_stream_read_failure_freezes_later_cell(self):
        self.assert_unsettled_exception_freezes_later_cell(
            "tools.qualify_hia_macro_campaign._read_regular")

    def test_original_evidence_store_failure_freezes_later_cell(self):
        self.assert_unsettled_exception_freezes_later_cell(
            "tools.hia_macro_codex_provider.store_raw")

    def test_original_stream_parse_failure_freezes_later_cell(self):
        self.assert_unsettled_exception_freezes_later_cell(
            "tools.hia_macro_codex_provider.parse_stream")

    def test_returned_unknown_usage_cannot_open_a_fresh_cell(self):
        self.write_stream(stream(usage={"input_tokens": 1, "output_tokens": 2}))
        self.provider = CodexMacroProvider(self.binary, "authored-local-transport-fixture")
        receipt = self.invoke("first")
        self.assertEqual(receipt["status"], "failed")
        self.assertIsNone(receipt["charged_model_tokens"])
        self.assertIsNone(receipt["usage"])
        self.assert_no_fresh_dispatch()

    def test_observed_token_overrun_remains_charged_and_stops_later_cells(self):
        receipt = self.invoke("first", remaining_tokens=27)
        self.assertEqual(receipt["status"], "over_budget")
        self.assertEqual(receipt["charged_model_tokens"], 28)
        self.assertEqual(receipt["usage"], USAGE)
        self.assertFalse(receipt["strong_ordinary_advice_observed"])
        self.assert_no_fresh_dispatch()
        self.assertEqual(receipt["charged_model_tokens"], 28)

    def test_qualified_originals_release_only_the_next_scheduled_request(self):
        configuration = self.provider.description(self.evidence)
        for name in ("first", "second"):
            receipt = self.invoke(name)
            self.assertEqual(receipt["status"], "completed")
            self.assertIsNone(self.provider.blocked_reason)
            originals = {identity: (self.evidence.root / "objects" / identity).read_bytes()
                         for identity in self.evidence.inventory}
            self.assertEqual(verify_receipt(receipt, originals, configuration)["task_id"], "fixture")
            self.assertIsNone(receipt["monetary_cost"])
            self.assertFalse(receipt["original_receipts_authenticated"])

    def test_prompt_preparation_failure_is_before_dispatch_and_does_not_freeze(self):
        with patch.object(macro_provider, "prompt_bytes", side_effect=ValueError("authored prompt failure")), \
                patch.object(macro_provider, "run_owned") as dispatched, \
                self.assertRaisesRegex(ValueError, "authored prompt failure"):
            self.invoke("rejected-prompt")
        dispatched.assert_not_called()
        self.assertFalse((self.root / "rejected-prompt" / "transport").exists())
        self.assertIsNone(self.provider.blocked_reason)
        # A later scheduled request can run; the failed output path is not reused.
        receipt = self.invoke("after-prompt-refusal")
        self.assertEqual(receipt["status"], "completed")

    def test_pre_dispatch_validation_failure_does_not_claim_an_attempt(self):
        with patch.object(macro_provider, "identity", return_value={"changed": True}), \
                patch.object(macro_provider, "run_owned") as dispatched, \
                self.assertRaisesRegex(ValueError, "CLI changed"):
            self.invoke("not-started")
        dispatched.assert_not_called()
        self.assertFalse((self.root / "not-started").exists())
        self.assertIsNone(self.provider.blocked_reason)


if __name__ == "__main__":
    unittest.main()
