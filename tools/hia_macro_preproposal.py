#!/usr/bin/env python3
"""Opt-in native/ordinary advice immediately before a real provider proposal.

The original v2 campaign is unchanged. This boundary cannot verify, emit,
adopt, load or execute HIA artifacts. Adoption inputs remain advice for the
original HIA owner, and a produced assembly string is still unverified.
"""
from __future__ import annotations

from copy import deepcopy
import argparse
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from hepta.hia_agent_macro_policy import (
    MacroPolicyRejected, _decode, _state, advise_macro, advise_ordinary,
    digest, ledger_totals, wire,
)
from tools.hia_agent_macro_policy import _read_input
from tools.hia_macro_multistep_provider import StructuredProvider, prompt_bytes
from tools.qualify_hia_macro_campaign import Evidence

SCHEMA = "hepta.hia.agent.preproposal-boundary.v1"
CONTINUE = ["propose", "verify", "emit", "evaluate", "adopt", "use", "rollback", "stop"]
ADOPT = ["adopt", "use", "rollback", "stop"]
BUDGET = {"wall_ns": 180_000_000_000, "model_tokens": 32768}


def require(condition, reason):
    if not condition:
        raise MacroPolicyRejected("E_HIA_PREPROPOSAL: " + reason)


def adoption_input_ready(arguments, state):
    """Use the current published MCP input contract, then the owner's u64 rule.

    This admits only the shape of advice. The real owner still authenticates
    issued references, checks proof/evaluation and performs conditional adoption.
    """
    from hepta.hia_agent_contract import catalog, validate as validate_arguments
    from hepta.hia_agent_store import AgentRejected, _reference_uint64
    document, current_catalog = catalog()
    try:
        records = [item for item in document["tools"] if item["name"] == "hia_adopt"]
        if len(records) != 1:
            return False
        validate_arguments(arguments, records[0]["inputSchema"])
    except AgentRejected:
        return False
    return (arguments["catalog_sha256"] == current_catalog
            and state["installation"]["catalog_sha256"] == current_catalog
            and arguments["context"]["sha256"] == state["context_sha256"]
            and all(_reference_uint64(value) is not None
                    for value in arguments["expected_current"].values())
            and len({item["sha256"] for item in arguments["verification_receipts"]})
                == len(arguments["verification_receipts"]))

def validate(raw, request, readiness):
    state = _decode(raw)
    totals = _state(state)
    require(state["generation"] <= 3, "three original proposal boundaries exhausted")
    require(all(state["budget"][k] <= BUDGET[k] for k in BUDGET),
            "profile cannot exceed original v2 allowances")
    require(len(state["ledger"]) <= 4088, "reserve original accounting capacity")
    ids = {item["id"] for item in state["ledger"]}
    require(not any(prefix + str(i) in ids for i in range(len(state["ledger"]), len(state["ledger"]) + 8)
                    for prefix in ("boundary.", "controller.")), "future accounting identity collision")
    require(type(readiness) is dict and set(readiness) == {"unsettled_owners", "adoption_arguments"},
            "explicit owner and adoption readiness required")
    pending, adoption = readiness["unsettled_owners"], readiness["adoption_arguments"]
    require(type(pending) is list and len(pending) <= 32
            and all(type(x) is str and 1 <= len(x) <= 256 for x in pending)
            and len(set(pending)) == len(pending), "bounded original unsettled owners required")
    require(type(adoption) is dict and set(adoption) <= {p["id"] for p in state["plans"]},
            "adoption input must name a supplied plan")
    for plan in state["plans"]:
        require(plan["actions"] in (CONTINUE, ADOPT), "unsupported finite continuation profile")
        require(plan["model_tokens"] > 0 if plan["actions"] == CONTINUE else plan["model_tokens"] == 0,
                "proposal needs explicit token forecast; adoption advice cannot allocate tokens")
    require(type(request) is dict and request.get("schema") == "hepta.hia.agent.multistep-provider.v2",
            "original structured provider request required")
    prompt_bytes(request)
    costs = request.get("original_budget_and_observed_costs")
    require(type(costs) is dict and costs.get("original") == state["budget"]
            and costs.get("observed") == totals, "request and macro cost prefix differ")
    require(type(request.get("history")) is list and len(request["history"]) == state["generation"] - 1,
            "history does not bind original generation")
    return state, totals


def provider_output_path(provider, request, state, mode, evidence):
    """Keep the existing launcher's registered task/arm/round path contract."""
    task = request.get("task")
    task_id = task.get("id") if type(task) is dict else None
    require(type(task_id) is str and 1 <= len(task_id) <= 128
            and task_id.isascii()
            and all(c.isalnum() or c in "_-." for c in task_id)
            and task_id not in {".", ".."}, "bounded registered public task id required")
    binding = getattr(provider, "launcher_binding", None)
    if binding is not None:
        require(type(binding) is dict, "explicit launcher binding required")
        config = binding.get("configuration")
        if binding.get("schema") == "hepta.hia.explicit-codex-binding.v2":
            require(type(config) is dict
                and config.get("schema") == "hepta.hia.explicit-codex-launch-config.v3",
                "original explicit launcher policy differs")
        else:
            from tools.hia_macro_codex0144_exec_adapter import BINDING_SCHEMA, validate_config
            from tools.hia_macro_codex0144_provider import CurrentStructuredProvider
            require(binding.get("schema") == BINDING_SCHEMA
                and isinstance(provider, CurrentStructuredProvider),
                "explicit current provider required; no schema-based fallback")
            validate_config(config)
        require(type(config.get("task_ids")) is list and task_id in config["task_ids"]
                and config.get("campaign_root") == str(evidence.root.absolute()),
                "public task or evidence root differs from the selected registered launcher")
    return evidence.root / ("provider-" + task_id + "-" + mode + "-" + str(state["generation"]))


def dispatch_once(raw, *, mode, request, readiness, provider, evidence, bridge=None):
    """One proposal at most, behind advice and the unchanged original owner.

    Return next_state, then append actual intervening HIA owner receipts before
    another decision. Supplied costs/references are not external attestation.
    An existing context/generation intent cannot be replayed into a new call;
    this interface has no resume, replacement-owner or adoption authority.
    """
    started = time.perf_counter_ns()
    require(mode in {"ordinary", "ndu"}, "explicit native or complete ordinary mode required")
    require(mode == "ndu" or bridge is None, "ordinary cannot select a native bridge")
    state, previous = validate(raw, request, readiness)
    original = deepcopy(state)
    attempt = "preproposal-" + state["context_sha256"] + "-" + str(state["generation"])
    result = {"schema": SCHEMA, "mode": mode, "input_state_sha256": digest(original),
              "original_budget": deepcopy(state["budget"]), "context_sha256": state["context_sha256"],
              "installation": deepcopy(state["installation"]), "action": "blocked", "reason": None,
              "decision": None, "provider_invoked": False, "provider_output": None, "provider_receipt": None,
              "provider_receipt_sha256": None, "provider_process_receipt_present": False, "model_execution_attested": False,
              "proposal": None, "adoption_arguments": None, "adoption_executed": False,
              "verification_bypassed": False, "receipt_references_are_authentication": False,
              "task_delivered_by_this_boundary": False, "authority": "DENY_ALL",
              "execution_authorized": False, "economic_benefit_established": False,
              "p1_acceptance": "HOLD", "unperformed_actions": [], "excluded_plans": []}
    evidence.named(attempt + "-intent.json", {
        "schema": SCHEMA, "state_sha256": digest(state), "request_sha256": digest(request),
        "readiness_sha256": digest(readiness), "mode": mode, "context_sha256": state["context_sha256"],
        "generation": state["generation"], "original_budget": state["budget"],
        "automatic_retry": False, "intent_does_not_prove_launch": True})

    def accounting(label, start, *, phase="controller", status="completed", tokens=0, output=None):
        end = time.perf_counter_ns()
        event = {"schema": SCHEMA, "context_sha256": state["context_sha256"],
                 "generation": original["generation"], "label": label, "phase": phase,
                 "status": status, "wall_ns": end - start, "model_tokens": tokens,
                 "output": output, "nested_costs_charged_separately": False}
        receipt = evidence.put(event)
        entry = {k: event[k] for k in ("phase", "status", "wall_ns", "model_tokens")}
        entry.update(id="boundary." + str(len(state["ledger"])), receipt_sha256=receipt)
        state["ledger"].append(entry)
        ledger_totals(state["ledger"])
        return end

    def finish(cursor):
        accounting("finalization before result export", cursor,
                   output={"action": result["action"], "reason": result["reason"],
                           "provider_invoked": result["provider_invoked"], "adoption_executed": False})
        costs = ledger_totals(state["ledger"])
        within = (costs["complete"] and costs["observed_wall_ns"] <= state["budget"]["wall_ns"]
                  and costs["observed_model_tokens"] <= state["budget"]["model_tokens"])
        if not within:
            result.update(action="blocked", reason="original_cost_unknown_or_budget_exceeded", proposal=None)
        result["unperformed_actions"] = [
            {"action": name, "performed": False, "model_tokens": 0, "reason": result["reason"]}
            for name in ("propose", "verify", "emit", "evaluate", "adopt", "use", "rollback")
            if name != "propose" or not result["provider_invoked"]]
        result.update(next_state=deepcopy(state), observed_costs=costs, within_original_budget=within,
                      remaining_wall_ns=state["budget"]["wall_ns"] - costs["observed_wall_ns"],
                      remaining_model_tokens=state["budget"]["model_tokens"] - costs["observed_model_tokens"],
                      measurement_endpoint="through finalization sample; exporting the final event/result is outside",
                      original_budget_increased=False, forecast_savings_counted_as_actual=False)
        evidence.named(attempt + "-result.json", result)
        return result

    if readiness["unsettled_owners"] or not previous["complete"]:
        result["reason"] = "unsettled_original_owner_or_unknown_cost"
        return finish(started)
    if provider is None:
        result["reason"] = "real_provider_unavailable"
        return finish(started)
    if getattr(provider, "blocked_reason", None) is not None:
        result["reason"] = "provider_retains_unsettled_original_attempt"
        return finish(started)
    require(digest(provider.description()) == state["agent_sha256"],
            "actual provider description differs from registered Agent")
    provider_output = provider_output_path(provider, request, state, mode, evidence)
    result["provider_output"] = str(provider_output)
    allowed = []
    for plan in state["plans"]:
        if plan["actions"] == ADOPT and not adoption_input_ready(
                readiness["adoption_arguments"].get(plan["id"]), state):
            result["excluded_plans"].append({"id": plan["id"], "reason": "missing_current_context_owner_inputs"})
        else:
            allowed.append(plan)
    state["plans"] = allowed
    cursor = accounting("owner/source/readiness and intent", started)
    advice = advise_ordinary(wire(state)) if mode == "ordinary" else advise_macro(wire(state), bridge=bridge)
    state = deepcopy(advice["next_state"])
    excluded = {"next_state", "ledger_entry", "observed_costs"}
    if mode == "ndu":
        excluded.add("controller_wall_ns")
    policy_original = {k: v for k, v in advice.items() if k not in excluded}
    require(evidence.put(policy_original) == advice["ledger_entry"]["receipt_sha256"],
            "original controller cost receipt binding differs")
    now, policy_ns = time.perf_counter_ns(), advice["controller_wall_ns"]
    require(now - cursor >= policy_ns, "controller interval is not nested")
    cursor = accounting("policy publication and surrounding work", cursor + policy_ns)
    result["decision"] = advice
    if advice["status"] != "ADVISORY":
        result["reason"] = advice["reason"]
        return finish(cursor)
    if advice["selected_id"] == "abstain":
        result.update(action="stop", reason="controller_retained_incumbent_without_proposal")
        return finish(cursor)
    selected = next(p for p in allowed if p["id"] == advice["selected_id"])
    if selected["actions"] == ADOPT:
        result.update(action="adopt_advice", reason="owner_inputs_selected_no_proposal",
                      adoption_arguments=deepcopy(readiness["adoption_arguments"][selected["id"]]))
        return finish(cursor)
    costs = ledger_totals(state["ledger"])
    remaining_wall = state["budget"]["wall_ns"] - previous["observed_wall_ns"] - (time.perf_counter_ns() - started)
    remaining_tokens = state["budget"]["model_tokens"] - costs["observed_model_tokens"]
    if (remaining_wall <= 0 or remaining_tokens <= 0
            or selected["remaining_cost_ns"] + selected["uncertainty_ns"] > remaining_wall
            or selected["model_tokens"] > remaining_tokens
            or getattr(provider, "blocked_reason", None) is not None):
        result["reason"] = "original_budget_or_owner_changed_before_dispatch"
        return finish(cursor)
    actual_request = deepcopy(request)
    actual_request["original_budget_and_observed_costs"] = {
        "original": deepcopy(state["budget"]), "observed": costs,
        "remaining_wall_ns": remaining_wall, "remaining_tokens": remaining_tokens}
    prompt_bytes(actual_request)
    cursor = accounting("exact input and final dispatch admission", cursor)
    remaining_wall = state["budget"]["wall_ns"] - previous["observed_wall_ns"] - (time.perf_counter_ns() - started)
    if remaining_wall <= 0 or selected["remaining_cost_ns"] + selected["uncertainty_ns"] > remaining_wall:
        result["reason"] = "original_wall_budget_exhausted_at_dispatch"
        return finish(cursor)
    actual_request["original_budget_and_observed_costs"].update(
        observed=ledger_totals(state["ledger"]), remaining_wall_ns=remaining_wall)
    result["provider_invoked"] = True
    try:
        receipt = provider.invoke(actual_request, evidence, provider_output,
                                  remaining_wall_ns=remaining_wall, remaining_tokens=remaining_tokens)
        result["provider_receipt"], result["provider_receipt_sha256"] = receipt, evidence.put(receipt)
        process = receipt.get("process") if type(receipt) is dict else None
        tokens = receipt.get("charged_model_tokens") if type(receipt) is dict else None
        known = type(tokens) is int and 0 <= tokens <= 100_000_000
        settled = (type(process) is dict and process.get("status") == "exited"
                   and process.get("returncode") == 0 and process.get("cleanup_confirmed") is True
                   and process.get("leader_reaped") is True and process.get("streams_complete") is True
                   and type(process.get("wall_ns")) is int and 0 <= process["wall_ns"] <= remaining_wall
                   and getattr(provider, "blocked_reason", None) is None and known and tokens <= remaining_tokens
                   and ((receipt.get("status") == "completed" and type(receipt.get("answer")) is dict
                         and set(receipt["answer"]) == {"assembly"}
                         and type(receipt["answer"]["assembly"]) is str
                         and 1 <= len(receipt["answer"]["assembly"]) <= 65536
                         and receipt.get("recoverable_content_rejection") is False)
                        or (receipt.get("status") == "failed"
                            and receipt.get("answer") is None
                            and receipt.get("recoverable_content_rejection") is True)))
        result["provider_process_receipt_present"] = type(process) is dict
        status = ("completed" if settled and receipt.get("status") == "completed"
                  else "rejected" if settled else "unknown")
        cursor = accounting("original provider invocation", cursor, phase="model", status=status,
                            tokens=tokens if known else None, output=receipt)
        if settled:
            state["generation"] += 1
            result.update(action="proposal" if status == "completed" else "proposal_rejected",
                          reason="provider_settled_proposal_still_requires_HIA_verification",
                          proposal=deepcopy(receipt.get("answer")) if status == "completed" else None)
        else:
            provider.blocked_reason = getattr(provider, "blocked_reason", None) or "original_preproposal_attempt_unsettled"
            result["reason"] = "original_provider_outcome_or_cost_unsettled"
    except Exception as error:
        provider.blocked_reason = getattr(provider, "blocked_reason", None) or "original_preproposal_attempt_unsettled"
        result["reason"] = "original_provider_dispatch_or_receipt_publication_failed"
        cursor = accounting("original provider exception", cursor, phase="model", status="unknown",
                            tokens=None, output={"type": type(error).__name__, "message": str(error)[:2048]})
    return finish(cursor)



def select_provider(binary, model, binding, profile="legacy-v3"):
    """Only an explicit profile selects the new current CLI contract."""
    require(type(binding) is dict and type(binding.get("configuration")) is dict,
            "bounded explicit launcher binding required")
    config = binding["configuration"]
    if profile == "legacy-v3":
        require(binding.get("schema") == "hepta.hia.explicit-codex-binding.v2",
                "legacy selector cannot fall through to a current provider")
        return StructuredProvider(binary, model, warnings=config["registered_startup_warnings"],
                                  launcher_binding=binding)
    require(profile == "codex-0.144.1", "unknown provider contract")
    from tools.hia_macro_codex0144_provider import CurrentStructuredProvider
    return CurrentStructuredProvider(binary, model, warnings=config["registered_startup_warnings"],
        reasoning_effort=config["reasoning_effort"], launcher_binding=binding)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("ordinary", "ndu"))
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--codex", type=Path)
    parser.add_argument("--model")
    parser.add_argument("--launcher-binding", type=Path)
    parser.add_argument("--provider-profile", choices=("legacy-v3", "codex-0.144.1"), default="legacy-v3")
    parser.add_argument("--native-binary", type=Path)
    parser.add_argument("--native-build-receipt", type=Path)
    args = parser.parse_args(argv)
    require(bool(args.native_binary) == bool(args.native_build_receipt), "native binary/receipt pair required")
    require((args.codex is None) == (args.model is None), "explicit provider/model pair required")
    bundle = _decode(_read_input(args.input))
    require(type(bundle) is dict and set(bundle) == {"state", "request", "readiness"},
            "bounded state/request/readiness bundle required")
    provider = None
    if args.codex is not None:
        require(args.launcher_binding is not None, "new actual launches require original explicit launcher binding")
        binding = _decode(_read_input(args.launcher_binding))
        provider = select_provider(args.codex, args.model, binding, args.provider_profile)
    evidence = Evidence(args.output)
    bridge = ({"binary": str(args.native_binary), "build_receipt": str(args.native_build_receipt)}
              if args.native_binary else None)
    result = dispatch_once(wire(bundle["state"]), mode=args.mode, request=bundle["request"],
                           readiness=bundle["readiness"], provider=provider, evidence=evidence, bridge=bridge)
    print(json.dumps({"action": result["action"], "reason": result["reason"],
                      "output": str(args.output), "p1_acceptance": "HOLD"}, sort_keys=True))
    return 2 if result["action"] == "blocked" else 0


if __name__ == "__main__":
    raise SystemExit(main())
