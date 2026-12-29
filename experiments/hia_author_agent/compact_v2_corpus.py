# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Check 555 source migrations and retain the prior surface on any unsupported product route."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import resource
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from compact_v2 import IMAGE, preview
from rename import COMPILER, digest, pinned, require, wire
from rename_corpus import BASE, INDEX, inventory, native


def evaluate(task):
    root, inputs, tool, compiler, record = task
    sys.path.insert(0, str(root))
    path, pin, surface, status, route, products = record
    raw = pinned(inputs / path, pin)
    try:
        result = preview(tool, raw, pin)
    except Exception as exc:
        raise ValueError(path + " " + str(exc)) from exc
    candidate = result["source"].encode()
    require(result["original_surface"] == surface, path)
    calls = Counter()

    def compile_packet(packet):
        code, sha = native(compiler, packet)
        calls["compiler_calls"] += 1
        calls["compiler_input_bytes"] += len(packet)
        return code, sha

    if status:
        require(compile_packet(candidate) == (status, digest(b"")), "raw refusal " + path)
        calls["raw_refusals"] += 1
    blocked = []
    for prefix, expected, *suffix in products:
        head, tail = prefix.encode(), "".join(suffix).encode()
        code, sha = compile_packet(head + candidate + tail)
        if code == 0:
            require(sha == expected, "different machine product " + path)
            calls["matched_v2"] += 1
        else:
            require(route == "HBR1" and code == 2, "unexpected v2 refusal " + path)
            blocked.append(dict(prefix=prefix, status=code, original_product_sha256=expected))
            calls["declined_v2"] += 1
    if blocked:
        for prefix, expected, *suffix in products:
            require(compile_packet(prefix.encode() + raw + "".join(suffix).encode()) == (0, expected),
                    "retained source " + path)
            calls["matched_retained"] += 1
    return dict(path=path, surface=surface, route=route, original_bytes=len(raw), bytes=len(candidate),
                changed=raw != candidate, counts=result["counts"], operations=calls,
                blocked=blocked, check=digest(wire(result)))


def run(root, inputs, references, tool, compiler, jobs):
    records = inventory(references)
    pinned(tool, IMAGE)
    pinned(compiler, COMPILER)
    rows = []
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        tasks = [(root, inputs, tool, compiler, row) for row in records]
        for row in pool.map(evaluate, tasks):
            rows.append(row)
            if len(rows) % 25 == 0:
                print(len(rows), row["path"], row["original_bytes"]-row["bytes"], file=sys.stderr, flush=True)
    pinned(tool, IMAGE)
    pinned(compiler, COMPILER)
    require([r["path"] for r in rows] == [r[0] for r in records], "source coverage")
    counts = sum((r["counts"] for r in rows), Counter())
    cost = sum((r["operations"] for r in rows), Counter())
    require(cost["raw_refusals"] == 20 and cost["matched_v2"] + cost["declined_v2"] == 564 and
            cost["matched_retained"] == cost["declined_v2"], "product coverage")
    size = sum(r["original_bytes"] for r in rows)
    compact = sum(r["bytes"] for r in rows)
    eligible = [r for r in rows if not r["blocked"]]
    selected = [r for r in eligible if r["changed"]]
    saved = sum(r["original_bytes"]-r["bytes"] for r in selected)
    return dict(schema="hepta.experimental.hia.compact-v2-corpus.v1", revision=BASE, pinned_matrix=INDEX,
                compiler=COMPILER, operator=IMAGE, sources=len(rows), original_bytes=size,
                changed=Counter(r["surface"] for r in rows if r["changed"]), compact_bytes=compact,
                saved_source_bytes=size-compact, edits=counts, edits_total=sum(counts.values()),
                identical_core=len(rows), exact_inverse=len(rows), idempotent=len(rows),
                native_calls=2*len(rows), product_checks=cost, selected_changes=len(selected),
                selected_saved_bytes=saved, selected_edits=sum((r["counts"] for r in selected), Counter()),
                selected_products=cost["matched_v2"] + cost["matched_retained"],
                blocked={r["path"]:r["blocked"] for r in rows if r["blocked"]},
                ordered_checks=digest(wire(rows)),
                drivers={n:digest((HERE/n).read_bytes()) for n in
                         ("compact_v2.py", "compact_v2.hia.inc", "compact_v2.sh", "compact_v2_corpus.py",
                          "commute.hepta", "recent.hia.inc", "rename.py", "rename_corpus.py", "bridge.py")},
                inputs_executed=False, products_loaded=False, writes_sources=False, products_written=False,
                speedup_claimed=False, backend_equivalence_proved=False)


if __name__ == "__main__":
    start = time.perf_counter()
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "tool", "compiler"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--inputs", type=Path)
    parser.add_argument("--references", type=Path, default=HERE.parent / "hia_agent_audit")
    parser.add_argument("--jobs", type=int, choices=range(1, 5), default=2)
    arg = parser.parse_args()
    paths = arg.root, arg.inputs or arg.root, arg.references, arg.tool, arg.compiler
    output = run(*(p.resolve(strict=True) for p in paths), arg.jobs)
    print(json.dumps(output, indent=2, sort_keys=True), flush=True)
    used = [resource.getrusage(key) for key in (resource.RUSAGE_SELF, resource.RUSAGE_CHILDREN)]
    print(json.dumps(dict(jobs=arg.jobs, wall_seconds=time.perf_counter()-start,
                          user_seconds=sum(r.ru_utime for r in used),
                          system_seconds=sum(r.ru_stime for r in used))), file=sys.stderr)
