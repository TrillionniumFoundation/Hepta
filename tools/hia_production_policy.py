"""Recorded original scalar policies for the separate production task profile.

Both arms consume the same finite continuation state and original allowance.
The ordinary policy enumerates every supplied robust-cost plan. NDU uses the
existing native evaluator, with the existing explicit dominated-plan stopping
guard. The original remains the incumbent and wins ties. Advice has no tool or
adoption authority and does not establish an empirical economic advantage.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import time
import types

from hepta import hia_agent_macro_policy as original
from hepta import hia_ndu_optimizer as native
from hepta import hia_ndu_scalar_selection as scalar
from tools.qualify_hia_macro_campaign import _read_regular


SCHEMA = "hepta.hia.agent.production-policy-observation.v1"
ARMS = ("ordinary", "ndu")
BUDGET = {"wall_ns": 180_000_000_000, "model_tokens": 32768}
NATIVE_TIMEOUT_NS = 1_000_000_000
SOURCE_PINS = {
    "hia_agent_macro_policy.py": {"bytes": 30156,
        "sha256": "acf1a58d2a8048656774dcebb3f5c785a9dcf82b4c8db5aa455058207ea2ba83"},
    "hia_ndu_optimizer.py": {"bytes": 11464,
        "sha256": "a8cf6b21015f591a34f6a733a5e6f3def6db3a48b940f057fc8c9a7b7f237c0d"},
    "hia_ndu_scalar_selection.py": {"bytes": 7110,
        "sha256": "280e287cde21fec7e49f38c07ada2f9f15a9b3c7fd8038432951abbf4b95f101"},
}


def require(condition, message):
    if not condition:
        raise ValueError("production policy: " + message)


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def source_identity():
    captured = {}
    for module in (original, native, scalar):
        path = Path(module.__file__)
        raw = _read_regular(path, 1 << 20)
        require(path.name in SOURCE_PINS and pin(raw) == SOURCE_PINS[path.name],
                "original policy or native admission source changed")
        captured[str(path)] = raw
    require(original._native_rank is native._native_rank
            and original.resolve_scalar_selection is scalar.resolve_scalar_selection,
            "original evaluator bindings changed")
    return captured


def retain_native_observation(observation, evidence):
    """Retain bounded originals, including failed native attempts, exactly once."""
    require(type(observation) is dict
            and observation.get("schema") == "hepta.hia.ndu-native-observation.v1"
            and type(observation.get("stdin")) is bytes, "original native observation required")
    record = deepcopy(observation)
    raw = record.pop("stdin")
    record["stdin_sha256"] = evidence.put(raw, binary=True)
    record["stdin_bytes"] = len(raw)
    if record["pump"] is not None:
        for name in ("stdout", "stderr"):
            raw = record["pump"].pop(name)
            require(type(raw) is bytes, "original native pump stream required")
            record[name + "_sha256"] = evidence.put(raw, binary=True)
            record[name + "_bytes"] = len(raw)
    return evidence.put(record)


def _observed_ndu(raw, bridge, evidence, observations):
    """Bind only the existing optional recorder without changing policy code.

    A fresh function object retains the identical original code, defaults and
    every global binding except _native_rank. That one wrapper calls the same
    original function with its existing observer parameter and returns its
    result unchanged. The imported policy module is never monkey-patched.
    """
    selected = original.advise_macro
    bindings = selected.__globals__.copy()
    rank = bindings["_native_rank"]
    require(rank is native._native_rank, "native function identity changed")
    invocations = []

    def observed_rank(*args, **kwargs):
        require("observer" not in kwargs and not invocations, "one original native dispatch only")
        invocations.append({"argument_count": len(args), "timeout_s": kwargs.get("timeout_s")})
        return rank(*args, **kwargs,
            observer=lambda value: observations.append(retain_native_observation(value, evidence)))

    bindings["_native_rank"] = observed_rank
    observed = types.FunctionType(selected.__code__, bindings, selected.__name__,
                                  selected.__defaults__, selected.__closure__)
    observed.__kwdefaults__ = deepcopy(selected.__kwdefaults__)
    require(observed.__code__ is selected.__code__ and all(
        bindings[key] is value for key, value in selected.__globals__.items() if key != "_native_rank"),
        "recording changed an original policy binding")
    advice = observed(raw, bridge=bridge, timeout_ns=NATIVE_TIMEOUT_NS, skip_dominated_native=True)
    require(len(invocations) == len(observations) and len(invocations) <= 1,
            "every original native attempt needs its complete retained observation")
    require(original.advise_macro is selected and original._native_rank is rank,
            "original policy module was mutated")
    return advice, len(invocations)


def advise(raw, arm, *, bridge, evidence):
    """Observe one policy decision; the outer Journal charges its whole interval.

    Advice's nested controller ledger is retained for audit but is not added
    again to the Journal. The runner rebuilds its next state from actual outer
    events and rechecks the original absolute deadline before every tool call.
    """
    started = time.monotonic_ns()
    require(type(raw) is bytes and arm in ARMS, "immutable state and registered arm required")
    state = original._decode(raw)
    original._state(state)
    require(state["budget"] == BUDGET, "original production wall/token allowance differs")
    sources = source_identity()
    observations = []
    calls = 0
    if arm == "ordinary":
        advice = original.advise_ordinary(raw)
    else:
        advice, calls = _observed_ndu(raw, bridge, evidence, observations)
    require(all(_read_regular(Path(path), 1 << 20) == before for path, before in sources.items()),
            "original policy source changed during observation")
    selected = advice["selected_id"]
    require(selected == "abstain" or selected in {row["id"] for row in state["plans"]},
            "policy selected an undisclosed continuation")
    result = {"schema": SCHEMA, "arm": arm, "state_sha256": sha256(raw).hexdigest(),
        "original_state": state, "advice": advice,
        "selected_id": selected, "next_action": advice["next_action"], "status": advice["status"],
        "original_sources": {Path(path).name: pin(value) for path, value in sources.items()},
        "native_attempts": calls, "native_original_observations": observations,
        "native_attempt_scope": "original scalar evaluator dispatches, including failures before process start",
        "native_arithmetic_and_binding_role_call_count": None,
        "all_native_role_wall_costs_in_outer_interval": True,
        "native_ndu_evaluated": advice["native_ndu_evaluated"],
        "native_stopping_guard": "original explicit dominated-plan guard enabled",
        "ordinary_strategy": "all supplied finite robust-cost plans; incumbent wins ties",
        "adaptation_scope": "a new state from actual prior public feedback and original remaining allowance",
        "learned_or_recursive_macro_dynamics_claimed": False,
        "baseline_eligible": True, "decision_authorizes_adoption": False,
        "native_recording_binding_only": arm == "ndu",
        "nested_advice_ledger_charged_again": False,
        "wall_ns": time.monotonic_ns()-started, "authority": "DENY_ALL",
        "economic_benefit_established": False}
    result["evidence_sha256"] = evidence.put(result)
    return result


def state_from_observations(*, context_sha256, objective_sha256, agent_sha256,
                            installation, generation, ledger, stop_remaining_ns, plans):
    """Preserve the exact disclosed baseline and forecast support for both arms."""
    state = {"schema": original.STATE_SCHEMA, "context_sha256": context_sha256,
        "objective_sha256": objective_sha256, "agent_sha256": agent_sha256,
        "installation": deepcopy(installation), "generation": generation,
        "budget": deepcopy(BUDGET), "ledger": deepcopy(ledger),
        "stop_remaining_ns": stop_remaining_ns, "plans": deepcopy(plans)}
    original._state(state)
    return original.wire(state)
