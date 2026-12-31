"""Author an explicit, versioned function-shape diagnostic HIA module.

This is a development-time AST transformation of the retained HIA author.
Every semantic refusal keeps its old return code and ordering.  Diagnostic
context is private scratch, and the actual branch writes the first reason.
Other whole-Core stages and the default/old images are deliberately untouched.
"""
from __future__ import annotations

import ast
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from hepta.hia_core_admission_result import MAGIC, REASONS, TRAILER_BYTES
from hepta.hia_core_diagnostic_protocol import (
    TABLE_CAPACITY as DIAGNOSTIC_TABLE_BYTES,
    TRAILER_BYTES as DIAGNOSTIC_TRAILER_BYTES,
)
from tools import generate_hia_function_shape as original
from tools.generate_hia_core_json_frontend import KEYS, packed
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions


WRAPPER = r'''
def admission_result(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(o) < 128 + RESULT_BYTES or length(w) < 128:
        return ABI
    at = 16
    while at < RESULT_BYTES:
        dset(o, at, 0)
        at = at + 8
    dset(o, 16, RESULT_MAGIC)
    dset(o, 24, 1)
    dset(o, 32, 1)
    dset(o, 56, length(s))
    dset(o, 64, get(w, 40))
    dset(o, 72, dget(o, 0))
    dset(o, 80, dget(o, 8))
    if get(w, 40) > 3:
        return ABI
    if length(s) > 8388608:
        record(w, o, LIMIT, R_BYTE_LIMIT, 0, 0, NONE, 0)
        return LIMIT
    # Retain the complete current function-shape allocation, including its
    # structural diagnostic reserve, before this profile's separate trailer.
    # A short custom ABI call cannot make parser scratch alias its result.
    bound = (length(s) + 1) >> 1
    bound = bound + 1
    if bound > 262144:
        bound = 262144
    slots = 2
    while slots < bound * 4:
        slots = slots * 2
    required_state = 128 + slots * 24 + 4096 * 40 + DIAGNOSTIC_TABLE_BYTES + bound * 8 + DIAGNOSTIC_TRAILER_BYTES + RESULT_BYTES
    required_arena = 64 + bound * 56 + length(s)
    if required_arena < 128 + 65 * 32:
        required_arena = 128 + 65 * 32
    if length(o) < required_state or length(w) < required_arena:
        return ABI
    status = widen(function_shape(s, o, w))
    if status == 4294967295:
        record(w, o, status, R_JSON_SYNTAX, 0, 0, NONE, get(w, 32))
    if status == LIMIT:
        record(w, o, status, R_STRUCTURAL_LIMIT, 0, 0, NONE, 0)
    if status == 4294967292:
        record(w, o, status, R_JSON_DUPLICATE, 0, 0, NONE, 0)
    dset(o, 40, status)
    return status

def dget(o:mutbuf, offset:u64) -> u64:
    return get(o, length(o) - RESULT_BYTES + offset)

def dset(o:mutbuf, offset:u64, value:u64) -> u64:
    put(o, length(o) - RESULT_BYTES + offset, value)
    return 0

def record_span(w:mutbuf, o:mutbuf, offset:u64, node:u64) -> u64:
    dset(o, offset, get(w, 64 + node * 56 + 24))
    dset(o, offset + 8, count(w, node))
    return 0

def record(w:mutbuf, o:mutbuf, status:u64, reason:u64, where:u64, location:u64, value:u64, extra:u64) -> u64:
    if dget(o, 48) != 0:
        return status
    dset(o, 40, status)
    dset(o, 48, reason)
    dset(o, 88, location)
    dset(o, 144, where)
    if reason == R_FUNCTION_FIELDS or reason == R_TERM_FIELDS or reason == R_JSON_SYNTAX:
        dset(o, 192, extra)
    if location != 0:
        record_span(w, o, 96, dget(o, 200))
        if location != 2 or where != 1:
            record_span(w, o, 112, dget(o, 208))
        if location == 2 or location == 3:
            record_span(w, o, 128, value)
        if location == 1:
            dset(o, 152, dget(o, 216))
            dset(o, 184, extra)
        if location == 2:
            dset(o, 168, dget(o, 248))
            dset(o, 176, extra)
            if where != 1:
                dset(o, 152, dget(o, 216))
            if where == 3:
                dset(o, 160, dget(o, 224))
    return status

def previous_parameter(w:mutbuf, array:u64, name:u64) -> u64:
    node = child(w, array)
    index = 0
    while node != NONE:
        if same_text(w, field(w, node, K_name), name) != 0:
            return index
        node = next_node(w, node)
        index = index + 1
    return NONE
'''


def _once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('retained HIA diagnostic hook changed: ' + old)
    return text.replace(old, new, 1)


def _instrumented_authors():
    """Refusal-local edits; every required anchor is exact and single-use."""
    lines = original.SOURCE.splitlines(keepends=True)
    authors = {n.name: ''.join(lines[n.lineno - 1:n.end_lineno])
               for n in ast.parse(original.SOURCE).body}

    def edit(name, old, new):
        authors[name] = _once(authors[name], old, new)

    def refusal(name, predicate, status, reason, *, where='0', location=0, value='NONE', extra='0'):
        old = predicate + '\n' + ' ' * (len(predicate) - len(predicate.lstrip()) + 4) + 'return ' + status
        indent = ' ' * (len(predicate) - len(predicate.lstrip()) + 4)
        new = predicate + '\n' + indent + f'record(w, o, {status}, R_{reason}, {where}, {location}, {value}, {extra})\n' + indent + 'return ' + status
        edit(name, old, new)

    f = 'function_shape'
    edit(f, 'if length(o) < base + 4096 * 40:', 'if length(o) < base + 4096 * 40 + RESULT_BYTES:')
    refusal(f, '    if shape(w, 0, fields) == 0:', 'FORMAT', 'FUNCTION_FIELDS',
            extra='choose((flags & 2) != 0 and origins != NONE, 1, 0)')
    edit(f, '    if identifier(w, name) == 0 or runtime_name(w, name) != 0:\n        return NAME',
         '    if identifier(w, name) == 0:\n        record(w, o, NAME, R_FUNCTION_IDENTIFIER, 0, 0, NONE, 0)\n        return NAME\n'
         '    if runtime_name(w, name) != 0:\n        record(w, o, NAME, R_FUNCTION_RUNTIME, 0, 0, NONE, 0)\n        return NAME\n'
         '    dset(o, 200, name)')
    edit(f, '    error = parameters(w, o, params, 1)', '    dset(o, 232, 1)\n    error = parameters(w, o, params, 1)')
    refusal(f, '    if kind(w, returns) != 5:', 'TYPE', 'RETURNS_LIST')
    refusal(f, '        if typ == 0:', 'TYPE', 'RETURN_TYPE')
    refusal(f, '        if typ >= T_readbuf and (flags & 2) == 0:', 'LOAN', 'RETURN_LOAN_VERSION')
    refusal(f, '            if kind(w, origins) != 5 or count(w, origins) != count(w, returns):', 'LOAN', 'LOAN_ARITY')
    refusal(f, '                if origin != NONE and kind(w, origin) != 0:', 'LOAN', 'NONLOAN_ORIGIN')
    for predicate in ('                if kind(w, origin) != 4:',
                      '                if parameter_type != T_readbuf and parameter_type != T_mutbuf:',
                      '                if typ == T_mutbuf and parameter_type != T_mutbuf:'):
        refusal(f, predicate, 'LOAN', 'LOAN_ORIGIN_PERMISSION')
    refusal(f, '    if kind(w, effects) != 5:', 'EFFECT', 'EFFECTS')
    refusal(f, '        if flag == 0 or (seen_effects & flag) != 0:', 'EFFECT', 'EFFECTS')
    refusal(f, '    if identifier(w, entry) == 0:', 'NAME', 'ENTRY_IDENTIFIER')
    refusal(f, '    if kind(w, blocks) != 5 or count(w, blocks) == 0 or count(w, blocks) > 4096:', 'CFG', 'BLOCK_INVENTORY')
    edit(f, '    while block != NONE:\n        if shape', '    while block != NONE:\n        dset(o, 216, index)\n        if shape')
    refusal(f, '        if shape(w, block, K_id | K_params | K_ops | K_term) == 0:', 'FORMAT', 'BLOCK_FIELDS')
    refusal(f, '        if identifier(w, name) == 0:', 'NAME', 'BLOCK_IDENTIFIER')
    edit(f, '        if symbol(w, o, name, 2, 1, index) != NONE:\n            return CFG',
         '        dset(o, 208, name)\n        previous_block = symbol(w, o, name, 2, 1, index)\n'
         '        if previous_block != NONE:\n            record(w, o, CFG, R_BLOCK_DUPLICATE, 0, 1, NONE, previous_block)\n            return CFG')
    edit(f, '        error = parameters(w, o, field(w, block, K_params), fresh(o))',
         '        dset(o, 232, 2)\n        error = parameters(w, o, field(w, block, K_params), fresh(o))')
    refusal(f, '        if kind(w, ops) != 5:', 'FORMAT', 'OPS_LIST')
    edit(f, '        ins = child(w, ops)\n        while ins != NONE:\n            if shape',
         '        ins = child(w, ops)\n        operation = 0\n        while ins != NONE:\n            dset(o, 224, operation)\n            if shape')
    refusal(f, '            if shape(w, ins, K_op | K_args | K_out | K_attrs) == 0:', 'FORMAT', 'INSTRUCTION_FIELDS')
    refusal(f, '            if kind(w, field(w, ins, K_op)) != 4:', 'FORMAT', 'OPCODE_TEXT')
    edit(f, '            error = names(w, field(w, ins, K_args))',
         '            dset(o, 232, 4)\n            error = names(w, field(w, ins, K_args))')
    edit(f, '            error = parameters(w, o, field(w, ins, K_out), fresh(o))',
         '            dset(o, 232, 3)\n            error = parameters(w, o, field(w, ins, K_out), fresh(o))')
    refusal(f, '            if kind(w, field(w, ins, K_attrs)) != 6:', 'FORMAT', 'INSTRUCTION_ATTRS')
    edit(f, '            ins = next_node(w, ins)\n        error = definitions',
         '            ins = next_node(w, ins)\n            operation = operation + 1\n        error = definitions')
    refusal(f, '    if entry_index == NONE:', 'CFG', 'ENTRY_SIGNATURE')
    refusal(f, '    if same_parameters(w, params, field(w, entry_block, K_params)) == 0:', 'CFG', 'ENTRY_SIGNATURE')
    edit(f, '        block = get(o, base + index * 32)\n        term =',
         '        block = get(o, base + index * 32)\n        dset(o, 208, field(w, block, K_id))\n        term =')
    refusal(f, '    if last != count(w, blocks):', 'CFG', 'UNREACHABLE')
    refusal(f, '    if (flags & 1) == 0 and get(o, 24) != 0:', 'TYPE', 'CHAIN_VERSION')

    f = 'parameters'
    refusal(f, '    if kind(w, array) != 5:', 'FORMAT', 'PARAMETER_LIST', where='dget(o, 232)')
    edit(f, '    item = child(w, array)\n    while item != NONE:',
         '    item = child(w, array)\n    position = 0\n    while item != NONE:\n        dset(o, 248, position)')
    refusal(f, '        if shape(w, item, K_name | K_type) == 0:', 'FORMAT', 'PARAMETER_FIELDS', where='dget(o, 232)')
    refusal(f, '        if identifier(w, name) == 0:', 'NAME', 'PARAMETER_IDENTIFIER', where='dget(o, 232)')
    refusal(f, '        if typ == 0:', 'TYPE', 'PARAMETER_TYPE', where='dget(o, 232)')
    refusal(f, '        if symbol(w, o, name, namespace, 1, typ) != NONE:', 'SSA', 'PARAMETER_DUPLICATE',
            where='dget(o, 232)', location=2, value='name', extra='previous_parameter(w, array, name)')
    edit(f, '        item = next_node(w, item)', '        item = next_node(w, item)\n        position = position + 1')

    refusal('definitions', '        if symbol(w, o, field(w, item, K_name), 3, 1, 0) != NONE:',
            'SSA', 'SSA_DUPLICATE', location=3, value='field(w, item, K_name)')
    refusal('names', '    if kind(w, array) != 5:', 'FORMAT', 'VALUE_LIST', where='dget(o, 232)')
    refusal('names', '        if identifier(w, item) == 0:', 'NAME', 'VALUE_IDENTIFIER', where='dget(o, 232)')
    refusal('edge', '    if shape(w, node, K_target | K_args) == 0:', 'FORMAT', 'EDGE_FIELDS')
    refusal('edge', '    if identifier(w, field(w, node, K_target)) == 0:', 'NAME', 'EDGE_IDENTIFIER')
    edit('edge', '    return names(w, field(w, node, K_args))',
         '    dset(o, 232, 5)\n    return names(w, field(w, node, K_args))')

    f = 'terminator'
    refusal(f, '    if kind(w, node) != 6:', 'CFG', 'TERM_MISSING')
    for predicate, number in (
            ('        if shape(w, node, K_op | K_values) == 0:', 1),
            ('        if shape(w, node, K_op | K_target | K_args) == 0:', 2),
            ('        if shape(w, node, K_op | K_cond | K_then | K_else) == 0:', 3),
            ('        if shape(w, node, K_op | K_code) == 0:', 4)):
        refusal(f, predicate, 'FORMAT', 'TERM_FIELDS', extra=str(number))
    edit(f, '        return names(w, field(w, node, K_values))',
         '        dset(o, 232, 6)\n        return names(w, field(w, node, K_values))')
    edit(f, '        return names(w, field(w, node, K_args))',
         '        dset(o, 232, 5)\n        return names(w, field(w, node, K_args))')
    refusal(f, '        if identifier(w, field(w, node, K_target)) == 0:', 'NAME', 'JUMP_IDENTIFIER')
    refusal(f, '        if identifier(w, field(w, node, K_cond)) == 0:', 'NAME', 'BRANCH_IDENTIFIER')
    refusal(f, '        if trap_id(w, field(w, node, K_code)) == 0:', 'CFG', 'TRAP_CODE')
    edit(f, '\n    return CFG\n',
         '\n    record(w, o, CFG, choose(kind(w, op) == 4, R_TERM_UNKNOWN, R_TERM_MISSING), 0, 0, NONE, 0)\n    return CFG\n')

    f = 'connect'
    edit(f, '    if target == NONE or target == entry:\n        return CFG',
         '    if target == NONE:\n        record(w, o, CFG, R_CFG_TARGET_MISSING, 0, 4, NONE, 0)\n        return CFG\n'
         '    if target == entry:\n        record(w, o, CFG, R_CFG_ENTRY_EDGE, 0, 4, NONE, 0)\n        return CFG')
    refusal(f, '    if count(w, field(w, edge_node, K_args)) != count(w, field(w, block, K_params)):',
            'CFG', 'CFG_ARITY', location=4)
    return authors


def source_program():
    old_nodes = ast.parse(original.source_program()).body
    changed = _instrumented_authors()
    constants = {'K_' + n: 1 << i for i, n in enumerate(KEYS)}
    constants.update({'NONE': (1 << 64) - 1, 'ABI': 0xfffffffd, 'LIMIT': 0xfffffffe,
                      'RESULT_BYTES': TRAILER_BYTES, 'RESULT_MAGIC': MAGIC,
                      'DIAGNOSTIC_TABLE_BYTES': DIAGNOSTIC_TABLE_BYTES,
                      'DIAGNOSTIC_TRAILER_BYTES': DIAGNOSTIC_TRAILER_BYTES, **original.ERRORS})
    constants.update({'T_' + n: i + 1 for i, n in enumerate(original.TYPES)})
    constants.update({'R_' + n: value for n, value in REASONS.items()})
    literals = {'L_' + n: packed(n) for n in ('ret', 'jump', 'branch', 'trap')}

    class Expand(ast.NodeTransformer):
        def visit_Name(self, node):
            return ast.copy_location(ast.Constant(constants[node.id]), node) if node.id in constants else node

        def visit_Call(self, node):
            node = self.generic_visit(node)
            args = []
            for arg in node.args:
                if isinstance(arg, ast.Name) and arg.id in literals:
                    args.extend(ast.Constant(x) for x in literals[arg.id])
                else:
                    args.append(arg)
            if isinstance(node.func, ast.Name) and node.func.id in ('names', 'edge', 'terminator'):
                args.insert(1, ast.Name(id='o', ctx=ast.Load()))
            node.args = args
            return node

        def visit_FunctionDef(self, node):
            node = self.generic_visit(node)
            if node.name in ('names', 'edge', 'terminator'):
                node.args.args.insert(1, ast.arg(arg='o', annotation=ast.Name(id='mutbuf', ctx=ast.Load())))
            return node

    wrapper = ast.parse(WRAPPER).body
    nodes = [Expand().visit(wrapper[0])]
    for node in old_nodes:
        if node.name in changed:
            node = Expand().visit(ast.parse(changed[node.name]).body[0])
        nodes.append(node)
    nodes.extend(Expand().visit(node) for node in wrapper[1:])
    return ast.unparse(ast.fix_missing_locations(ast.Module(body=nodes, type_ignores=[]))) + '\n'


def document():
    nodes = ast.parse(source_program()).body
    names = {n.name: 'f' + str(i) for i, n in enumerate(nodes)}
    signatures = {n.name: ([a.annotation.id for a in n.args.args], n.returns.id) for n in nodes}
    total = total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = Builder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({'name': names[node.name], 'params': [builder.param(v) for v in builder.params],
                          'returns': [builder.returns], 'effects': ['read', 'write', 'trap'],
                          'entry': 'b0', 'blocks': builder.blocks})
    return compact_authoring_cfg({'schema': 'hepta.hia.program.v8',
                                  'module': 'core_admission_result_function_shape', 'functions': functions})


if __name__ == '__main__':
    target = Path(__file__).resolve().parents[1] / 'examples/hia_bootstrap/core_admission_result.hepta'
    target.write_text(render_assembly(document()))
    print(target.name, target.stat().st_size)
