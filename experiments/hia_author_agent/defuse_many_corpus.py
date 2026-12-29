# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Exercise the readable cross-document query on every frozen assembly source."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import defuse as du
from qualify_value_index import EMPTY, MANY, native_table
from rename import digest, invoke, pinned, require, wire
from rename_corpus import BASE, INDEX, inventory
from rename_direct_corpus import select
from value_index_corpus import batches


def grouped(inputs, records):
    groups = defaultdict(list)
    for path, pin, surface, *_ in records:
        raw = pinned(inputs / path, pin)
        groups[select(raw)].append((path, pin, surface))
    for (fn, name), files in sorted(groups.items()):
        for batch in batches(inputs, files):
            yield fn, name, batch


def check(task):
    inputs, single, many, fn, name, batch = task
    modules = [EMPTY.encode()]
    table = bytearray(b"doc\t" + du.HEADER)
    hits = 0
    for i, (path, pin, _) in enumerate(batch, 1):
        raw = pinned(inputs / path, pin)
        modules.append(raw)
        observed = invoke(single, f"uses {fn} {name}\n".encode("ascii") + raw)
        require(observed.startswith(du.HEADER + b"def\tformal\t"), "first parameter " + path)
        for line in observed[len(du.HEADER):].splitlines(keepends=True):
            table.extend(str(i).encode("ascii") + b"\t" + line)
            hits += 1
    result = native_table(many, modules, fn, name)
    require(result == table, "mixed table " + batch[0][0])
    return [fn, name, [row[0] for row in batch], hits, digest(result)]


def run(inputs, refs, single, many, jobs):
    pinned(single, du.IMAGE)
    pinned(many, MANY)
    records = inventory(refs)
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        tasks = [(inputs, single, many, fn, name, batch) for fn, name, batch in grouped(inputs, records)]
        results = list(pool.map(check, tasks))
    pinned(single, du.IMAGE)
    pinned(many, MANY)
    paths = sorted(path for row in results for path in row[2])
    require(paths == [row[0] for row in records], "query coverage")
    return dict(schema="hepta.experimental.hia.defuse-many-corpus.v1", revision=BASE,
                pinned_matrix=INDEX, single=du.IMAGE, many=MANY, files=len(paths),
                sources=Counter(row[2] for row in records), batches=len(results),
                selections=len({(r[0], r[1]) for r in results}),
                largest_batch=max(len(r[2])+1 for r in results), occurrences=sum(r[3] for r in results),
                empty_controls=len(results), ordered_checks=digest(wire(results)),
                drivers={name: digest((HERE/name).read_bytes()) for name in
                         ("defuse_many.hia.inc", "defuse_many.sh", "qualify_value_index.py",
                          "value_index_corpus.py", "rename_direct_corpus.py", "defuse_many_corpus.py")},
                submitted_programs_executed=False)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("inputs", "single", "many"):
        cli.add_argument(key, type=Path)
    cli.add_argument("--references", type=Path, default=HERE.parent / "hia_agent_audit")
    cli.add_argument("--jobs", type=int, choices=range(1, 5), default=2)
    args = cli.parse_args()
    data = run(args.inputs.resolve(strict=True), args.references.resolve(strict=True),
               args.single.resolve(strict=True), args.many.resolve(strict=True), args.jobs)
    print(json.dumps(data, indent=2, sort_keys=True))
