# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Recheck each previously oversized Core order directly against both assemblies on ordinary FRAMES."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from hoist import IMAGE, checked
from moves import IMAGE as INDEXER, Index
from payload_extended import COMPILER, MAX_GENERATED_CORE, METER, compare
from rename import LIMIT, digest, pinned, require, wire
from rename_corpus import BASE, INDEX, inventory

REFERENCE = "fa62bdbf4600c13f1c1f4fbb5b9a609c2818fda40264e67e42150335d88268e8"


def verify(task):
    root, inputs, compiler, meter, mover, indexer, row, previous = task
    sys.path.insert(0, str(root))
    from hepta.hia_agent_assembly import assemble_program_with_map
    path, pin, surface, status, route, products = row
    raw = pinned(inputs/path, pin)
    require(route == "plain" and not status and products == [["", previous["original"]["ordinary_product_sha256"]]],
            "ordinary frozen product")
    program, locations = assemble_program_with_map(raw)
    index = Index(raw, program, locations)
    index.verify(indexer)
    move = max(index.eligible, key=lambda r: (r["count"], r["opcode"] != "const"))
    candidate, preview = checked(mover, raw, program, locations, move["function"], move["name"], move["earliest"])
    require(digest(candidate) == previous["preview"], "same preview")
    info = compare(compiler, meter, raw, candidate, preview)
    for name in ("original", "candidate"):
        side = info[name]
        old = previous[name]
        require(side["core_bytes"] == old["core_bytes"] > LIMIT and
                side["core_sha256"] == side["wire_sha256"]["core"] == old["core_sha256"] and
                side["product_sha256"] == old["ordinary_product_sha256"] and
                side["product_bytes"] == old["ordinary_product_bytes"] and
                side["format"] == old["format"], "per-order identity " + path)
    return dict(source=path, function=move["function"], moving=move["name"], before=move["earliest"],
                comparison_sha256=info["comparison_sha256"], format=info["format"],
                payload_changed=info["payload_changed"], delta=info["candidate_minus_original"]["payload_bytes"])


def run(root, inputs, refs, compiler, meter, mover, indexer, jobs, receipt):
    tools = [(compiler, COMPILER), (meter, METER), (mover, IMAGE), (indexer, INDEXER)]
    for path, pin in tools:
        pinned(path, pin)
    prior = json.loads(pinned(receipt, REFERENCE))
    matrix = {r[0]: r for r in inventory(refs)}
    tasks = [(root, inputs, compiler, meter, mover, indexer, matrix[r["source"]], r) for r in prior["records"]]
    result = []
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        for row in pool.map(verify, tasks):
            result.append(row)
            print(len(result), row["source"], row["comparison_sha256"], file=sys.stderr, flush=True)
    for path, pin in tools:
        pinned(path, pin)
    require(len(result) == len({r["source"] for r in result}) == 17, "overflow coverage")
    return dict(schema="hepta.experimental.hia.payload-extended-corpus.v1", revision=BASE, pinned_matrix=INDEX,
                compiler=COMPILER, meter=METER, mover=IMAGE, indexer=INDEXER,
                supplied_assembly_limit=LIMIT, generated_core_limit=MAX_GENERATED_CORE,
                compiler_calls=6*len(result), matched_three_input_orders=2*len(result),
                matched_ordinary_originals=len(result), previews=len(result), records=result,
                prior_receipt_sha256=REFERENCE, wide_calls=0,
                payload_byte_deltas=Counter(str(r["delta"]) for r in result),
                payload_changed=sum(r["payload_changed"] for r in result),
                drivers={n: digest((HERE/n).read_bytes()) for n in
                         ("payload_extended.py", "qualify_extended.py", "payload_compare.py", "order_compare.py",
                          "hoist.py", "moves.py", "rename.py", "rename_corpus.py", "bridge.py")},
                ordered_checks=digest(wire(result)), inputs_executed=False, products_loaded=False,
                speedup_claimed=False)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("root", "compiler", "meter", "mover", "indexer"):
        cli.add_argument(key, type=Path)
    cli.add_argument("--inputs", type=Path)
    cli.add_argument("--references", type=Path, default=HERE.parent / "hia_agent_audit")
    cli.add_argument("--jobs", type=int, choices=range(1, 5), default=2)
    cli.add_argument("--receipt", type=Path, default=HERE/"payload-wide-586d7e1.json")
    arg = cli.parse_args()
    paths = (arg.root, arg.inputs or arg.root, arg.references, arg.compiler, arg.meter, arg.mover, arg.indexer)
    outcome = run(*(p.resolve(strict=True) for p in paths), arg.jobs, arg.receipt)
    print(json.dumps(outcome, indent=2, sort_keys=True))
