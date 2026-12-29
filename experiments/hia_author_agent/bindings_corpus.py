# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Read names with HIA, select a result where possible, rename, list again and check."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rename as r
from rename import require, digest
from rename_corpus import BASE, INDEX, inventory, native
from rename_direct_corpus import EDITOR, rename

BINDINGS = "bac671ad76d8ecab20e63e226d611490cef0757d2f9833a9e2e3a4f4f485f78c"
SOURCE = "45c9b655a83d2574915b0501bc1068335b846aba31b7b831f3a5d90f63696835"
HEADER = b"kind\tfunction\tname\ttype\n"


def table(rows):
    return HEADER + b"".join(("\t".join(row) + "\n").encode("ascii") for row in rows)


def hosted(raw):
    """Construct the expected order using admitted Core and entry provenance."""
    from hepta.hia_agent_assembly import assemble_program_with_map
    program, locations = assemble_program_with_map(raw)
    nodes = locations["nodes"]
    expanded = {(n["function"], n["block"]) for n in nodes if n["kind"] == "expanded_value_definition"}
    rows = []
    for fn in program.as_dict()["functions"]:
        def add(kind, values):
            rows.extend((kind, fn["name"], v["name"], v["type"]) for v in values)
        add("param", fn["params"])
        for block in fn["blocks"]:
            if (fn["name"], block["id"]) not in expanded:
                add("block", block["params"])
            for op in block["ops"]:
                add("result", op["out"])
    require(len(rows) == sum(n["kind"] == "value_definition" for n in nodes), "position inventory")
    return table(rows)


def consume(job):
    root, inputs, compiler, editor, listing, reference, row = job
    path, pin, kind, status, route, products = row
    raw = r.pinned(inputs / path, pin)
    before = r.invoke(listing, raw)
    rows = [tuple(line.split("\t")) for line in before.decode("ascii").splitlines()[1:]]
    require(table(rows) == before and all(len(x) == 4 and x[0] in ("param", "block", "result")
                                        for x in rows), "TSV format " + path)
    role, fn, old, typ = next(item for key in ("result", "block", "param")
                             for item in rows if item[0] == key)
    new = "renamedOutput"
    require(not any(y == fn and z == new for _, y, z, _ in rows), "choice collision " + path)
    candidate = rename(editor, raw, fn, old, new)
    require(candidate != raw and rename(editor, candidate, fn, new, old) == raw, "inverse " + path)
    expected = [(k, f, new if f == fn and name == old else name, t) for k, f, name, t in rows]
    after = r.invoke(listing, candidate)
    require(table(expected) == after, "binding inventory " + path)
    checks = None
    if reference:
        sys.path.insert(0, str(root))
        require(hosted(raw) == before, "hosted declaration list " + path)
        result = r.dispatch(reference, r.request(
            "rename", source=raw.decode(), function=fn, mapping={old: new}, source_sha256=pin))
        require(result["alpha_checked"] and result["source"].encode() == candidate,
                "hosted alpha check " + path)
        checks = [len(result["edits"]), result["original_core_sha256"], result["core_sha256"]]
        if status:
            require(native(compiler, candidate) == (status, digest(b"")), "raw refusal " + path)
        for product in products:
            prefix, expected_product, *suffix = product
            require(len(suffix) == int(route == "adapter"), "wrapper " + path)
            payload = prefix.encode() + candidate + "".join(suffix).encode()
            require(native(compiler, payload) == (0, expected_product), "product digest " + path)
    return [path, kind, len(rows), len({(x[1],x[2]) for x in rows}), len(before),
            digest(before), digest(after), digest(candidate), role, fn, old, typ,
            Counter(x[0] for x in rows), len(products), int(bool(status)), checks]


def run(root, inputs, references, compiler, editor, listing, jobs, crosscheck):
    records = inventory(references)
    r.pinned(editor, EDITOR)
    r.pinned(listing, BINDINGS)
    src = r.pinned(listing.parent / "bindings.hepta", SOURCE)
    require(r.invoke(listing, src) == (listing.parent / "before.tsv").read_bytes(), "self listing")
    with TemporaryDirectory() as folder:
        reference = None
        if crosscheck:
            reference = Path(folder) / "packet"
            r.build(root, compiler, reference)
            require(hosted(src) == (listing.parent / "before.tsv").read_bytes(), "self host view")
        tasks = [(root, inputs, compiler, editor, listing, reference, row) for row in records]
        results = []
        with ProcessPoolExecutor(max_workers=jobs) as workers:
            for i, item in enumerate(workers.map(consume, tasks), 1):
                results.append(item)
                if i % 25 == 0:
                    print(i, file=sys.stderr, flush=True)
    require(len(results) == 555 and [x[0] for x in results] == [x[0] for x in records], "coverage")
    r.pinned(editor, EDITOR)
    r.pinned(listing, BINDINGS)
    if crosscheck:
        r.pinned(compiler, r.COMPILER)
    return dict(schema="hepta.experimental.hia.binding-corpus.v1", revision=BASE,
                compiler=r.COMPILER if crosscheck else None, editor=EDITOR, listing=BINDINGS,
                source=SOURCE, pinned_matrix=INDEX, sources=Counter(x[1] for x in results),
                visible_declarations=sum(x[2] for x in results), unique_bindings=sum(x[3] for x in results),
                declarations=sum((x[12] for x in results), Counter()),
                tsv_bytes=sum(x[4] for x in results), largest_table=max(x[4] for x in results),
                renamed_by_kind=Counter(x[8] for x in results),
                changed=len(results), exact_inverse=len(results),
                drivers={name: digest((HERE / name).read_bytes()) for name in (
                    "bindings.hia.inc", "bindings.sh", "bindings_corpus.py", "bridge.py",
                    "rename.py", "rename_corpus.py", "rename_direct_corpus.py")},
                ordered_source_checks=digest(r.wire([x[:-1] for x in results])),
                ordered_core_checks=digest(r.wire(results)) if crosscheck else None,
                independently_admitted=len(results) if crosscheck else 0,
                matched_products=sum(x[13] for x in results) if crosscheck else 0,
                retained_raw_refusals=sum(x[14] for x in results) if crosscheck else 0,
                source_spans=sum(x[-1][0] for x in results) if crosscheck else None,
                outputs_executed=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("compiler", type=Path)
    parser.add_argument("editor", type=Path)
    parser.add_argument("listing", type=Path)
    parser.add_argument("--inputs", type=Path)
    parser.add_argument("--references", type=Path, default=HERE.parent / "hia_agent_audit")
    parser.add_argument("--jobs", type=int, choices=range(1, 5), default=2)
    parser.add_argument("--crosscheck", action="store_true")
    args = parser.parse_args()
    data = run(args.root.resolve(strict=True), (args.inputs or args.root).resolve(strict=True),
               args.references.resolve(strict=True), args.compiler.resolve(strict=True),
               args.editor.resolve(strict=True), args.listing.resolve(strict=True),
               args.jobs, args.crosscheck)
    print(json.dumps(data, sort_keys=True, indent=2))
