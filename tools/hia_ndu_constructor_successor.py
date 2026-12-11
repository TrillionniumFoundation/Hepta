"""Current NDU constructor identities and complete retained predecessor data.

The physical reader always captures current files. Complete old inputs are
returned as labelled comparison data only after inverse and forward checks.
The original borrowed-u64 and strict-binding profiles remain unchanged.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import struct

from tools.hia_audit_package_successor import project
from tools.hia_native_toolchain_binding import encode_graph, parse_graph

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/hia_ndu_constructor_successor.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
PROFILE = "docs/HIA_NDU_CONSTRUCTOR_SUCCESSOR_V1.json"
PROFILE_PIN = {'bytes': 36779, 'sha256': 'ed3b88a0cfc33a882bfb98a3174ec372ba76a2c1fdf7b7a0f0399da454d94dc9'}
RANK = "docs/HIA_NATIVE_NDU_RANK_BUILD.json"
GRAPH = "examples/hia_bootstrap/release_stage_ndu_evaluator.hiastd"
PACKAGE_POLICY = "examples/hia_bootstrap/ndu_package_members.hepta"
PREVIOUS_RANK = {"bytes": 18186, "sha256": "d0fd5efae2bc3f7b8ea621984d445fd1da34c71b3c9b0b0a431ebe60205f43b1"}
CURRENT_RANK = {"bytes": 18235, "sha256": "6666b081cae7e9c6c0fedf9a70c4837e35ed104e0ab83c49105975632419a9db"}
PREVIOUS_GRAPH = {"bytes": 101684, "sha256": "43e966f3b7e73c8822f74033d505aad146665c719542151af7c510f5c4b62e2b"}
HOST_SOURCES = ("hepta/hia_ndu_rank_native.py", "tools/hia_ndu_package.py",
                "tools/hia_ndu_release_members.py", "tools/generate_hia_ndu_package_members.py")
CONSTRUCTION = "docs/hia_ndu_constructor_successor_evidence/construction.json"
OBSERVER = "tools/build_hia_ndu_constructor_successor.py"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pin(raw):
    require(type(raw) is bytes, "constructor successor requires complete immutable bytes")
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def canonical(value):
    return (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()


def predecessor(raw, relation):
    previous = project(raw, relation, reverse=True)
    require(project(previous, relation, reverse=False) == raw,
            "complete NDU constructor inverse/forward replay differs")
    return previous


def _contract_boundary(previous_raw, current_raw):
    from tools.build_hia_ndu_constructor_successor import QUALIFICATION_SCOPE
    require(pin(previous_raw) == PREVIOUS_RANK and pin(current_raw) == CURRENT_RANK,
            "complete NDU constructor contract endpoint differs")
    old, current = json.loads(previous_raw), json.loads(current_raw)
    require(canonical(old) == previous_raw and canonical(current) == current_raw,
            "complete NDU contract encoding differs")
    expected = deepcopy(old)
    expected["predecessor_contract_sha256"] = PREVIOUS_RANK["sha256"]
    expected["qualification_scope"] = QUALIFICATION_SCOPE
    changed = {"normalizer", "proof", "context"}
    require({role for role in old["products"] if old["products"][role] != current["products"][role]} == changed,
            "constructor changed an undeclared complete product")
    for role in changed:
        row = current["products"][role]
        require(row["resource"] == old["products"][role]["resource"], "native resource name changed")
        expected["products"][role] = deepcopy(row)
    expected["current_construction"]["normalizer"] = {
        key: current["products"]["normalizer"][key] for key in ("bytes", "sha256")}
    expected["context_construction"]["context"] = {
        key: current["products"]["context"][key] for key in ("bytes", "sha256")}
    records = b"".join(struct.pack("<8sQQ32sQ", b"HIANKI01", kind,
        current["products"][role]["bytes"], bytes.fromhex(current["products"][role]["sha256"]), 0)
        for kind, role in ((0, "normalizer"), (1, "proof"), (3, "threshold")))
    expected["context_construction"]["immutable_records"] = pin(records)
    require(current == expected and len(current["source_files"]) == 89
            and len(current["rank_roles"]) == 21, "NDU successor changed an independent retained boundary")


def profile(read):
    require(read(SELF) == EXECUTED_SOURCE, "executing constructor relation differs")
    raw = read(PROFILE)
    require(pin(raw) == PROFILE_PIN, "complete constructor successor profile differs")
    selected = json.loads(raw)
    require(canonical(selected) == raw
            and selected["schema"] == "hepta.hia.ndu-constructor-successor.v1"
            and selected["previous_contract"] == PREVIOUS_RANK
            and selected["current_contract"] == CURRENT_RANK
            and selected["source_count"] == 89 and selected["rank_role_count"] == 21
            and selected["native_member_count"] == 8 and selected["package_input_count"] == 99
            and selected["changed_products"] == ["context", "normalizer", "proof"]
            and selected["changed_rank_roles"] == [] and selected["changed_rank_sources"] == []
            and set(selected["source_relations"]) == {RANK, GRAPH, PACKAGE_POLICY, *HOST_SOURCES}
            and all(selected[key] is False for key in ("historical_qualification_reused",
                "inventory_membership_changed", "native_limits_changed", "whole_cold_qualified",
                "whole_release_qualified", "native_dag_qualified", "wheel_qualified", "worker_qualified")),
            "constructor successor changed its complete domain or qualification scope")
    evidence_raw, observer = read(CONSTRUCTION), read(OBSERVER)
    require(pin(evidence_raw) == selected["native_construction"]
            and pin(observer) == selected["observer"], "complete construction evidence or observer differs")
    evidence = json.loads(evidence_raw)
    require(evidence["schema"] == "hepta.hia.ndu-constructor-successor-construction.v1"
            and evidence["passed"] is True and evidence["source_unchanged"] is True
            and evidence["observer"] == pin(observer)
            and evidence["source_head"] == selected["public_predecessor"]
            and evidence["source_tree"] == selected["public_predecessor_tree"]
            and evidence["previous_contract"] == PREVIOUS_RANK
            and evidence["successor_contract"] == CURRENT_RANK
            and evidence["source_domain"] == 89 and evidence["rank_roles"] == 21
            and evidence["unchanged_complete_roles"] == 21
            and evidence["independent_constructions"] == 2
            and evidence["independent_normalizer_constructions"] == 2
            and evidence["all_eight_complete_products_equal"] is True
            and evidence["original_stage_ndu_rank_assertions_retained"] is True
            and evidence["original_stage_ndu_evaluator_assertions_retained"] is True
            and evidence["original_per_call_limit_seconds"] == 120
            and evidence["component_construction_limit_seconds"] == 180
            and len(evidence["products"]) == 2 and len(evidence["products"][0]) == 8
            and evidence["products"][0] == evidence["products"][1]
            and all(evidence[key] is False for key in ("whole_cold_qualified", "whole_release_qualified",
                "native_dag_qualified", "wheel_qualified", "worker_qualified", "historical_qualification_reused")),
            "native construction record changed its bounded claim")
    require([row["phase"] for row in evidence["phase_results"]]
            == ["discovery", "original-construction-1", "original-construction-2"]
            and all(row["passed"] is True and row["original_limit_seconds"] == 180
                    and 0 <= row["seconds"] <= 180 for row in evidence["phase_results"]),
            "original complete construction phases or budgets differ")
    call_record = selected["native_calls"]
    call_raw = read(call_record["path"])
    require(pin(call_raw) == {key: call_record[key] for key in ("bytes", "sha256")},
            "complete native call ledger differs")
    calls = json.loads(call_raw)
    require(len(calls) == evidence["native_calls"] == call_record["count"] == 165
            and [row["ordinal"] for row in calls] == list(range(165))
            and all(row["status"] == "returned" and row["returncode"] == 0
                    and row["stderr"] == pin(b"") and row["stdout"]["bytes"] > 0 for row in calls),
            "complete native call inventory or terminal status differs")
    author = selected["author"]
    require(pin(read(author["path"])) == {key: author[key] for key in ("bytes", "sha256")},
            "executed complete constructor profile author differs")
    context = selected["context_records"]
    require(pin(read(context["path"])) == {key: context[key] for key in ("bytes", "sha256")},
            "complete actual context identity records differ")
    for name, expected in selected["unchanged_historical_inputs"].items():
        require(pin(read(name)) == expected, "historical NDU relation or oracle changed: " + name)
    package_data = selected["historical_package_data"]
    selector = package_data["selector"]
    require(package_data["commit"] == "ddcf229f0851a7671e738956ff3fd97bec8485f1"
            and package_data["tree"] == "608978fa660fb73320847f4d8e491b39a6c6ef0d"
            and package_data["complete_file_count"] == 9524
            and package_data["complete_file_bytes"] == 607836622
            and len(package_data["original_methods"]) == 4
            and package_data["source_kind"] == "complete_public_historical_git_tree"
            and all(package_data[key] is False for key in ("current_source_qualification",
                "native_execution_qualified", "cold_qualified", "whole_native_delivery_qualified"))
            and pin(read(selector["path"])) == {key: selector[key] for key in ("bytes", "sha256")},
            "complete historical package comparison domain differs")
    return selected


def load_profile(root=ROOT):
    root = Path(root)
    return profile(lambda name: (root / name).read_bytes())


def predecessors(read, *, allow_previous=False):
    """Return separately labelled complete previous inputs after physical capture."""
    current_raw = read(RANK)
    if allow_previous and pin(current_raw) == PREVIOUS_RANK:
        return {}, None
    selected = profile(read)
    previous = {name: predecessor(read(name), relation)
                for name, relation in selected["source_relations"].items()}
    _contract_boundary(previous[RANK], current_raw)
    current = json.loads(current_raw)
    for name, digest in current["source_files"].items():
        require(sha256(read(name)).hexdigest() == digest, "actual current NDU source differs: " + name)
    require(selected["ndu_graph_relation"]["before"] == pin(previous[GRAPH])
            and selected["ndu_graph_relation"]["after"] == pin(read(GRAPH)), "complete graph relation differs")
    return previous, selected


def rewrite_graph(raw, selected, *, reverse):
    row = selected["ndu_graph_relation"]
    before, after = ("after", "before") if reverse else ("before", "after")
    require(row["before"] == PREVIOUS_GRAPH and pin(raw) == row[before],
            "complete current NDU constructor graph differs")
    publications, nodes = parse_graph(raw)
    require(publications == 8 and len(nodes) == 1211 and encode_graph(publications, nodes) == raw,
            "complete original NDU graph domain differs")
    edits = row["edits"]
    require([edit["node"] for edit in edits] == [108, 688, 689, 690, 1201, 1203, 1205, 1209],
            "constructor graph changed an undeclared identity payload")
    result = list(nodes)
    for edit in edits:
        index = edit["node"]
        old, new = bytes.fromhex(edit[before + "_hex"]), bytes.fromhex(edit[after + "_hex"])
        expected = (edit["operation"], edit["handle"], tuple(edit["args"]), old)
        require(nodes[index] == expected and expected[0] in (9, 12)
                and len(old) == len(new) == 32 and old != new,
                "typed complete NDU constructor identity differs")
        result[index] = (*expected[:3], new)
    current = encode_graph(publications, result)
    require(pin(current) == row[after] and len(current) == len(raw)
            and all(one[:3] == two[:3] and (index in {edit["node"] for edit in edits} or one == two)
                    for index, (one, two) in enumerate(zip(nodes, result, strict=True))),
            "constructor changed a native graph operation, comparison or publication")
    return current


def retained_graph(raw, stage, *, profile):
    if stage != "ndu_evaluator":
        return raw
    if pin(raw) == PREVIOUS_GRAPH:
        return raw
    previous = rewrite_graph(raw, profile, reverse=True)
    require(rewrite_graph(previous, profile, reverse=False) == raw, "complete graph forward replay differs")
    return previous


def bind_graph(raw, stage, *, profile):
    if stage != "ndu_evaluator":
        return raw
    if pin(raw) == profile["ndu_graph_relation"]["after"]:
        retained_graph(raw, stage, profile=profile)
        return raw
    current = rewrite_graph(raw, profile, reverse=False)
    require(retained_graph(current, stage, profile=profile) == raw, "complete graph inverse differs")
    return current


def retained_recipe(recipe, *, read):
    """Preserve the complete current Recipe while selecting the older data view."""
    raw = recipe.binary()
    if pin(read(RANK)) == PREVIOUS_RANK:
        require(pin(raw) == PREVIOUS_GRAPH, "complete current retained NDU graph differs")
        return deepcopy(recipe)
    selected = profile(read)
    previous = retained_graph(raw, "ndu_evaluator", profile=selected)
    publications, nodes = parse_graph(previous)
    result = deepcopy(recipe)
    result.nodes = nodes
    require(len(result.published) == publications and result.binary() == previous
            and recipe.binary() == raw, "complete recipe data inverse differs")
    return result


def inventory_successor(previous, selected):
    """Advance the contract identity while retaining all 91 sources and 8 names."""
    result = deepcopy(previous)
    domain = result["inventory"]
    require(domain["ndu_contracts"][1] == {"path": RANK, "sha256": PREVIOUS_RANK["sha256"]}
            and domain["ndu_fixed_sources"][RANK] == PREVIOUS_RANK["sha256"]
            and len(domain["ndu_fixed_sources"]) == 91 and len(domain["ndu_native_members"]) == 8,
            "complete retained inventory differs before constructor succession")
    domain["ndu_contracts"][1]["sha256"] = CURRENT_RANK["sha256"]
    domain["ndu_fixed_sources"][RANK] = CURRENT_RANK["sha256"]
    result["ndu_constructor_successor"] = {
        "schema": selected["schema"], "profile": {"path": PROFILE, **PROFILE_PIN},
        "previous_contract": dict(PREVIOUS_RANK), "current_contract": dict(CURRENT_RANK),
        "changed_sources": [], "changed_roles": [], "changed_products": ["context", "normalizer", "proof"],
        "historical_qualification_reused": False, "whole_native_delivery_qualified": False,
        "whole_cold_qualified": False,
    }
    return result
