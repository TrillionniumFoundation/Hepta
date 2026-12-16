"""Author native graph/type-bound per-module HIAMODC1 framing.

The product runs complete Core admission before this projector. Every graph,
name, type, real body and wire byte below belongs to HIA, with no hosted runtime
decoder, materializer or renderer. The existing module compiler independently
checks each actual body and its full import/export signatures.
"""
from __future__ import annotations
import argparse
import ast
from pathlib import Path
from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_core_workspace_json as workspace
from tools import generate_hia_core_json_frontend as frontend
from tools.generate_hia_core_workspace_json_cli import WORKSPACE_BYTES
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions

SOURCE = 'examples/hia_bootstrap/scalar_workspace_projector.hepta'
MAGIC = int.from_bytes(b'HIATWS01', 'little')
MODULE_MAGIC = int.from_bytes(b'HIAMODC1', 'little')
CONFIG = WORKSPACE_BYTES
FLAGS = CONFIG + 256
TARGETS = CONFIG + 1536
STATE_BYTES = WORKSPACE_BYTES + 4096
OUTPUT_BYTES = 16 << 20
WIRE_LIMIT = 8 << 20
NONE = (1 << 64) - 1
KEYS = tuple(dict.fromkeys((*workspace.KEYS, *frontend.KEYS)))

PROJECT = r'''
def project(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) > 8388608 or length(o) < 8192 or length(w) < STATE_BYTES:
        return 4294967294
    entry_size = get(w, CONFIG)
    if entry_size == 0 or entry_size > 128:
        return 4294967295
    put(o, 48, 1048576)
    put(o, 56, 128)
    decoded_size = widen(decode_json(s, w, o))
    if decoded_size >= 4294967292:
        return decoded_size
    put(w, 48, 0)
    put(w, 56, 0)
    status = check_workspace(w)
    if status != 0:
        return status
    if get(w, 0) > 64:
        return 4294967295
    modules = field(w, 0, K_modules)
    schema = field(w, field(w, child(w, modules), K_core), K_schema)
    if text_is(w, schema, L_v8) != 1:
        return 4294967295
    status = layout(w, decoded_size)
    if status != 0:
        return status
    encode_facts(w)
    status = widen(g_resolve(w))
    if status != get(w, 24):
        return status
    if scalar_workspace(w) == 0:
        return 4294967295
    link_names(w)
    if selected_entry(w, entry_size) == NONE:
        return 4294967295
    append_word(o, w, MAGIC)
    append_word(o, w, g_uint(w, 8))
    append_word(o, w, entry_size)
    append_word(o, w, 0)
    append_span(o, w, CONFIG + 8, entry_size)
    mi = 0
    module = child(w, modules)
    while module != NONE:
        size_at = get(w, 56)
        append_word(o, w, 0)
        start = get(w, 56)
        if module_packet(s, o, w, mi, module) == 0:
            return 4294967295
        size = get(w, 56) - start
        if size == 0 or size > 1048576:
            return 4294967294
        put(o, size_at, size)
        module = next_node(w, module)
        mi = mi + 1
    if get(w, 48) != 0:
        return get(w, 48)
    return get(w, 56)

def scalar_workspace(w:mutbuf) -> u64:
    fi = 0
    while fi < g_uint(w, 16):
        fn = get(w, get(w, 32) + fi * 24)
        params = field(w, fn, K_params)
        returns = field(w, fn, K_returns)
        effects = field(w, fn, K_effects)
        blocks = field(w, fn, K_blocks)
        if kind(w, params) != 5 or count(w, params) > 16 or kind(w, returns) != 5 or count(w, returns) != 1:
            return 0
        if scalar_code(w, child(w, returns)) == 0 or kind(w, effects) != 5 or count(w, effects) != 0:
            return 0
        if field(w, fn, K_return_loans) != NONE or kind(w, blocks) != 5 or count(w, blocks) != 1:
            return 0
        param = child(w, params)
        while param != NONE:
            if scalar_code(w, field(w, param, K_type)) == 0:
                return 0
            param = next_node(w, param)
        block = child(w, blocks)
        if text_is(w, field(w, field(w, block, K_term), K_op), L_ret) != 1:
            return 0
        op = child(w, field(w, block, K_ops))
        while op != NONE:
            out = field(w, op, K_out)
            if kind(w, out) != 5 or count(w, out) != 1 or scalar_code(w, field(w, child(w, out), K_type)) == 0:
                return 0
            if scalar_operation(w, field(w, op, K_op)) == 0:
                return 0
            op = next_node(w, op)
        fi = fi + 1
    return 1

def scalar_code(w:mutbuf, node:u64) -> u64:
    if text_is(w, node, L_u64) == 1:
        return 1
    if text_is(w, node, L_usize) == 1:
        return 2
    if text_is(w, node, L_u32) == 1:
        return 3
    if text_is(w, node, L_u8) == 1:
        return 4
    if text_is(w, node, L_bool) == 1:
        return 5
    if text_is(w, node, L_u16) == 1:
        return 10
    return 0

def scalar_operation(w:mutbuf, node:u64) -> u64:
    return choose(text_is(w, node, L_const) == 1 or text_is(w, node, L_add) == 1 or text_is(w, node, L_sub) == 1 or text_is(w, node, L_mul) == 1 or text_is(w, node, L_and) == 1 or text_is(w, node, L_or) == 1 or text_is(w, node, L_xor) == 1 or text_is(w, node, L_call) == 1, 1, 0)

def selected_entry(w:mutbuf, size:u64) -> u64:
    fi = 0
    while fi < g_uint(w, 16):
        row = get(w, 32) + fi * 24
        if public_target(w, fi) != 0:
            if bytes_equal(w, get(w, row + 8), get(w, row + 16), CONFIG + 8, size) != 0:
                if count(w, field(w, get(w, row), K_params)) != 0:
                    return NONE
                return fi
        fi = fi + 1
    return NONE

def collect_imports(w:mutbuf, mi:u64) -> u64:
    nm = g_uint(w, 8)
    nf = g_uint(w, 16)
    ni = g_uint(w, 24)
    nc = g_uint(w, 32)
    i = 0
    while i < 1024:
        store(w, FLAGS + i, 0)
        i = i + 1
    count = 0
    ci = 0
    while ci < nc:
        call_at = 80 + (nm + nf) * 32 + ni * 56 + ci * 24
        caller = g_uint(w, call_at)
        target = g_get(w, 64 + (nm + ni + ci) * 8)
        if g_uint(w, 80 + nm * 32 + caller * 32) == mi and g_uint(w, 80 + nm * 32 + target * 32) != mi:
            if byte(w, FLAGS + target) == 0:
                if count == 127:
                    return NONE
                store(w, FLAGS + target, 1)
                put(w, TARGETS + count * 8, target)
                count = count + 1
        ci = ci + 1
    return count

def module_packet(s:readbuf, o:mutbuf, w:mutbuf, mi:u64, module:u64) -> u64:
    module_row = 80 + mi * 32
    first = g_uint(w, module_row + 16)
    definitions = g_uint(w, module_row + 24)
    imports = collect_imports(w, mi)
    exports = field(w, module, K_exports)
    if definitions == 0 or imports == NONE or definitions + imports > 128 or count(w, exports) > 128:
        return 0
    start = get(w, 56)
    append_word(o, w, MODULE_MAGIC)
    append_word(o, w, 1)
    append_word(o, w, g_uint(w, module_row + 8))
    append_word(o, w, imports)
    append_word(o, w, count(w, exports))
    append_word(o, w, 0)
    append_word(o, w, 0)
    append_word(o, w, 0)
    append_fact(o, w, module_row)
    i = 0
    while i < imports:
        if append_import(o, w, get(w, TARGETS + i * 8)) == 0:
            return 0
        i = i + 1
    item = child(w, exports)
    while item != NONE:
        target = export_target(w, first, definitions, item)
        if target == NONE:
            return 0
        row = get(w, 32) + target * 24
        append_word(o, w, get(w, row + 16))
        append_word(o, w, count(w, item))
        append_span(o, w, get(w, row + 8), get(w, row + 16))
        append_span(o, w, get(w, 64 + item * 56 + 24), count(w, item))
        item = next_node(w, item)
    assembly = get(w, 56)
    emit(o, w, L_header)
    emit(o, w, L_v8)
    emit(o, w, L_space)
    append_fact(o, w, module_row)
    emit(o, w, L_lf)
    if mi == g_get(w, 48):
        emit(o, w, L_exports_open)
        tokens(o, w, exports, 0)
        emit(o, w, L_close_lf)
    fi = first
    while fi < first + definitions:
        render_function(s, o, w, get(w, get(w, 32) + fi * 24))
        fi = fi + 1
    if get(w, 48) != 0:
        return 0
    put(o, start + 40, get(w, 56) - assembly)
    return 1

def append_import(o:mutbuf, w:mutbuf, target:u64) -> u64:
    function_row = 80 + g_uint(w, 8) * 32 + target * 32
    module_row = 80 + g_uint(w, function_row) * 32
    row = get(w, 32) + target * 24
    fn = get(w, row)
    params = field(w, fn, K_params)
    result = scalar_code(w, child(w, field(w, fn, K_returns)))
    if result == 0 or count(w, params) > 16:
        return 0
    append_word(o, w, get(w, row + 16))
    append_word(o, w, g_uint(w, module_row + 8))
    append_word(o, w, g_uint(w, function_row + 16))
    append_word(o, w, count(w, params))
    append_word(o, w, result)
    item = child(w, params)
    i = 0
    while i < 16:
        code = 0
        if item != NONE:
            code = scalar_code(w, field(w, item, K_type))
            if code == 0:
                return 0
            item = next_node(w, item)
        append_word(o, w, code)
        i = i + 1
    append_span(o, w, get(w, row + 8), get(w, row + 16))
    append_fact(o, w, module_row)
    append_fact(o, w, function_row + 8)
    return 1

def export_target(w:mutbuf, first:u64, definitions:u64, name:u64) -> u64:
    fi = first
    while fi < first + definitions:
        row = 80 + g_uint(w, 8) * 32 + fi * 32 + 8
        start = get(w, 0) + g_strings(w) + g_uint(w, row)
        if bytes_equal(w, start, g_uint(w, row + 8), get(w, 64 + name * 56 + 24), count(w, name)) != 0:
            return fi
        fi = fi + 1
    return NONE

def append_fact(o:mutbuf, w:mutbuf, row:u64) -> u64:
    return append_span(o, w, get(w, 0) + g_strings(w) + g_uint(w, row), g_uint(w, row + 8))

def append_span(o:mutbuf, w:mutbuf, start:u64, size:u64) -> u64:
    i = 0
    while i < size:
        append_byte(o, w, byte(w, start + i))
        i = i + 1
    return 0

def append_word(o:mutbuf, w:mutbuf, value:u64) -> u64:
    i = 0
    while i < 8:
        append_byte(o, w, (value >> (i * 8)) & 255)
        i = i + 1
    return 0
'''


def source_program():
    original = [fn for fn in ast.parse(workspace.source_program()).body
                if fn.name not in {'workspace_json', 'render_workspace', 'key_id'}]
    renderer_names = {'render_function', 'render_block', 'render_instruction', 'edge',
                      'parameters', 'tokens', 'token', 'fail'}
    renderers = [fn for fn in ast.parse(frontend.FRONTEND).body if fn.name in renderer_names]
    literals = {'L_' + name: frontend.packed(value) for name, value in frontend.LITERALS.items()}
    literals.update({'L_' + name: frontend.packed(value) for name, value in {
        'v8': 'hepta.hia.program.v8', 'u64': 'u64', 'usize': 'usize', 'u32': 'u32',
        'u8': 'u8', 'bool': 'bool', 'u16': 'u16', 'const': 'const', 'add': 'int.add.wrap',
        'sub': 'int.sub.wrap', 'mul': 'int.mul.wrap', 'and': 'bit.and', 'or': 'bit.or',
        'xor': 'bit.xor', 'call': 'call',
    }.items()})
    constants = {'K_' + name: 1 << i for i, name in enumerate(KEYS)}
    constants.update(MAGIC=MAGIC, MODULE_MAGIC=MODULE_MAGIC, CONFIG=CONFIG, FLAGS=FLAGS,
                     TARGETS=TARGETS, STATE_BYTES=STATE_BYTES, NONE=NONE)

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

    key = ['def key_id(w:mutbuf, node:u64) -> u64:',
           '    start = get(w, 64 + node * 56 + 40)', '    size = get(w, 64 + node * 56 + 48)']
    for i, name in enumerate(KEYS):
        key += ['    if same(w, start, size, ' + ', '.join(map(str, frontend.packed(name))) + ') != 0:',
                '        return ' + str(1 << i)]
    key += ['    return 0']
    body = Expand().visit(ast.parse(PROJECT)).body
    body += [Expand().visit(fn) for fn in renderers]
    body += original + ast.parse('\n'.join(key)).body
    if len(body) > 128 or len({fn.name for fn in body}) != len(body):
        raise ValueError('projector exceeds unchanged function identity/capacity domain')
    return ast.unparse(ast.fix_missing_locations(ast.Module(body=body, type_ignores=[])))


def document():
    nodes = ast.parse(source_program()).body
    names = {fn.name: 'f' + str(i) for i, fn in enumerate(nodes)}
    signatures = {fn.name: ([arg.annotation.id for arg in fn.args.args], fn.returns.id) for fn in nodes}
    total = total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = Builder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({'name': names[node.name], 'params': [builder.param(v) for v in builder.params],
                          'returns': [builder.returns], 'effects': ['read', 'write', 'trap'],
                          'entry': 'b0', 'blocks': builder.blocks})
    return compact_authoring_cfg({'schema': 'hepta.hia.program.v8', 'module': 'scalar_workspace_projector',
                                 'functions': functions})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    path = Path(__file__).resolve().parents[1] / SOURCE
    raw = render_assembly(document()).encode()
    if args.check:
        if path.read_bytes() != raw:
            raise SystemExit('scalar workspace projector source differs')
    else:
        path.write_bytes(raw)
    print(SOURCE, len(raw))


if __name__ == '__main__':
    main()
