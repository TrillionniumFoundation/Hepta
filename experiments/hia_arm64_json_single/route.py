# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Select one parser for a restricted JSON string grammar. No fallback."""
import sys

PROGRAM = r'''
def route(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    n = length(s)
    if n < 2 or n > 262144 or length(o) != 4194304 or length(w) != 4194304:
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
                      ("base","hepta.hia.program.v"), ("composite","hepta.hia.composite.v")]:
        body += f"\ndef {name}_tag(s:readbuf,start:u64,end:u64) -> u64:\n"
        body += f"    if end-start != {len(tag)}:\n        return 0\n"
        for i, b in enumerate(tag.encode()):
            body += f"    if byte(s,start+{i}) != {b}:\n        return 0\n"
        body += "    return 1\n"
    return render(text=body,module="selfhost_exec")
