"""Author a separate native primitive v1-v9 JSON-to-ELF representation path.

The complete original-version HIA checker runs before this image. Versions
v1-v5 have additive subsets of v6's operations; only their assembly grammar
label is promoted here. The unchanged compiler rechecks the resulting body.
All default selfhost sources and their manifests retain their original bytes.
"""
from __future__ import annotations

import ast
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_core_json_frontend as base
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions


FRONTEND = r'''
def render_primitive_core(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(w) < 128 or length(o) < 128 or get(w, 40) != 1:
        return 4294967293
    put(o, 48, get(w, 48))
    put(o, 56, get(w, 56))
    result = widen(decode_json(s, w, o))
    if result >= 4294967292:
        return result
    put(w, 48, 0)
    put(w, 56, 0)
    fields = K_schema | K_module | K_functions
    exports = field(w, 0, K_exports)
    if exports != 18446744073709551615:
        fields = fields | K_exports
        if kind(w, exports) != 5 or count(w, exports) == 0 or count(w, exports) > 128:
            return 4294967291
    if shape(w, 0, fields) == 0:
        return 4294967291
    schema = field(w, 0, K_schema)
    version = 0
    VERSION_CASES
    if version == 0:
        return 4294967291
    functions = field(w, 0, K_functions)
    if kind(w, functions) != 5 or count(w, functions) == 0 or count(w, functions) > 128:
        return 4294967291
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
    if exports != 18446744073709551615:
        tokens(o, w, exports, 0)
    else:
        if inferred_exports(o, w, functions) == 0:
            return 4294967291
    emit(o, w, L_close_lf)
    fn = child(w, functions)
    while fn != 18446744073709551615:
        render_function(s, o, w, fn)
        fn = next_node(w, fn)
    if get(w, 48) != 0:
        return get(w, 48)
    return get(w, 56)

def inferred_exports(o:mutbuf, w:mutbuf, functions:u64) -> u64:
    previous = 18446744073709551615
    size = 0
    while size <= 128:
        candidate = 18446744073709551615
        fn = child(w, functions)
        while fn != 18446744073709551615:
            name = field(w, fn, K_name)
            if scalar_signature(w, fn) == 1:
                after = 1
                if previous != 18446744073709551615:
                    after = choose(name != previous and name_less(w, previous, name) == 1, 1, 0)
                if after == 1:
                    if candidate == 18446744073709551615:
                        candidate = name
                    elif name_less(w, name, candidate) == 1:
                        candidate = name
            fn = next_node(w, fn)
        if candidate == 18446744073709551615:
            return size
        if size == 128:
            return 0
        if size != 0:
            emit(o, w, L_comma)
        token(o, w, candidate, 0)
        previous = candidate
        size = size + 1
    return 0

def scalar_signature(w:mutbuf, fn:u64) -> u64:
    params = field(w, fn, K_params)
    returns = field(w, fn, K_returns)
    if kind(w, params) != 5 or kind(w, returns) != 5:
        return 0
    param = child(w, params)
    while param != 18446744073709551615:
        if scalar_type(w, field(w, param, K_type)) == 0:
            return 0
        param = next_node(w, param)
    value = child(w, returns)
    while value != 18446744073709551615:
        if scalar_type(w, value) == 0:
            return 0
        value = next_node(w, value)
    return 1

def scalar_type(w:mutbuf, node:u64) -> u64:
    SCALAR_CASES
    return 0

def name_less(w:mutbuf, a:u64, b:u64) -> u64:
    left = get(w, 64 + a * 56 + 24)
    right = get(w, 64 + b * 56 + 24)
    left_size = count(w, a)
    right_size = count(w, b)
    i = 0
    while i < left_size and i < right_size:
        x = byte(w, left + i)
        y = byte(w, right + i)
        if x < y:
            return 1
        if x > y:
            return 0
        i = i + 1
    return choose(left_size < right_size, 1, 0)
'''


def source_program():
    versions = []
    for version in range(1, 10):
        packed = ', '.join(map(str, base.packed('hepta.hia.program.v' + str(version))))
        versions += [f'if text_is(w, schema, {packed}) == 1:', f'    version = {version}']
    scalars = []
    for name in ('bool', 'u8', 'u16', 'u32', 'u64', 'usize', 'i8', 'i16', 'i32', 'i64', 'isize', 'unit'):
        packed = ', '.join(map(str, base.packed(name)))
        scalars += [f'if text_is(w, node, {packed}) == 1:', '    return 1']
    text = FRONTEND.replace('VERSION_CASES', '\n    '.join(versions))
    text = text.replace('SCALAR_CASES', '\n    '.join(scalars))
    constants = {'K_' + name: 1 << i for i, name in enumerate(base.KEYS)}
    literals = {'L_' + name: base.packed(value) for name, value in base.LITERALS.items()}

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

    additions = Expand().visit(ast.parse(text)).body
    original = ast.parse(base.source_program()).body
    if original[0].name != 'render_core':
        raise ValueError('original representation frontend entry changed')
    program = ast.Module(body=additions + original[1:], type_ignores=[])
    return ast.unparse(ast.fix_missing_locations(program))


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
        'module': 'core_primitive_json_frontend', 'functions': functions})


def main():
    path = Path(__file__).resolve().parents[1] / 'examples/hia_bootstrap/core_primitive_json_frontend.hepta'
    path.write_text(render_assembly(document()))
    print(path.name, path.stat().st_size)


if __name__ == '__main__':
    main()
