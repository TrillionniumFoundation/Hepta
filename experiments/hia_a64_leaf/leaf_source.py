"""Generate two opt-in HIA programs for a single explicit combine export."""
from __future__ import annotations
import ast
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/"hia_a64_export")]
import export_source as ex
from export_source import src, need

# Unrelocated bytes from caller.S. qualify_leaf.py checks the full source
# against the independent LLVM assembler, including all three relocations.
CALLER = tuple(int(x,16) for x in """
90000016 910002d6 aa1603f3 d2a00214 91000694 d2800000 aa1303e1 aa1403e2
d28007e8 d4000001 f100001f 5400072b 540000a0 8b000273 eb000294 54fffec1
14000034 cb160275 b4000655 f2400abf 54000601 aa1603f3 aa1603f4 910003f7
f2400eff 54000561 39401a66 710004df 54000508 39401e67 350004c7 cb0603e6
d378dcc6 39400260 39400661 39400a62 39400e63 39401264 39401665 aa060000
aa060021 aa060042 aa060063 aa060084 aa0600a5 94000000 910003f1 eb17023f
54000281 f103fc1f 54000248 38001680 91002273 f10022b5 54fffc81 cb160294
d2800020 aa1603e1 aa1403e2 d2800808 d4000001 f100001f 540000cd 8b0002d6
eb000294 54fffee1 d2800000 14000002 d2800040 d2800ba8 d4000001
""".split())

# Same ordinary object profile as hia_a64_export. Suppress its transport
# length field. Package the actual text at w[71:] and leave o[0:] as ELF.
def elf_helpers():
    text = ex.container.SOURCE.replace("8 + destination + at","destination + at").replace(
        "put(o, 8 + at, value, size)","put(o, at, value, size)")
    names = {"elf_size","elf","copy","field","section","section_names","put"}
    return ex.helpers(text,names,"obj_")


FOLD = """
def emit(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(o) < 1024 or length(w) < 1024:
        return NO_SPACE
    m = length(s)
    if m < 11 or m > 19 or (m & 1) == 0:
        return INVALID
    if byte(s, 0) != 97 or load_word(s, m - 8) != 0x656e69626d6f633a:
        return INVALID
    n = (m - 7) >> 1
    i = 1
    while i < n:
        sign = byte(s, i * 2 - 1)
        if byte(s, i * 2) != 97 + i or (sign != 43 and sign != 45):
            return INVALID
        store(w, i, sign)
        i = i + 1
    size = registers(w, n)
    return package(w, o, size)
"""

COMMON = """
def registers(w:mutbuf, n:u64) -> u64:
    i = 1
    while i < n:
        op = choose(byte(w, i) == 43, 0x8b000000, 0xcb000000)
        obj_put(w, 71 + (i - 1) * 4, op | (i << 16), 4)
        i = i + 1
    obj_put(w, 71 + (n - 1) * 4, 0x92401c00, 4)
    obj_put(w, 71 + n * 4, 0xd65f03c0, 4)
    return 4 * (n + 1)

def package(w:mutbuf, o:mutbuf, size:u64) -> u64:
    fill_range(o, 0, 1024, 0)
    obj_put(w, 64, 0x656e69626d6f63, 7)
    obj_elf(w, o, 7, size)
    return obj_elf_size(7, size)
"""

# Recover arity and signs only from bounded fields. Rebuild the unique
# accepted object for that pattern and demand byte identity including
# ELF metadata, all instructions, alignment padding and exact symbol.
LINK = """
def link(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(w) < 1024 or length(o) < 66160:
        return NO_SPACE
    m = length(s)
    if m < 696 or m > 1024 or (m & 7) != 0:
        return INVALID
    size = load_word(s, m - 352)
    n = 2
    while n <= 6 and size != (n + 1) * 4 and size != n * 56 + 4:
        n = n + 1
    if n > 6 or m != obj_elf_size(7, size):
        return INVALID
    small = choose(size < 32, 1, 0)
    i = 1
    while i < n:
        at = choose(small == 1, (i - 1) * 4, 12 + n * 20 + (i - 1) * 36 + 16)
        store(w, i, choose((byte(s, 67 + at) & 64) == 0, 43, 45))
        i = i + 1
    if small == 1:
        registers(w, n)
    else:
        ordinary(w, n)
    package(w, o, size)
    i = 0
    while i < m:
        if load_word(s, i) != load_word(o, i):
            return INVALID
        i = i + 8
    fill_range(o, 0, 66160, 0)
    begin = 240
    body = (begin + 284 + 15) & 0xfffffffffffffff0
    headers(o, body + size)
    launcher(o, begin, body, 0x500000)
    i = 0
    while i < size:
        store(o, body + i, byte(s, 64 + i))
        i = i + 1
    tables(o, begin, body, size)
    return 66160

def ordinary(w:mutbuf, n:u64) -> u64:
    obj_put(w, 71, 0xa9bf7bfd, 4)
    obj_put(w, 75, 0x910003fd, 4)
    obj_put(w, 79, 0xd10003ff | (n << 14), 4)
    i = 0
    at = 83
    while i < n:
        obj_put(w, at, 0xaa0003e9 | (i << 16), 4)
        obj_put(w, at + 4, 0xd3481d29, 4)
        obj_put(w, at + 8, 0xd378fd29, 4)
        obj_put(w, at + 12, 0xd10003b0 | ((i + 1) << 13), 4)
        obj_put(w, at + 16, 0xf9000209, 4)
        i = i + 1
        at = at + 20
    previous = 1
    i = 1
    while i < n:
        op = choose(byte(w, i) == 43, 0xab0a0129, 0xeb0a0129)
        obj_put(w, at, 0xd10003b0 | (previous << 13), 4)
        obj_put(w, at + 4, 0xf9400209, 4)
        obj_put(w, at + 8, 0xd10003b0 | ((i + 1) << 13), 4)
        obj_put(w, at + 12, 0xf940020a, 4)
        obj_put(w, at + 16, op, 4)
        obj_put(w, at + 20, 0xd3481d29, 4)
        obj_put(w, at + 24, 0xd378fd29, 4)
        previous = n + i
        obj_put(w, at + 28, 0xd10003b0 | (previous << 13), 4)
        obj_put(w, at + 32, 0xf9000209, 4)
        at = at + 36
        i = i + 1
    obj_put(w, at, 0xd10003b0 | (previous << 13), 4)
    obj_put(w, at + 4, 0xf9400200, 4)
    obj_put(w, at + 8, 0xd3481c00, 4)
    obj_put(w, at + 12, 0xd378fc00, 4)
    obj_put(w, at + 16, 0x910003bf, 4)
    obj_put(w, at + 20, 0xa8c17bfd, 4)
    obj_put(w, at + 24, 0xd65f03c0, 4)
    return at + 28 - 71

def headers(o:mutbuf, used:u64) -> u64:
    store_word(o, 0, 0x10102464c457f)
    store_word(o, 16, 0x100b70002)
    store_word(o, 24, 0x4000f0)
    store_word(o, 32, 64)
    store_word(o, 40, 65776)
    store_word(o, 48, 0x38004000000000)
    store_word(o, 56, 0x4000600400003)
    store_word(o, 64, 0x500000001)
    store_word(o, 80, 0x400000)
    store_word(o, 88, 0x400000)
    store_word(o, 96, used)
    store_word(o, 104, used)
    store_word(o, 112, 65536)
    store_word(o, 120, 0x600000001)
    store_word(o, 128, 65536)
    store_word(o, 136, 0x500000)
    store_word(o, 144, 0x500000)
    store_word(o, 160, 1048577)
    store_word(o, 168, 65536)
    store_word(o, 176, 0x66474e551)
    return 0

def tables(o:mutbuf, begin:u64, body:u64, size:u64) -> u64:
    first = 0x400000 + begin
    target = 0x400000 + body
    store_word(o, 65560, 0x1000000000001)
    store_word(o, 65568, first)
    store_word(o, 65584, 0x2000000000004)
    store_word(o, 65592, 0x500000)
    store_word(o, 65608, 0x2000000000009)
    store_word(o, 65616, 0x500000)
    store_word(o, 65632, 0x100000000000c)
    store_word(o, 65640, target)
    store_word(o, 65656, 0x100120000000f)
    store_word(o, 65664, first)
    store_word(o, 65672, 284)
    store_word(o, 65680, 0x1001200000016)
    store_word(o, 65688, target)
    store_word(o, 65696, size)
    strings(o)
    obj_section(o, 65840, 1, 1, 6, begin, body + size - begin, 0, 0, 16, 0)
    store_word(o, 65856, first)
    obj_section(o, 65904, 7, 8, 3, 65536, 1048577, 0, 0, 16, 0)
    store_word(o, 65920, 0x500000)
    obj_section(o, 65968, 12, 2, 0, 65536, 168, 5, 5, 8, 24)
    obj_section(o, 66032, 20, 3, 0, 65704, 38, 0, 0, 1, 0)
    obj_section(o, 66096, 30, 3, 0, 65742, 30, 0, 0, 1, 0)
    return 0
"""


def caller_source():
    need(len(CALLER)==71 and CALLER[45]==0x94000000,"CALL26 site")
    lines = ["def launcher(o:mutbuf, start:u64, body:u64, data:u64) -> u64:",
             "    pages = (data >> 12) - ((0x400000 + start) >> 12)"]
    fields = {
        0: "0x90000016 | ((pages & 3) << 29) | ((pages >> 2) << 5)",
        1: "0x910002d6 | ((data & 4095) << 10)",
        45: "0x94000000 | ((body - start - 180) >> 2)",
    }
    for i,word in enumerate(CALLER):
        lines.append(f"    obj_put(o, start + {4*i}, {fields.get(i,hex(word))}, 4)")
    lines += ["    return 0", "", "def strings(o:mutbuf) -> u64:"]
    table = (b"\0.text\0.bss\0.symtab\0.shstrtab\0.strtab\0"
             b"\0$x\0data\0$d\0$x\0_start\0combine\0")
    need(len(table)==68, "section and symbol spellings")
    for i in range(0,len(table),8):
        lines.append(f"    store_word(o, {65704+i}, {int.from_bytes(table[i:i+8],'little')})")
    return "\n".join(lines + ["    return 0", ""])


def assembly(mode):
    need(mode in ("object","link"),"explicit mode")
    entry = FOLD if mode == "object" else LINK + caller_source()
    nodes = [*ast.parse(entry + COMMON).body,*elf_helpers()]
    text = ast.unparse(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])))
    return src.compact(src.cold.author.source(text=text,module="selfhost_exec"))


if __name__ == "__main__":
    sys.stdout.buffer.write(assembly(sys.argv[1]))
