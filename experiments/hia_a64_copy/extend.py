"""Author a separate, intrinsically numbered HIA ARM64 assembler with checked cross-buffer copy."""
import ast
from pathlib import Path
from struct import pack
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "hia_a64_assembler"))
import arm_source as src
from qualify_arm import need
import reference_copy as ref
from typed import retain_kinds

# AArch64 x9 and x10 hold disjoint destination and source bases.
# x11/x12 hold their offsets, x13 the count, x14/x17 their original lengths.
# x15 remains reserved for high slots, x16 for depth and x18 for the platform.
EMIT = """
if tag == 34:
    load(o, arena, 9, 64 + load_word(arena, start), 0)
    load(o, arena, 10, 64 + load_word(arena, start + 8), 0)
    load(o, arena, 11, 64 + load_word(arena, start + 16), 0)
    load(o, arena, 12, 64 + load_word(arena, start + 24), 0)
    load(o, arena, 13, 64 + load_word(arena, start + 32), 0)
    load(o, arena, 14, 64 + load_word(arena, start), 1)
    load(o, arena, 17, 64 + load_word(arena, start + 8), 1)
    emit(o, arena, 0xeb0e017f)
    guard(o, arena, 9)
    emit(o, arena, 0xcb0b01ce)
    emit(o, arena, 0xeb0e01bf)
    guard(o, arena, 9)
    emit(o, arena, 0xeb11019f)
    guard(o, arena, 9)
    emit(o, arena, 0xcb0c0231)
    emit(o, arena, 0xeb1101bf)
    guard(o, arena, 9)
    emit(o, arena, 0x8b0b0129)
    emit(o, arena, 0x8b0c014a)
    emit(o, arena, 0xb40000ed)
    emit(o, arena, 0x3940014e)
    emit(o, arena, 0x3900012e)
    emit(o, arena, 0x9100054a)
    emit(o, arena, 0x91000529)
    emit(o, arena, 0xf10005ad)
    emit(o, arena, 0x54ffff61)
    return 0
"""


def assembly(*, typed=True):
    startup = src.ENTRY + src.cold.START[src.cold.START.index("    used = 8192 + m"):]
    reader = src.reader_nodes()
    if typed:
        reader = retain_kinds(reader)
    # Keep the previously qualified uppercase label support.
    module = next(n for n in reader if n.name == "module")
    loop = next(n for n in module.body if isinstance(n, ast.While))
    check = next(n.test for n in loop.body if isinstance(n, ast.If) and isinstance(n.test, ast.BoolOp))
    need(ast.unparse(check) == "c != 95 and (c < 97 or c > 122) and (i == begin or c < 48 or c > 57)",
         "module label grammar")
    check.values.insert(2, ast.parse("(c < 65 or c > 90)", mode="eval").body)
    opcode = next(n for n in reader if n.name == "opcode")
    token = b"buffer.copy_range("
    words = [int.from_bytes(token[i:i+8], "little") for i in range(0, 32, 8)]
    args = ", ".join(map(str, [len(token), *words]))
    opcode.body.insert(0, ast.parse(f"if eat(arena, {args}) == 1:\n    return 34").body[0])
    compiler = src.compiler_nodes()
    names = {n.name: n for n in compiler}
    limit = [n for n in ast.walk(names["index_rows"]) if isinstance(n, ast.Compare) and ast.unparse(n) == "tag > 33"]
    need(len(limit) == 1, "known opcode range")
    limit[0].comparators[0] = ast.Constant(34)
    valid = "if tag == 34:\n    return choose(width == 0 and count == 5 and imm == 0, 1, 0)"
    names["valid"].body.insert(0, ast.parse(valid).body[0])
    lower = names["lower"].body
    need(ast.unparse(lower[5]) == "start = row + 40", "operand layout")
    lower.insert(6, ast.parse(EMIT).body[0])
    nodes = [*ast.parse(startup).body, *ast.parse(src.compose.MAIN).body[1:3],
             *src.frontend_nodes(), *reader, *compiler,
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
