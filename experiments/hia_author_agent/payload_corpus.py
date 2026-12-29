# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Compare a maximal checked move for each unexported plain FRAMES product."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from hoist import IMAGE, Refused, checked
from moves import IMAGE as INDEXER, Index
from payload_compare import COMPILER, METER, compare, measure
from rename import digest, pinned, require, wire
from rename_corpus import BASE, INDEX, inventory


def run_file(job):
    root, inputs, compiler, meter, mover, indexer, record = job
    sys.path.insert(0, str(root))
    from hepta.hia_agent_assembly import assemble_program_with_map
    path, pin, surface, status, route, products = record
    raw = pinned(inputs/path, pin)
    if route != "plain":
        return [path, surface, route, None]
    program, locations = assemble_program_with_map(raw)
    if program.as_dict().get("exports"):
        return [path, surface, "scalar_object", None]
    require(status == 0 and len(products) == 1, "plain route " + path)
    table = Index(raw, program, locations)
    info = table.verify(indexer)
    detail = dict(core=program.sha256, index=info["index_sha256"])
    try:
        if table.eligible:
            # The same longest-move policy as hoist_corpus. Preserve source
            # order after the nonconstant tie break.
            moving = max(table.eligible, key=lambda row: (row["count"], row["opcode"] != "const"))
            candidate, preview = checked(mover, raw, program, locations, moving["function"],
                                         moving["name"], moving["earliest"])
            report = compare(compiler, meter, raw, candidate, preview)
            original = report["original"]
            detail.update(comparison=report["comparison_sha256"],
                          delta=report["candidate_minus_original"]["payload_bytes"],
                          payload_changed=report["payload_changed"], crossed=moving["count"])
        else:
            original = measure(compiler, meter, raw, program)
    except Refused as reason:
        return [path, surface, "refused_" + str(reason), detail]
    require(products[0] == ["", original["product_sha256"]], "pinned direct product " + path)
    detail.update(kind=original["format"], original=original)
    return [path, surface, "measured", detail]


def run(root, inputs, refs, compiler, meter, mover, indexer, jobs):
    tools = [(compiler, COMPILER), (meter, METER), (mover, IMAGE), (indexer, INDEXER)]
    for path, pin in tools:
        pinned(path, pin)
    records = inventory(refs)
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        tasks = [(root, inputs, compiler, meter, mover, indexer, row) for row in records]
        result = []
        for i, row in enumerate(pool.map(run_file, tasks), 1):
            result.append(row)
            if row[2].startswith("refused_"):
                print(row[0], row[2], file=sys.stderr, flush=True)
            if i % 25 == 0:
                print(i, file=sys.stderr, flush=True)
    require(len(result) == 555 and [r[0] for r in result] == [r[0] for r in records], "coverage")
    for path, pin in tools:
        pinned(path, pin)
    measured = [row[3] for row in result if row[2] == "measured"]
    changed = [r for r in measured if "comparison" in r]
    return dict(schema="hepta.experimental.hia.payload-corpus.v1", revision=BASE, pinned_matrix=INDEX,
                compiler=COMPILER, meter=METER, mover=IMAGE, indexer=INDEXER,
                sources=Counter(r[1] for r in result), programs=Counter(r[2] for r in result),
                refusals=[[r[0], r[2]] for r in result if r[2].startswith("refused_")],
                original_formats=Counter(r["kind"] for r in measured),
                original_product_bytes=sum(r["original"]["product_bytes"] for r in measured),
                compared_formats=Counter(r["kind"] for r in changed), previews=len(changed),
                successful_compiler_calls=3*(len(measured)+len(changed)),
                payload_changed=sum(r["payload_changed"] for r in changed),
                payload_byte_deltas=Counter(str(r["delta"]) for r in changed),
                total_crossed=sum(r["crossed"] for r in changed),
                drivers={n: digest((HERE/n).read_bytes()) for n in
                         ("order_payload.hepta", "order_payload.sh", "payload_compare.py", "payload_corpus.py",
                          "order_compare.py", "hoist.py", "moves.py", "rename.py", "rename_corpus.py", "bridge.py")},
                ordered_checks=digest(wire(result)), inputs_executed=False, products_loaded=False,
                speedup_claimed=False)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("root", "compiler", "meter", "mover", "indexer"):
        cli.add_argument(key, type=Path)
    cli.add_argument("--inputs", type=Path)
    cli.add_argument("--references", type=Path, default=HERE.parent / "hia_agent_audit")
    cli.add_argument("--jobs", type=int, choices=range(1, 5), default=2)
    arg = cli.parse_args()
    locations = (arg.root, arg.inputs or arg.root, arg.references, arg.compiler, arg.meter, arg.mover, arg.indexer)
    result = run(*(p.resolve(strict=True) for p in locations), arg.jobs)
    print(json.dumps(result, indent=2, sort_keys=True))
