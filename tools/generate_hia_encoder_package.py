"""Generate the bounded HIAREL01 writer for the two installed encoder packages."""
import ast
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

from tools.generate_hia_selfhost import (Builder, total_scalar_functions, compact_authoring_cfg,
                                         fold_authoring_constants, render_assembly)

ROLES = ("profile.json", "manifest.json", "machine-encoding.image.bin")

# P and Q take raw 32-byte digests and return the canonical release profiles.
# R carries a profile. E carries a profile, manifest and encoder image.
# Every field is a nonempty byte string preceded by its little-endian u64 length.
# There is no caller-controlled pathname, file mode, count or optional tail.
PROGRAM = f"""
def pack(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    n = length(s)
    if n < 10 or n > 1048576 or length(o) < 1048576:
        return 4294967295
    tag = byte(s,0)
    if tag == 80:
        if n != 33:
            return 4294967295
        start = plain(o,0)
        end = encode(s,1,o,middle(o,start))
        return finish(o,end)
    if tag == 81:
        if n != 65:
            return 4294967295
        last = encode(s,33,o,pinned(o,0))
        off = middle(o,quote(o,last))
        return finish(o,encode(s,1,o,off))
    count = 1
    if tag == 69:
        count = 3
    elif tag != 82:
        return 4294967295
    store_word(o,0,3544416767357045064)
    store_word(o,8,count)
    store_word(o,16,0)
    at = 24
    pos = 1
    i = 0
    while i < count:
        if n-pos < 8:
            return 4294967295
        size = load_word(s,pos)
        pos = pos+8
        if size == 0 or size > n-pos:
            return 4294967295
        k = {len(ROLES[0])}
        if i == 1:
            k = {len(ROLES[1])}
        if i == 2:
            k = {len(ROLES[2])}
        if at+24+k+size > 1048576:
            return 4294967295
        store_word(o,at,k)
        store_word(o,at+8,256)
        store_word(o,at+16,size)
        at = name(o,at+24,i)
        j = 0
        while j+8 <= size:
            store_word(o,at+j,load_word(s,pos+j))
            j = j+8
        while j < size:
            store(o,at+j,byte(s,pos+j))
            j = j+1
        at = at+size
        pos = pos+size
        i = i+1
    if pos != n:
        return 4294967295
    return at

def name(o:mutbuf,at:u64,role:u64) -> u64:
    if role == 0:
        return name0(o,at)
    if role == 1:
        return name1(o,at)
    return name2(o,at)

def encode(s:readbuf,pos:u64,o:mutbuf,at:u64) -> u64:
    i = 0
    while i < 32:
        v = byte(s,pos+i)
        store(o,at+2*i,hexchar(v >> 4))
        store(o,at+2*i+1,hexchar(v & 15))
        i = i+1
    return at+64

def hexchar(x:u64) -> u64:
    if x < 10:
        return x+48
    return x+87
"""

TEXT = {
    "plain": '{\n  "encoder": null',
    "pinned": '{\n  "encoder": "',
    "quote": '"',
    "middle": ',\n  "schema": "hepta.hia.machine-encoding-release-profile.v1",\n  "source_manifest_sha256": "',
    "finish": '"\n}\n',
}


def literal(name, text):
    code = [f"def {name}(o:mutbuf, at:u64) -> u64:"]
    data = text.encode("ascii")
    for i in range(0, len(data), 8):
        chunk = data[i:i+8]
        if len(chunk) == 8:
            code.append(f"    store_word(o,at+{i},{int.from_bytes(chunk, 'little')})")
        else:
            for j, value in enumerate(chunk, i):
                code.append(f"    store(o,at+{j},{value})")
    code.append(f"    return at+{len(text)}")
    return "\n".join(code) + "\n"


def generate():
    labels = "".join(literal(f"name{i}", name) for i, name in enumerate(ROLES))
    nodes = ast.parse(PROGRAM + labels + "".join(literal(k, v) for k, v in TEXT.items())).body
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
