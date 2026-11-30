"""Derive the proof SHA source inside the fixed Selfhost parameter domain.

The cold source remains the current complete-block implementation.  This
author selects its exact pre-complete-block body for the proof role: it removes
only the already reviewed branch/helper pair and replays that same complete
transformation back to the entire current author and physical HIA source.
No historical source or machine image is an input.
"""
from __future__ import annotations

import argparse
import ast
from hashlib import sha256
import json
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_cold_sha_alias as cold_author
from tools.hia_cold_sha_blocks import helper_source, prove_complete_blocks_source
from tools.hia_selfhost_limits import MAX_INSTRUCTIONS

ROOT = Path(__file__).resolve().parents[1]
CURRENT_SOURCE = "examples/hia_bootstrap/cold_sha256_nonalias.hepta"
OUTPUT_SOURCE = "examples/hia_bootstrap/proof_sha256_nonalias.hepta"
CURRENT_AUTHOR_SHA256 = "787366c1e4807a5e2b58422329b4165ccc312fb7c0d48625b313e3ac8c8e5eb5"
CURRENT_SOURCE_SHA256 = "1a95cb42267f5c5e678456e3c2e492647501a1fc49f6011f54e68333ab7d3bc4"
SOURCE_INPUTS = (
    CURRENT_SOURCE,
    "tools/generate_hia_cold_sha_alias.py",
    "tools/hia_cold_sha_blocks.py",
    "tools/generate_hia_cold_sha256_stream.py",
    "tools/generate_hia_selfhost.py",
)
ADDED_BRANCH = """if used == 0 and length(s) - i >= 128:
    i = compress_complete_blocks(s, w, i, i + (((length(s) - i) >> 6) - 1) * 64)
"""


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def _one(values, label):
    if len(values) != 1:
        raise ValueError("proof SHA expected one " + label)
    return values[0]


def derive(current_author, current_hia):
    """Admit the whole current source before the exact inverse and replay."""
    if (type(current_author) is not str or type(current_hia) is not bytes
            or sha256(current_author.encode()).hexdigest() != CURRENT_AUTHOR_SHA256
            or sha256(current_hia).hexdigest() != CURRENT_SOURCE_SHA256):
        raise ValueError("proof SHA current source identity differs")
    current_document = cold_author.document(current_author, "cold_sha256_nonalias")
    if render_assembly(current_document).encode() != current_hia:
        raise ValueError("proof SHA current author does not reproduce physical HIA")

    module = ast.parse(current_author)
    helpers = ast.parse(helper_source()).body
    if (len(helpers) != 1 or not module.body
            or ast.dump(module.body[-1]) != ast.dump(helpers[0])):
        raise ValueError("proof SHA complete-block helper differs")
    stream = _one([n for n in module.body
                   if isinstance(n, ast.FunctionDef) and n.name == "stream"], "entry")
    update = _one([n for n in stream.body
                   if isinstance(n, ast.If) and ast.unparse(n.test) == "op == 1"],
                  "update branch")
    loop = _one([n for n in update.body if isinstance(n, ast.While)], "update loop")
    expected = ast.parse(ADDED_BRANCH).body[0]
    if (ast.unparse(loop.test) != "i < length(s)" or len(loop.body) != 2
            or ast.dump(loop.body[0]) != ast.dump(expected)):
        raise ValueError("proof SHA complete-block branch differs")
    loop.body.pop(0)
    module.body.pop()
    compatible_author = ast.unparse(ast.fix_missing_locations(module)) + "\n"
    restored, relation = prove_complete_blocks_source(compatible_author)
    if restored != current_author:
        raise ValueError("proof SHA forward replay differs from entire current author")
    if render_assembly(cold_author.document(restored, "cold_sha256_nonalias")).encode() != current_hia:
        raise ValueError("proof SHA forward replay differs from entire physical HIA")

    document = cold_author.document(compatible_author, "cold_sha256_nonalias")
    widths = [len(block["params"]) for fn in document["functions"] for block in fn["blocks"]]
    edges = []
    for fn in document["functions"]:
        if len(fn["params"]) > 16:
            raise ValueError("proof SHA function exceeds original parameter domain")
        for block in fn["blocks"]:
            term = block["term"]
            if term["op"] == "jump":
                edges.append(len(term["args"]))
            elif term["op"] == "branch":
                edges.extend(len(term[key]["args"]) for key in ("then", "else"))
            if any(len(op["args"]) > 16 for op in block["ops"]):
                raise ValueError("proof SHA operation exceeds original argument domain")
    operations = sum(len(block["ops"]) for fn in document["functions"] for block in fn["blocks"])
    if max(widths + edges, default=0) > 16 or operations > MAX_INSTRUCTIONS:
        raise ValueError("proof SHA exceeds original Selfhost domain")
    raw = render_assembly(document).encode()
    if not 0 < len(raw) <= 1048576:
        raise ValueError("proof SHA exceeds original source capacity")
    profile = {
        "schema": "hepta.hia.proof-sha-source-profile.v1",
        "source": CURRENT_SOURCE, "source_pin": pin(current_hia),
        "current_author_sha256": sha256(current_author.encode()).hexdigest(),
        "compatible_author_sha256": sha256(compatible_author.encode()).hexdigest(),
        "output": OUTPUT_SOURCE, "output_pin": pin(raw),
        "complete_current_author_and_hia_replayed": True,
        "relation": relation,
        "original_maximum_parameters": 16,
        "maximum_block_parameters": max(widths, default=0),
        "maximum_edge_arguments": max(edges, default=0),
        "operations": operations,
        "cold_source_unchanged": True,
        "historical_source_or_image_consumed": False,
        "whole_native_release": False,
    }
    return raw, profile


def produce():
    before = {name: (ROOT / name).read_bytes() for name in SOURCE_INPUTS}
    raw, profile = derive(cold_author.nonalias_source(), before[CURRENT_SOURCE])
    if any((ROOT / name).read_bytes() != value for name, value in before.items()):
        raise ValueError("proof SHA authoring input changed during derivation")
    return raw, profile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    raw, profile = produce()
    target = ROOT / OUTPUT_SOURCE
    if args.check:
        if not target.is_file() or target.read_bytes() != raw:
            raise ValueError("proof SHA generated source is stale or missing")
    else:
        target.write_bytes(raw)
    print(json.dumps(profile, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
