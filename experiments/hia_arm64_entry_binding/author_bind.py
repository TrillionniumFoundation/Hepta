# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Author a one-entry, alias-only HIA object writer."""
import sys

PROGRAM = r'''
def bind(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s) < 512 or length(s) > 1048576 or length(o) < 1048576:
        return INVALID
    if load_word(s,0) != 0x3130563046414948 or load_word(s,8) != 0x3066:
        return INVALID
    if load_word(s,16) != 0x454c323355575752 or load_word(s,24) < 8388608:
        return INVALID
    k = load_word(s,32)
    if k < 5 or k > 63 or (load_word(s,40) & 4294967295) != 0x5f616968:
        return INVALID
    i = 4
    while i < k:
        c = byte(s,i+40)
        if c != 95 and (c < 97 or c > 122) and (c < 48 or c > 57):
            return INVALID
        i = i+1
    p = k+40
    n = length(s)-p
    if n < 512 or n > 1048480 or (n & 7) != 0:
        return INVALID
    t = n-320
    if load_word(s,p) != 0x10102464c457f or load_word(s,p+8) != 0 or load_word(s,p+16) != 0x100b70001:
        return INVALID
    if load_word(s,p+24) != 0 or load_word(s,p+32) != 0 or load_word(s,p+40) != t:
        return INVALID
    if load_word(s,p+48) != 0x4000000000 or load_word(s,p+56) != 0x4000500400000:
        return INVALID
    h = p+t
    code = load_word(s,h+96)
    if code < 56 or code > t-64 or (code & 3) != 0:
        return INVALID
    a = (code+71) & 18446744073709551608
    count = load_word(s,h+168) >> 32
    if count < 2 or count > 193:
        return INVALID
    b = a+count*24
    if b+37 > t:
        return INVALID
    names = load_word(s,h+224)
    if names < 4 or names > t-b-33:
        return INVALID
    c = b+names
    if ((c+40) & 18446744073709551608) != t:
        return INVALID
    if sections(s,h,code,a,count,b,names,c) == 0 or strings(s,p+c) == 0:
        return INVALID
    if symbols(s,p,a,count,code,b,names,k) == 0:
        return INVALID
    first = load_word(s,p+a+40)
    if entry(s,p+64,first) == 0:
        return INVALID
    moved = c+25+k
    nt = (moved+40) & 18446744073709551608
    if nt+320 > length(o):
        return INVALID
    transfer(s,o,p,0,b)
    store_word(o,40,nt)
    store_word(o,b,names | 0x1001200000000)
    store_word(o,b+8,0)
    store_word(o,b+16,first)
    transfer(s,o,p+b,b+24,names)
    transfer(s,o,40,c+24,k)
    store(o,moved-1,0)
    transfer(s,o,p+c,moved,33)
    i = moved+33
    while i < nt:
        store(o,i,0)
        i = i+1
    transfer(s,o,h,nt,320)
    store_word(o,nt+160,(count+1)*24)
    store_word(o,nt+216,b+24)
    store_word(o,nt+224,names+k+1)
    store_word(o,nt+280,moved)
    return nt+320

def sections(s:readbuf,h:u64,code:u64,a:u64,count:u64,b:u64,names:u64,c:u64) -> u64:
    i = 0
    while i < 64:
        if load_word(s,h+i) != 0:
            return 0
        i = i+8
    if section(s,h+64,0x100000001,6,64,code,0,4) == 0:
        return 0
    if section(s,h+128,0x200000007,0,a,count*24,3 | (count << 32),8) == 0:
        return 0
    if section(s,h+192,0x30000000f,0,b,names,0,1) == 0:
        return 0
    return section(s,h+256,0x300000017,0,c,33,0,1)

def section(s:readbuf,h:u64,kind:u64,flags:u64,offset:u64,n:u64,link:u64,align:u64) -> u64:
    if load_word(s,h) != kind or load_word(s,h+8) != flags or load_word(s,h+16) != 0:
        return 0
    if load_word(s,h+24) != offset or load_word(s,h+32) != n or load_word(s,h+40) != link:
        return 0
    if load_word(s,h+48) != align or load_word(s,h+56) != choose(link == 0,0,24):
        return 0
    return 1

def strings(s:readbuf,c:u64) -> u64:
    if load_word(s,c) != 0x2e00747865742e00 or load_word(s,c+8) != 0x2e006261746d7973:
        return 0
    if load_word(s,c+16) != 0x2e00626174727473 or load_word(s,c+24) != 0x6261747274736873:
        return 0
    return choose(byte(s,c+32) == 0,1,0)

def symbols(s:readbuf,p:u64,a:u64,count:u64,code:u64,b:u64,names:u64,k:u64) -> u64:
    if load_word(s,p+a) != 0 or load_word(s,p+a+8) != 0 or load_word(s,p+a+16) != 0:
        return 0
    if (load_word(s,p+b) & 4294967295) != 0x306600:
        return 0
    j = 1
    q = 1
    cursor = 0
    while j < count:
        at = p+a+24*j
        if load_word(s,at) != (0x1000200000000 | q) or load_word(s,at+8) != cursor:
            return 0
        size = load_word(s,at+16)
        if size < 4 or (size & 3) != 0 or size > code-cursor:
            return 0
        cursor = cursor+size
        start = q
        same = 1
        while q < names and byte(s,p+b+q) != 0:
            if q-start >= 64 or byte(s,p+b+q) <= 32:
                return 0
            if q-start < k:
                if byte(s,p+b+q) != byte(s,40+q-start):
                    same = 0
            q = q+1
        if q == start or q == names or (q-start == k and same == 1):
            return 0
        q = q+1
        j = j+1
    return choose(q == names and cursor == code,1,0)

def entry(s:readbuf,at:u64,size:u64) -> u64:
    if size < 56:
        return 0
    if load_word(s,at) == 0x910003fda9bf7bfd:
        frame = load_word(s,at+8)
        pages = ((frame & 4294967295)-0xd14003ff) >> 10
        if pages < 8 or pages > 14 or frame != (0xd2800ff0d14003ff | (pages << 10)):
            return 0
        start = at+16
    else:
        if size < 80 or load_word(s,at) != 0xd14007ffd280800c or load_word(s,at+8) != 0xf100058cf90003fe:
            return 0
        if load_word(s,at+16) != 0x910043ea54ffffa1 or load_word(s,at+24) != 0x94000004915003eb:
            return 0
        if load_word(s,at+32) != 0x915003fff94003fe or load_word(s,at+40) != 0xd14007ffd65f03c0:
            return 0
        start = at+44
        while start+32 <= at+size and load_word(s,start) == 0xf90003fed14007ff:
            start = start+8
        if start == at+44 or start+24 > at+size:
            return 0
    if load_word(s,start) != 0xf90207e1f90203e0:
        return 0
    if load_word(s,start+8) != 0xf9020fe3f9020be2:
        return 0
    return choose(load_word(s,start+16) == 0xf90217e5f90213e4,1,0)

def transfer(s:readbuf,o:mutbuf,from_at:u64,to_at:u64,n:u64) -> u64:
    i = 0
    while i+8 <= n:
        store_word(o,to_at+i,load_word(s,from_at+i))
        i = i+8
    while i < n:
        store(o,to_at+i,byte(s,from_at+i))
        i = i+1
    return 1
'''


def source(root):
    sys.path[:0] = [str(root),str(root/"experiments/hia_a64_self")]
    from author import source as render
    return render(text=PROGRAM,module="selfhost_exec")
