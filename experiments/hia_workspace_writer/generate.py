"""Author the v9 HIA module stream writer. The deployed producer runs the assembly."""
import ast
from pathlib import Path
import sys

ROOT = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(ROOT))
from tools.generate_hia_selfhost import (Builder, total_scalar_functions, compact_authoring_cfg,
                                         fold_authoring_constants, render_assembly)

# The immutable plan is followed by four 64-bit fields, the namespace,
# and a contiguous batch of length-prefixed canonical function bodies.
# A single call emits one segment of one module, beginning with byte 1.
PROGRAM = """
def write(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 72 or length(s) > 900000 or length(o) < 1048576 or length(w) < 2048:
        return 4294967295
    n = load_word(s,0)
    groups = load_word(s,8)
    count = load_word(s,16)
    if count < 2 or count > 64 or count > groups or groups > n or n > 256:
        return 4294967295
    head = 24 + n*40 + n*n
    if head + 34 > length(s):
        return 4294967295
    part = load_word(s,head)
    start = load_word(s,head+8)
    stop = load_word(s,head+16)
    length_name = load_word(s,head+24)
    if part >= count or stop > n or start >= stop or length_name == 0 or length_name > 48:
        return 4294967295
    version = byte(s,head+32)
    if version != 8 and version != 9:
        return 4294967295
    if head + 33 + length_name > length(s) or valid(s,head+33,length_name) == 0:
        return 4294967295
    fill_range(w,0,2048,0)
    if index(s,w,part,n) == 0:
        return 4294967295
    store(o,0,1)
    out = 1
    if start == 0:
        out = prefix(s,o,head,part)
    out = bodies(s,o,head+33+length_name,out,part,start,stop)
    if out == 0:
        return 4294967295
    if stop == n:
        out = suffix(s,o,w,out,head,part,n)
    return out

def valid(s:readbuf,at:u64,size:u64) -> u64:
    i = 0
    while i < size:
        c = byte(s,at+i)
        if c < 97 or c > 122:
            if i == 0 or (c != 95 and (c < 48 or c > 57)):
                return 0
        i = i+1
    return 1

def owner(s:readbuf,i:u64) -> u64:
    return load_word(s,56+40*i)

def index(s:readbuf,w:mutbuf,p:u64,n:u64) -> u64:
    count = load_word(s,16)
    if owner(s,0)+1 != count:
        return 0
    store(w,256,1)
    i = 0
    defs = 0
    while i < n:
        a = owner(s,i)
        group = load_word(s,48+40*i)
        if a >= count or group >= load_word(s,8):
            return 0
        if byte(w,512+group) != 0 and byte(w,512+group) != a+1:
            return 0
        store(w,512+group,a+1)
        store(w,768+a,1)
        if a == p:
            defs = defs+1
        j = 0
        while j < n:
            edge = byte(s,24+n*40+n*i+j)
            if edge != 0:
                b = owner(s,j)
                if edge != 1 or j == 0 or b > a:
                    return 0
                if b < a:
                    if a == p:
                        store(w,j,1)
                    store(w,256+j,1)
            j = j+1
        i = i+1
    j = 0
    while j < count:
        if byte(w,768+j) == 0:
            return 0
        j = j+1
    j = 0
    while j < load_word(s,8):
        if byte(w,512+j) == 0:
            return 0
        j = j+1
    j = 0
    while j < n:
        defs = defs+byte(w,j)
        j = j+1
    if defs > 128:
        return 0
    return 1

def number(o:mutbuf,i:u64,v:u64) -> u64:
    a = v
    b = 0
    c = 0
    at = i
    while a >= 100:
        c = c+1
        a = a-100
    while a >= 10:
        b = b+1
        a = a-10
    if c != 0:
        store(o,at,48+c)
        at = at+1
    if b != 0 or c != 0:
        store(o,at,48+b)
        at = at+1
    store(o,at,48+a)
    return at+1

def move(s:readbuf,o:mutbuf,offset:u64,out:u64,size:u64) -> u64:
    i = 0
    while i+8 <= size:
        store_word(o,out+i,load_word(s,offset+i))
        i = i+8
    while i < size:
        store(o,out+i,byte(s,offset+i))
        i = i+1
    return out+size

def label(s:readbuf,o:mutbuf,i:u64,head:u64,p:u64) -> u64:
    at = move(s,o,head+33,i,load_word(s,head+24))
    at = badge(o,at)
    return number(o,at,p)

def prefix(s:readbuf,o:mutbuf,head:u64,p:u64) -> u64:
    at = 1
    if p == 0:
        at = beginning(o,at)
        at = label(s,o,at,head,load_word(s,16)-1)
        at = modules(o,at)
    else:
        store(o,at,44)
        at = at+1
    return definitions(o,at)

def bodies(s:readbuf,o:mutbuf,offset:u64,out:u64,p:u64,first:u64,stop:u64) -> u64:
    i = 0
    seen = 0
    at = out
    pos = offset
    while i < first:
        if owner(s,i) == p:
            seen = 1
        i = i+1
    while i < stop:
        if length(s) - pos < 8:
            return 0
        size = load_word(s,pos)
        pos = pos+8
        if size < 2 or size > length(s)-pos:
            return 0
        if byte(s,pos) != 123 or byte(s,pos+size-1) != 125:
            return 0
        if owner(s,i) == p:
            if seen == 1:
                store(o,at,44)
                at = at+1
            at = move(s,o,pos,at,size)
            seen = 1
        i = i+1
        pos = pos+size
    if pos != length(s):
        return 0
    return at

def exports(s:readbuf,o:mutbuf,w:mutbuf,out:u64,p:u64,n:u64) -> u64:
    i = 0
    seen = 0
    at = out
    while i < n:
        if owner(s,i) == p and byte(w,256+i) == 1:
            if seen == 1:
                store(o,at,44)
                at = at+1
            store(o,at,34)
            store(o,at+1,102)
            at = number(o,at+2,i)
            store(o,at,34)
            at = at+1
            seen = 1
        i = i+1
    return at

def suffix(s:readbuf,o:mutbuf,w:mutbuf,out:u64,head:u64,p:u64,n:u64) -> u64:
    at = module_name(o,out)
    at = label(s,o,at,head,p)
    at = schema(o,at)
    store(o,at,48+byte(s,head+32))
    at = export_list(o,at+1)
    at = exports(s,o,w,at,p,n)
    at = import_list(o,at)
    i = 0
    seen = 0
    while i < n:
        if byte(w,i) == 1:
            if seen == 1:
                store(o,at,44)
                at = at+1
            at = alias(o,at)
            at = number(o,at,i)
            at = origin(o,at)
            at = label(s,o,at,head,owner(s,i))
            at = symbol(o,at)
            at = number(o,at,i)
            store(o,at,34)
            store(o,at+1,125)
            at = at+2
            seen = 1
        i = i+1
    store(o,at,93)
    store(o,at+1,125)
    at = at+2
    if p+1 == load_word(s,16):
        at = finish(o,at)
    return at
"""

LITERALS = {
    "badge": "_part_", "beginning": '{"entry":"', "modules": '","modules":[',
    "definitions": '{"core":{"functions":[', "module_name": '],"module":"',
    "schema": '","schema":"hepta.hia.program.v', "export_list": '"},"exports":[',
    "import_list": '],"imports":[', "alias": '{"alias":"f', "origin": '","module":"',
    "symbol": '","symbol":"f', "finish": '],"schema":"hepta.hia.core-workspace.v1"}',
}


def literal(name, text):
    code = [f"def {name}(o:mutbuf, at:u64) -> u64:"]
    for i, value in enumerate(text.encode("ascii")):
        code.append(f"    store(o,at+{i},{value})")
    code.append(f"    return at+{len(text)}")
    return "\n".join(code) + "\n"


def generate():
    nodes = ast.parse(PROGRAM + "".join(literal(k, v) for k, v in LITERALS.items())).body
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
