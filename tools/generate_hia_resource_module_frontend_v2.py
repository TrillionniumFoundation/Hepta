"""Author the HIA JSON/assembly frontend for the explicit resource module kernel.

The retained decoder and Core renderer own representation. HIARSC02/version2
carries internal bool/u64/readbuf/mutbuf parameters, u64/u32 results and declared effects.
Public bool arguments remain outside the distinct object/linker contract.
This image does not admit semantics or establish pointer/storage authority;
the separate shared-kernel object producer reparses every real function.
The old scalar and borrowed frontend profiles remain unchanged.
"""
from __future__ import annotations
import ast
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_scalar_helper_module_frontend as legacy
from tools import generate_hia_core_json_frontend as frontend
from tools.generate_hia_selfhost import (
    Builder, MAX_INSTRUCTIONS, compact_authoring_cfg, total_scalar_functions,
)

SOURCE_PATH = Path(__file__).resolve().parents[1] / 'examples/hia_bootstrap/resource_module_frontend_v2.hepta'
INPUT_SCHEMA = 'hepta.hia.rsrc-json.v2'
KEYS = legacy.KEYS
LITERALS = dict(legacy.LITERALS, input_schema=INPUT_SCHEMA, readbuf='readbuf', mutbuf='mutbuf')
if len(INPUT_SCHEMA.encode('utf-8')) > 24:
    raise ValueError('resource JSON schema exceeds the unchanged packed literal limit')
MAGIC = int.from_bytes(b'HIARSC02', 'little')

def _replace_once(source, before, after):
    if source.count(before) != 1:
        raise ValueError('original packet frontend changed at a resource-profile boundary')
    return source.replace(before, after, 1)

PATCHES = (
    (r"""if mp_type(w, child(w, returns)) == 0:""", r"""if mp_type(w, child(w, returns)) != 1 and mp_type(w, child(w, returns)) != 3:"""),
    (r"""def mp_type(w:mutbuf, node:u64) -> u64:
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
""", r"""def mp_type(w:mutbuf, node:u64) -> u64:
    if text_is(w, node, L_u64) == 1:
        return 1
    if text_is(w, node, L_u32) == 1:
        return 3
    if text_is(w, node, L_bool) == 1:
        return 5
    if text_is(w, node, L_readbuf) == 1:
        return 6
    if text_is(w, node, L_mutbuf) == 1:
        return 7
    return 0
"""),
    (r"""            if mp_type(w, param) == 0:
""", r"""            typ = mp_type(w, param)
            if typ != 1 and typ != 5 and typ != 6 and typ != 7:
"""),
)

def _extended_packet():
    result = legacy.PACKET
    for before, after in PATCHES:
        result = _replace_once(result, before, after)
    return result

PACKET = _extended_packet()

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
    nodes = [*own.body, *legacy._renderer_nodes(), *ast.parse('\n'.join(key)).body]
    if (nodes[0].name != 'pack_module'
            or len({node.name for node in nodes}) != len(nodes)):
        raise ValueError('duplicate or incorrect HIA resource module frontend entry')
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
        'schema': 'hepta.hia.program.v8', 'module': 'resource_module_frontend_v2',
        'functions': functions,
    })
    blocks = [block for fn in result['functions'] for block in fn['blocks']]
    if (len(result['functions']) > 128 or len(blocks) > 1536
            or any(len(fn['blocks']) > 256 for fn in result['functions'])
            or any(len(block['params']) > 16 for block in blocks)
            or any(len({param['name'] for block in fn['blocks']
                        for param in [*block['params'], *(v for op in block['ops'] for v in op['out'])]})
                   > 2048 for fn in result['functions'])
            or sum(len(block['ops']) for block in blocks) > MAX_INSTRUCTIONS):
        raise ValueError('module frontend exceeds unchanged HIA compiler capacities')
    return result


def main():
    import sys
    if sys.argv[1:] not in ([], ['--check']):
        raise SystemExit('usage: python -I -B tools/generate_hia_resource_module_frontend_v2.py [--check]')
    raw = render_assembly(document()).encode()
    if sys.argv[1:]:
        if not SOURCE_PATH.is_file() or SOURCE_PATH.read_bytes() != raw:
            raise SystemExit('generated HIA resource module frontend source is stale')
    else:
        SOURCE_PATH.write_bytes(raw)
    print(SOURCE_PATH)


if __name__ == '__main__':
    main()
