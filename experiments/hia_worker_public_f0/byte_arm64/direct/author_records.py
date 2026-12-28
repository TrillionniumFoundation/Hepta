"""Offline authoring of the three-stage and four-stage native byte-graph filters.

These expressions generate source only. Neither HIA compiler calls Python.
"""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OPS = ('const', 'int.add.wrap', 'int.sub.wrap', 'int.mul.wrap', 'bit.not', 'bit.xor',
       'bit.and', 'bit.or', 'compare.eq', 'compare.ne', 'compare.lt', 'compare.le',
       'compare.gt', 'compare.ge', 'bool.and', 'bool.or', 'bool.not', 'select', 'call')

# The previous two mandatory stages have already parsed the source and verified
# the entire wrapped Core. The first function is the fixed byte-map driver.
FRONT = '''
def lower(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 2555 or length(s) > 35322 or length(o) < 1048576 or length(w) < 1048576:
        return 4294967295
    put(o, 48, 8192)
    put(o, 56, 128)
    decoded = widen(decode_json(s, w, o))
    if decoded > 1048576:
        return 4294967295
    if shape(w, 0, K_schema | K_module | K_functions) != 1:
        return 4294967295
    if text_is(w, field(w, 0, K_schema), L_hepta_hia_program_v9) != 1:
        return 4294967295
    if text_is(w, field(w, 0, K_module), L_selfhost_exec) != 1:
        return 4294967295
    funcs = field(w, 0, K_functions)
    if kind(w, funcs) != 5 or count(w, funcs) < 2 or count(w, funcs) > 5:
        return 4294967295
    wrapper = child(w, funcs)
    if text_is(w, field(w, wrapper, K_name), L_f0) != 1:
        return 4294967295
    fn = next_node(w, wrapper)
    if text_is(w, field(w, fn, K_name), L_transform) != 1:
        return 4294967295
    index = 0
    while fn != 18446744073709551615:
        index = encode_function(s, o, w, fn, index)
        if index > 144:
            return 4294967295
        fn = next_node(w, fn)
    if index < 2 or byte(o, 0) != 1 or byte(o, 1) != 1 or byte(o, 2) != 1 or byte(o, 3) != 0:
        return 4294967295
    return index * 12

def tag(w:mutbuf, node:u64) -> u64:
    if text_is(w, node, L_u8) == 1:
        return 1
    if text_is(w, node, L_bool) == 1:
        return 2
    return 0

def identical(w:mutbuf, a:u64, b:u64) -> u64:
    if kind(w, a) != 4 or kind(w, b) != 4:
        return 0
    size = count(w, a)
    if size == 0 or size > 24 or size != count(w, b):
        return 0
    left = get(w, 64 + a * 56 + 24)
    right = get(w, 64 + b * 56 + 24)
    i = 0
    while i < size:
        if byte(w, left + i) != byte(w, right + i):
            return 0
        i = i + 1
    return 1

def label(w:mutbuf, fn:u64, block:u64, first:u64, name:u64, callee:u64) -> u64:
    cursor = block
    function = fn
    row = first
    while function != 18446744073709551615:
        while cursor != 18446744073709551615:
            row = row + 2 + count(w, field(w, cursor, K_ops))
            cursor = next_node(w, cursor)
            if callee == 0 and cursor != 18446744073709551615:
                if identical(w, field(w, cursor, K_id), name) == 1:
                    return row
        if callee == 0:
            return 144
        function = next_node(w, function)
        if function != 18446744073709551615:
            if identical(w, field(w, function, K_name), name) == 1:
                return row
            cursor = child(w, field(w, function, K_blocks))
    return 144

def slot(w:mutbuf, block:u64, before:u64, name:u64) -> u64:
    variable = child(w, field(w, block, K_params))
    n = 1
    while variable != 18446744073709551615:
        if identical(w, field(w, variable, K_name), name) == 1:
            return n
        variable = next_node(w, variable)
        n = n + 1
    operation = child(w, field(w, block, K_ops))
    while operation != 18446744073709551615 and operation != before:
        out = child(w, field(w, operation, K_out))
        if identical(w, field(w, out, K_name), name) == 1:
            return n
        operation = next_node(w, operation)
        n = n + 1
    return 0

def args(o:mutbuf, w:mutbuf, block:u64, before:u64, array:u64, at:u64) -> u64:
    if kind(w, array) != 5 or count(w, array) > 3 or count(w, array) == 0:
        return 0
    item = child(w, array)
    pos = at
    while item != 18446744073709551615:
        index = slot(w, block, before, item)
        if index == 0 or index > 27:
            return 0
        store(o, pos, index)
        pos = pos + 1
        item = next_node(w, item)
    return 1

def clear_row(o:mutbuf, at:u64) -> u64:
    i = 0
    while i < 12:
        store(o, at + i, 0)
        i = i + 1
    return 0

def encode_function(s:readbuf, o:mutbuf, w:mutbuf, fn:u64, start:u64) -> u64:
    blocks = field(w, fn, K_blocks)
    if kind(w, blocks) != 5 or count(w, blocks) == 0 or count(w, blocks) > 6:
        return 145
    ret = tag(w, child(w, field(w, fn, K_returns)))
    if ret == 0:
        return 145
    block = child(w, blocks)
    row = start
    total = 0
    while block != 18446744073709551615:
        total = total + count(w, field(w, block, K_ops))
        if total > 24:
            return 145
        row = encode_block(s, o, w, fn, block, row, ret)
        if row > 144:
            return 145
        ret = 0
        block = next_node(w, block)
    return row

def encode_block(s:readbuf, o:mutbuf, w:mutbuf, fn:u64, block:u64, row:u64, ret:u64) -> u64:
    params = field(w, block, K_params)
    if kind(w, params) != 5 or count(w, params) == 0 or count(w, params) > 3:
        return 145
    operations = field(w, block, K_ops)
    if kind(w, operations) != 5 or row + 2 + count(w, operations) > 144:
        return 145
    at = row * 12
    clear_row(o, at)
    store(o, at, choose(ret == 0, 2, 1))
    store(o, at + 1, ret)
    param = child(w, params)
    pos = at + 2
    while param != 18446744073709551615:
        ty = tag(w, field(w, param, K_type))
        if ty == 0:
            return 145
        store(o, pos, ty)
        pos = pos + 1
        param = next_node(w, param)
    address = at + 12
    op = child(w, operations)
    while op != 18446744073709551615:
        clear_row(o, address)
        if instruction(s, o, w, fn, block, row, op, address) == 0:
            return 145
        address = address + 12
        op = next_node(w, op)
    clear_row(o, address)
    if terminate(o, w, fn, block, row, address) == 0:
        return 145
    return row + 2 + count(w, operations)

def literal(s:readbuf, w:mutbuf, value:u64, ty:u64) -> u64:
    token = kind(w, value)
    if ty == 2:
        if token == 1 or token == 2:
            return token - 1
        return 256
    size = count(w, value)
    if token != 3 or size == 0 or size > 3:
        return 256
    start = get(w, 64 + value * 56 + 24)
    i = 0
    result = 0
    while i < size:
        c = byte(s, start + i)
        if c < 48 or c > 57:
            return 256
        result = result * 10 + c - 48
        i = i + 1
    return result

def attribute(w:mutbuf, attrs:u64, iscall:u64) -> u64:
    if kind(w, attrs) != 6 or count(w, attrs) != 1:
        return 18446744073709551615
    value = child(w, attrs)
    start = get(w, 64 + value * 56 + 40)
    size = get(w, 64 + value * 56 + 48)
    if iscall == 1:
        if same(w, start, size, L_function) == 1:
            return value
    else:
        if same(w, start, size, L_value) == 1:
            return value
    return 18446744073709551615

def instruction(s:readbuf, o:mutbuf, w:mutbuf, fn:u64, block:u64, row:u64, op:u64, at:u64) -> u64:
    code = opcode(w, field(w, op, K_op))
    out = field(w, op, K_out)
    result = tag(w, field(w, child(w, out), K_type))
    if code == 0 or result == 0 or count(w, out) != 1:
        return 0
    store(o, at, code)
    attrs = field(w, op, K_attrs)
    array = field(w, op, K_args)
    if code == 3:
        value = literal(s, w, attribute(w, attrs, 0), result)
        if value > 255 or count(w, array) != 0:
            return 0
        store(o, at + 1, value)
        store(o, at + 2, result)
        return 1
    if code == 21:
        target = label(w, fn, block, row, attribute(w, attrs, 1), 1)
        if target >= 144:
            return 0
        store(o, at + 1, target)
        return args(o, w, block, op, array, at + 2)
    width = 2
    if code == 7 or code == 19:
        width = 1
    if code == 20:
        width = 3
    if count(w, array) != width or count(w, attrs) != 0:
        return 0
    return args(o, w, block, op, array, at + 1)

def edge(o:mutbuf, w:mutbuf, fn:u64, block:u64, row:u64, branch:u64, at:u64) -> u64:
    target = label(w, fn, block, row, field(w, branch, K_target), 0)
    if target >= 144:
        return 0
    store(o, at, target)
    return args(o, w, block, 18446744073709551615, field(w, branch, K_args), at + 1)

def terminate(o:mutbuf, w:mutbuf, fn:u64, block:u64, row:u64, at:u64) -> u64:
    term = field(w, block, K_term)
    op = field(w, term, K_op)
    if text_is(w, op, L_ret) == 1:
        values = field(w, term, K_values)
        if count(w, values) != 1:
            return 0
        store(o, at, 22)
        return args(o, w, block, 18446744073709551615, values, at + 1)
    if text_is(w, op, L_jump) == 1:
        store(o, at, 23)
        return edge(o, w, fn, block, row, term, at + 1)
    if text_is(w, op, L_branch) == 1:
        cond = slot(w, block, 18446744073709551615, field(w, term, K_cond))
        if cond == 0 or cond > 27:
            return 0
        store(o, at, 24)
        store(o, at + 1, cond)
        if edge(o, w, fn, block, row, field(w, term, K_then), at + 2) == 0:
            return 0
        return edge(o, w, fn, block, row, field(w, term, K_else), at + 6)
    return 0

def opcode(w:mutbuf, op:u64) -> u64:
'''


def lower_document():
    from tools import generate_hia_core_json_frontend as graph
    literals = {**graph.LITERALS, **{k: k for k in ('f0', 'transform', 'u8', 'bool', 'function', 'value')}}
    source = FRONT
    for i, name in enumerate(OPS, 3):
        literals['op'+str(i)] = name
        source += f'    if text_is(w, op, L_op{i}) == 1:\n        return {i}\n'
    source += '    return 0\n\n'
    source += graph.FRONTEND[graph.FRONTEND.index('def kind('):graph.FRONTEND.index('def emit(')]
    return graph.document(frontend_text=source, literal_values=literals, module='byte_graph_to_records')


def pack_source(root):
    """The two approved concatenations and exact component boundaries are static."""
    from struct import unpack
    import envelope
    base = root/'experiments/hia_worker_public_f0'
    prior = (base/'byte_pack/archive.hepta').read_text()
    text = prior[:prior.index('block check0(')]
    sha_helpers = prior[prior.index('fn f1('):]
    parts = [384977, 516444, 246143, 77778-542]
    pins = ['b1feb323a877c5367fae699881085a32a1a5828284ed9161c7367fd460416277',
            'cc08f313e0551561423ba926c76d16a037274fd214abc5431bfcb5c3bfe215bb']

    def const(name, value, ty='usize'):
        return f'  {name}:{ty} = const() {{"value":{value}}}\n'

    for i, pin in enumerate(pins):
        body = parts[:3+i]
        image = envelope.expected([bytes(length) for length in body])
        header = image[:-sum(body)]
        alternative = 'reject()' if i else 'check1(input0,hash0)'
        text += f'block check{i}(input{i}:readbuf,hash{i}:mutbuf)\n'
        for j, word in enumerate(unpack('<4Q', bytes.fromhex(pin))):
            text += const(f'digest{i}_{j}', word, 'u64')
        fields = ','.join(f'digest{i}_{j}' for j in range(4))
        text += f'  digest{i}_r:u64 = call(hash{i},{fields}) {{"function":"f6"}}\n'
        text += const(f'one{i}', 1, 'u64')
        text += f'''  match{i}:bool = compare.eq(digest{i}_r,one{i})
  branch match{i} capacity{i}(input{i},hash{i}) {alternative}
block capacity{i}(x{i}:readbuf,y{i}:mutbuf)
  room{i}:usize = buffer.len(y{i})
'''
        text += const(f'total{i}', len(image))
        text += f'''  fits{i}:bool = compare.ge(room{i},total{i})
  branch fits{i} emit{i}(x{i},y{i}) reject()
block emit{i}(s{i}:readbuf,t{i}:mutbuf)
'''
        pos = 0
        while pos < len(header):
            n = 8 if pos+8 <= len(header) else 1
            store = 'buffer.store.u64.le' if n == 8 else 'buffer.store'
            key = f'{i}_0_{pos}'
            text += const('offset'+key, pos)
            text += const('word'+key, int.from_bytes(header[pos:pos+n], 'little'), 'u64' if n == 8 else 'u8')
            text += f'  _ = {store}(t{i},offset{key},word{key})\n'
            pos += n
        first = sum(parts[:3])
        segments = [(0, first), (first+542, parts[3])]
        for j, (start, size) in enumerate(segments[:1+i], 1):
            key = f'{i}_{j}'
            text += const('dest'+key, pos)+const('at'+key, start)+const('n'+key, size)
            text += f'  _ = buffer.copy_range(t{i},s{i},dest{key},at{key},n{key})\n'
            pos += size
        text += const(f'result{i}', pos, 'u32')+f'  ret(result{i})\n'
    return (text+'end\n'+sha_helpers).encode()


def sources(root):
    from hepta.hia_agent_assembly import render_assembly
    return {'lower.hepta': render_assembly(lower_document()).encode(), 'pack.hepta': pack_source(root)}


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('Expected absolute checkout path')
    root = Path(sys.argv[1]).resolve(strict=True)
    sys.path[:0] = [str(root), str(HERE)]
    for name, data in sources(root).items():
        if (HERE/name).read_bytes() != data:
            raise ValueError('source differs '+name)
