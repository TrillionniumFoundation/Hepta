"""Direct AArch64 experiment restricted to three checked source-scan Core programs.

This is a benchmark-only producer. No platform emitter dispatches to this code.
"""
from hashlib import sha256
import json
from struct import pack


ROOT = "f94386a753e5812a18f73afab68d749010ac271d"
CORE = {
    8: "fbe8d2d1619970a5313a6237b68e36b040f461c7cade8e12e3f0963e04286582",
    64: "59370f13448a5cedb72532801a0facb1458d3ce8be7d67a59485ef4a68986b82",
    128: "96e0730b59e2e723391375612c793130c2671fd7738dcdc77a37afe2e30a5dfd",
}
PROFILES = {"word8": 8, "batch64": 64, "batch128": 128, "neon128": 128}
KERNELS = ("count_lf", "count_starts")
LIMIT = 1 << 20
RET = 0xd65f03c0


def require(ok, why):
    if not ok:
        raise ValueError(why)


def digest(raw):
    return sha256(raw).hexdigest()


class Code:
    """Branch references use signed distances measured in instruction words."""

    def __init__(self):
        self.words = []
        self.labels = {}
        self.edges = []

    def label(self, name):
        require(name not in self.labels, "duplicate label")
        self.labels[name] = len(self.words)

    def emit(self, word):
        self.words.append(word)

    def jump(self, target, cond):
        fields = {"eq": 0, "ne": 1, "hs": 2, "lo": 3, "hi": 8}
        opcode = {"zero_x0": 0xb4000000, "zero_x1": 0xb4000001}
        self.edges.append((len(self.words), target))
        self.emit(opcode[cond] if cond in opcode else 0x54000000 | fields[cond])

    def finish(self):
        for at, target in self.edges:
            delta = self.labels[target] - at
            require(-(1 << 18) <= delta < (1 << 18), "branch out of reach")
            self.words[at] |= (delta & 0x7ffff) << 5
        return b"".join(pack("<I", w) for w in self.words)


def constants(ops):
    return {row["out"][0]["name"]: row["attrs"]["value"]
            for row in ops if row["op"] == "const"}


def offsets(ops, values, width):
    # The batch edge proves remaining >= width. Every effective address is
    # base + consumed + distance. The caller's entire range was checked.
    addresses = {"at": 0}
    loads = []
    for row in ops:
        args = row["args"]
        out = row["out"][0]["name"]
        if row["op"] == "int.add.checked" and out != "after":
            require(args[0] == "at", "batch origin")
            addresses[out] = values[args[1]]
        if row["op"] == "buffer.load.u64.le":
            require(args[0] == "source", "input buffer")
            loads.append(addresses[args[1]])
    require(loads == list(range(0, width, 8)), "full contiguous word cover")
    return addresses


def scalar(c, ops, width, values, addresses):
    # Hoist masks and multiplier into x13..x16. Fold offsets and shifts.
    registers = {"acc": 2, "lane_0": 31}
    for name in ("flags", "linefeeds", "low", "ones"):
        if name in values:
            r = 13 + ("flags", "linefeeds", "low", "ones").index(name)
            registers[name] = r
            for i in range(4):
                opcode = 0xd2800000 if i == 0 else 0xf2800000  # MOVZ / MOVK
                c.emit(opcode | i << 21 | ((values[name] >> (16*i)) & 65535) << 5 | r)
    last = {arg: i for i, op in enumerate(ops) for arg in op["args"]}
    binary = {"bit.xor": 0xca000000, "bit.or": 0xaa000000, "bit.and": 0x8a000000,
              "int.add.wrap": 0x8b000000, "int.mul.wrap": 0x9b007c00}
    c.label("batch")
    c.emit(0xf100003f | width << 10)                     # cmp x1, width
    c.jump("tail", "lo")
    for i, row in enumerate(ops):
        kind = row["op"]
        name = row["out"][0]["name"]
        args = row["args"]
        if kind in ("const", "int.add.checked"):
            continue
        # Scratch register is always distinct from both live inputs.
        live = {r for n, r in registers.items() if last.get(n, -1) >= i}
        dest = next(r for r in range(3, 13) if r not in live)
        registers[name] = dest
        if kind == "buffer.load.u64.le":
            c.emit(0xf9400000 | (addresses[args[1]] // 8) << 10 | dest)
        elif kind == "int.shr.checked":
            amount = values[args[1]]
            require(0 <= amount < 64, "valid shift")
            c.emit(0xd340fc00 | amount << 16 | registers[args[0]] << 5 | dest)
        elif kind == "bit.not":
            c.emit(0xaa2003e0 | registers[args[0]] << 16 | dest)
        elif kind == "int.cast":
            require(row["attrs"] == {"mode": "wrap"}, "truncating cast")
            c.emit(0x2a0003e0 | registers[args[0]] << 16 | dest)
        else:
            require(kind in binary, "unsupported word operation")
            opcode = binary[kind]
            if row["out"][0]["type"] == "u32":
                opcode &= 0x7fffffff
            c.emit(opcode | registers[args[1]] << 16 | registers[args[0]] << 5 | dest)
    c.emit(0x2a0003e2 | registers["new_total"] << 16)    # mov w2, total
    c.emit(0x91000000 | width << 10)                     # add x0, x0, width
    c.emit(0xf1000021 | width << 10)                     # subs x1, x1, width
    c.jump("batch", "ne")


def neon(c, linefeed):
    # Each vector byte accumulates either zero or one per complete 128-byte
    # iteration. Flush after at most 255 iterations, before byte overflow.
    c.emit(0x4f00e558 if linefeed else 0x4f05e7f8)   # movi v24.16b, 10 or -65
    c.label("outer")
    c.emit(0xf102003f)                               # cmp x1, 128
    c.jump("tail", "lo")
    c.emit(0xd2801fe4)                               # mov x4, 255
    for j in range(8):
        c.emit(0x4f00e410 + j)                       # movi v16+j.16b, 0
    c.label("batch")
    for j in range(8):
        c.emit(0x3dc00000 | j << 10 | j)            # ldr qj, [x0, j * 16]
    for j in range(8):
        # CMEQ(byte, 10) or signed CMGT(byte, -65) returns 0xff for a hit.
        c.emit((0x6e388c00 if linefeed else 0x4e383400) | j << 5 | j)
        c.emit(0x6e208400 | j << 16 | (16 + j) << 5 | (16 + j))
    c.emit(0x91020000)                               # add x0, x0, 128
    c.emit(0xd1020021)                               # sub x1, x1, 128
    c.emit(0xf1000484)                               # subs x4, x4, 1
    c.jump("flush", "eq")
    c.emit(0xf102003f)                               # cmp x1, 128
    c.jump("batch", "hs")
    c.label("flush")
    for j in range(8):
        c.emit(0x6e303800 | (16 + j) << 5)           # uaddlv h0, v16+j.16b
        c.emit(0x0e023c03)                           # umov w3, v0.h[0]
        c.emit(0x0b030042)                           # add w2, w2, w3
    c.emit(0xf102003f)
    c.jump("outer", "hs")


def function(fn, width, vector):
    _, batch, word, _, body, _ = fn["blocks"]
    require(constants(batch["ops"])["stride"] == width, "batch width")
    ops = word["ops"]
    values = constants(ops)
    offsets_by_name = offsets(ops, values, width)
    tail = constants(body["ops"])
    linefeed = "lf" in tail
    require(linefeed == ("linefeeds" in values), "word and tail predicate")
    c = Code()
    c.emit(0xd503245f)                               # bti c
    c.emit(0xd2800002)                               # mov x2, 0
    c.emit(0xf144003f)                               # cmp x1, 1 MiB
    c.jump("extent", "hi")
    c.jump("return", "zero_x1")
    c.jump("null", "zero_x0")
    c.emit(0xab01001f)                               # cmn x0, x1
    c.jump("overflow", "hs")
    if vector:
        require(width == 128, "vector shape")
        neon(c, linefeed)
    else:
        scalar(c, ops, width, values, offsets_by_name)
    c.label("tail")
    c.jump("return", "zero_x1")
    if not linefeed:
        c.emit(0x52800005 | tail["mask"] << 5)
    c.label("body")
    c.emit(0x39400004)                               # ldrb w4, [x0]
    if not linefeed:
        c.emit(0x0a050084)                           # and w4, w4, w5
    c.emit(0x7100009f | tail["lf" if linefeed else "continuation"] << 10)
    c.emit(0x1a821442 if linefeed else 0x1a820442)   # cinc w2, w2, eq or ne
    c.emit(0x91000400)                               # add x0, x0, 1
    c.emit(0xf1000421)                               # subs x1, x1, 1
    c.jump("body", "ne")
    c.label("return")
    c.emit(0x2a0203e0)                               # mov w0, w2
    c.emit(RET)
    for status, label in enumerate(("extent", "null", "overflow"), 1):
        c.label(label)
        c.emit(0xd2c00000 | status << 5)
        c.emit(RET)
    return c.finish()


def lower(raw, profile):
    """Only exact canonical bytes of the pinned, verified programs are admitted."""
    require(profile in PROFILES and type(raw) is bytes, "scan profile and immutable Core")
    width = PROFILES[profile]
    require(digest(raw) == CORE[width], "unreviewed program or width")
    fns = json.loads(raw)["functions"]
    require(tuple(fn["name"] for fn in fns) == KERNELS, "exports")
    return {fn["name"]: function(fn, width, profile == "neon128") for fn in fns}


def build(source, profile, target):
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_machine_aarch64_elf import write_elf_object
    from hepta.hia_machine_aarch64_macho import write_macho_object

    require(target in ("macos", "elf"), "explicit object format")
    checked = assemble_program(source.decode(), source_name="scan.hepta")
    raw = json.dumps(checked.as_dict(), sort_keys=True, separators=(",", ":")).encode()
    require(digest(raw) == checked.sha256, "checked canonical Core")
    texts = lower(raw, profile)
    code, symbols = b"", []
    for name, text in texts.items():
        symbols.append({"name": "hia_" + profile + "_" + name, "offset": len(code),
                        "size": len(text), "global": True})
        code += text
    if target == "macos":
        obj = write_macho_object(code, symbols, [], platform="macos")
    else:
        obj = write_elf_object(code, symbols, [])
    info = dict(source_sha256=digest(source), core_sha256=checked.sha256, object_sha256=digest(obj),
                text={k: {"bytes": len(v), "sha256": digest(v)} for k, v in texts.items()})
    return obj, texts, info
