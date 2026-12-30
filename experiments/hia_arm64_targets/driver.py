# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Author the HIA target parser and the mobile ELF/Mach-O back end."""
from pathlib import Path
import sys

TARGETS = ("aarch64-unknown-linux-gnu", "aarch64-linux-android", "arm64-apple-macos13",
           "arm64-apple-ios16.0", "aarch64-pc-windows-msvc")


def listing():
    raw = "".join(t+"\n" for t in TARGETS).encode()
    result = ["    if n == 8 and load_word(s,0) == 0x0a73746567726174:"]
    for i in range(0, len(raw), 8):
        result.append(f"        store_word(o,{i},{int.from_bytes(raw[i:i+8], 'little')})")
    result.append(f"        return {len(raw)}")
    for mode, target in enumerate(TARGETS, 1):
        raw = (target+"\n").encode()
        size = len(raw)
        checks = [f"n > {size}"]
        for i in sorted(set(list(range(0, size-7, 8)) + [size-8])):
            checks.append(f"load_word(s,{i}) == {int.from_bytes(raw[i:i+8], 'little')}")
        result.append(f"    if {' and '.join(checks)}:")
        result.append(f"        return {mode*256+size}")
    return "\n".join(result)+"\n    return INVALID\n"


PROGRAM = """
def main(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    n = length(s)
    if n < 8 or n > 1048576 or length(o) != 4194304 or length(w) != 4194304:
        return INVALID
    mode = load_word(w,0)
    if mode == 0:
        return query(s,o,n)
    if mode < 2 or mode > 4 or n < 400:
        return INVALID
    if load_word(s,0) != 0x10102464c457f or load_word(s,16) != 0x100b70001:
        return INVALID
    sh = load_word(s,40)
    if sh < 80 or sh != n-320:
        return INVALID
    size = load_word(s,sh+96)
    sym = load_word(s,sh+152)
    used = load_word(s,sh+160)
    names = load_word(s,sh+216)
    if size < 16 or size > sh-64 or (size & 3) != 0:
        return INVALID
    if load_word(s,sh+88) != 64 or sym < 64+size or sym > sh:
        return INVALID
    if used < 48 or used > 24576 or used > sh-sym or names != sym+used or names >= sh:
        return INVALID
    start = choose(mode == 2,64,320)
    end = code(s,o,w,size,start)
    if end < 16 or end > 1048576:
        return INVALID
    if calls(s,o,w,size,start) != 1:
        return INVALID
    if mode == 2:
        return android(s,o,w,size,end,sym,used,sh)
    return apple(s,o,w,size,end,sym,names,mode)

def query(s:readbuf,o:mutbuf,n:u64) -> u64:
LISTING

def word(o:mutbuf,p:u64,v:u64) -> u64:
    store(o,p,v)
    store(o,p+1,v >> 8)
    store(o,p+2,v >> 16)
    store(o,p+3,v >> 24)
    return 1

def code(s:readbuf,o:mutbuf,w:mutbuf,size:u64,start:u64) -> u64:
    kind = choose((load_word(s,64) & 4294967295) == 0xa9bf7bfd,1,2)
    pos = 0
    dest = 0
    while pos < size:
        pair = load_word(s,pos+64)
        value = pair & 4294967295
        store_word(w,pos*2,dest)
        if pair == 0xf90003fed14007ff:
            if kind != 2:
                return 0
            while pos < size and load_word(s,pos+64) == 0xf90003fed14007ff:
                store_word(o,start+dest,0xa9007bfdd14007ff)
                dest = dest+8
                pos = pos+8
            store_word(o,start+dest,0x910003fd)
            dest = dest+4
        elif pair == 0xd2800bc8d2800ac0:
            if kind != 1 or pos < 4 or (load_word(s,pos+72) & 4294967295) != 0xd4000001:
                return 0
            if (load_word(s,pos+60) & 0xfffffff0) != 0x54000080:
                return 0
            store_word(o,start+dest,0xd4200ac0d4200ac0)
            store_word(o,start+dest+8,0xd4200ac0)
            pos = pos+12
            dest = dest+12
        else:
            if (value & 0xffe0001f) == 0xd4000001:
                return 0
            if kind == 2 and value == 0xf94003fe:
                value = 0xa9407bfd
            store_word(o,start+dest,value)
            pos = pos+4
            dest = dest+4
    if pos != size:
        return 0
    store_word(w,size*2,dest)
    return dest

def calls(s:readbuf,o:mutbuf,w:mutbuf,size:u64,start:u64) -> u64:
    pos = 0
    while pos < size:
        value = load_word(s,64+pos) & 4294967295
        if (value >> 26) == 37:
            original = (pos+(value << 2)) & 268435455
            if original >= size:
                return 0
            entry = load_word(s,64+original)
            if entry != 0x910003fda9bf7bfd and entry != 0xf90003fed14007ff:
                return 0
            at = load_word(w,pos*2)
            disp = (load_word(w,original*2)-at) >> 2
            word(o,start+at,0x94000000 | (disp & 67108863))
        pos = pos+4
    return 1

def android(s:readbuf,o:mutbuf,w:mutbuf,size:u64,end:u64,sym:u64,used:u64,sh:u64) -> u64:
    after = (64+end+7) & 4294967288
    delta = after-sym
    n = length(s)
    if after < sym or n+delta > 1048576:
        return INVALID
    p = 0
    while p < 64:
        store_word(o,p,load_word(s,p))
        p = p+8
    p = sym
    while p < n:
        store_word(o,p+delta,load_word(s,p))
        p = p+8
    store_word(o,40,sh+delta)
    store_word(o,sh+delta+96,end)
    p = sh+152
    while p < n:
        store_word(o,p+delta,load_word(s,p)+delta)
        p = p+64
    p = sym+24
    while p < sym+used:
        addr = load_word(s,p+8)
        extent = load_word(s,p+16)
        if addr >= size or extent > size-addr:
            return INVALID
        value = load_word(w,addr*2)
        store_word(o,p+delta+8,value)
        store_word(o,p+delta+16,load_word(w,(addr+extent)*2)-value)
        p = p+24
    if p != sym+used:
        return INVALID
    return n+delta

def apple(s:readbuf,o:mutbuf,w:mutbuf,size:u64,end:u64,sym:u64,names:u64,mode:u64) -> u64:
    table = (320+end+7) & 4294967288
    p = sym+24
    strings = table
    while p < names:
        strings = strings+16
        p = p+24
    if p != names:
        return INVALID
    count = (strings-table) >> 4
    loc = 0
    cur = strings+1
    dst = table
    p = sym+24
    while p < names:
        addr = load_word(s,p+8)
        info = byte(s,p+4)
        if addr >= size or (info != 2 and info != 18):
            return INVALID
        if info == 2:
            loc = loc+1
        attr = choose(info == 2,14,15)
        store_word(o,dst,(cur-strings) | (attr << 32) | (1 << 40))
        store_word(o,dst+8,load_word(w,addr*2))
        store(o,cur,95)
        cur = cur+1
        j = names+(load_word(s,p) & 4294967295)
        origin = j
        while j < length(s) and byte(s,j) != 0:
            if j-origin >= 255:
                return INVALID
            store(o,cur,byte(s,j))
            cur = cur+1
            j = j+1
        if j == origin or j >= length(s):
            return INVALID
        cur = cur+1
        dst = dst+16
        p = p+24
    used = (cur+7) & 4294967288
    if used > 1048576:
        return INVALID
    store_word(o,0,0x0100000cfeedfacf)
    store_word(o,8,1 << 32)
    store_word(o,16,4 | (280 << 32))
    store_word(o,32,25 | (152 << 32))
    store_word(o,64,end)
    store_word(o,72,320)
    store_word(o,80,end)
    store_word(o,88,7 | (7 << 32))
    store_word(o,96,1)
    store_word(o,104,0x747865745f5f)
    store_word(o,120,0x545845545f5f)
    store_word(o,144,end)
    store_word(o,152,320 | (4 << 32))
    store_word(o,160,table)
    store_word(o,168,0x80000400)
    store_word(o,184,50 | (24 << 32))
    store_word(o,192,choose(mode == 3,1 | (13 << 48),2 | (16 << 48)))
    store_word(o,208,2 | (24 << 32))
    store_word(o,216,table | (count << 32))
    store_word(o,224,strings | ((used-strings) << 32))
    store_word(o,232,11 | (80 << 32))
    store_word(o,240,loc << 32)
    store_word(o,248,loc | ((count-loc) << 32))
    store_word(o,256,count)
    return used
"""


def source(root):
    sys.path[:0] = [str(root/"experiments/hia_a64_self"), str(root)]
    from author import source as render
    return render(text=PROGRAM.replace("LISTING", listing()), module="selfhost_exec")


if __name__ == "__main__":
    sys.stdout.buffer.write(source(Path(sys.argv[1]).resolve(strict=True)))
