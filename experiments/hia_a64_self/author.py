"""Typed HIA authoring source. Uses the repository's HIA Builder once for the seed."""
import ast
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions

MAGIC = int.from_bytes(b"HIA64SSA", "little")
INVALID = 0xffffffff
NO_SPACE = 0xfffffffe
# The two equivalent ways of setting x9 from a call result differ in one instruction.
MOVE = 0xaa0003e9
OTHER = 0x91000009
SOURCE = r'''
def compile(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 40 or length(s) > 1048576 or length(s) & 7 != 0:
        return INVALID
    if length(w) < 1048576 or length(o) < 4:
        return NO_SPACE
    if load_word(s, 0) != MAGIC or load_word(s, 8) != length(s) or load_word(s, 32) != 1:
        return INVALID
    amount = load_word(s, 16)
    functions = load_word(s, 24)
    if functions == 0 or functions > 128 or amount == 0 or amount > 16000:
        return INVALID
    fresh = 0
    while fresh < 270000:
        store_word(w, fresh, 0)
        fresh = fresh + 8
    if index_rows(s, w, functions, amount) != 1:
        return INVALID
    cursor = 40
    fn = 0
    while cursor < length(s):
        tag = load_word(s, cursor)
        d = load_word(s, cursor + 8)
        immediate = load_word(s, cursor + 16)
        width = load_word(s, cursor + 24)
        count = load_word(s, cursor + 32)
        start = cursor + 40
        if tag == 1:
            fn = d
            mark(w, fn * 129 + 128)
            prologue(o, w, fn, immediate)
        elif tag == 2:
            mark(w, fn * 129 + d)
        elif tag == 3:
            load(o, w, 0, 64 + load_word(s, start), 0)
            emit(o, w, 0x910003bf)
            emit(o, w, 0xa8c17bfd)
            emit(o, w, 0xd65f03c0)
        elif tag == 4:
            edge(s, o, w, fn * 129 + d, start, count)
        elif tag == 5:
            load(o, w, 9, 64 + load_word(s, start), 0)
            emit(o, w, 0xf100013f)
            emit(o, w, 0x54000000 | ((2 + width * 8) << 5))
            edge(s, o, w, fn * 129 + d, start + 8, width)
            edge(s, o, w, fn * 129 + immediate, start + 8 + width * 8, count - width - 1)
        elif tag == 13 and immediate == fn:
            following = start + count * 8
            if length(s) - following < 48 or load_word(s, following) != 3 or load_word(s, following + 40) != d:
                return INVALID
            edge(s, o, w, fn * 129, start, count)
        else:
            lower(s, o, w, cursor)
        if load_word(w, 8) != 0:
            return load_word(w, 8)
        cursor = start + count * 8
    if relocate(o, w) != 1:
        return INVALID
    return load_word(w, 0)

def index_rows(s:readbuf, w:mutbuf, functions:u64, amount:u64) -> u64:
    at = 40
    rows = 0
    n = 0
    fn = 0
    blocks = 0
    state = 0
    while at < length(s):
        if length(s) - at < 40:
            return 0
        tag = load_word(s, at)
        d = load_word(s, at + 8)
        imm = load_word(s, at + 16)
        width = load_word(s, at + 24)
        count = load_word(s, at + 32)
        start = at + 40
        if count > 129 or length(s) - start < count * 8:
            return 0
        i = 0
        while i < count:
            if load_word(s, start + i * 8) >= 1984:
                return 0
            i = i + 1
        if tag == 1:
            if (state != 0 and state != 3) or d != n or d >= functions or imm > 64 or count != 0:
                return 0
            if d == 0 and (imm != 3 or width != 32):
                return 0
            n = n + 1
            fn = d
            blocks = 0
            state = 1
            store_word(w, 64 + (fn * 129 + 128) * 8, at)
        elif tag == 2:
            if (state != 1 and state != 3) or d >= 128 or count > 64 or imm != 0 or width != 0:
                return 0
            if load_word(w, 64 + (fn * 129 + d) * 8) != 0 or (blocks == 0 and d != 0):
                return 0
            if blocks == 0:
                if count != load_word(s, load_word(w, 64 + (fn * 129 + 128) * 8) + 16):
                    return 0
                j = 0
                while j < count:
                    if load_word(s, start + 8 * j) != j:
                        return 0
                    j = j + 1
            state = 2
            blocks = blocks + 1
            store_word(w, 64 + (fn * 129 + d) * 8, at)
        else:
            if state != 2 or tag < 3 or tag > 31:
                return 0
            if tag == 3:
                if count != 1 or d != 0 or imm != 0 or width != 0:
                    return 0
                state = 3
            elif tag == 4:
                if d >= 128 or count > 64 or imm != 0 or width != 0:
                    return 0
                state = 3
            elif tag == 5:
                if d >= 128 or imm >= 128 or width > 64 or count <= width or count > width + 65:
                    return 0
                state = 3
            else:
                if d >= 1984 or valid(tag, width, imm, count, functions) == 0:
                    return 0
        rows = rows + 1
        at = start + count * 8
    return choose(state == 3 and rows == amount and n == functions, 1, 0)

def valid(tag:u64, width:u64, imm:u64, count:u64, functions:u64) -> u64:
    if tag == 31:
        return choose(width == 0 and count == 4 and imm == 0, 1, 0)
    if tag == 10 or tag == 12:
        return choose(width == 0 and count == 3 and imm == 0, 1, 0)
    if width != 64 and width != 32 and width != 8 and width != 1:
        return 0
    if tag == 6:
        return choose(count == 0, 1, 0)
    if tag == 13:
        return choose(imm > 0 and imm < functions and count <= 64, 1, 0)
    if imm != 0:
        return 0
    if tag == 7 or tag == 8:
        return choose(count == 1, 1, 0)
    if tag == 14:
        return choose(count == 3, 1, 0)
    return choose(count == 2, 1, 0)

def emit(o:mutbuf, w:mutbuf, code:u64) -> u64:
    p = load_word(w, 0)
    if length(o) - p < 4:
        store_word(w, 8, NO_SPACE)
        return 0
    put32(o, p, code)
    store_word(w, 0, p + 4)
    return 0

def put32(o:mutbuf, p:u64, code:u64) -> u64:
    store(o, p, code)
    store(o, p + 1, code >> 8)
    store(o, p + 2, code >> 16)
    store(o, p + 3, code >> 24)
    return 0

def mark(w:mutbuf, label:u64) -> u64:
    store_word(w, 133000 + label * 8, load_word(w, 0) + 1)
    return 0

def fix(o:mutbuf, w:mutbuf, label:u64, link:u64) -> u64:
    n = load_word(w, 16)
    if n >= 40000:
        store_word(w, 8, NO_SPACE)
        return 0
    store_word(w, 270000 + n * 16, load_word(w, 0))
    store_word(w, 270008 + n * 16, label | (link << 32))
    store_word(w, 16, n + 1)
    emit(o, w, 0)
    return 0

def relocate(o:mutbuf, w:mutbuf) -> u64:
    n = load_word(w, 16)
    i = 0
    while i < n:
        at = load_word(w, 270000 + i * 16)
        packed = load_word(w, 270008 + i * 16)
        target = load_word(w, 133000 + (packed & 65535) * 8)
        if target == 0 or target > load_word(w, 0) or at >= load_word(w, 0):
            return 0
        delta = ((target - 1 - at) >> 2) & 0x3ffffff
        put32(o, at, 0x14000000 | ((packed >> 32) << 31) | delta)
        i = i + 1
    return 1

def load(o:mutbuf, w:mutbuf, reg:u64, slot:u64, second:u64) -> u64:
    emit(o, w, 0xf94003e0 | reg | (slot << 11) | (second << 10))
    return 0

def save(o:mutbuf, w:mutbuf, reg:u64, slot:u64, second:u64) -> u64:
    emit(o, w, 0xf90003e0 | reg | (slot << 11) | (second << 10))
    return 0

def prologue(o:mutbuf, w:mutbuf, fn:u64, arity:u64) -> u64:
    emit(o, w, 0xa9bf7bfd)
    emit(o, w, 0x910003fd)
    emit(o, w, 0xd14023ff)
    i = 0
    while i < arity:
        if fn == 0:
            save(o, w, 2 * i, 64 + i, 0)
            save(o, w, 2 * i + 1, 64 + i, 1)
        else:
            emit(o, w, 0xf9400009 | (i << 11))
            emit(o, w, 0xf940040a | (i << 11))
            save(o, w, 9, 64 + i, 0)
            save(o, w, 10, 64 + i, 1)
        i = i + 1
    return 0

def outgoing(s:readbuf, o:mutbuf, w:mutbuf, start:u64, amount:u64) -> u64:
    i = 0
    while i < amount:
        value = 64 + load_word(s, start + 8 * i)
        load(o, w, 9, value, 0)
        load(o, w, 10, value, 1)
        save(o, w, 9, i, 0)
        save(o, w, 10, i, 1)
        i = i + 1
    return 0

def edge(s:readbuf, o:mutbuf, w:mutbuf, target:u64, start:u64, amount:u64) -> u64:
    row = load_word(w, 64 + 8 * target)
    if row == 0 or load_word(s, row + 32) != amount:
        store_word(w, 8, INVALID)
        return 0
    outgoing(s, o, w, start, amount)
    i = 0
    while i < amount:
        dest = 64 + load_word(s, row + 40 + i * 8)
        load(o, w, 9, i, 0)
        load(o, w, 10, i, 1)
        save(o, w, 9, dest, 0)
        save(o, w, 10, dest, 1)
        i = i + 1
    fix(o, w, target, 0)
    return 0

def lower(s:readbuf, o:mutbuf, w:mutbuf, row:u64) -> u64:
    tag = load_word(s, row)
    d = 64 + load_word(s, row + 8)
    imm = load_word(s, row + 16)
    width = load_word(s, row + 24)
    count = load_word(s, row + 32)
    start = row + 40
    if tag == 6:
        constant(o, w, imm)
    elif tag == 13:
        symbol = imm * 129 + 128
        descriptor = load_word(w, 64 + 8 * symbol)
        if descriptor == 0 or load_word(s, descriptor + 16) != count:
            store_word(w, 8, INVALID)
            return 0
        outgoing(s, o, w, start, count)
        emit(o, w, 0x910003e0)
        fix(o, w, symbol, 1)
        emit(o, w, MOVE)
    elif tag == 8:
        load(o, w, 9, 64 + load_word(s, start), 1)
    else:
        source = 64 + load_word(s, start)
        load(o, w, 9, source, 0)
        if count > 1:
            load(o, w, 10, 64 + load_word(s, start + 8), 0)
        if count > 2:
            load(o, w, 11, 64 + load_word(s, start + 16), 0)
        if tag == 31:
            load(o, w, 12, 64 + load_word(s, start + 24), 0)
            load(o, w, 13, source, 1)
            fill_bytes(o, w)
            return 0
        elif tag >= 9 and tag <= 12:
            memory(o, w, tag, source)
            if tag == 10 or tag == 12:
                return 0
        elif tag == 14:
            emit(o, w, 0xf100013f)
            emit(o, w, 0x9a8b1149)
        elif tag >= 15:
            arithmetic(o, w, tag, width)
    if width == 8:
        emit(o, w, 0x53001d29)
    elif width == 32:
        emit(o, w, 0x2a0903e9)
    save(o, w, 9, d, 0)
    save(o, w, 31, d, 1)
    return 0

def constant(o:mutbuf, w:mutbuf, value:u64) -> u64:
    emit(o, w, 0xd2800009 | ((value & 65535) << 5))
    half = 1
    while half < 4:
        part = (value >> (half * 16)) & 65535
        if part != 0:
            emit(o, w, 0xf2800009 | (half << 21) | (part << 5))
        half = half + 1
    return 0

def guard(o:mutbuf, w:mutbuf, cc:u64) -> u64:
    emit(o, w, 0x54000080 | cc)
    emit(o, w, 0xd2800ac0)
    emit(o, w, 0xd2800bc8)
    emit(o, w, 0xd4000001)
    return 0

def memory(o:mutbuf, w:mutbuf, tag:u64, source:u64) -> u64:
    load(o, w, 12, source, 1)
    emit(o, w, 0xeb0c015f)
    guard(o, w, 3)
    if tag >= 11:
        emit(o, w, 0xcb0a018c)
        emit(o, w, 0xf100219f)
        guard(o, w, 2)
    emit(o, w, 0xab0a0129)
    if tag == 9:
        emit(o, w, 0x39400129)
    elif tag == 10:
        emit(o, w, 0x3900012b)
    elif tag == 11:
        emit(o, w, 0xf9400129)
    else:
        emit(o, w, 0xf900012b)
    return 0

def fill_bytes(o:mutbuf, w:mutbuf) -> u64:
    emit(o, w, 0xeb0d015f)
    guard(o, w, 9)
    emit(o, w, 0xcb0a01ad)
    emit(o, w, 0xeb0d017f)
    guard(o, w, 9)
    emit(o, w, 0xab0a0129)
    emit(o, w, 0xb40000ab)
    emit(o, w, 0x3900012c)
    emit(o, w, 0x91000529)
    emit(o, w, 0xf100056b)
    emit(o, w, 0x54ffffa1)
    return 0

def arithmetic(o:mutbuf, w:mutbuf, tag:u64, width:u64) -> u64:
    if tag == 15 or tag == 20:
        emit(o, w, 0xea0a0129)
    elif tag == 16 or tag == 21:
        emit(o, w, 0xaa0a0129)
    elif tag == 17:
        emit(o, w, 0xab0a0129)
    elif tag == 18:
        emit(o, w, 0xeb0a0129)
    elif tag == 19:
        emit(o, w, 0x9b0a7d29)
    elif tag == 22:
        emit(o, w, 0xca0a0129)
    elif tag == 23 or tag == 24:
        emit(o, w, 0xf100015f | (width << 10))
        guard(o, w, 3)
        emit(o, w, choose(tag == 23, 0x9aca2129, 0x9aca2529))
    else:
        emit(o, w, 0xeb0a013f)
        c = 0
        if tag == 26:
            c = 1
        elif tag == 27:
            c = 3
        elif tag == 28:
            c = 9
        elif tag == 29:
            c = 8
        elif tag == 30:
            c = 2
        emit(o, w, 0x9a9f07e9 | ((c ^ 1) << 12))
    return 0
'''


def source(edited=False, text=SOURCE, module="native64"):
    constants = dict(MAGIC=MAGIC, INVALID=INVALID, NO_SPACE=NO_SPACE, MOVE=OTHER if edited else MOVE)

    class Names(ast.NodeTransformer):
        def visit_Name(self, node):
            return ast.copy_location(ast.Constant(constants[node.id]), node) if node.id in constants else node

    nodes = ast.fix_missing_locations(Names().visit(ast.parse(text))).body
    names = {n.name: "f"+str(i) for i, n in enumerate(nodes)}
    sigs = {n.name: ([arg.annotation.id for arg in n.args.args], n.returns.id) for n in nodes}
    total = total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        b = Builder(node, names, sigs, total)
        b.statements(node.body)
        functions.append(dict(name=names[node.name], params=[b.param(v) for v in b.params], returns=[b.returns],
                              effects=["read", "write", "trap"], entry="b0", blocks=b.blocks))
    doc = compact_authoring_cfg(dict(schema="hepta.hia.program.v9", module=module, functions=functions))
    return render_assembly(doc).encode()


if __name__ == "__main__":
    import sys
    with Path(sys.argv[1]).open("xb") as output:
        output.write(source())
