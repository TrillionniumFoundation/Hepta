"""Fixed replay corpus, mutation controls and deterministic caller inputs."""
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
MAX = (1 << 32) - 1


def chain(definitions=128):
    lines = ["hia-asm.v2 hepta.hia.program.v9 linear",
             "fn chain(data:readbuf) -> (u32) effects(read,trap) entry(first)",
             "block first(*)", "  zero:usize = const 0", "  byte:u8 = buffer.load(data,zero)",
             '  a3:u32 = int.cast(byte) {"mode":"wrap"}']
    for n in range(4, definitions):
        lines.append(f"  a{n}:u32 = int.add.wrap(a{n-1},a3)")
    return ("\n".join(lines) + f"\n  ret(a{definitions-1})\nend\n").encode()


def corpus(root):
    for name in ("sum", "at", "select", "word", "checked", "reverse", "swap", "wide", "scan"):
        yield (HERE / (name+".hepta")).read_bytes()
    yield chain()
    legacy = (root / "benchmarks/hia_source_scan/scan.hepta").read_bytes()
    header, lf, starts = legacy.split(b"\nfn ")
    for body in (lf, starts):
        raw = header.replace(b"asm.v1", b"asm.v2") + b"\nfn " + body.rstrip() + b"\n"
        raw = raw.replace(b"block entry(input:readbuf)", b"block entry(*)")
        yield re.sub(rb'const\(\) \{"value":(\d+)\}', rb'const \1', raw)


def negatives():
    base = (HERE / "sum.hepta").read_bytes()
    changes = {
        "descriptor_export": (b"fn fold_bytes", b"exports(fold_bytes)\nfn fold_bytes"),
        "wrong_version": (b"program.v9", b"program.v6"),
        "mutable": (b"readbuf", b"mutbuf"),
        "two_roots": (b"input:readbuf", b"input:readbuf,another:readbuf"),
        "misplaced_root": (b"input:readbuf,seed:u32", b"seed:u32,input:readbuf"),
        "too_many_args": (b"seed:u32", b"seed:u32,arg1:u32,arg2:u32,arg3:u32"),
        "small_integer": (b"seed:u32", b"seed:u8"),
        "missing_effect": (b"read,trap", b"read"),
        "extra_effect": (b"read,trap", b"read,write,trap"),
        "wrong_target": (b"done(acc)", b"bad(acc)"),
        "missing_buffer_operand": (b"update(data,i", b"update(i"),
        "wrong_condition": (b"branch more", b"branch i"),
        "out_of_scope": (b"load(chunk,j)", b"load(input,j)"),
        "wrong_load_index": (b"load(chunk,j)", b"load(chunk,total)"),
        "missing_load": (b"buffer.load(chunk,j)", b"const 3"),
        "checked_u32": (b"int.add.wrap", b"int.add.checked"),
        "reserved": (b"fold_bytes", b"main"),
        "leading_underscore": (b"fold_bytes", b"_call"),
        "long_name": (b"fold_bytes", b"x"*64),
        "checked_cast": (b'"wrap"', b'"checked"'),
        "trailing_text": (b"end\n", b"end\nbad\n"),
    }
    for label, (old, new) in changes.items():
        if old not in base:
            raise ValueError(label)
        yield label, base.replace(old, new)
    from hepta.hia_program_native import IMPORTS, _LOADER_HOOKS
    for name in sorted(IMPORTS | _LOADER_HOOKS):
        yield "reserved_"+name, base.replace(b"fold_bytes", name.encode())
    yield "embedded_target", b"linux64\n" + base
    yield "too_many_definitions", chain(129)
    yield "empty", b""


def vectors(name):
    """Cases are (snapshot, ordinary u32 arguments)."""
    sizes = (0, 1, 2, 7, 8, 9, 15, 16, 17, 31, 32, 33, 64, 255, 256, 257, 65535)
    for n in sizes:
        data = bytes((i*197 + 10) & 255 for i in range(n))
        if name in ("both", "count_lf", "count_starts"):
            yield data, ()
            if n in (8, 9, 16, 65535):
                yield b"\n"*n, ()
                yield b"\x80"*n, ()
        elif name == "fold_bytes":
            yield data, (0x9e3779b9, 16777619)
            yield data, (MAX, MAX)
        elif name == "range_score":
            yield data, (10, 128)
            yield data, (232, 0)
        elif name == "alternating":
            yield data, (0x12345678, 0x90000000)
        elif name == "chain":
            yield data, ()
        elif name == "byte_at":
            if n:
                yield data, (n-1,)
            if n in (0, 1, 8, 65535):
                yield data, (n,)
                yield data, (MAX,)
        elif name == "choose_byte":
            yield data, (n, 0, 0, MAX)
            if n:
                yield data, (n-1, 0xffffffcf, ~data[-1]&207, MAX)
                yield data, (0, 0xff, 0xff, 0x81234567)
        elif name == "read_part":
            if n >= 8:
                for shift in (0, 31, 32, 63):
                    yield data, (n-8, shift)
                yield data, ((n-8)//2, 17)
            if n in (0, 7, 8, 9, 65535):
                yield data, (max(n-7, 0), 0)
            if n == 16:
                yield data, (MAX, 0)
                yield data, (0, 64)
                yield data, (0, MAX)
        elif name == "checked_word" and n >= 8:
            yield data, (MAX, 17)
        elif name == "indirect_index" and n >= 8:
            yield (n-1).to_bytes(8, "little")+data[8:], ()
    if name == "checked_word":
        for data, inc, dec in ((b"\xff"*8, 1, 0), (b"\x00"*8, 0, 1),
                               (b"\x00"*8, MAX, MAX), (b"\xff"*8, 0, MAX)):
            yield data, (inc, dec)
    if name == "indirect_index":
        for value in (8, 9, 1 << 32, (1 << 64)-1):
            yield value.to_bytes(8, "little"), ()


def expected(name, data, args):
    """Direct semantics, including trap categories and loop behavior."""
    n = len(data)
    if name == "both":
        return data.count(10) | (sum((v & 192) != 128 for v in data) << 16)
    if name == "count_lf":
        return data.count(10)
    if name == "count_starts":
        return sum((v & 192) != 128 for v in data)
    if name == "fold_bytes":
        value, factor = args
        for b in data:
            value = (value*factor+b) & MAX
        return value
    if name == "range_score":
        lo, hi = args
        return sum(-1 if lo <= v <= hi else 1 for v in data) & MAX
    if name == "alternating":
        a, b = args
        return (a ^ data[0] if n & 1 else b) if n else "bounds"
    if name == "chain":
        return 125*data[0] if n else "bounds"
    if name == "byte_at":
        return data[args[0]] if args[0] < n else "bounds"
    if name == "choose_byte":
        i, mask, wanted, other = args
        return data[i] if i < n and ((~data[i] & mask & 255) == wanted) else other
    if name == "read_part":
        off, shift = args
        if off+8 > n:
            return "bounds"
        word = int.from_bytes(data[off:off+8], "little")
        return (word >> shift) & MAX if shift < 64 else "overflow"
    if name == "checked_word":
        inc, dec = args
        wide = int.from_bytes(data[:8], "little") + inc
        return (wide-dec) & MAX if dec <= wide < 1 << 64 else "overflow"
    if name == "indirect_index":
        offset = int.from_bytes(data[:8], "little")
        return data[offset] if offset < n else "bounds"
    raise ValueError(name)
