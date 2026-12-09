"""Exact current NDU binding identities and explicitly retained predecessor data.

Physical source captures remain current.  Historical readers receive separately
labelled bytes only after complete inverse and forward checks.  The numeric
equality oracle is retained unchanged; its acceptance is not current evidence.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path

from tools.hia_audit_package_successor import project

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/hia_ndu_binding_successor.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
PROFILE = "docs/HIA_NDU_BINDING_STRICT_SUCCESSOR_V1.json"
PROFILE_SHA256 = "3c9953f4149607447a796d3ac0e0d2d1a272c0699cb3caa9ec0fe92acb313b64"
RANK = "docs/HIA_NATIVE_NDU_RANK_BUILD.json"
BINDING = "examples/hia_bootstrap/ndu_rank_binding.hepta"
PACKAGE_POLICY = "examples/hia_bootstrap/ndu_package_members.hepta"
GRAPH = "examples/hia_bootstrap/release_stage_ndu_evaluator.hiastd"
PREVIOUS_RANK = {"bytes": 18096, "sha256": "1ae0f205cec0fb78f74d27a3f04b7505044fba99d741071ed5a0a22a033c3044"}
CURRENT_RANK = {"bytes": 18186, "sha256": "d0fd5efae2bc3f7b8ea621984d445fd1da34c71b3c9b0b0a431ebe60205f43b1"}
HOST_SOURCES = ("hepta/hia_ndu_rank_native.py", "tools/hia_ndu_package.py",
                "tools/hia_ndu_release_members.py", "tools/generate_hia_ndu_package_members.py")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pin(raw):
    require(type(raw) is bytes, "strict NDU relation requires complete immutable bytes")
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def profile(read):
    require(read(SELF) == EXECUTED_SOURCE, "executing strict NDU successor source differs")
    raw = read(PROFILE)
    require(sha256(raw).hexdigest() == PROFILE_SHA256, "complete strict NDU successor profile differs")
    value = json.loads(raw)
    require(value["schema"] == "hepta.hia.ndu-strict-binding-successor.v1"
            and value["previous_contract"] == PREVIOUS_RANK
            and value["current_contract"] == CURRENT_RANK
            and value["changed_roles"] == ["r12"] and value["changed_products"] == ["engine"]
            and set(value["source_relations"]) == {BINDING, PACKAGE_POLICY}
            and set(value["host_source_relations"]) == set(HOST_SOURCES)
            and value["source_count"] == 89 and value["package_input_count"] == 99
            and value["native_member_count"] == 8
            and all(value[key] is False for key in (
                "historical_acceptance_relabelled", "inventory_membership_changed",
                "whole_native_delivery_qualified", "whole_cold_qualified")),
            "strict NDU successor changed its declared domain")
    record = value["construction"]
    evidence_raw = read(record["path"])
    require(pin(evidence_raw) == {key: record[key] for key in ("bytes", "sha256")},
            "complete strict NDU native construction record differs")
    evidence = json.loads(evidence_raw)
    require(evidence["schema"] == "hepta.hia.ndu-strict-binding-construction.v1"
            and evidence["passed"] is True and evidence["source_unchanged"] is True
            and evidence["previous_contract"] == PREVIOUS_RANK
            and evidence["successor_contract"] == CURRENT_RANK
            and evidence["changed_complete_roles"] == ["r12"]
            and evidence["unchanged_complete_roles"] == 20
            and evidence["whole_cold_qualified"] is False
            and evidence["whole_release_qualified"] is False,
            "strict NDU construction record changed its bounded claim")
    for name, expected in value["unchanged_historical_oracles"].items():
        require(pin(read(name)) == expected, "historical binding oracle or evidence changed")
    return value


def predecessor(raw, relation):
    previous = project(raw, relation, reverse=True)
    require(project(previous, relation, reverse=False) == raw,
            "complete strict NDU inverse/forward replay differs")
    return previous


def retained_contract(raw, *, read):
    """Return the exact pre-strict contract for a labelled historical check."""
    selected = profile(read)
    require(pin(raw) == CURRENT_RANK, "complete current strict NDU contract differs")
    result = predecessor(raw, selected["rank_contract_relation"])
    require(pin(result) == PREVIOUS_RANK, "complete retained strict NDU contract differs")
    return result


def predecessors(read):
    """Capture current identities and return separately labelled prior inputs."""
    selected = profile(read)
    current_raw = read(RANK)
    previous_raw = predecessor(current_raw, selected["rank_contract_relation"])
    require(pin(current_raw) == CURRENT_RANK and pin(previous_raw) == PREVIOUS_RANK,
            "complete strict NDU contract endpoint differs")
    current, previous = json.loads(current_raw), json.loads(previous_raw)
    require(set(current["source_files"]) == set(previous["source_files"])
            and {name for name in current["source_files"]
                 if current["source_files"][name] != previous["source_files"][name]} == {BINDING}
            and [old["role"] for old, new in zip(previous["rank_roles"], current["rank_roles"], strict=True)
                 if old != new] == ["r12"]
            and {name for name in current["products"]
                 if current["products"][name] != previous["products"][name]} == {"engine"}
            and current["native_protocols"] == previous["native_protocols"]
            and current["source_kit_transport"] == previous["source_kit_transport"],
            "strict NDU contract changed an undeclared complete boundary")
    result = {RANK: previous_raw}
    for name, relation in {**selected["source_relations"], **selected["host_source_relations"]}.items():
        result[name] = predecessor(read(name), relation)
    require(current["source_files"][BINDING] == selected["source_relations"][BINDING]["after"]["sha256"],
            "strict binding source is not owned by the current rank contract")
    return result, selected


def inventory_successor(previous, selected):
    result = deepcopy(previous)
    domain = result["inventory"]
    require(domain["ndu_contracts"][1] == {"path": RANK, "sha256": PREVIOUS_RANK["sha256"]}
            and domain["ndu_fixed_sources"][RANK] == PREVIOUS_RANK["sha256"]
            and len(domain["ndu_fixed_sources"]) == 91 and len(domain["ndu_native_members"]) == 8,
            "retained NDU inventory differs before strict binding succession")
    relation = selected["source_relations"][BINDING]
    require(domain["ndu_fixed_sources"][BINDING] == relation["before"]["sha256"],
            "retained NDU binding source differs")
    domain["ndu_contracts"][1]["sha256"] = CURRENT_RANK["sha256"]
    domain["ndu_fixed_sources"][RANK] = CURRENT_RANK["sha256"]
    domain["ndu_fixed_sources"][BINDING] = relation["after"]["sha256"]
    result["ndu_strict_binding_successor"] = {
        "schema": selected["schema"], "profile": {"path": PROFILE, "sha256": PROFILE_SHA256},
        "previous_contract": dict(PREVIOUS_RANK), "current_contract": dict(CURRENT_RANK),
        "changed_sources": [BINDING], "changed_roles": ["r12"], "changed_products": ["engine"],
        "historical_acceptance_relabelled": False, "whole_native_delivery_qualified": False,
    }
    return result


def graph_predecessor(recipe, *, read):
    """Retain all 1211 nodes and eight publications before the strict successor."""
    selected = profile(read)
    row = selected["ndu_graph_relation"]
    raw = recipe.binary()
    if pin(raw) == row["before"]:
        return deepcopy(recipe)
    require(pin(raw) == row["after"] and len(recipe.nodes) == 1211 and len(recipe.published) == 8,
            "complete current strict NDU graph differs")
    result = deepcopy(recipe)
    for edit in row["edits"]:
        expected = (edit["operation"], edit["handle"], tuple(edit["args"]), bytes.fromhex(edit["after_hex"]))
        require(result.nodes[edit["node"]] == expected, "typed strict NDU graph node differs")
        result.nodes[edit["node"]] = (*expected[:3], bytes.fromhex(edit["before_hex"]))
    require(pin(result.binary()) == row["before"], "complete retained NDU graph inverse differs")
    replay = deepcopy(result)
    for edit in row["edits"]:
        op, handle, args, _ = replay.nodes[edit["node"]]
        replay.nodes[edit["node"]] = op, handle, args, bytes.fromhex(edit["after_hex"])
    require(replay.binary() == raw, "complete strict NDU graph forward replay differs")
    return result


def borrowed_records(root=ROOT, *, take=Path.read_bytes):
    """Explicit pre-strict inventory data for retained borrowed-u64 assertions."""
    from tests import hia_installed_resource_history as history
    capture = history._Capture(root, take)
    try:
        from tools import hia_borrowed_u64_ndu as borrowed
        replacements, selected = predecessors(capture.read)
        retained = history._NduPredecessorData(capture, replacements)
        previous, borrowed_profile = borrowed.predecessors(retained.read, strict_binding=False)
        baseline = history._ndu_current(history._NduPredecessorData(retained, previous),
                                        history._current(capture.read(history.CURRENT_FIXTURE)))
        return borrowed.inventory_successor(baseline, borrowed_profile)
    finally:
        capture.verify()
