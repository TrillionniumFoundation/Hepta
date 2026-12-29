# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Use FRAMES second/wide only for canonical Core packets exceeding the ordinary 1 MiB limit."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from hoist import IMAGE, checked
from moves import IMAGE as INDEXER, Index
from payload_compare import COMPILER, METER, inspect, profile
from rename import LIMIT, digest, pinned, require, wire
from rename_corpus import BASE, INDEX, inventory

WIDE = "9ca84379afa785579095ae5f95e83617579596bce66b214d74fb8e8bdee2144b"


def compile_bytes(path, packet):
    p = subprocess.run([path], input=packet, capture_output=True, timeout=240, env={"PATH": ""})
    require(p.returncode in (0, 2, 3) and not p.stderr and bool(p.stdout) == (p.returncode == 0),
            "compiler protocol")
    return p.returncode, p.stdout


def measure(compiler, wide, meter, raw, program):
    from hepta.hia_agent_assembly import assemble_program, declared_assembly_header, render_assembly
    profile(program)
    v1 = render_assembly(program).encode()
    inputs = {"hia-asm.v1": v1, "hia-asm.v2": v1.replace(b"hia-asm.v1 ", b"hia-asm.v2 ", 1)}
    inputs[declared_assembly_header(raw)] = raw
    images = []
    for key, data in inputs.items():
        require(0 < len(data) <= LIMIT and declared_assembly_header(data) == key and
                assemble_program(data).canonical_bytes == program.canonical_bytes, "assembly input")
        status, image = compile_bytes(compiler, data)
        require(status == 0, "ordinary assembly refusal")
        images.append(image)
    ordinary = images[0]
    require(ordinary == images[1], "ordinary assemblies disagree")
    body = program.canonical_bytes
    large = len(body) > LIMIT
    selected = wide if large else compiler
    status, other = compile_bytes(selected, body)
    known = inspect(meter, ordinary)
    data = dict(backend="wide" if large else "compiler", core_bytes=len(body),
                core_sha256=program.sha256, status=status, equal=other == ordinary,
                format=known["format"], ordinary_product_bytes=len(ordinary),
                ordinary_product_sha256=digest(ordinary))
    if status == 0:
        data.update(core_product_bytes=len(other), core_product_sha256=digest(other))
        if ordinary != other:
            start = 0
            bound = min(len(ordinary), len(other))
            while start < bound and ordinary[start] == other[start]:
                start += 1
            end = 0
            while end < bound-start and ordinary[-1-end] == other[-1-end]:
                end += 1
            data.update(common_prefix_bytes=start, common_suffix_bytes=end)
    return data


def run_file(job):
    root, inputs, compiler, wide, meter, mover, indexer, row = job
    sys.path.insert(0, str(root))
    from hepta.hia_agent_assembly import assemble_program, assemble_program_with_map
    path, pin, surface, status, route, products = row
    raw = pinned(inputs/path, pin)
    admitted = assemble_program(raw)
    if len(admitted.canonical_bytes) <= LIMIT or admitted.as_dict().get("exports"):
        return None
    require(route == "plain" and status == 0, "plain route")
    original = measure(compiler, wide, meter, raw, admitted)
    require(products == [["", original["ordinary_product_sha256"]]], "original product")
    program, locations = assemble_program_with_map(raw)
    index = Index(raw, program, locations)
    index.verify(indexer)
    detail = dict(source=path, original=original)
    if index.eligible:
        selected = max(index.eligible, key=lambda r: (r["count"], r["opcode"] != "const"))
        candidate, preview = checked(mover, raw, program, locations, selected["function"],
                                     selected["name"], selected["earliest"])
        detail.update(preview=preview["source_sha256"],
                      candidate=measure(compiler, wide, meter, candidate, assemble_program(candidate)))
    return detail


def run(root, inputs, refs, compiler, wide, meter, mover, indexer, jobs, receipt):
    sys.path.insert(0, str(root))
    from hepta.hia_agent_assembly import assemble_program
    tools = [(compiler, COMPILER), (wide, WIDE), (meter, METER), (mover, IMAGE), (indexer, INDEXER)]
    for path, pin in tools:
        pinned(path, pin)
    short = pinned(HERE/"payload-example.hia.inc",
                   "417e8718c86b8a3a858e7a0564f676436bafa52c1a24e01917e8da26c57bf730")
    control = measure(compiler, wide, meter, short, assemble_program(short))
    require(control["backend"] == "compiler" and control["equal"], "ordinary command")
    records = [r for r in inventory(refs) if r[4] == "plain"]
    if receipt is not None:
        previous = json.loads(receipt.read_bytes())
        require(previous["schema"] == "hepta.experimental.hia.payload-overflow.v1" and
                previous["pinned_matrix"] == INDEX and previous["checked_plain"] == len(records),
                "prior inventory")
        subset = {r["source"] for r in previous["records"]}
        records = [r for r in records if r[0] in subset]
        require(len(records) == len(subset) == previous["oversized_core_packets"], "prior coverage")
    tasks = [(root, inputs, compiler, wide, meter, mover, indexer, row) for row in records]
    result = []
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        for row in pool.map(run_file, tasks):
            if row:
                result.append(row)
                print(len(result), row["source"], row["original"]["status"],
                      row["original"]["equal"], file=sys.stderr, flush=True)
    for path, pin in tools:
        pinned(path, pin)
    if receipt is not None:
        require({r["source"] for r in result} == subset, "oversized modules")
    variants = [r[key] for r in result for key in ("original", "candidate") if key in r]
    require(variants and all(r["backend"] == "wide" for r in variants), "large packet selection")
    return dict(schema="hepta.experimental.hia.payload-wide.v1", revision=BASE, pinned_matrix=INDEX,
                compiler=COMPILER, wide=WIDE, meter=METER, mover=IMAGE, indexer=INDEXER,
                ordinary_threshold=LIMIT, ordinary_control=control, records=result,
                oversized_sources=len(result), oversized_orders=len(variants), wide_calls=len(variants),
                ordinary_calls=2*len(variants)+3, exact_matches=sum(r["equal"] for r in variants),
                statuses=Counter(str(r["status"]) for r in variants),
                formats=Counter(r["format"] for r in variants),
                max_core_packet=max(r["core_bytes"] for r in variants),
                drivers={n: digest((HERE/n).read_bytes()) for n in
                         ("payload_wide.py", "payload-example.hia.inc", "payload_compare.py", "order_compare.py",
                          "hoist.py", "moves.py", "rename.py", "rename_corpus.py", "bridge.py")},
                ordered_checks=digest(wire(result)), inputs_executed=False, products_loaded=False,
                speedup_claimed=False)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("root", "compiler", "wide", "meter", "mover", "indexer"):
        cli.add_argument(key, type=Path)
    cli.add_argument("--inputs", type=Path)
    cli.add_argument("--references", type=Path, default=HERE.parent / "hia_agent_audit")
    cli.add_argument("--jobs", type=int, choices=range(1, 5), default=2)
    cli.add_argument("--overflow-receipt", type=Path,
                     help="optional preselected inventory from payload_overflow.py")
    arg = cli.parse_args()
    locations = (arg.root, arg.inputs or arg.root, arg.references, arg.compiler, arg.wide, arg.meter,
                 arg.mover, arg.indexer)
    result = run(*(p.resolve(strict=True) for p in locations), arg.jobs, arg.overflow_receipt)
    print(json.dumps(result, indent=2, sort_keys=True))
