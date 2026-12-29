# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Measure every indexed order on explicitly exported scalar modules in the frozen corpus."""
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
from order_compare import COMPILER, METRICS, compare, measure, profile
from rename import digest, pinned, require, wire
from rename_corpus import BASE, INDEX, inventory


def run_file(job):
    root, inputs, compiler, meter, mover, indexer, record = job
    sys.path.insert(0, str(root))
    from hepta.hia_agent_assembly import assemble_program_with_map
    path, pin, surface, status, route, products = record
    raw = pinned(inputs/path, pin)
    program, locations = assemble_program_with_map(raw)
    try:
        profile(program)
    except Refused as reason:
        return [path, surface, program.sha256, str(reason), None, []]
    require(route == "plain" and status == 0 and len(products) == 1, "explicit route " + path)
    index = Index(raw, program, locations)
    index.verify(indexer)
    known = measure(compiler, meter, raw, program)
    require(products[0] == ["", known["elf_sha256"]], "original product " + path)
    results = []
    for row in index.eligible:
        fn, name = row["function"], row["name"]
        for before in index.destinations(row):
            candidate, preview = checked(mover, raw, program, locations, fn, name, before)
            report = compare(compiler, meter, raw, candidate, preview)
            require(report["original"] == known, "original identity " + path)
            sizes = report["candidate_minus_original"]
            results.append([fn, name, before, report["comparison_sha256"], sizes["text_bytes"],
                            sizes["elf_bytes"], report["text_changed"]])
    require(len(results) == index.count, "destination coverage " + path)
    return [path, surface, program.sha256, "measured", known, results]


def run(root, inputs, refs, compiler, meter, mover, indexer, jobs):
    tools = [(compiler, COMPILER), (meter, METRICS), (mover, IMAGE), (indexer, INDEXER)]
    for path, pin in tools:
        pinned(path, pin)
    records = inventory(refs)
    result = []
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        tasks = [(root, inputs, compiler, meter, mover, indexer, row) for row in records]
        for i, row in enumerate(pool.map(run_file, tasks), 1):
            result.append(row)
            if i % 25 == 0:
                print(i, file=sys.stderr, flush=True)
    require(len(result) == 555 and [r[0] for r in result] == [r[0] for r in records], "coverage")
    for path, pin in tools:
        pinned(path, pin)
    measured = [r for r in result if r[3] == "measured"]
    variants = [v for row in measured for v in row[-1]]
    return dict(schema="hepta.experimental.hia.compare-order-corpus.v1", revision=BASE, pinned_matrix=INDEX,
                compiler=COMPILER, meter=METRICS, mover=IMAGE, indexer=INDEXER,
                sources=Counter(r[1] for r in result), programs=Counter(r[3] for r in result),
                measured_by_source=[dict(path=r[0], original_text_bytes=r[4]["text_bytes"],
                                         candidates=len(r[5]),
                                         text_byte_deltas=Counter(str(v[4]) for v in r[5])) for r in measured],
                modules_with_moves=sum(bool(r[5]) for r in measured), candidate_count=len(variants),
                compiler_invocations=3*len(measured)+6*len(variants),
                text_byte_deltas=Counter(str(v[4]) for v in variants),
                elf_byte_deltas=Counter(str(v[5]) for v in variants),
                text_changed=sum(v[6] for v in variants),
                drivers={n: digest((HERE/n).read_bytes()) for n in
                         ("order_metrics.hepta", "order_metrics.sh", "order_compare.py",
                          "order_compare_corpus.py", "hoist.py", "moves.py", "rename.py",
                          "rename_corpus.py", "bridge.py")},
                ordered_checks=digest(wire(result)), inputs_executed=False, objects_loaded=False,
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
