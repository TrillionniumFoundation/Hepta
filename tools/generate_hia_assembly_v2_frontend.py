"""Author a separate HIA-native assembly convenience frontend.

Python is a source authoring aid only. The checked-in HIA image scans input,
handles UTF-8/comments, expands v2 spelling and writes v1 bytes at runtime.
The following native compiler remains the semantic admission authority. This
module deliberately does not grow the bounded compiler's single-image core.
"""
from __future__ import annotations

import ast
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions

ROOT = Path(__file__).resolve().parents[1]
SOURCE_PATH = ROOT / 'examples/hia_bootstrap/assembly_v2_frontend.hepta'
SOURCE = r'''
def expand(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(w) < 128:
        return 4294967293
    if length(s) > 1048576:
        return 4294967294
    fill_range(w, 0, 128, 0)
    # The existing v1 native wire path is byte-for-byte passthrough. Its own
    # compiler retains authority over its historical lexical/capacity domain.
    first = 0
    while first < length(s) and (byte(s, first) == 32 or byte(s, first) == 9 or byte(s, first) == 10 or byte(s, first) == 13):
        first = first + 1
    if matches(s, first, length(s), L_v1) == 1 and first + 10 < length(s):
        separator = byte(s, first + 10)
        if separator == 32 or separator == 9 or separator == 10 or separator == 13:
            copy(s, o, w, 0, length(s))
            if load_word(w, 8) != 0:
                return load_word(w, 8)
            return load_word(w, 0)
    status = text_valid(s)
    if status != 0:
        return status
    start = 0
    while start < length(s):
        end = start
        while end < length(s) and byte(s, end) != 10:
            end = end + 1
        stop = end
        if stop > start and byte(s, stop - 1) == 13:
            stop = stop - 1
        previous = load_word(w, 0)
        result = line(s, o, w, start, stop)
        if result != 0:
            return result
        if load_word(w, 8) != 0:
            return load_word(w, 8)
        if load_word(w, 0) - previous > 16385:
            return 4294967294
        start = end + 1
    if load_word(w, 16) == 0 or load_word(w, 64) != 0:
        return 4294967295
    return load_word(w, 0)

def text_valid(s:readbuf) -> u64:
    at = 0
    lines = 1
    width = 0
    while at < length(s):
        ch = byte(s, at)
        if ch == 10:
            lines = lines + 1
            width = 0
            if lines > 16384:
                return 4294967294
        else:
            width = width + 1
            if width > 16384:
                return 4294967294
        if ch < 32 and ch != 9 and ch != 10 and ch != 13:
            return 4294967295
        if ch == 13 and at + 1 < length(s) and byte(s, at + 1) != 10:
            return 4294967295
        if ch >= 128:
            extra = 0
            low = 128
            high = 191
            if ch >= 194 and ch <= 223:
                extra = 1
            if ch >= 224 and ch <= 239:
                extra = 2
                if ch == 224:
                    low = 160
                if ch == 237:
                    high = 159
            if ch >= 240 and ch <= 244:
                extra = 3
                if ch == 240:
                    low = 144
                if ch == 244:
                    high = 143
            if extra == 0 or at + extra >= length(s):
                return 4294967295
            if byte(s, at + 1) < low or byte(s, at + 1) > high:
                return 4294967295
            if ch == 239 and byte(s, at + 1) == 187 and byte(s, at + 2) == 191:
                return 4294967295
            i = 2
            while i <= extra:
                if byte(s, at + i) < 128 or byte(s, at + i) > 191:
                    return 4294967295
                i = i + 1
            width = width + extra
            if width > 16384:
                return 4294967294
            at = at + extra
        at = at + 1
    return 0

def line(s:readbuf, o:mutbuf, w:mutbuf, start:u64, end:u64) -> u64:
    start = space(s, start, end)
    end = trim(s, start, end)
    if start == end:
        return 0
    version = load_word(w, 16)
    if version == 0:
        if byte(s, start) == 35:
            store_word(w, 24, 1)
            return 0
        version = 0
        if matches(s, start, end, L_v1) == 1:
            version = 1
        if matches(s, start, end, L_v2) == 1:
            version = 2
        if version == 0 or start + 10 >= end or space(s, start + 10, end) == start + 10:
            return 4294967295
        if version == 1 and load_word(w, 24) != 0:
            return 4294967295
        if version == 2:
            end = trim(s, start, comment_end(s, start, end))
        schema = space(s, start + 10, end)
        if matches(s, schema, end, L_core8) == 0 and matches(s, schema, end, L_core9) == 0:
            return 4294967295
        module = space(s, schema + 20, end)
        if module == schema + 20 or module == end or name_end(s, module, end) != end:
            return 4294967295
        store_word(w, 16, version)
        emit(o, w, L_v1)
        copy(s, o, w, start + 10, end)
        append(o, w, 10)
        return 0
    if version == 2:
        end = trim(s, start, comment_end(s, start, end))
        if start == end:
            return 0
        if matches(s, start, end, L_fn) == 1 and space(s, start + 2, end) > start + 2:
            if load_word(w, 64) != 0 or function(s, w, start, end) == 0:
                return 4294967295
        if matches(s, start, end, L_end) == 1 and end - start == 3:
            if load_word(w, 64) == 0:
                return 4294967295
            store_word(w, 64, 0)
        if matches(s, start, end, L_block) == 1 and space(s, start + 5, end) > start + 5:
            return block(s, o, w, start, end)
        at = start
        while at < end and byte(s, at) != 61:
            at = at + 1
        if at < end:
            rhs = space(s, at + 1, end)
            if matches(s, rhs, end, L_const) == 1 and space(s, rhs + 5, end) > rhs + 5:
                return constant(s, o, w, start, at, space(s, rhs + 5, end), end)
            if matches(s, rhs, end, L_call) == 1 and space(s, rhs + 4, end) > rhs + 4:
                return call(s, o, w, start, at, space(s, rhs + 4, end), end)
            zero = explicit_zero(s, rhs, end)
            if zero != 0:
                return constant(s, o, w, start, at, zero, zero + 2)
    copy(s, o, w, start, end)
    append(o, w, 10)
    return 0

def function(s:readbuf, w:mutbuf, start:u64, end:u64) -> u64:
    name = space(s, start + 2, end)
    at = name_end(s, name, end)
    if at == name or at >= end or byte(s, at) != 40:
        return 0
    params = at + 1
    close = parens(s, at, end, 1)
    if close == 18446744073709551615:
        return 0
    store_word(w, 32, params)
    store_word(w, 40, close)
    at = space(s, close + 1, end)
    if matches(s, at, end, L_arrow) == 0:
        return 0
    at = space(s, at + 2, end)
    close = parens(s, at, end, 0)
    if close == 18446744073709551615:
        return 0
    at = space(s, close + 1, end)
    if at == close + 1 or matches(s, at, end, L_effects) == 0:
        return 0
    close = parens(s, at + 7, end, 0)
    if close == 18446744073709551615:
        return 0
    at = space(s, close + 1, end)
    if at == close + 1 or matches(s, at, end, L_entry) == 0:
        return 0
    entry = at + 6
    at = name_end(s, entry, end)
    if at == entry or at >= end or byte(s, at) != 41:
        return 0
    store_word(w, 48, entry)
    store_word(w, 56, at)
    tail = space(s, at + 1, end)
    if tail != end:
        if tail == at + 1 or matches(s, tail, end, L_loans) == 0 or byte(s, end - 1) != 41:
            return 0
        # Parentheses in origins cannot bypass the public function grammar.
        tail = tail + 13
        while tail < end - 1:
            if byte(s, tail) == 40 or byte(s, tail) == 41:
                return 0
            tail = tail + 1
    store_word(w, 64, 1)
    return 1

def block(s:readbuf, o:mutbuf, w:mutbuf, start:u64, end:u64) -> u64:
    name = space(s, start + 5, end)
    open = name_end(s, name, end)
    if open == name or open >= end or byte(s, open) != 40 or load_word(w, 64) == 0:
        return 4294967295
    at = space(s, open + 1, end)
    if at < end and byte(s, at) == 42:
        close = space(s, at + 1, end)
        if close + 1 != end or byte(s, close) != 41:
            return 4294967295
        if equal(s, name, open, load_word(w, 48), load_word(w, 56)) == 0:
            return 4294967295
        copy(s, o, w, start, open + 1)
        copy(s, o, w, load_word(w, 32), load_word(w, 40))
        emit(o, w, L_close_lf)
        return 0
    close = parens(s, open, end, 1)
    if close + 1 != end:
        return 4294967295
    copy(s, o, w, start, end)
    append(o, w, 10)
    return 0

def constant(s:readbuf, o:mutbuf, w:mutbuf, start:u64, equal_at:u64, value:u64, end:u64) -> u64:
    left = trim(s, start, equal_at)
    if left == start or items(s, start, left, 1) == 0 or value == end:
        return 4294967295
    if literal(s, value, end) == 0:
        return 4294967295
    # JSON -0 denotes the same integer zero as the hosted Core parser. The
    # unsigned native v1 literal parser rejects a minus sign, so emit the
    # canonical zero spelling instead of narrowing the v2 admission domain.
    if end - value == 2 and byte(s, value) == 45 and byte(s, value + 1) == 48:
        value = value + 1
    copy(s, o, w, start, left)
    emit(o, w, L_const_open)
    copy(s, o, w, value, end)
    emit(o, w, L_brace_lf)
    return 0

def call(s:readbuf, o:mutbuf, w:mutbuf, start:u64, equal_at:u64, callee:u64, end:u64) -> u64:
    left = trim(s, start, equal_at)
    if left == start:
        return 4294967295
    if left - start != 1 or byte(s, start) != 95:
        if items(s, start, left, 1) == 0:
            return 4294967295
    open = name_end(s, callee, end)
    if open == callee:
        return 4294967295
    close = parens(s, open, end, 0)
    if close + 1 != end:
        return 4294967295
    copy(s, o, w, start, left)
    emit(o, w, L_call_open)
    copy(s, o, w, open + 1, close)
    emit(o, w, L_function_open)
    copy(s, o, w, callee, open)
    emit(o, w, L_quote_brace_lf)
    return 0

def literal(s:readbuf, start:u64, end:u64) -> u64:
    if end - start == 4 and matches(s, start, end, L_true) == 1:
        return 1
    if end - start == 5 and matches(s, start, end, L_false) == 1:
        return 1
    if end - start == 4 and matches(s, start, end, L_null) == 1:
        return 1
    at = start
    if at < end and byte(s, at) == 45:
        at = at + 1
    if at == end:
        return 0
    if byte(s, at) == 48 and at + 1 != end:
        return 0
    while at < end:
        if byte(s, at) < 48 or byte(s, at) > 57:
            return 0
        at = at + 1
    return 1

def parens(s:readbuf, at:u64, end:u64, typed:u64) -> u64:
    if at >= end or byte(s, at) != 40:
        return 18446744073709551615
    close = at + 1
    while close < end and byte(s, close) != 41:
        close = close + 1
    if close == end or items(s, at + 1, close, typed) == 0:
        return 18446744073709551615
    return close

def items(s:readbuf, start:u64, end:u64, typed:u64) -> u64:
    at = space(s, start, end)
    if at == end:
        return 1
    count = 0
    while at < end:
        stop = name_end(s, at, end)
        if stop == at:
            return 0
        at = space(s, stop, end)
        if typed == 1:
            if at == end or byte(s, at) != 58:
                return 0
            at = space(s, at + 1, end)
            stop = name_end(s, at, end)
            if stop == at:
                return 0
            at = space(s, stop, end)
        count = count + 1
        if count > 256:
            return 0
        if at == end:
            return 1
        if byte(s, at) != 44:
            return 0
        at = space(s, at + 1, end)
        if at == end:
            return 0
    return 0

def name_end(s:readbuf, start:u64, end:u64) -> u64:
    if start >= end or initial(byte(s, start)) == 0:
        return start
    at = start + 1
    while at < end:
        ch = byte(s, at)
        if initial(ch) == 0 and (ch < 48 or ch > 57):
            return at
        at = at + 1
        if at - start > 128:
            return start
    return at

def initial(ch:u64) -> u64:
    if ch == 95 or (ch >= 65 and ch <= 90) or (ch >= 97 and ch <= 122):
        return 1
    return 0

def space(s:readbuf, start:u64, end:u64) -> u64:
    while start < end and (byte(s, start) == 32 or byte(s, start) == 9):
        start = start + 1
    return start

def trim(s:readbuf, start:u64, end:u64) -> u64:
    while end > start and (byte(s, end - 1) == 32 or byte(s, end - 1) == 9):
        end = end - 1
    return end

def comment_end(s:readbuf, start:u64, end:u64) -> u64:
    quote = 0
    escape = 0
    while start < end:
        ch = byte(s, start)
        if quote == 1:
            if escape == 1:
                escape = 0
            else:
                if ch == 92:
                    escape = 1
                else:
                    if ch == 34:
                        quote = 0
        else:
            if ch == 35:
                return start
            if ch == 34:
                quote = 1
        start = start + 1
    return end

def equal(s:readbuf, start:u64, end:u64, other:u64, stop:u64) -> u64:
    if end - start != stop - other:
        return 0
    while start < end:
        if byte(s, start) != byte(s, other):
            return 0
        start = start + 1
        other = other + 1
    return 1

def matches(s:readbuf, start:u64, end:u64, n:u64, a:u64, b:u64, c:u64) -> u64:
    if start > end or end - start < n:
        return 0
    i = 0
    while i < n:
        word = a
        shift = i * 8
        if i >= 8:
            word = b
            shift = (i - 8) * 8
        if i >= 16:
            word = c
            shift = (i - 16) * 8
        if byte(s, start + i) != ((word >> shift) & 255):
            return 0
        i = i + 1
    return 1

def emit(o:mutbuf, w:mutbuf, n:u64, a:u64, b:u64, c:u64) -> u64:
    i = 0
    while i < n:
        word = a
        shift = i * 8
        if i >= 8:
            word = b
            shift = (i - 8) * 8
        if i >= 16:
            word = c
            shift = (i - 16) * 8
        append(o, w, (word >> shift) & 255)
        i = i + 1
    return 0

def copy(s:readbuf, o:mutbuf, w:mutbuf, start:u64, end:u64) -> u64:
    if load_word(w, 16) != 2:
        while start < end:
            append(o, w, byte(s, start))
            start = start + 1
        return 0
    # Native v1 tokens use spaces. V2 permits TAB between tokens. Only a
    # complete JSON escape for a legal ASCII name character is normalized;
    # other quoted bytes, including invalid raw controls, keep their spelling.
    quote = 0
    escape = 0
    while start < end:
        ch = byte(s, start)
        if quote == 1 and escape == 0 and ch == 92:
            decoded = word_escape(s, start, end)
            if decoded != 0:
                ch = decoded
                start = start + 5
        if ch == 9 and quote == 0:
            append(o, w, 32)
        else:
            append(o, w, ch)
        if quote == 1:
            if escape == 1:
                escape = 0
            else:
                if ch == 92:
                    escape = 1
                else:
                    if ch == 34:
                        quote = 0
        else:
            if ch == 34:
                quote = 1
        start = start + 1
    return 0

def append(o:mutbuf, w:mutbuf, value:u64) -> u64:
    at = load_word(w, 0)
    if at >= length(o) or at >= 1048576:
        store_word(w, 8, 4294967294)
    else:
        store(o, at, value)
        store_word(w, 0, at + 1)
    return 0

def explicit_zero(s:readbuf, rhs:u64, end:u64) -> u64:
    # Normalize exactly const() {"value": -0}, including permitted token
    # whitespace. Do not rewrite strings, other attributes or invalid -00.
    if matches(s, rhs, end, L_const) == 0:
        return 0
    close = parens(s, rhs + 5, end, 0)
    if close == 18446744073709551615 or space(s, rhs + 6, close) != close:
        return 0
    attr = space(s, close + 1, end)
    if attr == close + 1 or attr == end or byte(s, attr) != 123:
        return 0
    key = space(s, attr + 1, end)
    key_end = quoted_word(s, key, end, L_value_word)
    if key_end == 0:
        return 0
    colon = space(s, key_end, end)
    if colon == end or byte(s, colon) != 58:
        return 0
    value = space(s, colon + 1, end)
    if end - value < 3 or byte(s, value) != 45 or byte(s, value + 1) != 48:
        return 0
    tail = space(s, value + 2, end)
    if tail + 1 != end or byte(s, tail) != 125:
        return 0
    return value

def hex_digit(ch:u64) -> u64:
    if ch >= 48 and ch <= 57:
        return ch - 48
    if ch >= 65 and ch <= 70:
        return ch - 55
    if ch >= 97 and ch <= 102:
        return ch - 87
    return 16

def word_escape(s:readbuf, start:u64, end:u64) -> u64:
    # Only a complete JSON u00 escape for the existing ASCII name alphabet
    # can shrink to one byte. Punctuation, controls, non-ASCII and malformed
    # escapes remain unchanged for the original semantic admission path.
    if end - start < 6 or byte(s, start) != 92 or byte(s, start + 1) != 117:
        return 0
    if byte(s, start + 2) != 48 or byte(s, start + 3) != 48:
        return 0
    high = hex_digit(byte(s, start + 4))
    low = hex_digit(byte(s, start + 5))
    if high == 16 or low == 16:
        return 0
    decoded = high * 16 + low
    if initial(decoded) == 1 or (decoded >= 48 and decoded <= 57):
        return decoded
    return 0

def quoted_word(s:readbuf, start:u64, end:u64, n:u64, a:u64, b:u64, c:u64) -> u64:
    # Compare one bounded quoted JSON word to a fixed ASCII literal without
    # constructing a second input or weakening the original -0 shape check.
    if n > 24 or start >= end or byte(s, start) != 34:
        return 0
    at = start + 1
    i = 0
    while i < n:
        if at >= end:
            return 0
        ch = byte(s, at)
        step = 1
        if ch == 92:
            ch = word_escape(s, at, end)
            if ch == 0:
                return 0
            step = 6
        word = a
        shift = i * 8
        if i >= 8:
            word = b
            shift = (i - 8) * 8
        if i >= 16:
            word = c
            shift = (i - 16) * 8
        if ch != ((word >> shift) & 255):
            return 0
        at = at + step
        i = i + 1
    if at >= end or byte(s, at) != 34:
        return 0
    return at + 1

'''

LITERALS = {
    'v1': 'hia-asm.v1', 'v2': 'hia-asm.v2',
    'core8': 'hepta.hia.program.v8', 'core9': 'hepta.hia.program.v9',
    'fn': 'fn', 'end': 'end', 'block': 'block', 'const': 'const', 'call': 'call',
    'arrow': '->', 'effects': 'effects(', 'entry': 'entry(', 'loans': 'return_loans(',
    'close_lf': ')\n', 'const_open': ' = const() {"value":', 'brace_lf': '}\n',
    'call_open': ' = call(', 'function_open': ') {"function":"',
    'quote_brace_lf': '"}\n', 'true': 'true', 'false': 'false', 'null': 'null',
    'value_word': 'value',
}


def source_program():
    literals = {}
    for name, value in LITERALS.items():
        raw = value.encode('ascii')
        assert len(raw) <= 24
        literals['L_' + name] = [len(raw), *(int.from_bytes(raw[i:i+8], 'little') for i in (0, 8, 16))]

    class Expand(ast.NodeTransformer):
        def visit_Call(self, node):
            node = self.generic_visit(node)
            args = []
            for arg in node.args:
                if isinstance(arg, ast.Name) and arg.id in literals:
                    args.extend(ast.Constant(value) for value in literals[arg.id])
                else:
                    args.append(arg)
            node.args = args
            return node

    return ast.unparse(ast.fix_missing_locations(Expand().visit(ast.parse(SOURCE))))


def document():
    nodes = ast.parse(source_program()).body
    names = {node.name: 'f' + str(i) for i, node in enumerate(nodes)}
    signatures = {n.name: ([a.annotation.id for a in n.args.args], n.returns.id) for n in nodes}
    total = total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = Builder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({'name': names[node.name], 'params': [builder.param(p) for p in builder.params],
                          'returns': [builder.returns], 'effects': ['read', 'write', 'trap'],
                          'entry': 'b0', 'blocks': builder.blocks})
    return compact_authoring_cfg({'schema': 'hepta.hia.program.v9',
                                  'module': 'assembly_v2_frontend', 'functions': functions})


def main():
    result = document()
    SOURCE_PATH.write_text(render_assembly(result))
    print(SOURCE_PATH.name, SOURCE_PATH.stat().st_size,
          sum(len(block['ops']) for fn in result['functions'] for block in fn['blocks']))


if __name__ == '__main__':
    main()
