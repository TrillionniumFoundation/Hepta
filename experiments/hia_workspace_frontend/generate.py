"""Author the HIA Core function record writer for the measured MCP source profile."""
import ast
from pathlib import Path
import sys

ROOT = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(ROOT))
from tools.generate_hia_selfhost import (Builder, total_scalar_functions, compact_authoring_cfg,
                                         fold_authoring_constants, render_assembly)


PROGRAM = """
def batch(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s) < 64 or length(s) > 900000 or length(o) < 1048576 or length(w) < 920000:
        return 4294967295
    at = header(s)
    if at == 0:
        return 4294967295
    out = 0
    count = 0
    while at < length(s):
        if byte(s,at) != 123 or count >= 256:
            return 4294967295
        start = at
        index = out+8
        at = object_stream(s,o,w,start,index)
        if at == 0 or at >= length(s):
            return 4294967295
        store_word(o,out,at-start)
        out = index+at-start
        count = count+1
        if byte(s,at) == 93:
            if at+2 == length(s):
                if byte(s,at+1) == 125:
                    return out
            return 4294967295
        if byte(s,at) != 44:
            return 4294967295
        at = at+1
    return 4294967295

def header(s:readbuf) -> u64:
    if start8(s,0) == 0 and start9(s,0) == 0:
        return 0
    pos = 43
    while pos < length(s):
        c = byte(s,pos)
        if c == 34:
            if pos == 43 or pos > 107 or nextarray(s,pos) == 0:
                return 0
            return pos+15
        if c < 97 or c > 122:
            if pos == 43 or (c != 95 and (c < 48 or c > 57)):
                return 0
        pos = pos+1
    return 0

def string_stop(s:readbuf,at:u64) -> u64:
    pos = at+1
    while pos < length(s):
        c = byte(s,pos)
        if c == 34:
            return pos+1
        if c < 33 or c > 126 or c == 92:
            return 0
        pos = pos+1
    return 0

def primitive(s:readbuf,at:u64) -> u64:
    c = byte(s,at)
    if c == 34:
        return string_stop(s,at)
    if c == 116 and toktrue(s,at) == 1:
        return at+4
    if c == 102 and tokfalse(s,at) == 1:
        return at+5
    if c < 48 or c > 57:
        return 0
    cur = at+1
    if c == 48:
        return cur
    while cur < length(s):
        digit = byte(s,cur)
        if digit < 48 or digit > 57:
            return cur
        cur = cur+1
    return 0

def copyin(s:readbuf,o:mutbuf,at:u64,end:u64,out:u64) -> u64:
    pos = at
    while pos+8 <= end:
        store_word(o,out+pos-at,load_word(s,pos))
        pos = pos+8
    while pos < end:
        store(o,out+pos-at,byte(s,pos))
        pos = pos+1
    return 1

def copybuf(src:mutbuf,dst:mutbuf,at:u64,end:u64,out:u64) -> u64:
    pos = at
    while pos+8 <= end:
        store_word(dst,out+pos-at,load_word(src,pos))
        pos = pos+8
    while pos < end:
        store(dst,out+pos-at,byte(src,pos))
        pos = pos+1
    return 1

# A depth frame stores the opening character, field count, nine boundaries
# and an ordered array of field indices. Scratch bytes start after 32 frames.
def compare(o:mutbuf,x:u64,y:u64) -> u64:
    i = 1
    while i <= 33:
        a = byte(o,x+i)
        b = byte(o,y+i)
        if a != b:
            if a == 34 or (b != 34 and a < b):
                return 1
            return 2
        if a == 34:
            return 0
        i = i+1
    return 0

def reorder(o:mutbuf,w:mutbuf,frame:u64,end:u64) -> u64:
    n = load_word(w,frame+8)
    if n < 2:
        return 1
    store_word(w,frame+16+n*8,end+1)
    i = 0
    while i < n:
        key = load_word(w,frame+16+i*8)
        j = 0
        while j < i:
            other = load_word(w,frame+96+j*8)
            order = compare(o,key,load_word(w,frame+16+other*8))
            if order == 0:
                return 0
            if order == 1:
                tail = i
                while tail > j:
                    store_word(w,frame+96+tail*8,load_word(w,frame+88+tail*8))
                    tail = tail-1
                store_word(w,frame+96+j*8,i)
                j = i+1
            else:
                j = j+1
        if j == i:
            store_word(w,frame+96+i*8,i)
        i = i+1
    begin = load_word(w,frame+16)
    offset = 8192
    i = 0
    while i < n:
        original = load_word(w,frame+96+i*8)
        first = load_word(w,frame+16+original*8)
        stop = load_word(w,frame+24+original*8)-1
        if i > 0:
            store(w,offset,44)
            offset = offset+1
        copied = copybuf(o,w,first,stop,offset)
        offset = offset+stop-first
        i = i+1
    if offset-8192 != end-begin:
        return 0
    return copybuf(w,o,8192,offset,begin)

def object_stream(s:readbuf,o:mutbuf,w:mutbuf,start:u64,index:u64) -> u64:
    depth = 0
    at = start
    done = 0
    while at < length(s):
        if done == 0:
            if depth > 0:
                frame = (depth-1)*256
                if load_word(w,frame) == 123:
                    n = load_word(w,frame+8)
                    if n >= 8 or byte(s,at) != 34:
                        return 0
                    end = string_stop(s,at)
                    if end < at+3 or end > at+34 or end+1 >= length(s):
                        return 0
                    if byte(s,end) != 58:
                        return 0
                    store_word(w,frame+8,n+1)
                    store_word(w,frame+16+n*8,index+at-start)
                    copied = copyin(s,o,at,end+1,index+at-start)
                    at = end+1
            c = byte(s,at)
            if c == 91 or c == 123:
                if depth >= 32 or at+1 >= length(s):
                    return 0
                store(o,index+at-start,c)
                at = at+1
                if byte(s,at) == c+2:
                    store(o,index+at-start,c+2)
                    at = at+1
                    done = 1
                else:
                    store_word(w,depth*256,c)
                    store_word(w,depth*256+8,0)
                    depth = depth+1
            else:
                end = primitive(s,at)
                if end <= at:
                    return 0
                copied = copyin(s,o,at,end,index+at-start)
                at = end
                done = 1
        else:
            if depth == 0:
                return at
            c = byte(s,at)
            frame = (depth-1)*256
            if c == 44:
                done = 0
            else:
                if c != load_word(w,frame)+2:
                    return 0
                if c == 125 and reorder(o,w,frame,index+at-start) == 0:
                    return 0
                depth = depth-1
            store(o,index+at-start,c)
            at = at+1
    return 0
"""

WORDS = {
    "start8": '{"schema":"hepta.hia.program.v8","module":"',
    "start9": '{"schema":"hepta.hia.program.v9","module":"',
    "nextarray": '","functions":[',
    "toktrue": "true", "tokfalse": "false",
}


def literal(name, text):
    raw = text.encode()
    code = [f"def {name}(s:readbuf,at:u64) -> u64:",
            f"    if at+{len(raw)} > length(s):", "        return 0"]
    i = 0
    while i < len(raw):
        if i+8 <= len(raw):
            value = int.from_bytes(raw[i:i+8], "little")
            code.append(f"    if load_word(s,at+{i}) != {value}:")
            i += 8
        else:
            code.append(f"    if byte(s,at+{i}) != {raw[i]}:")
            i += 1
        code.append("        return 0")
    return "\n".join(code) + "\n    return 1\n"


def generate():
    nodes = ast.parse(PROGRAM + "".join(literal(k, v) for k, v in WORDS.items())).body
    names = {node.name: "f" + str(i) for i, node in enumerate(nodes)}
    sigs = {n.name: ([a.annotation.id for a in n.args.args], n.returns.id) for n in nodes}
    total = total_scalar_functions(nodes)
    functions = []
    for n in nodes:
        builder = Builder(n, names, sigs, total)
        builder.statements(n.body)
        functions.append({"name": names[n.name], "params": [builder.param(x) for x in builder.params],
                          "returns": [builder.returns], "effects": ["read", "write", "trap"],
                          "entry": "b0", "blocks": builder.blocks})
    doc = {"schema": "hepta.hia.program.v9", "module": "selfhost_exec", "functions": functions}
    return render_assembly(fold_authoring_constants(compact_authoring_cfg(doc))).encode()


if __name__ == "__main__":
    sys.stdout.buffer.write(generate())
