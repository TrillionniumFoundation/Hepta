"""Recompute the pinned HIA emitter's four ELF objects as data using Python 3.10+ only."""
from __future__ import annotations

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
from struct import unpack_from

HERE = Path(__file__).resolve().parent
SOURCE = "1f09228f77d3cfae3d63d8c8ae5f9396f5b33d5b11a3a46d733c023336de8726"
QUALIFIED = "938202858515968033ae112972ebcc95b5b5927df23737f1125ce0053bb01183"
KEYS = ("wc", "lint", "fused", "paired")
MASK = (1 << 64)-1
FIELDS = ("registers", "vex", "evex", "backedge", "counts_and_carry")


def check(condition, label):
    if not condition:
        raise ValueError(label)


def digest(data):
    return sha256(data).hexdigest()


def wire(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False)


def formals(s):
    return [x.split(":")[0] for x in s.split(",") if x]


def invocation(s):
    name, rest = s.split("(", 1)
    return name, [x for x in rest.split(")", 1)[0].split(",") if x]


class FixedEmitter:
    """Evaluate just the closed SSA and byte operations in the frozen source."""

    def __init__(self, raw):
        check(digest(raw) == SOURCE, "fixed HIA source only")
        self.functions = {}
        for fn in raw.decode("ascii").split("\nfn ")[1:]:
            head, *body = fn.splitlines()
            name, args = head.split("(", 1)
            blocks = {}
            self.functions[name] = formals(args.split(")")[0]), blocks
            for line in body:
                if line.startswith("block "):
                    block, params = re.fullmatch(r"block (\w+)\((.*)\)", line).groups()
                    rows = []
                    blocks[block] = (formals(params), rows)
                elif line.startswith("  "):
                    rows.append(line.strip())

    def emit(self, request, cap=2048):
        out = bytearray([0xa5])*cap
        self.trace = []
        self.steps = 0
        length = self.call("emit", [request, out, bytearray()])
        if length == 0xffffffff:
            check(out == b"\xa5"*cap and not self.trace, "refusal without output")
            return None
        check(64 < length <= cap and out[length:] == b"\xa5"*(cap-length), "exact return extent")
        return bytes(out[:length])

    def call(self, name, args):
        if name in FIELDS:
            self.trace.append((name, *args[1:]))
        inputs, blocks = self.functions[name]
        env = dict(zip(inputs, args, strict=True))
        active = "b0"
        while True:
            for line in blocks[active][1]:
                self.steps += 1
                check(self.steps <= 500000, "fixed evaluation bound")
                if line.startswith("ret("):
                    return env[line[4:-1]]
                if line.startswith(("branch ", "jump ")):
                    fields = line.split()
                    dest = fields[1] if fields[0] == "jump" else fields[2 if env[fields[1]] else 3]
                    active, names = invocation(dest)
                    values = [env[x] for x in names]
                    env = dict(zip(blocks[active][0], values, strict=True))
                    break
                lhs, rhs = line.split(" = ")
                slot, _, kind = lhs.partition(":")
                if rhs.startswith("const "):
                    env[slot] = int(rhs[6:])
                else:
                    op, names = invocation(rhs)
                    vals = [env[x] for x in names]
                    env[slot] = self.step(op, vals, kind)
            else:
                raise ValueError("unterminated block")

    def step(self, op, v, kind):
        a = v[0]
        if op.startswith("call "):
            return self.call(op[5:], v)
        if op == "buffer.len":
            return len(a)
        if op == "int.cast":
            width = {"usize": 64, "u64": 64, "u32": 32, "u8": 8}[kind]
            return a & ((1 << width)-1)
        b = v[1]
        if op == "buffer.load.u64.le":
            return unpack_from("<Q", a, b)[0]
        if op == "buffer.load":
            return a[b]
        if op == "buffer.store":
            a[b] = v[2]
            return None
        if op == "compare.eq":
            return a == b
        if op == "compare.lt":
            return a < b
        if op == "bool.and":
            return a and b
        if op == "select":
            return b if a else v[2]
        if op == "int.add.wrap":
            return (a+b) & MASK
        if op == "int.sub.wrap":
            return (a-b) & MASK
        if op == "int.mul.wrap":
            return (a*b) & MASK
        if op == "int.shr.checked":
            check(0 <= b < 64, "checked shift")
            return a >> b
        if op == "bit.and":
            return a & b
        raise ValueError("outside pinned subset "+op)


def audit(obj, trace, mode):
    counts = Counter()
    loads = lines = spaces = 0
    reductions, jumps = [], []
    for name, p, *fields in trace:
        counts[name] += 1
        if name == "counts_and_carry":
            reductions.append(fields)
            continue
        if name == "backedge":
            short = obj[p] == 0x77
            check(short or obj[p:p+2] == b"\x0f\x87", "unsigned loop branch")
            disp = unpack_from("<b" if short else "<i", obj, p+(1 if short else 2))[0]
            target = p+(2 if short else 6)+disp
            check([target] == fields and 64 <= target < p, "loop displacement")
            jumps.append([p-64, target-64])
            continue
        if name == "registers":
            rex = obj[p]
            check(rex & 0xfa == 0x48, "REX.W subset")
            width = 2 if obj[p+1] == 0x0f else 1
            opcode = int.from_bytes(obj[p+1:p+1+width], "little")
            modrm = obj[p+1+width]
            decoded = [opcode, ((rex & 4) << 1) | (modrm >> 3 & 7),
                       ((rex & 1) << 3) | (modrm & 7)]
            check(modrm >> 6 == 3, "GPR form")
        elif name == "vex":
            magic, x, y, opcode, modrm = obj[p:p+5]
            check(magic == 0xc4 and x & 64 and y & 128 and modrm >> 6 == 3, "VEX subset")
            decoded = [x & 31, y & 7, opcode, (~x >> 4 & 8) | (modrm >> 3 & 7),
                       ~y >> 3 & 15, (~x >> 2 & 8) | (modrm & 7)]
        else:
            magic, x, y, z, opcode, modrm = obj[p:p+6]
            check(name == "evex" and magic == 0x62 and x & 0xfc == 0xf0 and y & 0x84 == 4
                  and z & 0x78 == 0x48, "EVEX subset")
            decoded = [x & 3, y & 3, opcode, modrm >> 3 & 7, ~y >> 3 & 15, modrm & 7, z & 0x87]
            check(modrm >> 6 == (0 if opcode == 0x6f else 3), "EVEX addressing")
            loads += int(decoded == [1, 3, 0x6f, 0, 0, 7, 129])
            lines += int(decoded == [1, 1, 0x74, 2, 0, 1, 0])
            spaces += int(decoded == [1, 1, 0x74, 3, 0, 2, 0])
        check(decoded == fields, "decoded operands "+name)
    expected = [[2, 8, 4, 3], [5, 9, 7, 12]]
    check(reductions == (expected if mode >= 3 else [expected[mode-1]]), "independent carry registers")
    check(loads == lines == spaces == len(jumps) == (2 if mode == 4 else 1), "sharing")
    return dict(fields=dict(counts), loads=loads, lf=lines, space=spaces, backedges=jumps,
                reductions=reductions, trace=digest(wire(trace).encode()))


def verify(source, proof):
    check(digest(proof) == QUALIFIED, "native qualification receipt")
    products = json.loads(proof)["products"]
    emitter = FixedEmitter(source)
    report, bodies = {}, []
    tail = b"text_scan"
    for mode, key in enumerate(KEYS, 1):
        req = bytes([mode])+tail
        obj = emitter.emit(req)
        record = products[key]
        check(req.hex() == record["request"] and digest(obj) == record["object"], "whole ELF "+key)
        code = obj[64:64+record["text_bytes"]]
        check(digest(code) == record["text"], "text "+key)
        report[key] = dict(object=digest(obj), object_bytes=len(obj), text=digest(code),
                           text_bytes=len(code), steps=emitter.steps, **audit(obj, emitter.trace, mode))
        bodies.append(code)
    check(bodies[3][34:] == bodies[0]+bodies[1], "unaltered projection bodies")
    for p, target in ((6, 34), (25, 34+len(bodies[0]))):
        check(bodies[3][p] == 0xe8 and p+5+unpack_from("<i", bodies[3], p+1)[0] == target, "pair target")
    req = b"\x03"+tail
    bad = [b"", req[:-1], req+b"z"]+[bytes([i])+tail for i in range(256) if i not in (1, 2, 3, 4)]
    bad += [req[:i]+bytes([req[i]^(1 << b)])+req[i+1:] for i in range(1, 10) for b in range(8)]
    check(all(emitter.emit(data) is None for data in bad), "request refusals")
    check(all(emitter.emit(req, cap) is None for cap in (0, 1024, 2047)), "capacity refusals")
    return dict(schema="hepta.hia.source-fusion.portable.v1", source=SOURCE, receipt=QUALIFIED,
                products=report, bad_requests=len(bad), small_buffers=3,
                scope="Pinned emitter subset. Whole objects and selected instruction fields as data. "
                      "No generated code execution, native timing or full CPU semantics.")


if __name__ == "__main__":
    print(wire(verify((HERE/"source_fusion.hepta").read_bytes(), (HERE/"fusion-qualified.json").read_bytes())))
