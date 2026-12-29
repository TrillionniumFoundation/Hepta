# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Replay all 29 non-plain routes using exactly the frozen prefixes and optional adapters."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from hoist import IMAGE, checked, verify_core
from moves import IMAGE as INDEXER, Index
from order_compare import COMPILER, METRICS, inspect as scalar_metrics, representations
from payload_compare import METER, inspect as payload_metrics
from rename import LIMIT, digest, invoke, pinned, require, wire
from rename_corpus import BASE, INDEX, inventory, native

BORROWED = "0b4b96321273aecd636eab19409a981eec8a211108d60f2a9a63c2004ea68cd3"


def borrowed_metrics(tool, image):
    from hepta.hia_safe_core_elf import _ELF
    obj = _ELF(image, 1)
    section = obj.section(".text")
    syms = obj.symbols(".symtab")
    require(len(syms) == 3 and len(obj.sections) == 6 and section["type"] == 1 and section["flags"] == 6,
            "borrowed section inventory")
    entry = syms[2]
    require(entry["info"] == 18 and entry["shndx"] == section["index"] and
            entry["value"] == 0 and 0 < entry["size"] <= section["size"], "borrowed ABI symbol")
    text = invoke(tool, image)
    require(section["data"] == text, "borrowed text extraction")
    return digest(text), len(text)


def produce(compiler, prefix, inputs):
    images = []
    denied = {}
    for key, data in inputs.items():
        packet = prefix.encode() + data
        require(0 < len(packet) <= LIMIT, "route budget")
        proc = subprocess.run([compiler], input=packet, capture_output=True, timeout=180, env={"PATH": ""})
        require(proc.returncode in (0, 2, 3) and not proc.stderr and
                (proc.returncode == 0) == bool(proc.stdout), "route result")
        if proc.returncode:
            denied[key] = proc.returncode
        else:
            images.append(proc.stdout)
    require(images and all(image == images[0] for image in images), "route disagreement")
    return images[0], denied


def run_file(job):
    root, inputs, compiler, meter, mover, indexer, flat, borrowed, record = job
    sys.path.insert(0, str(root))
    from hepta.hia_agent_assembly import assemble_program, assemble_program_with_map
    path, pin, surface, status, route, products = record
    raw = pinned(inputs/path, pin)
    program, locations = assemble_program_with_map(raw)
    table = Index(raw, program, locations)
    info = table.verify(indexer)
    options = [raw]
    preview = None
    if table.eligible:
        moving = max(table.eligible, key=lambda r: (r["count"], r["opcode"] != "const"))
        changed, preview = checked(mover, raw, program, locations, moving["function"],
                                   moving["name"], moving["earliest"])
        options.append(changed)
    for text in options:
        require(native(compiler, text) == (status, digest(b"")), "unwrapped result " + path)
    measurements = []
    for prefix, want, *suffix in products:
        tail = "".join(suffix).encode()
        require(len(suffix) == int(route == "adapter"), "adapter " + path)
        core = [assemble_program(body+tail) for body in options]
        if preview:
            verify_core(*core, preview["evidence"])
        outputs = []
        for i, body in enumerate(options):
            forms = representations(body+tail, core[i])
            image, denied = produce(compiler, prefix, forms)
            require(surface not in denied, "raw spelling refused " + path)
            if i == 0:
                require(digest(image) == want, "frozen product " + path)
            if route == "exports":
                exports = prefix.strip().removeprefix("exports(").removesuffix(")").split(",")
                report = scalar_metrics(meter, image, exports)
                section, size = report["text_sha256"], report["text_bytes"]
            elif route == "HBR1" and prefix == "F":
                report = payload_metrics(flat, image)
                section, size = report["payload_sha256"], report["payload_bytes"]
            else:
                section, size = borrowed_metrics(borrowed, image)
            outputs.append(dict(whole=digest(image), whole_bytes=len(image),
                                section=section, section_bytes=size, refused=denied))
        require(all(row["refused"] == outputs[0]["refused"] for row in outputs), "route drift")
        measurements.append([prefix, outputs])
    if route == "HBR1":
        pair = dict(measurements)
        require(set(pair) == {"F", "O"}, "paired route")
        for flat_image, obj in zip(pair["F"], pair["O"], strict=True):
            require(flat_image["whole"] == obj["section"] and flat_image["whole_bytes"] == obj["section_bytes"],
                    "flat and object code")
    return [path, route, info["index_sha256"], preview, measurements]


def run(root, inputs, refs, compiler, meter, mover, indexer, flat, borrowed, jobs):
    tools = [(compiler, COMPILER), (meter, METRICS), (mover, IMAGE), (indexer, INDEXER),
             (flat, METER), (borrowed, BORROWED)]
    for path, pin in tools:
        pinned(path, pin)
    records = [r for r in inventory(refs) if r[4] != "plain"]
    jobs_in = [(root, inputs, compiler, meter, mover, indexer, flat, borrowed, r) for r in records]
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        result = list(pool.map(run_file, jobs_in))
    for path, pin in tools:
        pinned(path, pin)
    require(len(result) == 20, "coverage")
    outputs = [(r[0], r[1], prefix, pair) for r in result for prefix, pair in r[-1]]
    require(len(outputs) == 29, "route count")
    changed = [pair for _, _, _, pair in outputs if len(pair) == 2]
    return dict(schema="hepta.experimental.hia.routed-orders.v1", revision=BASE, pinned_matrix=INDEX,
                compiler=COMPILER, meter=METRICS, mover=IMAGE, indexer=INDEXER, flat=METER, borrowed=BORROWED,
                sources=Counter(r[1] for r in result), original_products=Counter(r[1] for r in outputs),
                moved_sources=sum(bool(r[3]) for r in result), compared_products=len(changed),
                raw_refusals=len(result)+sum(bool(r[3]) for r in result),
                three_input_matches=sum(not p["refused"] for *_, pair in outputs for p in pair),
                alternate_input_refusals=[dict(path=path, prefix=prefix.strip(), status=pair[0]["refused"],
                                               orders=len(pair)) for path, route, prefix, pair in outputs
                                          if pair[0]["refused"]],
                matched_hbr_flat_object_pairs=sum(len(pair) for _, _, prefix, pair in outputs if prefix == "F"),
                text_changed=sum(a["section"] != b["section"] for a, b in changed),
                text_byte_deltas=Counter(str(b["section_bytes"]-a["section_bytes"]) for a, b in changed),
                drivers={name: digest((HERE/name).read_bytes()) for name in
                         ("routed_orders.py", "order_borrowed.hepta", "order_borrowed.sh",
                          "order_compare.py", "payload_compare.py", "hoist.py", "moves.py",
                          "rename.py", "rename_corpus.py", "bridge.py")},
                ordered_checks=digest(wire(result)), inputs_executed=False, products_loaded=False,
                speedup_claimed=False)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("root", "compiler", "meter", "mover", "indexer", "flat", "borrowed"):
        cli.add_argument(key, type=Path)
    cli.add_argument("--inputs", type=Path)
    cli.add_argument("--references", type=Path, default=HERE.parent / "hia_agent_audit")
    cli.add_argument("--jobs", type=int, choices=range(1, 5), default=2)
    arg = cli.parse_args()
    locations = (arg.root, arg.inputs or arg.root, arg.references, arg.compiler, arg.meter, arg.mover,
                 arg.indexer, arg.flat, arg.borrowed)
    result = run(*(p.resolve(strict=True) for p in locations), arg.jobs)
    print(json.dumps(result, indent=2, sort_keys=True))
