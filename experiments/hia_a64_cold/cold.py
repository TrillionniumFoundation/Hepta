"""Author one HIA compiler with its own direct static entry and observer emission."""
import ast
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
NATIVE = HERE.parent/"hia_a64_native"
sys.path[:0] = [str(HERE), str(NATIVE)]
import observer
import compose
import author
from packet import need

TAGS = ("label", "jump", "call", "skip", "movz", "movk", "add_i", "sub_i", "add", "sub", "and", "mul",
        "cmp", "cmp_i", "ldr", "str", "ldr_w", "ldrb", "strb", "blr", "svc", "ret", "brk")
MAGIC = b"HIA64CF1"
START = r'''
def launch(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(w) != 1048576 or length(o) != 1048576:
        return NO_SPACE
    if length(s) < 40 or length(s) > 1048576 or load_word(s, 0) != COLD:
        return INVALID
    mode = load_word(s, 8)
    if mode > 3 or load_word(s, 16) != 0 or load_word(s, 24) != 0 or load_word(s, 32) != length(s) - 40:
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
    if mode == 3:
        obj = single_entry(o, w, 0, m)
        move_bytes(w, o, 0, 0, obj)
        return obj
    used = 8192 + m
    total = (used + 65535) & 0xffffffffffff0000
    fill_range(w, 0, total, 0)
    fill_range(o, 858112, 187000, 0)
    store_word(o, 858112, 240)
    runtime(w, o)
    if load_word(o, 858120) != 0 or load_word(o, 858112) > 8192 or relocate(w, o) != 1:
        return INVALID
    headers(w, used, total)
    move_bytes(o, w, 0, 8192, m)
    move_bytes(w, o, 0, 0, total)
    return total

def headers(buf:mutbuf, used:u64, total:u64) -> u64:
    store_word(buf, 0, 0x10102464c457f)
    store_word(buf, 16, 0x100b70002)
    store_word(buf, 24, 0x4000f0)
    store_word(buf, 32, 64)
    store_word(buf, 48, 0x38004000000000)
    store_word(buf, 56, 3)
    store_word(buf, 64, 0x500000001)
    store_word(buf, 80, 0x400000)
    store_word(buf, 88, 0x400000)
    store_word(buf, 96, used)
    store_word(buf, 104, used)
    store_word(buf, 112, 65536)
    store_word(buf, 120, 0x600000001)
    store_word(buf, 128, total)
    store_word(buf, 136, 0x500000)
    store_word(buf, 144, 0x500000)
    store_word(buf, 160, 0x540000)
    store_word(buf, 168, 65536)
    store_word(buf, 176, 0x66474e551)
    store_word(buf, 224, 16)
    return 0
'''

# A logical statement has a type, destination and two arguments, each
# 16 bits. The HIA program encodes register fields and branch distances.
ASSEMBLE = r'''
def ins(o:mutbuf, w:mutbuf, row:u64) -> u64:
    kind = row >> 48
    d = (row >> 32) & 65535
    a = (row >> 16) & 65535
    b = row & 65535
    if kind == 0:
        return mark(w, d)
    if kind == 1 or kind == 2:
        return fix(o, w, d, kind - 1)
    word = 0
    if kind == 3:
        word = 0x54000000 | (2 << 5) | d
    elif kind == 4 or kind == 5:
        word = choose(kind == 4, 0xd2800000, 0xf2800000) | (a << 21) | (b << 5) | d
    elif kind == 6 or kind == 7:
        word = choose(kind == 6, 0x91000000, 0xd1000000) | (b << 10) | (a << 5) | d
    elif kind == 8 or kind == 9 or kind == 10 or kind == 11:
        base = 0x8b000000
        if kind == 9:
            base = 0xcb000000
        elif kind == 10:
            base = 0x8a000000
        elif kind == 11:
            base = 0x9b007c00
        word = base | (b << 16) | (a << 5) | d
    elif kind == 12:
        word = 0xeb00001f | (a << 16) | (d << 5)
    elif kind == 13:
        word = 0xf100001f | (a << 10) | (d << 5)
    elif kind == 14 or kind == 15:
        word = choose(kind == 14, 0xf9400000, 0xf9000000) | ((b >> 3) << 10) | (a << 5) | d
    elif kind == 16:
        word = 0xb9400000 | ((b >> 2) << 10) | (a << 5) | d
    elif kind == 17 or kind == 18:
        word = choose(kind == 17, 0x39400000, 0x39000000) | (b << 10) | (a << 5) | d
    elif kind == 19:
        word = 0xd63f0000 | (d << 5)
    elif kind == 20:
        word = 0xd4000001
    elif kind == 21:
        word = 0xd65f03c0
    elif kind == 22:
        word = 0xd4200000
    else:
        store_word(w, 858120, INVALID)
        return 0
    return emit(o, w, word)
'''


def records(sparse=False):
    statements = observer.program(sparse)
    labels = [d for name, d, a, b in statements if name == "label"]
    need(len(labels) == len(set(labels)) and len(labels) < 6200, "observer labels")
    rows = []
    for key, d, a, b in statements:
        kind = TAGS.index(key)
        if key in ("jump", "call", "label"):
            d = labels.index(d)
        if key not in ("jump", "call", "label", "str", "strb", "cmp", "cmp_i"):
            need(d != 18, "platform register")
        need(all(type(v) is int and 0 <= v < 65536 for v in (kind, d, a, b)), "observer field")
        rows.append((kind << 48)+(d << 32)+(a << 16)+b)
    return rows


def runtime(sparse=False):
    chunks = []
    rows = records(sparse)
    for start in range(0, len(rows), 48):
        name = "body"+str(start//48)
        chunk = [f"def {name}(o:mutbuf, w:mutbuf) -> u64:"]
        for v in rows[start:start+48]:
            chunk.append(f"    ins(o, w, {v})")
        chunks.append("\n".join(chunk+["    return 0"]))
    entries = [f"    body{i}(o, w)" for i in range(len(chunks))]
    code = "\n".join(["def runtime(o:mutbuf, w:mutbuf) -> u64:", *entries, "    return 0", *chunks])
    return ast.parse(code).body


def assembly(edited=False, sparse=False):
    source = START.replace("COLD", str(int.from_bytes(MAGIC, "little")))
    nodes = [*ast.parse(source).body, *ast.parse(compose.MAIN).body[1:], *compose.reader_input(),
             *compose.compiler_input(), *ast.parse(ASSEMBLE).body, *runtime(sparse)]
    need(len({n.name for n in nodes}) == len(nodes), "unique compiler symbols")
    body = ast.unparse(ast.fix_missing_locations(ast.Module(body=nodes, type_ignores=[])))
    return author.source(edited=edited, text=body, module="native64_sparse" if sparse else "native64_cold")
