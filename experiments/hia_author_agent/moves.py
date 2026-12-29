# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Cross-check all legal same-block destinations for every result of one HIA module."""
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from hoist import Groups, allowed
from rename import LIMIT, digest, invoke, pinned, require

IMAGE = "6011e8f9c63e23902aea4f63d448780d198bf6833830f7931e88b5c341937715"
SOURCE = "2979977cabec4e818f19666b228159f0289e269a0ba503f93c9925b43009da71"
MAGIC = b"HIAMOV1\n"


class Index:
    """Walk backwards over each candidate's possible destinations in admitted Core."""

    def __init__(self, raw, program, locations):
        doc = program.as_dict()
        nodes = {n["path"]: n for n in locations["nodes"] if n["kind"] == "value_definition"}
        groups = Groups(raw, locations)
        self.raw = raw
        self.core = program.sha256
        self.results = {}
        self.eligible = []
        self.count = 0
        self.expected = bytearray(MAGIC)
        self.ops = {}
        for fi, fn in enumerate(doc["functions"]):
            name = fn["name"]
            for bi, block in enumerate(fn["blocks"]):
                label = block["id"]
                ops = block["ops"]
                contiguous = []
                previous = None
                for oi, op in enumerate(ops):
                    start, stop = groups.group(fi, bi, oi)
                    permitted = allowed(op, doc["schema"])
                    if start != previous or not permitted:
                        contiguous.clear()
                    previous = stop
                    path = f"/functions/{fi}/blocks/{bi}/ops/{oi}"
                    count = 0
                    # Stop as soon as one crossed result supplies an input.
                    # This avoids the native algorithm's slot arithmetic.
                    for earlier in reversed(contiguous):
                        if earlier in op["args"]:
                            break
                        count += 1
                    prior = len(contiguous)
                    for slot, value in enumerate(op["out"]):
                        node = nodes[f"{path}/out/{slot}"]
                        a, b = node["byte_start"], node["byte_end"]
                        symbol = value["name"]
                        require(0 <= a < b <= len(raw) and raw[a:b].decode("ascii") == symbol,
                                "source spelling")
                        row = dict(function=name, block=label, op=oi, slot=slot,
                                   name=symbol, type=value["type"], opcode=op["op"],
                                   start=a, end=b, allowed=permitted, prior=prior, count=count,
                                   first=oi-count if count else None, last=oi-1 if count else None,
                                   earliest=contiguous[-count] if count else None,
                                   latest=contiguous[-1] if count else None,
                                   blocked_by=contiguous[-1-count] if count < prior else None)
                        self.results[name, symbol] = row
                        if permitted:
                            self.ops[name, label, oi] = symbol
                        if count:
                            self.eligible.append(row)
                            self.count += count
                        bits = a | ((b-a) << 20) | (count << 30) | (prior << 46) | (int(permitted) << 62)
                        self.expected.extend(struct.pack("<Q", bits))
                    if permitted:
                        contiguous.append(op["out"][0]["name"])
        require(len(self.results) <= 61438, "position budget")

    def destinations(self, row):
        return [self.ops[row["function"], row["block"], i]
                for i in range(row["op"]-row["count"], row["op"])]

    def verify(self, tool):
        packet = b"moves\n" + self.raw
        require(len(packet) <= LIMIT, "packet budget")
        pinned(tool, IMAGE)
        observed = invoke(tool, packet)
        if observed != self.expected:
            require(observed.startswith(MAGIC) and len(observed) == len(self.expected), "count or header")
            for j, key in enumerate(self.results, 1):
                actual = struct.unpack_from("<Q", observed, 8*j)[0]
                expected = struct.unpack_from("<Q", self.expected, 8*j)[0]
                require(actual == expected, f"result {key}: expected {expected:016x}, got {actual:016x}")
            raise ValueError("position table")
        return self.summary(digest(observed))

    def summary(self, pin):
        return dict(schema="hepta.experimental.hia.moves.v1", core_sha256=self.core,
                    source_sha256=digest(self.raw), index_sha256=pin, image_sha256=IMAGE,
                    results=len(self.results), movable_results=len(self.eligible),
                    legal_destinations=self.count, permitted_operations=len(self.ops),
                    maximum_distance=max((r["count"] for r in self.eligible), default=0),
                    moves_applied=False, speedup_claimed=False, inputs_executed=False)


if __name__ == "__main__":
    import argparse
    import json
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("tool", type=Path)
    cli.add_argument("--function")
    cli.add_argument("--value")
    cli.add_argument("--all", action="store_true", help="include results without any legal destinations")
    args = cli.parse_args()
    sys.path.insert(0, str(args.root.resolve(strict=True)))
    from hepta.hia_agent_assembly import assemble_program_with_map
    raw = sys.stdin.buffer.read(LIMIT+1)
    index = Index(raw, *assemble_program_with_map(raw))
    report = index.verify(args.tool.resolve(strict=True))
    if args.value:
        require((args.function, args.value) in index.results, "choose an instruction result and its function")
        row = index.results[args.function, args.value]
        report.update(result=row, destinations=index.destinations(row))
    else:
        rows = index.results.values() if args.all else index.eligible
        report.update(items=[r for r in rows if not args.function or args.function == r["function"]])
    print(json.dumps(report, indent=2, sort_keys=True))
