"""Fresh modern Core proof consumption for explicitly selected NDU ranking.

This is a proof router and exact report consumer, not a new semantic model.
The existing compositional checker owns all Core/SMT obligations. Ranking is
advisory and cannot grant native publication, loading or multiversion authority.
"""
from __future__ import annotations

from hashlib import sha256
import importlib
import json


from .hia_optimization import SCALAR_CFG_PROFILE, RESOURCE_V89_PROFILE
from .hia_translation_validation import PROFILE as LEGACY_PROFILE


MODERN_RANK_SCHEMA = "hepta.hia.ndu-optimization.v2"
MODERN_PROFILES = (SCALAR_CFG_PROFILE, RESOURCE_V89_PROFILE)
PROOF_PROFILES = (LEGACY_PROFILE, *MODERN_PROFILES)


def _wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def _same(left, right):
    return _wire(left) == _wire(right)



def ranking_profile():
    """Detached API/CLI discovery; profiles and claims confer no authority."""
    from .hia_optimization import optimization_profiles
    from .hia_ndu_optimizer import SCHEMA as legacy_rank_schema
    descriptions = {row["profile"]: row for row in optimization_profiles()}
    return json.loads(_wire({
        "schema": "hepta.hia.ndu-proof-routing.v1",
        "python_api": "hepta.hia_ndu_optimizer.rank_candidates",
        "reference_cli": "hia-reference optimize --proof-profile",
        "default_profile": LEGACY_PROFILE,
        "legacy_report_schema": legacy_rank_schema,
        "modern_report_schema": MODERN_RANK_SCHEMA,
        "modern_profiles": [descriptions[name] for name in MODERN_PROFILES],
        "modern_proof_scope": "whole_module_structural_core_equivalence",
        "selected_function_only_may_change": True,
        "candidate_and_selected_pair_freshly_proved": True,
        "strict_core_first_trap_preserved": True,
        "native_return_abort_projection_used": False,
        "rank_result_is_advisory": True,
        "native_bridge_required_for_non_abstaining_rank": True,
        "native_execution_qualified": False,
        "backend_refinement_proved": False,
        "performance_proved": False,
        "recipe_profile_expanded": False,
        "modern_background_optimizer_supported": False,
        "modern_multiversion_publication_supported": False,
        "modern_installed_cli_supported": False,
        "modern_agent_mcp_supported": False,
        "receipt_grants_admission": False,
        "receipt_grants_execution": False,
        "receipt_grants_native_publication": False,
    }))


def _fields(value, expected):
    return (type(value) is dict and all(
        key in value and _same(value[key], item) for key, item in expected.items()))


def _unsat_query(value, keys):
    return (type(value) is dict and set(value) == keys
            and value.get("result") == "unsat"
            and type(value.get("smt2")) is str
            and type(value.get("smt2_sha256")) is str
            and sha256(value["smt2"].encode("utf-8")).hexdigest() == value["smt2_sha256"])


def fresh_modern_equivalence(before, after, function, timeout_ms, *, profile, target):
    """Prove this exact pair again, then consume its complete structural scope.

    The caller supplies admitted immutable Core objects, never a receipt.
    The checker retains its single total deadline and original operation and
    obligation caps. Every caller still charges this complete invocation.
    """
    from . import hia_optimization as optimization
    from .hia_optimization_models import word_model_obligation_names

    actual_profiles = (optimization.SCALAR_CFG_PROFILE, optimization.RESOURCE_V89_PROFILE)
    if MODERN_PROFILES != actual_profiles or type(profile) is not str or profile not in actual_profiles:
        raise ValueError("explicit qualified modern NDU proof profile required")
    policy = json.loads(_wire(optimization.DEFAULT_POLICY))
    policy.update(timeout_ms=timeout_ms, target=target)
    proof = optimization.verify_optimization(before, after, policy, required_profile=profile)
    if type(proof) is not dict or proof.get("status") != "verified":
        return False, proof
    try:
        left, right = before.as_dict(), after.as_dict()
        profiles = [optimization._optimization_core_profile(program)
                    for program in (before, after)]
        expected_profiles = {"base": profiles[0], "candidate": profiles[1]}
        if (type(function) is not str or function not in before.scalar_entrypoints
                or function not in after.scalar_entrypoints
                or left["schema"] not in optimization.SCALAR_CFG_CORE_SCHEMAS
                or left["schema"] != right["schema"]
                or any(item["profile"] != profile for item in profiles)):
            return False, proof
        def remainder(document):
            return {**document, "functions": [
                item for item in document["functions"] if item["name"] != function]}
        if not _same(remainder(left), remainder(right)):
            return False, proof
        scope = next(item["scope"] for item in optimization.optimization_profiles()
                     if item["profile"] == profile)
        expected = {
            "schema": optimization.SCHEMA, "status": "verified",
            "profile": profile, "required_profile": profile, "domain": scope,
            "target": target, "policy": policy,
            "policy_sha256": sha256(_wire(policy)).hexdigest(), "preconditions": [],
            "base_sha256": before.sha256, "candidate_sha256": after.sha256,
            "base_input_sha256": before.input_sha256,
            "candidate_input_sha256": after.input_sha256,
            "checker_sha256": optimization.checker_identity(),
            "core_profile_selection": expected_profiles,
            "solver": optimization._solver_identity(importlib.import_module("z3")),
            "structural_preconditions": ["both inputs pass canonical core admission",
                "identical signatures, CFG edges and ordered resource/call operations",
                "all scalar inputs in their declared finite widths; no asserted input assumptions"],
            "target_constraints": {"triple": target, "pointer_width": 64,
                "foreign_abi": "scalar-only exports", "resources": "preserve exact modeled trace",
                "optimization_budget": "policy deadline and obligation/operation limits"},
        }
        keys = set(expected) | {"obligations", "model_obligations", "resource_delta",
                                "claims", "reason", "elapsed_ns", "verification_sha256"}
        if profile == optimization.RESOURCE_V89_PROFILE:
            keys.add("resource_model")
        if (set(proof) != keys or not _fields(proof, expected)
                or type(proof.get("elapsed_ns")) is not int or proof["elapsed_ns"] < 0
                or proof.get("reason") != "all compositional scalar/effect/trap obligations are UNSAT"):
            return False, proof
        unsigned = {key: value for key, value in proof.items() if key != "verification_sha256"}
        if proof.get("verification_sha256") != sha256(_wire(unsigned)).hexdigest():
            return False, proof

        claims = {
            "whole_language_soundness_proved": False, "backend_refinement_proved": False,
            "native_execution_qualified": False, "arbitrary_rewrites_supported": False,
            "deployment_authority": False, "core_scalar_effect_equivalence_checked": True,
            "all_scalar_inputs_in_declared_widths": True,
            "cfg_and_resource_protocol_preserved": True,
        }
        word_operations = []
        if profile == optimization.SCALAR_CFG_PROFILE:
            claims.update(scalar_only_cfg_composition_checked=True,
                acyclic_scalar_call_composition_checked=True,
                returned_loan_optimization_proved=False,
                word_memory_optimization_proved=False, termination_proved=False)
            if "resource_model" in proof:
                return False, proof
        else:
            model = profiles[0]["resource_model"]
            if (not _same(model, profiles[1]["resource_model"])
                    or not _same(proof.get("resource_model"), model)):
                return False, proof
            word_operations = model["word_operations"]
            claims.update(returned_loan_contracts_preserved=True,
                closed_barrier_models_checked=True,
                word_memory_model_relations_checked=bool(word_operations),
                resource_operation_rewrites_proved=False, termination_proved=False)
        if not _same(proof.get("claims"), claims):
            return False, proof
        resource_delta = {
            "ordered_resource_operations_preserved": True,
            "before": optimization._resource_inventory(left),
            "after": optimization._resource_inventory(right),
            "allocation_failure_sequence_preserved_under_core_model": True,
            "vm_tick_count_preserved": False, "native_cost_change_measured": False,
            "resource_trace_equivalence_checked": True,
            "peak_live_bytes_change_under_core_model": 0,
        }
        if not _same(proof.get("resource_delta"), resource_delta):
            return False, proof

        functions = left["functions"]
        if profile == optimization.SCALAR_CFG_PROFILE:
            by_name = {item["name"]: item for item in functions}
            functions = [by_name[name] for name in profiles[0]["callee_order"]]
        expected_obligations = []
        for item in functions:
            for block in item["blocks"]:
                for index, (_segment, barrier) in enumerate(optimization._segments(block)):
                    expected_obligations.append({
                        "function": item["name"], "block": block["id"], "segment": index,
                        "observed": (barrier["args"] if barrier is not None
                                     else optimization._term_names(block["term"])),
                    })
        obligations = proof.get("obligations")
        query_keys = {"result", "smt2", "smt2_sha256"}
        if (type(obligations) is not list or not expected_obligations
                or len(obligations) != len(expected_obligations)
                or not all(_fields(row, expected_row)
                           and _unsat_query(row, query_keys | set(expected_row))
                           for row, expected_row in zip(obligations, expected_obligations, strict=True))):
            return False, proof
        models = proof.get("model_obligations")
        names = word_model_obligation_names(word_operations)
        if (type(models) is not list or len(models) != len(names)
                or not all(_fields(row, {"model": name})
                           and _unsat_query(row, query_keys | {"model"})
                           for row, name in zip(models, names, strict=True))):
            return False, proof
    except (KeyError, TypeError, ValueError, ImportError):
        return False, proof
    return True, proof
