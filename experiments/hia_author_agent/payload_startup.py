# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Check canonical Core on the ordinary compiler and locate every differing FRAMES startup field."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from hoist import IMAGE, checked
from moves import IMAGE as INDEXER, Index
from payload_compare import COMPILER, METER, inspect
from payload_wide import WIDE, compile_bytes
from rename import LIMIT, digest, pinned, require, wire
from rename_corpus import BASE, INDEX, inventory

PREVIOUS = "fa62bdbf4600c13f1c1f4fbb5b9a609c2818fda40264e67e42150335d88268e8"
# File offsets of the 32-bit little-endian immediates emitted by modulem0_f107.
# Match the instruction prefixes and values before attributing a difference.
FIELDS = (
    ("mapping_length", 242, "be", 3*LIMIT, 32*LIMIT),
    ("read_limit_plus_one", 301, "ba", LIMIT+1, 8*LIMIT+1),
    ("input_limit", 341, "4981fd", LIMIT, 8*LIMIT),
    ("output_offset", 366, "498d9424", LIMIT, 8*LIMIT),
    ("output_capacity", 371, "b9", LIMIT, 8*LIMIT),
    ("work_offset", 379, "4d8d8424", 2*LIMIT, 16*LIMIT),
    ("work_capacity", 385, "41b9", LIMIT, 16*LIMIT),
    ("write_limit", 413, "3d", LIMIT, 8*LIMIT),
    ("write_offset", 430, "4d8dbc24", LIMIT, 8*LIMIT),
)


def startup(data, *, wide):
    require(data[:4] == b"\x7fELF" and len(data) > 434, "expected executable")
    for name, offset, op, small, large in FIELDS:
        opcode = bytes.fromhex(op)
        require(data[offset-len(opcode):offset] == opcode and
                struct.unpack_from("<I", data, offset)[0] == (large if wide else small), name)


def changes(first, second):
    startup(first, wide=False)
    startup(second, wide=True)
    require(len(first) == len(second), "different lengths")
    changed = [i for i, (x, y) in enumerate(zip(first, second)) if x != y]
    expected = [at+i for _, at, _, a, b in FIELDS for i in range(4) if (a >> (8*i)) % 256 != (b >> (8*i)) % 256]
    require(changed == expected, "difference outside startup immediates")
    return changed


def controls(compiler, wide):
    from hepta.hia_agent_assembly import assemble_program, render_assembly
    base = pinned(HERE/"payload-example.hia.inc", "417e8718c86b8a3a858e7a0564f676436bafa52c1a24e01917e8da26c57bf730")
    results = []
    for count in (192, 193):
        plain = base + b"".join(f"fn pad{i}(x:u32) -> (u32) effects() entry(id)\nblock id(*)\n  ret(x)\nend\n".encode()
                                for i in range(1, count))
        program = assemble_program(plain)
        require(len(program.as_dict()["functions"]) == count, "control shape")
        core = program.canonical_bytes
        v1 = render_assembly(program).encode()
        require(max(map(len, (plain, core, v1))) < LIMIT and assemble_program(v1).canonical_bytes == core,
                "control packet")
        images = []
        statuses = {}
        for label, path in (("ordinary", compiler), ("wide", wide)):
            a, b, c = [compile_bytes(path, data) for data in (v1, plain, core)]
            require(a == b and a[0] == 0, "assembly control")
            require(c == a if count == 192 else c == (2, b""), "canonical control")
            statuses[label] = [a[0], b[0], c[0]]
            images.append(a[1])
        if count == 192:
            require(images[0] == images[1], "192 functions")
            startup(images[0], wide=False)
            offsets = []
        else:
            offsets = changes(*images)
        results.append(dict(functions=count, v2_sha256=digest(plain), v1_sha256=digest(v1),
                            core_bytes=len(core), core_sha256=program.sha256, statuses_v1_v2_core=statuses,
                            ordinary_assembly_product=digest(images[0]), wide_assembly_product=digest(images[1]),
                            different_file_offsets=offsets))
    return results


def verify(job):
    root, inputs, compiler, wide, meter, mover, indexer, pin, previous = job
    sys.path.insert(0, str(root))
    from hepta.hia_agent_assembly import assemble_program, assemble_program_with_map
    path = previous["source"]
    raw = pinned(inputs/path, pin)
    program, locations = assemble_program_with_map(raw)
    index = Index(raw, program, locations)
    index.verify(indexer)
    choice = max(index.eligible, key=lambda r: (r["count"], r["opcode"] != "const"))
    candidate, record = checked(mover, raw, program, locations, choice["function"],
                                choice["name"], choice["earliest"])
    require(digest(candidate) == previous["preview"] == record["source_sha256"], "same move")
    result = dict(source=path)
    for key, module in (("original", program), ("candidate", assemble_program(candidate))):
        old = previous[key]
        body = module.canonical_bytes
        require(LIMIT < len(body) == old["core_bytes"] <= 8*LIMIT and module.sha256 == old["core_sha256"],
                "canonical input")
        status, ordinary = compile_bytes(compiler, body)
        require(status == 0 and digest(ordinary) == old["ordinary_product_sha256"] and
                len(ordinary) == old["ordinary_product_bytes"], "ordinary canonical output " + path)
        status, other = compile_bytes(wide, body)
        require(status == 0 and digest(other) == old["core_product_sha256"] and
                len(other) == old["core_product_bytes"], "wide canonical output " + path)
        kinds = [inspect(meter, data)["format"] for data in (ordinary, other)]
        require(kinds[0] == kinds[1] == old["format"] and old["equal"] == (ordinary == other), "format")
        if old["format"] == "unframed":
            require(ordinary == other, "unframed mismatch")
            offsets = []
        else:
            offsets = changes(ordinary, other)
            require(old["common_prefix_bytes"] == offsets[0] and
                    old["common_suffix_bytes"] == len(ordinary)-1-offsets[-1], "difference bounds")
        result[key] = dict(core_bytes=len(body), core_sha256=module.sha256, ordinary_sha256=digest(ordinary),
                           wide_sha256=digest(other), format=kinds[0], product_bytes=len(ordinary),
                           different_bytes=len(offsets), ordinary_matches_both_assembly_products=True)
    return result


def run(root, inputs, refs, compiler, wide, meter, mover, indexer, jobs, receipt):
    sys.path.insert(0, str(root))
    tools = [(compiler, COMPILER), (wide, WIDE), (meter, METER), (mover, IMAGE), (indexer, INDEXER)]
    for path, pin in tools:
        pinned(path, pin)
    # Both compiler executables themselves start with the large buffers.
    for path in (compiler, wide):
        startup(path.read_bytes(), wide=True)
    prior = json.loads(pinned(receipt, PREVIOUS))
    require(prior["compiler"] == COMPILER and prior["wide"] == WIDE and prior["pinned_matrix"] == INDEX and
            prior["ordered_checks"] == digest(wire(prior["records"])), "prior experiment")
    sources = {r[0]: r[1] for r in inventory(refs) if r[4] == "plain"}
    tasks = [(root, inputs, compiler, wide, meter, mover, indexer, sources[row["source"]], row)
             for row in prior["records"]]
    check = controls(compiler, wide)
    results = []
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        for row in pool.map(verify, tasks):
            results.append(row)
            print(len(results), row["source"], row["original"]["different_bytes"], file=sys.stderr, flush=True)
    for path, pin in tools:
        pinned(path, pin)
    entries = [r[k] for r in results for k in ("original", "candidate")]
    require(len(results) == len({r["source"] for r in results}) == 17 and len(entries) == 34, "coverage")
    return dict(schema="hepta.experimental.hia.payload-startup.v1", revision=BASE, pinned_matrix=INDEX,
                compiler=COMPILER, wide=WIDE, meter=METER, mover=IMAGE, indexer=INDEXER,
                prior_receipt_sha256=PREVIOUS, records=results, orders=len(entries),
                ordinary_canonical_matches=len(entries), largest_core=max(r["core_bytes"] for r in entries),
                startup_layouts=[dict(field=n, offset=i, opcode=op, ordinary=a, wide=b) for n,i,op,a,b in FIELDS],
                controls=check, compiler_startups_use_wide_layout=True, boundary_compilations=12,
                corpus_compilations=2*len(entries), formats=Counter(r["format"] for r in entries),
                differences=Counter(str(r["different_bytes"]) for r in entries),
                drivers={n: digest((HERE/n).read_bytes()) for n in
                         ("payload_startup.py", "payload_wide.py", "payload-example.hia.inc", "payload_compare.py",
                          "order_compare.py", "hoist.py", "moves.py", "rename.py", "rename_corpus.py", "bridge.py")},
                ordered_checks=digest(wire(results)), inputs_executed=False, products_loaded=False,
                speedup_claimed=False)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("root", "compiler", "wide", "meter", "mover", "indexer"):
        cli.add_argument(key, type=Path)
    cli.add_argument("--inputs", type=Path)
    cli.add_argument("--references", type=Path, default=HERE.parent / "hia_agent_audit")
    cli.add_argument("--jobs", type=int, choices=range(1, 5), default=2)
    cli.add_argument("--receipt", type=Path, default=HERE/"payload-wide-586d7e1.json")
    arg = cli.parse_args()
    locations = (arg.root, arg.inputs or arg.root, arg.references, arg.compiler, arg.wide, arg.meter,
                 arg.mover, arg.indexer)
    result = run(*(p.resolve(strict=True) for p in locations), arg.jobs, arg.receipt)
    print(json.dumps(result, indent=2, sort_keys=True))
