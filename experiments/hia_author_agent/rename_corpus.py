# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""One simultaneous SSA rename per eligible text, then replay the pinned native requests."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rename as r
from rename import require, digest

BASE = "586d7e1678220e7e73c0de4fb0be21a01cb29757"
INDEX = "eafb7c04f588e06059d88e740a43e2d03cd78d3c54ea976b040fbd0dec62eb0b"
PROBE = [
    "examples/hia_bootstrap/assembly_v2_frontend.hepta",
    "examples/hia_bootstrap/bytesum.hepta",
    "examples/hia_bootstrap/mcp_service_setup.hepta",
    "examples/hia_bootstrap/selfhost.hepta",
    "examples/hia_selfhost_capacity/live/inline.hepta",
    "examples/hia_ndu_root_coin/root_coin.hepta",
    "examples/hia_profile_author/slot.hepta",
    "benchmarks/hia_source_scan/scan.hepta",
    "experiments/hia_portable_word/word_frames.hepta",
    "experiments/hia_portable_word/word_quotient.hepta"
]


def inventory(references):
    rows = json.loads((references / "matrix-47b4604.json").read_bytes())["records"]
    for key in ("a3b05d1", "7f2349d", "e26c470", "586d7e1"):
        rows.extend(json.loads((references / ("additional-" + key + ".json")).read_bytes()))
    rows.sort()
    require(len(rows) == len({x[0] for x in rows}) == 611 and
            digest(json.dumps(rows, separators=(",", ":")).encode()) == INDEX, "reference index")
    texts = [x for x in rows if x[2] != "json"]
    require(Counter(x[2] for x in texts) == {"hia-asm.v1": 483, "hia-asm.v2": 72},
            "surface inventory")
    return texts


def choose(raw):
    from hepta.hia_agent_assembly import assemble_program
    program = assemble_program(raw)
    # Prefer the function with most definitions. Rotate names within
    # same-length groups to avoid changing line or identifier budgets.
    functions = program.as_dict()["functions"]
    fn = max(functions, key=lambda item: len(r.bindings(item)))
    names = [row["name"] for row in r.bindings(fn)]
    groups = defaultdict(list)
    for name in names[:256]:
        groups[len(name)].append(name)
    mapping = {}
    for group in groups.values():
        if len(group) > 1:
            mapping.update(zip(group, group[1:] + group[:1]))
    if not mapping and names:
        for i in range(len(names) + 1):
            new = "renamed" + str(i)
            if new not in names:
                mapping[names[0]] = new
                break
    return fn["name"], mapping, program.sha256


def native(compiler, payload):
    result = subprocess.run([compiler], input=payload, env={"PATH": ""}, capture_output=True, timeout=180)
    require(not result.stderr and result.returncode in (0, 2, 3) and
            bool(result.stdout) == (result.returncode == 0), "native command protocol")
    return result.returncode, digest(result.stdout)


def verify(job):
    root, inputs, editor, compiler, row = job
    sys.path.insert(0, str(root))
    name, original, kind, status, route, products = row
    raw = r.pinned(inputs / name, original)
    fn, mapping, old_core = choose(raw)
    if mapping:
        request = r.request("rename", source=raw.decode(), source_sha256=original,
                            function=fn, mapping=mapping)
        changed = r.dispatch(editor, request)
        src = changed["source"].encode()
        new_core = changed["core_sha256"]
        require(old_core == changed["original_core_sha256"] and old_core != new_core and
                raw != src and changed["alpha_checked"], "rename identity " + name)
        edits = len(changed["edits"])
    else:
        src, new_core, edits = raw, old_core, 0
    if status:
        require(native(compiler, src) == (status, digest(b"")), "raw refusal drift " + name)
    for product in products:
        prefix, expected, *suffix = product
        require(len(suffix) == int(route == "adapter"), "wrapper " + name)
        payload = prefix.encode() + src + "".join(suffix).encode()
        result = native(compiler, payload)
        require(result == (0, expected), f"output drift {name} {route} {result}")
    return [name, kind, route, len(raw), digest(src), old_core, new_core, fn, len(mapping),
            edits, len(products), int(bool(status))]


def run(root, inputs, references, compiler, jobs, probe):
    rows = inventory(references)
    if probe:
        rows = [x for x in rows if x[0] in PROBE]
        require(len(rows) == len(PROBE), "probe inventory")
    with TemporaryDirectory() as folder:
        editor = Path(folder) / "rename"
        r.build(root, compiler, editor)
        with ProcessPoolExecutor(max_workers=jobs) as pool:
            descriptions = []
            for i, row in enumerate(pool.map(verify, [(root, inputs, editor, compiler, x) for x in rows]), 1):
                descriptions.append(row)
                if i % 25 == 0:
                    print(i, file=sys.stderr, flush=True)
        require(digest(compiler.read_bytes()) == r.COMPILER and digest(editor.read_bytes()) == r.EDITOR,
                "tool identity after run")
    require([x[0] for x in descriptions] == [x[0] for x in rows], "coverage")
    if not probe:
        require(len(rows) == 555 and sum(x[3] for x in descriptions) == 66478109
                and sum(x[10] for x in descriptions) == 564, "corpus total")
    return dict(schema="hepta.experimental.hia.rename-corpus.v1", revision=BASE,
                probe=probe, pinned_matrix=INDEX, compiler=r.COMPILER, editor=r.EDITOR,
                drivers={name: digest((HERE / name).read_bytes())
                         for name in ("rename.py", "bridge.py", "rename_corpus.py")},
                sources=Counter(x[1] for x in descriptions),
                bytes=sum(x[3] for x in descriptions), routes=Counter(x[2] for x in descriptions),
                changed_files=sum(bool(x[8]) for x in descriptions),
                without_bindings=[x[0] for x in descriptions if not x[8]],
                bindings=sum(x[8] for x in descriptions), edits=sum(x[9] for x in descriptions),
                matched_outputs=sum(x[10] for x in descriptions),
                matched_edited_outputs=sum(x[10] for x in descriptions if x[8]),
                retained_raw_refusals=sum(x[11] for x in descriptions),
                ordered_records=digest(r.wire(descriptions)), outputs_executed=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="checkout with hepta package")
    parser.add_argument("compiler", type=Path, help="FRAMES second/compiler")
    parser.add_argument("--inputs", type=Path, help="586d7e1 source tree, defaults to root")
    parser.add_argument("--references", type=Path, default=HERE.parent / "hia_agent_audit")
    parser.add_argument("--jobs", type=int, choices=range(1, 5), default=2)
    parser.add_argument("--probe", action="store_true")
    args = parser.parse_args()
    result = run(args.root.resolve(strict=True), (args.inputs or args.root).resolve(strict=True),
                 args.references.resolve(strict=True), args.compiler.resolve(strict=True),
                 args.jobs, args.probe)
    print(json.dumps(result, sort_keys=True, indent=2))
