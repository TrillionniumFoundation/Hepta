"""Explicit background status-ABI view of the complete borrowed-u64 error image.

The public NDU entry continues to return a u64 length. Background path callers
retain their original zero-success status ABI. Both image endpoints are pinned
in full; the view contains the unchanged native ABI wrapper and original f0
body emitted by the actual compiler. No instruction bytes are synthesized.
The release recipe uses the same two bounded views and native concatenation.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct

from tools.hia_native_toolchain_binding import encode_graph, parse_graph

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/hia_background_error_status.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
PROFILE = "docs/HIA_NATIVE_BACKGROUND_ERROR_STATUS_V1.json"
PROFILE_SHA256 = "238c544828106d711e5cd8ddc6749b8c695fa8487e454eff1f2c46448270c7bc"
GRAPH = "examples/hia_bootstrap/release_stage_background_core.hiastd"
SOURCE = "examples/hia_bootstrap/ndu_rank_native_owner_error.hepta"
PREVIOUS_GRAPH = {"bytes": 176889, "sha256": "6d57143d20f7a48c174baf614d7e87467f93f0853fdc3131d339099f217a02aa"}
PREVIOUS_SOURCE = {"bytes": 222318, "sha256": "04a4f0acc7cdb370ff3586cf92074c346eacc0793e85da6d3e476896d6d91486"}
CURRENT_SOURCE = {"bytes": 222909, "sha256": "1fff2f746a4c91a82ace7cc57a1d0ef12f000af81a51009676e58bbcaea91d55"}
CURRENT_IMAGE = {"bytes": 162312, "sha256": "7d92a6211f032850c84a102bf01ca8627916b1dffd3c7c0f687abc5824be41b2"}
STATUS_IMAGE = {"bytes": 161839, "sha256": "1f531adac19950868dfde8df17f8b68668d87a0a79121c44d338221644898d2b"}
STATUS_SPANS = ((0, 62), (535, 161777))
PICKERS = ((228, 229, (211, 5, 1), 2017), (654, 463, (445, 5, 1), 2024))
SOURCE_LITERALS = ((1897, 1276, "bytes"), (1900, 1278, "sha256"))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pin(raw):
    require(type(raw) is bytes, "complete immutable image or recipe bytes required")
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()


def status_image(raw, *, spans=STATUS_SPANS):
    """Select only the reviewed complete status ABI; never accept a bare slice."""
    require(type(spans) is tuple and len(spans) == 2
            and all(type(span) is tuple and len(span) == 2
                    and all(type(item) is int for item in span) for span in spans)
            and spans == STATUS_SPANS, "unreviewed background status ABI extents")
    require(pin(raw) == CURRENT_IMAGE, "complete current borrowed-u64 image differs")
    result = b"".join(raw[offset:offset + size] for offset, size in spans)
    require(pin(result) == STATUS_IMAGE, "complete original background status image differs")
    return result


def _literal(identity, field):
    return (struct.pack("<Q", identity[field]) if field == "bytes"
            else bytes.fromhex(identity[field]))


def _selection_nodes(status_handle, source_args, first):
    """Pin the full raw image before projecting its original status entry."""
    raw, size, expected_size, digest, expected_digest, prefix, body = range(first, first + 7)
    return [
        (4, raw, source_args, b""),
        (17, size, (raw,), b""),
        (12, expected_size, (), _literal(CURRENT_IMAGE, "bytes")),
        (8, 0, (size, expected_size), b""),
        (13, digest, (raw,), b""),
        (12, expected_digest, (), _literal(CURRENT_IMAGE, "sha256")),
        (8, 0, (digest, expected_digest), b""),
        (15, prefix, (raw, *STATUS_SPANS[0]), b""),
        (15, body, (raw, *STATUS_SPANS[1]), b""),
        (16, status_handle, (prefix, body), b""),
    ]


def authored_successor(previous):
    """Author a complete successor from one exact retained graph only."""
    require(pin(previous) == PREVIOUS_GRAPH, "complete retained background recipe differs")
    published, nodes = parse_graph(previous)
    require(published == 2 and len(nodes) == 3135 and max(n[1] for n in nodes) == 2016,
            "retained background recipe limits differ")
    result, changes = [], []
    pickers = {index: (handle, args, first) for index, handle, args, first in PICKERS}
    literals = {index: (handle, field) for index, handle, field in SOURCE_LITERALS}
    for index, node in enumerate(nodes):
        if index in pickers:
            handle, args, first = pickers[index]
            require(node == (4, handle, args, b""), "original error image selector differs")
            replacement = _selection_nodes(handle, args, first)
            changes.append({"previous_node": index, "current_node": len(result),
                            "kind": "explicit-status-ABI-view", "status_handle": handle,
                            "raw_handle": first, "nodes_added": len(replacement) - 1})
            result.extend(replacement)
        elif index in literals:
            handle, field = literals[index]
            require(node == (12, handle, (), _literal(PREVIOUS_SOURCE, field)),
                    "original error source identity literal differs")
            changes.append({"previous_node": index, "current_node": len(result),
                            "kind": "current-source-identity", "handle": handle, "field": field,
                            "before_hex": node[3].hex(), "after_hex": _literal(CURRENT_SOURCE, field).hex()})
            result.append((12, handle, (), _literal(CURRENT_SOURCE, field)))
        else:
            result.append(node)
    require(len(result) == 3153 and max(n[1] for n in result) == 2030,
            "new view exceeds its exact declared graph domain")
    require(sum(n[0] == 7 for n in result) == published == 2
            and len({n[1] for n in result if n[1]}) == sum(bool(n[1]) for n in result),
            "publication or graph handle ownership changed")
    return encode_graph(published, result), changes


def load_profile(root=ROOT):
    root = Path(root)
    require((root / SELF).read_bytes() == EXECUTED_SOURCE, "executing background ABI author differs")
    raw = (root / PROFILE).read_bytes()
    require(sha256(raw).hexdigest() == PROFILE_SHA256, "complete background ABI profile differs")
    selected = json.loads(raw)
    require(canonical(selected) == raw
            and selected["schema"] == "hepta.hia.background-error-status-successor.v1"
            and selected["graph"]["previous"] == PREVIOUS_GRAPH
            and selected["previous_source"] == PREVIOUS_SOURCE
            and selected["current_source"] == CURRENT_SOURCE
            and selected["current_raw_image"] == CURRENT_IMAGE
            and selected["status_image"] == STATUS_IMAGE
            and selected["status_spans"] == [list(span) for span in STATUS_SPANS]
            and selected["native_limits_changed"] is False
            and selected["native_cold_qualified"] is False
            and selected["native_release_qualified"] is False,
            "background ABI successor scope differs")
    from tools.hia_borrowed_u64_ndu import profile, source_predecessor
    retained = profile(lambda name: (root / name).read_bytes())
    source = (root / SOURCE).read_bytes()
    require(pin(source) == CURRENT_SOURCE
            and pin(source_predecessor(source, retained["source_relations"][SOURCE])) == PREVIOUS_SOURCE,
            "complete original error source relation differs")
    require(set(selected["host_source_relations"]) == {
        "tools/hia_borrowed_u64_prepare.py", "tools/hia_borrowed_u64_preparation_receipt.py",
        "tests/test_hia_borrowed_u64_bindings.py"}, "background preparation source domain differs")
    from tools.hia_background_rank_status import retained_host_source
    for name, relation in selected["host_source_relations"].items():
        source_predecessor(retained_host_source(name, root=root), relation)
    return selected


def predecessor(current, *, profile):
    """Recover every byte of the retained recipe, including all business checks."""
    require(pin(current) == profile["graph"]["current"], "complete current background recipe differs")
    published, nodes = parse_graph(current)
    require(published == 2 and len(nodes) == 3153, "current background graph domain differs")
    previous, at = [], 0
    pickers = {index: (handle, args, first) for index, handle, args, first in PICKERS}
    literals = {index: (handle, field) for index, handle, field in SOURCE_LITERALS}
    for index in range(3135):
        if index in pickers:
            handle, args, first = pickers[index]
            expected = _selection_nodes(handle, args, first)
            require(nodes[at:at + len(expected)] == expected, "complete native status view differs")
            previous.append((4, handle, args, b""))
            at += len(expected)
        elif index in literals:
            handle, field = literals[index]
            require(nodes[at] == (12, handle, (), _literal(CURRENT_SOURCE, field)),
                    "current error source identity literal differs")
            previous.append((12, handle, (), _literal(PREVIOUS_SOURCE, field)))
            at += 1
        else:
            previous.append(nodes[at])
            at += 1
    require(at == len(nodes), "extra nodes after background ABI inverse")
    raw = encode_graph(published, previous)
    require(pin(raw) == PREVIOUS_GRAPH, "complete original background graph inverse differs")
    replay, changes = authored_successor(raw)
    require(replay == current and changes == profile["graph"]["changes"],
            "complete current background graph replay differs")
    return raw


def bind_graph(raw, *, profile):
    if pin(raw) == profile["graph"]["current"]:
        predecessor(raw, profile=profile)
        return raw
    current, changes = authored_successor(raw)
    require(pin(current) == profile["graph"]["current"] and changes == profile["graph"]["changes"],
            "complete authored background successor differs")
    require(predecessor(current, profile=profile) == raw, "background predecessor is not recovered")
    return current


def retained_graph(stage, *, root=ROOT):
    """Explicit data input for the unchanged complete borrowed-u64 assertions."""
    from tools.hia_borrowed_u64_release_binding import STAGES
    from tools import hia_background_rank_status as rank
    from tools import hia_ndu_binding_release_successor as strict
    require(stage in STAGES, "unregistered retained background stage")
    root = Path(root)
    raw = (root / "examples/hia_bootstrap" / ("release_stage_" + stage + ".hiastd")).read_bytes()
    raw = strict.retained_graph(raw, stage, profile=strict.load_profile(root))
    if stage == "background_rank":
        return rank.predecessor(raw, profile=rank.load_profile(root))
    return predecessor(raw, profile=load_profile(root)) if stage == "background_core" else raw


def prepare(root=ROOT, *, write=False):
    """Replay all fourteen original bindings, then select both explicit ABI views."""
    from tools import hia_borrowed_u64_release_binding as retained
    from tools import hia_background_rank_status as rank
    from tools import hia_ndu_binding_release_successor as strict
    root = Path(root)
    profile = load_profile(root)
    rank_profile = rank.load_profile(root)
    strict_profile = strict.load_profile(root)
    previous_profile = retained.load_profile(root)
    prepared = []
    for stage in retained.STAGES:
        path = root / retained.BOOT / ("release_stage_" + stage + ".hiastd")
        raw = path.read_bytes()
        selected = strict.retained_graph(raw, stage, profile=strict_profile)
        if stage == "background_core" and pin(selected) == profile["graph"]["current"]:
            selected = predecessor(selected, profile=profile)
        if stage == "background_rank" and pin(selected) == rank_profile["graph"]["current"]:
            selected = rank.predecessor(selected, profile=rank_profile)
        selected = retained.bind_graph(selected, stage, profile=previous_profile)
        if stage == "background_core":
            selected = bind_graph(selected, profile=profile)
        if stage == "background_rank":
            selected = rank.bind_graph(selected, profile=rank_profile)
        selected = strict.bind_graph(selected, stage, profile=strict_profile)
        prepared.append((path, raw, selected))
    require(write or all(before == after for _, before, after in prepared),
            "explicit background status ABI preparation required")
    require(all(path.read_bytes() == before for path, before, _ in prepared)
            and load_profile(root) == profile and rank.load_profile(root) == rank_profile
            and strict.load_profile(root) == strict_profile
            and retained.load_profile(root) == previous_profile,
            "complete release binding inputs changed before publication")
    if write:
        for path, before, after in prepared:
            if before != after:
                path.write_bytes(after)
    require(all(path.read_bytes() == after for path, _, after in prepared),
            "complete release recipe publication readback differs")
    return {"schema": "hepta.hia.background-error-status-preparation.v3",
            "current_graph": profile["graph"]["current"], "previous_graph": PREVIOUS_GRAPH,
            "rank_current_graph": rank_profile["graph"]["current"],
            "rank_previous_graph": rank.PREVIOUS_GRAPH, "rank_nodes": 954, "rank_publications": 2,
            "strict_binding_graphs": {stage: row["current"] for stage, row in strict_profile["graphs"].items()},
            "retained_graphs_replayed": len(prepared), "retained_builder_graphs": len(previous_profile["builder_stages"]),
            "current_nodes": 3153, "publications": 2, "original_assertions_preserved": True,
            "native_limits_changed": False, "native_cold_qualified": False,
            "native_release_qualified": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    print(json.dumps(prepare(args.root, write=args.write), sort_keys=True))


if __name__ == "__main__":
    main()
