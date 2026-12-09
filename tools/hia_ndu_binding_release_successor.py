"""Exact release identity successor for the strictly typed native rank binder.

The current HIA binder is independently compiled, packed and linked with every
other background role unchanged. This author changes only the complete source,
image, object and component identity literals backed by that construction. No
native operation, comparison, publication, source domain or budget is removed.
"""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import struct

from tools.hia_native_toolchain_binding import encode_graph, parse_graph

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/hia_ndu_binding_release_successor.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
PROFILE = "docs/HIA_NDU_BINDING_RELEASE_SUCCESSOR_V1.json"
PROFILE_SHA256 = "a900ea890931878fc84511fc3aaccce033597f5492dfb20308c810e26d58e7c8"
CONSTRUCTION = "docs/hia_background_rank_status_evidence/strict-binding-native-construction.json"
OBSERVER = "docs/hia_background_rank_status_evidence/strict-binding-observer.py.txt"
SOURCE = "examples/hia_bootstrap/ndu_rank_binding.hepta"
PREVIOUS_GRAPHS = {
    "background_rank": {"bytes": 54179, "sha256": "42c942656397e1431bc1ced87060c4097e12216faa2fb1d8a9d76d08e95c090b"},
    "generation_root": {"bytes": 107716, "sha256": "424afdc23bc128bbb3e78c887c10885d4241a0c7e843c67b5615a3c4b42f7c78"},
}
PREVIOUS = {
    "source": {"bytes": 192226, "sha256": "92fcc73a1c30fc49c77fccd94a21a44ac84c5fe98b7030a77d3f288a27523c46"},
    "flat": {"bytes": 269584, "sha256": "d8b8b223bbace19a922d15eb6b150c1e27a0f6453161e8e2de7ee90a33702cbd"},
    "engine_object": {"bytes": 4543304, "sha256": "bff283cc4351a7eaf39884fb2c7329541c047ba1c27e96c77a10981780c420a7"},
    "component": {"bytes": 4555536, "sha256": "19fafba6d423d7cf2a3d21a4eb584eb4286d4f788850744f399cd8516cdfdeba"},
}
CURRENT = {
    "source": {"bytes": 204677, "sha256": "54b61875b8113c99a420c864732bf999a631fd35dba4d8be3d1320b3d54c806f"},
    "flat": {"bytes": 286660, "sha256": "cc8d4798aab9188ed8a1b2046e4d1fe83a71e03d099a3617b44ed20b7eec4f6d"},
    "engine_object": {"bytes": 4560392, "sha256": "60843178721bff46c9ecc9fde933ca77c4c35d741f5e7c198fba7733e6db12ce"},
    "component": {"bytes": 4571920, "sha256": "fd5832e97334e7a089fecfb5e75ca27e3048ea7609732adf02b6000cfe7dbbc2"},
}
TARGETS = {
    "background_rank": {"source": 14, "flat": 26, "engine_object": 554, "component": 566},
    "generation_root": {"component": 295},
}
TARGET_NODES = {
    "background_rank": {
        "source": (4, (2, 10, 0), b""), "flat": (4, (3, 10, 1), b""),
        "engine_object": (6, (545, 0, 553), b""), "component": (6, (560, 0, 554), b""),
    },
    "generation_root": {"component": (11, (), b"hia-background-rank.so")},
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pin(raw):
    require(type(raw) is bytes, "complete immutable strict-binding release bytes required")
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()


def _literal(identity, field):
    return struct.pack("<Q", identity[field]) if field == "bytes" else bytes.fromhex(identity[field])


def rewrite(raw, stage, before, after):
    require(stage in TARGETS and ((before == PREVIOUS and after == CURRENT)
            or (before == CURRENT and after == PREVIOUS)), "unreviewed complete release transition")
    publications, nodes = parse_graph(raw)
    require(encode_graph(publications, nodes) == raw, "noncanonical complete release graph")
    definitions = {handle: (index, op, args, data)
                   for index, (op, handle, args, data) in enumerate(nodes) if handle}
    require(len(definitions) == sum(bool(node[1]) for node in nodes), "duplicate release handle")
    result, edits = list(nodes), []
    for role, target in TARGETS[stage].items():
        require(definitions[target][1:] == TARGET_NODES[stage][role], "strict-binding target role changed")
        for operation, field in ((17, "bytes"), (13, "sha256")):
            views = [(index, handle) for index, (op, handle, args, data) in enumerate(nodes)
                     if op == operation and args == (target,) and data == b""]
            require(len(views) == 1, "one exact complete identity view required")
            view_index, view = views[0]
            comparisons = [(index, args[1 - args.index(view)])
                           for index, (op, handle, args, data) in enumerate(nodes)
                           if op == 8 and len(args) == 2 and args.count(view) == 1
                           and handle == 0 and data == b""]
            require(comparisons and len({literal for _, literal in comparisons}) == 1,
                    "complete original identity comparisons differ")
            literal = comparisons[0][1]
            index, op, args, data = definitions[literal]
            old, new = _literal(before[role], field), _literal(after[role], field)
            require(op == 12 and args == () and data == old and len(old) == len(new)
                    and index < min(i for i, _ in comparisons) and view_index < min(i for i, _ in comparisons),
                    "complete source or native product identity differs")
            result[index] = op, literal, args, new
            edits.append({"node": index, "handle": literal, "target": target,
                          "role": role, "field": field, "view_node": view_index,
                          "comparison_nodes": [i for i, _ in comparisons],
                          "before_hex": old.hex(), "after_hex": new.hex()})
    edits.sort(key=lambda row: row["node"])
    require(len({row["node"] for row in edits}) == len(edits) == 2 * len(TARGETS[stage]),
            "release identity edits overlap or leave their exact domain")
    selected = {row["node"] for row in edits}
    require(all(one[:3] == two[:3] and (index in selected or one == two)
                for index, (one, two) in enumerate(zip(nodes, result, strict=True))),
            "strict binding changed a native operation, comparison or unrelated assertion")
    encoded = encode_graph(publications, result)
    require(len(encoded) == len(raw), "strict binding changed the recipe extent")
    return encoded, edits


def load_profile(root=ROOT):
    root = Path(root)
    require((root / SELF).read_bytes() == EXECUTED_SOURCE, "executing strict release author differs")
    raw = (root / PROFILE).read_bytes()
    require(sha256(raw).hexdigest() == PROFILE_SHA256, "complete strict release profile differs")
    selected = json.loads(raw)
    require(canonical(selected) == raw
            and selected["schema"] == "hepta.hia.ndu-binding-release-successor.v1"
            and selected["previous_identities"] == PREVIOUS and selected["current_identities"] == CURRENT
            and {stage: row["previous"] for stage, row in selected["graphs"].items()} == PREVIOUS_GRAPHS
            and selected["changed_binding_role"] == "r12"
            and all(selected[key] is False for key in ("native_limits_changed", "native_operations_changed",
                "comparisons_removed", "publication_names_changed", "generation_root_product_changed",
                "whole_cold_qualified", "whole_release_qualified")), "strict release successor scope differs")
    require(pin((root / SOURCE).read_bytes()) == CURRENT["source"], "actual strict HIA binder source differs")
    construction = (root / CONSTRUCTION).read_bytes()
    observer = (root / OBSERVER).read_bytes()
    require(pin(construction) == selected["native_construction"] and pin(observer) == selected["construction_observer"],
            "actual native construction or observer record differs")
    evidence = json.loads(construction)
    require(evidence["schema"] == "hepta.hia.strict-binding-background-native-construction.v1"
            and evidence["passed"] is True and evidence["source_unchanged"] is True
            and evidence["whole_cold_qualified"] is False and evidence["whole_release_qualified"] is False
            and evidence["observer"] == pin(observer)
            and evidence["recipe"] == PREVIOUS_GRAPHS["background_rank"]
            and evidence["sources"][SOURCE] == CURRENT["source"]
            and evidence["previous_binding_source"] == PREVIOUS["source"]
            and len(evidence["sources"]) == 35 and len(evidence["native_compiles"]) == 72
            and len(evidence["native_pack_and_link"]) == 16,
            "native construction scope or physical input custody differs")
    for name, identities in (("previous", PREVIOUS), ("strict", CURRENT)):
        require(evidence["products"][name] == {"engine_object": identities["engine_object"],
                "background_rank": identities["component"]}, "actual native product identity differs")
    return selected


def predecessor(raw, stage, *, profile):
    require(stage in PREVIOUS_GRAPHS and pin(raw) == profile["graphs"][stage]["current"],
            "complete current strict release graph differs")
    previous, _ = rewrite(raw, stage, CURRENT, PREVIOUS)
    require(pin(previous) == PREVIOUS_GRAPHS[stage], "complete previous release graph inverse differs")
    replay, edits = rewrite(previous, stage, PREVIOUS, CURRENT)
    require(replay == raw and edits == profile["graphs"][stage]["edits"], "complete strict graph replay differs")
    return previous


def retained_graph(raw, stage, *, profile):
    if stage not in PREVIOUS_GRAPHS:
        return raw
    if pin(raw) == profile["graphs"][stage]["current"]:
        return predecessor(raw, stage, profile=profile)
    require(pin(raw) == PREVIOUS_GRAPHS[stage], "unknown release graph before strict binding")
    return raw


def bind_graph(raw, stage, *, profile):
    if stage not in PREVIOUS_GRAPHS:
        return raw
    if pin(raw) == profile["graphs"][stage]["current"]:
        predecessor(raw, stage, profile=profile)
        return raw
    require(pin(raw) == PREVIOUS_GRAPHS[stage], "complete pre-strict graph differs")
    current, edits = rewrite(raw, stage, PREVIOUS, CURRENT)
    require(pin(current) == profile["graphs"][stage]["current"] and edits == profile["graphs"][stage]["edits"]
            and predecessor(current, stage, profile=profile) == raw, "complete authored strict release graph differs")
    return current
