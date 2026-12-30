# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Repeat the CRLF replay unchanged, then stress the same v1 texts with blank rows, tabs and no final LF."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rebuild import prior, require, IMAGE, NORMAL

RECEIPT = "78520d9704f084eb363f37f79dd734189f7f8125dfc7c1102e98b0ea785f2542"


def variant(raw):
    # Only change whitespace before the first quote on any line. Avoid changing any string, even escaped.
    rows = raw.split(b"\n")
    require(not rows.pop() and all(rows), "expected nonempty original lines and final LF")
    out = bytearray(b" \t\r\n")
    for index, line in enumerate(rows):
        front, quote, tail = line.partition(b'"')
        if index:
            out += b"\r\n" if index % 2 else b"\n"
        if index % 12 == 1:
            out += b"\t  \n"
        out += front.replace(b" ", b"\t")+quote+tail
    return bytes(out)


def prepare(args):
    global old, checks, previous
    old = prior(args.lines)
    import corpus as checks
    previous = args.previous/"hia-self-crlf"
    tool, normal = args.build/"hia-self-whitespace", args.build/"normalize"
    for path, pin in [(previous, old.IMAGE), (tool, IMAGE), (normal, NORMAL), (args.complete/"batch.py", checks.BATCH)]:
        old.checked(path, pin)
    sys.path.insert(0, str(args.complete))
    from batch import frame
    checks.ROOT, checks.TOOL, checks.NORMALIZER = args.root, tool, normal
    checks.RUN, checks.FRAME = old.execution(args.allocator), frame


def compare(row):
    base = checks.compare(row)
    if "v1_sha256" not in row:
        return base, None
    raw = old.checked(checks.ROOT/row["path"], row["v1_sha256"])
    text = variant(raw)
    require(checks.RUN(checks.NORMALIZER, text) == raw, "whitespace spelling: "+row["path"])
    if row["command"] == ["v6-elf"]:
        return base, None   # HBV1 uses its own frontend. Only its original CRLF input is in scope.
    payload = checks.FRAME(row["command"])+text
    checks.RUN(previous, payload, 2)
    result = checks.RUN(checks.TOOL, payload)
    require((len(result), old.digest(result)) == (row["bytes"], row["sha256"]), "object: "+row["path"])
    return base, [row["path"], old.digest(payload), old.digest(result), len(result)]


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("root", "lines", "build", "previous", "allocator", "complete", "products"):
        cli.add_argument("--"+key, type=lambda p: Path(p).resolve(strict=True), required=True)
    cli.add_argument("--jobs", type=int, choices=range(1, 5), default=2)
    args = cli.parse_args()
    v = prior(args.lines)
    import corpus
    rows = [json.loads(line) for line in v.checked(args.complete/"native-pairs.jsonl", corpus.PAIRS).splitlines()]
    rows.extend(json.loads(v.checked(args.products, corpus.INVENTORY))["products"])
    require(len(rows) == len({r["path"] for r in rows}) == 502, "inventory")
    groups, modes = Counter(), Counter()
    baseline, changed = sha256(), sha256()
    total, recovered = 0, 0
    with ProcessPoolExecutor(max_workers=args.jobs, initializer=prepare, initargs=(args,)) as pool:
        for index, (base, additional) in enumerate(pool.map(compare, rows), 1):
            baseline.update(json.dumps(base, separators=(",", ":")).encode()+b"\n")
            groups[base[0]] += 1
            total += base[-1]
            if additional:
                changed.update(json.dumps(additional, separators=(",", ":")).encode()+b"\n")
                modes[base[1]] += 1
                recovered += additional[-1]
            if index % 50 == 0:
                print(index, file=sys.stderr, flush=True)
    require(baseline.hexdigest() == RECEIPT, "old CRLF replay differs")
    require(groups == dict(v1=441, v2=5, composite=5, primitive=51) and sum(modes.values()) == 437, "coverage")
    print(json.dumps(dict(image=IMAGE, previous=v.IMAGE, crlf_groups=groups, crlf_bytes=total,
                          crlf_receipts=baseline.hexdigest(), crlf_objects=len(rows), composite_cores=5,
                          direct_checks=3*(groups["v1"]+groups["v2"])+groups["v1"],
                          whitespace_recovered=modes, whitespace_bytes=recovered, whitespace_receipts=changed.hexdigest(),
                          whitespace_objects=sum(modes.values()), unchanged_v6=4, application_outputs_executed=False),
                     sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
