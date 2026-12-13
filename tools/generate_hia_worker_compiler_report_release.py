"""Author the independent native selected-compiler receipt release stage.

The serialized DAG captures and recompiles all four HIA owners, packs each
ordinary Worker stdio executable through the existing HIA packer, compares
every ELF byte, and recaptures the physical inputs before publication.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct

from tools import generate_hia_worker_compiler_report as report
from tools import generate_hia_worker_compiler_receipts as receipts
from tools.generate_hia_mcp_stdio_packer import (
    ARTIFACT_DIAGNOSTIC_MODE, MAGIC, SOURCE as STDIO_SOURCE, template,
)
from tools.generate_hia_native_controller_release import FILTER_POLICY
from tools.generate_hia_release_collection_release import CollectionRecipe
from tools.generate_hia_release_stage_recipes import PROGRAMS, Recipe

ROOT = Path(__file__).resolve().parents[1]
RECIPE = PROGRAMS + "release_stage_worker_compiler_report.hiastd"
SPECS = (("report", report.SOURCE), *receipts.SOURCES.items())
OUTPUTS = tuple("hia-worker-compiler-" + name for name, _ in SPECS)
COMPILED = tuple(sorted({PROGRAMS + FILTER_POLICY,
    PROGRAMS + "native_filter_packer.hepta", PROGRAMS + "selfhost.hepta",
    STDIO_SOURCE, *(path for _, path in SPECS)}))
# The native executor captures HIA inputs. The author and its Python template
# helper are development support; neither is an installed production input.
SOURCES = COMPILED


def build_recipe(root=ROOT):
    root = Path(root)
    r = CollectionRecipe()
    captured = {name: (root / name).read_bytes() for name in SOURCES}
    for name in SOURCES:
        r.source(name)
    r.compile_exact(COMPILED)
    r.small_builder = r.checked_kit("native_filter_packer.hepta")
    packer = r.native_filter(r.compiled[STDIO_SOURCE], wide=False)
    prefix, call = template(ARTIFACT_DIAGNOSTIC_MODE)
    products = {}
    for (name, source), output in zip(SPECS, OUTPUTS):
        image = r.compiled[source]
        wire = r.concat(r.literal(struct.pack("<2Q", MAGIC, ARTIFACT_DIAGNOSTIC_MODE)), image)
        actual = r.run(packer, wire, 0)
        expected = r.expected_elf(prefix, {"entry": call}, (("entry", 0),), (image,))
        r.node(8, (actual, expected))
        products[output] = actual
    for name in SOURCES:
        r.node(8, (r.source_views[name], Recipe.source(r, name)))
    if any((root / name).read_bytes() != raw for name, raw in captured.items()):
        raise ValueError("selected-compiler receipt inputs changed during authoring")
    for name in OUTPUTS:
        r.publish(name, products[name])
    if tuple(r.published) != OUTPUTS:
        raise ValueError("selected-compiler receipt publication order differs")
    if len(r.nodes) > 8192 or r.next_handle > 2049 or len(r.binary()) > 1048576:
        raise ValueError("selected-compiler receipt release exceeds original DAG bounds")
    return r


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    recipe = build_recipe(args.root)
    raw = recipe.binary()
    target = args.root / RECIPE
    if args.check:
        if target.read_bytes() != raw:
            raise SystemExit("selected-compiler receipt release recipe differs")
    else:
        target.write_bytes(raw)
        target.chmod(0o644)
    print(json.dumps({"recipe": RECIPE, "bytes": len(raw), "sha256": sha256(raw).hexdigest(),
        "nodes": len(recipe.nodes), "handles": recipe.next_handle - 1,
        "publications": recipe.published, "sources": SOURCES,
        "installed_selection_binding_qualified": False,
        "whole_native_worker_qualified": False}, sort_keys=True))
