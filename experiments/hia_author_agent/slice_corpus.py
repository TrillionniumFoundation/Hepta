# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Compare return, block and call demands against a worklist on every frozen HIA text."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from rename import digest, pinned, require, wire
from rename_corpus import BASE, INDEX, inventory
from value_slice import Closure, Graph, IMAGE, SOURCE


def choose(g):
    seen = set()
    groups = {}
    for name, fn in g.functions.items():
        n = sum(len(b["ops"]) for b in fn["blocks"])
        for block in fn["blocks"]:
            for v in block["term"].get("values", ()):
                groups.setdefault("returned", []).append((n, name, v))
            if block["id"] != fn["entry"]:
                for j, param in enumerate(block["params"]):
                    degree = len(g.pred[name, block["id"], j])
                    groups.setdefault("incoming", []).append((degree, name, param["name"]))
            for op in block["ops"]:
                if op["op"] == "call":
                    for j, result in enumerate(op["out"]):
                        groups.setdefault("call", []).append((j, name, result["name"]))
                elif op["args"]:
                    for result in op["out"]:
                        groups.setdefault("instruction", []).append((len(op["args"]), name, result["name"]))
    for role in ("returned", "incoming", "call", "instruction"):
        if role not in groups:
            continue
        # Select one distinct value per available category, with the
        # largest fan-in or output slot first and stable spelling ties.
        for _, fn, value in sorted(groups[role], reverse=True):
            if (fn, value) not in seen:
                seen.add((fn, value))
                yield role, fn, value
                break
    if not seen:
        fn, value = next(iter(g.defs))
        yield "first", fn, value


def run_file(job):
    root, inputs, tool, record = job
    sys.path.insert(0, str(root))
    from hepta.hia_agent_assembly import assemble_program_with_map
    path, pin, surface, *_ = record
    raw = pinned(inputs / path, pin)
    graph = Graph(raw, *assemble_program_with_map(raw))
    rows = []
    for category, fn, name in choose(graph):
        query = Closure(graph, fn, name)
        try:
            check = query.verify(tool)
        except ValueError as error:
            raise ValueError(f"{path} {fn} {name}: {error}") from error
        live = sum(p in graph.types for p in query.masks)
        evidence = Counter(e[5] for e in query.edges)
        shape = digest(wire([sorted(query.masks.items()), sorted(query.edges)]))
        rows.append([category, fn, name, check, shape, live, len(query.subscribers), evidence])
    return [path, surface, graph.program.sha256, len(graph.index), digest(graph.positions), rows]


def run(root, inputs, refs, tool, jobs):
    pinned(tool, IMAGE)
    pinned(tool.with_name("slice.hepta"), SOURCE)
    records = inventory(refs)
    tasks = [(root, inputs, tool, row) for row in records]
    result = []
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        for i, item in enumerate(pool.map(run_file, tasks), 1):
            result.append(item)
            if i % 25 == 0:
                print(i, file=sys.stderr, flush=True)
    pinned(tool, IMAGE)
    require(len(result) == 555 and [r[0] for r in result] == [r[0] for r in records], "source coverage")
    queries = [q for r in result for q in r[-1]]
    return dict(schema="hepta.experimental.hia.slice-corpus.v1", revision=BASE, pinned_matrix=INDEX,
                image=IMAGE, source=SOURCE, queries=len(queries), selected=Counter(q[0] for q in queries),
                sources=Counter(r[1] for r in result), position_links=sum(r[3] for r in result),
                largest_table=max(r[3] for r in result), largest_slice=max(q[5] for q in queries),
                live_definitions_across_queries=sum(q[5] for q in queries),
                nonempty_call_summaries=sum(bool(q[6]) for q in queries),
                derivations=sum((q[7] for q in queries), Counter()),
                drivers={n: digest((HERE/n).read_bytes()) for n in
                         ("slice.hia.inc", "slice.sh", "value_slice.py", "slice_corpus.py",
                          "rename_corpus.py", "rename.py", "bridge.py")},
                ordered_checks=digest(wire(result)), programs_executed=False, rewrites_applied=False)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("tool", type=Path)
    cli.add_argument("--inputs", type=Path)
    cli.add_argument("--references", type=Path, default=HERE.parent / "hia_agent_audit")
    cli.add_argument("--jobs", type=int, choices=range(1, 5), default=2)
    args = cli.parse_args()
    data = run(args.root.resolve(strict=True), (args.inputs or args.root).resolve(strict=True),
               args.references.resolve(strict=True), args.tool.resolve(strict=True), args.jobs)
    print(json.dumps(data, indent=2, sort_keys=True))
