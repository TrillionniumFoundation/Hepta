"""Pre-proposal controls only; authored providers/rankers are not real measurements."""
from copy import deepcopy
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_agent_macro_policy import MacroPolicyRejected, digest, ledger_totals, wire
from hepta.hia_ndu_optimizer import OptimizationRejected
from hepta.hia_agent_contract import catalog, validate as validate_arguments
from hepta.hia_agent_store import AgentRejected, uint64
from tests.hia_ndu_scalar_fixture import fixture_rank
from tests.test_hia_agent_macro_policy import state as macro_state
from tools import hia_macro_preproposal as boundary
from tools.hia_macro_multistep_provider import INSTRUCTION, RESPONSE_SCHEMA


class AuthoredProviderFixture:
    def __init__(self, events=None):
        self.blocked_reason = None
        self.calls = []
        self.events = events if events is not None else []
        self.failure = None
        self.change = None

    def description(self):
        return {"authored_source_test_fixture": True, "real_model_calls": 0}

    def invoke(self, request, evidence, output, *, remaining_wall_ns, remaining_tokens):
        self.events.append("provider")
        self.calls.append({"request": deepcopy(request), "wall": remaining_wall_ns, "tokens": remaining_tokens, "output": str(output)})
        if self.failure:
            raise self.failure
        value = {"schema": "hepta.hia.agent.multistep-provider.v2",
                 "authored_test_fixture": True, "status": "completed",
                 "charged_model_tokens": 23, "answer": {"assembly": "unverified proposal"},
                 "recoverable_content_rejection": False,
                 "process": {"status": "exited", "returncode": 0, "cleanup_confirmed": True,
                             "leader_reaped": True, "streams_complete": True, "wall_ns": 1000}}
        if self.change:
            self.change(value)
        return value


def state(provider):
    value = macro_state()
    value.update(agent_sha256=digest(provider.description()), budget=deepcopy(boundary.BUDGET),
                 stop_remaining_ns=90_000_000_000)
    value["installation"]["catalog_sha256"] = catalog()[1]
    value["ledger"][0].update(phase="setup", model_tokens=0)
    value["plans"] = [{"id": "continue", "actions": deepcopy(boundary.CONTINUE),
                      "remaining_cost_ns": 10_000_000_000, "uncertainty_ns": 1_000_000_000,
                      "model_tokens": 16, "support_sha256": "7" * 64}]
    return value


def request(value):
    totals = ledger_totals(value["ledger"])
    return {"schema": "hepta.hia.agent.multistep-provider.v2", "instruction": INSTRUCTION,
            "response_schema": RESPONSE_SCHEMA, "task": {"id": "fixture-task"},
            "history": [{}] * (value["generation"] - 1),
            "original_budget_and_observed_costs": {
                "original": deepcopy(value["budget"]), "observed": totals,
                "remaining_wall_ns": value["budget"]["wall_ns"] - totals["observed_wall_ns"],
                "remaining_tokens": value["budget"]["model_tokens"] - totals["observed_model_tokens"]}}


def ref(letter):
    return {"id": "artifact-" + letter, "uri": "hia://artifacts/" + letter, "sha256": letter * 64}


def adoption(value):
    return {"catalog_sha256": value["installation"]["catalog_sha256"],
            "context": {"id": "context-1", "sha256": value["context_sha256"]},
            "request_key": "adoption-request-1",
            "target_slot": "macro", "expected_current": {"generation": "0", "epoch": "0"},
            "candidate_artifact": ref("a"), "evaluation_receipt": ref("b"),
            "verification_receipts": [ref("c")]}


def adopt_plan():
    return {"id": "adopt", "actions": deepcopy(boundary.ADOPT), "remaining_cost_ns": 1000,
            "uncertainty_ns": 0, "model_tokens": 0, "support_sha256": "8" * 64}


class PreproposalBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-preproposal-controls-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.counter = 0

    def evidence(self):
        self.counter += 1
        return boundary.Evidence(self.root / str(self.counter))

    def run_boundary(self, value=None, provider=None, *, mode="ordinary", ready=None, evidence=None, bridge=None):
        provider = provider or AuthoredProviderFixture()
        value = state(provider) if value is None else value
        return boundary.dispatch_once(wire(value), mode=mode, request=request(value),
            readiness=ready or {"unsettled_owners": [], "adoption_arguments": {}},
            provider=provider, evidence=evidence or self.evidence(), bridge=bridge)

    def test_ordinary_precedes_the_only_provider_call_and_charges_actual_usage(self):
        events = []
        provider = AuthoredProviderFixture(events)
        value, evidence = state(provider), self.evidence()
        original = deepcopy(value)
        ordinary = boundary.advise_ordinary
        def decide(raw):
            events.append("ordinary")
            return ordinary(raw)
        with patch.object(boundary, "advise_ordinary", side_effect=decide):
            result = self.run_boundary(value, provider, evidence=evidence)
        self.assertEqual(events, ["ordinary", "provider"])
        self.assertEqual(result["action"], "proposal")
        self.assertEqual(len(provider.calls), 1)
        self.assertEqual(result["observed_costs"]["observed_model_tokens"], 23)
        self.assertLess(provider.calls[0]["wall"], value["budget"]["wall_ns"])
        self.assertEqual(provider.calls[0]["tokens"], value["budget"]["model_tokens"])
        self.assertEqual(result["next_state"]["generation"], 2)
        self.assertEqual(value, original)
        for field in ("verification_bypassed", "adoption_executed", "task_delivered_by_this_boundary"):
            self.assertFalse(result[field])
        self.assertEqual(result["p1_acceptance"], "HOLD")
        from hashlib import sha256
        for row in result["next_state"]["ledger"][len(value["ledger"]):]:
            raw = (evidence.root / "objects" / row["receipt_sha256"]).read_bytes()
            self.assertEqual(sha256(raw).hexdigest(), row["receipt_sha256"])

    def test_authored_native_control_precedes_provider_but_is_not_real_ndu_evidence(self):
        events = []
        provider = AuthoredProviderFixture(events)
        def rank(*args, **kwargs):
            events.append("native_fixture")
            return fixture_rank(*args, **kwargs)
        with patch("hepta.hia_agent_macro_policy._native_rank", side_effect=rank):
            result = self.run_boundary(provider=provider, mode="ndu", bridge={})
        self.assertEqual(events, ["native_fixture", "provider"])
        self.assertTrue(result["decision"]["native_response"]["authored_test_fixture"])
        self.assertFalse(result["economic_benefit_established"])
        self.assertFalse(result["execution_authorized"])

    def test_ordinary_compares_all_plans_and_does_not_pick_first_expensive(self):
        provider = AuthoredProviderFixture()
        value = state(provider)
        value["plans"].insert(0, {**deepcopy(value["plans"][0]), "id": "first",
                                  "remaining_cost_ns": 40_000_000_000})
        result = self.run_boundary(value, provider)
        self.assertEqual(result["decision"]["selected_id"], "continue")

    def test_stop_retains_sunk_failed_cost_and_does_not_claim_forecast_saving(self):
        provider = AuthoredProviderFixture()
        value = state(provider)
        value["stop_remaining_ns"] = 0
        value["ledger"][0].update(phase="model", status="rejected", model_tokens=103, wall_ns=12345)
        result = self.run_boundary(value, provider)
        self.assertEqual(result["action"], "stop")
        self.assertEqual(provider.calls, [])
        self.assertEqual(result["observed_costs"]["observed_model_tokens"], 103)
        self.assertGreaterEqual(result["observed_costs"]["failed_attempt_wall_ns"], 12345)
        self.assertFalse(result["forecast_savings_counted_as_actual"])
        self.assertTrue(any(x["action"] == "propose" for x in result["unperformed_actions"]))

    def test_adoption_is_context_bound_advice_without_any_owner_execution(self):
        provider = AuthoredProviderFixture()
        value = state(provider)
        value["plans"] = [adopt_plan()]
        arguments = adoption(value)
        result = self.run_boundary(value, provider, ready={
            "unsettled_owners": [], "adoption_arguments": {"adopt": arguments}})
        self.assertEqual(result["action"], "adopt_advice")
        self.assertEqual(result["adoption_arguments"], arguments)
        document, current_catalog = catalog()
        schema = next(item["inputSchema"] for item in document["tools"] if item["name"] == "hia_adopt")
        validate_arguments(result["adoption_arguments"], schema)
        self.assertEqual(result["adoption_arguments"]["catalog_sha256"], current_catalog)
        for key, value in result["adoption_arguments"]["expected_current"].items():
            self.assertEqual(uint64(value, key), 0)
        self.assertEqual(provider.calls, [])
        for field in ("adoption_executed", "receipt_references_are_authentication",
                      "task_delivered_by_this_boundary"):
            self.assertFalse(result[field])


    def test_adoption_contract_rejects_actual_schema_errors_without_effects(self):
        document, _ = catalog()
        schema = next(item["inputSchema"] for item in document["tools"] if item["name"] == "hia_adopt")
        cases = [
            ("missing_request_key", lambda a: a.pop("request_key")),
            ("extra_context_uri", lambda a: a["context"].update(uri="hia://artifacts/context-1")),
            ("empty_request_key", lambda a: a.update(request_key="")),
            ("invalid_request_key", lambda a: a.update(request_key="_not-an-id")),
            ("invalid_context_id", lambda a: a["context"].update(id="context with spaces")),
            ("oversized_context_id", lambda a: a["context"].update(id="c" * 193)),
            ("bad_candidate_id", lambda a: a["candidate_artifact"].update(id="%bad")),
            ("bad_candidate_uri", lambda a: a["candidate_artifact"].update(uri="hia://artifacts/a/b")),
            ("foreign_evaluation_uri", lambda a: a["evaluation_receipt"].update(uri="file:///receipt")),
            ("bad_proof_uri", lambda a: a["verification_receipts"][0].update(uri="hia://other/proof")),
            ("too_many_proofs", lambda a: a.update(verification_receipts=[ref("c")] * 17)),
            ("empty_slot", lambda a: a.update(target_slot="")),
            ("invalid_slot", lambda a: a.update(target_slot="slot with spaces")),
            ("oversized_slot", lambda a: a.update(target_slot="s" * 193)),
            ("leading_zero_generation", lambda a: a["expected_current"].update(generation="00")),
            ("noncanonical_epoch", lambda a: a["expected_current"].update(epoch="+1")),
            ("boolean_epoch", lambda a: a["expected_current"].update(epoch=True)),
            ("extra_writer_field", lambda a: a.update(retry=True)),
        ]
        for label, mutate in cases:
            with self.subTest(label=label):
                provider = AuthoredProviderFixture()
                value = state(provider)
                value["plans"] = [adopt_plan()]
                args = adoption(value)
                mutate(args)
                with self.assertRaises(AgentRejected):
                    validate_arguments(args, schema)
                self.assertFalse(boundary.adoption_input_ready(args, value))
                result = self.run_boundary(value, provider, ready={
                    "unsettled_owners": [], "adoption_arguments": {"adopt": args}})
                self.assertEqual(result["action"], "stop")
                self.assertEqual(provider.calls, [])
                self.assertIsNone(result["adoption_arguments"])

    def test_adoption_uses_owner_u64_range_after_published_schema_admission(self):
        document, _ = catalog()
        schema = next(item["inputSchema"] for item in document["tools"] if item["name"] == "hia_adopt")
        provider = AuthoredProviderFixture()
        value = state(provider)
        for key in ("generation", "epoch"):
            with self.subTest(key=key):
                args = adoption(value)
                args["expected_current"][key] = str((1 << 64) - 1)
                validate_arguments(args, schema)
                self.assertEqual(uint64(args["expected_current"][key], key), (1 << 64) - 1)
                self.assertTrue(boundary.adoption_input_ready(args, value))
                args["expected_current"][key] = str(1 << 64)
                validate_arguments(args, schema)  # Pattern is deliberately not the u64 range check.
                with self.assertRaises(AgentRejected):
                    uint64(args["expected_current"][key], key)
                self.assertFalse(boundary.adoption_input_ready(args, value))

    def test_adoption_foreign_catalog_cannot_self_authorize_current_input(self):
        provider = AuthoredProviderFixture()
        value = state(provider)
        args = adoption(value)
        args["catalog_sha256"] = value["installation"]["catalog_sha256"] = "f" * 64
        self.assertFalse(boundary.adoption_input_ready(args, value))

    def test_authored_process_receipt_does_not_attest_a_real_model(self):
        provider = AuthoredProviderFixture()
        result = self.run_boundary(provider=provider)
        self.assertTrue(result["provider_process_receipt_present"])
        self.assertFalse(result["model_execution_attested"])
        self.assertNotIn("model_execution_observed", result)
        provider = AuthoredProviderFixture()
        provider.change = lambda r: r.update(process=None, status="not_attempted")
        result = self.run_boundary(provider=provider)
        self.assertFalse(result["provider_process_receipt_present"])
        self.assertFalse(result["model_execution_attested"])
        self.assertEqual(result["action"], "blocked")

    def test_wrong_context_catalog_or_missing_proof_refuses_adoption(self):
        for field in ("context", "catalog_sha256", "verification_receipts", "evaluation_receipt"):
            with self.subTest(field=field):
                provider = AuthoredProviderFixture()
                value = state(provider)
                value["plans"] = [adopt_plan()]
                arguments = adoption(value)
                arguments[field] = {"context": {"id": "context-9", "sha256": "9"*64}, "catalog_sha256": "9"*64,
                                    "verification_receipts": [], "evaluation_receipt": None}[field]
                result = self.run_boundary(value, provider, ready={
                    "unsettled_owners": [], "adoption_arguments": {"adopt": arguments}})
                self.assertEqual(result["action"], "stop")
                self.assertEqual(len(result["excluded_plans"]), 1)
                self.assertEqual(provider.calls, [])

    def test_unsettled_owner_blocks_both_controllers_and_provider(self):
        for mode in ("ordinary", "ndu"):
            provider = AuthoredProviderFixture()
            with patch.object(boundary, "advise_ordinary") as ordinary, \
                 patch("hepta.hia_agent_macro_policy._native_rank") as rank:
                result = self.run_boundary(provider=provider, mode=mode, ready={
                    "unsettled_owners": ["original-owner"], "adoption_arguments": {}})
            self.assertEqual(result["action"], "blocked")
            ordinary.assert_not_called()
            rank.assert_not_called()
            self.assertEqual(provider.calls, [])

    def test_unknown_cost_or_completion_is_never_zero(self):
        for field in ("wall_ns", "model_tokens", "receipt_sha256", "status"):
            provider = AuthoredProviderFixture()
            value = state(provider)
            value["ledger"][0][field] = "unknown" if field == "status" else None
            with patch("hepta.hia_agent_macro_policy._native_rank") as rank:
                result = self.run_boundary(value, provider, mode="ndu", bridge={})
            self.assertEqual(result["action"], "blocked")
            self.assertFalse(result["observed_costs"]["complete"])
            rank.assert_not_called()
            self.assertEqual(provider.calls, [])

    def test_provider_retained_marker_cannot_be_cleared_by_caller_ready_list(self):
        provider = AuthoredProviderFixture()
        provider.blocked_reason = "original process unsettled"
        result = self.run_boundary(provider=provider)
        self.assertEqual(result["action"], "blocked")
        self.assertEqual(provider.blocked_reason, "original process unsettled")
        self.assertEqual(provider.calls, [])

    def test_missing_native_binary_never_falls_back_to_ordinary_or_model(self):
        provider = AuthoredProviderFixture()
        with patch("hepta.hia_agent_macro_policy._native_rank") as rank, \
             patch.object(boundary, "advise_ordinary") as ordinary:
            result = self.run_boundary(provider=provider, mode="ndu")
        self.assertEqual(result["reason"], "native_bridge_unavailable")
        self.assertEqual(result["action"], "blocked")
        rank.assert_not_called()
        ordinary.assert_not_called()
        self.assertEqual(provider.calls, [])

    def test_real_provider_unavailable_is_blocked_without_native_call(self):
        fixture = AuthoredProviderFixture()
        value = state(fixture)
        with patch("hepta.hia_agent_macro_policy._native_rank") as rank:
            result = boundary.dispatch_once(wire(value), mode="ndu", request=request(value),
                readiness={"unsettled_owners": [], "adoption_arguments": {}},
                provider=None, evidence=self.evidence(), bridge={})
        self.assertEqual(result["reason"], "real_provider_unavailable")
        self.assertFalse(result["provider_invoked"])
        rank.assert_not_called()

    def test_original_wall_or_token_allowance_is_not_renewed(self):
        for kind in ("wall", "tokens"):
            provider = AuthoredProviderFixture()
            value = state(provider)
            if kind == "wall":
                value["ledger"][0]["wall_ns"] = value["budget"]["wall_ns"]
            else:
                value["ledger"][0].update(phase="model", model_tokens=value["budget"]["model_tokens"] - 5)
            result = self.run_boundary(value, provider)
            self.assertIn(result["action"], ("blocked", "stop"))
            self.assertEqual(provider.calls, [])
            self.assertEqual(result["next_state"]["budget"], value["budget"])

    def test_unknown_provider_exception_freezes_and_same_identity_cannot_relaunch(self):
        provider = AuthoredProviderFixture()
        provider.failure = OSError("actual authored fixture transport failure")
        value, evidence = state(provider), self.evidence()
        result = self.run_boundary(value, provider, evidence=evidence)
        self.assertEqual(result["action"], "blocked")
        self.assertFalse(result["observed_costs"]["complete"])
        self.assertEqual(result["next_state"]["generation"], 1)
        self.assertIsNotNone(provider.blocked_reason)
        with self.assertRaises(FileExistsError):
            self.run_boundary(value, provider, evidence=evidence)
        self.assertEqual(len(provider.calls), 1)
        next_result = self.run_boundary(result["next_state"], provider)
        self.assertEqual(next_result["action"], "blocked")
        self.assertEqual(len(provider.calls), 1)

    def test_incomplete_cleanup_keeps_actual_tokens_but_freezes_completion(self):
        provider = AuthoredProviderFixture()
        provider.change = lambda value: value["process"].update(cleanup_confirmed=False)
        result = self.run_boundary(provider=provider)
        self.assertEqual(result["action"], "blocked")
        self.assertEqual(result["observed_costs"]["observed_model_tokens"], 23)
        self.assertFalse(result["observed_costs"]["complete"])
        self.assertIsNotNone(provider.blocked_reason)

    def test_known_content_rejection_remains_charged_and_does_not_repair_answer(self):
        provider = AuthoredProviderFixture()
        provider.change = lambda value: value.update(
            status="failed", answer=None, recoverable_content_rejection=True)
        result = self.run_boundary(provider=provider)
        self.assertEqual(result["action"], "proposal_rejected")
        self.assertIsNone(result["proposal"])
        self.assertEqual(result["observed_costs"]["observed_model_tokens"], 23)
        self.assertEqual(result["next_state"]["generation"], 2)
        self.assertIsNone(provider.blocked_reason)
        self.assertEqual(len(provider.calls), 1)

    def test_invalid_completed_answer_is_not_a_qualified_proposal(self):
        provider = AuthoredProviderFixture()
        provider.change = lambda value: value.update(answer={"assembly": None})
        result = self.run_boundary(provider=provider)
        self.assertEqual(result["action"], "blocked")
        self.assertIsNone(result["proposal"])
        self.assertEqual(result["observed_costs"]["observed_model_tokens"], 23)

    def test_bad_contracts_refused_before_any_provider_or_native_effect(self):
        mutations = [
            lambda s: s["budget"].update(wall_ns=boundary.BUDGET["wall_ns"] + 1),
            lambda s: s["budget"].update(model_tokens=boundary.BUDGET["model_tokens"] + 1),
            lambda s: s.update(generation=4),
            lambda s: s["plans"][0].update(model_tokens=0),
            lambda s: s["plans"][0].update(actions=["propose", "stop"]),
            lambda s: s["ledger"][0].update(id="boundary.1"),
            lambda s: s.update(agent_sha256="9" * 64),
        ]
        for index, mutate in enumerate(mutations):
            with self.subTest(index=index):
                provider = AuthoredProviderFixture()
                value = state(provider)
                mutate(value)
                with patch("hepta.hia_agent_macro_policy._native_rank") as rank, \
                     self.assertRaises(MacroPolicyRejected):
                    self.run_boundary(value, provider, mode="ndu", bridge={})
                rank.assert_not_called()
                self.assertEqual(provider.calls, [])

    def test_request_budget_and_cost_prefix_cannot_disagree(self):
        provider = AuthoredProviderFixture()
        value = state(provider)
        for field in ("original", "observed"):
            current = request(value)
            current["original_budget_and_observed_costs"][field] = {}
            with self.assertRaises(MacroPolicyRejected):
                boundary.dispatch_once(wire(value), mode="ordinary", request=current,
                    readiness={"unsettled_owners": [], "adoption_arguments": {}},
                    provider=provider, evidence=self.evidence())
        self.assertEqual(provider.calls, [])

    def test_failed_intent_publication_prevents_both_native_and_provider_dispatch(self):
        provider = AuthoredProviderFixture()
        evidence = self.evidence()
        with patch.object(evidence, "named", side_effect=OSError("private evidence unavailable")), \
             patch("hepta.hia_agent_macro_policy._native_rank") as rank, \
             self.assertRaises(OSError):
            self.run_boundary(provider=provider, evidence=evidence, mode="ndu", bridge={})
        rank.assert_not_called()
        self.assertEqual(provider.calls, [])

    def test_failed_provider_receipt_publication_preserves_unknown_not_free_retry(self):
        provider = AuthoredProviderFixture()
        evidence = self.evidence()
        original = evidence.put
        def fail_receipt(value, **kwargs):
            if isinstance(value, dict) and value.get("schema") == "hepta.hia.agent.multistep-provider.v2":
                raise OSError("original provider receipt storage failed")
            return original(value, **kwargs)
        with patch.object(evidence, "put", side_effect=fail_receipt):
            result = self.run_boundary(provider=provider, evidence=evidence)
        self.assertEqual(result["action"], "blocked")
        self.assertFalse(result["observed_costs"]["complete"])
        self.assertIsNotNone(provider.blocked_reason)
        self.assertEqual(len(provider.calls), 1)

    def test_native_failure_stays_charged_and_never_reaches_provider(self):
        provider = AuthoredProviderFixture()
        with patch("hepta.hia_agent_macro_policy._native_rank",
                   side_effect=OptimizationRejected("original bridge identity differs")):
            result = self.run_boundary(provider=provider, mode="ndu", bridge={})
        self.assertEqual(result["action"], "blocked")
        self.assertGreater(result["observed_costs"]["failed_attempt_wall_ns"], 0)
        self.assertFalse(result["decision"]["native_ndu_evaluated"])
        self.assertEqual(provider.calls, [])

    def test_cli_without_provider_emits_actual_blocked_readiness_not_a_model_result(self):
        provider = AuthoredProviderFixture()
        value = state(provider)
        path, output = self.root / "input.json", self.root / "cli"
        path.write_bytes(wire({"state": value, "request": request(value),
                               "readiness": {"unsettled_owners": [], "adoption_arguments": {}}}))
        with contextlib.redirect_stdout(io.StringIO()):
            code = boundary.main(["ordinary", "--input", str(path), "--output", str(output)])
        self.assertEqual(code, 2)
        records = list(output.glob("*-result.json"))
        self.assertEqual(len(records), 1)
        result = json.loads(records[0].read_bytes())
        self.assertEqual(result["reason"], "real_provider_unavailable")
        self.assertFalse(result["provider_process_receipt_present"])
        self.assertFalse(result["model_execution_attested"])
        self.assertFalse(result["provider_invoked"])


    def test_registered_task_arm_round_path_is_accepted_by_the_unchanged_adapter(self):
        from tools.hia_macro_exec_adapter import (
            adapt, DISABLED_FEATURES, ENABLED_DEPENDENCIES, EXACT_SKIP_SKILL_WARNING,
        )
        from tools.hia_macro_multistep_provider import command
        provider, evidence = AuthoredProviderFixture(), self.evidence()
        config = {"schema": "hepta.hia.explicit-codex-launch-config.v3",
                  "campaign_root": str(evidence.root), "task_ids": ["fixture-task"],
                  "model": "authored-fixture-model", "real_cli": {"path": "/authored/real-cli"},
                  "disabled_features": list(DISABLED_FEATURES),
                  "enabled_dependencies": list(ENABLED_DEPENDENCIES),
                  "registered_startup_warnings": [EXACT_SKIP_SKILL_WARNING]}
        provider.launcher_binding = {"schema": "hepta.hia.explicit-codex-binding.v2",
                                     "configuration": config}
        result = self.run_boundary(provider=provider, evidence=evidence)
        output = Path(result["provider_output"])
        self.assertEqual(output, evidence.root / "provider-fixture-task-ordinary-1")
        self.assertEqual(provider.calls[0]["output"], str(output))
        invocation = command("/authored/launcher", config["model"], "low", output)
        actual, selected = adapt(invocation[1:], output / "cwd", config)
        self.assertEqual(selected, output)
        self.assertEqual(actual[0], "/authored/real-cli")
        with self.assertRaises(ValueError):
            adapt(invocation[1:], evidence.root / "unregistered-boundary" / "cwd", config)

    def test_foreign_launcher_matrix_or_task_is_refused_before_controller(self):
        for root, task_ids in (("/foreign/matrix", ["fixture-task"]),
                               (None, ["another-task"])):
            provider, evidence = AuthoredProviderFixture(), self.evidence()
            provider.launcher_binding = {
                "schema": "hepta.hia.explicit-codex-binding.v2",
                "configuration": {
                    "schema": "hepta.hia.explicit-codex-launch-config.v3",
                    "campaign_root": root or str(evidence.root), "task_ids": task_ids}}
            with patch.object(boundary, "advise_ordinary") as choose, self.assertRaises(MacroPolicyRejected):
                self.run_boundary(provider=provider, evidence=evidence)
            choose.assert_not_called()
            self.assertEqual(provider.calls, [])

    def test_public_task_id_cannot_escape_original_provider_output(self):
        provider = AuthoredProviderFixture()
        value = state(provider)
        for task in ({"id": "../escape"}, {"id": "."}, {}, None):
            current = request(value)
            current["task"] = task
            with self.assertRaises(MacroPolicyRejected):
                boundary.dispatch_once(wire(value), mode="ordinary", request=current,
                    readiness={"unsettled_owners": [], "adoption_arguments": {}},
                    provider=provider, evidence=self.evidence())
        self.assertEqual(provider.calls, [])

    def test_contradictory_provider_content_status_is_not_accepted(self):
        provider = AuthoredProviderFixture()
        provider.change = lambda receipt: receipt.update(recoverable_content_rejection=True)
        result = self.run_boundary(provider=provider)
        self.assertEqual(result["action"], "blocked")
        self.assertIsNone(result["proposal"])
        self.assertFalse(result["observed_costs"]["complete"])
        self.assertEqual(len(provider.calls), 1)
        self.assertIsNotNone(provider.blocked_reason)


if __name__ == "__main__":
    unittest.main()
