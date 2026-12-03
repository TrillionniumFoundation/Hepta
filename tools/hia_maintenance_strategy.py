"""Frozen same-objective four-arm maintenance selector with a real incumbent.

The supplied forecasts are not realized benefits. All proposal, measurement,
verification and model costs already paid are retained in the caller's ledger.
This module does not execute a model, compile a program, or authorize adoption.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json
import re

from hepta.hia_ndu_optimizer import _native_rank, ns_to_ms_q32
from hepta.hia_ndu_scalar_selection import resolve_scalar_selection

ARMS = ("fixed", "greedy", "ordinary", "ndu")
RETAIN = "retain"
ROW_FIELDS = frozenset((
    "id", "public_quality_complete", "artifact_sha256", "artifact_bytes",
    "support_sha256", "immediate_ns", "transition_ns", "future_use_ns",
    "uncertainty_ns", "remaining_execution_ns",
))
NUMERIC_FIELDS = (
    "artifact_bytes", "immediate_ns", "transition_ns", "future_use_ns",
    "uncertainty_ns", "remaining_execution_ns",
)
HEX = re.compile(r"[0-9a-f]{64}\Z")
MAX_NS = ((1 << 63) - 1) * 1_000_000 // (1 << 32)


def require(ok, message):
    if not ok:
        raise ValueError("E_HIA_MAINTENANCE_STRATEGY: " + message)


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode()


def checked_pool(pool, remaining_wall_ns, *, registered_ids=None):
    require(type(pool) is list and 1 <= len(pool) <= 4, "one incumbent and at most three proposals")
    require(type(remaining_wall_ns) is int and 0 <= remaining_wall_ns <= MAX_NS,
            "bounded exact remaining allowance")
    observed_ids = [row.get("id") if type(row) is dict else None for row in pool]
    if registered_ids is None:
        expected_ids = [RETAIN] + ["candidate." + str(i) for i in range(1, len(pool))]
    else:
        require(type(registered_ids) in {tuple, list}
                and tuple(registered_ids) == (RETAIN, "candidate.1", "candidate.2", "candidate.3"),
                "complete registered finite-domain identities")
        expected_ids = [identifier for identifier in registered_ids if identifier in observed_ids]
        require(observed_ids and observed_ids[0] == RETAIN,
                "registered incumbent must be present")
    require(observed_ids == expected_ids,
            "incumbent first and stable proposal identities required")
    rows = []
    for item in pool:
        require(type(item) is dict and set(item) == ROW_FIELDS, "closed complete cost row")
        require(type(item["public_quality_complete"]) is bool, "exact quality boolean")
        require(all(type(item[k]) is int and 0 <= item[k] <= MAX_NS for k in NUMERIC_FIELDS),
                "all costs must be known nonnegative integers")
        require(all(type(item[k]) is str and HEX.fullmatch(item[k])
                    for k in ("support_sha256", "artifact_sha256")), "whole-byte support identities")
        robust_ns = item["transition_ns"] + item["future_use_ns"] + item["uncertainty_ns"]
        require(robust_ns <= MAX_NS, "robust forecast exceeds fixed native scalar range")
        feasible = (remaining_wall_ns > 0 and item["public_quality_complete"]
                    and item["remaining_execution_ns"] <= remaining_wall_ns)
        rows.append({
            "id": "abstain" if item["id"] == RETAIN else item["id"],
            "cost_q32": ns_to_ms_q32(robust_ns) if remaining_wall_ns > 0 else None,
            "uncertainty_q32": 0,
            "resource_q32": ns_to_ms_q32(item["remaining_execution_ns"]) if remaining_wall_ns > 0 else None,
            "hard_violation": not feasible,
            "support_sha256": item["support_sha256"],
        })
    require(pool[0]["public_quality_complete"] is True, "original program must pass public checks")
    require(pool[0]["transition_ns"] == 0, "retaining the current program has no deployment forecast")
    return rows


def select(arm, pool, *, remaining_wall_ns, objective_sha256, generation,
           bridge=None, observer=None, registered_ids=None, remaining_native_ns=None):
    """Enumerate all feasible rows for ordinary; send exactly them to native NDU.

    Retain is the actual original baseline, never a relabeled new proposal.
    A tied frontier retains that baseline where possible. Unknown costs refuse
    selection. An exhausted budget is recorded and does not become a new run.
    """
    require(arm in ARMS, "unknown registered arm")
    require(type(objective_sha256) is str and HEX.fullmatch(objective_sha256), "objective digest")
    require(type(generation) is int and 1 <= generation < (1 << 64), "positive exact generation")
    require(remaining_native_ns is None or type(remaining_native_ns) is int
            and remaining_native_ns > 0, "positive remaining original native allowance")
    rows = checked_pool(pool, remaining_wall_ns, registered_ids=registered_ids)
    request = None if remaining_wall_ns == 0 else {
        "schema": "hepta.hia.ndu-request.v1",
        "objective_sha256": objective_sha256,
        "generation": generation,
        "resource_cap_q32": ns_to_ms_q32(remaining_wall_ns),
        "candidates": rows,
    }
    feasible = [row for row in rows if not row["hard_violation"]]
    incumbent = rows[0]
    result = {
        "schema": "hepta.hia.maintenance-selection.v3", "arm": arm,
        "pool": deepcopy(pool), "remaining_wall_ns": remaining_wall_ns,
        "objective_sha256": objective_sha256, "generation": generation,
        "identical_scalar_request": deepcopy(request), "native_request": None,
        "native_response": None, "native_identity": None, "selection_resolution": None,
        "selected_id": None, "decision": "unsettled", "native_ndu_evaluated": False,
        "native_abstain_semantics": "retain the frozen original program",
        "budget_exhausted": remaining_wall_ns == 0,
        "forecast_is_observed_benefit": False, "economic_benefit_established": False,
        "independent_final_quality_established": False, "authority": "ADVISORY_ONLY",
    }
    if incumbent not in feasible:
        result["reason"] = "no_budget_feasible_original_program"
        return result
    beneficial = [row for row in feasible
                  if row["id"] != "abstain" and row["cost_q32"] < incumbent["cost_q32"]]
    if arm == "fixed":
        selected = beneficial[0]["id"] if beneficial else "abstain"
    elif arm == "greedy":
        candidates = {row["id"] for row in beneficial}
        eligible = [row for row in pool if row["id"] in candidates]
        selected = (min(eligible, key=lambda x: (x["immediate_ns"], x["id"]))["id"]
                    if eligible else "abstain")
    elif arm == "ordinary":
        selected = min(feasible, key=lambda x: (
            x["cost_q32"], x["id"] != "abstain", x["id"]))["id"]
    else:
        require(bridge is not None, "NDU requires the actual admitted native bridge")
        options = {} if observer is None else {"observer": observer}
        response, identity = _native_rank(
            bridge, request, timeout_s=min(1_000_000_000, remaining_wall_ns,
                remaining_wall_ns if remaining_native_ns is None else remaining_native_ns) / 1e9, **options)
        resolution = resolve_scalar_selection(request, response)
        selected = resolution["selected_id"]
        result.update(native_request=request, native_response=response, native_identity=identity,
                      selection_resolution=resolution, native_ndu_evaluated=True)
    require(selected in {row["id"] for row in feasible}, "selection is outside the feasible pool")
    result["selected_id"] = RETAIN if selected == "abstain" else selected
    result["decision"] = "retain" if selected == "abstain" else "adopt"
    result["reason"] = "registered_controller_over_complete_same_objective_pool"
    result["pool_sha256"] = sha256(encoded(pool)).hexdigest()
    return result
