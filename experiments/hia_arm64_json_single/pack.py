# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Build the HIA packer used only on six validated tools, in a known order."""
import sys

PROGRAM = r'''
def pack(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s) > 3145728 or length(o) < 4194304 or length(w) < 4194304:
        return INVALID
    offset = 0
    cursor = 8432
    i = 0
    while i < 6:
        if length(s)-offset < 8192:
            return INVALID
        if load_word(s,offset) != 0x10102464c457f or load_word(s,offset+16) != 0x100b70002:
            return INVALID
        if load_word(s,offset+24) != 0x4000f0 or load_word(s,offset+80) != 0x400000:
            return INVALID
        used = load_word(s,offset+96)
        if used < 8208 or used > 794624 or (used & 3) != 0:
            return INVALID
        size = (used+65535) & 18446744073709486080
        if size > length(s)-offset or load_word(s,offset+128) != size:
            return INVALID
        if load_word(s,offset+160) != 0xb40000:
            return INVALID
        if load_word(s,offset+8192) != 0x910003fda9bf7bfd:
            return INVALID
        store_word(w,i*8,cursor)
        transfer(s,o,offset+8192,cursor,used-8192)
        cursor = cursor+used-8192
        offset = offset+size
        i = i+1
    total = (cursor+65535) & 18446744073709486080
    if offset != length(s) or total > 3145728:
        return INVALID
    transfer(s,o,0,0,8192)
    store_word(o,24,0x2000f0)
    store_word(o,80,0x200000)
    store_word(o,88,0x200000)
    store_word(o,96,cursor)
    store_word(o,104,cursor)
    store_word(o,128,total)
    store_word(o,160,0xd60000)
    if fix_base(o,1384,9) == 0 or fix_base(o,2656,25) == 0 or fix_base(o,2664,9) == 0:
        return INVALID
    bridge(o,w)
    return total

def transfer(s:readbuf,o:mutbuf,start:u64,dst:u64,size:u64) -> u64:
    index = 0
    while index+8 <= size:
        store_word(o,dst+index,load_word(s,start+index))
        index = index+8
    while index < size:
        store(o,dst+index,byte(s,start+index))
        index = index+1
    return 1

def fix_base(o:mutbuf,at:u64,reg:u64) -> u64:
    if (load_word(o,at) & 4294967295) != 0xf2a00800+reg:
        return 0
    word(o,at,0xf2a00400+reg)
    return 1

def word(o:mutbuf,at:u64,value:u64) -> u64:
    store(o,at,value)
    store(o,at+1,value >> 8)
    store(o,at+2,value >> 16)
    store(o,at+3,value >> 24)
    return 1

def call_to(o:mutbuf,w:mutbuf,at:u64,index:u64) -> u64:
    return word(o,at,0x94000000 | ((load_word(w,index*8)-at) >> 2))

def bridge(o:mutbuf,w:mutbuf) -> u64:
    word(o,8192,0xa9bc7bfd)
    word(o,8196,0xa90107e0)
    word(o,8200,0xa9020fe2)
    word(o,8204,0xa90317e4)
    call_to(o,w,8208,0)
    word(o,8212,0x7100041f)
    word(o,8216,0x540002e0)
    word(o,8220,0x7100081f)
    word(o,8224,0x54000060)
    word(o,8228,0x71000c1f)
    word(o,8232,0x54000541)
    word(o,8236,0x2a0003e6)
    word(o,8240,0xa94107e0)
    word(o,8244,0xd2a02082)
    word(o,8248,0xd2a00203)
    word(o,8252,0xa94317e4)
    word(o,8256,0x710008df)
    word(o,8260,0x54000061)
    call_to(o,w,8264,1)
    word(o,8268,0x14000002)
    call_to(o,w,8272,2)
    word(o,8276,0x340003e0)
    word(o,8280,0x7141001f)
    word(o,8284,0x540003a8)
    word(o,8288,0x2a0003e1)
    word(o,8292,0xd2a02080)
    word(o,8296,0xa90107e0)
    word(o,8300,0xf9401be9)
    word(o,8304,0x9400001b)
    word(o,8308,0xa94107e0)
    word(o,8312,0xa9420fe2)
    word(o,8316,0xa94317e4)
    call_to(o,w,8320,3)
    word(o,8324,0x35000260)
    word(o,8328,0xf94013e9)
    word(o,8332,0x94000014)
    word(o,8336,0xf9401be9)
    word(o,8340,0x94000012)
    word(o,8344,0xa94107e0)
    word(o,8348,0xd2a022a2)
    word(o,8352,0xd2a00203)
    word(o,8356,0xa94317e4)
    call_to(o,w,8360,4)
    word(o,8364,0x34000120)
    word(o,8368,0xb9401be1)
    word(o,8372,0x6b01001f)
    word(o,8376,0x540000c1)
    word(o,8380,0xd2a022a0)
    word(o,8384,0xa9420fe2)
    word(o,8388,0xa94317e4)
    call_to(o,w,8392,5)
    word(o,8396,0x14000002)
    word(o,8400,0x12800020)
    word(o,8404,0xa8c47bfd)
    word(o,8408,0xd65f03c0)
    word(o,8412,0xd2a0080a)
    word(o,8416,0xf800853f)
    word(o,8420,0xf100214a)
    word(o,8424,0x54ffffc1)
    word(o,8428,0xd65f03c0)
    return 1
'''


def source(root):
    sys.path.insert(0,str(root/"experiments/hia_a64_self"))
    from author import source as render
    return render(text=PROGRAM, module="selfhost_exec")
