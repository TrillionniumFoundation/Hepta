"""Instrument only original Core value-resolution refusal branches.

The complete retained Core flow and integer-only decoder are unchanged. Other
refusals are explicitly unprojected, never diagnosed by another host verifier.
"""
from __future__ import annotations
import ast
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from hepta import hia_core_value_result as result
from hepta import hia_core_diagnostic_protocol as retained_diagnostic
from tools import generate_hia_core_admission as original
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions


WRAPPER = r'''
def core_value_result(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(o) < 128 + TRAILER_BYTES or length(w) < 128:
        return ABI
    at = 16
    while at < TRAILER_BYTES:
        vset(o, at, 0)
        at = at + 8
    vset(o, 16, MAGIC)
    vset(o, 24, 1)
    vset(o, 32, 4)
    vset(o, 56, length(s))
    vset(o, 72, vget(o, 0))
    vset(o, 80, vget(o, 8))
    if length(s) > 8388608:
        vset(o, 40, LIMIT)
        vset(o, 64, 2)
        return LIMIT
    bound = (length(s) + 1) >> 1
    bound = bound + 1
    if bound > 262144:
        bound = 262144
    slots = 2
    while slots < bound * 4:
        slots = slots * 2
    # Preserve the complete retained owner allocation before this result trailer.
    diagnostic_state = RETAINED_TABLE_BYTES + bound * 8 + RETAINED_TRAILER_BYTES
    required_state = 128 + slots * 24 + 4096 * 40 + diagnostic_state + bound * 136 + TRAILER_BYTES
    required_arena = 64 + bound * 56 + length(s)
    if required_arena < 128 + 65 * 32:
        required_arena = 128 + 65 * 32
    if length(o) < required_state or length(w) < required_arena:
        return ABI
    vset(o, 280, length(o) - TRAILER_BYTES - bound * 16)
    vset(o, 288, bound)
    status = widen(core_admission(s, o, w))
    vset(o, 40, status)
    if status != 0 and vget(o, 48) == 0:
        vset(o, 64, 2)
    return status

def vget(o:mutbuf, offset:u64) -> u64:
    return get(o, length(o) - TRAILER_BYTES + offset)

def vset(o:mutbuf, offset:u64, value:u64) -> u64:
    put(o, length(o) - TRAILER_BYTES + offset, value)
    return 0

def value_span(w:mutbuf, o:mutbuf, offset:u64, node:u64) -> u64:
    vset(o, offset, get(w, 64 + node * 56 + 24))
    vset(o, offset + 8, count(w, node))
    return 0

def value_record(w:mutbuf, o:mutbuf, reason:u64, name:u64) -> u64:
    if vget(o, 48) != 0:
        return 0
    location = vget(o, 256)
    related_count = 0
    if location == 1:
        related_count = count(w, field(w, vget(o, 264), K_args))
    if related_count > vget(o, 288):
        put(o, 0, ABI)
        return 0
    vset(o, 40, get(o, 0))
    vset(o, 48, reason)
    vset(o, 64, 1)
    vset(o, 88, location)
    value_span(w, o, 96, field(w, get(o, 80), K_name))
    value_span(w, o, 112, field(w, get(o, 56) - 1, K_id))
    value_span(w, o, 128, name)
    vset(o, 144, choose(location == 1, vget(o, 272), NONE))
    if location == 1:
        base = vget(o, 280)
        vset(o, 152, base)
        vset(o, 160, related_count)
        vset(o, 168, related_count * 16)
        arg = child(w, field(w, vget(o, 264), K_args))
        index = 0
        while arg != NONE:
            put(o, base + index * 16, get(w, 64 + arg * 56 + 24))
            put(o, base + index * 16 + 8, count(w, arg))
            arg = next_node(w, arg)
            index = index + 1
    return 0
'''


def _once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('retained Core value hook changed: ' + old)
    return text.replace(old, new, 1)


def retained_functions():
    """Keep the original AST after removing exactly the added annotations."""
    baseline = ast.parse(original.source_program()).body
    functions = {fn.name: fn for fn in baseline}
    value = functions['value']
    branches = [node for node in value.body if isinstance(node, ast.If)]
    if len(branches) != 3:
        raise ValueError('original value refusal inventory changed')
    for reason, branch in enumerate(branches, 1):
        expected_status = 0xffffffef if reason == 3 else 0xfffffff5
        expected = ast.parse(f'put(o, 0, {expected_status})').body[0]
        if (len(branch.body) != 2 or ast.dump(branch.body[0]) != ast.dump(expected)
                or not isinstance(branch.body[1], ast.Return)):
            raise ValueError('original value refusal statement changed')
        branch.body.insert(1, ast.parse(f'value_record(w, o, {reason}, name)').body[0])
    block = functions['check_block']
    text = ast.unparse(block)
    text = _once(text, '    ins = child(w, field(w, block, ' + str(1 << original.KEYS.index('ops')) + '))',
                 '    vset(o, 272, 0)\n    ins = child(w, field(w, block, '
                 + str(1 << original.KEYS.index('ops')) + '))')
    text = _once(text, '    while ins != ' + str(result.NONE) + ':',
                 '    while ins != ' + str(result.NONE) + ':\n'
                 '        vset(o, 256, 1)\n        vset(o, 264, ins)')
    text = _once(text, '        ins = next_node(w, ins)',
                 '        vset(o, 272, vget(o, 272) + 1)\n        ins = next_node(w, ins)')
    finish = '    finish(w, o, field(w, block, ' + str(1 << original.KEYS.index('term')) + '))'
    text = _once(text, finish, '    vset(o, 256, 2)\n    vset(o, 264, '
                 + str(result.NONE) + ')\n    vset(o, 272, ' + str(result.NONE) + ')\n' + finish)
    baseline[baseline.index(block)] = ast.parse(text).body[0]
    return baseline


def source_program():
    constants = {'TRAILER_BYTES': result.TRAILER_BYTES, 'MAGIC': result.MAGIC,
                 'ABI': result.ABI, 'LIMIT': 0xfffffffe, 'NONE': result.NONE,
                 'RETAINED_TABLE_BYTES': retained_diagnostic.TABLE_CAPACITY,
                 'RETAINED_TRAILER_BYTES': retained_diagnostic.TRAILER_BYTES,
                 **{'K_' + key: 1 << index for index, key in enumerate(original.KEYS)}}
    class Expand(ast.NodeTransformer):
        def visit_Name(self, node):
            if node.id in constants:
                return ast.copy_location(ast.Constant(constants[node.id]), node)
            return node
    wrapper = Expand().visit(ast.parse(WRAPPER)).body
    nodes = [wrapper[0], *retained_functions(), *wrapper[1:]]
    if len({node.name for node in nodes}) != len(nodes):
        raise ValueError('new helper collides with original Core author')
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
        functions.append({'name': names[node.name],
            'params': [builder.param(value) for value in builder.params],
            'returns': [builder.returns], 'effects': ['read', 'write', 'trap'],
            'entry': 'b0', 'blocks': builder.blocks})
    return compact_authoring_cfg({'schema': 'hepta.hia.program.v8',
                                  'module': 'core_value_result', 'functions': functions})


if __name__ == '__main__':
    target = Path(__file__).resolve().parents[1] / 'examples/hia_bootstrap/core_value_result.hepta'
    target.write_text(render_assembly(document()))
    print(target.name, target.stat().st_size)
