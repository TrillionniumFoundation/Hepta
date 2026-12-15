"""Macro control admissions and evidence gates; fixtures are not economic results."""
from copy import deepcopy
import contextlib
import io
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_agent_macro_policy import (ACTIONS, COMPARISON_SCHEMA, PHASES,
    STATE_SCHEMA, MacroPolicyRejected, advise_macro, advise_ordinary, assess_macro_comparison,
    digest, ledger_totals, wire)
from hepta.hia_ndu_optimizer import OptimizationRejected
from tests.hia_ndu_scalar_fixture import fixture_rank


def entry(identity="m1", phase="model", wall=1000, tokens=100, status="completed"):
    return {"id": identity, "phase": phase, "status": status, "wall_ns": wall,
            "model_tokens": tokens, "receipt_sha256": digest(identity)}


def state():
    return {"schema": STATE_SCHEMA, "context_sha256": "1"*64, "objective_sha256": "2"*64,
            "agent_sha256": "3"*64, "installation": {"worker_sha256": "4"*64,
            "backend_sha256": "5"*64, "catalog_sha256": "6"*64}, "generation": 1,
            "budget": {"wall_ns": 10_000_000_000, "model_tokens": 10000},
            "ledger": [entry()], "stop_remaining_ns": 900_000_000,
            "plans": [{"id": "measure", "actions": ["evaluate", "stop"],
            "remaining_cost_ns": 100000, "uncertainty_ns": 10, "model_tokens": 0,
            "support_sha256": "7"*64}]}


def registration(data):
    data["registration_sha256"] = digest({key: data[key] for key in (
        "agent_sha256", "objective_sha256", "budget", "task_inventory", "minimum_gain_ns")})
    for arm in data.get("arms", []):
        arm["registration_sha256"] = data["registration_sha256"]
    return data


def comparison():
    result = {"schema": COMPARISON_SCHEMA, "registration_sha256": "1"*64,
              "agent_sha256": "2"*64, "objective_sha256": "3"*64,
              "budget": {"wall_ns": 1_000_000_000, "model_tokens": 100000},
              "task_inventory": [], "minimum_gain_ns": 1, "arms": []}
    for i in range(8):
        result["task_inventory"].append({"id": "task" + str(i), "input_sha256": digest([i, "input"]),
            "qualification": "synthetic_fixture", "qualification_receipt_sha256": digest([i, "qualification"])})
    for arm, cost in (("fixed", 110), ("greedy", 100), ("ordinary", 90), ("ndu", 80)):
        observations = []
        for task in result["task_inventory"]:
            ledger = [entry("model", "model", cost, 100), entry("use", "future_use", cost, 0)]
            observations.append({"task_id": task["id"], "input_sha256": task["input_sha256"],
                "qualification_receipt_sha256": task["qualification_receipt_sha256"],
                "status": "completed", "result_receipt_sha256": digest([arm, task["id"]]), "correct": True,
                "ledger": ledger, "phase_inventory": {phase: {"performed": phase in {"model", "future_use"},
                "receipt_sha256": digest([phase, arm, task["id"]])} for phase in PHASES},
                "native_ndu_receipts": [digest(["native", task["id"]])] if arm == "ndu" else []})
        result["arms"].append({"strategy": arm, "agent_sha256": result["agent_sha256"],
            "registration_sha256": "1"*64, "budget": deepcopy(result["budget"]), "observations": observations})
    return registration(result)


class MacroAdviceTests(unittest.TestCase):
    def test_missing_native_bridge_is_blocked_and_charged(self):
        data = state()
        before = deepcopy(data)
        result = advise_macro(wire(data))
        self.assertEqual(result["reason"], "native_bridge_unavailable")
        self.assertFalse(result["native_ndu_evaluated"])
        self.assertGreater(result["ledger_entry"]["wall_ns"], 0)
        self.assertEqual(len(result["next_state"]["ledger"]), 2)
        self.assertEqual(data, before)
        self.assertFalse(result["net_benefit_established"])

    def test_unknown_cost_never_becomes_free(self):
        for field in ("wall_ns", "model_tokens", "receipt_sha256"):
            data = state()
            data["ledger"][0][field] = None
            with self.subTest(field=field), patch("hepta.hia_agent_macro_policy._native_rank") as rank:
                result = advise_macro(wire(data), bridge={"binary": "unused"})
                self.assertEqual(result["reason"], "unknown_observed_costs")
                rank.assert_not_called()

    def test_exhausted_lifecycle_budget_cannot_be_renewed(self):
        data = state()
        data["budget"]["wall_ns"] = 1
        with patch("hepta.hia_agent_macro_policy._native_rank") as rank:
            first = advise_macro(wire(data), bridge={})
            second = advise_macro(wire(first["next_state"]), bridge={})
            rank.assert_not_called()
        self.assertEqual(first["reason"], "lifecycle_budget_exhausted")
        self.assertGreater(second["observed_costs"]["observed_wall_ns"], first["observed_costs"]["observed_wall_ns"])

    def test_real_adapter_boundary_is_explicit_and_snapshot_bound(self):
        # Mock only the process boundary; this proves orchestration, not NDU use.
        data = state()
        with patch("hepta.hia_agent_macro_policy._native_rank", side_effect=fixture_rank) as rank:
            result = advise_macro(wire(data), bridge={"binary": "bound", "build_receipt": "bound"})
        self.assertEqual(rank.call_count, 1)
        self.assertEqual(result["next_action"], "evaluate")
        request = rank.call_args.args[1]
        self.assertEqual(request["schema"], "hepta.hia.ndu-request.v1")
        self.assertNotEqual(request["objective_sha256"], data["objective_sha256"])
        self.assertEqual(result["state_sha256"], digest(data))
        self.assertFalse(result["execution_authorized"])
        self.assertEqual(result["authority"], "DENY_ALL")

    def test_native_ambiguity_records_caller_choice_inside_frontier(self):
        data = state()
        data["plans"].append({**deepcopy(data["plans"][0]), "id": "alpha"})
        with patch("hepta.hia_agent_macro_policy._native_rank", side_effect=fixture_rank):
            result = advise_macro(wire(data), bridge={})
        self.assertEqual(result["selected_id"], "alpha")
        self.assertEqual(result["reason"], "caller_pareto_tie_macro_advice")
        self.assertIsNone(result["native_response"]["advisory_recommendation"])
        self.assertEqual(result["selection_resolution"]["selection_source"], "caller_pareto_tie_policy")
        self.assertGreater(result["ledger_entry"]["wall_ns"], 0)
        self.assertFalse(result["net_benefit_established"])

    def test_inconsistent_frontier_is_blocked_and_retained_as_rejected(self):
        def malformed(bridge, request, **kwargs):
            response, identity = fixture_rank(bridge, request, **kwargs)
            response["pareto_frontier"] = ["abstain"]
            return response, identity
        with patch("hepta.hia_agent_macro_policy._native_rank", side_effect=malformed):
            result = advise_macro(wire(state()), bridge={})
        self.assertEqual(result["status"], "BLOCKED")
        self.assertEqual(result["selected_id"], "abstain")
        self.assertEqual(result["next_action"], "stop")
        self.assertEqual(result["ledger_entry"]["status"], "rejected")
        self.assertEqual(result["reason"], "native_evaluator_rejected")
        self.assertIsNotNone(result["native_response"])
        self.assertIsNone(result["selection_resolution"])

    def test_native_failure_remains_in_costed_next_state(self):
        with patch("hepta.hia_agent_macro_policy._native_rank", side_effect=OptimizationRejected("source identity differs")):
            result = advise_macro(wire(state()), bridge={})
        self.assertEqual(result["reason"], "native_evaluator_rejected")
        self.assertGreater(result["observed_costs"]["failed_attempt_wall_ns"], 0)
        self.assertEqual(result["selected_id"], "abstain")

    def test_ledger_identity_is_reserved_before_native_work(self):
        data = state()
        data["ledger"][0]["id"] = "controller.1"
        with patch("hepta.hia_agent_macro_policy._native_rank") as rank:
            with self.assertRaisesRegex(MacroPolicyRejected, "id collision"):
                advise_macro(wire(data), bridge={})
            rank.assert_not_called()

    def test_malformed_native_response_is_a_retained_rejection(self):
        with patch("hepta.hia_agent_macro_policy._native_rank", side_effect=TypeError("invalid response field")):
            result = advise_macro(wire(state()), bridge={})
        self.assertEqual(result["reason"], "native_evaluator_rejected")
        self.assertEqual(result["ledger_entry"]["status"], "rejected")
        self.assertFalse(result["recursive_utility_evaluated"])

    def test_native_runtime_overrun_abstains_without_refund(self):
        data = state()
        data["budget"]["wall_ns"] = 1_000_000
        with patch("hepta.hia_agent_macro_policy.time.perf_counter_ns", side_effect=[0, 10, 20, 2_000_000, 2_000_010]), patch(
            "hepta.hia_agent_macro_policy._native_rank", side_effect=fixture_rank):
            result = advise_macro(wire(data), bridge={})
        self.assertEqual(result["reason"], "budget_exhausted_after_native")
        self.assertEqual(result["selected_id"], "abstain")
        self.assertGreater(result["observed_costs"]["observed_wall_ns"], data["budget"]["wall_ns"])

    def test_request_preparation_exhaustion_blocks_native_and_is_charged(self):
        for preparation_ns, guard_enabled in ((999_000, False), (1_000_000, False),
                                               (999_000, True), (1_000_000, True)):
            data = state()
            data["budget"]["wall_ns"] = 1_000_000
            before = deepcopy(data)
            clock = [0]

            def prepare(value):
                result = digest(value)
                if isinstance(value, dict) and set(value) == {"state", "plan"}:
                    clock[0] += preparation_ns
                return result

            with self.subTest(preparation_ns=preparation_ns, guard_enabled=guard_enabled), patch(
                "hepta.hia_agent_macro_policy.time.perf_counter_ns", side_effect=lambda: clock[0]
            ), patch("hepta.hia_agent_macro_policy.digest", side_effect=prepare), patch(
                "hepta.hia_agent_macro_policy._native_rank"
            ) as rank:
                result = advise_macro(wire(data), bridge={}, skip_dominated_native=guard_enabled)
                rank.assert_not_called()
                self.assertEqual(result["reason"], "budget_exhausted_before_native")
                self.assertEqual(result["status"], "BLOCKED")
                self.assertEqual(result["selected_id"], "abstain")
                self.assertEqual(result["next_action"], "stop")
                self.assertIsNotNone(result["native_request"])
                self.assertIsNone(result["native_response"])
                self.assertFalse(result["native_ndu_evaluated"])
                self.assertEqual(result["ledger_entry"]["status"], "rejected")
                self.assertEqual(result["controller_wall_ns"], preparation_ns)
                self.assertEqual(result["observed_costs"]["observed_wall_ns"], 1000 + preparation_ns)
                self.assertEqual(result["next_state"]["budget"], before["budget"])
                self.assertEqual(data, before)

    def test_request_preparation_reduces_native_timeout_without_renewal(self):
        for timeout_ns, guard_enabled in ((1_000_000, False), (200_000, False),
                                         (1_000_000, True), (200_000, True)):
            data = state()
            data["budget"]["wall_ns"] = 1_000_000
            clock = [0]

            def prepare(value):
                result = digest(value)
                if isinstance(value, dict) and set(value) == {"state", "plan"}:
                    clock[0] += 400_000
                return result

            def rank(bridge, request, *, timeout_s):
                self.assertEqual(timeout_s, min(timeout_ns, 599_000) / 1_000_000_000)
                clock[0] += 20_000
                return fixture_rank(bridge, request, timeout_s=timeout_s)

            with self.subTest(timeout_ns=timeout_ns, guard_enabled=guard_enabled), patch(
                "hepta.hia_agent_macro_policy.time.perf_counter_ns", side_effect=lambda: clock[0]
            ), patch("hepta.hia_agent_macro_policy.digest", side_effect=prepare), patch(
                "hepta.hia_agent_macro_policy._native_rank", side_effect=rank
            ) as native:
                result = advise_macro(wire(data), bridge={}, timeout_ns=timeout_ns,
                                      skip_dominated_native=guard_enabled)
                native.assert_called_once()
                self.assertEqual(result["selected_id"], "measure")
                self.assertEqual(result["controller_wall_ns"], 420_000)
                self.assertEqual(result["observed_costs"]["observed_wall_ns"], 421_000)
                self.assertEqual(result["ledger_entry"]["status"], "completed")
                self.assertEqual(result["authority"], "DENY_ALL")
                self.assertFalse(result["execution_authorized"])

    def test_plan_model_token_overrun_is_hard_violation(self):
        data = state()
        data["plans"][0]["model_tokens"] = data["budget"]["model_tokens"]
        with patch("hepta.hia_agent_macro_policy._native_rank", side_effect=fixture_rank) as rank:
            advise_macro(wire(data), bridge={})
        self.assertTrue(rank.call_args.args[1]["candidates"][1]["hard_violation"])

    def test_final_controller_check_withdraws_stale_native_advice_but_keeps_its_evidence(self):
        from tools.qualify_hia_macro_campaign import _validate_native_advice
        data = state()
        data["budget"]["wall_ns"] = 2000
        data["plans"][0].update(remaining_cost_ns=600, uncertainty_ns=100)
        # Source-bound native transport is replaced by a deterministic fixture;
        # this checks only caller budgeting, not native NDU qualification.
        with patch("hepta.hia_agent_macro_policy.time.perf_counter_ns", side_effect=[0, 100, 100, 200, 301]), patch(
                "hepta.hia_agent_macro_policy._native_rank", side_effect=fixture_rank) as rank:
            result = advise_macro(wire(data), bridge={})
        self.assertEqual(rank.call_count, 1)
        self.assertEqual(result["selected_id"], "abstain")
        self.assertEqual(result["next_action"], "stop")
        self.assertEqual(result["reason"], "budget_exhausted_after_controller")
        self.assertEqual(result["selection_resolution"]["selected_id"], "measure")
        self.assertEqual(result["native_response"]["advisory_recommendation"], "measure")
        self.assertTrue(result["native_ndu_evaluated"])
        self.assertIsNotNone(result["native_identity"])
        self.assertFalse(result["final_budget_check"]["feasible"])
        self.assertEqual(result["final_budget_check"]["remaining_wall_ns"], 699)
        self.assertEqual(result["controller_wall_ns"], 301)
        self.assertEqual(result["observed_costs"]["observed_wall_ns"], 1301)
        self.assertEqual(result["next_state"]["budget"], data["budget"])
        self.assertFalse(result["execution_authorized"])
        self.assertFalse(result["net_benefit_established"])
        before_replay = deepcopy(result)
        self.assertTrue(_validate_native_advice(data, result, "abstain", 302))
        self.assertEqual(result, before_replay)

    def test_final_native_advice_boundary_does_not_round_up_or_discard_available_time(self):
        from tools.qualify_hia_macro_campaign import _validate_native_advice
        for elapsed, cost, uncertainty, remaining in ((300, 600, 100, 700), (299, 600, 100, 701),
                                                       (1000, 0, 0, 0), (1001, 0, 0, -1)):
            data = state()
            data["budget"]["wall_ns"] = 2000
            data["plans"][0].update(remaining_cost_ns=cost, uncertainty_ns=uncertainty)
            with self.subTest(elapsed=elapsed), patch(
                    "hepta.hia_agent_macro_policy.time.perf_counter_ns", side_effect=[0, 100, 100, 200, elapsed]), patch(
                    "hepta.hia_agent_macro_policy._native_rank", side_effect=fixture_rank):
                result = advise_macro(wire(data), bridge={})
            feasible = cost + uncertainty <= remaining
            self.assertEqual(result["selected_id"], "measure" if feasible else "abstain")
            self.assertEqual(result["final_budget_check"]["feasible"], feasible)
            self.assertEqual(result["final_budget_check"]["remaining_wall_ns"], remaining)
            self.assertEqual(result["observed_costs"]["observed_wall_ns"], 1000 + elapsed)
            self.assertTrue(result["native_ndu_evaluated"])
            self.assertTrue(_validate_native_advice(data, result, result["selected_id"], elapsed + 1))

    def test_native_campaign_replay_preserves_tie_selection_and_failed_attempt_costs(self):
        from tools.qualify_hia_macro_campaign import _validate_native_advice
        data = state()
        data["ledger"].append(entry("failed-search", "search", 25, 0, "failed"))
        data["budget"]["wall_ns"] = 2025
        data["plans"][0].update(remaining_cost_ns=600, uncertainty_ns=100)
        data["plans"].append({**deepcopy(data["plans"][0]), "id": "alpha"})
        with patch("hepta.hia_agent_macro_policy.time.perf_counter_ns", side_effect=[0, 100, 100, 200, 300]), patch(
                "hepta.hia_agent_macro_policy._native_rank", side_effect=fixture_rank):
            result = advise_macro(wire(data), bridge={})
        self.assertEqual(result["selected_id"], "alpha")
        self.assertIsNone(result["native_response"]["advisory_recommendation"])
        self.assertEqual(result["selection_resolution"]["selected_id"], "alpha")
        self.assertEqual(result["final_budget_check"]["remaining_wall_ns"], 700)
        self.assertEqual(result["observed_costs"]["observed_wall_ns"], 1325)
        self.assertEqual(result["observed_costs"]["failed_attempt_wall_ns"], 25)
        self.assertEqual(result["observed_costs"]["observed_model_tokens"], 100)
        self.assertTrue(_validate_native_advice(data, result, "alpha", 301))

    def test_native_campaign_does_not_invent_a_final_observation_for_legacy_advice(self):
        from tools.qualify_hia_macro_campaign import _validate_native_advice
        data = state()
        with patch("hepta.hia_agent_macro_policy.time.perf_counter_ns", side_effect=[0, 100, 100, 200, 300]), patch(
                "hepta.hia_agent_macro_policy._native_rank", side_effect=fixture_rank):
            legacy = advise_macro(wire(data), bridge={})
        # Model the original successful format, which did not retain either
        # timing field. This is a compatibility fixture, not a native receipt.
        legacy.pop("decision_elapsed_ns")
        legacy.pop("final_budget_check")
        receipt = {key: value for key, value in legacy.items()
            if key not in {"ledger_entry", "next_state", "observed_costs", "controller_wall_ns"}}
        legacy["ledger_entry"]["receipt_sha256"] = digest(receipt)
        legacy["next_state"]["ledger"][-1] = deepcopy(legacy["ledger_entry"])
        before = deepcopy(legacy)
        self.assertFalse(_validate_native_advice(data, legacy, "measure", 301))
        self.assertEqual(legacy, before)

    def test_native_campaign_preserves_current_abstention_paths_without_inventing_final_checks(self):
        from tools.qualify_hia_macro_campaign import _validate_native_advice
        for mode in ("empty", "stop_guard", "after_native"):
            data = state()
            data["budget"]["wall_ns"] = 2000
            data["plans"][0].update(remaining_cost_ns=600, uncertainty_ns=100)
            if mode == "empty":
                data["plans"] = []
            elif mode == "stop_guard":
                data["plans"][0].update(remaining_cost_ns=data["stop_remaining_ns"], uncertainty_ns=0)
            ticks = ([0, 100, 100, 1001, 1100] if mode == "after_native" else
                     [0, 100, 100, 300] if mode == "empty" else [0, 100, 300])
            with self.subTest(mode=mode), patch(
                    "hepta.hia_agent_macro_policy.time.perf_counter_ns", side_effect=ticks), patch(
                    "hepta.hia_agent_macro_policy._native_rank", side_effect=fixture_rank):
                result = advise_macro(wire(data), bridge={}, skip_dominated_native=mode == "stop_guard")
            self.assertEqual(result["selected_id"], "abstain")
            self.assertIn("decision_elapsed_ns", result)
            self.assertNotIn("final_budget_check", result)
            self.assertFalse(_validate_native_advice(data, result, "abstain", ticks[-1] + 1))
            self.assertEqual(result["observed_costs"]["observed_wall_ns"], 1000 + ticks[-1])

    def test_mutable_duplicate_and_nonfinite_inputs_rejected(self):
        for raw in (state(), b'{"schema":1,"schema":2}', b'{"a":NaN}', b'[' * 40 + b']' * 40):
            with self.subTest(raw=str(raw)[:40]), self.assertRaises(MacroPolicyRejected):
                advise_macro(raw)

    def test_malformed_plans_and_boolean_costs_are_not_admitted(self):
        mutations = [lambda d: d["plans"][0].update(actions=["stop", "emit"]),
                     lambda d: d["plans"][0].update(actions=["arbitrary-code", "stop"]),
                     lambda d: d["plans"][0].update(remaining_cost_ns=True),
                     lambda d: d["plans"][0].update(uncertainty_ns=-1),
                     lambda d: d["plans"].append(deepcopy(d["plans"][0])),
                     lambda d: d["installation"].update(worker_sha256="0"*64)]
        for mutation in mutations:
            data = state()
            mutation(data)
            with self.subTest(mutation=str(mutation)), self.assertRaises(MacroPolicyRejected):
                advise_macro(wire(data))

    def test_duplicate_attempts_and_receipts_cannot_be_double_charged(self):
        for extra in (entry(), dict(entry(), id="different")):
            with self.assertRaises(MacroPolicyRejected):
                ledger_totals([entry(), extra])

    def test_failed_search_and_unknown_completion_are_preserved(self):
        rows = [entry("bad", "search", 200, 0, "failed"), entry("uncertain", "adoption", 50, 0, "unknown")]
        totals = ledger_totals(rows)
        self.assertEqual(totals["failed_attempt_wall_ns"], 200)
        self.assertEqual(totals["observed_wall_ns"], 250)
        self.assertFalse(totals["complete"])


class MacroStopGuardTests(unittest.TestCase):
    def test_opt_in_empty_or_dominated_pools_stop_without_native_claim(self):
        mutations = {
            "empty": lambda d: d.update(plans=[]),
            "tie": lambda d: d["plans"][0].update(
                remaining_cost_ns=d["stop_remaining_ns"], uncertainty_ns=0),
            "more_expensive": lambda d: d["plans"][0].update(
                remaining_cost_ns=d["stop_remaining_ns"] + 1, uncertainty_ns=0),
            "uncertainty_makes_tie": lambda d: d["plans"][0].update(
                remaining_cost_ns=d["stop_remaining_ns"] - 10, uncertainty_ns=10),
            "token_infeasible": lambda d: d["plans"][0].update(
                model_tokens=d["budget"]["model_tokens"]),
            "wall_infeasible": lambda d: (d.update(stop_remaining_ns=20_000_000_000),
                d["plans"][0].update(remaining_cost_ns=10_000_000_000, uncertainty_ns=0)),
        }
        for name, change in mutations.items():
            data = state()
            change(data)
            original = deepcopy(data)
            with self.subTest(name=name), patch("hepta.hia_agent_macro_policy._native_rank") as rank:
                result = advise_macro(wire(data), bridge={"binary": "unused", "build_receipt": "unused"},
                                      skip_dominated_native=True)
                rank.assert_not_called()
            self.assertEqual(result["selected_id"], "abstain")
            self.assertEqual(result["next_action"], "stop")
            self.assertEqual(result["status"], "ADVISORY")
            self.assertEqual(result["reason"], "caller_no_feasible_strict_improvement")
            self.assertFalse(result["native_ndu_evaluated"])
            self.assertIsNone(result["native_response"])
            self.assertIsNone(result["native_identity"])
            self.assertIsNone(result["selection_resolution"])
            self.assertFalse(result["net_benefit_established"])
            self.assertFalse(result["execution_authorized"])
            guard = result["native_dispatch_guard"]
            self.assertEqual(guard["request_sha256"], digest(result["native_request"]))
            self.assertEqual(guard["competitive_plan_ids"], [])
            self.assertFalse(guard["native_identity_validated_here"])
            self.assertGreater(result["controller_wall_ns"], 0)
            self.assertEqual(result["observed_costs"]["observed_wall_ns"],
                data["ledger"][0]["wall_ns"] + result["controller_wall_ns"])
            self.assertEqual(data, original)

    def test_default_path_preserves_native_dispatch_on_empty_pool(self):
        data = state()
        data["plans"] = []
        with patch("hepta.hia_agent_macro_policy._native_rank", side_effect=fixture_rank) as rank:
            result = advise_macro(wire(data), bridge={})
        self.assertEqual(rank.call_count, 1)
        self.assertTrue(result["native_ndu_evaluated"])
        self.assertNotIn("native_dispatch_guard", result)

    def test_any_feasible_strict_improvement_keeps_original_native_path(self):
        for cost in (0, 1, 100_000):
            data = state()
            data["plans"][0].update(remaining_cost_ns=cost, uncertainty_ns=0)
            data["plans"].append({**deepcopy(data["plans"][0]), "id": "infeasible",
                "remaining_cost_ns": 0, "model_tokens": 10000})
            with self.subTest(cost=cost), patch("hepta.hia_agent_macro_policy._native_rank",
                                              side_effect=fixture_rank) as rank:
                result = advise_macro(wire(data), bridge={}, skip_dominated_native=True)
            self.assertEqual(rank.call_count, 1)
            self.assertTrue(result["native_ndu_evaluated"])
            self.assertEqual(result["selected_id"], "measure")
            self.assertFalse(result["native_dispatch_guard"]["skip_native"])
            self.assertEqual(result["native_dispatch_guard"]["competitive_plan_ids"], ["measure"])

    def test_guard_does_not_erase_unknown_costs_or_missing_bridge(self):
        for missing in ("bridge", "wall_ns", "model_tokens", "receipt_sha256"):
            data = state()
            data["plans"] = []
            if missing != "bridge":
                data["ledger"][0][missing] = None
            with self.subTest(missing=missing), patch("hepta.hia_agent_macro_policy._native_rank") as rank:
                result = advise_macro(wire(data), bridge=None if missing == "bridge" else {},
                                      skip_dominated_native=True)
                rank.assert_not_called()
            self.assertEqual(result["status"], "BLOCKED")
            self.assertEqual(result["reason"], "native_bridge_unavailable" if missing == "bridge"
                             else "unknown_observed_costs")

    def test_guard_retains_exact_input_rejections(self):
        changes = [lambda d: d["plans"][0].update(remaining_cost_ns=True),
                   lambda d: d["plans"][0].update(uncertainty_ns=-1),
                   lambda d: d["plans"][0].update(remaining_cost_ns=10**15, uncertainty_ns=1),
                   lambda d: d["plans"].append(deepcopy(d["plans"][0])),
                   lambda d: d["plans"][0].update(id="abstain"),
                   lambda d: d["plans"][0].update(model_tokens=10**8 + 1)]
        for change in changes:
            data = state()
            change(data)
            with self.subTest(change=str(change)), patch("hepta.hia_agent_macro_policy._native_rank") as rank:
                with self.assertRaises(MacroPolicyRejected):
                    advise_macro(wire(data), bridge={}, skip_dominated_native=True)
                rank.assert_not_called()
        for raw in (b'{"a":NaN}', b'{"a":Infinity}', b'{"a":1,"a":2}'):
            with self.subTest(raw=raw), self.assertRaises(MacroPolicyRejected):
                advise_macro(raw, bridge={}, skip_dominated_native=True)
        for value in (0, 1, None, "true"):
            with self.subTest(flag=value), self.assertRaises(MacroPolicyRejected):
                advise_macro(wire(state()), bridge={}, skip_dominated_native=value)

    def test_guard_preserves_q32_conversion_and_budget_checks(self):
        data = state()
        data["plans"] = []
        with patch("hepta.hia_agent_macro_policy.ns_to_ms_q32",
                   side_effect=OptimizationRejected("Q32 overflow")), self.assertRaises(OptimizationRejected):
            advise_macro(wire(data), bridge={}, skip_dominated_native=True)
        with patch("hepta.hia_agent_macro_policy.time.perf_counter_ns",
                   side_effect=[0, 20_000_000_000, 20_000_000_010]), patch(
                   "hepta.hia_agent_macro_policy._native_rank") as rank:
            result = advise_macro(wire(data), bridge={}, skip_dominated_native=True)
            rank.assert_not_called()
        self.assertEqual(result["reason"], "budget_exhausted_before_native")
        self.assertFalse(result["native_dispatch_guard"]["skip_native"])
        self.assertGreater(result["observed_costs"]["observed_wall_ns"], data["budget"]["wall_ns"])

    def test_guard_overrun_and_repeated_calls_keep_all_actual_cost(self):
        data = state()
        data["plans"] = []
        with patch("hepta.hia_agent_macro_policy.time.perf_counter_ns",
                   side_effect=[0, 10, 20_000_000_000]), patch(
                   "hepta.hia_agent_macro_policy._native_rank") as rank:
            first = advise_macro(wire(data), bridge={}, skip_dominated_native=True)
            rank.assert_not_called()
        self.assertEqual(first["status"], "BLOCKED")
        self.assertEqual(first["reason"], "budget_exhausted_after_stop_guard")
        self.assertEqual(first["controller_wall_ns"], 20_000_000_000)
        second = advise_macro(wire(first["next_state"]), bridge={}, skip_dominated_native=True)
        self.assertEqual(second["reason"], "lifecycle_budget_exhausted")
        self.assertGreater(second["observed_costs"]["observed_wall_ns"],
                           first["observed_costs"]["observed_wall_ns"])

    def test_cli_flag_is_explicit_and_cannot_change_assessment(self):
        from tools.hia_agent_macro_policy import main
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source, target = root / "state.json", root / "advice.json"
            data = state()
            data["plans"] = []
            source.write_bytes(wire(data))
            with contextlib.redirect_stdout(io.StringIO()), patch("hepta.hia_agent_macro_policy._native_rank") as rank:
                code = main(["advise", "--input", str(source), "--output", str(target),
                    "--native-binary", "unused", "--native-build-receipt", "unused", "--skip-dominated-native"])
                rank.assert_not_called()
            self.assertEqual(code, 0)
            import json
            self.assertFalse(json.loads(target.read_bytes())["native_ndu_evaluated"])
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                main(["assess", "--input", str(source), "--output", str(target), "--skip-dominated-native"])


class MacroComparisonTests(unittest.TestCase):
    def test_synthetic_success_never_closes_real_task_requirement(self):
        result = assess_macro_comparison(wire(comparison()))
        self.assertGreater(result["ndu_saving_ns"], 0)
        self.assertFalse(result["observed_scope_positive"])
        self.assertEqual(sum(reason.startswith("synthetic_task:") for reason in result["reasons"]), 8)

    def test_declared_real_evidence_remains_unauthenticated(self):
        data = comparison()
        for task in data["task_inventory"]:
            task["qualification"] = "real_agent_task"
        registration(data)
        result = assess_macro_comparison(wire(data))
        self.assertTrue(result["reported_arithmetic_positive"])
        self.assertFalse(result["observed_scope_positive"])
        self.assertFalse(result["economic_benefit_established"])
        self.assertEqual(result["p1_acceptance"], "HOLD")
        self.assertIn("original_receipts_not_independently_authenticated", result["reasons"])
        self.assertFalse(result["input_receipts_authenticated"])
        self.assertFalse(result["execution_authorized"])
        self.assertEqual(result["best_control"], "ordinary")

    def test_same_agent_and_same_budget_are_required(self):
        for field, value in (("agent_sha256", "9"*64), ("budget", {"wall_ns": 1, "model_tokens": 2}),
                             ("registration_sha256", "8"*64)):
            data = comparison()
            data["arms"][3][field] = value
            with self.subTest(field=field), self.assertRaises(MacroPolicyRejected):
                assess_macro_comparison(wire(data))

    def test_task_denominator_cannot_be_reduced(self):
        for mutation in (lambda d: d["arms"][3]["observations"].pop(),
                         lambda d: d["arms"][2]["observations"][1].update(task_id="task0"),
                         lambda d: d["arms"].pop()):
            data = comparison()
            mutation(data)
            with self.assertRaises(MacroPolicyRejected):
                assess_macro_comparison(wire(data))

    def test_failed_task_is_retained_and_blocks_win(self):
        data = comparison()
        data["arms"][3]["observations"][0].update(status="failed", correct=False)
        result = assess_macro_comparison(wire(data))
        self.assertIn("ndu:undelivered_task:task0", result["reasons"])
        self.assertEqual(result["registered_tasks"], 8)
        self.assertEqual(len(result["arm_costs"]["ndu"]), 8)

    def test_incomplete_fast_control_is_not_a_completed_gain(self):
        data = comparison()
        for arm in data["arms"][:3]:
            for row in arm["observations"]:
                row.update(status="failed", correct=False)
        result = assess_macro_comparison(wire(data))
        self.assertGreater(result["raw_ndu_wall_difference_ns"], 0)
        qualified = result["completed_comparison"]
        self.assertFalse(qualified["eligible"])
        self.assertEqual(qualified["complete_controls"], [])
        self.assertIsNone(qualified["best_complete_control"])
        self.assertIsNone(qualified["ndu_saving_ns"])
        self.assertEqual(sum(len(rows) for rows in result["arm_costs"].values()), 32)

    def test_partial_control_set_does_not_skip_strong_ordinary(self):
        data = comparison()
        data["arms"][2]["observations"][0].update(status="failed", correct=False)
        qualified = assess_macro_comparison(wire(data))["completed_comparison"]
        self.assertEqual(qualified["complete_controls"], ["fixed", "greedy"])
        self.assertEqual(qualified["best_complete_control"], "greedy")
        self.assertFalse(qualified["eligible"])
        self.assertIsNone(qualified["ndu_saving_ns"])

    def test_unknown_cost_or_missing_use_invalidates_completed_comparison(self):
        for mutation in (
            lambda row: row["ledger"][0].update(wall_ns=None),
            lambda row: row.update(result_receipt_sha256=None),
            lambda row: row["ledger"][1].update(wall_ns=0),
            lambda row: row["ledger"][0].update(model_tokens=100001),
        ):
            data = comparison()
            mutation(data["arms"][3]["observations"][0])
            qualified = assess_macro_comparison(wire(data))["completed_comparison"]
            self.assertFalse(qualified["eligible"])
            self.assertFalse(qualified["arm_eligibility"]["ndu"]["eligible"])
            self.assertIsNone(qualified["ndu_saving_ns"])

    def test_complete_comparison_preserves_arithmetic_without_attestation(self):
        result = assess_macro_comparison(wire(comparison()))
        qualified = result["completed_comparison"]
        self.assertTrue(qualified["eligible"])
        self.assertEqual(qualified["best_complete_control"], "ordinary")
        self.assertEqual(qualified["ndu_saving_ns"], 160)
        self.assertFalse(result["economic_benefit_established"])
        self.assertEqual(result["p1_acceptance"], "HOLD")

    def test_missing_phase_cannot_be_assumed_zero(self):
        data = comparison()
        data["arms"][3]["observations"][0]["phase_inventory"].pop("adoption")
        with self.assertRaises(MacroPolicyRejected):
            assess_macro_comparison(wire(data))

    def test_declared_unperformed_phase_cannot_hide_costs(self):
        data = comparison()
        data["arms"][3]["observations"][0]["phase_inventory"]["model"]["performed"] = False
        with self.assertRaises(MacroPolicyRejected):
            assess_macro_comparison(wire(data))

    def test_unknown_model_or_adoption_cost_blocks_win(self):
        data = comparison()
        row = data["arms"][3]["observations"][0]
        row["ledger"][0]["wall_ns"] = None
        row["ledger"].append(entry("adopt", "adoption", None, 0))
        row["phase_inventory"]["adoption"]["performed"] = True
        result = assess_macro_comparison(wire(data))
        self.assertIn("ndu:unknown_costs:task0", result["reasons"])

    def test_failed_search_reverses_apparent_gain(self):
        data = comparison()
        row = data["arms"][3]["observations"][0]
        row["ledger"].append(entry("loser", "search", 10000, 0, "failed"))
        row["phase_inventory"]["search"]["performed"] = True
        result = assess_macro_comparison(wire(data))
        self.assertLess(result["ndu_saving_ns"], 0)
        self.assertIn("no_full_cost_advantage_over_best_control", result["reasons"])

    def test_no_real_native_value_call_blocks_ndu_claim(self):
        data = comparison()
        data["arms"][3]["observations"][0]["native_ndu_receipts"] = []
        result = assess_macro_comparison(wire(data))
        self.assertIn("ndu:no_native_value_evaluation:task0", result["reasons"])

    def test_forecast_future_use_cannot_replace_observed_use(self):
        data = comparison()
        row = data["arms"][3]["observations"][0]
        row["ledger"] = row["ledger"][:1]
        row["phase_inventory"]["future_use"]["performed"] = False
        result = assess_macro_comparison(wire(data))
        self.assertIn("ndu:no_observed_downstream_use:task0", result["reasons"])

    def test_registration_or_input_drift_is_rejected(self):
        for mutation in (lambda d: d["task_inventory"][0].update(input_sha256="9"*64),
                         lambda d: d["arms"][3]["observations"][0].update(input_sha256="9"*64)):
            data = comparison()
            mutation(data)
            with self.assertRaises(MacroPolicyRejected):
                assess_macro_comparison(wire(data))

    def test_over_budget_work_is_retained_as_failure(self):
        data = comparison()
        data["arms"][3]["observations"][0]["ledger"][0]["model_tokens"] = 100001
        result = assess_macro_comparison(wire(data))
        self.assertIn("ndu:budget_exceeded:task0", result["reasons"])


class MacroEntryTests(unittest.TestCase):
    def test_discovered_native_helper_installation_reaches_original_cost_admission(self):
        from hepta.hia_agent_macro_discovery import macro_policy_guidance
        installation = state()["installation"]
        installation["native_helpers_sha256"] = "a" * 64
        guidance = macro_policy_guidance(installation)
        for advise in (advise_ordinary, advise_macro):
            with self.subTest(advise=advise.__name__), patch(
                    "hepta.hia_agent_macro_policy._native_rank") as rank:
                result = advise(wire(guidance["state_example"]))
                self.assertEqual(result["reason"], "unknown_observed_costs")
                self.assertEqual(result["installation"], installation)
                self.assertEqual(result["next_state"]["installation"], installation)
                self.assertFalse(result["execution_authorized"])
                rank.assert_not_called()

    def test_native_helper_selection_is_bound_without_changing_legacy_identity(self):
        # Only the native transport is replaced. This checks request custody,
        # not native execution, helper admission or NDU performance.
        results = []
        for helper in (None, "a" * 64, "b" * 64):
            data = state()
            if helper is not None:
                data["installation"]["native_helpers_sha256"] = helper
            with patch("hepta.hia_agent_macro_policy.time.perf_counter_ns",
                       side_effect=[0, 100, 200, 300, 400]), patch(
                    "hepta.hia_agent_macro_policy._native_rank", side_effect=fixture_rank) as rank:
                result = advise_macro(wire(data), bridge={})
            self.assertEqual(rank.call_count, 1)
            self.assertEqual(result["next_action"], "evaluate")
            self.assertEqual(result["state_sha256"], digest(data))
            self.assertEqual(result["installation"], data["installation"])
            self.assertEqual(result["next_state"]["installation"], data["installation"])
            self.assertEqual(result["authority"], "DENY_ALL")
            results.append(result)
        self.assertNotIn("native_helpers_sha256", results[0]["installation"])
        self.assertEqual(len({r["state_sha256"] for r in results}), 3)
        self.assertEqual(len({r["native_request"]["objective_sha256"] for r in results}), 3)
        self.assertEqual(len({r["native_request"]["candidates"][1]["support_sha256"]
                              for r in results}), 3)

    def test_optional_helper_pin_cannot_relax_installation_admission(self):
        mutations = [lambda data, value=value: data["installation"].update(
            native_helpers_sha256=value) for value in
            (None, True, "", "0" * 64, "a" * 63, "A" * 64)]
        mutations.extend([
            lambda data: data["installation"].update(native_helpers_manifest="/caller/chosen.json"),
            lambda data: data["installation"].pop("worker_sha256"),
            lambda data: data.update(installation=["a" * 64]),
        ])
        for index, mutation in enumerate(mutations):
            data = state()
            data["installation"]["native_helpers_sha256"] = "a" * 64
            mutation(data)
            for advise in (advise_ordinary, advise_macro):
                with self.subTest(index=index, advise=advise.__name__), patch(
                        "hepta.hia_agent_macro_policy._native_rank") as rank:
                    with self.assertRaises(MacroPolicyRejected):
                        advise(wire(data))
                    rank.assert_not_called()

    def test_discovery_is_source_bound_and_example_costs_are_unknown(self):
        from hepta.hia_agent_macro_discovery import macro_policy_guidance
        installation = state()["installation"]
        guidance = macro_policy_guidance(installation)
        self.assertEqual(guidance["installation"], installation)
        self.assertFalse(guidance["native_profile"]["recursive_utility_evaluated"])
        self.assertFalse(guidance["mcp_tool_registered"])
        result = advise_macro(wire(guidance["state_example"]))
        self.assertEqual(result["reason"], "unknown_observed_costs")
        installation["worker_sha256"] = "9" * 64
        self.assertNotEqual(guidance["installation"], installation)

    def test_cli_rejects_fifo_and_oversized_file_before_reading(self):
        from hepta.hia_agent_macro_policy import MAX_INPUT_BYTES
        from tools.hia_agent_macro_policy import _read_input
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "evidence"
            with path.open("wb") as stream:
                stream.truncate(MAX_INPUT_BYTES + 1)
            with self.assertRaises(MacroPolicyRejected):
                _read_input(path)
            path.unlink()
            os.mkfifo(path)
            with self.assertRaises(MacroPolicyRejected):
                _read_input(path)

    def test_cli_output_never_overwrites_a_file_or_symlink_target(self):
        from tools.hia_agent_macro_policy import main
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source, target, link = root / "state.json", root / "retained.json", root / "link.json"
            source.write_bytes(wire(state()))
            target.write_bytes(b"keep")
            link.symlink_to(target)
            for output in (target, link):
                with contextlib.redirect_stderr(io.StringIO()):
                    code = main(["advise", "--input", str(source), "--output", str(output)])
                self.assertEqual(code, 2)
                self.assertEqual(target.read_bytes(), b"keep")


if __name__ == "__main__":
    unittest.main()
