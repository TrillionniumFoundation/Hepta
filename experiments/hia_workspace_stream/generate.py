"""Author the HIA assembly and workspace frame adapter for the measured MCP source profile."""
import ast
from pathlib import Path
import sys

ROOT = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(ROOT))
from tools.generate_hia_selfhost import (Builder, total_scalar_functions, compact_authoring_cfg,
                                         fold_authoring_constants, render_assembly)


PROGRAM = """
def run(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s) < 2 or length(s) > 1048576 or length(o) < 1048576:
        return 4294967295
    mode = byte(s,0)
    if mode == 82:
        if reader(s,1) == 0 or length(s) <= 56:
            return 4294967295
        store(o,0,104)
        store(o,1,105)
        store(o,2,97)
        store(o,3,45)
        store(o,4,97)
        store(o,5,115)
        store(o,6,109)
        store(o,7,46)
        store(o,8,118)
        store(o,9,49)
        store(o,10,32)
        store(o,11,104)
        store(o,12,101)
        store(o,13,112)
        store(o,14,116)
        store(o,15,97)
        store(o,16,46)
        store(o,17,104)
        store(o,18,105)
        store(o,19,97)
        store(o,20,46)
        store(o,21,112)
        store(o,22,114)
        store(o,23,111)
        store(o,24,103)
        store(o,25,114)
        store(o,26,97)
        store(o,27,109)
        store(o,28,46)
        store(o,29,118)
        store(o,30,57)
        store(o,31,32)
        store(o,32,115)
        store(o,33,101)
        store(o,34,108)
        store(o,35,102)
        store(o,36,104)
        store(o,37,111)
        store(o,38,115)
        store(o,39,116)
        store(o,40,95)
        store(o,41,101)
        store(o,42,120)
        store(o,43,101)
        store(o,44,99)
        store(o,45,10)
        return move(s,o,56,46,length(s)-56)
    if mode == 80:
        if header(s,1) == 0 or length(s) > 700001:
            return 4294967295
        store(o,0,4)
        return move(s,o,1,1,length(s)-1)
    if length(s) < 32:
        return 4294967295
    start = 0
    i = 1
    while i < 4:
        c = byte(s,i)
        if c < 48 or c > 57:
            return 4294967295
        start = start*10+c-48
        i = i+1
    if mode == 83:
        size = graph(s,4,start)
        if size != 0:
            return source(s,o,start,size)
    if mode == 70:
        return records(s,o,start)
    return 4294967295

def move(s:readbuf,o:mutbuf,offset:u64,out:u64,size:u64) -> u64:
    i = 0
    while i+8 <= size:
        store_word(o,out+i,load_word(s,offset+i))
        i = i+8
    while i < size:
        store(o,out+i,byte(s,offset+i))
        i = i+1
    return out+size

def graph(s:readbuf,at:u64,start:u64) -> u64:
    if at+24 > length(s):
        return 0
    n = load_word(s,at)
    components = load_word(s,at+8)
    if n > 256 or start >= n or components > n or components < 4 or load_word(s,at+16) != 4:
        return 0
    size = 24+40*n+n*n
    if at+size >= length(s):
        return 0
    return size

def header(s:readbuf,at:u64) -> u64:
    if at+34 > length(s) or syntax(s,at) == 0:
        return 0
    version = byte(s,at+30)
    if (version != 56 and version != 57) or byte(s,at+31) != 32:
        return 0
    i = 32
    while i <= 80 and at+i < length(s):
        c = byte(s,at+i)
        if c == 10:
            if i > 32:
                return i+1
            return 0
        if c < 97 or c > 122:
            if i == 32 or (c != 95 and (c < 48 or c > 57)):
                return 0
        i = i+1
    return 0

def source(s:readbuf,o:mutbuf,start:u64,size:u64) -> u64:
    at = 4+size
    head = header(s,at)
    if head == 0:
        return 4294967295
    pos = move(s,o,at,8,head)
    previous = head
    i = 0
    n = load_word(s,4)
    next = n
    while i < n:
        begin = load_word(s,36+i*40)
        end = load_word(s,44+i*40)
        if begin < previous or end <= begin or end > length(s)-at:
            return 4294967295
        if end-begin < 9 or function(s,at+begin) == 0 or close(s,at+end-5) == 0:
            return 4294967295
        while previous < begin:
            if byte(s,at+previous) != 10:
                return 4294967295
            previous = previous+1
        if start <= i and i < next:
            if pos+end-begin > 275008:
                if i == start:
                    return 4294967295
                next = i
            else:
                pos = move(s,o,at+begin,pos,end-begin)
        previous = end
        i = i+1
    while previous < length(s)-at:
        if byte(s,at+previous) != 10:
            return 4294967295
        previous = previous+1
    if next == n:
        next = 0
    store_word(o,0,next)
    return pos

def records(s:readbuf,o:mutbuf,start:u64) -> u64:
    part = byte(s,4)
    head = header(s,5)
    if part < 48 or part > 51 or head == 0:
        return 4294967295
    name = head-33
    at = 5+head
    size = graph(s,at,start)
    if size == 0:
        return 4294967295
    n = load_word(s,at)
    cursor = at+size
    pos = move(s,o,at,16,size)
    store_word(o,pos,part-48)
    store_word(o,pos+8,start)
    store_word(o,pos+24,name)
    store(o,pos+32,byte(s,35)-48)
    out = move(s,o,37,pos+33,name)
    room = 900016-out
    first = cursor
    i = start
    while i < n:
        if cursor+8 > length(s):
            return 4294967295
        body = load_word(s,cursor)
        if body < 2 or body > room-8:
            return 4294967295
        if cursor-first+8+body > room:
            if length(s)-first < room:
                return 4294967295
            store_word(o,0,i)
            store_word(o,8,cursor-first)
            store_word(o,pos+16,i)
            return move(s,o,first,out,cursor-first)
        if cursor+8+body > length(s):
            return 4294967295
        if byte(s,cursor+8) != 123 or byte(s,cursor+7+body) != 125:
            return 4294967295
        cursor = cursor+8+body
        i = i+1
    if cursor != length(s):
        return 4294967295
    store_word(o,0,0)
    store_word(o,8,cursor-first)
    store_word(o,pos+16,n)
    return move(s,o,first,out,cursor-first)
"""

WORDS = {"reader": "hia-asm.v1 hepta.hia.program.v9 assembly_core_frontend\n",
         "syntax": "hia-asm.v1 hepta.hia.program.v", "function": "fn f", "close": "\nend\n"}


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
