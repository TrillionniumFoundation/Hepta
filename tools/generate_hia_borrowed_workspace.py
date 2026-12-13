"""Author complete native internal-Core and borrowed-module frame owners.

The first owner retains the ordinary graph/name materialization and emits no
scalar exports. The product submits that complete Core to the unchanged native
admission owner. The projector then retains every real module body and emits
the explicit first-mutbuf/u64 signature, effect mask and link-entry framing.
"""
from __future__ import annotations
import argparse
import ast
import copy
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_core_workspace_json as workspace
from tools import generate_hia_core_json_frontend as frontend
from tools import generate_hia_scalar_workspace_projector as scalar
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions

ROOT = Path(__file__).resolve().parents[1]
SOURCES = {
    'internal': 'examples/hia_bootstrap/borrowed_workspace_internal.hepta',
    'projector': 'examples/hia_bootstrap/borrowed_workspace_projector.hepta',
}
MAGIC = int.from_bytes(b'HIABWS01', 'little')
MODULE_MAGIC = int.from_bytes(b'HIABORR1', 'little')
CONFIG, FLAGS, TARGETS, STATE_BYTES = scalar.CONFIG, scalar.FLAGS, scalar.TARGETS, scalar.STATE_BYTES


def ast_text(value):
    return ast.dump(value, include_attributes=False)


def replace_once(raw, before, after):
    if raw.count(before) != 1:
        raise ValueError('borrowed workspace source boundary is not unique: ' + before[:80])
    return raw.replace(before, after, 1)


def internal_source():
    original = ast.parse(workspace.source_program())
    selected = copy.deepcopy(original)
    matches = [node for node in selected.body if node.name == 'render_workspace']
    if len(matches) != 1:
        raise ValueError('complete internal workspace renderer differs')
    function = matches[0]
    target = ast.parse('emit(o, w, ' + ', '.join(map(str, frontend.packed('],"exports":['))) + ')').body[0]
    positions = [i for i, node in enumerate(function.body) if ast_text(node) == ast_text(target)]
    if len(positions) != 1:
        raise ValueError('complete scalar export field differs')
    at = positions[0] + 1
    expected = ast.parse('''xi = 0
emitted = 0
while xi < nx:
    target = g_get(w, 64 + (nm + ni + nc + xi) * 8)
    if target != 18446744073709551615:
        if emitted != 0:
            append_byte(o, w, 44)
        append_string(o, w, get(w, table_base + target * 24 + 8), get(w, table_base + target * 24 + 16))
        emitted = emitted + 1
    xi = xi + 1
''').body
    actual = function.body[at:at + len(expected)]
    if [ast_text(n) for n in actual] != [ast_text(n) for n in expected]:
        raise ValueError('complete scalar export enumeration differs')
    del function.body[at:at + len(expected)]
    restored = copy.deepcopy(selected)
    restored_function = next(n for n in restored.body if n.name == function.name)
    restored_function.body[at:at] = copy.deepcopy(actual)
    if ast_text(restored) != ast_text(original):
        raise ValueError('complete internal workspace inverse differs')
    return ast.unparse(ast.fix_missing_locations(selected))


BORROWED_PROFILE = r'''
def scalar_workspace(w:mutbuf) -> u64:
    fi = 0
    while fi < g_uint(w, 16):
        fn = get(w, get(w, 32) + fi * 24)
        params = field(w, fn, K_params)
        returns = field(w, fn, K_returns)
        effects = field(w, fn, K_effects)
        blocks = field(w, fn, K_blocks)
        if kind(w, params) != 5 or count(w, params) == 0 or count(w, params) > 16 or kind(w, returns) != 5 or count(w, returns) != 1:
            return 0
        if scalar_code(w, child(w, returns)) != 1 or borrowed_effects(w, effects) != 14:
            return 0
        if field(w, fn, K_return_loans) != NONE or kind(w, blocks) != 5 or count(w, blocks) != 1:
            return 0
        param = child(w, params)
        position = 0
        while param != NONE:
            code = scalar_code(w, field(w, param, K_type))
            if (position == 0 and code != 7) or (position != 0 and code != 1):
                return 0
            position = position + 1
            param = next_node(w, param)
        block = child(w, blocks)
        if text_is(w, field(w, field(w, block, K_term), K_op), L_ret) != 1:
            return 0
        op = child(w, field(w, block, K_ops))
        while op != NONE:
            out = field(w, op, K_out)
            if kind(w, out) != 5 or count(w, out) != 1:
                return 0
            code = scalar_code(w, field(w, child(w, out), K_type))
            if code == 0 or code == 7 or scalar_operation(w, field(w, op, K_op)) == 0:
                return 0
            op = next_node(w, op)
        fi = fi + 1
    return 1

def borrowed_effects(w:mutbuf, node:u64) -> u64:
    if kind(w, node) != 5 or count(w, node) != 3:
        return 0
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
            return 0
        mask = mask | bit
        item = next_node(w, item)
    return mask

def scalar_operation(w:mutbuf, node:u64) -> u64:
    return choose(text_is(w, node, L_const) == 1 or text_is(w, node, L_add) == 1 or text_is(w, node, L_sub) == 1 or text_is(w, node, L_mul) == 1 or text_is(w, node, L_and) == 1 or text_is(w, node, L_or) == 1 or text_is(w, node, L_xor) == 1 or text_is(w, node, L_call) == 1 or text_is(w, node, L_cast) == 1 or text_is(w, node, L_load) == 1 or text_is(w, node, L_shl) == 1, 1, 0)
'''


def projector_source():
    raw = scalar.PROJECT
    raw = replace_once(raw, 'entry_size > 128', 'entry_size > 64')
    raw = replace_once(raw, '''    if selected_entry(w, entry_size) == NONE:
        return 4294967295
    append_word(o, w, MAGIC)
    append_word(o, w, g_uint(w, 8))
    append_word(o, w, entry_size)
    append_word(o, w, 0)
    append_span(o, w, CONFIG + 8, entry_size)''', '''    entry = selected_entry(w, entry_size)
    if entry == NONE:
        return 4294967295
    argc = count(w, field(w, get(w, get(w, 32) + entry * 24), K_params))
    append_word(o, w, MAGIC)
    append_word(o, w, g_uint(w, 8))
    append_word(o, w, entry_size + 31)
    append_word(o, w, argc)
    emit(o, w, L_public0)
    emit(o, w, L_public1)
    append_byte(o, w, 48 + (argc >> 4))
    low = argc & 15
    append_byte(o, w, choose(low < 10, 48 + low, 87 + low))
    append_byte(o, w, 46)
    append_span(o, w, CONFIG + 8, entry_size)''')
    raw = replace_once(raw, '''                if count(w, field(w, get(w, row), K_params)) != 0:
                    return NONE
''', '')
    raw = replace_once(raw, '''    append_span(o, w, get(w, row + 8), get(w, row + 16))
    append_fact(o, w, module_row)
    append_fact(o, w, function_row + 8)''', '''    append_word(o, w, 14)
    append_span(o, w, get(w, row + 8), get(w, row + 16))
    append_fact(o, w, module_row)
    append_fact(o, w, function_row + 8)''')
    raw = replace_once(raw, '''def scalar_code(w:mutbuf, node:u64) -> u64:
''', '''def scalar_code(w:mutbuf, node:u64) -> u64:
    if text_is(w, node, L_mutbuf) == 1:
        return 7
''')
    project = ast.parse(raw)
    replacements = {n.name: n for n in ast.parse(BORROWED_PROFILE).body}
    project.body = [copy.deepcopy(replacements.get(n.name, n)) for n in project.body]
    project.body.append(copy.deepcopy(replacements['borrowed_effects']))
    literals = {'L_' + name: frontend.packed(value) for name, value in frontend.LITERALS.items()}
    literals.update({'L_' + name: frontend.packed(value) for name, value in {
        'v8': 'hepta.hia.program.v8', 'u64': 'u64', 'usize': 'usize', 'u32': 'u32',
        'u8': 'u8', 'bool': 'bool', 'u16': 'u16', 'mutbuf': 'mutbuf',
        'const': 'const', 'add': 'int.add.wrap', 'sub': 'int.sub.wrap', 'mul': 'int.mul.wrap',
        'and': 'bit.and', 'or': 'bit.or', 'xor': 'bit.xor', 'call': 'call',
        'cast': 'int.cast', 'load': 'buffer.load', 'shl': 'int.shl.checked',
        'read': 'read', 'write': 'write', 'trap': 'trap',
        'public0': '.hia_borrowed_v1_m7_r1_e', 'public1': '0e_p',
    }.items()})
    constants = {'K_' + name: 1 << i for i, name in enumerate(scalar.KEYS)}
    constants.update(MAGIC=MAGIC, MODULE_MAGIC=MODULE_MAGIC, CONFIG=CONFIG, FLAGS=FLAGS,
                     TARGETS=TARGETS, STATE_BYTES=STATE_BYTES, NONE=scalar.NONE)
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
    names = {n.name for n in expanded}
    original = ast.parse(scalar.source_program()).body
    body = expanded + [n for n in original if n.name not in names]
    if len(body) > 128 or len({n.name for n in body}) != len(body):
        raise ValueError('borrowed projector exceeds unchanged function capacity')
    return ast.unparse(ast.fix_missing_locations(ast.Module(body=body, type_ignores=[])))


def document(role):
    source = {'internal': internal_source, 'projector': projector_source}[role]()
    nodes = ast.parse(source).body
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
                                   'module': 'borrowed_workspace_' + role, 'functions': functions})
    blocks = [block for fn in result['functions'] for block in fn['blocks']]
    if len(functions) > 128 or len(blocks) > 1536 or sum(len(b['ops']) for b in blocks) > 8192:
        raise ValueError('borrowed workspace owner exceeds the original compiler capacity')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    for role, name in SOURCES.items():
        raw = render_assembly(document(role)).encode()
        target = ROOT / name
        if args.check:
            if target.read_bytes() != raw:
                raise SystemExit('borrowed workspace owner is stale: ' + role)
        else:
            target.write_bytes(raw)
        print(name, len(raw), flush=True)
