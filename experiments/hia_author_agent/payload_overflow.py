# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Measure the assembly pair where hosted Core JSON exceeds the fixed FRAMES packet limit."""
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
from payload_pair import COMPILER, LIMIT, METER, compare_pair, measure_pair
from rename import digest, pinned, require, wire
from rename_corpus import BASE, INDEX, inventory


def run_file(job):
    root, inputs, compiler, meter, mover, indexer, record = job
    sys.path.insert(0, str(root))
    from hepta.hia_agent_assembly import assemble_program, assemble_program_with_map
    path, pin, surface, status, route, products = record
    raw = pinned(inputs/path, pin)
    if route != "plain":
        return [path, None, None]
    admitted = assemble_program(raw)
    size = len(admitted.canonical_bytes)
    if size <= LIMIT or admitted.as_dict().get("exports"):
        return [path, size, None]
    require(status == 0 and len(products) == 1, "frozen route")
    program, locations = assemble_program_with_map(raw)
    require(program.canonical_bytes == admitted.canonical_bytes, "Core identity")
    index = Index(raw, program, locations)
    info = index.verify(indexer)
    detail = dict(source=path, core_bytes=size, input_bytes=len(raw), index_sha256=info["index_sha256"])
    if index.eligible:
        row = max(index.eligible, key=lambda r: (r["count"], r["opcode"] != "const"))
        candidate, preview = checked(mover, raw, program, locations, row["function"],
                                     row["name"], row["earliest"])
        report = compare_pair(compiler, meter, raw, candidate, preview)
        original = report["original"]
        detail.update(comparison=report["comparison_sha256"],
                      delta=report["candidate_minus_original"]["payload_bytes"],
                      payload_changed=report["payload_changed"], crossed=row["count"])
    else:
        original = measure_pair(compiler, meter, raw, program)
    require(products[0] == ["", original["product_sha256"]], "original identity " + path)
    detail.update(kind=original["format"], original_sha256=original["product_sha256"])
    return [path, size, detail]


def run(root, inputs, refs, compiler, meter, mover, indexer, jobs):
    tools = [(compiler, COMPILER), (meter, METER), (mover, IMAGE), (indexer, INDEXER)]
    for path, pin in tools:
        pinned(path, pin)
    records = inventory(refs)
    jobs_in = [(root, inputs, compiler, meter, mover, indexer, r) for r in records]
    result = []
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        for i, row in enumerate(pool.map(run_file, jobs_in), 1):
            result.append(row)
            if row[2] or i % 50 == 0:
                print(i, row[0] if row[2] else "", file=sys.stderr, flush=True)
    for path, pin in tools:
        pinned(path, pin)
    require(len(result) == 555 and [r[0] for r in result] == [r[0] for r in records], "coverage")
    oversized = [r[2] for r in result if r[2]]
    previews = [r for r in oversized if "comparison" in r]
    return dict(schema="hepta.experimental.hia.payload-overflow.v1", revision=BASE, pinned_matrix=INDEX,
                compiler=COMPILER, meter=METER, mover=IMAGE, indexer=INDEXER,
                checked_plain=sum(r[1] is not None for r in result),
                original_formats=Counter(r["kind"] for r in oversized),
                oversized_core_packets=len(oversized), previews=len(previews),
                payload_changed=sum(r["payload_changed"] for r in previews),
                payload_byte_deltas=Counter(str(r["delta"]) for r in previews),
                compiler_invocations=2*(len(oversized)+len(previews)),
                records=oversized,
                drivers={n: digest((HERE/n).read_bytes()) for n in
                         ("order_payload.hepta", "order_payload.sh", "payload_compare.py", "payload_pair.py",
                          "payload_overflow.py", "order_compare.py", "hoist.py", "moves.py", "rename.py",
                          "rename_corpus.py", "bridge.py")},
                ordered_checks=digest(wire(result)), inputs_executed=False, products_loaded=False,
                hosted_core_checked=True, backend_core_submitted=False, speedup_claimed=False)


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
