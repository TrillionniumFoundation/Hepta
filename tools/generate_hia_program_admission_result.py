"""Author explicit primitive-program result ABI using retained HIA policies.

The complete existing program-shape refusal order is retained. Function checks
reuse the already-instrumented function author and its unchanged binary record.
Only the native outer branch adds original function identity and ordinal.
"""
from __future__ import annotations
import ast
from pathlib import Path
from hepta.hia_agent_assembly import render_assembly
from hepta import hia_core_admission_result as function_result
from hepta import hia_core_diagnostic_protocol as retained_diagnostic
from hepta import hia_program_admission_result as result
from tools import generate_hia_core_admission_result as function_author
from tools import generate_hia_program_shape as program_author
from tools.generate_hia_core_json_frontend import KEYS, packed
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions

WRAPPER = r'''
def program_result(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(o) < 128 + PROGRAM_BYTES or length(w) < 128:
        return ABI
    at = 16
    while at < OUTER_BYTES:
        pset(o, at, 0)
        at = at + 8
    at = 0
    while at < FUNCTION_BYTES:
        dset(o, at, 0)
        at = at + 8
    pset(o, 16, RESULT_MAGIC)
    pset(o, 24, 1)
    pset(o, 32, 2)
    pset(o, 56, length(s))
    pset(o, 72, pget(o, 0))
    pset(o, 80, pget(o, 8))
    dset(o, 0, pget(o, 0))
    dset(o, 8, pget(o, 8))
    dset(o, 16, RESULT_MAGIC)
    dset(o, 24, 1)
    dset(o, 32, 1)
    dset(o, 56, length(s))
    dset(o, 72, pget(o, 0))
    dset(o, 80, pget(o, 8))
    if length(s) > 8388608:
        record(w, o, LIMIT, F_BYTE_LIMIT, 0, 0, NONE, 0)
        p_record(o, LIMIT, P_JSON_SCAN)
        return LIMIT
    bound = (length(s) + 1) >> 1
    bound = bound + 1
    if bound > 262144:
        bound = 262144
    slots = 2
    while slots < bound * 4:
        slots = slots * 2
    # Include the original diagnostic region retained by the shared allocator.
    diagnostic_state = RETAINED_TABLE_BYTES + bound * 8 + RETAINED_TRAILER_BYTES
    required_state = 128 + slots * 24 + 4096 * 40 + diagnostic_state + PROGRAM_BYTES
    required_arena = 64 + bound * 56 + length(s)
    if required_arena < 128 + 65 * 32:
        required_arena = 128 + 65 * 32
    if length(o) < required_state or length(w) < required_arena:
        return ABI
    status = widen(program_shape(s, o, w))
    if status == 4294967295:
        record(w, o, status, F_JSON_SYNTAX, 0, 0, NONE, get(w, 32))
        p_record(o, status, P_JSON_SCAN)
    if status == LIMIT:
        record(w, o, status, F_STRUCTURAL_LIMIT, 0, 0, NONE, 0)
        p_record(o, status, P_JSON_SCAN)
    if status == 4294967292:
        record(w, o, status, F_JSON_DUPLICATE, 0, 0, NONE, 0)
        p_record(o, status, P_JSON_SCAN)
    pset(o, 40, status)
    return status

def pget(o:mutbuf, offset:u64) -> u64:
    return get(o, length(o) - PROGRAM_BYTES + offset)

def pset(o:mutbuf, offset:u64, value:u64) -> u64:
    put(o, length(o) - PROGRAM_BYTES + offset, value)
    return 0

def p_record(o:mutbuf, status:u64, reason:u64) -> u64:
    if pget(o, 48) != 0:
        return status
    pset(o, 40, status)
    pset(o, 48, reason)
    return status

def p_name(w:mutbuf, o:mutbuf, name:u64) -> u64:
    pset(o, 112, get(w, 64 + name * 56 + 24))
    pset(o, 120, count(w, name))
    return 0

def p_function_refusal(w:mutbuf, o:mutbuf, fn:u64, index:u64, status:u64) -> u64:
    p_record(o, status, P_FUNCTION_SHAPE)
    pset(o, 96, index)
    if dget(o, 88) != 0:
        pset(o, 88, 2)
    else:
        name = field(w, fn, K_name)
        if kind(w, name) == 4:
            pset(o, 88, 1)
            p_name(w, o, name)
    return status

def p_previous_function(w:mutbuf, functions:u64, previous:u64) -> u64:
    node = child(w, functions)
    index = 0
    while node != NONE:
        if node == previous:
            return index
        node = next_node(w, node)
        index = index + 1
    return NONE

def export_names(w:mutbuf, o:mutbuf, array:u64) -> u64:
    if kind(w, array) != 5:
        p_record(o, FORMAT, P_EXPORTS_LIST)
        return FORMAT
    item = child(w, array)
    while item != NONE:
        if identifier(w, item) == 0:
            p_record(o, NAME, P_EXPORT_IDENTIFIER)
            return NAME
        item = next_node(w, item)
    return 0
'''

def _once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('retained program result hook changed: ' + old)
    return text.replace(old, new, 1)

def _program_author():
    text = program_author.PROGRAM

    def edit(old, new):
        nonlocal text
        text = _once(text, old, new)

    def refusal(predicate, status, reason):
        indent = ' ' * (len(predicate) - len(predicate.lstrip()) + 4)
        edit(predicate + '\n' + indent + 'return ' + status,
             predicate + '\n' + indent + f'p_record(o, {status}, P_{reason})\n'
             + indent + 'return ' + status)

    edit('if length(o) < base + 4096 * 40:', 'if length(o) < base + 4096 * 40 + PROGRAM_BYTES:')
    edit('    if shape(w, 0, fields) == 0:\n        return FORMAT',
         '    if shape(w, 0, fields) == 0:\n'
         '        pset(o, 128, choose(exports != NONE, 1, 0))\n'
         '        p_record(o, FORMAT, P_PROGRAM_FIELDS)\n        return FORMAT')
    refusal('    if version == 0:', 'SCHEMA_ERROR', 'PROGRAM_SCHEMA')
    edit('    if identifier(w, field(w, 0, K_module)) == 0:',
         '    pset(o, 136, version)\n'
         '    flags = choose(version >= 7, 1, 0) | choose(version >= 8, 2, 0)\n'
         '    pset(o, 144, flags)\n    dset(o, 64, flags)\n'
         '    if identifier(w, field(w, 0, K_module)) == 0:')
    refusal('    if identifier(w, field(w, 0, K_module)) == 0:', 'NAME', 'MODULE_IDENTIFIER')
    refusal('    if kind(w, functions) != 5 or count(w, functions) == 0 or count(w, functions) > 1024:',
            'FORMAT', 'FUNCTION_INVENTORY')
    edit('        status = check_function(w, o, fn, flags)\n        if status != 0:\n            return status',
         '        status = check_function(w, o, fn, flags)\n        if status != 0:\n'
         '            p_function_refusal(w, o, fn, index - 1, status)\n            return status')
    edit('        if symbol(w, o, field(w, fn, K_name), 1, 1, fn) != NONE:\n            return NAME',
         '        previous_fn = symbol(w, o, field(w, fn, K_name), 1, 1, fn)\n'
         '        if previous_fn != NONE:\n'
         '            p_record(o, NAME, P_FUNCTION_DUPLICATE)\n            pset(o, 88, 3)\n'
         '            pset(o, 96, index - 1)\n'
         '            pset(o, 104, p_previous_function(w, functions, previous_fn))\n'
         '            p_name(w, o, field(w, fn, K_name))\n            return NAME')
    edit('        status = names(w, exports)', '        status = export_names(w, o, exports)')
    refusal('            if symbol(w, o, item, 2, 1, 0) != NONE:', 'NAME', 'EXPORT_DUPLICATE')
    refusal('            if fn == NONE:', 'CALL_ERROR', 'EXPORT_MISSING')
    refusal('                if type_id(w, field(w, parameter, K_type)) > 12:', 'EXPORT_TYPE', 'EXPORT_RESOURCE_TYPE')
    refusal('                if type_id(w, result) > 12:', 'EXPORT_TYPE', 'EXPORT_RESOURCE_TYPE')
    return text

def source_program():
    nodes = ast.parse(function_author.source_program()).body
    retained = next(n for n in nodes if n.name == 'function_shape')
    cut = next(i for i, node in enumerate(retained.body)
               if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
               and node.targets[0].id == 'fields')

    class FunctionRoot(ast.NodeTransformer):
        def visit_Call(self, node):
            node = self.generic_visit(node)
            if (isinstance(node.func, ast.Name) and node.func.id in {'field', 'shape'}
                    and isinstance(node.args[1], ast.Constant) and node.args[1].value == 0):
                node.args[1] = ast.Name(id='fn', ctx=ast.Load())
            return node

    body = FunctionRoot().visit(ast.Module(body=retained.body[cut:], type_ignores=[])).body
    header = ast.parse('''def check_function(w:mutbuf, o:mutbuf, fn:u64, flags:u64) -> u64:
    base = get(o, 32)
    put(o, 8, 4)
    put(o, 24, 0)
''').body[0]
    header.body += body
    helpers = [n for n in nodes if n.name not in ('admission_result', 'function_shape')]
    symbol = next(n for n in helpers if n.name == 'symbol')
    # Same retained program namespace transformation, including high-bit fold.
    symbol.body[:1] = ast.parse(
        'namespace = namespace + get(o, 96)\nhash_value = namespace ^ (namespace >> 32)').body
    constants = {
        **program_author.ERRORS, **{'K_' + name: 1 << i for i, name in enumerate(KEYS)},
        'ABI': result.ABI, 'LIMIT': 0xfffffffe,
        'RETAINED_TABLE_BYTES': retained_diagnostic.TABLE_CAPACITY,
        'RETAINED_TRAILER_BYTES': retained_diagnostic.TRAILER_BYTES,
        'PROGRAM_BYTES': result.TRAILER_BYTES, 'OUTER_BYTES': result.OUTER_BYTES,
        'FUNCTION_BYTES': function_result.TRAILER_BYTES, 'RESULT_MAGIC': result.MAGIC,
        **{'P_' + name: value for name, value in result.REASONS.items()},
        **{'F_' + name: value for name, value in function_result.REASONS.items()},
    }

    class Expand(ast.NodeTransformer):
        def visit_Name(self, node):
            if node.id in constants:
                return ast.copy_location(ast.Constant(constants[node.id]), node)
            return node

    wrapper = Expand().visit(ast.parse(WRAPPER)).body
    program = Expand().visit(ast.parse(_program_author())).body
    schema = next(n for n in ast.parse(program_author.source_program()).body
                  if n.name == 'schema_version')
    all_nodes = [wrapper[0], *program, header, *helpers, *wrapper[1:], schema]
    return ast.unparse(ast.fix_missing_locations(
        ast.Module(body=all_nodes, type_ignores=[]))) + '\n'

def document():
    nodes = ast.parse(source_program()).body
    names = {node.name: 'f' + str(i) for i, node in enumerate(nodes)}
    signatures = {n.name: ([a.annotation.id for a in n.args.args], n.returns.id)
                  for n in nodes}
    total = total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = Builder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({
            'name': names[node.name], 'params': [builder.param(v) for v in builder.params],
            'returns': [builder.returns], 'effects': ['read', 'write', 'trap'],
            'entry': 'b0', 'blocks': builder.blocks})
    return compact_authoring_cfg({
        'schema': 'hepta.hia.program.v8',
        'module': 'core_admission_result_program_structure', 'functions': functions})

if __name__ == '__main__':
    target = Path(__file__).resolve().parents[1] / 'examples/hia_bootstrap/program_admission_result.hepta'
    target.write_text(render_assembly(document()))
    print(target.name, target.stat().st_size)

