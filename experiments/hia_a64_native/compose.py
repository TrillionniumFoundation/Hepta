"""Compose the existing HIA authoring inputs into one bounded source-to-ELF program."""
import ast
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/"hia_a64_static"))
from base import canonical, need, pin
import author
import packet
import reader
import static

PREFIX = b"HIA64BN1"
LIMIT = 1048576
PACKET = 858112
FIXUPS = 5000
TAGS = (*packet.TAGS, "int.div.checked", "int.rem.checked")

# Inputs are [wire tag, mode, startup length, observer length, source length],
# the two frozen support objects and the HIA source. The host supplies no
# machine layout, object header, generated instructions or relocation plan.
MAIN = r'''
def build(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(w) != 1048576 or length(o) != 1048576:
        return NO_SPACE
    if length(s) < 40 or length(s) > 1048576 or load_word(s, 0) != PREFIX:
        return INVALID
    mode = load_word(s, 8)
    a = load_word(s, 16)
    b = load_word(s, 24)
    n = load_word(s, 32)
    if mode > 3 or a < 64 or b < 64 or a > 32768 or b > 32768 or n > 1048576:
        return INVALID
    if 40 + a + b + n != length(s):
        return INVALID
    k = widen(read(s, w, o))
    if k > 1048576:
        return k
    if k > 858112:
        return NO_SPACE
    if mode == 1:
        move_bytes(w, o, 0, 0, k)
        return k
    store_word(w, 1048568, k)
    m = widen(compile(w, o))
    if m > 1048576:
        return m
    if m == 0 or m > 786432 or (m & 3) != 0:
        return NO_SPACE
    if mode == 2:
        return m
    at = 32 + a + b
    obj = single_entry(o, w, at, m)
    if mode == 3:
        move_bytes(w, o, at, 0, obj)
        return obj
    store_word(w, 0, 0x314b4e494c414948)
    store_word(w, 8, a)
    store_word(w, 16, b)
    store_word(w, 24, obj)
    i = 0
    while i < a + b:
        store(w, 32 + i, byte(s, 40 + i))
        i = i + 1
    store_word(w, 1048568, at + obj)
    return link(w, o)

def widen(v:u64) -> u64:
    return v

def move_bytes(src:mutbuf, dst:mutbuf, pos:u64, out:u64, count:u64) -> u64:
    i = 0
    while i + 8 <= count:
        store_word(dst, out + i, load_word(src, pos + i))
        i = i + 8
    while i < count:
        store(dst, out + i, byte(src, pos + i))
        i = i + 1
    return 0

def single_entry(code:mutbuf, buf:mutbuf, at:u64, size:u64) -> u64:
    symbols = 64 + ((size + 7) & 0xfffffffffffffff8)
    strings = symbols + 96
    names = strings + 7
    stack = names + 60
    table = (stack + 7) & 0xfffffffffffffff8
    total = table + 448
    fill_range(buf, at, total, 0)
    store_word(buf, at, 0x10102464c457f)
    store_word(buf, at + 16, 0x100b70001)
    store_word(buf, at + 40, table)
    store_word(buf, at + 48, 0x4000000000)
    store_word(buf, at + 56, 0x5000700400000)
    move_bytes(code, buf, 0, at + 64, size)
    store_word(buf, at + symbols + 24, 0x1000300000000)
    store_word(buf, at + symbols + 48, 0x1000000000001)
    store_word(buf, at + symbols + 72, 0x1001200000004)
    store_word(buf, at + symbols + 88, size)
    store_word(buf, at + strings, 0x306600782400)
    store_word(buf, at + names, 0x2e00747865742e00)
    store_word(buf, at + names + 8, 0x7865742e616c6572)
    store_word(buf, at + names + 16, 0x61746d79732e0074)
    store_word(buf, at + names + 24, 0x61747274732e0062)
    store_word(buf, at + names + 32, 0x72747368732e0062)
    store_word(buf, at + names + 40, 0x746f6e2e00626174)
    store_word(buf, at + names + 48, 0x74732d554e472e65)
    store_word(buf, at + names + 56, 0x6b6361)
    t = at + table
    header(buf, t + 64, 1, 1, 6, 64, size, 0, 16, 0)
    header(buf, t + 128, 7, 4, 0, symbols, 0, 0x100000003, 8, 24)
    header(buf, t + 192, 18, 2, 0, symbols, 96, 0x300000004, 8, 24)
    header(buf, t + 256, 26, 3, 0, strings, 7, 0, 1, 0)
    header(buf, t + 320, 34, 3, 0, names, 60, 0, 1, 0)
    header(buf, t + 384, 44, 1, 0, stack, 0, 0, 1, 0)
    return total

def header(buf:mutbuf, at:u64, name:u64, kind:u64, flags:u64, offset:u64, extent:u64, link_info:u64, align:u64, stride:u64) -> u64:
    store_word(buf, at, name | (kind << 32))
    store_word(buf, at + 8, flags)
    store_word(buf, at + 24, offset)
    store_word(buf, at + 32, extent)
    store_word(buf, at + 40, link_info)
    store_word(buf, at + 48, align)
    store_word(buf, at + 56, stride)
    return 0
'''


def rewrite(source, before, after):
    need(source.count(before) == 1, "source anchor "+before)
    return source.replace(before, after)


def literals(node, slot, function, width):
    blob = node.args[slot].value.encode()
    need(0 < len(blob) <= width, "literal width")
    words = [int.from_bytes(blob[i:i+8], "little") for i in range(0, width, 8)]
    node.func.id = function
    node.args[slot:] = [ast.Constant(n) for n in (len(blob), *words)]


def reader_input():
    text = reader.TEXT+"\ndef opcode(s:readbuf, w:mutbuf) -> u64:\n"
    text = rewrite(text, "funcs == 128", "funcs == 192")
    for i in range(6, len(TAGS)):
        text += f'    if take(s, w, "{TAGS[i]}(") == 1:\n        return {i}\n'
    text += "    fail(w)\n    return 0\n"

    class Frame(ast.NodeTransformer):
        def visit_Call(self, node):
            if node.func.id in ("take", "want"):
                literals(node, 2, "eat" if node.func.id == "take" else "must", 32)
            if node.func.id == "length" and node.args[0].id == "s":
                return ast.parse("load_word(s, 32)", mode="eval").body
            if node.func.id == "byte" and node.args[0].id == "s":
                offset = ast.parse("length(s)-load_word(s, 32)", mode="eval").body
                node.args[1] = ast.BinOp(offset, ast.Add(), node.args[1])
                return node
            return self.generic_visit(node)
    return Frame().visit(ast.parse(text)).body


def remap(text):
    # The packet and its workspace occupy distinct subranges of one mutbuf.
    # Eliminate duplicate formals so that no alias is passed to a Core call.
    tree = ast.parse(text)
    signatures = {fn.name:[a.arg for a in fn.args.args] for fn in tree.body}
    merged = {k:names.index("w") for k, names in signatures.items() if "s" in names and "w" in names}

    class Regions(ast.NodeTransformer):
        def visit_FunctionDef(self, node):
            if node.name in merged:
                del node.args.args[merged[node.name]]
            for arg in node.args.args:
                if arg.arg in ("s", "w"):
                    arg.arg = "arena"
                    arg.annotation.id = "mutbuf"
            return self.generic_visit(node)

        def visit_Name(self, node):
            if node.id in ("s", "w"):
                node.id = "arena"
            return node

        def visit_Call(self, node):
            key = node.func.id
            if key == "equal":
                literals(node, 3, "same", 16)
            if key in merged:
                del node.args[merged[key]]
            if key == "length" and node.args[0].id == "s":
                return ast.parse("load_word(arena, 1048568)", mode="eval").body
            if key in ("load_word", "store_word", "fill_range") and node.args[0].id == "w":
                node.args[1] = ast.BinOp(ast.Constant(PACKET), ast.Add(), node.args[1])
            return self.generic_visit(node)

    return Regions().visit(tree).body


def compiler_input():
    text = rewrite(author.SOURCE, "n >= 40000", "n >= 5000")
    text = rewrite(text, "tag > 31", "tag > 33")
    # This private closed-world ABI reserves x16 for call depth. The
    # checker bounds every real call including non-tail and mutual cycles.
    text = rewrite(text, "    i = 0\n    while i < arity:", """
    if fn == 0:
        emit(o, w, 0xd2800ff0)
    i = 0
    while i < arity:""")
    text = rewrite(text, "        fix(o, w, symbol, 1)\n        emit(o, w, MOVE)", """
        emit(o, w, 0xf1000610)
        guard(o, w, 2)
        fix(o, w, symbol, 1)
        emit(o, w, MOVE)
        emit(o, w, 0x91000610)""")
    text = rewrite(text, """        elif tag == 13 and immediate == fn:
            following = start + count * 8
            if length(s) - following < 48 or load_word(s, following) != 3 or load_word(s, following + 40) != d:
                return INVALID""",
                   "        elif tag == 13 and immediate == fn and is_tail(s, start + count * 8, d) == 1:")
    text += """
def is_tail(s:readbuf, following:u64, destination:u64) -> u64:
    if length(s) - following < 48 or load_word(s, following) != 3:
        return 0
    return choose(load_word(s, following + 40) == destination, 1, 0)
"""
    # High-slot transfers have variable instruction lengths. Compute
    # the actual displacement after parallel moves have been emitted.
    text = rewrite(text, """            emit(o, w, 0x54000000 | ((2 + width * 8) << 5))
            edge(s, o, w, fn * 129 + d, start + 8, width)""", """
            branch_site = load_word(w, 0)
            emit(o, w, 0)
            edge(s, o, w, fn * 129 + d, start + 8, width)
            if load_word(w, 8) != 0:
                return load_word(w, 8)
            displacement = (load_word(w, 0) - branch_site) >> 2
            if displacement >= 262144:
                return INVALID
            put32(o, branch_site, 0x54000000 | (displacement << 5))""")
    # Reserve exactly one label for each function and max_block_id+1 for
    # its blocks. Declared jump targets also reserve slots so an undefined
    # block cannot resolve to the following function.
    text = rewrite(text, "functions > 128", "functions > 192")
    text = rewrite(text, "    while fresh < 270000:", "    while fresh < 107000:")
    text = rewrite(text, "    state = 0\n    while at", "    state = 0\n    extent = 0\n    while at")
    text = rewrite(text, "        i = 0\n        while i < count:", """
        high = 0
        i = 0
        while i < count:""")
    text = rewrite(text, "            if load_word(s, start + i * 8) >= 1984:", """
            slot = load_word(s, start + i * 8)
            if slot >= 1984:
                high = 1
            if slot >= 2240:""")
    text = rewrite(text, "        if tag == 1:\n            if (state", """
        if tag != 1 and high == 1:
            store_word(w, 1664 + fn * 8, 1)
        if tag == 1:
            if (state""")
    text = rewrite(text, "            store_word(w, 64 + (fn * 129 + 128) * 8, at)", """
            if extent >= 6200:
                return 0
            store_word(w, 64 + fn * 8, extent)
            store_word(w, 4096 + extent * 8, at)
            extent = extent + 1""")
    text = rewrite(text, "            if load_word(w, 64 + (fn * 129 + d) * 8) != 0", """
            end = load_word(w, 64 + fn * 8) + d + 2
            if end > 6200:
                return 0
            if end > extent:
                extent = end
            if load_word(w, 4096 + (end - 1) * 8) != 0""")
    text = rewrite(text, "            store_word(w, 64 + (fn * 129 + d) * 8, at)",
                   "            store_word(w, 4096 + (end - 1) * 8, at)")
    text = rewrite(text, "load_word(w, 64 + (fn * 129 + 128) * 8)",
                   "load_word(w, 4096 + load_word(w, 64 + fn * 8) * 8)")
    text = rewrite(text, "                if d >= 1984 or valid", """
                if d >= 1984:
                    store_word(w, 1664 + fn * 8, 1)
                if d >= 2240 or valid""")
    text = rewrite(text, "        rows = rows + 1", """
            if tag == 4 or tag == 5:
                bound = load_word(w, 64 + fn * 8) + choose(d > imm, d, imm) + 2
                if bound > 6200:
                    return 0
                if bound > extent:
                    extent = bound
        rows = rows + 1""")
    for before, after in (("d >= 128", "d >= 256"), ("imm >= 128", "imm >= 256"),
                          ("fn * 129 + 128", "load_word(w, 64 + fn * 8)"),
                          ("fn * 129", "load_word(w, 64 + fn * 8) + 1"),
                          ("imm * 129 + 128", "load_word(w, 64 + imm * 8)"),
                          ("64 + 8 * symbol", "4096 + 8 * symbol"), ("64 + 8 * target", "4096 + 8 * target"),
                          ("133000 +", "56000 +"), ("270000 +", "107000 +"), ("270008 +", "107008 +")):
        need(before in text, "label layout anchor "+before)
        text = text.replace(before, after)
    # Standard frames remain byte-identical. Large functions reserve one
    # extra 4 KiB page and address it through caller-saved x15 as needed.
    text = rewrite(text, "emit(o, w, 0xd14023ff)",
                   "emit(o, w, choose(load_word(w, 1664 + fn * 8) == 0, 0xd14023ff, 0xd14027ff))")
    for old, wide in (("0xf94003e0", "0xf94001e0"), ("0xf90003e0", "0xf90001e0")):
        text = rewrite(text, f"    emit(o, w, {old} | reg | (slot << 11) | (second << 10))", f"""
    if slot >= 2048:
        emit(o, w, 0x914023ef)
        emit(o, w, {wide} | reg | ((slot - 2048) << 11) | (second << 10))
    else:
        emit(o, w, {old} | reg | (slot << 11) | (second << 10))""")
    text = rewrite(text, "    if tag == 15 or tag == 20:", """
    if tag == 32 or tag == 33:
        emit(o, w, 0xf100015f)
        guard(o, w, 1)
        emit(o, w, 0x9aca092c)
        if tag == 32:
            emit(o, w, 0xaa0c03e9)
        else:
            emit(o, w, 0x9b0aa589)
    elif tag == 15 or tag == 20:""")
    return remap(text)


def assembly(edited=False):
    text = MAIN.replace("PREFIX", str(int.from_bytes(PREFIX, "little")))
    linker = rewrite(static.TEXT, "size <= 589824", "size <= 786432")
    nodes = [*ast.parse(text).body, *reader_input(), *compiler_input(), *remap(linker)]
    need(len({n.name for n in nodes}) == len(nodes), "unique symbols")
    need(PACKET+107000+16*FIXUPS <= LIMIT-8 and 32+65536+786432+1024 < PACKET, "memory partitions")
    body = ast.unparse(ast.fix_missing_locations(ast.Module(body=nodes, type_ignores=[])))
    return author.source(edited=edited, text=body, module="native64_toolchain")
