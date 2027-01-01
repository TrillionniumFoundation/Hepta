"""Author an explicit owned-byte canonical scalar wrapper batch.

The existing numeric machine encoder is composed as HIA calls. No Python
Code instruction callback or generic object primitive is part of this batch.
The original generic Emitter and its default selection remain unchanged.
"""
from __future__ import annotations
import ast
from pathlib import Path

from hepta import hia_owned_scalar_wrappers as contract
from hepta.hia_program_native import IMPORTS, _LOADER_HOOKS
from tools.generate_hia_core_json_frontend import FRONTEND, source_program as frontend_source
from tools.generate_hia_agent_data_json import source_program as data_decoder_source
from tools.generate_hia_json_decode import source_program as integer_decoder_source
from tools.generate_hia_machine_encoding import source_program as encoder_source
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions

WRAPPER = r'''
def scalar_wrappers(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(o) < RESULT_BYTES or length(w) < 128:
        return ABI
    base = rget(o, 4)
    budget = rget(o, 5)
    if base > MAX_CODE_BYTES or budget != MAX_CODE_BYTES - base:
        return ABI
    initialize(o, length(s))
    if length(s) > MAX_BYTES:
        return finish(o, JSON_LIMIT, NONE)
    bound = ((length(s) + 1) >> 1) + 1
    if bound > MAX_NODES:
        bound = MAX_NODES
    arena = 64 + bound * 56 + length(s)
    if arena < 128 + (MAX_DEPTH + 1) * 32:
        arena = 128 + (MAX_DEPTH + 1) * 32
    keys = (length(s) >> 2) + 1
    if keys > MAX_NODES:
        keys = MAX_NODES
    slots = 2
    while slots < keys * 2:
        slots = slots * 2
    decoder = slots * 8
    if decoder < 128 + (MAX_DEPTH + 1) * 48:
        decoder = 128 + (MAX_DEPTH + 1) * 48
    names_at = TEXT_START + 3 * length(s) + 4096
    payload = names_at + length(s) + MAX_FUNCTIONS * 32
    if payload < decoder:
        payload = decoder
    if length(o) < payload + RESULT_BYTES or length(w) < arena:
        return ABI
    put(o, 48, MAX_NODES)
    put(o, 56, MAX_DEPTH)
    decoded = widen(decode_json(s, w, o))
    if decoded == ABI:
        return ABI
    if decoded >= JSON_DUPLICATE:
        return finish(o, decoded, NONE)
    rset(o, 6, TEXT_START)
    rset(o, 10, names_at)
    rset(o, 11, names_at)
    rset(o, 16, decoded)
    rset(o, 17, get(w, 8))
    functions = field(w, 0, K_functions)
    if kind(w, 0) != 6 or kind(w, functions) != 5:
        return finish(o, SHAPE, NONE)
    if count(w, functions) > MAX_FUNCTIONS:
        return finish(o, JSON_LIMIT, NONE)
    rset(o, 9, count(w, functions))
    exports = field(w, 0, K_exports)
    if exports != NONE and kind(w, exports) != 5:
        return finish(o, SHAPE, NONE)
    fn = child(w, functions)
    fi = 0
    put(w, 0, TEXT_START)
    while fn != NONE:
        rset(o, 18, fi)
        if kind(w, fn) != 6:
            return finish(o, SHAPE, fi)
        name = field(w, fn, K_name)
        if kind(w, name) != 4:
            return finish(o, SHAPE, fi)
        begin_row(o, w, fi, name)
        decision = 1
        if exports != NONE:
            decision = exported(w, exports, name)
        if decision == 1:
            decision = signature(w, fn)
        if decision == 2:
            return finish(o, SHAPE, fi)
        if decision == 0:
            end_row(o, w, fi, 0, 0)
        else:
            if reserved(w, name) == 1 or private_prefix(w, name) == 1:
                end_row(o, w, fi, 2, 1)
                return finish(o, REFUSAL, fi)
            params = field(w, fn, K_params)
            frame = ((count(w, params) + 1) * 8 + 15) & 18446744073709551600
            rowset(o, fi, 10, frame)
            if frame > MAX_FRAME_BYTES:
                end_row(o, w, fi, 2, 2)
                return finish(o, REFUSAL, fi)
            internal_name(o, fi)
            code_status = wrapper_bytes(o, w, fn, fi, frame)
            if code_status == 1:
                end_row(o, w, fi, 2, 3)
                return finish(o, REFUSAL, fi)
            if code_status != 0:
                end_row(o, w, fi, 2, 0)
                return finish(o, CAPACITY, fi)
            end_row(o, w, fi, 1, 0)
        fn = next_node(w, fn)
        fi = fi + 1
    return finish(o, COMPLETE, NONE)

def exported(w:mutbuf, exports:u64, name:u64) -> u64:
    item = child(w, exports)
    while item != NONE:
        if kind(w, item) != 4:
            return 2
        if equal_text(w, item, name) == 1:
            return 1
        item = next_node(w, item)
    return 0

def signature(w:mutbuf, fn:u64) -> u64:
    params = field(w, fn, K_params)
    if kind(w, params) != 5:
        return 2
    param = child(w, params)
    while param != NONE:
        typ = field(w, param, K_type)
        if kind(w, typ) != 4:
            return 2
        code = scalar_type(w, typ)
        if code == 0 or code == 2:
            return 0
        param = next_node(w, param)
    returns = field(w, fn, K_returns)
    if kind(w, returns) != 5:
        return 2
    if count(w, returns) > 1:
        return 0
    result = child(w, returns)
    if result != NONE:
        if kind(w, result) != 4:
            return 2
        if scalar_type(w, result) == 0:
            return 0
    return 1

def wrapper_bytes(o:mutbuf, w:mutbuf, fn:u64, fi:u64, frame:u64) -> u64:
    status = instruction(o, w, fi, 28, 5, 0, 0, 0, 0, 0)
    if status != 0:
        return status
    status = instruction(o, w, fi, 2, 5, 4, 0, 0, 0, 0)
    if status != 0:
        return status
    remaining = frame
    while remaining != 0:
        amount = remaining
        if amount > 4096:
            amount = 4096
        status = instruction(o, w, fi, 16, 4, 0, amount, 3, 0, 0)
        if status != 0:
            return status
        status = instruction(o, w, fi, 4, 11, 4, 0, 0, 0, 0)
        if status != 0:
            return status
        remaining = remaining - amount
    param = child(w, field(w, fn, K_params))
    index = 0
    while param != NONE:
        if index < 6:
            status = instruction(o, w, fi, 2, 0, argument_register(index), 0, 0, 0, 0)
        else:
            status = instruction(o, w, fi, 4, 0, 5, 16 + 8 * (index - 6), 0, 0, 0)
        if status != 0:
            return status
        status = normalize(o, w, fi, scalar_type(w, field(w, param, K_type)))
        if status != 0:
            return status
        status = instruction(o, w, fi, 5, 0, 5, 0 - frame + index * 8, 0, 0, 0)
        if status != 0:
            return status
        param = next_node(w, param)
        index = index + 1
    status = instruction(o, w, fi, 6, 7, 5, 0 - frame, 0, 0, 0)
    if status != 0:
        return status
    status = instruction(o, w, fi, 6, 6, 5, 18446744073709551608, 0, 0, 0)
    if status != 0:
        return status
    status = instruction(o, w, fi, 35, 0, 0, 0, 0, 0, 0)
    if status != 0:
        return status
    rowset(o, fi, 5, rget(o, 4) + get(w, 0) - TEXT_START)
    status = instruction(o, w, fi, 36, 0, 0, 0, 0, 0, 0)
    if status != 0:
        return status
    result = child(w, field(w, fn, K_returns))
    if result != NONE:
        typ = scalar_type(w, result)
        if typ != 2:
            status = instruction(o, w, fi, 4, 0, 5, 18446744073709551608, 0, 0, 0)
            if status != 0:
                return status
            status = normalize(o, w, fi, typ)
            if status != 0:
                return status
    status = instruction(o, w, fi, 31, 0, 0, 0, 0, 0, 0)
    if status != 0:
        return status
    return instruction(o, w, fi, 30, 0, 0, 0, 0, 0, 0)

def normalize(o:mutbuf, w:mutbuf, fi:u64, code:u64) -> u64:
    if code == 1:
        return instruction(o, w, fi, 16, 0, 0, 1, 2, 0, 0)
    bits = code & 127
    if bits >= 64:
        return 0
    status = instruction(o, w, fi, 17, 0, 0, 64 - bits, 0, 0, 0)
    if status != 0:
        return status
    direction = 1
    if code >= 128:
        direction = 2
    return instruction(o, w, fi, 17, 0, 0, 64 - bits, direction, 0, 0)

def argument_register(index:u64) -> u64:
    if index == 0:
        return 7
    if index == 1:
        return 6
    if index == 2:
        return 2
    if index == 3:
        return 1
    return index + 4

def instruction(o:mutbuf, w:mutbuf, fi:u64, command:u64, r:u64, m:u64, value:u64, auxiliary:u64, mode:u64, offset:u64) -> u64:
    before = get(w, 0)
    rowset(o, fi, 12, rowget(o, fi, 12) + 1)
    if before + 80 > rget(o, 10):
        return 2
    if command <= 15:
        enc_encode_data(o, w, command, r, m, value, auxiliary, mode, offset)
    elif command <= 27:
        enc_encode_arithmetic(o, w, command, r, m, value, auxiliary, mode, offset)
    else:
        enc_encode_control(o, w, command, r, value, auxiliary)
    after = get(w, 0)
    if after - TEXT_START > rget(o, 5):
        put(w, 0, before)
        return 1
    return 0

def begin_row(o:mutbuf, w:mutbuf, fi:u64, name:u64) -> u64:
    i = 0
    while i < 16:
        rowset(o, fi, i, 0)
        i = i + 1
    rowset(o, fi, 0, fi)
    rowset(o, fi, 3, get(w, 0) - TEXT_START)
    rowset(o, fi, 4, get(w, 0) - TEXT_START)
    rowset(o, fi, 5, NONE)
    rowset(o, fi, 8, NONE)
    start = rget(o, 11)
    rowset(o, fi, 6, start)
    rowset(o, fi, 7, count(w, name))
    source = get(w, 64 + name * 56 + 24)
    i = 0
    while i < count(w, name):
        store(o, start + i, byte(w, source + i))
        i = i + 1
    rset(o, 11, start + i)
    return 0

def internal_name(o:mutbuf, fi:u64) -> u64:
    begin = rget(o, 11)
    rowset(o, fi, 8, begin)
    name_literal(o)
    power = 1
    while power * 10 <= fi:
        power = power * 10
    value = fi
    while power != 0:
        digit = 0
        while value >= power:
            value = value - power
            digit = digit + 1
        name_byte(o, 48 + digit)
        if power == 1000:
            power = 100
        elif power == 100:
            power = 10
        elif power == 10:
            power = 1
        else:
            power = 0
    rowset(o, fi, 9, rget(o, 11) - begin)
    return 0

def name_byte(o:mutbuf, value:u64) -> u64:
    at = rget(o, 11)
    store(o, at, value)
    rset(o, 11, at + 1)
    return 0

def end_row(o:mutbuf, w:mutbuf, fi:u64, state:u64, error:u64) -> u64:
    end = get(w, 0) - TEXT_START
    rowset(o, fi, 1, state)
    rowset(o, fi, 2, error)
    rowset(o, fi, 4, end)
    rowset(o, fi, 11, end - rowget(o, fi, 3))
    rset(o, 7, end)
    rset(o, 8, fi + 1)
    return 0

def equal_text(w:mutbuf, left:u64, right:u64) -> u64:
    n = count(w, left)
    if n != count(w, right):
        return 0
    a = get(w, 64 + left * 56 + 24)
    b = get(w, 64 + right * 56 + 24)
    i = 0
    while i < n:
        if byte(w, a + i) != byte(w, b + i):
            return 0
        i = i + 1
    return 1

def literal(w:mutbuf, node:u64, n:u64, a:u64, b:u64, c:u64, d:u64) -> u64:
    if kind(w, node) != 4 or count(w, node) != n:
        return 0
    start = get(w, 64 + node * 56 + 24)
    i = 0
    while i < n:
        value = a
        shift = i * 8
        if i >= 8:
            value = b
            shift = (i - 8) * 8
        if i >= 16:
            value = c
            shift = (i - 16) * 8
        if i >= 24:
            value = d
            shift = (i - 24) * 8
        if byte(w, start + i) != ((value >> shift) & 255):
            return 0
        i = i + 1
    return 1

def private_prefix(w:mutbuf, node:u64) -> u64:
    if count(w, node) < 6:
        return 0
    start = get(w, 64 + node * 56 + 24)
    return choose(byte(w, start) == 95 and byte(w, start + 1) == 95 and byte(w, start + 2) == 104 and byte(w, start + 3) == 105 and byte(w, start + 4) == 97 and byte(w, start + 5) == 95, 1, 0)

def initialize(o:mutbuf, size:u64) -> u64:
    i = 0
    while i < 32:
        if i != 4 and i != 5 and i != 13 and i != 14:
            rset(o, i, 0)
        i = i + 1
    rset(o, 0, RESULT_MAGIC)
    rset(o, 1, 1)
    rset(o, 3, size)
    rset(o, 12, 1)
    rset(o, 15, NONE)
    return 0

def finish(o:mutbuf, status:u64, fi:u64) -> u32:
    rset(o, 2, status)
    rset(o, 15, fi)
    return status

def rowset(o:mutbuf, fi:u64, word:u64, value:u64) -> u64:
    return put(o, fi * ROW_BYTES + word * 8, value)

def rowget(o:mutbuf, fi:u64, word:u64) -> u64:
    return get(o, fi * ROW_BYTES + word * 8)

def rset(o:mutbuf, word:u64, value:u64) -> u64:
    return put(o, length(o) - RESULT_BYTES + word * 8, value)

def rget(o:mutbuf, word:u64) -> u64:
    return get(o, length(o) - RESULT_BYTES + word * 8)
'''


def _packed4(value):
    raw = value.encode('utf-8')
    if len(raw) > 32:
        raise ValueError('reviewed wrapper literal exceeds its fixed bound')
    return [len(raw), *(int.from_bytes(raw[i:i + 8], 'little') for i in (0, 8, 16, 24))]


def _vocabulary():
    types = {'bool': 1, 'unit': 2, 'isize': 192, 'usize': 64,
             **{p + str(n): n | (128 if p == 'i' else 0)
                for p in ('i', 'u') for n in (8, 16, 32, 64)}}
    out = ['def scalar_type(w:mutbuf, node:u64) -> u64:']
    for name, code in sorted(types.items()):
        out += ['    if literal(w, node, ' + ', '.join(map(str, _packed4(name))) + ') == 1:',
                '        return ' + str(code)]
    out += ['    return 0', '', 'def reserved(w:mutbuf, node:u64) -> u64:']
    for name in sorted(IMPORTS | _LOADER_HOOKS):
        out += ['    if literal(w, node, ' + ', '.join(map(str, _packed4(name))) + ') == 1:',
                '        return 1']
    out += ['    return 0', '', 'def name_literal(o:mutbuf) -> u64:']
    out += ['    name_byte(o, ' + str(value) + ')' for value in b'__hia_native_fn_']
    return '\n'.join([*out, '    return 0']) + '\n'


def _encoding_helpers():
    source = ast.parse(encoder_source())
    wanted = ('encode_data', 'encode_arithmetic', 'encode_control',
              'rr', 'memory', 'emit', 'little', 'put', 'get')
    nodes = {node.name: node for node in source.body}
    if any(name not in nodes for name in wanted):
        raise ValueError('existing HIA encoder helper inventory changed')
    class Rename(ast.NodeTransformer):
        def visit_Name(self, node):
            if node.id in wanted:
                return ast.copy_location(ast.Name(id='enc_' + node.id, ctx=node.ctx), node)
            return node
        def visit_FunctionDef(self, node):
            node = self.generic_visit(node)
            node.name = 'enc_' + node.name
            return node
    tree = ast.Module(body=[nodes[name] for name in wanted], type_ignores=[])
    return ast.unparse(ast.fix_missing_locations(Rename().visit(tree))) + '\n'


def source_program():
    retained = {node.name: node for node in ast.parse(FRONTEND).body}
    helpers = '\n'.join(ast.unparse(retained[name])
                        for name in ('kind', 'count', 'child', 'field', 'same'))
    constants = {name: getattr(contract, name) for name in
                 ('RESULT_BYTES', 'ROW_BYTES', 'NONE', 'MAX_BYTES', 'MAX_NODES',
                  'MAX_DEPTH', 'MAX_FUNCTIONS', 'MAX_CODE_BYTES', 'MAX_FRAME_BYTES',
                  'TEXT_START', 'ABI', 'JSON_LIMIT', 'JSON_DUPLICATE', 'SHAPE',
                  'CAPACITY', 'COMPLETE', 'REFUSAL')}
    constants['RESULT_MAGIC'] = contract.MAGIC
    class Constants(ast.NodeTransformer):
        def visit_Name(self, node):
            if node.id in constants:
                return ast.copy_location(ast.Constant(constants[node.id]), node)
            return node
    authored = ast.unparse(ast.fix_missing_locations(Constants().visit(ast.parse(WRAPPER))))
    complete = ast.parse(frontend_source(
        frontend_text=authored + '\n' + helpers + '\n' + _vocabulary() + '\n' + _encoding_helpers(),
        literal_values={}))
    integer = {node.name: node for node in ast.parse(integer_decoder_source()).body}
    data = {node.name: node for node in ast.parse(data_decoder_source()).body}
    if set(integer) != set(data):
        raise ValueError('JSON decoder function inventory changed')
    changed = {name for name in integer if ast.dump(integer[name]) != ast.dump(data[name])}
    if changed != {'atom', 'decode_json'}:
        raise ValueError('full-number decoder changed outside its reviewed functions')
    for name in sorted(changed):
        indexes = [i for i, node in enumerate(complete.body) if node.name == name]
        if len(indexes) != 1 or ast.dump(complete.body[indexes[0]]) != ast.dump(integer[name]):
            raise ValueError('decoder replacement is not uniquely bound')
        complete.body[indexes[0]] = data[name]
    functions = {node.name: node for node in complete.body}
    if len(functions) != len(complete.body):
        raise ValueError('composed author function names collide')
    pending, reached = ['scalar_wrappers'], set()
    while pending:
        name = pending.pop()
        if name in reached:
            continue
        reached.add(name)
        pending.extend(call.func.id for call in ast.walk(functions[name])
                       if isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
                       and call.func.id in functions)
    complete.body = [node for node in complete.body if node.name in reached]
    return ast.unparse(ast.fix_missing_locations(complete)) + '\n'


def document():
    nodes = ast.parse(source_program()).body
    names = {node.name: 'f' + str(index) for index, node in enumerate(nodes)}
    signatures = {node.name: ([arg.annotation.id for arg in node.args.args], node.returns.id)
                  for node in nodes}
    total = total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = Builder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({'name': names[node.name],
                          'params': [builder.param(arg) for arg in builder.params],
                          'returns': [builder.returns], 'effects': ['read', 'write', 'trap'],
                          'entry': 'b0', 'blocks': builder.blocks})
    return compact_authoring_cfg({'schema': 'hepta.hia.program.v8',
                                  'module': 'owned_scalar_wrappers_v1', 'functions': functions})


if __name__ == '__main__':
    import argparse
    from hepta.hia_agent_assembly import render_assembly
    output = Path(__file__).resolve().parents[1] / 'examples/hia_bootstrap/owned_scalar_wrappers.hepta'
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    raw = render_assembly(document()).encode()
    if args.check:
        if output.read_bytes() != raw:
            raise SystemExit('owned scalar wrapper HIA differs')
    else:
        output.write_bytes(raw)
    print(output.name, len(raw))
