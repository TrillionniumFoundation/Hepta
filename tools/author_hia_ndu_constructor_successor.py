"""Freeze the complete NDU constructor relation after real native construction.

This author never constructs native products or changes the native source
authority. It checks the observed complete products, regenerates both full data
programs, and records inverse/forward preimages of the exact public predecessor.
"""
from __future__ import annotations

import argparse
import ast
from difflib import SequenceMatcher
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

from tools.hia_ndu_constructor_successor import (
    SELF, PROFILE, RANK, GRAPH, PACKAGE_POLICY, HOST_SOURCES, CONSTRUCTION, OBSERVER,
    PREVIOUS_RANK, CURRENT_RANK, PREVIOUS_GRAPH, _contract_boundary, canonical, pin, require,
)
from tools.hia_audit_package_successor import project
from tools.hia_native_toolchain_binding import parse_graph

BASE = "6727d9d655e8465c165568669fd1ea4976cdf773"
BASE_TREE = "28a27036ad34cc40577b51fa37a986d781c162cf"
AUTHOR = "tools/author_hia_ndu_constructor_successor.py"
CALL_LOG = "docs/hia_ndu_constructor_successor_evidence/native-calls.json"
CONTEXT_RECORDS = "docs/hia_ndu_constructor_successor_evidence/context-records.hiadat"
CONTROLS = {
    "tests/test_hia_ndu_binding_successor.py": 8,
    "tests/test_hia_borrowed_u64_ndu.py": 12,
    "tests/test_hia_ndu_package_sources.py": 13,
}
HISTORICAL = (
    "tools/hia_ndu_binding_successor.py", "tools/hia_ndu_binding_release_successor.py",
    "tools/build_hia_ndu_compiler_successor.py", "tools/hia_ndu_rank_release.py",
    "tools/hia_ndu_evaluator_release.py", "tests/hia_installed_resource_history.py",
    "docs/HIA_NATIVE_BORROWED_U64_NDU_PACKAGE_V1.json",
    "docs/HIA_NDU_BINDING_STRICT_SUCCESSOR_V1.json", "docs/HIA_NDU_BINDING_RELEASE_SUCCESSOR_V1.json",
    "tools/qualify_hia_ndu_rank_binding.py", "docs/HIA_NDU_RANK_BINDING_NATIVE_QUALIFICATION.json",
    "docs/HIA_NDU_RANK_BINDING_NATIVE.md",
)


def relation(before, after):
    old, new = before.splitlines(keepends=True), after.splitlines(keepends=True)
    old_at, new_at = [0], [0]
    for line in old:
        old_at.append(old_at[-1] + len(line))
    for line in new:
        new_at.append(new_at[-1] + len(line))
    edits = []
    for kind, i, j, a, b in SequenceMatcher(a=old, b=new, autojunk=False).get_opcodes():
        if kind != "equal":
            edits.append({"old_offset": old_at[i], "new_offset": new_at[a],
                          "old_hex": b"".join(old[i:j]).hex(), "new_hex": b"".join(new[a:b]).hex()})
    row = {"before": pin(before), "after": pin(after), "edits": edits}
    require(project(after, row, reverse=True) == before and project(before, row, reverse=False) == after,
            "complete source relation does not replay")
    return row


def graph_relations(before, after):
    old_count, old = parse_graph(before)
    new_count, new = parse_graph(after)
    require(old_count == new_count == 8 and len(old) == len(new) == 1211
            and len(before) == len(after) == 101684, "complete graph domain differs")
    edits, splices, offset = [], [], 24
    for index, (one, two) in enumerate(zip(old, new, strict=True)):
        require(one[:3] == two[:3], "constructor changed a graph operation or argument")
        at = offset + 32 + 8 * len(one[2])
        if one != two:
            require(one[0] in (9, 12) and len(one[3]) == len(two[3]) == 32,
                    "constructor changed an unrelated graph payload")
            edits.append({"node": index, "operation": one[0], "handle": one[1], "args": list(one[2]),
                          "before_hex": one[3].hex(), "after_hex": two[3].hex()})
            splices.append({"old_offset": at, "new_offset": at,
                            "old_hex": one[3].hex(), "new_hex": two[3].hex()})
        offset = at + len(one[3])
    require(offset == len(before) and [row["node"] for row in edits]
            == [108, 688, 689, 690, 1201, 1203, 1205, 1209], "constructor graph identity domain differs")
    graph = {"before": pin(before), "after": pin(after), "nodes": 1211, "publications": 8, "edits": edits}
    source = {"before": pin(before), "after": pin(after), "edits": splices}
    require(source["before"] == PREVIOUS_GRAPH and project(after, source, reverse=True) == before
            and project(before, source, reverse=False) == after, "complete graph preimage differs")
    return graph, source


def classes(raw):
    lines = raw.splitlines(keepends=True)
    return {node.name: b"".join(lines[node.lineno - 1:node.end_lineno])
            for node in ast.parse(raw).body if isinstance(node, ast.ClassDef)}


def render_profile(root=ROOT):
    root = Path(root).resolve(strict=True)
    captured = {}

    def read(name):
        raw = (root / name).read_bytes()
        if name in captured:
            require(captured[name] == raw, "actual authoring source changed: " + name)
        captured[name] = raw
        return raw

    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env.update(GIT_NO_LAZY_FETCH="1", GIT_OPTIONAL_LOCKS="0", GIT_TERMINAL_PROMPT="0")

    def git(*args):
        return subprocess.check_output(["git", "--no-replace-objects", "-C", str(root), *args], env=env, timeout=60)

    require(git("rev-parse", BASE + "^{tree}").decode().strip() == BASE_TREE,
            "complete public predecessor tree differs")
    before = lambda name: git("show", BASE + ":" + name)
    current_raw, previous_raw = read(RANK), before(RANK)
    _contract_boundary(previous_raw, current_raw)
    report_raw, observer = read(CONSTRUCTION), read(OBSERVER)
    report = json.loads(report_raw)
    require(report["passed"] is True and report["source_unchanged"] is True
            and report["source_head"] == BASE and report["source_tree"] == BASE_TREE
            and report["observer"] == pin(observer)
            and report["previous_contract"] == PREVIOUS_RANK and report["successor_contract"] == CURRENT_RANK
            and report["independent_constructions"] == report["independent_normalizer_constructions"] == 2,
            "complete current independent native construction is required")
    from tools import hia_ndu_release_members as members
    expected = members.expected_members(read(members.LEAF_CONTRACT), current_raw)
    products = {name: {key: row[key] for key in ("bytes", "sha256")} for name, row in expected.items()}
    require(report["products"] == [products, products] and len(products) == 8,
            "both original eight-product construction endpoints differ")
    rank = json.loads(current_raw)
    context_records = read(CONTEXT_RECORDS)
    require(pin(context_records) == rank["context_construction"]["immutable_records"],
            "actual complete context identity records differ")
    require(report["discovered_roles"] == rank["rank_roles"]
            and report["compiler"] == rank["current_construction"]["compiler"]
            and report["source_builder"] == rank["current_construction"]["source_builder"],
            "complete independent role or prerequisite identities differ")
    for name, digest in rank["source_files"].items():
        require(sha256(read(name)).hexdigest() == digest, "physical current rank source differs: " + name)
    call_raw = read(CALL_LOG); calls = json.loads(call_raw)
    require(len(calls) == report["native_calls"] == 165
            and [row["ordinal"] for row in calls] == list(range(165))
            and all(row["status"] == "returned" and row["returncode"] == 0
                    and row["stderr"] == pin(b"") and row["stdout"]["bytes"] > 0 for row in calls),
            "complete native call ledger differs")
    from tools import generate_hia_ndu_evaluator_recipe as graph_author
    from tools import generate_hia_ndu_package_members as package_author
    from hepta.hia_agent_assembly import render_assembly
    require(graph_author.ROOT == root, "graph author belongs to another physical source root")
    generated = graph_author.current_recipe()
    require(generated.binary() == read(GRAPH) and len(generated.nodes) == 1211
            and len(generated.published) == 8, "complete current graph does not regenerate")
    inventory = package_author.inventory(root, profile="constructor-identity-v98")
    require(len(inventory) == len({row["name"] for row in inventory}) == 99
            and sum(bool(row["destination"]) for row in inventory) == 8
            and render_assembly(package_author.document(root, profile="constructor-identity-v98")).encode("ascii")
                == read(PACKAGE_POLICY), "complete 99-row native package policy does not regenerate")
    graph, graph_source = graph_relations(before(GRAPH), read(GRAPH))
    source_relations = {name: relation(before(name), read(name))
                        for name in (RANK, PACKAGE_POLICY, *HOST_SOURCES)}
    source_relations[GRAPH] = graph_source
    historical = {}
    for name in HISTORICAL:
        require(read(name) == before(name), "historical relation, producer or oracle changed: " + name)
        historical[name] = pin(read(name))
    controls = {}
    for name, count in CONTROLS.items():
        old, current = before(name), read(name)
        old_classes, current_classes = classes(old), classes(current)
        require(old_classes == current_classes, "complete original control class changed: " + name)
        ids = [node.name + "." + method.name for node in ast.parse(old).body if isinstance(node, ast.ClassDef)
               for method in node.body if isinstance(method, ast.FunctionDef) and method.name.startswith("test_")]
        require(len(ids) == count, "original complete control denominator differs")
        controls[name] = {"test_count": count, "original_ids": ids,
                          "complete_classes": {key: pin(value) for key, value in old_classes.items()},
                          "source_relation": relation(old, current)}
    from tests import hia_ndu_package_historical_controls as package_data
    require(package_data.ROOT == root
            and git("rev-parse", package_data.COMMIT + "^{tree}").decode().strip() == package_data.TREE,
            "complete named public package data tree differs")
    package_methods = {}
    for target, expected in package_data.TARGETS.items():
        name = target.rsplit(".", 2)[0].replace(".", "/") + ".py"
        previous = git("show", package_data.COMMIT + ":" + name)
        old_method, actual_method = package_data.method(previous, target), package_data.method(read(name), target)
        require(old_method == actual_method and package_data.pin(old_method) == expected,
                "complete original package comparison method differs")
        package_methods[target] = pin(old_method)
    package_domain = {"commit": package_data.COMMIT, "tree": package_data.TREE,
        "complete_file_count": package_data.FILE_COUNT, "complete_file_bytes": package_data.FILE_BYTES,
        "original_methods": package_methods,
        "selector": {"path": package_data.SELF, **pin(read(package_data.SELF))},
        "source_kind": "complete_public_historical_git_tree", **package_data.QUALIFICATION}
    selected = {
        "schema": "hepta.hia.ndu-constructor-successor.v1", "public_predecessor": BASE,
        "public_predecessor_tree": BASE_TREE, "previous_contract": PREVIOUS_RANK,
        "current_contract": CURRENT_RANK, "source_count": 89, "rank_role_count": 21,
        "native_member_count": 8, "package_input_count": 99,
        "changed_products": ["context", "normalizer", "proof"],
        "changed_rank_roles": [], "changed_rank_sources": [],
        "historical_qualification_reused": False, "inventory_membership_changed": False,
        "native_limits_changed": False, "whole_cold_qualified": False,
        "whole_release_qualified": False, "native_dag_qualified": False,
        "wheel_qualified": False, "worker_qualified": False,
        "native_construction": pin(report_raw), "observer": pin(observer),
        "native_calls": {"path": CALL_LOG, **pin(call_raw), "count": 165},
        "context_records": {"path": CONTEXT_RECORDS, **pin(context_records)},
        "author": {"path": AUTHOR, **pin(read(AUTHOR))},
        "source_relations": source_relations, "ndu_graph_relation": graph,
        "unchanged_historical_inputs": historical, "retained_test_modules": controls,
        "historical_package_data": package_domain,
    }
    for name, raw in captured.items():
        require((root / name).read_bytes() == raw, "physical authoring input changed at completion: " + name)
    return canonical(selected)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    from tools import hia_ndu_constructor_successor as successor
    raw = render_profile()
    identity = pin(raw)
    profile_path, reader_path = ROOT / PROFILE, ROOT / SELF
    reader = reader_path.read_text()
    rows = re.findall(r"^PROFILE_PIN = .*$", reader, flags=re.MULTILINE)
    require(len(rows) == 1, "one exact constructor profile identity declaration is required")
    replacement = "PROFILE_PIN = " + repr(identity)
    current_reader = reader.replace(rows[0], replacement)
    if args.write:
        if profile_path.exists():
            require(profile_path.read_bytes() == raw or pin(profile_path.read_bytes()) == successor.PROFILE_PIN,
                    "occupied constructor profile is not the complete previous declaration")
        profile_path.write_bytes(raw)
        reader_path.write_text(current_reader)
    else:
        require(profile_path.read_bytes() == raw and reader == current_reader,
                "current constructor profile or reader does not reproduce its complete inputs")
    print(json.dumps({"profile": PROFILE, **identity, "write": args.write,
                      "source_relation_count": 7, "graph_nodes": 1211, "publications": 8,
                      "package_inputs": 99, "retained_test_count": 33,
                      "whole_release_qualified": False}, sort_keys=True))


if __name__ == "__main__":
    main()
