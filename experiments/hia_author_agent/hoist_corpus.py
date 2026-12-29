# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Count all local opportunities and cross-check one maximally distant hoist per eligible source."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import hoist as h
from rename import digest, pinned, require, wire
from rename_corpus import BASE, INDEX, inventory, native


def choices(doc, groups):
    """Consecutive runs of allowed ops. Last argument definition bounds each legal prefix."""
    total = movable = 0
    choice = blocked = None
    for fi, fn in enumerate(doc["functions"]):
        for bi, block in enumerate(fn["blocks"]):
            ops = block["ops"]
            prior = -1
            first = 0
            positions = {}
            for oi, op in enumerate(ops):
                if not h.allowed(op, doc["schema"]):
                    first = oi+1
                    continue
                left, right = groups.group(fi, bi, oi)
                if prior != left:
                    first = oi
                prior = right
                name = op["out"][0]["name"]
                latest = max((positions.get(v, -1) for v in op["args"]), default=-1)
                anchor = max(first, latest+1)
                if latest >= first and blocked is None:
                    blocked = fn["name"], name, ops[latest]["out"][0]["name"]
                if anchor < oi:
                    count = oi-anchor
                    total += count
                    movable += 1
                    # Tie breaks favor a non-constant, then source order.
                    priority = count, bool(op["args"])
                    if choice is None or priority > choice[0]:
                        choice = priority, fn["name"], name, ops[anchor]["out"][0]["name"]
                positions[name] = oi
    return total, movable, choice[1:] if choice else None, blocked


def run_file(job):
    root, inputs, tool, row = job
    sys.path.insert(0, str(root))
    from hepta.hia_agent_assembly import assemble_program_with_map
    path, pin, surface, *_ = row
    raw = pinned(inputs / path, pin)
    program, locations = assemble_program_with_map(raw)
    total, movable, choice, blocked = choices(program.as_dict(), h.Groups(raw, locations))
    if blocked:
        try:
            h.prepare(raw, program, locations, *blocked)
        except h.Refused as refused:
            require(str(refused) == "input_not_available", "host refusal " + path)
        else:
            raise ValueError("missed dependency " + path)
        payload = h.command(*blocked, raw)
        require(native(tool, payload) == (2, digest(b"")), "native dependency " + path)
    report = None
    if choice:
        try:
            candidate, report = h.checked(tool, raw, program, locations, *choice)
        except ValueError as error:
            raise ValueError(f"{path} {choice}: {error}") from error
        require(len(candidate) == len(raw), "byte budget")
    return [path, surface, program.sha256, total, movable, blocked, report]


def run(root, inputs, refs, tool, jobs):
    pinned(tool, h.IMAGE)
    pinned(tool.with_name("hoist.hepta"), h.SOURCE)
    rows = inventory(refs)
    tasks = [(root, inputs, tool, row) for row in rows]
    result = []
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        for i, item in enumerate(pool.map(run_file, tasks), 1):
            result.append(item)
            if i % 25 == 0:
                print(i, file=sys.stderr, flush=True)
    pinned(tool, h.IMAGE)
    require(len(result) == 555 and [r[0] for r in result] == [r[0] for r in rows], "coverage")
    previews = [r[-1]["evidence"] for r in result if r[-1]]
    return dict(schema="hepta.experimental.hia.hoist-corpus.v1", revision=BASE, pinned_matrix=INDEX,
                image=h.IMAGE, source=h.SOURCE, sources=Counter(r[1] for r in result),
                eligible_by_host=Counter(r[1] for r in result if r[3]),
                eligible_pairs_by_host=sum(r[3] for r in result),
                movable_results_by_host=sum(r[4] for r in result),
                without_permitted_move=[r[0] for r in result if not r[3]],
                native_previews_checked=len(previews),
                native_dependency_refusals_checked=sum(bool(r[5]) for r in result),
                moving_opcodes=Counter(e["moving_opcode"] for e in previews),
                maximum_distance=max(e["crossed"] for e in previews),
                total_crossed=sum(e["crossed"] for e in previews),
                drivers={n: digest((HERE/n).read_bytes()) for n in
                         ("hoist.hia.inc", "hoist.sh", "hoist.py", "hoist_corpus.py",
                          "rename_corpus.py", "rename.py", "bridge.py")},
                ordered_checks=digest(wire(result)), executes_inputs=False, writes_sources=False,
                speedup_claimed=False)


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
