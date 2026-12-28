"""Author the v9 HIA fixed eight-member release writer. The deployed producer runs the assembly."""
import ast
from pathlib import Path
import sys

ROOT = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(ROOT))
from tools.generate_hia_selfhost import (Builder, total_scalar_functions, compact_authoring_cfg,
                                         fold_authoring_constants, render_assembly)

ROLES = ("hia-compiler", "hia-mcp-service", "hia-native", "hia-pack", "hia-planner",
         "hia-release", "hia-select", "hia-writer")

# Two cursor fields and eight file sizes, all decimal digits. Each invocation
# sees one 512 KiB payload slice or the exact tail for the specified role.
PROGRAM = """
def pack(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s) < 81 or length(s) > 524368 or length(o) < 1048576:
        return 4294967295
    role = decimal(s,0)
    offset = decimal(s,8)
    if role >= 8 or offset > 67108864 or (offset & 524287) != 0:
        return 4294967295
    total = 303
    i = 0
    while i < 8:
        size = decimal(s,16+8*i)
        if size < 64 or size > 67108864:
            return 4294967295
        total = total+size
        i = i+1
    if total > 67108864:
        return 4294967295
    n = decimal(s,16+8*role)
    if offset >= n:
        return 4294967295
    batch = n-offset
    if batch > 524288:
        batch = 524288
    if batch+80 != length(s):
        return 4294967295
    at = 0
    if offset == 0:
        if load_word(s,80) & 72057594037927935 != 282584257676671:
            return 4294967295
        if role == 0:
            store_word(o,0,3544416767357045064)
            store_word(o,8,8)
            store_word(o,16,0)
            at = 24
        end = name(o,at+24,role)
        store_word(o,at,end-at-24)
        store_word(o,at+8,320)
        store_word(o,at+16,n)
        at = end
    i = 0
    while i+8 <= batch:
        store_word(o,at+i,load_word(s,80+i))
        i = i+8
    while i < batch:
        store(o,at+i,byte(s,80+i))
        i = i+1
    return at+batch

def decimal(s:readbuf,at:u64) -> u64:
    i = 0
    n = 0
    while i < 8:
        c = byte(s,at+i)
        if c < 48 or c > 57:
            return 100000000
        n = n*10+c-48
        i = i+1
    return n

def name(o:mutbuf,at:u64,role:u64) -> u64:
"""
for i in range(7):
    PROGRAM += f"    if role == {i}:\n        return name{i}(o,at)\n"
PROGRAM += "    return name7(o,at)\n"


def literal(name, text):
    code = [f"def {name}(o:mutbuf, at:u64) -> u64:"]
    for i, value in enumerate(text.encode("ascii")):
        code.append(f"    store(o,at+{i},{value})")
    code.append(f"    return at+{len(text)}")
    return "\n".join(code) + "\n"


def generate():
    nodes = ast.parse(PROGRAM + "".join(literal(f"name{i}", name) for i, name in enumerate(ROLES))).body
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
