# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Author the build-time HIA packer. Component pins belong to build.sh."""
from pathlib import Path
import sys

PROGRAM = """
def pack(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s) != 3145728 or length(o) < 4194304 or length(w) < 4194304:
        return INVALID
    if load_word(s,0) != 0x10102464c457f or load_word(s,24) != 0x2000f0:
        return INVALID
    if load_word(s,96) != 0x2b4a00 or load_word(s,128) != 2883584 or load_word(s,160) != 0xd60000:
        return INVALID
    if component(s,2883584,70884) != 1 or component(s,3014656,104792) != 1:
        return INVALID
    first = 8364
    second = first+0x2b4a00-8192
    third = second+70884-8192
    end = third+104792-8192
    total = (end+65535) & 4294901760
    if total > 3145728:
        return INVALID
    transfer(s,o,0,0,8192)
    transfer(s,o,8192,first,0x2b4a00-8192)
    transfer(s,o,2883584+8192,second,70884-8192)
    transfer(s,o,3014656+8192,third,104792-8192)
    store_word(o,96,end)
    store_word(o,104,end)
    store_word(o,128,total)
    store_word(o,160,0x1200000)
    word(o,8192,0xa9bb7bfd)
    word(o,8196,0xa90107e0)
    word(o,8200,0xa9020fe2)
    word(o,8204,0xa90317e4)
    word(o,8208,0xf900009f)
    branch(o,8212,second)
    word(o,8216,0x34000440)
    word(o,8220,0x7104001f)
    word(o,8224,0x54000423)
    word(o,8228,0x7118001f)
    word(o,8232,0x540003c2)
    word(o,8236,0x53087c06)
    word(o,8240,0x12001c07)
    word(o,8244,0xf90023e6)
    word(o,8248,0xa94107e0)
    word(o,8252,0x8b070000)
    word(o,8256,0xcb070021)
    word(o,8260,0xa9420fe2)
    word(o,8264,0xa94317e4)
    word(o,8268,0x710004df)
    word(o,8272,0x54000040)
    word(o,8276,0xd2a02602)
    branch(o,8280,first)
    word(o,8284,0x34000220)
    word(o,8288,0x7144001f)
    word(o,8292,0x540001e8)
    word(o,8296,0xf94023e6)
    word(o,8300,0x710004df)
    word(o,8304,0x540001a0)
    word(o,8308,0x2a0003e1)
    word(o,8312,0xd2a02600)
    word(o,8316,0xa9420fe2)
    word(o,8320,0xa94317e4)
    word(o,8324,0xf9000086)
    word(o,8328,0x710014df)
    word(o,8332,0x54000060)
    branch(o,8336,second)
    word(o,8340,0x14000004)
    branch(o,8344,third)
    word(o,8348,0x14000002)
    word(o,8352,0x12800020)
    word(o,8356,0xa8c57bfd)
    word(o,8360,0xd65f03c0)
    return total

def component(s:readbuf,offset:u64,used:u64) -> u64:
    if load_word(s,offset) != 0x10102464c457f or load_word(s,offset+24) != 0x4000f0:
        return 0
    if load_word(s,offset+96) != used or load_word(s,offset+128) != 131072:
        return 0
    if load_word(s,offset+160) != 0xb40000:
        return 0
    if load_word(s,offset+8192) != 0x910003fda9bf7bfd:
        return 0
    return 1

def transfer(s:readbuf,o:mutbuf,src:u64,dst:u64,n:u64) -> u64:
    i = 0
    while i+8 <= n:
        store_word(o,dst+i,load_word(s,src+i))
        i = i+8
    while i < n:
        store(o,dst+i,byte(s,src+i))
        i = i+1
    return 1

def word(o:mutbuf,p:u64,v:u64) -> u64:
    store(o,p,v)
    store(o,p+1,v >> 8)
    store(o,p+2,v >> 16)
    store(o,p+3,v >> 24)
    return 1

def branch(o:mutbuf,site:u64,dest:u64) -> u64:
    return word(o,site,0x94000000 | ((dest-site) >> 2))
"""


def source(root):
    sys.path[:0] = [str(root/"experiments/hia_a64_self"), str(root)]
    from author import source as render
    return render(text=PROGRAM, module="selfhost_exec")


if __name__ == "__main__":
    sys.stdout.buffer.write(source(Path(sys.argv[1]).resolve(strict=True)))
