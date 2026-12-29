"""Keep an uncalled, void, constant-only adapter binding in a private HIA image."""
from __future__ import annotations

import ast
from pathlib import Path
from struct import pack
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "hia_a64_named")]
import named_source as named
from named_source import bulk, src, need
from hepta.hia_machine_aarch64_direct import A64Code


def edit(nodes, key, old, new):
    index = next(i for i,n in enumerate(nodes) if n.name == key)
    text = ast.unparse(nodes[index])
    need(text.count(old) == 1, "syntax anchor " + key + " " + old)
    nodes[index] = ast.parse(text.replace(old, new)).body[0]


def eat(token):
    data = token.encode()
    words = [int.from_bytes(data[i:i+8], "little") for i in range(0,32,8)]
    return "eat(arena, " + ", ".join(map(str,[len(data),*words])) + ") == 1"


def reader():
    nodes = named.symbolic_reader()
    old = """result = kind_width(typ(arena))
    must(arena, 26, 8386658421572968489, 8587348958965278835, 7021802503053535602, 10608)"""
    edit(nodes, "named_fn", old, f"""result = 0
    if {eat(") effects()")}:
        if expected == 0 or expected + 1 != load_word(o, 876064) or arity != 0:
            fail(arena)
            return 0
    else:
        result = kind_width(typ(arena))
        must(arena, 26, 8386658421572968489, 8587348958965278835, 7021802503053535602, 10608)
    store_word(o, 876096, result)""")
    edit(nodes, "named_instruction", "if eat(arena, 4, 678716786, 0, 0, 0) == 1:",
         f"""if {eat("ret()")}:
        if load_word(o, 876032) != 0 or load_word(o, 876096) != 0:
            fail(arena)
            return 0
        row(o, start, 3, 0, 0, 0, 0)
    elif eat(arena, 4, 678716786, 0, 0, 0) == 1:""")
    edit(nodes, "named_expression", "tag = opcode(arena)", """tag = opcode(arena)
    if load_word(o, 876096) == 0:
        if tag != 6 or d >= 64 or width != 64:
            fail(arena)
            return 0
        if load_word(o, 858112 + 8 * d) != 64:
            fail(arena)
            return 0""")
    return nodes


def update_compiler(nodes):
    # Use the immutable function row for the return count. Keeping one
    # more loop-carried scalar would exceed the prior x86 path's 16 slots.
    nodes.extend(ast.parse("""
def binding_results(arena:mutbuf, fn:u64) -> u64:
    offset = load_word(arena, 858112 + 64 + fn * 8)
    row = load_word(arena, 858112 + 4096 + offset * 8)
    return choose(load_word(arena, row + 24) == 0, 0, 1)
""").body)
    edit(nodes, "index_rows", "n = n + 1", """if width == 0 and (imm != 0 or n == 0 or n + 1 != functions):
                return 0
            n = n + 1""")
    edit(nodes, "index_rows", "if tag == 2:", """if tag == 2:
            if binding_results(arena, fn) == 0 and (count != 0 or blocks != 0):
                return 0""")
    edit(nodes, "index_rows", "if count != 1 or d != 0", "if count != binding_results(arena, fn) or d != 0")
    edit(nodes, "index_rows", "if tag == 3:", """if binding_results(arena, fn) == 0 and tag != 3 and tag != 6:
                return 0
            if tag == 3:""")
    edit(nodes, "lower", "if descriptor == 0 or load_word(arena, descriptor + 16) != count:",
         "if descriptor == 0 or load_word(arena, descriptor + 24) == 0 or load_word(arena, descriptor + 16) != count:")
    old = "load(o, arena, 0, 64 + load_word(arena, start), 0)"
    edit(nodes, "compile", old, "if count == 1:\n                " + old)


def assembly():
    entry = src.ENTRY.replace("    k = widen(read(o, w))", """    k = widen(read(o, w))
    if k > 858112:
        k = widen(named_read(o, w))""")
    startup = entry + src.cold.START[src.cold.START.index("    used = 8192 + m"):]
    compiler = src.compiler_nodes()
    names = {n.name:n for n in compiler}
    limit = [n for n in ast.walk(names["index_rows"]) if isinstance(n,ast.Compare) and ast.unparse(n) == "tag > 33"]
    need(len(limit) == 1 and len(bulk.ref.TAGS) == 42, "known opcodes")
    limit[0].comparators[0] = ast.Constant(41)
    for i, (width, arity) in enumerate(((0,5), (128,1), (0,1), (64,2), (0,3), (0,2), (0,3), (0,4)),34):
        test = f"if tag == {i}:\n    return choose(width == {width} and count == {arity} and imm == 0, 1, 0)"
        names["valid"].body.insert(0, ast.parse(test).body[0])
    lower = names["lower"].body
    need(ast.unparse(lower[5]) == "start = row + 40", "operand layout")
    lower[6:6] = ast.parse(bulk.EMIT + bulk.LOWER + bulk.MOVE).body
    update_compiler(compiler)
    nodes = [*ast.parse(startup).body, *ast.parse(src.compose.MAIN).body[1:3],
             *src.frontend_nodes(), *named.numeric_reader(), *reader(), *compiler,
             *ast.parse(src.cold.ASSEMBLE).body, *src.runtime_nodes()]
    code = ast.unparse(ast.fix_missing_locations(ast.Module(body=nodes, type_ignores=[])))
    return src.compact(src.cold.author.source(text=code, module="selfhost_exec"))


def binding(raw):
    # First verify the full program and the inverse dense-ID mapping.
    view, _ = named.number(raw)
    doc = src.asm.assemble_program(view).as_dict()
    fs = doc["functions"]
    need(2 <= len(fs) <= 192, "requires entry and trailing function")
    last = fs[-1]
    need(last["returns"] == [] and last["params"] == [] and last["effects"] == [] and
         len(last["blocks"]) == 1 and last["entry"] == "b0", "trailing void binding")
    body = last["blocks"][0]
    need(body["params"] == [] and body["term"] == {"op":"ret", "values":[]} and
         len(body["ops"]) <= 64, "one void block, at most 64 constants")
    for fn in fs[:-1]:
        for block in fn["blocks"]:
            need(all(ins["op"] != "call" or ins["attrs"]["function"] != last["name"]
                     for ins in block["ops"]), "calls into anonymous binding forbidden")
    # Encode the other functions independently, then append the full body.
    # The final void function has no calls or external relocations.
    prefix = dict(doc, functions=fs[:-1])
    unit = bulk.ref.admit(src.asm.render_assembly(prefix).encode())
    rows = unit.rows + 3 + len(body["ops"])
    need(rows <= 16000 and len(unit.packet) + (3+len(body["ops"]))*40 <= 858112, "SSA capacity")
    compiled = bulk.ref.reference(unit)
    code = A64Code()
    code.push("x29")
    code.mov_rr("x29", "sp")
    code._word(0xd14003ff | 8 << 10)
    constants = []
    for i, op in enumerate(body["ops"]):
        need(op["op"] == "const" and op["args"] == [] and
             op["out"] == [{"name":"v"+str(i),"type":"u64"}], "only u64 constants")
        value = int(op["attrs"]["value"])
        constants.append(value)
        code.mov_imm("x9",value)
        slot = (64+i)*2
        for register, index in ((9,slot),(31,slot+1)):
            code._word(0xf9000000 | index << 10 | 31 << 5 | register)
    code.leave()
    code.ret()
    body_bytes, relocations = code.finalize()
    need(not relocations and len(compiled) + len(body_bytes) <= 786432, "text capacity")
    return compiled, bytes(body_bytes), constants


def oracle(raw):
    try:
        return named.oracle(raw)
    except ValueError:
        if b"-> ()" not in raw or src.asm.assemble_program(raw).as_dict()["functions"][-1]["returns"]:
            raise
        first, last, _ = binding(raw)
    code = first+last
    rows = src.statements()
    labels = {}
    pc = 240
    for op, d, _, _ in rows:
        if op == "label":
            need(d not in labels, "label")
            labels[d] = pc
        else:
            pc += 4
    need(pc <= 8192, "entry overlaps text")
    startup = bytearray()
    for op, d, a, b in rows:
        if op != "label":
            startup.extend(pack("<I", src.layout.statement(op,d,a,b,240+len(startup),labels)))
    image, _ = src.layout.expected(code)
    return image[:240] + bytes(startup).ljust(8192-240,b"\x00") + image[8192:]
