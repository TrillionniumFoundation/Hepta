# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Build the HIA packer used only on the validated tools, in a known order."""
import sys

PROGRAM = r'''
def pack(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s) > 3145728 or length(o) < 4194304 or length(w) < 4194304:
        return INVALID
    offset = 0
    cursor = 8560
    i = 0
    while i < 9:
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
        if load_word(s,offset+160) != choose(i == 7, 0x540000, 0xb40000):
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
    word(o,8212,0x7100141f)
    word(o,8216,0x540007e0)
    word(o,8220,0x7100101f)
    word(o,8224,0x54000600)
    word(o,8228,0x7100041f)
    word(o,8232,0x540002e0)
    word(o,8236,0x7100081f)
    word(o,8240,0x54000060)
    word(o,8244,0x71000c1f)
    word(o,8248,0x540008c1)
    word(o,8252,0x2a0003e6)
    word(o,8256,0xa94107e0)
    word(o,8260,0xd2a02082)
    word(o,8264,0xd2a00203)
    word(o,8268,0xa94317e4)
    word(o,8272,0x710008df)
    word(o,8276,0x54000061)
    call_to(o,w,8280,1)
    word(o,8284,0x14000002)
    call_to(o,w,8288,2)
    word(o,8292,0x34000760)
    word(o,8296,0x7141001f)
    word(o,8300,0x54000728)
    word(o,8304,0x2a0003e1)
    word(o,8308,0xd2a02080)
    word(o,8312,0xa90107e0)
    word(o,8316,0xf9401be9)
    word(o,8320,0x94000037)
    word(o,8324,0xa94107e0)
    word(o,8328,0xa9420fe2)
    word(o,8332,0xa94317e4)
    call_to(o,w,8336,3)
    word(o,8340,0x350005e0)
    word(o,8344,0xf94013e9)
    word(o,8348,0x94000030)
    word(o,8352,0xf9401be9)
    word(o,8356,0x9400002e)
    word(o,8360,0xa94107e0)
    word(o,8364,0xd2a022a2)
    word(o,8368,0xd2a00203)
    word(o,8372,0xa94317e4)
    call_to(o,w,8376,4)
    word(o,8380,0x340004a0)
    word(o,8384,0xb9401be1)
    word(o,8388,0x6b01001f)
    word(o,8392,0x54000441)
    word(o,8396,0xd2a022a0)
    word(o,8400,0xa9420fe2)
    word(o,8404,0xa94317e4)
    call_to(o,w,8408,5)
    word(o,8412,0x1400001e)
    word(o,8416,0xa94107e0)
    word(o,8420,0xd2a02082)
    word(o,8424,0xd2a00203)
    word(o,8428,0xa94317e4)
    call_to(o,w,8432,6)
    word(o,8436,0x340002e0)
    word(o,8440,0x7141001f)
    word(o,8444,0x540002a8)
    word(o,8448,0x2a0003e1)
    word(o,8452,0xd2a02080)
    word(o,8456,0xf9401be9)
    word(o,8460,0x94000014)
    word(o,8464,0x17fffff0)
    word(o,8468,0xa94107e0)
    word(o,8472,0xd2a02082)
    word(o,8476,0xd2a00203)
    word(o,8480,0xa94317e4)
    word(o,8484,0xaa0303e5)
    call_to(o,w,8488,7)
    word(o,8492,0x34000120)
    word(o,8496,0x7144001f)
    word(o,8500,0x540000e8)
    word(o,8504,0x2a0003e5)
    word(o,8508,0xd2a02084)
    word(o,8512,0xa94107e0)
    word(o,8516,0xa9420fe2)
    call_to(o,w,8520,8)
    word(o,8524,0x14000002)
    word(o,8528,0x12800020)
    word(o,8532,0xa8c47bfd)
    word(o,8536,0xd65f03c0)
    word(o,8540,0xd2a0080a)
    word(o,8544,0xf800853f)
    word(o,8548,0xf100214a)
    word(o,8552,0x54ffffc1)
    word(o,8556,0xd65f03c0)
    return 1
'''


def source(root):
    sys.path.insert(0,str(root/"experiments/hia_a64_self"))
    from author import source as render
    return render(text=PROGRAM, module="selfhost_exec")
