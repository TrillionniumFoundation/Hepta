# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Author one optional HIA proposal normalizer. Never supplies a proof."""
import sys


PROGRAM = r'''
def bind(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    n = length(s)
    if n < 88 or n > 131080 or length(o) < 131080:
        return INVALID
    size = load_word(s,0)
    if size < 40 or size > 65536 or size+48 > n:
        return INVALID
    cut = size+8
    if n-cut > 65536:
        return INVALID
    first = locate(s,8,cut)
    second = locate(s,cut,n)
    if first == 0 or second == 0:
        return INVALID
    target = number(s,first,cut-6)
    old = number(s,second,n-6)
    if target == 0 or old == 0:
        return INVALID
    start = last_op(s,second)
    if start <= cut+3 or byte(s,start) != 32 or byte(s,start+1) != 32 or byte(s,start+2) != 118:
        return INVALID
    rhs = start+3+n-6-second
    if rhs+7 >= second or number(s,start+3,rhs) != old:
        return INVALID
    if (load_word(s,rhs) & 72057594037927935) != TYPE:
        return INVALID
    p = cut
    while p < n and byte(s,p) != 10:
        p = p+1
    while p < n:
        if byte(s,p) == 118:
            t = p+1
            q = t
            while q < n and digit(byte(s,q)) == 1:
                q = q+1
            if q != t:
                x = number(s,t,q)
                if x == 0:
                    return INVALID
                if (x == target or x == old) and t != start+3 and t != second:
                    return INVALID
        p = p+1
    p = cut
    dst = 0
    while p < n:
        if p == start+3 or p == second:
            j = first
            while j < cut-6:
                store(o,dst,byte(s,j))
                j = j+1
                dst = dst+1
            p = p+(n-6-second)
        else:
            store(o,dst,byte(s,p))
            p = p+1
            dst = dst+1
    return dst

def last_op(s:readbuf,at:u64) -> u64:
    k = at-8
    while k > 0 and byte(s,k-1) != 10:
        k = k-1
    return k

def digit(c:u64) -> u64:
    if c < 48 or c > 57:
        return 0
    return 1

def number(s:readbuf,i:u64,end:u64) -> u64:
    if i >= end or end-i > 8 or byte(s,i) == 48:
        return 0
    x = 0
    while i < end:
        c = byte(s,i)
        if digit(c) == 0:
            return 0
        x = x*10+c-48
        i = i+1
    return x

def locate(s:readbuf,base:u64,end:u64) -> u64:
    if load_word(s,base) != 0x2e6d73612d616968 or (load_word(s,base+8) & 16777215) != HEADER:
        return 0
    if (load_word(s,end-8) >> 16) != TAIL:
        return 0
    functions = 0
    blocks = 0
    ret = 0
    i = base
    while i+8 <= end:
        if byte(s,i-1) == 10:
            word = load_word(s,i)
            if (word & 16777215) == FUNC:
                functions = functions+1
            if (word & 281474976710655) == BLOCK:
                blocks = blocks+1
            if (word & 72057594037927935) == RETV:
                if ret != 0:
                    return 0
                ret = i+7
        i = i+1
    if functions != 1 or blocks != 1:
        return 0
    return ret
'''


def source(root):
    sys.path.insert(0, str(root/"experiments/hia_a64_self"))
    sys.path.insert(1, str(root))
    from author import source as render
    body = PROGRAM
    for key,raw in {"TYPE":b":u32 = ", "HEADER":b"v1 ", "TAIL":b")\nend\n",
                    "FUNC":b"fn ", "BLOCK":b"block ", "RETV":b"  ret(v"}.items():
        if body.count(key) != 1:
            raise ValueError(key)
        body = body.replace(key,str(int.from_bytes(raw,"little")))
    return render(text=body,module="selfhost_exec")
