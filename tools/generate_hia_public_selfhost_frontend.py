"""Author the independent public selfhost representation and receipt owner.

The original-version whole Core checker remains a separate preceding role.
This image owns canonical input/wire bytes, public export inference/order,
the scalar boundary, and exact nominal continuation.  No submitted program
is decoded or its exports inferred by the public Python transport.
"""
from __future__ import annotations

import ast
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_core_json_frontend as base
from tools import generate_hia_primitive_selfhost_frontend as primitive
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions

CAPACITY = 1 << 20
WIRE_LIMIT = 8 << 20
FRAME_OFFSET = 2 << 20
FRAME_BYTES = 96
CANONICAL_OFFSET = FRAME_OFFSET + FRAME_BYTES
WIRE_OFFSET = CANONICAL_OFFSET + WIRE_LIMIT
SELECTION_OFFSET = 22 << 20
FRAME_MAGIC = int.from_bytes(b'HIAPUBD1', 'little')
PROFILE_REFUSAL = 0xffffffe0


FRONTEND = r'''
def render_public_core(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(w) < 128 or length(o) < SELECTION_OFFSET + 1024:
        return 4294967293
    mode = get(w, 40)
    put(o, 48, get(w, 48))
    put(o, 56, get(w, 56))
    if mode == 0 and explicit_source(s):
        if length(s) > WIRE_LIMIT:
            return input_refusal(o, w, 4294967294)
        at = 0
        while at < length(s):
            store(o, CANONICAL_OFFSET + at, byte(s, at))
            at = at + 1
        frame(o, 1, 5, length(s), 0, 0, 0, 0, 0, 0)
        return 1
    result = widen(decode_json(s, w, o))
    if result >= 4294967292:
        if mode == 0:
            if result == 4294967295 or result == 4294967292 or result == 4294967294:
                return input_refusal(o, w, result)
            return 0
        return result
    schema = field(w, 0, K_schema)
    if mode == 0:
        nominal = 0
        COMPOSITE_CASES
        if nominal != 0:
            output_begin(w, CANONICAL_OFFSET, CANONICAL_OFFSET + WIRE_LIMIT)
            render_fragment(s, o, w, 0)
            if get(w, 48) != 0:
                return 0
            frame(o, 1, nominal, get(w, 56) - CANONICAL_OFFSET, 0, 0, 0, 0, 0, 0)
            return 1
        if text_is(w, schema, L_hepta_hia_program_v2) == 1:
            if named_field(w, 0, L_types) != 18446744073709551615:
                output_begin(w, CANONICAL_OFFSET, CANONICAL_OFFSET + WIRE_LIMIT)
                emit(o, w, L_legacy_1)
                emit(o, w, L_legacy_2)
                emit(o, w, L_legacy_3)
                emit(o, w, L_legacy_4)
                emit(o, w, L_legacy_5)
                emit(o, w, L_legacy_6)
                frame(o, 2, 0, 0, 0, 0, 0, 4, 0, get(w, 56) - CANONICAL_OFFSET)
                return 1
        return 0
    if mode != 1:
        return 4294967293
    fields = K_schema | K_module | K_functions
    exports = field(w, 0, K_exports)
    if exports != 18446744073709551615:
        fields = fields | K_exports
    if shape(w, 0, fields) == 0:
        return 4294967291
    version = 0
    VERSION_CASES
    if version == 0:
        return 4294967291
    # C's explicit full-width borrowed operator is output profile 3.  The
    # public object profile must not reinterpret either reserved executable
    # label as ordinary scalar output, nor replace that separate C owner.
    module = field(w, 0, K_module)
    if text_is(w, module, L_selfhost_exec) == 1 or text_is(w, module, L_selfhost_flat_u64) == 1:
        return 4294967291
    functions = field(w, 0, K_functions)
    if kind(w, functions) != 5 or count(w, functions) == 0:
        return 4294967291
    previous = 18446744073709551615
    export_count = 0
    selecting = True
    while selecting:
        selected = next_export(w, functions, exports, previous)
        if selected == 18446744073709551615:
            selecting = False
        else:
            if export_count == 128:
                return public_refusal(o, w, 0, 18446744073709551615)
            fn = named_function(w, functions, selected)
            if fn == 18446744073709551615 or public_signature(w, fn) == 0:
                return public_refusal(o, w, 1, selected)
            put(o, SELECTION_OFFSET + export_count * 8, selected)
            export_count = export_count + 1
            previous = selected
    if export_count == 0:
        return public_refusal(o, w, 0, 18446744073709551615)
    output_begin(w, CANONICAL_OFFSET, CANONICAL_OFFSET + WIRE_LIMIT)
    render_fragment(s, o, w, 0)
    if get(w, 48) != 0:
        return 4294967290
    canonical_size = get(w, 56) - CANONICAL_OFFSET
    output_begin(w, WIRE_OFFSET, WIRE_OFFSET + WIRE_LIMIT)
    emit(o, w, L_wire_exports)
    exports_start = get(w, 56) - WIRE_OFFSET
    append_byte(o, w, 91)
    at = 0
    while at < export_count:
        if at != 0:
            append_byte(o, w, 44)
        name = get(o, SELECTION_OFFSET + at * 8)
        append_string(o, w, get(w, 64 + name * 56 + 24), count(w, name))
        at = at + 1
    append_byte(o, w, 93)
    exports_size = get(w, 56) - WIRE_OFFSET - exports_start
    emit(o, w, L_wire_functions)
    render_fragment(s, o, w, functions)
    emit(o, w, L_wire_module)
    render_fragment(s, o, w, field(w, 0, K_module))
    emit(o, w, L_wire_schema)
    render_fragment(s, o, w, schema)
    append_byte(o, w, 125)
    if get(w, 48) != 0:
        return 4294967290
    wire_size = get(w, 56) - WIRE_OFFSET
    frame(o, 0, version, canonical_size, wire_size, exports_start, exports_size, 0, 0, 0)
    output_begin(w, 0, CAPACITY)
    emit(o, w, L_header)
    if version == 9:
        emit(o, w, L_hepta_hia_program_v9)
    elif version == 8:
        emit(o, w, L_hepta_hia_program_v8)
    elif version == 7:
        emit(o, w, L_hepta_hia_program_v7)
    else:
        emit(o, w, L_hepta_hia_program_v6)
    emit(o, w, L_space)
    token(o, w, field(w, 0, K_module), 0)
    emit(o, w, L_lf)
    emit(o, w, L_exports_open)
    at = 0
    while at < export_count:
        if at != 0:
            emit(o, w, L_comma)
        token(o, w, get(o, SELECTION_OFFSET + at * 8), 0)
        at = at + 1
    emit(o, w, L_close_lf)
    fn = child(w, functions)
    while fn != 18446744073709551615:
        render_function(s, o, w, fn)
        fn = next_node(w, fn)
    if get(w, 48) != 0:
        return get(w, 48)
    return get(w, 56)

def output_begin(w:mutbuf, start:u64, limit:u64) -> u64:
    put(w, 40, limit)
    put(w, 48, 0)
    put(w, 56, start)
    return 0

def frame(o:mutbuf, action:u64, profile:u64, canonical:u64, wire:u64, export_start:u64, export_size:u64, error_kind:u64, error_code:u64, message:u64) -> u64:
    put(o, FRAME_OFFSET, FRAME_MAGIC)
    put(o, FRAME_OFFSET + 8, 1)
    put(o, FRAME_OFFSET + 16, action)
    put(o, FRAME_OFFSET + 24, profile)
    put(o, FRAME_OFFSET + 32, canonical)
    put(o, FRAME_OFFSET + 40, wire)
    put(o, FRAME_OFFSET + 48, 0)
    put(o, FRAME_OFFSET + 56, export_start)
    put(o, FRAME_OFFSET + 64, export_size)
    put(o, FRAME_OFFSET + 72, error_kind)
    put(o, FRAME_OFFSET + 80, error_code)
    put(o, FRAME_OFFSET + 88, message)
    return 0

def next_export(w:mutbuf, functions:u64, exports:u64, previous:u64) -> u64:
    candidate = 18446744073709551615
    item = child(w, choose(exports == 18446744073709551615, functions, exports))
    while item != 18446744073709551615:
        name = item
        include = 1
        if exports == 18446744073709551615:
            name = field(w, item, K_name)
            include = scalar_signature(w, item)
        if include == 1:
            after = 1
            if previous != 18446744073709551615:
                after = name_less(w, previous, name)
            if after == 1:
                if candidate == 18446744073709551615:
                    candidate = name
                elif name_less(w, name, candidate) == 1:
                    candidate = name
        item = next_node(w, item)
    return candidate

def named_function(w:mutbuf, functions:u64, name:u64) -> u64:
    fn = child(w, functions)
    while fn != 18446744073709551615:
        candidate = field(w, fn, K_name)
        if name_less(w, name, candidate) == 0 and name_less(w, candidate, name) == 0:
            return fn
        fn = next_node(w, fn)
    return 18446744073709551615

def named_field(w:mutbuf, root:u64, n:u64, a:u64, b:u64, c:u64) -> u64:
    item = child(w, root)
    while item != 18446744073709551615:
        if same(w, get(w, 64 + item * 56 + 40), get(w, 64 + item * 56 + 48), n, a, b, c) == 1:
            return item
        item = next_node(w, item)
    return 18446744073709551615

def public_signature(w:mutbuf, fn:u64) -> u64:
    params = field(w, fn, K_params)
    returns = field(w, fn, K_returns)
    if count(w, params) > 16 or count(w, returns) > 1:
        return 0
    param = child(w, params)
    while param != 18446744073709551615:
        typ = field(w, param, K_type)
        if scalar_type(w, typ) == 0 or text_is(w, typ, L_unit) == 1:
            return 0
        param = next_node(w, param)
    value = child(w, returns)
    while value != 18446744073709551615:
        if scalar_type(w, value) == 0:
            return 0
        value = next_node(w, value)
    return 1

def public_refusal(o:mutbuf, w:mutbuf, reason:u64, name:u64) -> u32:
    output_begin(w, CANONICAL_OFFSET, CANONICAL_OFFSET + WIRE_LIMIT)
    if reason == 0:
        emit(o, w, L_export_count_1)
        emit(o, w, L_export_count_2)
    else:
        emit(o, w, L_export_abi_1)
        emit(o, w, L_export_abi_2)
        emit(o, w, L_export_abi_3)
        token(o, w, name, 0)
    frame(o, 2, 0, 0, 0, 0, 0, 2, 0, get(w, 56) - CANONICAL_OFFSET)
    return PROFILE_REFUSAL

def explicit_source(s:readbuf) -> bool:
    at = 0
    skipping = True
    while at < length(s) and skipping:
        ch = byte(s, at)
        if ch == 32 or ch == 9 or ch == 10 or ch == 13:
            at = at + 1
        else:
            skipping = False
    if length(s) - at < 8:
        return False
    return byte(s, at) == 104 and byte(s, at + 1) == 105 and byte(s, at + 2) == 97 and byte(s, at + 3) == 45 and byte(s, at + 4) == 97 and byte(s, at + 5) == 115 and byte(s, at + 6) == 109 and byte(s, at + 7) == 46

def input_refusal(o:mutbuf, w:mutbuf, status:u64) -> u32:
    output_begin(w, CANONICAL_OFFSET, CANONICAL_OFFSET + WIRE_LIMIT)
    if status == 4294967294:
        emit(o, w, L_input_limit_1)
        emit(o, w, L_input_limit_2)
        emit(o, w, L_input_limit_3)
    else:
        emit(o, w, L_input_format)
    frame(o, 2, 0, 0, 0, 0, 0, 5, status, get(w, 56) - CANONICAL_OFFSET)
    return 1
'''


def source_program():
    additions = {
        'types': 'types', 'unit': 'unit', 'hepta_hia_program_v2': 'hepta.hia.program.v2',
        'selfhost_flat_u64': 'selfhost_flat_u64',
        'input_format': 'invalid/deep UTF-8 JSON',
        'wire_exports': '{"exports":', 'wire_functions': ',"functions":',
        'wire_module': ',"module":', 'wire_schema': ',"schema":',
    }
    for prefix, text in {
        'legacy': 'historical nominal v2 requires import_legacy_composite_v2; '
                  'the primitive v2 namespace cannot infer a producer profile',
        'export_count': 'selfhost requires one to 128 scalar entrypoints',
        'export_abi': 'export is outside the selfhost scalar ABI: ',
        'input_limit': 'program exceeds structural budget before JSON allocation',
    }.items():
        for i in range(0, len(text), 24):
            additions[prefix + '_' + str(i // 24 + 1)] = text[i:i + 24]
    # Keep all literal calls explicit; an absent final fragment is an author error.
    for key in ('legacy_6', 'export_abi_3'):
        additions.setdefault(key, '')
    versions, composites = [], []
    for version in range(1, 10):
        packed = ', '.join(map(str, base.packed('hepta.hia.program.v' + str(version))))
        versions += [f'if text_is(w, schema, {packed}) == 1:', f'    version = {version}']
    for version in range(1, 5):
        packed = ', '.join(map(str, base.packed('hepta.hia.composite.v' + str(version))))
        composites += [f'if text_is(w, schema, {packed}) == 1:', f'    nominal = {version}']
    text = FRONTEND.replace('VERSION_CASES', '\n    '.join(versions))
    text = text.replace('COMPOSITE_CASES', '\n        '.join(composites))
    constants = {name: globals()[name] for name in (
        'CAPACITY', 'WIRE_LIMIT', 'FRAME_OFFSET', 'FRAME_BYTES', 'CANONICAL_OFFSET',
        'WIRE_OFFSET', 'SELECTION_OFFSET', 'FRAME_MAGIC', 'PROFILE_REFUSAL')}
    constants.update({'K_' + name: 1 << i for i, name in enumerate(base.KEYS)})
    literals = {'L_' + name: base.packed(value) for name, value in {**base.LITERALS, **additions}.items()}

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

        def visit_Name(self, node):
            return ast.Constant(constants[node.id]) if node.id in constants else node

    authored = Expand().visit(ast.parse(text)).body
    original = ast.parse(primitive.source_program()).body
    helpers = [node for node in original if node.name not in ('render_primitive_core', 'inferred_exports')]
    append = next(node for node in helpers if node.name == 'append_byte')
    append.body = ast.parse('''
index = get(w, 56)
if index >= get(w, 40) or index >= length(o):
    put(w, 48, 4294967290)
else:
    store(o, index, value)
    put(w, 56, index + 1)
return 0
''').body
    return ast.unparse(ast.fix_missing_locations(ast.Module(body=authored + helpers, type_ignores=[])))


def document():
    nodes = ast.parse(source_program()).body
    names = {node.name: 'f' + str(i) for i, node in enumerate(nodes)}
    signatures = {node.name: ([arg.annotation.id for arg in node.args.args], node.returns.id) for node in nodes}
    total = total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = Builder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({'name': names[node.name], 'params': [builder.param(v) for v in builder.params],
            'returns': [builder.returns], 'effects': ['read', 'write', 'trap'],
            'entry': 'b0', 'blocks': builder.blocks})
    return compact_authoring_cfg({'schema': 'hepta.hia.program.v8',
        'module': 'core_public_json_frontend', 'functions': functions})


def main():
    path = Path(__file__).resolve().parents[1] / 'examples/hia_bootstrap/core_public_json_frontend.hepta'
    path.write_text(render_assembly(document()))
    print(path.name, path.stat().st_size)


if __name__ == '__main__':
    main()
