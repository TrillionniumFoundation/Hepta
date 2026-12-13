"""Author complete native scalar-helper v2 workspace framing.

Keep the current graph/type/name/body owner and the original scalar projector's
zero-argument public entry. Select only its explicit helper-v2 module version,
complete declaration word and finite pure predicate operation profile.
"""
from __future__ import annotations
import argparse
import ast
import copy
from pathlib import Path
from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_scalar_workspace_projector as scalar
from tools import generate_hia_core_json_frontend as frontend
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions

ROOT = Path(__file__).resolve().parents[1]
SOURCE = 'examples/hia_bootstrap/scalar_helper_workspace_projector.hepta'
MODULE_MAGIC = int.from_bytes(b'HIAMODC2', 'little')


def replace_once(raw, before, after):
    if raw.count(before) != 1:
        raise ValueError('complete scalar-helper projector boundary differs: ' + before[:80])
    return raw.replace(before, after, 1)


EFFECTS = '''
def helper_effects(w:mutbuf, node:u64) -> u64:
    if kind(w, node) != 5 or count(w, node) > 3:
        return NONE
    mask = 0
    item = child(w, node)
    while item != NONE:
        bit = 0
        if text_is(w, item, L_read) == 1:
            bit = 2
        if text_is(w, item, L_write) == 1:
            bit = 4
        if text_is(w, item, L_trap) == 1:
            bit = 8
        if bit == 0 or (mask & bit) != 0:
            return NONE
        mask = mask | bit
        item = next_node(w, item)
    return mask
'''


def source_program():
    raw = scalar.PROJECT
    raw = replace_once(raw, 'kind(w, effects) != 5 or count(w, effects) != 0',
                       'helper_effects(w, effects) == NONE')
    raw = replace_once(raw, 'append_word(o, w, MODULE_MAGIC)\n    append_word(o, w, 1)',
                       'append_word(o, w, MODULE_MAGIC)\n    append_word(o, w, 2)')
    raw = replace_once(raw, '''    append_span(o, w, get(w, row + 8), get(w, row + 16))
    append_fact(o, w, module_row)
    append_fact(o, w, function_row + 8)''', '''    append_word(o, w, helper_effects(w, field(w, fn, K_effects)))
    append_span(o, w, get(w, row + 8), get(w, row + 16))
    append_fact(o, w, module_row)
    append_fact(o, w, function_row + 8)''')
    raw = replace_once(raw, 'or text_is(w, node, L_call) == 1, 1, 0)',
                       'or text_is(w, node, L_call) == 1 or text_is(w, node, L_eq) == 1 '
                       'or text_is(w, node, L_le) == 1 or text_is(w, node, L_ge) == 1 '
                       'or text_is(w, node, L_bool_and) == 1 or text_is(w, node, L_bool_or) == 1 '
                       'or text_is(w, node, L_select) == 1, 1, 0)')
    project = ast.parse(raw + EFFECTS)
    literals = {'L_' + name: frontend.packed(value) for name, value in frontend.LITERALS.items()}
    literals.update({'L_' + name: frontend.packed(value) for name, value in {
        'v8': 'hepta.hia.program.v8', 'u64': 'u64', 'usize': 'usize', 'u32': 'u32',
        'u8': 'u8', 'bool': 'bool', 'u16': 'u16', 'const': 'const', 'add': 'int.add.wrap',
        'sub': 'int.sub.wrap', 'mul': 'int.mul.wrap', 'and': 'bit.and', 'or': 'bit.or',
        'xor': 'bit.xor', 'call': 'call', 'eq': 'compare.eq', 'le': 'compare.le', 'ge': 'compare.ge',
        'bool_and': 'bool.and', 'bool_or': 'bool.or', 'select': 'select',
        'read': 'read', 'write': 'write', 'trap': 'trap',
    }.items()})
    constants = {'K_' + name: 1 << i for i, name in enumerate(scalar.KEYS)}
    constants.update({name: getattr(scalar, name) for name in (
        'MAGIC', 'CONFIG', 'FLAGS', 'TARGETS', 'STATE_BYTES', 'NONE')})
    constants['MODULE_MAGIC'] = MODULE_MAGIC
    class Expand(ast.NodeTransformer):
        def visit_Call(self, node):
            node = self.generic_visit(node)
            node.args = [value for arg in node.args for value in (
                [ast.Constant(value) for value in literals[arg.id]]
                if isinstance(arg, ast.Name) and arg.id in literals else [arg])]
            return node
        def visit_Name(self, node):
            return ast.Constant(constants[node.id]) if node.id in constants else node
    expanded = Expand().visit(project).body
    names = {node.name for node in expanded}
    original = ast.parse(scalar.source_program()).body
    body = expanded + [node for node in original if node.name not in names]
    if len(body) > 128 or len({node.name for node in body}) != len(body):
        raise ValueError('helper projector exceeds original function capacity')
    return ast.unparse(ast.fix_missing_locations(ast.Module(body=body, type_ignores=[]))) + '\n'


def document():
    nodes = ast.parse(source_program()).body
    names = {fn.name: 'f' + str(i) for i, fn in enumerate(nodes)}
    signatures = {fn.name: ([a.annotation.id for a in fn.args.args], fn.returns.id) for fn in nodes}
    total = total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = Builder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({'name': names[node.name], 'params': [builder.param(v) for v in builder.params],
                          'returns': [builder.returns], 'effects': ['read', 'write', 'trap'],
                          'entry': 'b0', 'blocks': builder.blocks})
    result = compact_authoring_cfg({'schema': 'hepta.hia.program.v8',
                                   'module': 'scalar_helper_workspace_projector', 'functions': functions})
    blocks = [b for fn in result['functions'] for b in fn['blocks']]
    if (len(functions) > 128 or len(blocks) > 1536 or sum(len(b['ops']) for b in blocks) > 8192
            or any(len(fn['blocks']) > 256 for fn in result['functions'])
            or any(len(b['params']) > 16 for b in blocks)
            or any(len({v['name'] for b in fn['blocks'] for v in (
                *b['params'], *(v for op in b['ops'] for v in op['out']))}) > 2048
                   for fn in result['functions'])):
        raise ValueError('helper projector exceeds original compiler capacities')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    raw = render_assembly(document()).encode()
    if args.check:
        if (ROOT / SOURCE).read_bytes() != raw:
            raise SystemExit('current scalar-helper projector differs')
    else:
        (ROOT / SOURCE).write_bytes(raw)
    print(SOURCE, len(raw), flush=True)
