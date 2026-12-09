"""Bind background rank to the current error source and its explicit status ABI.

The public NDU error entry keeps its borrowed-u64 ABI. Background rank retains
its independently pinned status image and HIA-authored status-to-u64 packer.
Every old business node, comparison and publication is recovered by the exact
graph inverse. The host author never emits native instruction bytes.
"""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import struct

from tools.hia_native_toolchain_binding import encode_graph, parse_graph, _capture_names
from tools.hia_borrowed_u64_ndu import source_predecessor
from tools import hia_audit_package_successor as audit

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/hia_background_rank_status.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
PROFILE = "docs/HIA_NATIVE_BACKGROUND_RANK_STATUS_V1.json"
PROFILE_SHA256 = "7c8da02d6e31f891ad86c6afd638497e8cd9a4379dbe170b20072e51d6f0c630"
GRAPH = "examples/hia_bootstrap/release_stage_background_rank.hiastd"
PUBLIC_PACKER = "examples/hia_bootstrap/ndu_rank_native_owner_error_packer.hepta"
STATUS_PACKER = "examples/hia_bootstrap/background_rank_error_status_packer.hepta"
PREVIOUS_GRAPH = {"bytes": 53297, "sha256": "d44d5be42f8861137a58565278cb636f0282880407fde538ae2a1dc09bb7f7d3"}
PUBLIC_PACKER_SOURCE = {"bytes": 3421, "sha256": "7b0bb170416eefe7741c01edf4bc3c47622215814b78906f0e89c14db71ef961"}
STATUS_PACKER_SOURCE = {"bytes": 5855, "sha256": "165aad0af93759b8a424ba948d1892883edaf61052b285c856f300b68e1ae571"}
STATUS_PACKER_IMAGE = {"bytes": 6631, "sha256": "688db0597706dbd399e639c2ff5a9f9d289aa50c4c9a8b77787fb7f6ea1b33cf"}
CAPTURES = ((27, 28), (127, 104))
PICKERS = ((47, 48, (29, 6, 1), 593), (147, 124, (105, 6, 1), 600))
SOURCE_LITERALS = ((447, 304, "bytes"), (450, 306, "sha256"))
HOST_SOURCES = (
    "tests/test_hia_background_error_status.py",
    "tools/hia_background_error_status.py",
    "tools/hia_borrowed_u64_preparation_receipt.py",
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pin(raw):
    require(type(raw) is bytes, "complete immutable background rank bytes required")
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()


def _capture_path(node, handle, before, after):
    op, identity, args, payload = node
    require((op, identity, args) == (1, handle, (int.from_bytes(b"HIANAM01", "little"),)),
            "complete named rank capture differs")
    names = _capture_names(payload)
    require(len(names) == 12 and names[7] == ("unit-7.hepta", before)
            and sum(path == before for _, path in names) == 1,
            "one original rank error packer capture required")
    names[7] = names[7][0], after
    selected = bytearray(struct.pack("<Q", len(names)))
    for alias, path in names:
        a, p = alias.encode("ascii"), path.encode("ascii")
        selected += struct.pack("<2Q", len(a), len(p)) + a + p
    return op, identity, args, bytes(selected)


def authored_successor(previous):
    """Keep the old rank ABI and checks while compiling the actual current source."""
    from tools import hia_background_error_status as status
    require(pin(previous) == PREVIOUS_GRAPH, "complete retained background rank graph differs")
    published, nodes = parse_graph(previous)
    require(published == 2 and len(nodes) == 936 and max(n[1] for n in nodes) == 592,
            "retained background rank domain differs")
    captures = dict(CAPTURES)
    pickers = {index: (handle, args, first) for index, handle, args, first in PICKERS}
    literals = {index: (handle, field) for index, handle, field in SOURCE_LITERALS}
    result, changes = [], []
    for index, node in enumerate(nodes):
        if index in captures:
            replacement = _capture_path(node, captures[index], PUBLIC_PACKER, STATUS_PACKER)
            changes.append({"previous_node": index, "current_node": len(result),
                            "kind": "explicit-HIA-status-packer", "handle": captures[index],
                            "alias": "unit-7.hepta", "before": PUBLIC_PACKER, "after": STATUS_PACKER})
            result.append(replacement)
        elif index in pickers:
            handle, args, first = pickers[index]
            require(node == (4, handle, args, b""), "original rank error selector differs")
            replacement = status._selection_nodes(handle, args, first)
            changes.append({"previous_node": index, "current_node": len(result),
                            "kind": "explicit-status-ABI-view", "status_handle": handle,
                            "raw_handle": first, "nodes_added": len(replacement) - 1})
            result.extend(replacement)
        elif index in literals:
            handle, field = literals[index]
            require(node == (12, handle, (), status._literal(status.PREVIOUS_SOURCE, field)),
                    "original rank error source identity differs")
            replacement = status._literal(status.CURRENT_SOURCE, field)
            changes.append({"previous_node": index, "current_node": len(result),
                            "kind": "current-source-identity", "handle": handle, "field": field,
                            "before_hex": node[3].hex(), "after_hex": replacement.hex()})
            result.append((12, handle, (), replacement))
        else:
            result.append(node)
    require(len(result) == 954 and max(n[1] for n in result) == 606
            and len({n[1] for n in result if n[1]}) == sum(bool(n[1]) for n in result)
            and [n for n in result if n[0] == 7] == [n for n in nodes if n[0] == 7],
            "rank successor exceeded its declared domain or changed publication")
    return encode_graph(published, result), changes


def _profile(root):
    from tools import hia_background_error_status as status
    root = Path(root)
    require((root / SELF).read_bytes() == EXECUTED_SOURCE,
            "executing rank ABI author differs from physical source")
    raw = (root / PROFILE).read_bytes()
    require(sha256(raw).hexdigest() == PROFILE_SHA256, "complete rank ABI profile differs")
    selected = json.loads(raw)
    require(canonical(selected) == raw
            and selected["schema"] == "hepta.hia.background-rank-status-successor.v1"
            and selected["graph"]["path"] == GRAPH
            and selected["graph"]["previous"] == PREVIOUS_GRAPH
            and selected["public_error_source"] == status.CURRENT_SOURCE
            and selected["current_raw_image"] == status.CURRENT_IMAGE
            and selected["status_image"] == status.STATUS_IMAGE
            and selected["status_spans"] == [list(span) for span in status.STATUS_SPANS]
            and selected["public_packer_source"] == PUBLIC_PACKER_SOURCE
            and selected["status_packer"]["path"] == STATUS_PACKER
            and selected["status_packer"]["source"] == STATUS_PACKER_SOURCE
            and selected["status_packer"]["image"] == STATUS_PACKER_IMAGE
            and set(selected["host_source_relations"]) == set(HOST_SOURCES)
            and all(selected[key] is False for key in (
                "native_limits_changed", "native_execution_claimed", "native_cold_qualified",
                "native_release_qualified", "historical_publication_names_and_pins_changed",
                "public_NDU_source_changed", "generated_machine_instruction_literals_added")),
            "rank ABI successor changed its declared scope")
    return selected


def host_source_predecessor(raw, relation):
    previous = audit.project(raw, relation, reverse=True)
    require(audit.project(previous, relation, reverse=False) == raw,
            "complete background rank host source replay differs")
    return previous


def retained_host_source(name, *, root=ROOT):
    """Return labelled historical data, without changing physical source captures."""
    root = Path(root)
    selected = _profile(root)
    raw = (root / name).read_bytes()
    relation = selected["host_source_relations"].get(name)
    return host_source_predecessor(raw, relation) if relation is not None else raw


def load_profile(root=ROOT):
    from tools import hia_background_error_status as status
    from tools.hia_borrowed_u64_ndu import profile as ndu_profile
    root = Path(root)
    selected = _profile(root)
    for name, relation in selected["host_source_relations"].items():
        host_source_predecessor((root / name).read_bytes(), relation)
    retained = ndu_profile(lambda name: (root / name).read_bytes())
    source = (root / status.SOURCE).read_bytes()
    public_packer = (root / PUBLIC_PACKER).read_bytes()
    compat_packer = (root / STATUS_PACKER).read_bytes()
    require(pin(source) == status.CURRENT_SOURCE
            and pin(source_predecessor(source, retained["source_relations"][status.SOURCE]))
            == status.PREVIOUS_SOURCE,
            "complete current public error source lineage differs")
    require(pin(public_packer) == PUBLIC_PACKER_SOURCE
            and pin(compat_packer) == STATUS_PACKER_SOURCE
            and source_predecessor(public_packer, retained["source_relations"][PUBLIC_PACKER]) == compat_packer,
            "explicit HIA status packer is not the complete reviewed ABI source")
    require(pin((root / status.PROFILE).read_bytes()) == selected["retained_background_core_profile"],
            "immutable background core profile changed")
    return selected


def predecessor(current, *, profile):
    """Recover the complete old graph, including every negative and product check."""
    from tools import hia_background_error_status as status
    require(pin(current) == profile["graph"]["current"], "complete current background rank graph differs")
    published, nodes = parse_graph(current)
    require(published == 2 and len(nodes) == 954, "current background rank domain differs")
    captures = dict(CAPTURES)
    pickers = {index: (handle, args, first) for index, handle, args, first in PICKERS}
    literals = {index: (handle, field) for index, handle, field in SOURCE_LITERALS}
    previous, at = [], 0
    for index in range(936):
        if index in captures:
            previous.append(_capture_path(nodes[at], captures[index], STATUS_PACKER, PUBLIC_PACKER))
            at += 1
        elif index in pickers:
            handle, args, first = pickers[index]
            expected = status._selection_nodes(handle, args, first)
            require(nodes[at:at + len(expected)] == expected, "complete rank status view differs")
            previous.append((4, handle, args, b""))
            at += len(expected)
        elif index in literals:
            handle, field = literals[index]
            require(nodes[at] == (12, handle, (), status._literal(status.CURRENT_SOURCE, field)),
                    "current rank source identity differs")
            previous.append((12, handle, (), status._literal(status.PREVIOUS_SOURCE, field)))
            at += 1
        else:
            previous.append(nodes[at])
            at += 1
    require(at == len(nodes), "extra nodes after rank ABI inverse")
    raw = encode_graph(published, previous)
    require(pin(raw) == PREVIOUS_GRAPH, "complete original rank graph inverse differs")
    replay, changes = authored_successor(raw)
    require(replay == current and changes == profile["graph"]["changes"],
            "complete rank graph replay differs")
    return raw


def bind_graph(raw, *, profile):
    if pin(raw) == profile["graph"]["current"]:
        predecessor(raw, profile=profile)
        return raw
    current, changes = authored_successor(raw)
    require(pin(current) == profile["graph"]["current"] and changes == profile["graph"]["changes"]
            and predecessor(current, profile=profile) == raw,
            "complete authored rank successor differs")
    return current
