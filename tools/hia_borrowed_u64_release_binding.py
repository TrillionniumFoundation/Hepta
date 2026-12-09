"""Bind current release graphs to the genuinely constructed u64 compiler kits.

Every endpoint and edit is fixed by the new complete profile. The unchanged
V3 role-aware rewriter changes only compiler/kit assertions and kit range
boundaries. A separately checked two-literal relation binds the actual source
builder. Applying the inverse must recover the exact complete current graph
of the retained service/catalog/composite/source-builder/V3 lineage. No old
profile, fixture, business assertion, operation, publication or budget changes.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))
from tools import hia_native_toolchain_binding as toolchain

PROFILE_PATH = "docs/HIA_NATIVE_BORROWED_U64_RELEASE_BINDING_V1.json"
PROFILE_SHA256 = "ea3a72f53481b7890a6526d7ab37b672148102d51d10212271542d73531e9142"
BOOT = "examples/hia_bootstrap/"
STAGES = toolchain.STAGES


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pin(raw):
    require(type(raw) is bytes, "complete immutable bytes required")
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def _operands(operation, args):
    if operation in (1, 11, 12):
        return ()
    if operation in (2, 3, 4, 13, 15, 17):
        return args[:1]
    if operation == 6:
        require(len(args) == 3, "native invocation shape differs")
        return args[0], args[2]
    if operation in (7, 8, 16):
        return args
    raise ValueError("operation outside the complete reviewed release domain")


def rewrite_builder(raw, before, after, *, profile):
    require((before == profile["previous_builder"] and after == profile["current_builder"])
            or (before == profile["current_builder"] and after == profile["previous_builder"]),
            "unreviewed exact source-builder transition")
    published, nodes = toolchain.parse_graph(raw)
    require(toolchain.encode_graph(published, nodes) == raw, "noncanonical complete graph")
    definitions = {handle: (index, op, args, payload)
                   for index, (op, handle, args, payload) in enumerate(nodes) if handle}
    require(len(definitions) == sum(bool(row[1]) for row in nodes), "duplicate graph handle")
    imports = [(index, handle) for index, (op, handle, args, payload) in enumerate(nodes)
               if op == 11 and payload == b"hia-source-build" and args == ()]
    require(len(imports) == 1 and imports[0][1] != 0, "one exact source-builder import required")
    imported = imports[0][1]
    users = {}
    for index, (op, _, args, _) in enumerate(nodes):
        for handle in _operands(op, args):
            require(handle in definitions, "undefined release handle")
            users.setdefault(handle, []).append(index)
    result, edits = list(nodes), []
    for operation, field in ((13, "sha256"), (17, "bytes")):
        views = [(index, handle) for index, (op, handle, args, payload) in enumerate(nodes)
                 if op == operation and args == (imported,) and payload == b""]
        require(len(views) == 1 and views[0][1] != 0, "one original builder view required")
        view_index, view = views[0]
        comparisons = users.get(view, [])
        require(len(comparisons) == 1, "builder view has an extra consumer")
        comparison_index = comparisons[0]
        op, handle, pair, payload = nodes[comparison_index]
        require(op == 8 and handle == 0 and payload == b"" and len(pair) == 2 and pair.count(view) == 1,
                "exact original builder comparison required")
        literal = pair[1 - pair.index(view)]
        require(literal in definitions and literal != imported, "builder comparison literal missing")
        literal_index, literal_op, literal_args, literal_raw = definitions[literal]
        require(literal_op == 12 and literal_args == (), "builder comparison must retain its literal")
        require(users.get(literal) == [comparison_index], "builder literal has another consumer")
        require(imports[0][0] < view_index < comparison_index and literal_index < comparison_index,
                "builder comparison order differs")
        old = bytes.fromhex(before[field]) if field == "sha256" else struct.pack("<Q", before[field])
        new = bytes.fromhex(after[field]) if field == "sha256" else struct.pack("<Q", after[field])
        require(literal_raw == old and len(old) == len(new), "builder complete identity differs")
        result[literal_index] = literal_op, literal, literal_args, new
        edits.append({"node": literal_index, "handle": literal, "operation": 12, "field": field,
                      "view_node": view_index, "comparison_node": comparison_index,
                      "before_hex": old.hex(), "after_hex": new.hex()})
    edits.sort(key=lambda row: row["node"])
    require(len({row["node"] for row in edits}) == 2, "two distinct builder literals required")
    encoded = toolchain.encode_graph(published, result)
    require(len(encoded) == len(raw) and len(result) == len(nodes), "builder graph budget changed")
    selected = {row["node"] for row in edits}
    for index, (one, two) in enumerate(zip(nodes, result, strict=True)):
        require(one[:3] == two[:3] and (index in selected or one == two),
                "builder binding changed execution or a business assertion")
    return encoded, edits


def legacy_endpoints(root, profile):
    """Read exact retained data records; they stay immutable historical inputs."""
    records = {}
    for name, expected in profile["retained_profiles"].items():
        raw = (Path(root) / name).read_bytes()
        require(pin(raw) == expected, "complete retained binding profile differs: " + name)
        records[name] = json.loads(raw)
    selected = {}
    for stage in STAGES:
        selected[stage] = records[toolchain.PROFILE_PATH]["graphs"][stage]["current"]
    for name in ("docs/HIA_NATIVE_SOURCE_BUILDER_BINDING_V1.json",
                 "docs/HIA_NATIVE_GENERATION_COMPOSITE_BINDING_V1.json"):
        for stage, row in records[name]["graphs"].items():
            selected[stage] = row["current"]
    for name in ("docs/HIA_NATIVE_GENERATION_CATALOG_BINDING_V1.json",
                 "docs/HIA_NATIVE_SERVICE_ENTRY_BINDING_V1.json"):
        row = records[name]
        selected[row["stage"]] = row["graph"]["current"]
    return selected


def load_profile(root=ROOT):
    root = Path(root)
    raw = (root / PROFILE_PATH).read_bytes()
    require(sha256(raw).hexdigest() == PROFILE_SHA256, "unreviewed complete u64 release binding")
    profile = json.loads(raw)
    require(profile["schema"] == "hepta.hia.borrowed-u64-release-binding.v1"
            and profile["stages"] == list(STAGES) and set(profile["graphs"]) == set(STAGES)
            and profile["component_construction_passed"] is True
            and profile["whole_cold_qualified"] is False
            and profile["whole_release_qualified"] is False,
            "u64 binding scope differs")
    record = profile["construction_evidence"]
    evidence_raw = (root / record["path"]).read_bytes()
    require(pin(evidence_raw) == {key: record[key] for key in ("bytes", "sha256")},
            "complete native component construction record differs")
    evidence = json.loads(evidence_raw)
    require(evidence["schema"] == "hepta.hia.borrowed-u64-native-construction.v1"
            and evidence["native_abi"]["passed"] is True
            and evidence["native_rank"]["passed"] is True
            and evidence["native_kits"]["passed"] is True
            and evidence["whole_cold_qualified"] is False
            and evidence["whole_release_qualified"] is False,
            "component evidence scope differs")
    require(evidence["native_abi"]["experiment_source_pins"]["compiler"]
            == profile["current_toolchain"]["selfhost_source"]
            and evidence["native_abi"]["generations"]["experimental-B2"]
            == profile["current_toolchain"]["selfhost_flat"]
            and evidence["native_rank"]["constructions"]["successor-first"]["source_builder"]
            == profile["current_builder"], "native compiler or builder construction differs")
    kits = evidence["native_kits"]["constructions"]["successor-first"]["kits"]
    for kind in ("small", "wide"):
        require(kits[kind]["body"] == profile["current_toolchain"][kind + "_body"]
                and kits[kind]["object_view"] == profile["current_toolchain"][kind + "_raw"]
                and kits[kind]["footer_hex"] == profile["current_toolchain"][kind + "_footer"],
                "native kit construction differs: " + kind)
    require(len(profile["builder_stages"]) == 12 and set(profile["builder_stages"]) < set(STAGES),
            "complete source-builder stage domain differs")
    for name, expected in profile["retained_authors"].items():
        require(pin((root / name).read_bytes()) == expected, "retained author changed: " + name)
    for name, expected in profile["current_sources"].items():
        raw_source = (root / name).read_bytes()
        if name == "docs/HIA_NATIVE_NDU_RANK_BUILD.json":
            from tools.hia_ndu_binding_successor import retained_contract
            raw_source = retained_contract(raw_source, read=lambda path: (root / path).read_bytes())
        require(pin(raw_source) == expected, "current u64 source differs: " + name)
    require({stage: row["previous"] for stage, row in profile["graphs"].items()} == legacy_endpoints(root, profile),
            "new inverse does not end at the complete retained lineage")
    return profile


def forward(raw, stage, *, profile):
    require(stage in STAGES, "unregistered complete release graph")
    selected, toolchain_edits = toolchain.rewrite_predecessor(raw, profile["previous_toolchain"], profile["current_toolchain"])
    builder_edits = []
    if stage in profile["builder_stages"]:
        selected, builder_edits = rewrite_builder(selected, profile["previous_builder"], profile["current_builder"], profile=profile)
    return selected, {"toolchain": toolchain_edits, "source_builder": builder_edits}


def reverse(raw, stage, *, profile):
    require(stage in STAGES, "unregistered complete release graph")
    selected = raw
    if stage in profile["builder_stages"]:
        selected, _ = rewrite_builder(selected, profile["current_builder"], profile["previous_builder"], profile=profile)
    previous, _ = toolchain.rewrite_predecessor(selected, profile["current_toolchain"], profile["previous_toolchain"])
    return previous


def bind_graph(raw, stage, *, profile):
    require(stage in STAGES, "unregistered complete release graph")
    record = profile["graphs"][stage]
    if pin(raw) == record["current"]:
        previous = reverse(raw, stage, profile=profile)
        require(pin(previous) == record["previous"], "complete current graph inverse differs")
        replay, edits = forward(previous, stage, profile=profile)
        require(replay == raw and edits == record["edits"], "complete current graph forward replay differs")
        return raw
    require(pin(raw) == record["previous"], "complete predecessor graph differs")
    current, edits = forward(raw, stage, profile=profile)
    require(pin(current) == record["current"] and edits == record["edits"], "complete successor graph or edits differ")
    require(reverse(current, stage, profile=profile) == raw, "complete predecessor graph not recovered")
    return current


def prepare(root=ROOT, *, write=False):
    root = Path(root)
    profile = load_profile(root)
    prepared = []
    for stage in STAGES:
        path = root / BOOT / ("release_stage_" + stage + ".hiastd")
        before = path.read_bytes()
        after = bind_graph(before, stage, profile=profile)
        prepared.append((path, before, after))
    require(write or all(before == after for _, before, after in prepared), "release graphs require explicit u64 successor binding")
    if write:
        for path, before, _ in prepared:
            require(path.read_bytes() == before, "binding input changed before publication")
        for path, before, after in prepared:
            if before != after:
                path.write_bytes(after)
    return {"schema": "hepta.hia.borrowed-u64-release-binding-preparation.v1", "graphs": len(prepared),
            "builder_graphs": len(profile["builder_stages"]), "all_current": True,
            "profile_sha256": PROFILE_SHA256, "native_execution_claimed": False,
            "whole_cold_qualified": False, "whole_release_qualified": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    print(json.dumps(prepare(args.root, write=args.write), sort_keys=True))


if __name__ == "__main__":
    main()
