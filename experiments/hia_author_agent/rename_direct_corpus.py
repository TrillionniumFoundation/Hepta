# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Check a standalone HIA rename command on each frozen assembly source."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rename as r
from rename_corpus import BASE, INDEX, inventory, native

EDITOR = "ac6aae7a675675f50bf8766425400d94b15635607b8193a57252f533e20035d6"


def select(raw):
    # Choose only a name. No source positions go to the direct tool.
    for fn in re.finditer(rb"(?m)^[ \t]*fn\s+([A-Za-z_0-9]+)\(([^)]*)\)", raw):
        first = re.search(rb"([_A-Za-z0-9]+)\s*:", fn[2])
        if first:
            return fn[1].decode("ascii"), first[1].decode("ascii")
    raise ValueError("fixture has no formal")


def rename(editor, source, function, old, new):
    request = f"rename {function} {old} {new}\n".encode("ascii") + source
    return r.invoke(editor, request)


def verify(job):
    root, inputs, compiler, editor, reference, row = job
    name, original, kind, status, route, products = row
    raw = r.pinned(inputs / name, original)
    fn, old = select(raw)
    new = "selectedArg"
    candidate = rename(editor, raw, fn, old, new)
    inverse = rename(editor, candidate, fn, new, old)
    r.require(raw != candidate and raw == inverse, "direct rename or inverse " + name)
    extra = None
    if reference:
        sys.path.insert(0, str(root))
        req = r.request("rename", source=raw.decode(), function=fn, mapping={old: new},
                        source_sha256=original)
        result = r.dispatch(reference, req)
        r.require(result["alpha_checked"] and candidate == result["source"].encode(),
                  "independent source map " + name)
        extra = [len(result["edits"]), result["original_core_sha256"], result["core_sha256"]]
    if status:
        r.require(native(compiler, candidate) == (status, r.digest(b"")), "raw refusal " + name)
    for product in products:
        prefix, expected, *suffix = product
        r.require(len(suffix) == int(route == "adapter"), "wrapper " + name)
        payload = prefix.encode() + candidate + "".join(suffix).encode()
        r.require(native(compiler, payload) == (0, expected), "native product " + name)
    return [name, kind, route, len(raw), len(candidate), fn, old, r.digest(candidate),
            len(products), int(bool(status)), extra]


def run(root, inputs, references, compiler, editor, jobs, crosscheck):
    rows = inventory(references)
    r.pinned(compiler, r.COMPILER)
    r.pinned(editor, EDITOR)
    with TemporaryDirectory() as temp:
        reference = None
        if crosscheck:
            reference = Path(temp) / "reference"
            r.build(root, compiler, reference)
        with ProcessPoolExecutor(max_workers=jobs) as workers:
            tasks = [(root, inputs, compiler, editor, reference, row) for row in rows]
            records = []
            for i, item in enumerate(workers.map(verify, tasks), 1):
                records.append(item)
                if i % 25 == 0:
                    print(i, file=sys.stderr, flush=True)
    r.pinned(compiler, r.COMPILER)
    r.pinned(editor, EDITOR)
    r.require([x[0] for x in records] == [row[0] for row in rows] and
              sum(x[3] for x in records) == 66478109 and sum(x[8] for x in records) == 564,
              "fixture coverage")
    source_rows = [x[:-1] for x in records]
    return dict(schema="hepta.experimental.hia.direct-rename-corpus.v1", revision=BASE,
                compiler=r.COMPILER, editor=EDITOR, pinned_matrix=INDEX,
                drivers={n: r.digest((HERE / n).read_bytes()) for n in
                         ("bridge.py", "rename.py", "rename_corpus.py", "rename_direct_corpus.py")},
                spellings=Counter(x[1] for x in records), routes=Counter(x[2] for x in records),
                changed=len(records), exact_inverse=len(records), original_bytes=sum(x[3] for x in records),
                candidate_bytes=sum(x[4] for x in records),
                matched_products=sum(x[8] for x in records),
                retained_raw_refusals=sum(x[9] for x in records),
                independently_admitted=len(records) if crosscheck else 0,
                source_spans=sum(x[-1][0] for x in records) if crosscheck else None,
                ordered_core_checks=r.digest(r.wire(records)) if crosscheck else None,
                ordered_source_checks=r.digest(r.wire(source_rows)), outputs_executed=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="checkout with hepta package")
    parser.add_argument("compiler", type=Path)
    parser.add_argument("editor", type=Path, help="rename_direct.sh output editor")
    parser.add_argument("--inputs", type=Path, help="586d7e1 source tree, defaults to root")
    parser.add_argument("--references", type=Path, default=HERE.parent / "hia_agent_audit")
    parser.add_argument("--jobs", type=int, choices=range(1, 5), default=2)
    parser.add_argument("--crosscheck", action="store_true",
                        help="also compare every output with the hosted source map and Core check")
    args = parser.parse_args()
    result = run(args.root.resolve(strict=True), (args.inputs or args.root).resolve(strict=True),
                 args.references.resolve(strict=True), args.compiler.resolve(strict=True),
                 args.editor.resolve(strict=True), args.jobs, args.crosscheck)
    print(json.dumps(result, sort_keys=True, indent=2))
