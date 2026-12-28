"""Carry verified structured SSA to a device without supplying machine layout."""
from dataclasses import dataclass
from hashlib import sha256
import re
from struct import pack

from hepta.hia_agent_assembly import assemble_program
from author import MAGIC

LIMIT = 1 << 20
TAGS = ("", "function", "block", "ret", "jump", "branch", "const", "int.cast", "buffer.len",
        "buffer.load", "buffer.store", "buffer.load.u64.le", "buffer.store.u64.le", "call", "select",
        "bool.and", "bool.or", "int.add.wrap", "int.sub.wrap", "int.mul.wrap", "bit.and", "bit.or",
        "bit.xor", "int.shl.checked", "int.shr.checked", "compare.eq", "compare.ne", "compare.lt",
        "compare.le", "compare.gt", "compare.ge", "buffer.fill_range")
WIDTH = {"bool": 1, "u8": 8, "u32": 32, "u64": 64, "usize": 64}


def need(ok, why):
    if not ok:
        raise ValueError(why)


def pin(data):
    return sha256(data).hexdigest()


def number(s):
    need(re.fullmatch(r"v(?:0|[1-9][0-9]{0,3})", s) and int(s[1:]) < 1984, "SSA identifier")
    return int(s[1:])


@dataclass(frozen=True)
class Unit:
    raw: bytes
    core: str
    doc: dict
    packet: bytes
    rows: int


def admit(raw):
    program = assemble_program(raw)
    doc = program.as_dict()
    fs = doc["functions"]
    need(doc["schema"] in ("hepta.hia.program.v8", "hepta.hia.program.v9") and
         set(doc) == {"schema", "module", "functions"} and 1 <= len(fs) <= 128, "verified Core profile")
    need([v["type"] for v in fs[0]["params"]] == ["readbuf", "mutbuf", "mutbuf"]
         and fs[0]["returns"] == ["u32"], "private three-buffer entry")
    rows = []

    def row(op, d=0, imm=0, width=0, args=()):
        need(op in TAGS[1:], "unsupported operation "+op)
        rows.append(pack("<"+str(5+len(args))+"Q", TAGS.index(op), d, imm, width, len(args),
                         *(number(v) for v in args)))

    fns = {f["name"]: i for i, f in enumerate(fs)}
    edges = {i: set() for i in range(len(fs))}
    for i, f in enumerate(fs):
        blocks = f["blocks"]
        need(f["name"] == "f"+str(i) and f["entry"] == "b0" and 1 <= len(blocks) <= 128 and
             len(f["params"]) <= 64 and len(f["returns"]) == 1 and f["returns"][0] in WIDTH and
             blocks[0]["params"] == f["params"] and
             all(v["name"] == "v"+str(j) for j, v in enumerate(f["params"])), "function "+f["name"])
        row("function", i, len(f["params"]), WIDTH[f["returns"][0]])
        need(all(re.fullmatch(r"b(?:0|[1-9][0-9]{0,2})", b["id"]) and int(b["id"][1:]) < 128
                 for b in blocks), "block identifier")
        labels = {b["id"]: int(b["id"][1:]) for b in blocks}
        for j, b in enumerate(blocks):
            need(len(b["params"]) <= 64 and
                 all(v["type"] in WIDTH or v["type"] in ("readbuf", "mutbuf") for v in b["params"]),
                 "block "+b["id"])
            row("block", labels[b["id"]], args=[v["name"] for v in b["params"]])
            for ins in b["ops"]:
                op, args, out, attrs = (ins[k] for k in ("op", "args", "out", "attrs"))
                need(op in TAGS[6:] and len(out) <= 1 and len(args) <= 64 and (not out or out[0]["type"] in WIDTH),
                     "operation "+op)
                imm = 0
                if op == "const":
                    imm = int(attrs["value"])
                elif op == "call":
                    imm = fns[attrs["function"]]
                    need(imm != 0, "no calls to entry")
                    if imm == i:
                        need(ins is b["ops"][-1] and b["term"] == {"op": "ret", "values": [out[0]["name"]]},
                             "non-tail recursion")
                    else:
                        edges[i].add(imm)
                elif op == "int.cast":
                    need(attrs == {"mode": "wrap"}, "cast mode")
                else:
                    need(not attrs, "unsupported attributes")
                row(op, number(out[0]["name"]) if out else 0, imm, WIDTH[out[0]["type"]] if out else 0, args)
            t = b["term"]
            if t["op"] == "ret":
                row("ret", args=t["values"])
            elif t["op"] == "jump":
                row("jump", labels[t["target"]], args=t["args"])
            else:
                need(t["op"] == "branch", "terminator")
                yes, no = t["then"], t["else"]
                row("branch", labels[yes["target"]], labels[no["target"]], len(yes["args"]),
                    [t["cond"], *yes["args"], *no["args"]])
    complete = set()

    def check(i, stack):
        need(i not in stack, "recursion")
        if i not in complete:
            for dest in edges[i]:
                check(dest, stack | {i})
            complete.add(i)

    for i in edges:
        check(i, set())
    body = b"".join(rows)
    need(len(rows) <= 16000 and len(body)+40 <= LIMIT, "SSA capacity")
    payload = pack("<5Q", MAGIC, len(body)+40, len(rows), len(fs), 1)+body
    return Unit(raw, program.sha256, doc, payload, len(rows))
