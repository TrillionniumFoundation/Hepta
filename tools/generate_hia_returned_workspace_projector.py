"""Separate v5 entry-export projection after complete composite.v4 admission.

The selector is the binary output of the same-input typed materializer. This
stage is private transport, not an admission authority: final primitive Core
admission remains mandatory and checks the exact projected bytes.
"""
from __future__ import annotations
import argparse
import ast
from pathlib import Path

from tools.generate_hia_core_json_frontend import source_program as frontend_source, packed
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions

KEYS = ('schema', 'module', 'functions', 'exports', 'name')
STATE_BYTES = 128 << 20
SELECTOR_BASE = 126 << 20
SELECTOR_LIMIT = 32 + 128 * 16 + 128 * 96
MAX_BYTES = 8 << 20
PROJECT_ERROR = 0xfffffc00

PROJECT = r'''
def project_exports(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) > 8388608 or length(o) < 16781312 or length(w) < 134217728:
        return 4294967294
    if get(w, 134217720) < 32 or get(w, 134217720) > 14368:
        return PROJECT_ERROR
    put(o, 48, 1048576)
    put(o, 56, 128)
    decoded = widen(decode_json(s, w, o))
    if decoded >= 4294967292:
        return decoded
    if decoded >= SELECTOR_BASE:
        return 4294967294
    if shape(w, 0, K_schema | K_module | K_functions | K_exports) == 0:
        return PROJECT_ERROR
    if is_schema(w, field(w, 0, K_schema)) == 0 or is_module(w, field(w, 0, K_module)) == 0:
        return PROJECT_ERROR
    functions = field(w, 0, K_functions)
    exports = field(w, 0, K_exports)
    if kind(w, functions) != 5 or count(w, functions) == 0 or count(w, functions) > 128:
        return PROJECT_ERROR
    if kind(w, exports) != 5 or count(w, exports) > 128:
        return PROJECT_ERROR
    if validate_selector(w, functions, exports) == 0:
        return PROJECT_ERROR
    put(w, 48, 0)
    put(w, 56, 0)
    emit(o, w, L_exports)
    i = 0
    while i < get(w, SELECTOR_BASE + 8):
        if i != 0:
            append_byte(o, w, 44)
        start = selector_name(w, i)
        extent = get(w, SELECTOR_BASE + 40 + i * 16)
        append_string(o, w, start, extent)
        i = i + 1
    emit(o, w, L_functions)
    render_fragment(s, o, w, functions)
    emit(o, w, L_close)
    if get(w, 48) != 0:
        return get(w, 48)
    return get(w, 56)

def validate_selector(w:mutbuf, functions:u64, exports:u64) -> u64:
    if get(w, SELECTOR_BASE) != EXPORT_MAGIC or get(w, SELECTOR_BASE + 24) != 0:
        return 0
    size = get(w, 134217720)
    count = get(w, SELECTOR_BASE + 8)
    names = get(w, SELECTOR_BASE + 16)
    if count > 128 or names > 12288 or size != 32 + count * 16 + names:
        return 0
    cursor = 0
    i = 0
    while i < count:
        offset = get(w, SELECTOR_BASE + 32 + i * 16)
        extent = get(w, SELECTOR_BASE + 40 + i * 16)
        if offset != cursor or extent == 0 or extent > 96 or extent > names - cursor:
            return 0
        start = selector_name(w, i)
        if string_matches(w, child(w, functions), 1, start, extent) != 1:
            return 0
        # A selected name must already be one of the nominal owner's scalar
        # exports. The projector can restrict that set, never invent a role.
        if string_matches(w, child(w, exports), 0, start, extent) != 1:
            return 0
        j = 0
        while j < i:
            if bytes_equal(w, start, extent, selector_name(w, j), get(w, SELECTOR_BASE + 40 + j * 16)) != 0:
                return 0
            j = j + 1
        cursor = cursor + extent
        i = i + 1
    return choose(cursor == names, 1, 0)

def string_matches(w:mutbuf, item:u64, function:u64, start:u64, extent:u64) -> u64:
    matches = 0
    while item != NONE:
        value = item
        if function != 0:
            if kind(w, item) != 6:
                return NONE
            value = field(w, item, K_name)
        if kind(w, value) != 4:
            return NONE
        if bytes_equal(w, start, extent, get(w, 64 + value * 56 + 24), count(w, value)) != 0:
            matches = matches + 1
        item = next_node(w, item)
    return matches

def selector_name(w:mutbuf, index:u64) -> u64:
    return SELECTOR_BASE + 32 + get(w, SELECTOR_BASE + 8) * 16 + get(w, SELECTOR_BASE + 32 + index * 16)

def bytes_equal(w:mutbuf, a:u64, na:u64, b:u64, nb:u64) -> u64:
    if na != nb:
        return 0
    i = 0
    while i < na:
        if byte(w, a + i) != byte(w, b + i):
            return 0
        i = i + 1
    return 1

def append_byte(o:mutbuf, w:mutbuf, value:u64) -> u64:
    at = get(w, 56)
    if at >= 8388608 or at >= length(o):
        put(w, 48, 4294967294)
    else:
        store(o, at, value)
        put(w, 56, at + 1)
    return 0
'''


def source_program():
    from tools.generate_hia_typed_workspace_json import _literal_function
    original = ast.parse(frontend_source()).body
    start = next(i for i, node in enumerate(original) if node.name == 'decode_json')
    keep = {'kind', 'count', 'child', 'field', 'shape', 'same', 'emit',
            'render_fragment', 'append_string', 'hex_digit', 'key_less', 'sort_object', 'next_node'}
    helpers = [node for node in original[:start] if node.name in keep] + original[start:]
    key = ['def key_id(w:mutbuf, node:u64) -> u64:',
           '    start = get(w, 64 + node * 56 + 40)',
           '    size = get(w, 64 + node * 56 + 48)']
    for i, name in enumerate(KEYS):
        key += ['    if same(w, start, size, ' + ', '.join(map(str, packed(name))) + ') != 0:',
                '        return ' + str(1 << i)]
    key += ['    return 0']
    constants = {'NONE': (1 << 64) - 1, 'SELECTOR_BASE': SELECTOR_BASE,
                 'EXPORT_MAGIC': int.from_bytes(b'HIAJXP01', 'little'), 'PROJECT_ERROR': PROJECT_ERROR}
    literals = {'L_exports': '{"exports":[', 'L_functions': '],"functions":',
                'L_close': ',"module":"typed_workspace","schema":"hepta.hia.program.v8"}'}

    class Expand(ast.NodeTransformer):
        def visit_Name(self, node):
            if node.id.startswith('K_') and node.id[2:] in KEYS:
                return ast.Constant(1 << KEYS.index(node.id[2:]))
            if node.id in constants:
                return ast.Constant(constants[node.id])
            return node

        def visit_Expr(self, node):
            if isinstance(node.value, ast.Call) and isinstance(node.value.func, ast.Name) and node.value.func.id == 'emit':
                label = node.value.args[-1]
                if isinstance(label, ast.Name) and label.id in literals:
                    value = literals[label.id]
                    return [ast.Expr(ast.Call(ast.Name('emit', ast.Load()),
                            [ast.Name('o', ast.Load()), ast.Name('w', ast.Load()),
                             *[ast.Constant(x) for x in packed(value[i:i + 24])]], []))
                            for i in range(0, len(value), 24)]
            return self.generic_visit(node)

    body = Expand().visit(ast.parse(PROJECT)).body
    body += ast.parse('\n'.join(key)).body
    body += [_literal_function('is_schema', 'hepta.hia.program.v8'),
             _literal_function('is_module', 'typed_workspace')]
    body += helpers
    assert len({node.name for node in body}) == len(body)
    return ast.unparse(ast.fix_missing_locations(ast.Module(body=body, type_ignores=[])))


def document():
    nodes = ast.parse(source_program()).body
    names = {node.name: 'f' + str(i) for i, node in enumerate(nodes)}
    signatures = {node.name: ([a.annotation.id for a in node.args.args], node.returns.id) for node in nodes}
    total = total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        b = Builder(node, names, signatures, total)
        b.statements(node.body)
        functions.append({'name': names[node.name], 'params': [b.param(v) for v in b.params],
                          'returns': [b.returns], 'effects': ['read', 'write', 'trap'],
                          'entry': 'b0', 'blocks': b.blocks})
    return compact_authoring_cfg({'schema': 'hepta.hia.program.v8',
                                 'module': 'returned_workspace_entry_projection', 'functions': functions})


if __name__ == '__main__':
    from hepta.hia_agent_assembly import render_assembly
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    raw = render_assembly(document()).encode()
    with a.output.open('xb') as stream:
        stream.write(raw)
    print(a.output, len(raw))
