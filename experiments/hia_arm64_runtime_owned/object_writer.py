# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Author the dual output module. The trusted bootstrap path supplies a full scratch area."""
import sys

PROGRAM = r'''
def make(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(w) == 4194304:
        return pack(s,o,w)
    if length(o) != 4194304 or length(w) < 8192 or length(w) > 1048576:
        return INVALID
    end = load_word(w,96)
    if end < 8208 or end > length(w) or (end & 3) != 0:
        return INVALID
    if load_word(w,0) != 0x10102464c457f or load_word(w,24) != 0x4000f0:
        return INVALID
    if load_word(w,104) != end or load_word(w,128) != length(w):
        return INVALID
    text_end = end-8192+64
    syms = (text_end+7) & 18446744073709551608
    locals_count = 1
    p = 8192
    while p+8 <= end:
        v = load_word(w,p)
        if v == 0x910003fda9bf7bfd:
            if locals_count > 192:
                return INVALID
            store_word(o,syms+24*locals_count+8,p-8192)
            locals_count = locals_count+1
        if (p & 7) == 0:
            store_word(o,p-8192+64,v)
        p = p + 4
    if (end & 7) != 0:
        while p < end:
            store(o,p-8192+64,byte(w,p))
            p = p+1
    if locals_count < 2 or load_word(o,syms+32) != 0:
        return INVALID
    size = locals_count*24
    strings = syms+size
    cursor = strings+1
    p = 0
    index = 1
    while p+8 <= length(s):
        if (load_word(s,p) & 4294967295) == 0x206e660a:
            if index >= locals_count:
                return INVALID
            entry = syms+24*index
            store_word(o,entry,(cursor-strings) | (2 << 32) | (1 << 48))
            bound = end-8192
            if index+1 < locals_count:
                bound = load_word(o,entry+32)
            store_word(o,entry+16,bound-load_word(o,entry+8))
            first = p+4
            p = first
            while p < length(s) and byte(s,p) != 40:
                if p-first >= 64 or byte(s,p) <= 32:
                    return INVALID
                store(o,cursor,byte(s,p))
                cursor = cursor+1
                p = p+1
            if p == first or p == length(s):
                return INVALID
            cursor = cursor+1
            index = index+1
        p = p+1
    if index != locals_count:
        return INVALID
    section_names(o, cursor)
    table = (cursor + 33 + 7) & 18446744073709551608
    store_word(o, 0, 0x10102464c457f)
    store_word(o, 16, 0x100b70001)
    store_word(o, 40, table)
    store_word(o, 48, 64 << 32)
    store_word(o, 56, 0x0004000500400000)
    section(o, table+64, 1, 1, 6, 64, text_end-64, 4)
    section(o, table+128, 7, 2, 0, syms, size, 8)
    store_word(o, table+168, 3 | (locals_count << 32))
    store_word(o, table+184, 24)
    section(o, table+192, 15, 3, 0, strings, cursor-strings, 1)
    section(o, table+256, 23, 3, 0, cursor, 33, 1)
    return table+320

def section(o:mutbuf, p:u64, name:u64, typ:u64, flags:u64, off:u64, size:u64, align:u64) -> u64:
    store_word(o, p, name | (typ << 32))
    store_word(o, p+8, flags)
    store_word(o, p+24, off)
    store_word(o, p+32, size)
    store_word(o, p+48, align)
    return 1
def pack(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s) > 4194304 or length(o) < 4194304 or length(w) < 4194304:
        return INVALID
    offset = 0
    cursor = 8816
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
    store_word(o,160,0x4790000)
    if fix_base(o,1384,9) == 0 or fix_base(o,2656,25) == 0 or fix_base(o,2664,9) == 0:
        return INVALID
    if (load_word(o,780) & 4294967295) != 0xf2a0020d:
        return INVALID
    word(o,780,0xf2a0080d)
    if (load_word(o,864) & 4294967295) != 0xf2a00215:
        return INVALID
    word(o,864,0xf2a00815)
    if (load_word(o,1068) & 4294967295) != 0xf2a00e00:
        return INVALID
    word(o,1068,0xf2a01400)
    if (load_word(o,1076) & 4294967295) != 0xf2a00201:
        return INVALID
    word(o,1076,0xf2a00801)
    if (load_word(o,1108) & 4294967295) != 0xf2a00e15:
        return INVALID
    word(o,1108,0xf2a01415)
    if (load_word(o,1124) & 4294967295) != 0xf2a01020:
        return INVALID
    word(o,1124,0xf2a01c20)
    if (load_word(o,1164) & 4294967295) != 0xf2a01036:
        return INVALID
    word(o,1164,0xf2a01c36)
    if (load_word(o,1180) & 4294967295) != 0xf2a01840:
        return INVALID
    word(o,1180,0xf2a02440)
    if (load_word(o,1220) & 4294967295) != 0xf2a01857:
        return INVALID
    word(o,1220,0xf2a02457)
    if (load_word(o,1736) & 4294967295) != 0xf2a00e00:
        return INVALID
    word(o,1736,0xf2a01400)
    if (load_word(o,1772) & 4294967295) != 0xf2a01001:
        return INVALID
    word(o,1772,0xf2a01c01)
    if (load_word(o,1804) & 4294967295) != 0xf2a01020:
        return INVALID
    word(o,1804,0xf2a01c20)
    if (load_word(o,1840) & 4294967295) != 0xf2a01821:
        return INVALID
    word(o,1840,0xf2a02421)
    if (load_word(o,1872) & 4294967295) != 0xf2a01840:
        return INVALID
    word(o,1872,0xf2a02440)
    if (load_word(o,1908) & 4294967295) != 0xf2a02041:
        return INVALID
    word(o,1908,0xf2a02c41)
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
    word(o,8192,0xa9bb7bfd)
    word(o,8196,0xa90453f3)
    word(o,8200,0xa90107e0)
    word(o,8204,0xa9020fe2)
    word(o,8208,0xa90317e4)
    call_to(o,w,8212,0)
    word(o,8216,0x7100181f)
    word(o,8220,0x54000c40)
    word(o,8224,0x540009e8)
    word(o,8228,0x7100141f)
    word(o,8232,0x54000a00)
    word(o,8236,0x7100101f)
    word(o,8240,0x540007c0)
    word(o,8244,0x7100041f)
    word(o,8248,0x540002e0)
    word(o,8252,0x7100081f)
    word(o,8256,0x54000060)
    word(o,8260,0x71000c1f)
    word(o,8264,0x54001021)
    word(o,8268,0x2a0003e6)
    word(o,8272,0xa94107e0)
    word(o,8276,0xd2a02c82)
    word(o,8280,0xd2a00203)
    word(o,8284,0xa94317e4)
    word(o,8288,0x710008df)
    word(o,8292,0x54000061)
    call_to(o,w,8296,1)
    word(o,8300,0x14000002)
    call_to(o,w,8304,2)
    word(o,8308,0x34000ec0)
    word(o,8312,0x7141001f)
    word(o,8316,0x54000e88)
    word(o,8320,0x2a0003e1)
    word(o,8324,0xd2a02c80)
    word(o,8328,0xa90107e0)
    word(o,8332,0xf9401be9)
    word(o,8336,0x94000073)
    word(o,8340,0xa94107e0)
    word(o,8344,0xa9420fe2)
    word(o,8348,0xa94317e4)
    call_to(o,w,8352,3)
    word(o,8356,0x35000d40)
    word(o,8360,0xf94013e9)
    word(o,8364,0x9400006c)
    word(o,8368,0xf9401be9)
    word(o,8372,0x9400006a)
    word(o,8376,0xa94107e0)
    word(o,8380,0xd2a02ea2)
    word(o,8384,0xd2a00203)
    word(o,8388,0xa94317e4)
    call_to(o,w,8392,4)
    word(o,8396,0x34000c00)
    word(o,8400,0xb9401be1)
    word(o,8404,0x6b01001f)
    word(o,8408,0x54000ba1)
    word(o,8412,0xd2a02ea0)
    word(o,8416,0xd2a038e2)
    word(o,8420,0xd2a04003)
    word(o,8424,0xd2a07904)
    word(o,8428,0xd2a02005)
    call_to(o,w,8432,5)
    word(o,8436,0x34000ac0)
    word(o,8440,0x7144001f)
    word(o,8444,0x54000a88)
    word(o,8448,0x7200081f)
    word(o,8452,0x54000a41)
    word(o,8456,0xd2a038e9)
    word(o,8460,0xf94013ea)
    word(o,8464,0x2a0003eb)
    word(o,8468,0xf840852c)
    word(o,8472,0xf800854c)
    word(o,8476,0x7100216b)
    word(o,8480,0x54ffffa1)
    word(o,8484,0x1400004b)
    word(o,8488,0xa94107e0)
    word(o,8492,0xd2a02c82)
    word(o,8496,0xd2a00203)
    word(o,8500,0xa94317e4)
    call_to(o,w,8504,6)
    word(o,8508,0x34000880)
    word(o,8512,0x7144001f)
    word(o,8516,0x54000848)
    word(o,8520,0x2a0003e1)
    word(o,8524,0xd2a02c80)
    word(o,8528,0xf9401be9)
    word(o,8532,0x94000042)
    word(o,8536,0x17ffffe2)
    word(o,8540,0xf9401be6)
    word(o,8544,0x914400c6)
    word(o,8548,0xa90103e6)
    word(o,8552,0xa94107e0)
    word(o,8556,0xd2a02c82)
    word(o,8560,0xd2a00203)
    word(o,8564,0xa94317e4)
    word(o,8568,0xaa0303e5)
    call_to(o,w,8572,7)
    word(o,8576,0x34000660)
    word(o,8580,0x7144001f)
    word(o,8584,0x54000628)
    word(o,8588,0x2a0003e5)
    word(o,8592,0xd2a02c84)
    word(o,8596,0xa94107e0)
    word(o,8600,0xa9420fe2)
    call_to(o,w,8604,8)
    word(o,8608,0x1400002c)
    word(o,8612,0xd2800013)
    word(o,8616,0xd2a030d4)
    word(o,8620,0xf94013e9)
    word(o,8624,0x8b130129)
    word(o,8628,0xa9400520)
    word(o,8632,0xf9400be9)
    word(o,8636,0x8b090000)
    word(o,8640,0xd2a02c82)
    word(o,8644,0xd2a00203)
    word(o,8648,0xf9401be4)
    word(o,8652,0xaa0303e5)
    call_to(o,w,8656,7)
    word(o,8660,0x340003c0)
    word(o,8664,0x7144001f)
    word(o,8668,0x54000388)
    word(o,8672,0x72003c1f)
    word(o,8676,0x54000341)
    word(o,8680,0x2a0003ec)
    word(o,8684,0x8b0c028d)
    word(o,8688,0xd2a038ce)
    word(o,8692,0xeb0e01bf)
    word(o,8696,0x540002a8)
    word(o,8700,0xd2a02c89)
    word(o,8704,0xf840852e)
    word(o,8708,0xf800868e)
    word(o,8712,0xf100218c)
    word(o,8716,0x54ffffa1)
    word(o,8720,0xd2a02c89)
    word(o,8724,0x9400000c)
    word(o,8728,0xf9401be9)
    word(o,8732,0x9400000a)
    word(o,8736,0x91004273)
    word(o,8740,0xf102427f)
    word(o,8744,0x54fffc23)
    word(o,8748,0xd2a030c0)
    word(o,8752,0xcb000281)
    word(o,8756,0xa9420fe2)
    word(o,8760,0xa94317e4)
    call_to(o,w,8764,8)
    word(o,8768,0x14000004)
    word(o,8772,0xd2a0020a)
    word(o,8776,0x14000006)
    word(o,8780,0x12800020)
    word(o,8784,0xa94453f3)
    word(o,8788,0xa8c57bfd)
    word(o,8792,0xd65f03c0)
    word(o,8796,0xd2a0080a)
    word(o,8800,0xf800853f)
    word(o,8804,0xf100214a)
    word(o,8808,0x54ffffc1)
    word(o,8812,0xd65f03c0)
    return 1

'''

def source(root):
    sys.path.insert(0,str(root/"experiments/hia_a64_self"))
    from author import source as render
    names = b"\0.text\0.symtab\0.strtab\0.shstrtab\0"
    if len(names) != 33:
        raise ValueError("section names")
    code = PROGRAM + "\ndef section_names(o:mutbuf,p:u64) -> u64:\n"
    for i in range(0,len(names),8):
        code += f"    store_word(o,p+{i},{int.from_bytes(names[i:i+8],'little')})\n"
    code += "    return 0\n"
    return render(text=code,module="selfhost_exec")
