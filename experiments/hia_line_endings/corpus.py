# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Reproduce the original 502 inputs and compare the 437 changed v1 requests to the old binary."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from build import NORMAL, PREVIOUS, IMAGE, SEED, checked, digest, execution, require

PAIRS = "271a1cdb2d21929b7ec883e59285c04a31fcaa6445ad9e3e4e2ac4227a848681"
INVENTORY = "f0829d5cbc20382ce5e8597b04e1d25438cfc44092940a5ce4fd6210713f38f1"
BATCH = "d1221d938e052f1f4a4839f2b892c7889fd50fd2f1333008236ea5351cb83b72"


def setup(args):
    global ROOT, NORMALIZER, TOOL, RUN, FRAME, OLD, OLD_NORM
    ROOT = args.root
    NORMALIZER = args.build/"normalize"
    TOOL = args.build/"hia-self-crlf"
    OLD = args.cold/"hia-self"
    OLD_NORM = args.build/"normalize-old"
    for path, pin in [(OLD, SEED), (OLD_NORM, PREVIOUS), (TOOL, IMAGE),
                      (NORMALIZER, NORMAL), (args.complete / "batch.py", BATCH)]:
        checked(path, pin)
    sys.path.insert(0, str(args.complete))
    from batch import frame
    FRAME = frame
    RUN = execution(args.allocator)


def mixed(raw):
    rows = raw.split(b"\n")
    return b"".join(line + (b"" if i+1 == len(rows) else b"\n" if i%2 else b"\r\n")
                    for i, line in enumerate(rows))


def compare(row):
    source = ROOT / row["path"]
    mode = row["command"]
    if "v1_sha256" in row:
        raw = checked(source, row["v1_sha256"])
        group = "v1"
    else:
        raw = checked(source, row["source_sha256"])
        category, *mode = mode
        if category == "hia-x64":
            require(row["profile"] == "assembly_v2", "unexpected original text")
            group = "v2"
        else:
            require(category == "hia-json-core", "unexpected input")
            group = "composite" if row["profile"].startswith("hepta.hia.composite.") else "primitive"
    require(b"\r" not in raw, "expected original LF bytes")
    body = raw.replace(b"\n", b"\r\n")
    prefix = FRAME(mode)
    if group == "v1":
        require(RUN(NORMALIZER, raw) == raw, "changed original v1 bytes")
        require(RUN(NORMALIZER, body) == raw, "CRLF normalization")
        require(RUN(NORMALIZER, mixed(raw)) == raw, "mixed line normalization")
    elif group == "v2":
        normalized = RUN(NORMALIZER, raw)
        require(RUN(NORMALIZER, body) == normalized == RUN(NORMALIZER, mixed(raw)), "v2 expansion")
    else:
        body = b"\r\n" + body + b"\r\n"
        if group == "composite":
            require(not prefix, "unexpected composite exports")
            require(digest(RUN(TOOL, b"HBC0" + body)) == row["payload_sha256"], "unexpected canonical Core")
            prefix = b"HBC1"
        else:
            prefix = b"HBJ1" + prefix
    output = RUN(TOOL, prefix + body)
    require(len(output) == row["bytes"] and digest(output) == row["sha256"], "output mismatch: " + row["path"])
    return group, mode[0], row["path"], digest(body), digest(output), len(output)


def contrast(row):
    base = compare(row)
    if "v1_sha256" not in row:
        return base, None
    raw = checked(ROOT/row["path"], row["v1_sha256"])
    body = raw.replace(b"\n", b"\r\n")
    require(body != raw and RUN(OLD_NORM, body) == body, "old passthrough")
    prefix = FRAME(row["command"])
    if row["command"] == ["v6-elf"]:
        out = RUN(OLD, prefix+body)
    else:
        RUN(OLD, prefix+body, 2)
        out = RUN(OLD, prefix+RUN(NORMALIZER, body))
    require(len(out) == base[-1] and digest(out) == base[-2], "prior object mismatch")
    return base, [row["path"], digest(prefix+body), digest(out)]


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("root", "build", "cold", "allocator", "complete", "products"):
        cli.add_argument("--"+key, type=lambda p: Path(p).resolve(strict=True), required=True)
    cli.add_argument("--jobs", type=int, choices=range(1, 5), default=2)
    args = cli.parse_args()
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize, "use python -IB")
    rows = [json.loads(line) for line in checked(args.complete/"native-pairs.jsonl", PAIRS).splitlines()]
    rows.extend(json.loads(checked(args.products, INVENTORY))["products"])
    require(len(rows) == len({r["path"] for r in rows}) == 502, "input count")
    groups, modes, volume, receipts, baseline = Counter(), Counter(), 0, sha256(), sha256()
    with ProcessPoolExecutor(max_workers=args.jobs, initializer=setup, initargs=(args,)) as pool:
        for index, (result, extra) in enumerate(pool.map(contrast, rows), 1):
            group, mode, _, _, _, size = result
            groups[group] += 1
            modes[group+"/"+mode] += 1
            volume += size
            receipts.update(json.dumps(result, separators=(",", ":")).encode()+b"\n")
            if extra:
                baseline.update(json.dumps(extra, separators=(",", ":")).encode()+b"\n")
            if index % 50 == 0:
                print(index, file=sys.stderr, flush=True)
    require(groups == dict(v1=441, v2=5, composite=5, primitive=51), "coverage")
    require(receipts.hexdigest() == "78520d9704f084eb363f37f79dd734189f7f8125dfc7c1102e98b0ea785f2542", "CRLF replay")
    require(baseline.hexdigest() == "abb3fac73784b313c27ee1ea4122434afa4383d8388d96ae0b4f39f812aba387", "baseline")
    print(json.dumps(dict(executable_sha256=IMAGE, direct_sha256=NORMAL, ledger=PAIRS, products=INVENTORY,
                          source_groups=groups, modes=modes, direct_normalizations=3*(groups["v1"]+groups["v2"]),
                          crlf_objects=len(rows), composite_core_checks=groups["composite"],
                          object_bytes=volume, receipts_sha256=receipts.hexdigest(), previous=SEED,
                          previous_v6_successes=modes["v1/v6-elf"], recovered_by_new_normalizer=groups["v1"]-modes["v1/v6-elf"],
                          baseline_sha256=baseline.hexdigest(), application_outputs_executed=False),
                     sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
