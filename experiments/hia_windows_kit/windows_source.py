"""Author a bounded HIA x64 and ARM64 Windows COFF object and indexed library emitter."""
from __future__ import annotations

import ast
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE),str(HERE.parent/"hia_a64_leaf")]
import leaf_source as leaf
from leaf_source import ex, src, need


def reader():
    source = leaf.FOLD.split("    size = registers")[0]
    for before,after in [
        ("    m = length(s)","""    if length(s) < 16:
        return INVALID
    machine = load_word(s, 0)
    mode = load_word(s, 8)
    if (machine != 0x8664 and machine != 0xaa64) or mode > 1:
        return INVALID
    m = length(s) - 16"""),
        ("byte(s, 0)","byte(s, 16)"),
        ("load_word(s, m - 8)","load_word(s, m + 8)"),
        ("byte(s, i * 2 - 1)","byte(s, i * 2 + 15)"),
        ("byte(s, i * 2)","byte(s, i * 2 + 16)"),
    ]:
        need(source.count(before)==1,"plan reader anchor")
        source = source.replace(before,after)
    return source


EMIT = """
    size = 0
    if machine == 0x8664:
        size = x64(w, n)
    else:
        size = registers(w, n)
    fill_range(o, 0, 1024, 0)
    at = choose(mode == 1, 226, 0)
    total = coff(o, w, at, size, machine)
    if mode == 0:
        return total
    return archive(o, total)

def x64(w:mutbuf, n:u64) -> u64:
    obj_put(w, 71, 0xc889, 2)
    i = 1
    pos = 73
    while i < n:
        op = choose(byte(w, i) == 43, 1, 41)
        if i < 4:
            if i > 1:
                store(w, pos, 68)
                pos = pos + 1
            store(w, pos, op)
            store(w, pos + 1, choose(i == 1, 208, choose(i == 2, 192, 200)))
            pos = pos + 2
        else:
            store(w, pos, op + 1)
            obj_put(w, pos + 1, 0x2444, 2)
            store(w, pos + 3, 8 * (i + 1))
            pos = pos + 4
        i = i + 1
    obj_put(w, pos, 0xc3c0b60f, 4)
    return pos - 67

def coff(o:mutbuf, w:mutbuf, at:u64, size:u64, machine:u64) -> u64:
    obj_put(o, at, machine | 65536, 4)
    obj_put(o, at + 8, size + 60, 4)
    store(o, at + 12, 1)
    store_word(o, at + 20, 0x747865742e)
    obj_put(o, at + 36, size, 4)
    store(o, at + 40, 60)
    obj_put(o, at + 56, 0x60500020, 4)
    i = 0
    while i < size:
        store(o, at + 60 + i, byte(w, 71 + i))
        i = i + 1
    sym = at + 60 + size
    store_word(o, sym, 0x656e69626d6f63)
    store(o, sym + 12, 1)
    store(o, sym + 14, 32)
    store(o, sym + 16, 2)
    store(o, sym + 18, 4)
    return size + 82

def archive(o:mutbuf, total:u64) -> u64:
    archive_constants(o)
    pos = 214
    amount = total
    if total >= 100:
        store(o, pos, 49)
        pos = pos + 1
        amount = amount - 100
    tens = 0
    while amount >= 10:
        amount = amount - 10
        tens = tens + 1
    store(o, pos, tens + 48)
    store(o, pos + 1, amount + 48)
    if (total & 1) == 1:
        store(o, 226 + total, 10)
    return 226 + total + (total & 1)
"""


def constants():
    def header(name,mode,size):
        return f"{name:<16}0           0     0     {mode:<8}{size:<10}".encode()+bytes((96,10))
    # COFF ar convention. First linker member uses big-endian integers.
    # The second is little-endian, with a one-based 16-bit index.
    data = b"!<arch>\n"+header("/",0,16)+bytes.fromhex("00000001 000000a6")+b"combine\0"
    data += header("/",0,22)+bytes.fromhex("01000000 a6000000 01000000 0100")+b"combine\0"
    data += header("combine.obj/",644,"")
    need(len(data)==226 and data[166:178]==b"combine.obj/" and data[214:224]==b" "*10,
         "COFF archive prefix")
    lines = ["def archive_constants(o:mutbuf) -> u64:"]
    for pos in range(0,len(data),8):
        word = int.from_bytes(data[pos:pos+8],"little")
        size = min(8,len(data)-pos)
        lines.append(f"    obj_put(o, {pos}, {word}, {size})")
    return "\n".join(lines+["    return 0",""])


def assembly():
    text = ex.container.SOURCE.replace("put(o, 8 + at, value, size)","put(o, at, value, size)")
    registers = leaf.COMMON.split("def package(")[0]
    nodes = [*ast.parse(reader()+EMIT+registers+constants()).body,*ex.helpers(text,{"put"},"obj_")]
    code = ast.unparse(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])))
    return src.compact(src.cold.author.source(text=code,module="selfhost_exec"))


if __name__=="__main__":
    sys.stdout.buffer.write(assembly())
