"""Generate a self-contained HIA reader with separate local name tables."""
from __future__ import annotations

import ast
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "hia_a64_bulk_assembler")]
import bulk_source as bulk
from bulk_source import src, need
from bulk_inventory import number

# Symtab entries pack a 20-bit source index, an 8-bit length, and an index
# plus one in the high 32 bits. Every name match compares actual text bytes.
# Function tables survive until reading ends. Block and value tables reset
# per function. The compiler later reclaims all three temporary tables.
SYMBOLS = """
def named_lookup(arena:mutbuf, o:mutbuf, space:u64, define:u64) -> u64:
    start = load_word(arena, 1048544)
    pos = start
    h = 0
    while pos < load_word(arena, 1048568):
        c = byte(arena, pos)
        if c != 95 and (c < 65 or c > 90) and (c < 97 or c > 122) and (pos == start or c < 48 or c > 57):
            if pos == start:
                fail(arena)
                return 0
            store_word(arena, 1048544, pos)
            return named_table(arena, o, space, define, start, pos - start, h)
        h = (h * 131 + c) & 8191
        pos = pos + 1
        if pos - start > 128:
            fail(arena)
            return 0
    if pos == start:
        fail(arena)
        return 0
    store_word(arena, 1048544, pos)
    return named_table(arena, o, space, define, start, pos - start, h)

def named_table(arena:mutbuf, o:mutbuf, space:u64, define:u64, start:u64, size:u64, h:u64) -> u64:
    base = choose(space == 0, 877568, choose(space == 1, 881664, 889856))
    mask = choose(space == 0, 511, choose(space == 1, 1023, 8191))
    cap = choose(space == 0, 192, choose(space == 1, 256, 2240))
    tries = 0
    while tries <= cap:
        at = base + ((h + tries) & mask) * 8
        word = load_word(o, at)
        if word == 0:
            index = load_word(o, 876064 + 8 * space)
            if define == 0 or index >= cap:
                fail(arena)
                return 0
            store_word(o, 876064 + 8 * space, index + 1)
            store_word(o, at, ((index + 1) << 32) | (size << 20) | start)
            return index
        if ((word >> 20) & 255) == size:
            other = word & 1048575
            j = 0
            while j < size and byte(arena, other + j) == byte(arena, start + j):
                j = j + 1
            if j == size:
                if define != 0:
                    fail(arena)
                    return 0
                return (word >> 32) - 1
        tries = tries + 1
    fail(arena)
    return 0

def named_index(arena:mutbuf, o:mutbuf, space:u64) -> u64:
    begin = load_word(arena, 1048544)
    pos = begin
    size = load_word(arena, 1048568)
    if space == 0:
        store_word(o, 876064, 0)
        fill_range(o, 877568, 4096, 0)
    else:
        store_word(o, 876072, 0)
        store_word(o, 876080, 0)
        fill_range(o, 881664, 73728, 0)
    while pos < size and load_word(arena, 1048552) == 0:
        store_word(arena, 1048544, pos)
        if space == 0:
            if eat(arena, 3, 2125414, 0, 0, 0) == 1:
                named_lookup(arena, o, space, 1)
        else:
            if eat(arena, 4, 174354021, 0, 0, 0) == 1:
                store_word(arena, 1048544, begin)
                return 0
            if eat(arena, 6, 35645601836130, 0, 0, 0) == 1:
                named_lookup(arena, o, space, 1)
        while pos < size and byte(arena, pos) != 10:
            pos = pos + 1
        pos = pos + 1
    store_word(arena, 1048544, begin)
    return 0
"""


def symbolic_reader():
    # Keep the existing fast path and reuse its grammar. Alter only the
    # identifier reads. Constants and type widths retain decimal parsing.
    local = {"read", "fn", "params", "args", "instruction", "expression"}
    nodes = {n.name: n for n in bulk.reader() if n.name in local}
    replacements = {b"fn f":b"fn ", b"block b":b"block ", b"ret(v":b"ret(",
                    b"jump b":b"jump ", b"branch v":b"branch ", b" b":b" ",
                    b' {"function":"f':b' {"function":"', b" entry(b0)":b" entry("}

    for node in nodes.values():
        for n in ast.walk(node):
            if isinstance(n, ast.Call) and n.func.id in ("eat", "must"):
                token = b"".join(arg.value.to_bytes(8, "little") for arg in n.args[2:])[:n.args[1].value]
                if token in replacements:
                    value = replacements[token]
                    n.args[1:] = [ast.Constant(len(value))] + [
                        ast.Constant(int.from_bytes(value[i:i+8], "little")) for i in range(0,32,8)]

    def replace(fn, old, new, amount=1):
        raw = ast.unparse(nodes[fn])
        need(raw.count(old) == amount, "symbol grammar anchor " + fn + " " + old)
        nodes[fn] = ast.parse(raw.replace(old, new)).body[0]

    replace("read", "rows = 0", "named_index(arena, o, 0)\n    rows = 0")
    replace("read", "ident = decimal(arena)",
            "ident = named_lookup(arena, o, 1, 0)\n                store_word(o, 876088, ident)")
    replace("fn", "number = decimal(arena)",
            "number = named_lookup(arena, o, 0, 0)\n    named_index(arena, o, 1)")
    replace("fn", "if number != expected:", """entry_index = named_lookup(arena, o, 1, 0)
    must(arena, 1, 41, 0, 0, 0)
    if number != expected or entry_index != 0:""")
    for key in ("params", "args", "expression"):
        replace(key, "must(arena, 1, 118, 0, 0, 0)\n        ", "")
    replace("params", "ident = decimal(arena)",
            "define = choose(write == 0 or load_word(o, 876088) != 0, 1, 0)\n        "
            "ident = named_lookup(arena, o, 2, define)")
    replace("args", "decimal(arena)", "named_lookup(arena, o, 2, 0)")
    replace("instruction", "append(o, arena, decimal(arena))", "append(o, arena, named_lookup(arena, o, 2, 0))", 2)
    replace("instruction", "decimal(arena)", "named_lookup(arena, o, 1, 0)", 3)
    replace("expression", "d = decimal(arena)", "d = named_lookup(arena, o, 2, 1)")
    expr = nodes["expression"]
    matches = [n for n in ast.walk(expr) if isinstance(n, ast.If) and ast.unparse(n.test) == "tag == 13"]
    need(len(matches) == 1 and ast.unparse(matches[0].body[1]) == "imm = decimal(arena)", "call target")
    matches[0].body[1] = ast.parse("imm = named_lookup(arena, o, 0, 0)").body[0]
    for node in nodes.values():
        node.name = "named_" + node.name
        for n in ast.walk(node):
            if isinstance(n, ast.Call) and n.func.id in local:
                n.func.id = "named_" + n.func.id
    return [*nodes.values(), *ast.parse(SYMBOLS).body]


def numeric_reader():
    # A numeric b256 can be a valid symbolic name. Report it before
    # compilation so the secondary reader still has the original text.
    nodes = bulk.reader()
    fn = next(n for n in nodes if n.name == "read")
    text = ast.unparse(fn)
    anchor = "ident = decimal(arena)"
    need(text.count(anchor) == 1, "block ID anchor")
    nodes[nodes.index(fn)] = ast.parse(text.replace(anchor, anchor +
        "\n                if ident >= 256:\n                    return INVALID")).body[0]
    return nodes


def assembly():
    entry = src.ENTRY
    need(entry.count("    k = widen(read(o, w))") == 1, "entry")
    entry = entry.replace("    k = widen(read(o, w))", """    k = widen(read(o, w))
    if k > 858112:
        k = widen(named_read(o, w))""")
    startup = entry + src.cold.START[src.cold.START.index("    used = 8192 + m"):]
    compiler = src.compiler_nodes()
    names = {n.name: n for n in compiler}
    limit = [n for n in ast.walk(names["index_rows"]) if isinstance(n, ast.Compare) and ast.unparse(n) == "tag > 33"]
    need(len(limit) == 1 and len(bulk.ref.TAGS) == 42, "known opcode ranges")
    limit[0].comparators[0] = ast.Constant(41)
    for i, (width, arity) in enumerate(((0,5), (128,1), (0,1), (64,2), (0,3), (0,2), (0,3), (0,4)), 34):
        test = f"if tag == {i}:\n    return choose(width == {width} and count == {arity} and imm == 0, 1, 0)"
        names["valid"].body.insert(0, ast.parse(test).body[0])
    lower = names["lower"].body
    need(ast.unparse(lower[5]) == "start = row + 40", "operand layout")
    lower[6:6] = ast.parse(bulk.EMIT + bulk.LOWER + bulk.MOVE).body
    nodes = [*ast.parse(startup).body, *ast.parse(src.compose.MAIN).body[1:3],
             *src.frontend_nodes(), *numeric_reader(), *symbolic_reader(), *compiler,
             *ast.parse(src.cold.ASSEMBLE).body, *src.runtime_nodes()]
    code = ast.unparse(ast.fix_missing_locations(ast.Module(body=nodes, type_ignores=[])))
    return src.compact(src.cold.author.source(text=code, module="selfhost_exec"))


def oracle(raw):
    try:
        return bulk.oracle(raw)
    except ValueError:
        view, mapping = number(raw)
        need(mapping["changed_bindings"] > 0, "no name transformation")
        return bulk.oracle(view)
