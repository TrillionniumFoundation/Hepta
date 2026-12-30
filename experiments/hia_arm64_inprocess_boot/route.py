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
            return 5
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
