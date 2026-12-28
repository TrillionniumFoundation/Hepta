"""Generate the HIA word scanner, iterative SCC traversal and weighted partition serializer."""
import ast
from pathlib import Path
import sys

ROOT = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(ROOT))
from tools.generate_hia_selfhost import (Builder, total_scalar_functions, compact_authoring_cfg,
                                         fold_authoring_constants, render_assembly)


# Word addresses within an 80-byte row for each rank, in order:
# count, source start, source end, index, low, next edge, active, component, edge limit.
# Four 256-word arrays start at 20480. The 256x256 call matrix starts at 65536.
# In an eight-byte word the subtraction test may flag extra bytes above the
# first zero. Only its lowest flag is used. Shifting the isolated bit into
# position 8*k and multiplying by 0x0020406080a0c0e0 puts k in the top 3 bits.
# Calls use one bit per byte, so their lowest set bit is already at 8*k.


def newline_lanes(base):
    """Check two unaligned words, taking only the earliest matching byte."""
    return f"""        a = load_word(s,i+{base}) ^ 723401728380766730
        b = load_word(s,i+{base + 8}) ^ 723401728380766730
        left = (a - 72340172838076673) & (a ^ 9259542123273814144) & 9259542123273814144
        right = (b - 72340172838076673) & (b ^ 9259542123273814144) & 9259542123273814144
        if (left | right) != 0:
            hits = choose(left != 0,left,right)
            low = (hits & (0 - hits)) >> 7
            return i + {base} + choose(left != 0,0,8) + ((low * 9077982473797856) >> 61)
"""


NEWLINE_LANES = "".join(newline_lanes(base) for base in range(0, 128, 16))
PROGRAM = f"""
def compile(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 36 or length(s) > 1048576:
        return 4294967295
    if length(w) < 131072 or length(o) < 80000:
        return 4294967294
    parts = byte(s,0)
    if parts < 2 or parts > 64:
        return 4294967295
    fill_range(w,0,131072,0)
    count = scan(s,w)
    if count < parts or count > 256:
        return 4294967295
    groups = visit(w,count)
    if groups < parts or groups > count:
        return 4294967295
    if split(w,groups,parts) != 1:
        return 4294967295
    return write_result(w,o,count,groups,parts)

def number(s:readbuf, start:u64, end:u64, stop:u64) -> u64:
    i = start
    result = 0
    while i < end and byte(s,i) != stop:
        value = byte(s,i)
        if value < 48 or value > 57 or i >= start + 3:
            return 256
        result = result * 10 + value - 48
        i = i + 1
    if i == start or i == end or (i > start + 1 and byte(s,start) == 48):
        return 256
    return result

def find(s:readbuf, start:u64, end:u64, repeated:u64) -> u64:
    i = start
    while i + 8 <= end:
        x = load_word(s,i) ^ repeated
        hits = ((x - 72340172838076673) & (x ^ 9259542123273814144)) & 9259542123273814144
        if hits != 0:
            low = (hits & (0 - hits)) >> 7
            return i + ((low * 9077982473797856) >> 61)
        i = i + 8
    while i < end and byte(s,i) != (repeated & 255):
        i = i + 1
    return i

def newline(s:readbuf, start:u64, end:u64) -> u64:
    i = start
    while i + 128 <= end:
{NEWLINE_LANES}        i = i + 128
    return find(s,i,end,723401728380766730)

# The equal scanner may see the following line in its last word. It clips
# every candidate at the exclusive end of the current line.
def equal(s:readbuf,start:u64,end:u64) -> u64:
    i = start
    if i + 16 <= length(s):
        a = load_word(s,i) ^ 4412750543122677053
        b = load_word(s,i+8) ^ 4412750543122677053
        left = (a - 72340172838076673) & (a ^ 9259542123273814144) & 9259542123273814144
        right = (b - 72340172838076673) & (b ^ 9259542123273814144) & 9259542123273814144
        if (left | right) != 0:
            hits = choose(left != 0,left,right)
            low = (hits & (0 - hits)) >> 7
            pos = i + choose(left != 0,0,8) + ((low * 9077982473797856) >> 61)
            return choose(pos < end,pos,end)
        i = i + 16
        if i >= end:
            return end
    while i + 8 <= length(s):
        x = load_word(s,i) ^ 4412750543122677053
        hits = (x - 72340172838076673) & (x ^ 9259542123273814144) & 9259542123273814144
        if hits != 0:
            low = (hits & (0 - hits)) >> 7
            pos = i + ((low * 9077982473797856) >> 61)
            return choose(pos < end,pos,end)
        i = i + 8
        if i >= end:
            return end
    return find(s,i,end,4412750543122677053)

def line(s:readbuf, w:mutbuf, start:u64, end:u64, rank:u64) -> u64:
    i = equal(s,start,end)
    if i == end:
        return 1
    store_word(w,rank*80,load_word(w,rank*80) + 1)
    # end names a real newline, so this eight-byte read includes at most that newline.
    if i + 7 <= end and (load_word(s,i) & 72057594037862400) == 11378211814572032:
        j = end - 3
        while j > i and byte(s,j) != 102:
            j = j - 1
        if j <= i or j + 3 >= end or byte(s,end-2) != 34 or byte(s,end-1) != 125:
            return 0
        target = number(s,j+1,end,34)
        if target == 0 or target > 255:
            return 0
        store(w,65536 + rank*256 + target,1)
        if target >= load_word(w,rank*80+64):
            store_word(w,rank*80+64,target+1)
    return 1

def scan(s:readbuf,w:mutbuf) -> u64:
    i = 1
    n = 0
    closed = 1
    while i < length(s):
        start = i
        i = newline(s,start,length(s))
        if i == length(s):
            return 0
        if start == 1:
            if i - start < 32 or byte(s,1) != 104:
                return 0
        else:
            if start + 4 <= i and byte(s,start) == 102 and byte(s,start+1) == 110 and byte(s,start+2) == 32 and byte(s,start+3) == 102:
                if n >= 256 or closed != 1 or number(s,start+4,i,40) != n:
                    return 0
                store_word(w,80*n+8,start-1)
                n = n + 1
                closed = 0
            else:
                if i == start + 3 and byte(s,start) == 101 and byte(s,start+1) == 110 and byte(s,start+2) == 100:
                    if closed != 0:
                        return 0
                    store_word(w,80*(n-1)+16,i)
                    closed = 1
                else:
                    if start != i:
                        if closed != 0 or n == 0 or line(s,w,start,i,n-1) != 1:
                            return 0
        i = i + 1
    if closed == 0:
        return 0
    return n

def remove(w:mutbuf, size:u64, x:u64, group:u64) -> u64:
    top = size
    done = 0
    while done == 0 and top != 0:
        top = top - 1
        item = load_word(w,20480 + top*8)
        store_word(w,80*item+48,0)
        store_word(w,80*item+56,group)
        store_word(w,24576+group*8,load_word(w,24576+group*8)+load_word(w,item*80))
        if item == x:
            done = 1
    return top

def visit(w:mutbuf,n:u64) -> u64:
    start = 0
    index = 0
    groups = 0
    top = 0
    while start < n:
        if load_word(w,start*80+24) == 0:
            depth = 1
            store_word(w,22528,start)
            while depth > 0:
                x = load_word(w,22528+8*(depth-1))
                if load_word(w,x*80+24) == 0:
                    index = index + 1
                    store_word(w,x*80+24,index)
                    store_word(w,x*80+32,index)
                    store_word(w,x*80+48,1)
                    store_word(w,20480+8*top,x)
                    top = top + 1
                y = load_word(w,x*80+40)
                stop = load_word(w,x*80+64)
                if stop > n:
                    return 0
                row = 65536 + 256*x
                while y + 8 <= stop and load_word(w,row+y) == 0:
                    y = y + 8
                while y < stop and byte(w,row+y) == 0:
                    y = y + 1
                if y < stop:
                    store_word(w,x*80+40,y+1)
                    if load_word(w,y*80+24) == 0:
                        store_word(w,22528+8*depth,y)
                        depth = depth + 1
                    else:
                        if load_word(w,y*80+48) == 1 and load_word(w,y*80+24) < load_word(w,x*80+32):
                            store_word(w,x*80+32,load_word(w,y*80+24))
                else:
                    if load_word(w,x*80+24) == load_word(w,x*80+32):
                        if x == 0:
                            if top != 1:
                                return 0
                            top = 0
                            store_word(w,48,0)
                        else:
                            top = remove(w,top,x,groups)
                            groups = groups + 1
                    depth = depth - 1
                    if depth > 0:
                        parent = load_word(w,22528+8*(depth-1))
                        if load_word(w,x*80+32) < load_word(w,parent*80+32):
                            store_word(w,parent*80+32,load_word(w,x*80+32))
        start = start + 1
    if top != 0 or index != n:
        return 0
    store_word(w,56,groups)
    store_word(w,24576+groups*8,load_word(w,0))
    return groups+1

def split(w:mutbuf,groups:u64,parts:u64) -> u64:
    remaining = 0
    j = 0
    while j < groups:
        remaining = remaining + load_word(w,24576+j*8)
        j = j + 1
    at = 0
    p = 0
    while p < parts:
        stop = groups - (parts-p-1)
        start = at
        used = 0
        while at < stop and (at == start or p+1 == parts or used*(parts-p) < remaining):
            used = used + load_word(w,24576+at*8)
            store_word(w,26624+at*8,p)
            at = at + 1
        if at == start or used > remaining:
            return 0
        remaining = remaining - used
        p = p + 1
    if remaining != 0 or at != groups:
        return 0
    return 1

def write_result(w:mutbuf,o:mutbuf,n:u64,groups:u64,parts:u64) -> u64:
    store_word(o,0,n)
    store_word(o,8,groups)
    store_word(o,16,parts)
    i = 0
    while i < n:
        at = 24+i*40
        group = load_word(w,80*i+56)
        owner = load_word(w,26624+group*8)
        store_word(o,at,load_word(w,80*i))
        store_word(o,at+8,load_word(w,80*i+8))
        store_word(o,at+16,load_word(w,80*i+16))
        store_word(o,at+24,group)
        store_word(o,at+32,owner)
        j = 0
        row = 65536 + i*256
        base = 24 + n*40 + i*n
        while j + 8 <= n:
            used = load_word(w,row+j)
            store_word(o,base+j,used)
            while used != 0:
                delta = ((used & (0-used)) * 9077982473797856) >> 61
                target = load_word(w,26624+load_word(w,80*(j+delta)+56)*8)
                if target > owner:
                    return 4294967295
                used = used & (used - 1)
            j = j + 8
        while j < n:
            used = byte(w,row+j)
            if used == 1:
                target = load_word(w,26624+load_word(w,80*j+56)*8)
                if target > owner:
                    return 4294967295
            store(o,base+j,used)
            j = j+1
        i = i+1
    return 24+n*40+n*n
"""


def generate():
    nodes = ast.parse(PROGRAM).body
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
