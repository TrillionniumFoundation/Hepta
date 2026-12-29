# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Expand native legal intervals and compare every ordered pair with hosted Core."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from moves import IMAGE, SOURCE, Index
from rename import digest, pinned, require, wire
from rename_corpus import BASE, INDEX, inventory


def expanded(table):
    # verify() first checked the complete native and hosted byte tables for equality.
    # Read those bytes as earlier physical result intervals. Check names, scope and order.
    words = list(struct.iter_unpack("<Q", memoryview(table.expected)[8:]))
    values = []
    for word, in words:
        start, size = word & 0xfffff, (word >> 20) & 1023
        values.append(table.raw[start:start+size].decode("ascii"))
    rows = list(table.results.values())
    n = 0
    commit = sha256()
    for i, ((word,), row) in enumerate(zip(words, rows, strict=True)):
        count = (word >> 30) & 65535
        require(0 <= count <= i, "invalid range")
        if not count:
            continue
        names = values[i-count:i]
        require(values[i] == row["name"] and names == table.destinations(row), "target names")
        require(all(r["function"] == row["function"] and r["block"] == row["block"] and
                    r["op"] == row["op"]-count+j for j, r in enumerate(rows[i-count:i])),
                "target scope or order")
        commit.update(wire([row["function"], row["block"], values[i], names]) + b"\n")
        n += count
    require(n == table.count, "coverage")
    return commit.hexdigest()


def run_file(job):
    root, inputs, tool, row = job
    sys.path.insert(0, str(root))
    from hepta.hia_agent_assembly import assemble_program_with_map
    path, pin, surface, *_ = row
    raw = pinned(inputs / path, pin)
    try:
        index = Index(raw, *assemble_program_with_map(raw))
        summary = index.verify(tool)
        return path, surface, summary, expanded(index), Counter(r["opcode"] for r in index.eligible)
    except ValueError as error:
        raise ValueError(f"{path}: {error}") from error


def run(root, inputs, refs, tool, jobs):
    pinned(tool, IMAGE)
    pinned(tool.with_name("moves.hepta"), SOURCE)
    inventory_rows = inventory(refs)
    tasks = [(root, inputs, tool, row) for row in inventory_rows]
    result = []
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        for i, row in enumerate(pool.map(run_file, tasks), 1):
            result.append(row)
            if i % 25 == 0:
                print(i, file=sys.stderr, flush=True)
    pinned(tool, IMAGE)
    require(len(result) == 555 and [r[0] for r in result] == [r[0] for r in inventory_rows], "coverage")
    totals = {key: sum(r[2][key] for r in result) for key in
              ("results", "permitted_operations", "movable_results", "legal_destinations")}
    prior = json.loads(pinned(HERE / "hoist-586d7e1.json",
                             "d83c6ed497170c42a630edb2cd47a1c21269fec3691907171fca380c01b7002b"))
    eligible = Counter(r[1] for r in result if r[2]["movable_results"])
    require(totals["legal_destinations"] == prior["eligible_pairs_by_host"] and
            totals["movable_results"] == prior["movable_results_by_host"] and
            eligible == prior["eligible_by_host"], "independent prior counts")
    return dict(schema="hepta.experimental.hia.moves-corpus.v1", revision=BASE, pinned_matrix=INDEX,
                image=IMAGE, source=SOURCE, sources=Counter(r[1] for r in result), eligible=eligible,
                maximum_distance=max(r[2]["maximum_distance"] for r in result), **totals,
                movable_opcodes=sum((r[4] for r in result), Counter()),
                drivers={n: digest((HERE/n).read_bytes()) for n in
                         ("moves.hia.inc", "moves.sh", "moves.py", "moves_corpus.py", "hoist.py",
                          "hoist-586d7e1.json", "rename_corpus.py", "rename.py", "bridge.py")},
                ordered_checks=digest(wire(result)), expanded_pair_checks=digest(wire([r[3] for r in result])),
                executes_inputs=False, applied_moves=0, speedup_claimed=False)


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
