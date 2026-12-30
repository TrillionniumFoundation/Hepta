# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Author the HIA entry controllers and their stage-zero Mach-O binder."""
from pathlib import Path
import sys

HOST=[("route","darwin","s","w"),("compile","compiler","s","w"),
      ("direct","compiler","s","o"),("join","join","w","o"),
      ("metadata","darwin","w","w")]
MODES="route frontend flow buffer mutable win xreg areg wreg xcheck acheck guide rollback wbuf wmut wback".split()
CROSS=[("send_"+n,n,"s" if i==0 else "w","w" if i<2 else "o") for i,n in enumerate(MODES)]


def stubs(names):
    result=""
    for i,(name,*_) in enumerate(names):
        result+=f"""
def {name}(s:readbuf, o:mutbuf, w:mutbuf, at:u64, n:u64, dest:u64) -> u64:
    return {0xb000+i}
"""
    return result


HOST_ENTRY="""
def main(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    n = length(s)
    if n < 8 or n > 8388608 or length(o) != 14680064 or length(w) != 6291456:
        return INVALID
    tag = load_word(s, 0)
    if tag == RUNHOST or tag == RUNCROSS:
        if n < 16 or n > 1048584:
            return INVALID
        size = compile(s, o, w, 8, n - 8, 2097152)
        if size == 0 or size > 1048576:
            return INVALID
        return bind_image(o, w, tag, 2097152, size)
    mode = route(s, o, w, 0, n, 1048576)
    if mode != 1 and mode != 3 and mode != 16 and mode != 35 and mode != 48:
        return INVALID
    count = mode
    start = 8192
    if mode > 32:
        count = mode - 32
        start = 320
    cursor = start
    store_word(w, 1048832, META)
    i = 0
    while i < count:
        at = load_word(w, 1048576 + 16 * i)
        size = load_word(w, 1048584 + 16 * i)
        if at > n or size > n - at or size > 1048576:
            return INVALID
        fill_range(w, 0, 1048576, 0)
        if count == 1:
            size = direct(s, o, w, at, size, 0)
            if size == 0 or size > 1048576:
                return INVALID
            return size
        fill_range(w, 2097152, 1048576, 0)
        used = compile(s, o, w, at, size, 2097152)
        if used == 0 or used > 1048576 or cursor > 13631488:
            return INVALID
        extent = join(s, o, w, 2097152, used, cursor)
        if extent == 0 or extent > 786432 or (extent & 3) != 0:
            return INVALID
        store_word(w, 1048840 + 8 * i, extent)
        cursor = cursor + extent
        i = i + 1
    if mode > 32:
        used = metadata(s, o, w, 1048832, 8 + 8 * count, 3145728)
        if used < 320 or used > 1024 or used - 320 > 14680064 - cursor:
            return INVALID
        i = 0
        while i < 320:
            store_word(o, i, load_word(w, 3145728 + i))
            i = i + 8
        while i < used:
            store(o, cursor + i - 320, byte(w, 3145728 + i))
            i = i + 1
        return cursor + used - 320
    if join(s, o, w, 1048840, 8 * count, 0) != 8192:
        return INVALID
    total = load_word(o, 128)
    if total < cursor or total > 14680064:
        return INVALID
    return total
"""

CROSS_ENTRY="""
def main(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    n = length(s)
    if n >= 1048576 or length(o) != 14680064 or length(w) != 6291456:
        return INVALID
    k = send_route(s, o, w, 0, n, 3145728)
    if k < 16 or k > 1048576:
        return INVALID
    mode = load_word(w, 3145728)
    at = 3145744
    n = k - 16
    if mode == 0:
        i = 0
        while i < n:
            store(o, i, byte(w, at + i))
            i = i + 1
        return n
    if mode < 3 or mode > 16:
        return INVALID
    if mode <= 6 or mode >= 13:
        fill_range(w, 0, 1048576, 0)
        k = send_frontend(s, o, w, at, n, 4194312)
        if k == 0 or k > 1048576:
            return INVALID
        if mode == 6 or mode >= 14:
            at = 4194312
            n = k
        else:
            at = 4194304
            n = k + 8
            store_word(w, at, load_word(w, 3145736))
    fill_range(w, 0, 3145728, 0)
    k = 0
"""
for index,(name,*_) in enumerate(CROSS[2:]):
    CROSS_ENTRY+=f"    if mode == {index+3}:\n        k = {name}(s, o, w, at, n, 0)\n"
CROSS_ENTRY+="""
    if k == 0 or k > 1048576:
        return INVALID
    return k
"""

STAGE_ZERO="""
def main(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    n = length(s)
    if n < 16 or n > 1048576 or (n & 7) != 0:
        return INVALID
    if length(w) < 1048576 or length(o) < 1048576:
        return INVALID
    i = 8
    while i < n:
        store_word(w, i - 8, load_word(s, i))
        i = i + 8
    return bind_image(o, w, load_word(s, 0), 0, n - 8)
"""

BINDER="""
def bind_image(o:mutbuf, w:mutbuf, role:u64, src:u64, n:u64) -> u32:
    if role != RUNHOST and role != RUNCROSS:
        return INVALID
    if n < 8192 or n > 1048576 or (n & 7) != 0:
        return INVALID
    if load_word(w, src) != 0x10102464c457f:
        return INVALID
    end = load_word(w, src + 96)
    if end <= 8192 or end > n or (end & 3) != 0:
        return INVALID
    count = choose(role == RUNHOST, 5, 16)
    num = choose(role == RUNHOST, 3, 16)
    size = end - 8192
    if size <= 136 * count or size > 786432:
        return INVALID
    fill_range(o, 0, size + 2048, 0)
    header(o, size)
    rel = (size + 327) & 4294967288
    symbols = rel + 8 * count
    strings = symbols + (num + 1) * 16
    i = 0
    while i < size:
        store_word(o, 320 + i, load_word(w, src + 8192 + i))
        i = i + 8
    if (size & 7) != 0:
        store_word(o, size + 320, 0)
    first = 320 + size - 136 * count
    i = 0
    while i < count:
        at = first + 136 * i
        if marker(o, at, i) == 0:
            return INVALID
        abi(o, at)
        i = i + 1
    if role == RUNHOST:
        width = host_symbols(o, first, rel, symbols, strings)
    else:
        width = cross_symbols(o, first, rel, symbols, strings)
    store_word(o, 160, rel | (count << 32))
    store_word(o, 216, symbols | ((num + 1) << 32))
    store_word(o, 224, strings | (width << 32))
    store_word(o, 256, 1 | (num << 32))
    store_word(o, symbols, 1 | (15 << 32) | (1 << 40))
    return strings + width

def header(o:mutbuf, size:u64) -> u64:
    store_word(o, 0, 0x0100000cfeedfacf)
    store_word(o, 8, 1 << 32)
    store_word(o, 16, 4 | (280 << 32))
    store_word(o, 32, 25 | (152 << 32))
    store_word(o, 64, size)
    store_word(o, 72, 320)
    store_word(o, 80, size)
    store_word(o, 88, 7 | (7 << 32))
    store_word(o, 96, 1)
    store_word(o, 104, 0x747865745f5f)
    store_word(o, 120, 0x545845545f5f)
    store_word(o, 144, size)
    store_word(o, 152, 320 | (4 << 32))
    store_word(o, 168, 0x80000400)
    store_word(o, 184, 50 | (24 << 32))
    store_word(o, 192, 1 | (13 << 48))
    store_word(o, 208, 2 | (24 << 32))
    store_word(o, 232, 11 | (80 << 32))
    store_word(o, 248, 1 << 32)
    return 0
"""


def qwords(ops):
    return [a|(b<<32) for a,b in zip(ops[::2],ops[1::2],strict=True)]


def marker():
    words=[0xa9bf7bfd,0x910003fd,0xd14023ff]
    for i in range(6):
        words.extend([0xf9400009+i*2048,0xf940040a+i*2048,
                      0xf90203e9+i*2048,0xf90207ea+i*2048])
    words.extend([0xd2960009,0xf90233e9,0xf90237ff,0xf94233e0,
                  0x910003bf,0xa8c17bfd,0xd65f03c0])
    code=["def marker(o:mutbuf, at:u64, number:u64) -> u64:"]
    for i,word in enumerate(qwords(words)):
        shift=" + (number << 37)" if i==13 else ""
        code.extend([f"    if load_word(o, at + {8*i}) != {word}{shift}:","        return 0"])
    return "\n".join(code+["    return 1",""])


def template():
    # Preserve the HIA recursion budget in X16 across the component call.
    # Offsets 8, 12 and 36 are specialized by the relocation table writer.
    words=[0xa9bf7bf0,0xaa0003e8,0xa9401900,0xa9411d02,
           0xa9421504,0xf9401909,0xf9402101,0xf940290a,
           0xd2a00203,0xd2a0020b,0xeb06013f,0x54000208,
           0xcb0900c6,0xeb06003f,0x540001a8,0xeb07015f,
           0x54000168,0xcb0a00e7,0xeb07007f,0x54000108,
           0xeb05017f,0x540000c8,0x8b090000,0x8b0a0042,
           0xaa0b03e5,0x94000000,0x14000002,0x12800000,
           0xa8c17bf0,0xd65f03c0]+[0xd503201f]*4
    code=["def abi(o:mutbuf, at:u64) -> u64:"]
    for i,word in enumerate(qwords(words)):
        code.append(f"    store_word(o, at + {8*i}, {word})")
    return "\n".join(code+["    return 0",""])


def symbols(group,records):
    modules=sorted({r[1] for r in records})
    directory=b"\0_hia_entry\0"
    code=[f"def {group}_symbols(o:mutbuf, first:u64, rel:u64, syms:u64, names:u64) -> u64:"]
    for j,name in enumerate(modules):
        code.append(f"    store_word(o, syms + {16*(j+1)}, {len(directory)+(1<<32)})")
        directory+=b"_hia_"+name.encode()+bytes(1)
    for j in range(0,len(directory),8):
        value=int.from_bytes(directory[j:j+8],"little")
        code.append(f"    store_word(o, names + {j}, {value})")
    for i,(_,name,src,dest) in enumerate(records):
        src_word=0xa9401900+(0 if src=="s" else 2<<16)
        dst_word=0xa9401d02+((1 if dest=="o" else 2)<<16)
        value=src_word+(dst_word<<32)
        code.append(f"    store_word(o, first + {136*i+8}, {value})")
        if group=="cross" and i>=2:
            code.append(f"    store_word(o, first + {136*i+32}, {0xd2a00203+(0xd2a0060b<<32)})")
        reloc=0x2d000000+modules.index(name)+1
        addr=f"first - 320 + {136*i+100}"
        code.append(f"    store_word(o, rel + {8*(len(records)-1-i)}, ({addr}) | {reloc<<32})")
    return "\n".join(code+[f"    return {len(directory)}",""])


def generate(root,mode):
    sys.path[:0]=[str(root/"experiments/hia_a64_self"),str(root)]
    from author import source
    import re
    helpers=BINDER+marker()+template()+symbols("host",HOST)+symbols("cross",CROSS)
    text={"seed":STAGE_ZERO+helpers,"host":HOST_ENTRY+helpers+stubs(HOST),
          "cross":CROSS_ENTRY+stubs(CROSS)}[mode]
    constants={"RUNHOST":b"HIARUN01","RUNCROSS":b"HIARUN02","META":b"HIAMETA1"}
    for k,v in constants.items():
        text=re.sub(r"\b"+k+r"\b",str(int.from_bytes(v,"little")),text)
    return source(text=text,module="darwin_"+mode)


if __name__=="__main__":
    sys.stdout.buffer.write(generate(Path(sys.argv[1]).resolve(),sys.argv[2]))
