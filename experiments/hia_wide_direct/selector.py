"""Author the HIA flat and object source selector for the complete MCP corpus."""
import ast
from pathlib import Path
import sys

ROOT = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(ROOT))
from tools.generate_hia_selfhost import (Builder, total_scalar_functions, compact_authoring_cfg,
                                         fold_authoring_constants, render_assembly)


PROGRAM = """
def run(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s) < 44 or length(s) > 1048576 or length(o) < 1048576:
        return 4294967295
    mode = byte(s,0)
    if mode != 102 and mode != 111 and mode != 70 and mode != 79:
        return 4294967295
    if syntax(s,1) == 0 or byte(s,32) != 32 or byte(s,length(s)-1) != 10:
        return 4294967295
    if byte(s,31) != 56 and byte(s,31) != 57:
        return 4294967295
    start = 33
    while start < length(s) and byte(s,start) != 10:
        c = byte(s,start)
        if start >= 97 or (c != 95 and (c < 97 or c > 122) and (c < 48 or c > 57)):
            return 4294967295
        start = start+1
    if start == 33 or function(s,start+1) == 0:
        return 4294967295
    n = 0
    if mode == 70 or mode == 79:
        store(o,0,72)
        store(o,1,66)
        store(o,2,82)
        store(o,3,49)
        n = 4
    i = 1
    if mode == 79 or mode == 111:
        while i < 33:
            store(o,n,byte(s,i))
            i = i+1
            n = n+1
        store(o,n+0,115)
        store(o,n+1,101)
        store(o,n+2,108)
        store(o,n+3,102)
        store(o,n+4,104)
        store(o,n+5,111)
        store(o,n+6,115)
        store(o,n+7,116)
        store(o,n+8,95)
        store(o,n+9,101)
        store(o,n+10,108)
        store(o,n+11,102)
        n = n+12
        i = start
    if n+length(s)-i > length(o):
        return 4294967295
    while i < length(s):
        store(o,n,byte(s,i))
        i = i+1
        n = n+1
    return n

"""
WORDS = {"syntax":"hia-asm.v1 hepta.hia.program.v", "function":"fn f"}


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
