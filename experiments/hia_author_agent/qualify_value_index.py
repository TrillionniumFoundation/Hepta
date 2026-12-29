# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Check a complete mixed index and human-readable multi-file def-use queries."""
from collections import Counter
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import defuse as du
import value_index as vi
from qualify_defuse import FLOW, LOAN, REPEATED, SPACED, PAIR, EMPTY
from rename import digest, invoke, pinned, require, wire
from rename_corpus import native

MANY = "e286810589358685ec3410c95da3e785c5313ef15e31b6a91b8fa4b5a8d2e65c"
MANY_SOURCE = "e211e15c440334d565cc88414fa82ce8102cf467e5b4ab178b1e256d0988c29d"


def identity(typ):
    loan = ' return_loans(["x"])' if typ in ("readbuf", "mutbuf") else ""
    return (f"hia-asm.v2 hepta.hia.program.v9 identity\n"
            f"fn f(x:{typ}) -> ({typ}) effects() entry(f){loan}\n"
            "block f(*)\n  ret(x)\nend\n")


def native_table(many, modules, fn, name):
    command = f"uses {fn} {name}\n".encode("ascii")
    packet = command + vi.bundle(modules)
    require(len(packet) <= vi.LIMIT and packet.count(b"\n") < 16384, "query packet budget")
    pinned(many, MANY)
    return invoke(many, packet)


def check(root, tool, query, many):
    sys.path.insert(0, str(root))
    from hepta.hia_agent_assembly import canonicalize_assembly, assemble_program_with_map
    pinned(tool, vi.IMAGE)
    pinned(many, MANY)
    pinned(query, du.IMAGE)
    src = pinned(tool.with_name("value_index.hepta"), vi.SOURCE)
    own = vi.native(tool, [src])
    require(vi.header(1)+own == tool.with_name("single.idx").read_bytes() and
            vi.header(2)+own+vi.placed(own, 1) == tool.with_name("twice.idx").read_bytes(),
            "self index")
    require(own == vi.expected(*assemble_program_with_map(src))[0], "self Core positions")
    msrc = pinned(many.with_name("defuse_many.hepta"), MANY_SOURCE)
    require(native_table(many, [msrc, msrc], "seek", "source") == many.with_name("twice.tsv").read_bytes(),
            "self query")
    seeds = [FLOW, LOAN, REPEATED, SPACED, PAIR, EMPTY] + [identity(t) for t in vi.TYPES[1:]]
    modules = [text.encode() for seed in seeds for text in (seed, canonicalize_assembly(seed)["source"])]
    facts = [assemble_program_with_map(raw) for raw in modules]
    for i in range(0, len(modules), 2):
        require(facts[i][0].canonical_bytes == facts[i+1][0].canonical_bytes, "Core pair")
    combined = vi.native(tool, modules)
    oracle = b"".join(vi.expected(p, m, i)[0] for i, (p, m) in enumerate(facts))
    require(combined == oracle, "batch versus Core")
    single = [vi.native(tool, [s]) for s in modules]
    reverse = vi.native(tool, modules[::-1])
    require(reverse == b"".join(vi.placed(x, j) for j, x in enumerate(single[::-1])),
            "different file order")
    records = list(vi.decode(combined))
    origins = {(r["document"], r["definition"]): r for r in records if r["kind"] == "def"}
    for r in records:
        doc = r["document"]
        decl = origins[doc, r["definition"]]
        src = modules[doc]
        token = src[r["start"]:r["end"]]
        spelling = json.loads(b'"' + token + b'"').encode() if r["kind"] == "loan" else token
        require(spelling == src[decl["start"]:decl["end"]] and decl["type"] == r["type"] and
                decl["function"] == r["function"], "typed source link")
    queries = [("f", "x"), ("view", "x"), ("run", "helper"), ("run", "flag"),
               ("run", "a"), ("mix", "x"), ("select_b", "q"), ("run", "join"),
               ("id_pair", "right"), ("view", "y")]
    receipts = []
    for fn, name in queries:
        answer = native_table(many, modules, fn, name)
        table = bytearray(b"doc\t" + du.HEADER)
        hits = 0
        for doc, (program, positions) in enumerate(facts):
            if not any(n["kind"] == "value_definition" and n["function"] == fn and
                       n.get("value") == name for n in positions["nodes"]):
                continue
            hits += 1
            rows = du.checked(query, modules[doc], program, positions, fn, name)
            selected = [r for r in records if r["document"] == doc and
                        r["definition"] == rows[0]["start"]]
            require(len(selected) == len(rows), "index to query count")
            for row, r in zip(rows, selected, strict=True):
                require(all(row[k] == r[k] for k in
                            ("type", "line", "start", "end", "kind", "site", "op", "item")),
                        "index to query row")
            for line in du.table(rows)[len(du.HEADER):].splitlines(keepends=True):
                table.extend(str(doc).encode() + b"\t" + line)
        require(answer == table, "mixed query and single query")
        receipts.append([fn, name, hits, answer.count(b"\n")-1, digest(answer)])
    require(receipts[0][2] == 32 and receipts[7][2] == 0, "all types and absent label")
    rejected = 0
    for payload in (vi.frame(modules[0])[:-1], vi.frame(b"hia-asm.v3 bad\n"), vi.frame(b"")):
        for binary, command in ((tool, b""), (many, b"uses f x\n")):
            require(native(binary, command+payload) == (2, digest(b"")), "refusal")
            rejected += 1
    return dict(schema="hepta.experimental.hia.value-index-controls.v1",
                index=vi.IMAGE, single=du.IMAGE, many=MANY, documents=len(modules), queries=receipts,
                index_sha256=digest(combined), reverse_sha256=digest(reverse), refusals=rejected,
                sites=Counter(r["site"] for r in records), records=len(records), definitions=len(origins),
                declaration_types=Counter(r["type"] for r in origins.values()),
                self_records=len(own)//16, submitted_programs_executed=False,
                drivers={n: digest((HERE/n).read_bytes()) for n in
                         ("value_index.hia.inc", "value_index.sh", "value_index.py",
                          "defuse_many.hia.inc", "defuse_many.sh", "qualify_value_index.py",
                          "defuse.py", "qualify_defuse.py")})


if __name__ == "__main__":
    print(json.dumps(check(*(Path(a).resolve(strict=True) for a in sys.argv[1:])),
                     sort_keys=True, indent=2))
