# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""HIA authoring for numeric private source groups. The complete parser runs after this step."""
import sys

PROGRAM = r'''
def join(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    n = length(s)
    if n < 32 or n > 1048576 or length(o) < 1048576 or byte(s,n-1) != 10:
        return INVALID
    p = 0
    cursor = 0
    base = 0
    count = 0
    needed = 0
    root_need = 0
    groups = 0
    while p < n:
        token = 0
        skip = 0
        if p == 0 or byte(s,p-1) == 10:
            if p+8 <= n and load_word(s,p) == 0x2e6d73612d616968:
                end = line_end(s,p)
                if header(s,p,end) == 0:
                    return INVALID
                if groups != 0:
                    if count == 0:
                        return INVALID
                    if groups == 1:
                        root_need = needed
                    elif needed > count:
                        return INVALID
                    base = base+count
                    count = 0
                    needed = 0
                    p = end-1
                    skip = 1
                groups = groups+1
            elif p+8 <= n and (load_word(s,p) & 4294967295) == 0x66206e66:
                token = 4
            elif p == 0:
                return INVALID
        if p+16 <= n and byte(s,p) == 123:
            if load_word(s,p) == 0x6974636e7566227b and (load_word(s,p+8) & 281474976710655) == 0x66223a226e6f:
                token = 14
        if token != 0:
            q = p+token
            stop = after_digits(s,q)
            index = number(s,q,stop)
            if index >= 192 or stop >= n or base+index >= 192:
                return INVALID
            if token == 4:
                if index != count or byte(s,stop) != 40:
                    return INVALID
                count = count+1
            else:
                if byte(s,stop) != 34:
                    return INVALID
                if index+1 > needed:
                    needed = index+1
            while p < q:
                if cursor >= 1048576:
                    return INVALID
                store(o,cursor,byte(s,p))
                cursor = cursor+1
                p = p+1
            cursor = put(o,cursor,base+index)
            if cursor == 0:
                return INVALID
            p = stop
        else:
            if skip == 0:
                if cursor >= 1048576:
                    return INVALID
                store(o,cursor,byte(s,p))
                cursor = cursor+1
            p = p+1
    if groups < 2 or count == 0 or needed > count or root_need > base+count:
        return INVALID
    return cursor

def line_end(s:readbuf,i:u64) -> u64:
    while i < length(s):
        if byte(s,i) == 10:
            return i+1
        i = i+1
    return i

def after_digits(s:readbuf,i:u64) -> u64:
    while i < length(s):
        c = byte(s,i)
        if c < 48 or c > 57:
            return i
        i = i+1
    return i

def number(s:readbuf,i:u64,j:u64) -> u64:
    if j <= i or j-i > 8:
        return 100000000
    if j-i > 1 and byte(s,i) == 48:
        return 100000000
    v = 0
    while i < j:
        v = v*10+byte(s,i)-48
        i = i+1
    return v

def put(w:mutbuf,p:u64,n:u64) -> u64:
    if p+4 > 1048576:
        return 0
    a = 0
    while n >= 1000:
        a = a+1
        n = n-1000
    if a != 0:
        store(w,p,48+a)
        p = p+1
    b = 0
    while n >= 100:
        b = b+1
        n = n-100
    if a != 0 or b != 0:
        store(w,p,48+b)
        p = p+1
    c = 0
    while n >= 10:
        c = c+1
        n = n-10
    if a != 0 or b != 0 or c != 0:
        store(w,p,48+c)
        p = p+1
    store(w,p,48+n)
    return p+1

'''


def source(root):
    sys.path.insert(0,str(root/"experiments/hia_a64_self"))
    from author import source as render
    program = PROGRAM
    header = b"hia-asm.v1 hepta.hia.program.v"
    program += "\ndef header(s:readbuf,p:u64,end:u64) -> u64:\n"
    program += f"    if end-p < {len(header)+4}:\n        return 0\n"
    for i, char in enumerate(header):
        program += f"    if byte(s,p+{i}) != {char}:\n        return 0\n"
    program += f"    return choose((byte(s,p+{len(header)}) == 56 or byte(s,p+{len(header)}) == 57) and byte(s,p+{len(header)+1}) == 32,1,0)\n"
    return render(text=program,module="selfhost_exec")
