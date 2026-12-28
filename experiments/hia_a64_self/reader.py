"""Author a strict native reader for our numbered HIA assembly spelling."""
import ast
from author import source
from packet import TAGS

TEXT = r'''
def read(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(o) < 40 or length(w) < 24:
        return NO_SPACE
    store_word(w, 0, 0)
    store_word(w, 8, 0)
    store_word(w, 16, 40)
    want(s, w, "hia-asm.v1 hepta.hia.program.v")
    if take(s, w, "8 ") == 0:
        want(s, w, "9 ")
    if module(s, w) == 0:
        return INVALID
    rows = 0
    funcs = 0
    active = 0
    while load_word(w, 0) < length(s):
        if take(s, w, "end\n") == 1:
            if active != 1:
                return INVALID
            active = 0
        else:
            start = load_word(w, 16)
            if length(o) - start < 40:
                return NO_SPACE
            store_word(w, 16, start + 40)
            if take(s, w, "fn f") == 1:
                if active != 0 or funcs == 128:
                    return INVALID
                fn(s, o, w, start, funcs)
                funcs = funcs + 1
                active = 1
            elif active == 0:
                return INVALID
            elif take(s, w, "block b") == 1:
                ident = decimal(s, w)
                want(s, w, "(")
                count = params(s, o, w, 1)
                row(o, start, 2, ident, 0, 0, count)
            else:
                want(s, w, "  ")
                instruction(s, o, w, start)
            want(s, w, "\n")
            rows = rows + 1
            if rows > 16000:
                return INVALID
        if load_word(w, 8) != 0:
            return load_word(w, 8)
    if active != 0 or funcs == 0:
        return INVALID
    row(o, 0, MAGIC, load_word(w, 16), rows, funcs, 1)
    return load_word(w, 16)

def module(s:readbuf, w:mutbuf) -> u64:
    begin = load_word(w, 0)
    i = begin
    while i < length(s):
        c = byte(s, i)
        if c == 10:
            store_word(w, 0, i + 1)
            return choose(i > begin and i - begin <= 128, 1, 0)
        if c != 95 and (c < 97 or c > 122) and (i == begin or c < 48 or c > 57):
            return 0
        i = i + 1
    return 0

def fn(s:readbuf, o:mutbuf, w:mutbuf, start:u64, expected:u64) -> u64:
    number = decimal(s, w)
    want(s, w, "(")
    arity = params(s, o, w, 0)
    want(s, w, " -> (")
    result = typ(s, w)
    want(s, w, ") effects(read,write,trap)")
    want(s, w, " entry(b0)")
    if number != expected:
        store_word(w, 8, INVALID)
    row(o, start, 1, number, arity, result, 0)
    return 0

def params(s:readbuf, o:mutbuf, w:mutbuf, write:u64) -> u64:
    count = 0
    if take(s, w, ")") == 1:
        return 0
    while count < 64 and load_word(w, 8) == 0:
        want(s, w, "v")
        ident = decimal(s, w)
        if write == 1:
            append(o, w, ident)
        elif ident != count:
            store_word(w, 8, INVALID)
        want(s, w, ":")
        typ(s, w)
        count = count + 1
        if take(s, w, ")") == 1:
            return count
        want(s, w, ",")
    fail(w)
    return 0

def args(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    count = 0
    if take(s, w, ")") == 1:
        return 0
    while count < 64 and load_word(w, 8) == 0:
        want(s, w, "v")
        append(o, w, decimal(s, w))
        count = count + 1
        if take(s, w, ")") == 1:
            return count
        want(s, w, ",")
    fail(w)
    return 0

def instruction(s:readbuf, o:mutbuf, w:mutbuf, start:u64) -> u64:
    if take(s, w, "ret(v") == 1:
        append(o, w, decimal(s, w))
        want(s, w, ")")
        row(o, start, 3, 0, 0, 0, 1)
    elif take(s, w, "jump b") == 1:
        to = decimal(s, w)
        want(s, w, "(")
        count = args(s, o, w)
        row(o, start, 4, to, 0, 0, count)
    elif take(s, w, "branch v") == 1:
        append(o, w, decimal(s, w))
        want(s, w, " b")
        left = decimal(s, w)
        want(s, w, "(")
        yes = args(s, o, w)
        want(s, w, " b")
        right = decimal(s, w)
        want(s, w, "(")
        no = args(s, o, w)
        row(o, start, 5, left, right, yes, yes + no + 1)
    else:
        expression(s, o, w, start)
    return 0

def expression(s:readbuf, o:mutbuf, w:mutbuf, start:u64) -> u64:
    d = 0
    width = 0
    if take(s, w, "_") == 0:
        want(s, w, "v")
        d = decimal(s, w)
        want(s, w, ":")
        width = typ(s, w)
    want(s, w, " = ")
    tag = opcode(s, w)
    count = args(s, o, w)
    imm = 0
    if tag == 6:
        want(s, w, ' {"value":')
        if take(s, w, "true") == 1:
            imm = 1
        elif take(s, w, "false") == 0:
            imm = decimal(s, w)
        want(s, w, "}")
    elif tag == 7:
        want(s, w, ' {"mode":"wrap"}')
    elif tag == 13:
        want(s, w, ' {"function":"f')
        imm = decimal(s, w)
        want(s, w, '"}')
    row(o, start, tag, d, imm, width, count)
    return 0

def typ(s:readbuf, w:mutbuf) -> u64:
    if take(s, w, "readbuf") == 1:
        return 128
    if take(s, w, "mutbuf") == 1:
        return 128
    if take(s, w, "usize") == 1:
        return 64
    if take(s, w, "u64") == 1:
        return 64
    if take(s, w, "u32") == 1:
        return 32
    if take(s, w, "u8") == 1:
        return 8
    if take(s, w, "bool") == 1:
        return 1
    fail(w)
    return 0

def decimal(s:readbuf, w:mutbuf) -> u64:
    start = load_word(w, 0)
    i = start
    n = 0
    while i < length(s):
        c = byte(s, i)
        if c < 48 or c > 57:
            if i == start:
                fail(w)
            store_word(w, 0, i)
            return n
        if n > 1844674407370955161 or (n == 1844674407370955161 and c > 53) or (i != start and n == 0):
            fail(w)
            return 0
        n = n * 10 + (c - 48)
        i = i + 1
    fail(w)
    return 0

def eat(s:readbuf, w:mutbuf, n:u64, a:u64, b:u64, c:u64, d:u64) -> u64:
    at = load_word(w, 0)
    if n > length(s) - at:
        return 0
    i = 0
    part = a
    while i < n:
        if i == 8:
            part = b
        if i == 16:
            part = c
        if i == 24:
            part = d
        if byte(s, at + i) != (part & 255):
            return 0
        part = part >> 8
        i = i + 1
    store_word(w, 0, at + n)
    return 1

def must(s:readbuf, w:mutbuf, n:u64, a:u64, b:u64, c:u64, d:u64) -> u64:
    if eat(s, w, n, a, b, c, d) == 0:
        fail(w)
    return 0

def fail(w:mutbuf) -> u64:
    if load_word(w, 8) == 0:
        store_word(w, 8, INVALID)
    return 0

def append(o:mutbuf, w:mutbuf, value:u64) -> u64:
    at = load_word(w, 16)
    if length(o) - at < 8:
        store_word(w, 8, NO_SPACE)
        return 0
    store_word(o, at, value)
    store_word(w, 16, at + 8)
    return 0

def row(o:mutbuf, at:u64, tag:u64, dest:u64, imm:u64, width:u64, count:u64) -> u64:
    store_word(o, at, tag)
    store_word(o, at + 8, dest)
    store_word(o, at + 16, imm)
    store_word(o, at + 24, width)
    store_word(o, at + 32, count)
    return 0
'''


def assembly():
    class Words(ast.NodeTransformer):
        def visit_Call(self, node):
            if node.func.id in ("take", "want"):
                blob = node.args[2].value.encode()
                if not 0 < len(blob) <= 32:
                    raise ValueError("literal")
                parts = [int.from_bytes(blob[i:i+8], "little") for i in range(0, 32, 8)]
                node.func.id = "eat" if node.func.id == "take" else "must"
                node.args[2:] = [ast.Constant(n) for n in (len(blob), *parts)]
            return self.generic_visit(node)

    code = TEXT+"\ndef opcode(s:readbuf, w:mutbuf) -> u64:\n"
    for i in range(6, len(TAGS)):
        code += f'    if take(s, w, "{TAGS[i]}(") == 1:\n        return {i}\n'
    code += "    fail(w)\n    return 0\n"
    return source(text=ast.unparse(ast.fix_missing_locations(Words().visit(ast.parse(code)))),
                  module="native64_reader")
