"""Generate the HIA-only MCP application transports and frame writer."""
import ast
from hashlib import sha256
import importlib.util
from pathlib import Path
import sys

ROOT = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(ROOT))
from tools.generate_hia_selfhost import (Builder, total_scalar_functions, compact_authoring_cfg,
                                         fold_authoring_constants, render_assembly)

MIB = 1 << 20
# Match the retained output limits and scratch of each original call.
BUDGETS = {
    "bridge": (8*MIB, 4096), "audit": (16*MIB, 4096),
    "service": (9586525, 65536), "framer": (64*MIB, 4096), "hash": (32, 4096),
}


def filter_program(role):
    path = ROOT/"tools/generate_hia_native_filter.py"
    if sha256(path.read_bytes()).hexdigest() != "28ab8964f5ff1531cdf035abdc1eae1466b7297a563931f2925b602ca0aec480":
        raise ValueError("filter author changed")
    spec = importlib.util.spec_from_file_location("private_filter", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.WIRE_BYTES = 64*MIB
    mod.OUTPUT_OFFSET = mod.WIRE_BYTES+4096
    output, scratch = BUDGETS[role]
    return render_assembly(mod.document(output_bytes=output, workspace_bytes=scratch,
                                        module="selfhost_exec")).encode()


def assembly(program, module):
    nodes = ast.parse(program).body
    names = {node.name: "f" + str(i) for i, node in enumerate(nodes)}
    sigs = {n.name: ([a.annotation.id for a in n.args.args], n.returns.id) for n in nodes}
    total = total_scalar_functions(nodes)
    functions = []
    for n in nodes:
        b = Builder(n, names, sigs, total)
        b.statements(n.body)
        functions.append({"name": names[n.name], "params": [b.param(x) for x in b.params],
                          "returns": [b.returns], "effects": ["read", "write", "trap"],
                          "entry": "b0", "blocks": b.blocks})
    doc = {"schema": "hepta.hia.program.v9", "module": module, "functions": functions}
    return render_assembly(fold_authoring_constants(compact_authoring_cfg(doc))).encode()


COPY = """
def move(s:readbuf,o:mutbuf,at:u64,dest:u64,n:u64) -> u64:
    i = 0
    while i+8 <= n:
        store_word(o,dest+i,load_word(s,at+i))
        i = i+8
    while i < n:
        store(o,dest+i,byte(s,at+i))
        i = i+1
    return dest+n
"""


def number(tag):
    return int.from_bytes(tag.encode("ascii"), "little")


BOOTSTRAP = f"""
def enter(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s) == 0 or length(s)+16 > length(o):
        return 4294967295
    store_word(o,0,{number("HIAFLT01")})
    store_word(o,8,length(s))
    return move(s,o,0,16,length(s))
"""

# Mode L produces one length-prefixed record. Mode S also takes two
# binary SHA-256 digests from the independently built HIA hash command.
FRAMER = f"""
def enter(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s) < 2 or length(s) > 67108864:
        return 4294967295
    mode = byte(s,0)
    if mode == 76:
        if length(s) > 16777217 or length(s)+7 > length(o):
            return 4294967295
        store_word(o,0,length(s)-1)
        return move(s,o,1,8,length(s)-1)
    if mode == 66:
        return frame(s,o,{number("HIAJBP01")},18,0)
    if mode == 65:
        return frame(s,o,{number("HIARAU05")},21,0)
    if mode == 83:
        return frame(s,o,{number("HIAMSP03")},24,64)
    return 4294967295

def frame(s:readbuf,o:mutbuf,magic:u64,roles:u64,extra:u64) -> u32:
    if length(s) < 1+extra+9*roles or length(s)+7 > length(o):
        return 4294967295
    offset = 1+extra
    i = 0
    while i < roles:
        if offset+8 > length(s):
            return 4294967295
        size = load_word(s,offset)
        limit = 1048576
        if extra == 64 and i >= 22:
            limit = 16777216
        if size == 0 or size > limit:
            return 4294967295
        offset = offset+8+size
        i = i+1
    if offset != length(s):
        return 4294967295
    store_word(o,0,magic)
    dest = move(s,o,1,8+8*roles,extra)
    offset = 1+extra
    i = 0
    while i < roles:
        size = load_word(s,offset)
        store_word(o,8+8*i,size)
        dest = move(s,o,offset+8,dest,size)
        offset = offset+8+size
        i = i+1
    return dest
"""


def main(target):
    target.mkdir(mode=0o700)
    for key in BUDGETS:
        (target/(key+"_filter.hepta")).write_bytes(filter_program(key))
    (target/"transport.hepta").write_bytes(assembly(BOOTSTRAP+COPY, "selfhost_exec"))
    (target/"framer.hepta").write_bytes(assembly(FRAMER+COPY, "direct_bundle"))


if __name__ == "__main__":
    main(Path(sys.argv[2]))
