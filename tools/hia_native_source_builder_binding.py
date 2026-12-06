"""Bind seven retained release DAGs to the actually constructed source builder.

The original V3 toolchain author, its 138 edits, and historical receipts remain
unchanged. This explicit successor changes only the digest and extent literals
whose sole consumers compare the imported hia-source-build capability. Every
source, business image, comparison, execution node and budget remains intact.
Both complete graph identities and the exact two-edit relation are authenticated.
This development author is not executed by the native release owner.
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
from tools import hia_native_toolchain_binding as prior

PROFILE_PATH = "docs/HIA_NATIVE_SOURCE_BUILDER_BINDING_V1.json"
PROFILE_SHA256 = "2f78dab029bda3f6971ac53613a4545af1a9c907f08fd20d3b53e188c57c746f"
PRIOR_AUTHOR_PIN = {"bytes": 14359,
    "sha256": "06dda1c502257a6728d8fb56a9fcc3ed48c0f85e8eafebe2b18220616593af76"}
PRIOR_TEST_PIN = {"bytes": 5017,
    "sha256": "069bf8840c439a78d997e2921ff061575e6d0cdeab47b9a15897c9d70d817f3f"}
PREVIOUS = {"bytes": 814475,
    "sha256": "d3f6ad17b19c179fa799e80d0220e2c20cfe17af2a007b40dd04c16219818073"}
CURRENT = {"bytes": 818691,
    "sha256": "affc4abc4b4ce0415406bce1268169bbed0f619b99d276e7b3e5713b4f95c8cb"}
STAGES = ("value_extension", "background_core", "background_rank",
    "generation_sidecar", "generation_frontend", "generation_prepare", "generation_root")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def _operands(op, args):
    """Typed handle operands in these seven complete frozen graph domains."""
    if op in (1, 11, 12):
        return ()
    if op in (2, 3, 4, 13, 15, 17):
        return args[:1]
    if op == 6:
        require(len(args) == 3, "source-builder graph invocation shape differs")
        return args[0], args[2]
    if op in (7, 8, 16):
        return args
    raise ValueError("operation outside the fixed source-builder binding domain")


def rewrite(raw, before, after):
    """Change exactly two capability-comparison literals, never their users.

    Whole-graph admission is performed by bind_graph/inverse_graph. This pure
    transformation independently rejects role confusion and additional users.
    """
    require(type(raw) is bytes, "complete immutable release graph required")
    require((before == PREVIOUS and after == CURRENT)
            or (before == CURRENT and after == PREVIOUS),
            "unreviewed source-builder identity transition")
    published, nodes = prior.parse_graph(raw)
    require(prior.encode_graph(published, nodes) == raw, "noncanonical release graph")
    definitions = {handle: (i, op, args, payload)
                   for i, (op, handle, args, payload) in enumerate(nodes) if handle}
    require(len(definitions) == sum(bool(row[1]) for row in nodes),
            "duplicate release graph handle")
    imports = [(i, handle) for i, (op, handle, args, payload) in enumerate(nodes)
               if op == 11 and payload == b"hia-source-build" and args == ()]
    require(len(imports) == 1 and imports[0][1] != 0,
            "one exact imported source-builder capability required")
    imported = imports[0][1]
    users = {}
    for i, (op, _handle, args, _payload) in enumerate(nodes):
        for handle in _operands(op, args):
            require(handle in definitions, "undefined release graph handle")
            users.setdefault(handle, []).append(i)
    result = list(nodes)
    edits = []
    for operation, field in ((13, "sha256"), (17, "bytes")):
        views = [(i, handle) for i, (op, handle, args, payload) in enumerate(nodes)
                 if op == operation and args == (imported,) and payload == b""]
        require(len(views) == 1 and views[0][1] != 0,
                "one original source-builder digest and extent view required")
        view_index, view = views[0]
        comparisons = users.get(view, [])
        require(len(comparisons) == 1, "source-builder view has an extra consumer")
        comparison_index = comparisons[0]
        op, handle, pair, payload = nodes[comparison_index]
        require(op == 8 and handle == 0 and payload == b"" and len(pair) == 2
                and pair.count(view) == 1, "original source-builder comparison required")
        literal = pair[1 - pair.index(view)]
        require(literal in definitions and literal != imported,
                "source-builder comparison literal missing")
        literal_index, literal_op, literal_args, literal_raw = definitions[literal]
        require(literal_op == 12 and literal_args == (),
                "source-builder comparison must retain its exact literal")
        require(users.get(literal) == [comparison_index],
                "source-builder literal has a non-comparison or duplicate consumer")
        require(imports[0][0] < view_index < comparison_index
                and literal_index < comparison_index,
                "original source-builder comparison order differs")
        old = bytes.fromhex(before[field]) if field == "sha256" else struct.pack("<Q", before[field])
        new = bytes.fromhex(after[field]) if field == "sha256" else struct.pack("<Q", after[field])
        require(literal_raw == old and len(old) == len(new),
                "source-builder comparison selects a different complete identity")
        result[literal_index] = (literal_op, literal, literal_args, new)
        edits.append({"node": literal_index, "handle": literal, "operation": 12,
            "field": field, "view_node": view_index, "comparison_node": comparison_index,
            "before_hex": old.hex(), "after_hex": new.hex()})
    edits.sort(key=lambda row: row["node"])
    require(len({row["node"] for row in edits}) == 2, "two distinct source-builder literals required")
    encoded = prior.encode_graph(published, result)
    require(len(encoded) == len(raw) and len(result) == len(nodes),
            "source-builder binding changed the original byte or node budget")
    selected = {row["node"] for row in edits}
    for i, (old, new) in enumerate(zip(nodes, result, strict=True)):
        require(old[:3] == new[:3] and (i in selected or old == new),
                "source-builder binding changed an original execution or business assertion")
    return encoded, edits


def load_profile(root=ROOT):
    root = Path(root)
    require(pin((root / "tools/hia_native_toolchain_binding.py").read_bytes()) == PRIOR_AUTHOR_PIN,
            "complete original V3 author changed")
    prior.load_profile(root)
    raw = (root / PROFILE_PATH).read_bytes()
    require(sha256(raw).hexdigest() == PROFILE_SHA256,
            "unreviewed complete source-builder binding profile")
    profile = json.loads(raw)
    require(profile["schema"] == "hepta.hia.native-source-builder-binding.v1"
            and profile["previous"] == PREVIOUS and profile["current"] == CURRENT
            and tuple(profile["stages"]) == STAGES and set(profile["graphs"]) == set(STAGES)
            and profile["whole_release_qualified"] is False,
            "source-builder profile domain differs")
    return profile


def _record(raw, stage, root):
    profile = load_profile(root)
    require(type(stage) is str and stage in STAGES, "unregistered source-builder release stage")
    require(type(raw) is bytes, "complete immutable release graph required")
    return profile["graphs"][stage]


def bind_graph(raw, stage, *, root=ROOT):
    record = _record(raw, stage, root)
    if pin(raw) == record["current"]:
        inverse_graph(raw, stage, root=root)
        return raw
    require(pin(raw) == record["previous"], "complete predecessor release graph differs")
    current, edits = rewrite(raw, PREVIOUS, CURRENT)
    require(pin(current) == record["current"] and edits == record["edits"],
            "complete current source-builder graph or edit relation differs")
    original, _ = rewrite(current, CURRENT, PREVIOUS)
    require(original == raw, "whole predecessor graph inverse differs")
    return current


def inverse_graph(raw, stage, *, root=ROOT):
    record = _record(raw, stage, root)
    require(pin(raw) == record["current"], "complete current release graph differs")
    original, _ = rewrite(raw, CURRENT, PREVIOUS)
    require(pin(original) == record["previous"], "complete V3 predecessor graph differs")
    replay, edits = rewrite(original, PREVIOUS, CURRENT)
    require(replay == raw and edits == record["edits"],
            "complete source-builder graph forward replay differs")
    legacy = prior.load_profile(root)
    require(prior.bind_graph(original, stage, profile=legacy) == original,
            "inverse graph is not the exact original V3 current graph")
    return original


def prepare(root=ROOT, *, write=False):
    root = Path(root)
    load_profile(root)
    prepared = []
    for stage in STAGES:
        path = root / prior.BOOT / ("release_stage_" + stage + ".hiastd")
        before = path.read_bytes()
        after = bind_graph(before, stage, root=root)
        prepared.append((path, before, after))
    require(write or all(before == after for _, before, after in prepared),
            "retained release graphs still require explicit source-builder binding")
    if write:
        for path, before, _ in prepared:
            require(path.read_bytes() == before, "source-builder input changed before publication")
        for path, before, after in prepared:
            if before != after:
                path.write_bytes(after)
    return {"schema": "hepta.hia.source-builder-binding-preparation.v1",
        "graphs": len(prepared), "edited_literals": 2 * len(prepared),
        "profile_sha256": PROFILE_SHA256, "all_current": True,
        "native_execution_claimed": False, "whole_release_qualified": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    print(json.dumps(prepare(args.root, write=args.write), sort_keys=True))


if __name__ == "__main__":
    main()
