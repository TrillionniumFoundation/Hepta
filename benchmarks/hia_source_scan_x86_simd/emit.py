"""Restricted direct x86-64 lowering for the reviewed v9 128-byte scan only."""
from hashlib import sha256
import json
import struct

CORE = "96e0730b59e2e723391375612c793130c2671fd7738dcdc77a37afe2e30a5dfd"
KERNELS = ("count_lf", "count_starts")
TARGETS = ("sse2", "avx2", "avx512")
LIMIT = 1 << 20


def require(ok, why):
    if not ok:
        raise ValueError(why)


def digest(raw):
    return sha256(raw).hexdigest()


class Code:
    def __init__(self):
        self.buf = bytearray()
        self.labels = {}
        self.references = []

    def add(self, hex_bytes):
        self.buf.extend(bytes.fromhex(hex_bytes))

    def label(self, name, align=1):
        require(name not in self.labels, "duplicate label")
        self.buf.extend(b"\x90" * (-len(self.buf) % align))
        self.labels[name] = len(self.buf)

    def jump(self, cond, name):
        self.add("0f" + {"a": "87", "b": "82", "ae": "83", "z": "84", "nz": "85"}[cond])
        self.references.append((len(self.buf), name))
        self.buf.extend(bytes(4))

    def finish(self):
        for site, label in self.references:
            struct.pack_into("<i", self.buf, site, self.labels[label] - site - 4)
        return bytes(self.buf)


def packed(c, lf, avx):
    # Four byte accumulators (registers 4..7). SSE2 updates each twice
    # per batch; AVX2 updates it once. XMM/YMM3 holds the byte predicate.
    c.add("c5 f9 6e da c4 e2 7d 78 db" if avx else "66 0f 6e da 66 0f 70 db 00")
    c.label("outer")
    c.add("b9 ff 00 00 00" if avx else "b9 7f 00 00 00")   # mov ecx, 255 or 127
    for j in range(4):
        prefix = f"c5 {0xdd - 8*j:02x}" if avx else "66 0f"
        c.add(f"{prefix} ef {0xe4 + 9*j:02x}")               # (v)pxor acc, acc
    c.label("batch", 32)
    for i in range(4 if avx else 8):
        j = i % 4
        offset = i * (32 if avx else 16)
        if avx:
            # Fold the unaligned load. For UTF-8 the constant is on the
            # left, so count signed bytes below -64 (continuations).
            c.add(("c5 e5 74" if lf else "c5 e5 64") + f" 47 {offset:02x}")
        else:
            c.add(f"f3 0f 6f 47 {offset:02x}")
            c.add("66 0f 74 c3" if lf else "66 0f 64 c3")
        prefix = f"c5 {0xdd - 8*j:02x}" if avx else "66 0f"
        c.add(f"{prefix} f8 {0xe0 + j*8:02x}")               # (v)psubb acc, mask
    c.add("48 81 c7 80 00 00 00 48 81 ee 80 00 00 00")      # advance input, consume 128
    c.add("ff c9")                                         # dec ecx
    c.jump("z", "flush")
    c.add("48 81 fe 80 00 00 00")
    c.jump("ae", "batch")
    c.label("flush")
    c.add("c5 f5 ef c9" if avx else "66 0f ef c9")            # zero register 1
    for j in range(4):
        prefix = f"c5 {0xdd - 8*j:02x}" if avx else "66 0f"
        c.add(f"{prefix} f6 {0xe1 + j*8:02x}")               # (v)psadbw acc, zero
    for j in range(3):
        c.add(("c5 dd" if avx else "66 0f") + f" d4 {0xe5+j:02x}")
    if avx:
        c.add("c4 e3 7d 39 e2 01 c5 d9 d4 e2")              # fold upper 128 bits
        c.add("c5 f9 70 d4 4e c5 d9 d4 e2 c5 f9 7e e2")     # swap qwords, add, movd
    else:
        c.add("66 0f 70 d4 4e 66 0f d4 e2 66 0f 7e e2")
    c.add("29 d0" if avx and not lf else "01 d0")
    c.add("48 81 fe 80 00 00 00")
    c.jump("ae", "outer")


def mask(c, lf):
    c.add("62 f2 7d 48 7a c2")                              # vpbroadcastb zmm0, edx
    c.label("batch", 32)
    if lf:
        c.add("62 f1 7d 48 74 0f 62 f1 7d 48 74 57 01")     # vpcmpeqb k1/k2, 10, memory
    else:
        c.add("62 f3 7d 48 3f 0f 01 62 f3 7d 48 3f 57 01 01")  # signed -65 < input
    c.add("c4 61 fb 93 c1 c4 61 fb 93 ca")                   # kmovq r8/r9, k1/k2
    c.add("f3 4d 0f b8 c0 f3 4d 0f b8 c9")                   # popcnt r8/r9
    c.add("44 01 c0 44 01 c8")                             # accumulate both masks
    c.add("48 81 c7 80 00 00 00 48 81 ee 80 00 00 00")
    c.add("48 81 fe 80 00 00 00")
    c.jump("ae", "batch")


def function(fn, target):
    # The canonical digest fixes the predicates, control flow and arithmetic.
    # Require the complete range proof before coalescing the 16 word loads.
    _, batch, word, _, body, _ = fn["blocks"]
    values = {op["out"][0]["name"]: op["attrs"]["value"]
              for block in (batch, word, body) for op in block["ops"] if op["op"] == "const"}
    loads = [op["args"] for op in word["ops"] if op["op"] == "buffer.load.u64.le"]
    require(values["stride"] == 128 and loads == [["source", f"offset_{j}"] for j in range(16)]
            and [values[f"distance_{j}"] for j in range(16)] == list(range(0, 128, 8)), "word cover")
    lf = "lf" in values
    require(lf == ("linefeeds" in values), "tail predicate")
    complement = target == "avx2" and not lf
    byte = values["lf"] if lf else values["continuation"] + (64 if complement else 63)
    c = Code()
    c.add("f3 0f 1e fa 31 c0")                               # endbr64; xor eax, eax
    c.add("48 81 fe 00 00 10 00")                           # cmp rsi, 1 MiB
    c.jump("a", "extent")
    c.add("48 85 f6")
    c.jump("z", "return")
    c.add("48 85 ff")
    c.jump("z", "null")
    c.add("48 89 f9 48 01 f1")                             # pointer + length carries
    c.jump("b", "wrap")
    if complement:
        c.add("89 f0")                                     # mov eax, esi
    c.add("48 81 fe 80 00 00 00")
    c.jump("b", "tail")
    c.add("ba" + f"{byte:02x}" * 4)                       # mov edx, repeated byte
    if target == "avx512":
        mask(c, lf)
    else:
        packed(c, lf, target == "avx2")
    if target != "sse2":
        c.add("c5 f8 77")                                  # vzeroupper
    c.label("tail")
    c.add("48 85 f6")
    c.jump("z", "return")
    c.label("single")
    c.add("0f b6 17")                                      # movzx edx, byte [rdi]
    if lf:
        c.add("83 fa 0a 0f 94 c2")                         # cmp edx, 10; sete dl
    else:
        c.add("81 e2 c0 00 00 00 81 fa 80 00 00 00")
        c.add("0f 94 c2" if complement else "0f 95 c2")
    c.add("0f b6 d2")
    c.add("29 d0" if complement else "01 d0")
    c.add("48 ff c7 48 ff ce")
    c.jump("nz", "single")
    c.label("return")
    c.add("c3")
    for index, name in enumerate(("extent", "null", "wrap"), 1):
        c.label(name)
        c.add("48 b8" + struct.pack("<Q", index << 32).hex() + "c3")
    return c.finish()


def lower(raw, target):
    require(target in TARGETS and type(raw) is bytes and digest(raw) == CORE, "unreviewed SIMD request")
    fns = json.loads(raw)["functions"]
    require(tuple(row["name"] for row in fns) == KERNELS, "exports")
    return {row["name"]: function(row, target) for row in fns}


def build(source, target):
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_machine_elf import write_elf_object

    program = assemble_program(source.decode(), source_name="scan.hepta")
    raw = json.dumps(program.as_dict(), sort_keys=True, separators=(",", ":")).encode()
    require(digest(raw) == program.sha256, "verified canonical Core")
    bodies = lower(raw, target)
    code, symbols = b"", []
    for name, body in bodies.items():
        code += b"\x90" * (-len(code) % 64)
        symbols.append({"name": "hia_" + target + "_" + name, "offset": len(code),
                        "size": len(body), "global": True})
        code += body
    obj = write_elf_object(code, symbols, [], text_alignment=64)
    info = dict(source_sha256=digest(source), core_sha256=program.sha256, object_sha256=digest(obj),
                text={k: dict(sha256=digest(v), bytes=len(v)) for k, v in bodies.items()})
    return obj, bodies, info
