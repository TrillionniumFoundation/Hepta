# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Compare every primitive text twice, as a single document and in a multi-file call."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from rename import EXAMPLE, digest, pinned, require, wire
from rename_corpus import BASE, INDEX, inventory
import value_index as vi

# A fixed additional module ensures every source also runs at nonzero
# file and byte offsets, even the longest member of the corpus.
CANARY = EXAMPLE.encode()


def batches(inputs, records):
    batch = []
    size = len(vi.frame(CANARY))
    count = vi.frame(CANARY).count(b"\n")
    for name, pin, surface, *_ in records:
        raw = pinned(inputs / name, pin)
        packet = vi.frame(raw)
        more, lines = len(packet), packet.count(b"\n")
        if batch and (size+more > 850000 or count+lines > 13300 or len(batch) == 63):
            yield batch
            batch = []
            size = len(vi.frame(CANARY))
            count = vi.frame(CANARY).count(b"\n")
        batch.append((name, pin, surface))
        size += more
        count += lines
    if batch:
        yield batch


def check(task):
    root, inputs, tool, baseline, entries = task
    sys.path.insert(0, str(root))
    from hepta.hia_agent_assembly import assemble_program_with_map
    modules = [CANARY] + [pinned(inputs / path, pin) for path, pin, _ in entries]
    mixed = vi.native(tool, modules)
    expected_batch = bytearray(baseline)
    results = []
    for i, (path, _, surface) in enumerate(entries, 1):
        raw = modules[i]
        single = vi.native(tool, [raw])
        program, positions = assemble_program_with_map(raw)
        oracle, stats = vi.expected(program, positions)
        require(oracle == single, "index and Core differ " + path)
        expected_batch.extend(vi.placed(single, i))
        results.append([path, surface, program.sha256, digest(single), len(single)//16, stats])
        del positions, program
    require(mixed == expected_batch, "batch scope or position mismatch " + entries[0][0])
    return results, digest(mixed)


def run(root, inputs, refs, tool, jobs):
    pinned(tool, vi.IMAGE)
    pinned(tool.with_name("value_index.hepta"), vi.SOURCE)
    baseline = vi.native(tool, [CANARY])
    records = inventory(refs)
    groups = list(batches(inputs, records))
    tasks = [(root, inputs, tool, baseline, entries) for entries in groups]
    rows, checks = [], []
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        for i, (result, batch) in enumerate(pool.map(check, tasks), 1):
            rows.extend(result)
            checks.append(batch)
            if i % 10 == 0:
                print(i, len(rows), file=sys.stderr, flush=True)
    pinned(tool, vi.IMAGE)
    require(len(rows) == 555 and [r[0] for r in rows] == [r[0] for r in records], "source coverage")
    totals = {k: sum(r[-1][k] for r in rows) for k in ("bindings", "aliases", "operands", "unused")}
    require(totals["bindings"] == 2020754 and totals["bindings"]+totals["aliases"] == 2058475,
            "declaration baseline")
    sites = sum((r[-1]["sites"] for r in rows), Counter())
    records = sum(r[4] for r in rows)
    require(records == sum(sites.values()) ==
            totals["bindings"]+totals["aliases"]+totals["operands"]+sites["origin"], "position total")
    return dict(schema="hepta.experimental.hia.value-index-corpus.v1", revision=BASE,
                source=vi.SOURCE, image=vi.IMAGE, pinned_matrix=INDEX, probes_sha256=digest(CANARY),
                drivers={name: digest((HERE/name).read_bytes()) for name in
                         ("value_index.hia.inc", "value_index.sh", "value_index.py",
                          "value_index_corpus.py", "rename_corpus.py", "rename.py", "bridge.py")},
                sources=Counter(r[1] for r in rows), batches=len(groups), largest_batch=max(map(len, groups))+1,
                single_matches=len(rows), mixed_matches=len(rows), records=records,
                sites=sites, types=sum((r[-1]["types"] for r in rows), Counter()),
                largest_index=max(r[4] for r in rows), most_operands=max(r[-1]["most"] for r in rows),
                ordered_source_checks=digest(wire(rows)), ordered_batch_checks=digest(wire(checks)),
                submitted_programs_executed=False, **totals)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("tool", type=Path)
    parser.add_argument("--inputs", type=Path)
    parser.add_argument("--references", type=Path, default=HERE.parent / "hia_agent_audit")
    parser.add_argument("--jobs", type=int, choices=range(1, 5), default=2)
    args = parser.parse_args()
    result = run(args.root.resolve(strict=True), (args.inputs or args.root).resolve(strict=True),
                 args.references.resolve(strict=True), args.tool.resolve(strict=True), args.jobs)
    print(json.dumps(result, sort_keys=True, indent=2))
