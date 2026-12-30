"""Author runtime.hepta from typed HIA routines and relocatable observer statements."""

import argparse
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from program import import_profile, statements, need, BSS_SIZE

# Scratch layout: counters, 128 labels, 256 local patches, 64 ELF relocations.
MAIN = r'''
def build(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) != 16 or load_word(s, 0) != MAGIC_RT:
        return INVALID
    extra = load_word(s, 8)
    if extra > 1:
        return INVALID
    if length(w) < 6720 or length(o) < 8192:
        return NO_SPACE
    fill_range(o, 0, 8192, 0)
    fill_range(w, 0, 6720, 0)
    store_word(w, 0, 64)
    runtime(o, w)
    if load_word(w, 8) != 0 or load_word(w, 0) > 4096 or relocate(o, w) != 1:
        return INVALID
    n = object_file(o, w, BSS_SIZE + (extra << 16))
    if n > 8192:
        return INVALID
    return n

def record(w:mutbuf, symbol:u64, kind:u64, addend:u64) -> u64:
    n = load_word(w, 24)
    if n >= 64:
        store_word(w, 8, INVALID)
        return 0
    destination = 5184 + n * 24
    store_word(w, destination, load_word(w, 0) - 64)
    store_word(w, destination + 8, kind | (symbol << 32))
    store_word(w, destination + 16, addend)
    store_word(w, 24, n + 1)
    return 0

def object_file(o:mutbuf, w:mutbuf, memory:u64) -> u64:
    end = load_word(w, 0)
    abort_at = (end + 7) & 0xfffffffffffffff8
    path = abort_at + 16
    description = path + 16
    strings = description + 16
    symbols = (strings + STRING_SIZE + 7) & 0xfffffffffffffff8
    rel = symbols + 10 * 24
    size = load_word(w, 24) * 24
    table = rel + size
    store_word(o, 0, 0x10102464c457f)
    store_word(o, 16, 1 | (183 << 16) | (1 << 32))
    store_word(o, 40, table)
    store_word(o, 48, 64 << 32)
    store_word(o, 56, (64 << 16) | (11 << 32) | (1 << 48))
    put32(o, abort_at, 0xd2800000 | (86 << 5))
    put32(o, abort_at + 4, 0xd2800000 | (94 << 5) | 8)
    put32(o, abort_at + 8, 0xd4000001)
    put32(o, abort_at + 12, 0xd4200000)
    strings_and_path(o, path)
    symbols_at(o, symbols, end - 64, load_word(w, SET_LABEL) - 65)
    i = 0
    while i < size:
        store_word(o, rel + i, load_word(w, 5184 + i))
        i = i + 8
    section(o, table, 1, STRTAB, 3, 0, strings, STRING_SIZE, 0, 1, 0)
    section(o, table, 2, TEXT, 1, 6, 64, end - 64, 0, 4, 0)
    section(o, table, 3, RELA, 4, 64, rel, size, 10 | (2 << 32), 8, 24)
    section(o, table, 4, UNLIKELY, 1, 6, abort_at, 16, 0, 4, 0)
    section(o, table, 5, BSS, 8, 3, path, memory, 0, 8, 0)
    section(o, table, 6, RODATA, 1, 50, path, 16, 0, 1, 1)
    section(o, table, 7, COMMENT, 1, 48, description, 16, 0, 1, 1)
    section(o, table, 8, STACK, 1, 0, strings, 0, 0, 1, 0)
    section(o, table, 9, ADDRSIG, 0x6fff4c03, 0x80000000, strings, 0, 10, 1, 0)
    section(o, table, 10, SYMTAB, 2, 0, symbols, 240, 1 | (2 << 32), 8, 24)
    return table + 704

def symbols_at(o:mutbuf, symbols:u64, end:u64, setter:u64) -> u64:
    symbol(o, symbols, 1, PATH, 1, 6, 0, 16)
    symbol(o, symbols, 2, MAIN, 18, 2, 0, setter)
    symbol(o, symbols, 3, CONTEXT, 17, 5, 0, 8)
    symbol(o, symbols, 4, ABORT, 18, 4, 0, 16)
    symbol(o, symbols, 5, MEMSET, 18, 2, setter, end - setter)
    symbol(o, symbols, 6, LEAF, 16, 0, 0, 0)
    symbol(o, symbols, 7, TARGET, 16, 0, 0, 0)
    symbol(o, symbols, 8, BEGIN, 16, 0, 0, 0)
    symbol(o, symbols, 9, END, 16, 0, 0, 0)
    return 0

def symbol(o:mutbuf, at:u64, index:u64, name:u64, info:u64, section:u64, offset:u64, size:u64) -> u64:
    pos = at + index * 24
    store_word(o, pos, name | (info << 32) | (section << 48))
    store_word(o, pos + 8, offset)
    store_word(o, pos + 16, size)
    return 0

def section(o:mutbuf, at:u64, index:u64, name:u64, kind:u64, flags:u64, begin:u64, extent:u64, links:u64, align:u64, stride:u64) -> u64:
    pos = at + index * 64
    store_word(o, pos, name | (kind << 32))
    store_word(o, pos + 8, flags)
    store_word(o, pos + 24, begin)
    store_word(o, pos + 32, extent)
    store_word(o, pos + 40, links)
    store_word(o, pos + 48, align)
    store_word(o, pos + 56, stride)
    return 0

def strings_and_path(o:mutbuf, at:u64) -> u64:
'''

FIELDS = {
    "STRTAB": ".strtab", "TEXT": ".text", "RELA": ".rela.text", "UNLIKELY": ".text.unlikely.",
    "BSS": ".bss", "RODATA": ".rodata.str1.1", "COMMENT": ".comment", "STACK": ".note.GNU-stack",
    "ADDRSIG": ".llvm_addrsig", "SYMTAB": ".symtab", "PATH": "mapping_file", "MAIN": "observer_main",
    "CONTEXT": "observer_context", "ABORT": "abort", "MEMSET": "memset", "LEAF": "observe_leaf",
    "TARGET": "f0", "BEGIN": "__hia_begin", "END": "__hia_end",
}

EXTERNAL = r'''    elif kind == 23 or kind == 24:
        record(w, a >> 8, choose(kind == 23, 275, 277), ((a & 255) << 16) | b)
        word = choose(kind == 23, 0x90000000, 0x91000000 | (d << 5)) | d
    elif kind == 25:
        record(w, a >> 8, 283, 0)
        word = 0x94000000
'''


def assemble(profile, rows, labels):
    tags = profile.TAGS + ("page", "low", "external")
    calls = []
    for op, d, a, b in rows:
        if op in ("jump", "call", "label"):
            d = labels.index(d)
        if op in ("page", "low", "external"):
            a, b = (a << 8) | (b >> 16), b & 65535
        fields = (tags.index(op), d, a, b)
        need(all(isinstance(v, int) and 0 <= v < 65536 for v in fields), "instruction operands")
        word = sum(v << (16 * i) for i, v in enumerate(reversed(fields)))
        calls.append(f"    ins(o, w, {word})")
    code = "def runtime(o:mutbuf, w:mutbuf) -> u64:\n"
    bodies = []
    for i in range(0, len(calls), 48):
        code += f"    body{i}(o, w)\n"
        bodies.extend([f"def body{i}(o:mutbuf, w:mutbuf) -> u64:", *calls[i:i+48], "    return 0"])
    return code + "    return 0\n" + "\n".join(bodies)


def generate(root):
    profile = import_profile(root)
    rows = statements(profile)
    labels = [d for op, d, _, _ in rows if op == "label"]
    need(len(labels) == len(set(labels)) <= 128, "labels")
    names = ("\0" + "\0".join(FIELDS.values()) + "\0").encode()
    strings = b"/proc/self/maps\0" + b"\0HIA ARM64 v1".ljust(16, b"\0") + names
    values = {key: names.index(value.encode() + b"\0") for key, value in FIELDS.items()}
    values.update(STRING_SIZE=len(names), SET_LABEL=64+8*labels.index("memset"),
                  MAGIC_RT=int.from_bytes(b"HIA64RT1", "little"), BSS_SIZE=BSS_SIZE)
    source = re.sub(r"\b[A-Z_]+\b", lambda m: str(values.get(m[0], m[0])), MAIN)
    for i in range(0, len(strings), 8):
        source += f"    store_word(o, at + {i}, {int.from_bytes(strings[i:i+8], 'little')})\n"
    source += "    return 0\n"
    # Reuse the existing local-label patcher with tighter private limits.
    original = profile.author.SOURCE
    start = original.index("def emit(")
    patcher = original[start:original.index("def load(", start)]
    for a, b in (("133000", "64"), ("270000", "1088"), ("270008", "1096"), ("n >= 40000:", "n >= 256:")):
        need(a in patcher, "label table drift")
        patcher = patcher.replace(a, b)
    anchor = "    else:\n        store_word(w, 858120, INVALID)"
    need(profile.ASSEMBLE.count(anchor) == 1, "assembler drift")
    source += patcher + profile.ASSEMBLE.replace(anchor, EXTERNAL + anchor.replace("858120", "8"))
    source += "\n" + assemble(profile, rows, labels)
    return profile.author.source(text=source, module="native64_runtime")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path, required=True)
    sys.stdout.buffer.write(generate(cli.parse_args().root.resolve(strict=True)))
