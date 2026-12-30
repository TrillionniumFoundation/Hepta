# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Select one parser for a restricted JSON string grammar. No fallback."""
import sys

PROGRAM = r'''
def route(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    n = length(s)
    if n < 2 or n > 4194304 or length(o) != 4194304 or length(w) != 4194304:
        return 0
    if n > 1048576:
        if series(s,o) == 9:
            return 6
        return 0
    if n > 10:
        if v1_tag(s,0,10) != 0 and triple(s) == 1:
            if allocates(s) == 1:
                return 4
            return dense(s,w)
        if v1_tag(s,0,10) != 0 or v2_tag(s,0,10) != 0:
            return 4
    if n > 262144:
        return 0
    p = skip_space(s,0)
    if p == n or byte(s,p) != 123:
        return 0
    depth = 0
    kind = 0
    task = 0
    while p < n:
        ch = byte(s,p)
        if ch == 34:
            first = p + 1
            end = closing(s,first)
            if end == n:
                return 0
            p = skip_space(s,end+1)
            if p < n and byte(s,p) == 58:
                schema_key = choose(depth == 1 and schema_tag(s,first,end) != 0,1,0)
                kind_key = kind_tag(s,first,end)
                if schema_key != 0 or kind_key != 0:
                    start = skip_space(s,p+1)
                    if start == n or byte(s,start) != 34:
                        return 0
                    end = closing(s,start+1)
                    if end == n:
                        return 0
                    if schema_key != 0:
                        if kind != 0 or end <= start+1:
                            return 0
                        version = byte(s,end-1)
                        if version < 49 or version > 57:
                            return 0
                        if base_tag(s,start+1,end-1) != 0:
                            kind = 1
                        elif composite_tag(s,start+1,end-1) != 0 and version <= 51:
                            kind = 2
                        else:
                            return 0
                    elif task_tag(s,start+1,end) != 0:
                        task = 1
                    p = end + 1
        else:
            if ch == 123 or ch == 91:
                depth = depth + 1
            elif ch == 125 or ch == 93:
                if depth == 0:
                    return 0
                depth = depth - 1
            p = p + 1
    if depth != 0:
        return 0
    if kind == 2:
        if n > 131072:
            return 0
        if task == 1:
            return 3
        return 2
    if kind == 1:
        return 1
    return 0


def allocates(s:readbuf) -> u64:
    i = line_end(s,0)
    n = line_end(s,i)
    while i+9 <= n:
        ch = byte(s,i)
        if ch == 40 or ch == 44:
            if (load_word(s,i+1) & 1099511627775) == 427071138913:
                if byte(s,i+6) == 44 or byte(s,i+6) == 41:
                    return 1
        i = i+1
    return 0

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
    if p+4 > 2097152:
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

def rank(w:mutbuf,kind:u64,id:u64,scope:u64) -> u64:
    # A scope starts at a nonzero source offset. Every new function
    # logically resets the table without scanning its 8192 records.
    if id >= 100000000:
        return 4096
    if kind == 118 and id >= 3520:
        store_word(w,2097168,1)
    encoded = (scope << 32) | (kind << 24) | (id & 16777215)
    if id > 16777215:
        return 4096
    hash = (id*31+kind*61) & 8191
    tries = 0
    while tries < 8192:
        slot = 2097216+16*hash
        old = load_word(w,slot)
        if (old >> 32) != scope:
            counter = choose(kind == 118,2097152,2097160)
            assigned = load_word(w,counter)
            if assigned >= choose(kind == 118,3520,512):
                return 4096
            store_word(w,counter,assigned+1)
            store_word(w,slot,encoded)
            store_word(w,slot+8,assigned)
            return assigned
        if old == encoded:
            return load_word(w,slot+8)
        hash = (hash+1) & 8191
        tries = tries+1
    return 4096

def span(s:readbuf,w:mutbuf,i:u64,end:u64,p:u64,scope:u64,header:u64) -> u64:
    if p == 0:
        return 0
    quoted = 0
    while i < end:
        if p >= 2097152:
            return 0
        ch = byte(s,i)
        store(w,p,ch)
        p = p+1
        if ch == 34:
            quoted = 1-quoted
        if quoted != 0 and ch == 92:
            return 0
        if quoted == 0 and (ch == 118 or ch == 98) and i > 0 and i+1 < end:
            previous = byte(s,i-1)
            if previous == 32 or previous == 40 or previous == 44:
                j = after_digits(s,i+1)
                if j > i+1 and j < end:
                    last = byte(s,j)
                    if last == 58 or last == 44 or last == 41 or last == 40 or last == 32:
                        value = number(s,i+1,j)
                        index = rank(w,ch,value,scope)
                        if index >= 4096:
                            return 0
                        if header == 1 and index != value:
                            store_word(w,2097168,1)
                        p = put(w,p,index)
                        if p == 0:
                            return 0
                        i = j-1
        i = i+1
    if quoted != 0:
        return 0
    return p

def entry_number(s:readbuf,start:u64,bound:u64) -> u64:
    i = start
    while i+8 <= bound:
        if (load_word(s,i) & 72057594037927935) == 0x62287972746e65:
            return number(s,i+7,after_digits(s,i+7))
        i = i+1
    return 100000000

def function_body(s:readbuf,w:mutbuf,start:u64,base:u64) -> u64:
    after = line_end(s,start)
    entry = entry_number(s,start,after)
    if entry == 100000000:
        return 0
    i = after
    selected = 0
    stop = 0
    while i < length(s):
        if i+8 <= length(s) and (load_word(s,i) & 72057594037927935) == 0x62206b636f6c62:
            if selected != 0 and stop == 0:
                stop = i
            if number(s,i+7,after_digits(s,i+7)) == entry:
                if selected != 0:
                    return 0
                selected = i
        elif i+3 <= length(s) and byte(s,i) == 101 and byte(s,i+1) == 110 and byte(s,i+2) == 100:
            if selected == 0:
                return 0
            if stop == 0:
                stop = i
            if selected != after:
                store_word(w,2097168,1)
            store_word(w,2097152,0)
            store_word(w,2097160,0)
            p = span(s,w,start,after,base,start,1)
            p = span(s,w,selected,stop,p,start,0)
            p = span(s,w,after,selected,p,start,0)
            tail = line_end(s,i)
            p = span(s,w,stop,tail,p,start,0)
            store_word(w,2097176,tail)
            return p
        i = line_end(s,i)
    return 0

def dense(s:readbuf,w:mutbuf) -> u64:
    i = line_end(s,0)
    if i+8 > length(s) or (load_word(s,i) & 4294967295) != 0x66206e66:
        return 5
    store_word(w,2097168,0)
    p = 1048576
    j = 0
    while j < i:
        store(w,p,byte(s,j))
        p = p+1
        j = j+1
    while i < length(s):
        if i+8 > length(s) or (load_word(s,i) & 4294967295) != 0x66206e66:
            return 5
        p = function_body(s,w,i,p)
        if p == 0:
            return 5
        i = load_word(w,2097176)
    if load_word(w,2097168) == 0:
        return 5
    return p-1048576

def series(s:readbuf,o:mutbuf) -> u64:
    n = length(s)
    if byte(s,n-1) != 10 or v1_tag(s,0,10) == 0:
        return 0
    first = 0
    count = 0
    i = 0
    while i+11 <= n:
        if byte(s,i) == 10:
            if load_word(s,i+1) == 0x2e6d73612d616968:
                size = i+1-first
                if count >= 8 or size > 1048576 or v1_tag(s,i+1,i+11) == 0:
                    return 0
                store_word(o,count*16,first)
                store_word(o,count*16+8,size)
                first = i+1
                count = count+1
        i = i+1
    if count != 8 or n-first > 1048576:
        return 0
    store_word(o,128,first)
    store_word(o,136,n-first)
    return 9

def triple(s:readbuf) -> u64:
    i = 0
    while i < length(s) and byte(s,i) != 10:
        i = i+1
    if i+8 > length(s) or (load_word(s,i) & 4294967295) != 0x206e660a:
        return 0
    i = i+4
    step = 0
    while i+8 <= length(s) and byte(s,i) != 10:
        v = load_word(s,i)
        if step == 0 and v == 0x667562646165723a:
            step = 1
        elif step == 1 and v == 0x2c66756274756d3a:
            step = 2
        elif step == 2 and v == 0x2966756274756d3a:
            return 1
        i = i+1
    return 0

def skip_space(s:readbuf,i:u64) -> u64:
    while i < length(s):
        ch = byte(s,i)
        if ch != 32 and ch != 10 and ch != 13 and ch != 9:
            return i
        i = i + 1
    return i

def closing(s:readbuf,i:u64) -> u64:
    while i < length(s):
        ch = byte(s,i)
        if ch == 34:
            return i
        if ch == 92 or ch < 32:
            return length(s)
        i = i + 1
    return i
'''


def source(root):
    sys.path.insert(0,str(root/"experiments/hia_a64_self"))
    from author import source as render
    body = PROGRAM
    for name, tag in [("schema","schema"), ("kind","kind"), ("task","task"),
                      ("v1","hia-asm.v1"), ("v2","hia-asm.v2"), ("base","hepta.hia.program.v"), ("composite","hepta.hia.composite.v")]:
        body += f"\ndef {name}_tag(s:readbuf,start:u64,end:u64) -> u64:\n"
        body += f"    if end-start != {len(tag)}:\n        return 0\n"
        for i, b in enumerate(tag.encode()):
            body += f"    if byte(s,start+{i}) != {b}:\n        return 0\n"
        body += "    return 1\n"
    return render(text=body,module="selfhost_exec")
