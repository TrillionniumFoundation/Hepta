"""Exact current NDU response policy, with retained comparison data separated.

The old borrowed-u64 reader and its fixed authorities are unchanged. This
adapter captures the current sources, reverses only the complete reviewed
relations, and composes the old relation before advancing the two new identities.
Source custody does not confer cold, installed, or whole-language qualification.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import struct

from tools import hia_borrowed_u64_ndu as retained

ROOT = Path(__file__).absolute().parents[1]
SELF = "tools/hia_ndu_response_binding_successor.py"
PROFILE = "docs/HIA_NATIVE_NDU_RESPONSE_BINDING_V2.json"
PROFILE_PIN = {'bytes': 397634, 'sha256': '0c1b6ea3525aa4e60d429acebb3a935fa5d361380f1200565b3433231b953238'}
EXECUTED_SOURCE = Path(__file__).read_bytes()
RETAINED_PIN = {"bytes": 17011, "sha256":
    "fef5471f804dbade938448d2b94c81d3ce7e4efe2e8212b2c6155c536778464c"}
RANK = retained.RANK
BINDING = "examples/hia_bootstrap/ndu_rank_binding.hepta"
PREVIOUS_RANK = dict(retained.CURRENT_RANK)
CURRENT_RANK = {"bytes": 18800, "sha256":
    "c206e9491906a4d79142a9fdb468c6184047f08c9ee0ec7b131c42d65e27c161"}
FALSE_CLAIMS = ("inventory_membership_changed", "historical_numeric_oracle_requalified",
                "cold_qualification_claimed", "whole_native_delivery_qualified")
# Workflow sources participate in the complete source-archive comparison, not
# in the unchanged installed wheel resource inventory. They are still captured
# and fully reversed by package_predecessors(include_package=True).
PACKAGE_COMPARISON_NAMES = frozenset(("MANIFEST.in", "tests/test_hia_agent_installed_resources.py",
    ".github/workflows/hia-core.yml", ".github/workflows/hia-current-caller-sources.yml"))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pin(raw):
    require(type(raw) is bytes, "complete immutable response-policy bytes required")
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def _pairs(items):
    result = {}
    for name, value in items:
        require(name not in result, "duplicate response-policy profile field")
        result[name] = value
    return result


def profile(read):
    require(read(SELF) == EXECUTED_SOURCE and Path(__file__).read_bytes() == EXECUTED_SOURCE,
            "executing response-policy successor differs")
    require(pin(read(retained.SELF)) == RETAINED_PIN
            and retained.EXECUTED_SOURCE == read(retained.SELF)
            and Path(retained.__file__).read_bytes() == read(retained.SELF),
            "retained complete NDU reader differs")
    raw = read(PROFILE)
    require(pin(raw) == PROFILE_PIN, "complete response-policy profile differs")
    value = json.loads(raw, object_pairs_hook=_pairs)
    require(value["schema"] == "hepta.hia.ndu-response-binding-successor.v2"
            and value["previous_commit"] == "af9f06192492eb41634e5a6584bb160e7833118f"
            and value["previous_tree"] == "6e7aa5d50cecedad54c337e2390f4d2a766d41ff"
            and value["prior_contract"] == PREVIOUS_RANK
            and value["current_contract"] == CURRENT_RANK
            and value["changed_roles"] == ["r12"]
            and value["changed_products"] == ["engine"]
            and value["changed_rank_sources"] == [BINDING]
            and value["source_count"] == 89 and value["source_and_contract_count"] == 91
            and value["native_member_count"] == 8 and value["rank_role_count"] == 21
            and all(value[key] is False for key in FALSE_CLAIMS),
            "response-policy successor domain or claim differs")
    for name, expected in value["retained_fixtures"].items():
        require(pin(read(name)) == expected, "complete retained response-policy fixture differs")
    construction = value["construction"]
    evidence_raw = read(construction["path"])
    require(pin(evidence_raw) == {key: construction[key] for key in ("bytes", "sha256")},
            "complete response-policy construction record differs")
    evidence = json.loads(evidence_raw, object_pairs_hook=_pairs)
    require(evidence["prior_contract"] == PREVIOUS_RANK
            and evidence["current_contract"] == CURRENT_RANK
            and evidence["changed_complete_roles"] == ["r12"]
            and evidence["unchanged_complete_roles"] == 20
            and evidence["independent_compilations_equal"] is True
            and evidence["independent_packs_equal"] is True
            and evidence["cold_qualification_claimed"] is False
            and evidence["whole_native_delivery_qualified"] is False,
            "response-policy construction changed its bounded claim")
    return value


def _current_inputs(read, selected, *, include_package=False):
    """Read complete current files and return only separate prior bytes."""
    previous = {}
    for name, relation in selected["source_relations"].items():
        if name in PACKAGE_COMPARISON_NAMES and not include_package:
            continue
        previous[name] = retained.source_predecessor(read(name), relation)
    graph = selected["graph_relation"]
    previous[graph["path"]] = _graph_bytes_predecessor(read(graph["path"]), graph)
    for name, relation in selected["dependency_graph_relations"].items():
        require(name == relation["path"], "response dependency graph path differs")
        previous[name] = _graph_bytes_predecessor(read(name), relation)
    prior = json.loads(previous[RANK], object_pairs_hook=_pairs)
    current = json.loads(read(RANK), object_pairs_hook=_pairs)
    require(pin(previous[RANK]) == PREVIOUS_RANK and pin(read(RANK)) == CURRENT_RANK
            and set(prior["source_files"]) == set(current["source_files"])
            and len(current["source_files"]) == 89
            and {name for name in prior["source_files"]
                 if prior["source_files"][name] != current["source_files"][name]} == {BINDING}
            and current["source_files"][BINDING] == pin(read(BINDING))["sha256"]
            and [a["role"] for a, b in zip(prior["rank_roles"], current["rank_roles"], strict=True)
                 if a != b] == ["r12"]
            and {name for name in prior["products"]
                 if prior["products"][name] != current["products"][name]} == {"engine"}
            and prior["native_protocols"] == current["native_protocols"]
            and prior["source_kit_transport"] == current["source_kit_transport"],
            "response-policy successor changed an undeclared native domain")
    return previous


def _comparison(read, previous, selected):
    def comparison(name):
        actual = read(name)
        if name in previous:
            if name == selected["graph_relation"]["path"]:
                expected = selected["graph_relation"]["after"]
            elif name in selected["dependency_graph_relations"]:
                expected = selected["dependency_graph_relations"][name]["after"]
            elif name in selected["source_relations"]:
                expected = selected["source_relations"][name]["after"]
            else:
                expected = selected["package_prior_relations"][name]["after"]
            require(pin(actual) == expected,
                    "physical response-policy source changed before comparison")
            return previous[name]
        return actual
    return comparison


def package_predecessors(read, selected):
    """Recover the already reviewed 620 package domain, never current results.

    The intervening explicit-ABI, COMMON, deadline and macro changes remain
    current physical inputs. Their entire prior source bytes are used only by
    the unchanged fixed package reader and by named historical test fixtures.
    """
    require(selected["package_prior_commit"] == "620d2eb097ac9fcdccb8c0251258d3b5c8cc6eb9"
            and selected["package_prior_scope"] == "EXPLICIT_RETAINED_PACKAGE_COMPARISON_ONLY"
            and selected["package_prior_execution_qualified"] is False,
            "retained package comparison scope differs")
    previous = _current_inputs(read, selected, include_package=True)
    for name, relation in selected["package_prior_relations"].items():
        actual = read(name)
        preceding = previous[name] if name in previous else actual
        previous[name] = retained.source_predecessor(preceding, relation)
    return previous


def _graph_bytes_predecessor(raw, relation):
    """Inverse fixed typed payloads without executing a release instruction."""
    count, publications = relation.get("nodes", 1211), relation.get("publications", 8)
    require(type(count) is int and 0 < count <= 14224
            and type(publications) is int and 0 < publications <= count,
            "response-policy complete graph inventory differs")
    require(pin(raw) == relation["after"] and len(raw) >= 24
            and struct.unpack_from("<8s2Q", raw) == (b"HIASTD01", count, publications),
            "complete response-policy graph bytes differ")
    edits = {row["node"]: row for row in relation["edits"]}
    require(len(edits) == len(relation["edits"])
            and all(type(index) is int and 0 <= index < count for index in edits),
            "response-policy graph edit indices differ")
    result = bytearray(raw)
    at = 24
    for index in range(count):
        require(at <= len(raw) - 32, "response-policy graph node header is incomplete")
        operation, handle, argc, size = struct.unpack_from("<4Q", raw, at)
        at += 32
        require(argc <= (len(raw) - at) // 8, "response-policy graph argument extent differs")
        args = struct.unpack_from("<" + "Q" * argc, raw, at)
        at += argc * 8
        require(size <= len(raw) - at, "response-policy graph payload extent differs")
        if index in edits:
            row = edits[index]
            before, after = bytes.fromhex(row["before_hex"]), bytes.fromhex(row["after_hex"])
            require((operation, handle, args) == (row["operation"], row["handle"], tuple(row["args"]))
                    and len(before) == len(after) == size and raw[at:at + size] == after,
                    "typed response-policy graph payload differs")
            result[at:at + size] = before
        at += size
    require(at == len(raw) and pin(bytes(result)) == relation["before"],
            "complete response-policy graph inverse differs")
    return bytes(result)


def predecessors(read):
    selected = profile(read)
    previous = _current_inputs(read, selected)
    original, old_selected = retained.predecessors(_comparison(read, previous, selected))
    require(BINDING not in original, "response-policy source overlaps the older successor")
    original[BINDING] = previous[BINDING]
    return original, {"current": selected, "retained": old_selected}


def inventory_successor(previous, selected):
    result = retained.inventory_successor(previous, selected["retained"])
    value = selected["current"]
    domain = result["inventory"]
    require(domain["ndu_contracts"][1] == {"path": RANK, "sha256": PREVIOUS_RANK["sha256"]}
            and domain["ndu_fixed_sources"][RANK] == PREVIOUS_RANK["sha256"]
            and domain["ndu_fixed_sources"][BINDING] == value["source_relations"][BINDING]["before"]["sha256"]
            and len(domain["ndu_fixed_sources"]) == 91 and len(domain["ndu_native_members"]) == 8,
            "complete preceding NDU inventory differs before response-policy succession")
    domain["ndu_contracts"][1]["sha256"] = CURRENT_RANK["sha256"]
    domain["ndu_fixed_sources"][RANK] = CURRENT_RANK["sha256"]
    domain["ndu_fixed_sources"][BINDING] = value["source_relations"][BINDING]["after"]["sha256"]
    result["ndu_response_binding_successor"] = {
        "schema": value["schema"], "profile": {"path": PROFILE, **PROFILE_PIN},
        "previous_contract": dict(PREVIOUS_RANK), "current_contract": dict(CURRENT_RANK),
        "changed_sources": [BINDING], "changed_roles": ["r12"], "changed_products": ["engine"],
        **{key: False for key in FALSE_CLAIMS},
    }
    return result


def current_predecessor(name, raw, read):
    """One current-to-preceding source relation, with actual capture left intact."""
    selected = profile(read)
    previous = _current_inputs(read, selected, include_package=name in PACKAGE_COMPARISON_NAMES)
    require(name in previous and read(name) == raw,
            "response-policy source argument differs from physical current bytes")
    before = previous[name]
    return before, {
        "path": name, "complete_physical_current": pin(raw),
        "complete_retained_comparison": pin(before),
        "profile": {"path": PROFILE, **PROFILE_PIN},
        "captured_source_names": sorted({SELF, PROFILE, retained.SELF,
            selected["construction"]["path"], selected["graph_relation"]["path"],
            *selected["retained_fixtures"], *previous}),
        "complete_inverse_and_forward_replay_verified": True,
        "physical_capture_rewritten": False, "current_product_execution_qualified": False,
        "whole_native_stack_qualified": False,
    }


def consumer_predecessor(name, raw, read):
    selected = profile(read)
    previous = _current_inputs(read, selected, include_package=name in PACKAGE_COMPARISON_NAMES)
    require(name in previous and raw == read(name),
            "response-policy consumer argument differs from physical current bytes")
    original = previous[name]
    support_review = None
    if name in PACKAGE_COMPARISON_NAMES:
        from tools import hia_release_package_support as support
        original, support_review = support.consumer_predecessor(
            name, original, _comparison(read, previous, selected))
    result, old_review = retained.consumer_predecessor(name, original, _comparison(read, previous, selected))
    require(old_review is not None,
            "response-policy consumer has no complete retained relation")
    return result, {
        "path": name, "complete_physical_current": pin(read(name)),
        "complete_retained_comparison": pin(result),
        "profile": {"path": PROFILE, **PROFILE_PIN}, "retained_relation": old_review,
        "package_support_relation": support_review,
        "complete_inverse_and_forward_replay_verified": True,
        "physical_capture_rewritten": False, "current_product_execution_qualified": False,
        "whole_native_stack_qualified": False,
    }


def stdio_package_predecessor(raw, read):
    """Restore the explicit ABI/COMMON stdio source for the old fixed fixture."""
    name = "tests/test_hia_agent_stdio.py"
    selected = profile(read)
    require(selected["package_prior_commit"] == "620d2eb097ac9fcdccb8c0251258d3b5c8cc6eb9"
            and selected["package_prior_scope"] == "EXPLICIT_RETAINED_PACKAGE_COMPARISON_ONLY"
            and selected["package_prior_execution_qualified"] is False,
            "stdio package source comparison scope differs")
    row = selected["package_prior_relations"][name]
    require(row["before"] == {"bytes": 50679, "sha256":
                "1737b0604bbaef91a76eb8034c21c61ca80cabae0d897cdc0001563382cf6765"}
            and row["after"] == {"bytes": 56336, "sha256":
                "0604ef688938f656cd236493f4048edf9d9088607c3f8e1eb5d3e254418fc6c5"}
            and read(name) == raw,
            "complete current and retained stdio source identities differ")
    result = retained.source_predecessor(raw, row)
    return result, {
        "scope": "COMPLETE_CURRENT_STDIO_TO_RETAINED_FIXTURE_INPUT_DATA_ONLY",
        "path": name, "profile": {"path": PROFILE, **PROFILE_PIN},
        "complete_physical_current": pin(raw), "complete_retained_comparison": pin(result),
        "complete_inverse_and_forward_replay_verified": True,
        "physical_capture_rewritten": False, "current_test_module_rewritten": False,
        "current_product_execution_qualified": False, "whole_native_stack_qualified": False,
    }


def extend_caller_profile(previous, read):
    """Declare only exact added development sources after the full old chain."""
    from tools import hia_release_package_support as support
    selected = profile(read)
    prior = package_predecessors(read, selected)
    result = support.extend_caller_profile(previous, _comparison(read, prior, selected))
    for name, field in ((support.MANIFEST, "current_manifest"),
                        (support.CALLER, "current_resource_caller")):
        row = selected["source_relations"][name]
        require(result[field] == row["before"], "preceding complete package caller differs")
        result[field] = dict(row["after"])
    added = selected["additional_sdist_support"]
    require(type(added) is list and added == sorted(set(added))
            and not set(added).intersection(result["additional_sdist_support"])
            and not set(added).intersection(result["original_sdist_support"])
            and SELF in added and PROFILE in added,
            "response-policy development-source additions differ")
    lines = read(support.MANIFEST).decode().splitlines()
    require(lines == prior[support.MANIFEST].decode().splitlines()
            + ["include " + name for name in added]
            and all(lines.count("include " + name) == 1 for name in added),
            "complete response-policy manifest differs from declared additions")
    for name, expected in selected["added_input_pins"].items():
        require(pin(read(name)) == expected, "added response-policy development source differs")
    require(set(selected["added_input_pins"]) == set(added) - {SELF, PROFILE},
            "response-policy added-source binding domain differs")
    result["additional_sdist_support"] += added
    result["ndu_response_binding_package_successor"] = {
        "profile": {"path": PROFILE, **PROFILE_PIN},
        "additional_sdist_support": list(added),
        "complete_inverse_and_forward_replay_verified": True,
        "wheel_membership_changed": False, "native_execution_claimed": False,
    }
    return result


def current_package_inventory(root, current_expected, *, take=None):
    """Keep current physical custody and the original 408/495 wheel domain."""
    from tools import hia_release_package_support as support
    capture = support.Inputs(root, take)
    try:
        selected = profile(capture.read)
        prior = package_predecessors(capture.read, selected)
        preceding_read = _comparison(capture.read, prior, selected)
        previous_support = support.profile(preceding_read)
        support._current_inputs(preceding_read, previous_support)

        def comparison_take(path):
            name = Path(path).absolute().relative_to(capture.root).as_posix()
            actual = capture.read(name)
            if name in PACKAGE_COMPARISON_NAMES:
                original = retained.source_predecessor(actual, selected["source_relations"][name])
                return support.source_predecessor(original, previous_support["source_relations"][name])
            return actual

        # The two legacy package declarations are comparison data. The new
        # rank reader still captures every current rank source and contract.
        result = retained.current_package_inventory(root, current_expected, take=comparison_take)
        require(len(current_expected) == 408 and len(result[2]) == 495,
                "response-policy successor changed the original wheel resource domain")
        return result
    finally:
        capture.verify()


def graph_predecessor(recipe, *, read=None):
    read = read or (lambda name: (ROOT / name).read_bytes())
    selected = profile(read)
    previous = _current_inputs(read, selected)
    relation = selected["graph_relation"]
    raw = recipe.binary()
    require(pin(raw) == relation["after"] and len(recipe.nodes) == 1211
            and len(recipe.published) == 8, "complete current response-policy DAG differs")
    prior = deepcopy(recipe)
    for edit in relation["edits"]:
        expected = edit["operation"], edit["handle"], tuple(edit["args"]), bytes.fromhex(edit["after_hex"])
        require(prior.nodes[edit["node"]] == expected, "typed response-policy DAG node differs")
        prior.nodes[edit["node"]] = (*expected[:3], bytes.fromhex(edit["before_hex"]))
    require(pin(prior.binary()) == relation["before"], "complete response-policy DAG inverse differs")
    replay = deepcopy(prior)
    for edit in relation["edits"]:
        op, handle, args, _ = replay.nodes[edit["node"]]
        replay.nodes[edit["node"]] = op, handle, args, bytes.fromhex(edit["after_hex"])
    require(replay.binary() == raw and recipe.binary() == raw,
            "complete response-policy DAG forward replay differs")
    return retained.graph_predecessor(prior, read=_comparison(read, previous, selected))
