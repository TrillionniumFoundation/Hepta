"""Author the explicit HIA module-JSON -> HIAMODC2 representation frontend.

The image owns type/effect encoding, name extents, all 22-word import records,
export records and the actual Core assembly bytes. It reuses the existing HIA
JSON decoder and Core renderer. It grants no semantic admission: the unchanged
helper object producer reparses real bodies and declared imports, and the HIA
linker checks the resulting complete signature-coded symbols.
"""
from __future__ import annotations

import ast
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_core_json_frontend as frontend
from tools.hia_selfhost_limits import MODULE_MAX_INSTRUCTIONS
from tools.generate_hia_selfhost import (
    Builder, compact_authoring_cfg, total_scalar_functions,
)

SOURCE_PATH = (Path(__file__).resolve().parents[1] /
               'examples/hia_bootstrap/scalar_helper_module_frontend.hepta')
INPUT_SCHEMA = 'hepta.hia.module-json.v1'
KEYS = frontend.KEYS + ('imports', 'core', 'alias', 'symbol', 'local')
LITERALS = {
    'input_schema': INPUT_SCHEMA,
    'u64': 'u64', 'usize': 'usize', 'u32': 'u32', 'u8': 'u8',
    'bool': 'bool', 'u16': 'u16', 'read': 'read', 'write': 'write', 'trap': 'trap',
}
MAGIC = int.from_bytes(b'HIAMODC2', 'little')

PACKET = r'''
def pack_module(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(w) < 128 or length(o) < 128:
        return 4294967293
    output_profile = get(w, 40)
    if output_profile > 1:
        return 4294967291
    put(o, 48, get(w, 48))
    put(o, 56, get(w, 56))
    result = widen(decode_json(s, w, o))
    if result >= 4294967292:
        return result
    put(w, 48, 0)
    put(w, 56, 0)
    if shape(w, 0, K_schema | K_imports | K_exports | K_core) == 0:
        return 4294967291
    if text_is(w, field(w, 0, K_schema), L_input_schema) != 1:
        return 4294967291
    core = field(w, 0, K_core)
    imports = field(w, 0, K_imports)
    exports = field(w, 0, K_exports)
    module = field(w, core, K_module)
    if mp_metadata(w, core, module, imports, exports) != 1:
        return 4294967291
    prefix = mp_prefix_size(w, module, imports, exports)
    if prefix >= 1048576 or prefix > length(o):
        return 4294967290
    mp_prefix(o, w, module, imports, exports)
    if get(w, 56) != prefix:
        return 4294967293
    result = render_module_core(s, o, w, core, output_profile)
    if result >= 4294967290:
        return result
    if result <= prefix or result > 1048576:
        return 4294967293
    put(o, 40, result - prefix)
    return result

def mp_metadata(w:mutbuf, core:u64, module:u64, imports:u64, exports:u64) -> u64:
    if mp_name(w, module) != 1 or kind(w, imports) != 5 or kind(w, exports) != 5:
        return 0
    if count(w, imports) > 127 or count(w, exports) > 128:
        return 0
    functions = field(w, core, K_functions)
    if kind(w, functions) != 5 or count(w, functions) == 0:
        return 0
    if count(w, functions) + count(w, imports) > 128:
        return 0
    item = child(w, imports)
    while item != 18446744073709551615:
        if shape(w, item, K_alias | K_module | K_symbol | K_params | K_returns | K_effects) != 1:
            return 0
        if mp_name(w, field(w, item, K_alias)) != 1:
            return 0
        if mp_name(w, field(w, item, K_module)) != 1:
            return 0
        if mp_name(w, field(w, item, K_symbol)) != 1:
            return 0
        params = field(w, item, K_params)
        returns = field(w, item, K_returns)
        if kind(w, params) != 5 or count(w, params) > 16:
            return 0
        if kind(w, returns) != 5 or count(w, returns) != 1:
            return 0
        if mp_type(w, child(w, returns)) == 0:
            return 0
        param = child(w, params)
        while param != 18446744073709551615:
            if mp_type(w, param) == 0:
                return 0
            param = next_node(w, param)
        if mp_effects(w, field(w, item, K_effects)) == 16:
            return 0
        item = next_node(w, item)
    item = child(w, exports)
    while item != 18446744073709551615:
        if shape(w, item, K_local | K_symbol) != 1:
            return 0
        if mp_name(w, field(w, item, K_local)) != 1 or mp_name(w, field(w, item, K_symbol)) != 1:
            return 0
        item = next_node(w, item)
    return 1

def mp_type(w:mutbuf, node:u64) -> u64:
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

def mp_effects(w:mutbuf, array:u64) -> u64:
    if kind(w, array) != 5 or count(w, array) > 3:
        return 16
    result = 0
    item = child(w, array)
    bit = 0
    while item != 18446744073709551615:
        bit = 0
        if text_is(w, item, L_read) == 1:
            bit = 2
        if text_is(w, item, L_write) == 1:
            bit = 4
        if text_is(w, item, L_trap) == 1:
            bit = 8
        if bit == 0 or (result & bit) != 0:
            return 16
        result = result | bit
        item = next_node(w, item)
    return result

def mp_name(w:mutbuf, node:u64) -> u64:
    if kind(w, node) != 4:
        return 0
    size = count(w, node)
    if size == 0 or size > 128:
        return 0
    start = get(w, 64 + node * 56 + 24)
    i = 0
    while i < size:
        ch = byte(w, start + i)
        valid = (ch >= 65 and ch <= 90) or (ch >= 97 and ch <= 122) or ch == 95
        if i > 0:
            valid = valid or (ch >= 48 and ch <= 57)
        if valid == False:
            return 0
        i = i + 1
    return 1

def mp_prefix_size(w:mutbuf, module:u64, imports:u64, exports:u64) -> u64:
    size = 64 + count(w, module)
    item = child(w, imports)
    while item != 18446744073709551615:
        size = size + 176
        size = size + count(w, field(w, item, K_alias))
        size = size + count(w, field(w, item, K_module))
        size = size + count(w, field(w, item, K_symbol))
        item = next_node(w, item)
    item = child(w, exports)
    while item != 18446744073709551615:
        size = size + 16
        size = size + count(w, field(w, item, K_local))
        size = size + count(w, field(w, item, K_symbol))
        item = next_node(w, item)
    return size

def mp_copy(o:mutbuf, w:mutbuf, at:u64, node:u64) -> u64:
    start = get(w, 64 + node * 56 + 24)
    size = count(w, node)
    i = 0
    while i < size:
        store(o, at + i, byte(w, start + i))
        i = i + 1
    return at + size

def mp_prefix(o:mutbuf, w:mutbuf, module:u64, imports:u64, exports:u64) -> u64:
    put(o, 0, MAGIC)
    put(o, 8, 2)
    put(o, 16, count(w, module))
    put(o, 24, count(w, imports))
    put(o, 32, count(w, exports))
    put(o, 40, 0)
    put(o, 48, 0)
    put(o, 56, 0)
    at = mp_copy(o, w, 64, module)
    item = child(w, imports)
    while item != 18446744073709551615:
        params = field(w, item, K_params)
        put(o, at, count(w, field(w, item, K_alias)))
        put(o, at + 8, count(w, field(w, item, K_module)))
        put(o, at + 16, count(w, field(w, item, K_symbol)))
        put(o, at + 24, count(w, params))
        put(o, at + 32, mp_type(w, child(w, field(w, item, K_returns))))
        index = 0
        param = child(w, params)
        value = 0
        while index < 16:
            value = 0
            if param != 18446744073709551615:
                value = mp_type(w, param)
                param = next_node(w, param)
            put(o, at + 40 + index * 8, value)
            index = index + 1
        put(o, at + 168, mp_effects(w, field(w, item, K_effects)))
        at = at + 176
        at = mp_copy(o, w, at, field(w, item, K_alias))
        at = mp_copy(o, w, at, field(w, item, K_module))
        at = mp_copy(o, w, at, field(w, item, K_symbol))
        item = next_node(w, item)
    item = child(w, exports)
    while item != 18446744073709551615:
        put(o, at, count(w, field(w, item, K_local)))
        put(o, at + 8, count(w, field(w, item, K_symbol)))
        at = at + 16
        at = mp_copy(o, w, at, field(w, item, K_local))
        at = mp_copy(o, w, at, field(w, item, K_symbol))
        item = next_node(w, item)
    put(w, 56, at)
    return 0
'''


def _renderer_nodes():
    """Retain the actual renderer/decoder bodies, relocating only the Core root."""
    original = ast.parse(frontend.source_program()).body
    if (not all(isinstance(node, ast.FunctionDef) for node in original)
            or len({node.name for node in original}) != len(original)
            or original[0].name != 'render_core'
            or [arg.arg for arg in original[0].args.args] != ['s', 'o', 'w']):
        raise ValueError('original HIA Core frontend entry changed')
    root = original[0]
    cuts = [i for i, node in enumerate(root.body)
            if isinstance(node, ast.Assign) and len(node.targets) == 1
            and isinstance(node.targets[0], ast.Name) and node.targets[0].id == 'fields']
    if len(cuts) != 1:
        raise ValueError('original Core frontend root boundary changed')
    # The new entry performs the same decoder call once, then renders the
    # chosen Core subtree. The original representation/ABI refusal stays here.
    root.body = root.body[cuts[0]:]
    root.name = 'render_module_core'
    root.returns = ast.Name(id='u64', ctx=ast.Load())
    root.args.args += [ast.arg(arg='root', annotation=ast.Name(id='u64', ctx=ast.Load())),
                       ast.arg(arg='output_profile', annotation=ast.Name(id='u64', ctx=ast.Load()))]

    class RelocateRoot(ast.NodeTransformer):
        changes = 0

        def visit_Call(self, node):
            node = self.generic_visit(node)
            if (isinstance(node.func, ast.Name) and node.func.id in ('field', 'shape')
                    and len(node.args) == 3 and isinstance(node.args[1], ast.Constant)
                    and node.args[1].value == 0):
                node.args[1] = ast.Name(id='root', ctx=ast.Load())
                self.changes += 1
            return node

    relocate = RelocateRoot()
    root = relocate.visit(root)
    if relocate.changes != 5:
        raise ValueError('original Core frontend field/root references changed')
    if sum(node.name == 'key_id' for node in original) != 1:
        raise ValueError('original frontend key classifier changed')
    return [root, *(node for node in original[1:] if node.name != 'key_id')]


def source_program():
    constants = {'K_' + name: 1 << i for i, name in enumerate(KEYS)}
    constants['MAGIC'] = MAGIC
    literals = {'L_' + name: frontend.packed(value) for name, value in LITERALS.items()}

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
            if node.id in constants:
                return ast.Constant(constants[node.id])
            return node

    own = Expand().visit(ast.parse(PACKET))
    key = ['def key_id(w:mutbuf, node:u64) -> u64:',
           '    start = get(w, 64 + node * 56 + 40)',
           '    size = get(w, 64 + node * 56 + 48)']
    for i, name in enumerate(KEYS):
        args = ', '.join(map(str, frontend.packed(name)))
        key += ['    if same(w, start, size, ' + args + ') == 1:',
                '        return ' + str(1 << i)]
    key += ['    return 0']
    nodes = [*own.body, *_renderer_nodes(), *ast.parse('\n'.join(key)).body]
    if (nodes[0].name != 'pack_module'
            or len({node.name for node in nodes}) != len(nodes)):
        raise ValueError('duplicate or incorrect HIA module frontend entry')
    return ast.unparse(ast.fix_missing_locations(ast.Module(body=nodes, type_ignores=[]))) + '\n'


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
        functions.append({
            'name': names[node.name], 'params': [builder.param(value) for value in builder.params],
            'returns': [builder.returns], 'effects': ['read', 'write', 'trap'],
            'entry': 'b0', 'blocks': builder.blocks,
        })
    result = compact_authoring_cfg({
        'schema': 'hepta.hia.program.v8', 'module': 'scalar_helper_module_frontend',
        'functions': functions,
    })
    blocks = [block for fn in result['functions'] for block in fn['blocks']]
    if (len(result['functions']) > 128 or len(blocks) > 1536
            or any(len(fn['blocks']) > 256 for fn in result['functions'])
            or any(len(block['params']) > 16 for block in blocks)
            or any(len({param['name'] for block in fn['blocks']
                        for param in [*block['params'], *(v for op in block['ops'] for v in op['out'])]})
                   > 2048 for fn in result['functions'])
            or sum(len(block['ops']) for block in blocks) > MODULE_MAX_INSTRUCTIONS):
        raise ValueError('module frontend exceeds unchanged HIA compiler capacities')
    return result


def main():
    import sys
    if sys.argv[1:] not in ([], ['--check']):
        raise SystemExit('usage: python -m tools.generate_hia_scalar_helper_module_frontend [--check]')
    raw = render_assembly(document()).encode()
    if sys.argv[1:]:
        if not SOURCE_PATH.is_file() or SOURCE_PATH.read_bytes() != raw:
            raise SystemExit('generated HIA module frontend source is stale')
    else:
        SOURCE_PATH.write_bytes(raw)
    print(SOURCE_PATH)


if __name__ == '__main__':
    main()
