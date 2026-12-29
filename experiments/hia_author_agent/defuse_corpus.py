# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Use the HIA listing to exercise selected formal, result and block-parameter queries."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import defuse as du
from bindings_corpus import BINDINGS, HEADER
from rename import digest, invoke, pinned, require, wire
from rename_corpus import BASE, INDEX, inventory
from rename_direct_corpus import EDITOR, rename


def select(table):
    require(table.startswith(HEADER), "native declaration header")
    entries = [line.split("\t") for line in table.decode("ascii").splitlines()[1:]]
    formals = {(fn, name) for role, fn, name, _ in entries if role == "param"}
    selected = {}
    for role, fn, name, typ in entries:
        if role == "block" and (fn, name) in formals:
            continue
        selected.setdefault(role, (fn, name, typ))
    require(set(selected) in ({"param", "result"}, {"param", "result", "block"}), "selection")
    for n in ("param", "result", "block"):
        if n in selected:
            fn, name, typ = selected[n]
            require(not any(f == fn and v == "selectedValue" for _, f, v, _ in entries),
                    "fixture name collision")
            yield n, fn, name, typ


def consume(job):
    root, inputs, editor, listing, tool, crosscheck, record = job
    path, pin, surface, *_ = record
    raw = pinned(inputs / path, pin)
    decls = invoke(listing, raw)
    checks = []
    core_sha = None
    if crosscheck:
        sys.path.insert(0, str(root))
        from hepta.hia_agent_assembly import assemble_program_with_map
        program, locations = assemble_program_with_map(raw)
        core = program.as_dict()
        core_sha = program.sha256
    for role, fn, name, typ in select(decls):
        rows = du.native(tool, raw, fn, name, typ)
        label = path + " " + fn + " " + name
        if crosscheck:
            require(rows == du.expected(raw, core, locations, fn, name), "Core positions " + label)
        candidate = rename(editor, raw, fn, name, "selectedValue")
        require(raw != candidate and candidate == du.edit(raw, rows, "selectedValue"),
                "replay positions " + label)
        checks.append([role, fn, name, typ, digest(du.table(rows)), digest(candidate),
                       Counter(row["kind"] for row in rows), Counter(row["site"] for row in rows)])
    return [path, surface, digest(decls), checks, core_sha]


def run(root, inputs, refs, editor, listing, tool, jobs, crosscheck):
    records = inventory(refs)
    pinned(editor, EDITOR)
    pinned(listing, BINDINGS)
    pinned(tool, du.IMAGE)
    pinned(tool.with_name("defuse.hepta"), du.SOURCE)
    tasks = [(root, inputs, editor, listing, tool, crosscheck, row) for row in records]
    results = []
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        for n, item in enumerate(pool.map(consume, tasks), 1):
            results.append(item)
            if n % 25 == 0:
                print(n, file=sys.stderr, flush=True)
    pinned(editor, EDITOR)
    pinned(listing, BINDINGS)
    pinned(tool, du.IMAGE)
    require(len(results) == 555 and [x[0] for x in results] == [x[0] for x in records], "coverage")
    checks = [check for record in results for check in record[3]]
    return dict(schema="hepta.experimental.hia.defuse-corpus.v1", revision=BASE, pinned_matrix=INDEX,
                source=du.SOURCE, defuse=du.IMAGE, listing=BINDINGS, editor=EDITOR,
                sources=Counter(x[1] for x in results), queries=Counter(t[0] for t in checks),
                kinds=sum((t[6] for t in checks), Counter()), sites=sum((t[7] for t in checks), Counter()),
                matched_renames=len(checks), matched_core_queries=len(checks) if crosscheck else 0,
                ordered_source_checks=digest(wire([x[:-1] for x in results])),
                ordered_core_checks=digest(wire(results)) if crosscheck else None,
                drivers={n: digest((HERE / n).read_bytes()) for n in
                         ("defuse.hia.inc", "defuse.sh", "defuse.py", "defuse_corpus.py",
                          "bindings_corpus.py", "bridge.py", "rename.py", "rename_corpus.py",
                          "rename_direct_corpus.py")}, outputs_executed=False)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("root", "editor", "listing", "defuse"):
        cli.add_argument(key, type=Path)
    cli.add_argument("--inputs", type=Path)
    cli.add_argument("--references", type=Path, default=HERE.parent / "hia_agent_audit")
    cli.add_argument("--jobs", type=int, choices=range(1, 5), default=2)
    cli.add_argument("--crosscheck", action="store_true")
    args = cli.parse_args()
    out = run(args.root.resolve(strict=True), (args.inputs or args.root).resolve(strict=True),
              args.references.resolve(strict=True), args.editor.resolve(strict=True),
              args.listing.resolve(strict=True), args.defuse.resolve(strict=True),
              args.jobs, args.crosscheck)
    print(json.dumps(out, sort_keys=True, indent=2))
