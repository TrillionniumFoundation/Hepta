"""Author an explicit ARM64 extension in HIA. Keep prior ABI and private sources intact."""
from __future__ import annotations

import ast
from pathlib import Path
from struct import pack
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "hia_a64_copy"), str(HERE.parent / "hia_a64_assembler")]
from extend import EMIT, need, retain_kinds, src
import bulk_reference as ref


# Parser-only state in the existing scratch space, after the 2,240 kind tags.
# 0 idle, 1 borrowed, 2/3/4 passing through casts, 5 copied awaiting loan.end.
# Always reject a loan crossing a terminator, block or function boundary.
LIFETIME = """
def bulk_check(arena:mutbuf, o:mutbuf, start:u64, tag:u64, width:u64, d:u64, count:u64) -> u64:
    if load_word(arena, 1048552) != 0 or start > 858072:
        fail(arena)
        return 0
    active = load_word(o, 876032)
    if tag < 34 and active == 0:
        return 0
    if count > 5 or start + 40 + count * 8 > 858112:
        fail(arena)
        return 0
    i = 0
    while i < count:
        slot = load_word(o, start + 40 + 8 * i)
        if slot >= 2240:
            fail(arena)
            return 0
        i = i + 1
    if count == 0 or d >= 2240:
        fail(arena)
        return 0
    first = load_word(o, start + 40)
    kind = load_word(o, 858112 + 8 * first)
    if active != 0:
        parent = load_word(o, 876040)
        child = load_word(o, 876048)
        if tag == 7 and count == 1 and active < 4 and kind == 64 and load_word(o, 858112 + 8 * d) == 65:
            store_word(o, 876032, active + 1)
            return 0
        if tag == 34 and count == 5 and (active == 1 or active == 4):
            if first != parent and load_word(o, start + 48) == child:
                store_word(o, 876032, 5)
                return 0
        if tag == 36 and active == 5 and count == 1 and first == child:
            store_word(o, 858112 + 8 * child, 0)
            store_word(o, 876032, 0)
            return 0
        fail(arena)
        return 0
    if tag == 34:
        return 0
    if tag == 35:
        if count != 1 or width != 128 or kind != 129 or d == first:
            fail(arena)
            return 0
        if load_word(o, 858112 + 8 * d) != 128:
            fail(arena)
            return 0
        store_word(o, 876040, first)
        store_word(o, 876048, d)
        store_word(o, 876032, 1)
        return 0
    if tag == 36 or (kind != 129 and (kind != 128 or tag != 37)):
        fail(arena)
        return 0
    if tag == 37 and load_word(o, 858112 + 8 * d) != 64:
        fail(arena)
        return 0
    i = 1
    while i < count:
        slot = load_word(o, start + 40 + 8 * i)
        typetag = choose(tag == 39, 8, choose(tag == 38 and i == 2, 64, 65))
        if load_word(o, 858112 + slot * 8) != typetag:
            fail(arena)
            return 0
        i = i + 1
    return 0
"""


def reader():
    nodes = {n.name: n for n in retain_kinds(src.reader_nodes())}
    module = nodes["module"]
    loop = next(n for n in module.body if isinstance(n, ast.While))
    check = next(n.test for n in loop.body if isinstance(n, ast.If) and isinstance(n.test, ast.BoolOp))
    need(ast.unparse(check) == "c != 95 and (c < 97 or c > 122) and (i == begin or c < 48 or c > 57)",
         "module grammar")
    check.values.insert(2, ast.parse("(c < 65 or c > 90)", mode="eval").body)
    for tag, name in enumerate(ref.TAGS[34:], 34):
        tok = (name + "(").encode()
        words = [int.from_bytes(tok[i:i+8], "little") for i in range(0, 32, 8)]
        args = ", ".join(map(str, [len(tok), *words]))
        nodes["opcode"].body.insert(0, ast.parse(f"if eat(arena, {args}) == 1:\n    return {tag}").body[0])

    def replace(fn, before, after):
        raw = ast.unparse(nodes[fn])
        need(raw.count(before) == 1, "grammar " + fn)
        nodes[fn] = ast.parse(raw.replace(before, after)).body[0]

    replace("read", "rows = 0", "store_word(o, 876032, 0)\n    rows = 0")
    replace("read", "if active != 1:", "if active != 1 or load_word(o, 876032) != 0:")
    replace("read", "ident = decimal(arena)",
            "if load_word(o, 876032) != 0:\n                    return INVALID\n                ident = decimal(arena)")
    for op in (3, 4, 5):
        before = f"row(o, start, {op},"
        replace("instruction", before,
                "if load_word(o, 876032) != 0:\n            fail(arena)\n            return 0\n        " + before)
    replace("expression", "row(o, start, tag, d, imm, width, count)",
            "bulk_check(arena, o, start, tag, width, d, count)\n    row(o, start, tag, d, imm, width, count)")
    return [*nodes.values(), *ast.parse(LIFETIME).body]


LOWER = """
if tag == 35:
    loan = 64 + load_word(arena, start)
    load(o, arena, 9, loan, 0)
    load(o, arena, 10, loan, 1)
    save(o, arena, 9, d, 0)
    save(o, arena, 10, d, 1)
    return 0
if tag == 36:
    loan = 64 + load_word(arena, start)
    save(o, arena, 31, loan, 0)
    save(o, arena, 31, loan, 1)
    return 0
if tag == 37 or tag == 38:
    base = 64 + load_word(arena, start)
    load(o, arena, 9, base, 0)
    load(o, arena, 10, 64 + load_word(arena, start + 8), 0)
    if tag == 38:
        load(o, arena, 11, 64 + load_word(arena, start + 16), 0)
        emit(o, arena, 0xdac00d6b)
        memory(o, arena, 12, base)
    else:
        memory(o, arena, 11, base)
        emit(o, arena, 0xdac00d29)
        save(o, arena, 9, d, 0)
        save(o, arena, 31, d, 1)
    return 0
if tag == 39:
    base = 64 + load_word(arena, start)
    load(o, arena, 9, base, 0)
    load(o, arena, 12, 64 + load_word(arena, start + 8), 0)
    load(o, arena, 11, base, 1)
    load(o, arena, 13, base, 1)
    emit(o, arena, 0xaa1f03ea)
    fill_bytes(o, arena)
    return 0
if tag == 40:
    base = 64 + load_word(arena, start)
    load(o, arena, 9, base, 0)
    load(o, arena, 10, 64 + load_word(arena, start + 8), 0)
    load(o, arena, 11, 64 + load_word(arena, start + 16), 0)
    load(o, arena, 12, base, 1)
    emit(o, arena, 0xeb0c015f)
    guard(o, arena, 3)
    emit(o, arena, 0xeb0c017f)
    guard(o, arena, 3)
    emit(o, arena, 0x8b0a012d)
    emit(o, arena, 0x8b0b012e)
    emit(o, arena, 0x394001aa)
    emit(o, arena, 0x394001cb)
    emit(o, arena, 0x390001ab)
    emit(o, arena, 0x390001ca)
    return 0
"""

MOVE = """
if tag == 41:
    base = 64 + load_word(arena, start)
    load(o, arena, 9, base, 0)
    load(o, arena, 10, base, 0)
    load(o, arena, 11, 64 + load_word(arena, start + 8), 0)
    load(o, arena, 12, 64 + load_word(arena, start + 16), 0)
    load(o, arena, 13, 64 + load_word(arena, start + 24), 0)
    load(o, arena, 14, base, 1)
    load(o, arena, 17, base, 1)
""" + EMIT[EMIT.index("    emit(o, arena, 0xeb0e017f)"):EMIT.index("    emit(o, arena, 0xb40000ed)")] + """
    emit(o, arena, 0xb400024d)
    emit(o, arena, 0xeb0c017f)
    emit(o, arena, 0x54000149)
    emit(o, arena, 0x8b0d0129)
    emit(o, arena, 0x8b0d014a)
    emit(o, arena, 0xd100054a)
    emit(o, arena, 0xd1000529)
    emit(o, arena, 0x3940014e)
    emit(o, arena, 0x3900012e)
    emit(o, arena, 0xf10005ad)
    emit(o, arena, 0x54ffff61)
    emit(o, arena, 0x14000007)
""" + EMIT[EMIT.index("    emit(o, arena, 0x3940014e)"):]


def assembly():
    startup = src.ENTRY + src.cold.START[src.cold.START.index("    used = 8192 + m"):]
    compiler = src.compiler_nodes()
    names = {n.name: n for n in compiler}
    limit = [n for n in ast.walk(names["index_rows"]) if isinstance(n, ast.Compare) and ast.unparse(n) == "tag > 33"]
    need(len(limit) == 1 and len(ref.TAGS) == 42, "known opcode ranges")
    limit[0].comparators[0] = ast.Constant(41)
    for i, (width, arity) in enumerate(((0,5), (128,1), (0,1), (64,2), (0,3), (0,2), (0,3), (0,4)), 34):
        test = f"if tag == {i}:\n    return choose(width == {width} and count == {arity} and imm == 0, 1, 0)"
        names["valid"].body.insert(0, ast.parse(test).body[0])
    lower = names["lower"].body
    need(ast.unparse(lower[5]) == "start = row + 40", "operand layout")
    lower[6:6] = ast.parse(EMIT + LOWER + MOVE).body
    nodes = [*ast.parse(startup).body, *ast.parse(src.compose.MAIN).body[1:3],
             *src.frontend_nodes(), *reader(), *compiler,
             *ast.parse(src.cold.ASSEMBLE).body, *src.runtime_nodes()]
    code = ast.unparse(ast.fix_missing_locations(ast.Module(body=nodes, type_ignores=[])))
    return src.compact(src.cold.author.source(text=code, module="selfhost_exec"))


def oracle(raw):
    code = ref.reference(ref.admit(raw))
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
            startup.extend(pack("<I", src.layout.statement(op, d, a, b, 240 + len(startup), labels)))
    image, _ = src.layout.expected(code)
    return image[:240] + bytes(startup).ljust(8192 - 240, b"\x00") + image[8192:]
