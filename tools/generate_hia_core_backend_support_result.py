"""Author the isolated HIA owned-arena backend support scan.

The old Emitter/policy and default selection are not modified. This generator
uses retained JSON decoder helpers; no host payload parser is embedded.
"""
from __future__ import annotations
import ast
from pathlib import Path

from hepta.hia_program_native import CORE_SCHEMAS, SUPPORTED_OPCODES, _TYPES
from tools.generate_hia_core_json_frontend import FRONTEND, packed, source_program as frontend_source
from tools.generate_hia_json_decode import source_program as integer_decoder_source
from tools.generate_hia_agent_data_json import source_program as data_decoder_source
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions
from hepta.hia_core_backend_support_result import MAGIC, NONE, MAX_BYTES, MAX_NODES, MAX_DEPTH, RESULT_BYTES

SCAN = r'''
def backend_support(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(o) < RESULT_BYTES or length(w) < 128:
        return 4294967293
    if length(s) > MAX_BYTES:
        initialize_result(o, length(s))
        return record(o, 4294967294, NONE, NONE, NONE, 0, NONE, NONE)
    bound = ((length(s) + 1) >> 1) + 1
    if bound > MAX_NODES:
        bound = MAX_NODES
    required_arena = 64 + bound * 56 + length(s)
    if required_arena < 128 + (MAX_DEPTH + 1) * 32:
        required_arena = 128 + (MAX_DEPTH + 1) * 32
    key_bound = (length(s) >> 2) + 1
    if key_bound > MAX_NODES:
        key_bound = MAX_NODES
    slots = 2
    while slots < key_bound * 2:
        slots = slots * 2
    required_state = slots * 8
    if required_state < 128 + (MAX_DEPTH + 1) * 48:
        required_state = 128 + (MAX_DEPTH + 1) * 48
    if length(o) < required_state + RESULT_BYTES or length(w) < required_arena:
        return 4294967293
    initialize_result(o, length(s))
    put(o, 48, MAX_NODES)
    put(o, 56, MAX_DEPTH)
    decoded_size = widen(decode_json(s, w, o))
    if decoded_size == 4294967293:
        return 4294967293
    if decoded_size >= 4294967292:
        return record(o, decoded_size, NONE, NONE, NONE, 0, NONE, NONE)
    rset(o, 10, decoded_size)
    rset(o, 11, get(w, 8))
    schema = field(w, 0, K_schema)
    if kind(w, schema) != 4:
        return record(o, 5, NONE, NONE, NONE, 5, NONE, schema)
    if supported_schema(w, schema) == 0:
        return record(o, 1, NONE, NONE, NONE, 5, NONE, schema)
    functions = field(w, 0, K_functions)
    if kind(w, functions) != 5:
        return record(o, 5, NONE, NONE, NONE, 8, NONE, functions)
    fn = child(w, functions)
    fi = 0
    while fn != NONE:
        rset(o, 2, 0)
        if kind(w, fn) != 6:
            return record(o, 5, fi, NONE, NONE, 8, NONE, fn)
        status = collect_types(w, o, field(w, fn, K_params), 1, fi, NONE, NONE, 1)
        if status != 0:
            return status
        status = collect_types(w, o, field(w, fn, K_returns), 2, fi, NONE, NONE, 0)
        if status != 0:
            return status
        blocks = field(w, fn, K_blocks)
        if kind(w, blocks) != 5:
            return record(o, 5, fi, NONE, NONE, 9, NONE, blocks)
        block = child(w, blocks)
        bi = 0
        while block != NONE:
            if kind(w, block) != 6:
                return record(o, 5, fi, bi, NONE, 9, NONE, block)
            status = collect_types(w, o, field(w, block, K_params), 3, fi, bi, NONE, 1)
            if status != 0:
                return status
            term = field(w, block, K_term)
            op = field(w, term, K_op)
            if kind(w, op) != 4:
                return record(o, 5, fi, bi, NONE, 6, NONE, op)
            if supported_term(w, op) == 0:
                return record(o, 2, fi, bi, NONE, 6, NONE, op)
            operations = field(w, block, K_ops)
            if kind(w, operations) != 5:
                return record(o, 5, fi, bi, NONE, 9, NONE, operations)
            ins = child(w, operations)
            ii = 0
            while ins != NONE:
                op = field(w, ins, K_op)
                if kind(w, op) != 4:
                    return record(o, 5, fi, bi, ii, 7, NONE, op)
                if supported_opcode(w, op) == 0:
                    return record(o, 3, fi, bi, ii, 7, NONE, op)
                status = collect_types(w, o, field(w, ins, K_out), 4, fi, bi, ii, 1)
                if status != 0:
                    return status
                ins = next_node(w, ins)
                ii = ii + 1
            block = next_node(w, block)
            bi = bi + 1
        if rget(o, 2) == 4:
            return record(o, 4, rget(o, 4), rget(o, 5), rget(o, 6), rget(o, 7), rget(o, 8), rget(o, 9))
        fn = next_node(w, fn)
        fi = fi + 1
    return record(o, 0, NONE, NONE, NONE, 0, NONE, NONE)

def collect_types(w:mutbuf, o:mutbuf, array:u64, where:u64, fi:u64, bi:u64, ii:u64, projection:u64) -> u64:
    if kind(w, array) != 5:
        return record(o, 5, fi, bi, ii, where, NONE, array)
    item = child(w, array)
    ordinal = 0
    while item != NONE:
        typ = item
        if projection != 0:
            typ = field(w, item, K_type)
        if kind(w, typ) != 4:
            return record(o, 5, fi, bi, ii, where, ordinal, typ)
        if supported_type(w, typ) == 0 and rget(o, 2) == 0:
            rset(o, 2, 4)
            rset(o, 4, fi)
            rset(o, 5, bi)
            rset(o, 6, ii)
            rset(o, 7, where)
            rset(o, 8, ordinal)
            rset(o, 9, typ)
        item = next_node(w, item)
        ordinal = ordinal + 1
    return 0

def initialize_result(o:mutbuf, size:u64) -> u64:
    i = 0
    while i < 16:
        if i != 13 and i != 14:
            rset(o, i, 0)
        i = i + 1
    rset(o, 3, size)
    rset(o, 12, 1)
    return 0

def record(o:mutbuf, status:u64, fi:u64, bi:u64, ii:u64, where:u64, ordinal:u64, node:u64) -> u32:
    rset(o, 0, RESULT_MAGIC)
    rset(o, 1, 1)
    rset(o, 2, status)
    rset(o, 4, fi)
    rset(o, 5, bi)
    rset(o, 6, ii)
    rset(o, 7, where)
    rset(o, 8, ordinal)
    rset(o, 9, node)
    return status

def rset(o:mutbuf, word:u64, value:u64) -> u64:
    return put(o, length(o) - RESULT_BYTES + word * 8, value)

def rget(o:mutbuf, word:u64) -> u64:
    return get(o, length(o) - RESULT_BYTES + word * 8)
'''


def vocabulary():
    return {'schemas': sorted(CORE_SCHEMAS), 'types': sorted(_TYPES),
            'opcodes': sorted(SUPPORTED_OPCODES), 'terminators': ['branch', 'jump', 'ret', 'trap']}


def _membership(name, values):
    lines = [f'def {name}(w:mutbuf, node:u64) -> u64:']
    for value in values:
        numbers = ', '.join(map(str, packed(value)))
        lines += [f'    if text_is(w, node, {numbers}) == 1:', '        return 1']
    return '\n'.join([*lines, '    return 0'])


def source_program():
    retained = {node.name: node for node in ast.parse(FRONTEND).body}
    helpers = '\n'.join(ast.unparse(retained[name]) for name in
                        ('kind', 'count', 'child', 'field', 'same', 'text_is'))
    values = vocabulary()
    membership = '\n'.join(_membership('supported_' + name, values[key])
                           for name, key in (('schema', 'schemas'), ('type', 'types'),
                                             ('opcode', 'opcodes'), ('term', 'terminators')))
    constants = {'RESULT_MAGIC': MAGIC, 'RESULT_BYTES': RESULT_BYTES, 'NONE': NONE,
                 'MAX_BYTES': MAX_BYTES, 'MAX_NODES': MAX_NODES, 'MAX_DEPTH': MAX_DEPTH}
    class Constants(ast.NodeTransformer):
        def visit_Name(self, node):
            if node.id in constants:
                return ast.copy_location(ast.Constant(constants[node.id]), node)
            return node
    authored = ast.unparse(ast.fix_missing_locations(Constants().visit(ast.parse(SCAN))))
    complete = ast.parse(frontend_source(frontend_text=authored + '\n' + helpers + '\n' + membership,
                                         literal_values={}))
    # The support prefix ignores arbitrary JSON metadata/attrs values. Its
    # decoder therefore needs complete JSON number grammar, not integer-only
    # atoms. Reuse the existing lexeme decoder without materializing floats.
    original_decoder = {node.name: node for node in ast.parse(integer_decoder_source()).body}
    data_decoder = {node.name: node for node in ast.parse(data_decoder_source()).body}
    if set(original_decoder) != set(data_decoder):
        raise ValueError('numeric decoder function roster changed')
    changed = {name for name in original_decoder
               if ast.dump(original_decoder[name]) != ast.dump(data_decoder[name])}
    if changed != {'atom', 'decode_json'}:
        raise ValueError('numeric decoder changed outside its two reviewed functions')
    replaced = {name: 0 for name in changed}
    for index, node in enumerate(complete.body):
        if node.name in changed:
            if ast.dump(node) != ast.dump(original_decoder[node.name]):
                raise ValueError('frontend integer decoder differs from its original source')
            complete.body[index] = data_decoder[node.name]
            replaced[node.name] += 1
    if any(count != 1 for count in replaced.values()):
        raise ValueError('numeric decoder substitution is not unique')
    # Only prune whole unreachable author functions. Their bodies are never
    # rewritten after the explicit numeric-decoder substitution above.
    nodes = {node.name: node for node in complete.body}
    pending, reached = ['backend_support'], set()
    while pending:
        name = pending.pop()
        if name in reached:
            continue
        reached.add(name)
        pending.extend(call.func.id for call in ast.walk(nodes[name])
                       if isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
                       and call.func.id in nodes)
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
        functions.append({'name': names[node.name], 'params': [builder.param(arg) for arg in builder.params],
                          'returns': [builder.returns], 'effects': ['read', 'write', 'trap'],
                          'entry': 'b0', 'blocks': builder.blocks})
    return compact_authoring_cfg({'schema': 'hepta.hia.program.v8',
                                  'module': 'owned_backend_support_scan_v1', 'functions': functions})


if __name__ == '__main__':
    import argparse
    from hepta.hia_agent_assembly import render_assembly
    root = Path(__file__).resolve().parents[1]
    output = root / 'examples/hia_bootstrap/core_backend_support_result.hepta'
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    raw = render_assembly(document()).encode()
    if args.check:
        if output.read_bytes() != raw:
            raise SystemExit('generated backend-support HIA differs')
    else:
        output.write_bytes(raw)
    print(output.name, len(raw))
