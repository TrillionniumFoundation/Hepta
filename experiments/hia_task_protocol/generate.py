"""Regenerate a HIA task-helper backend for two-field owner state protocols."""
from pathlib import Path
import ast
import runpy
import sys

PROGRAM = r'''
def fragment(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) > 131072 or length(w) < 2097152 or length(o) < 1048576:
        return NO_SPACE
    put(o, 48, 8192)
    put(o, 56, 64)
    d = widen(decode_json(s, w, o))
    if d > 1048576:
        return INVALID
    put(w, 48, 0)
    put(w, 56, 0)
    if shape(w, 0, K_document | K_op | K_serial) != 1:
        return INVALID
    op = action(w, field(w, 0, K_op))
    serial = serial_of(w, field(w, 0, K_serial))
    doc = field(w, 0, K_document)
    if op == 0 or serial > 8192:
        return INVALID
    if shape(w, doc, K_schema | K_module | K_types | K_functions) != 1:
        return INVALID
    schema = field(w, doc, K_schema)
    if eq(w, schema, 'hepta.hia.composite.v1') != 1 and eq(w, schema, 'hepta.hia.composite.v2') != 1:
        return INVALID
    if ident(w, field(w, doc, K_module)) != 1:
        return INVALID
    types = field(w, doc, K_types)
    functions = field(w, doc, K_functions)
    if kind(w, types) != 5 or kind(w, functions) != 5 or count(w, types) > 64 or count(w, functions) > 128:
        return INVALID
    task = NIL
    row = child(w, types)
    while row != NIL:
        if eq(w, field(w, row, K_kind), 'task') == 1:
            if task != NIL:
                return INVALID
            task = row
        row = next_node(w, row)
    if task == NIL:
        return INVALID
    i = 0
    while i < 192:
        put(w, S + i, 0)
        i = i + 8
    put(w, S, serial)
    put(w, S + 16, HEAP)
    put(w, S + 48, op)
    if resolve_task(w, types, functions, task, op) != 1:
        return INVALID
    task_build(s, w)
    if get(w, S + 8) != 0:
        return INVALID
    Q('{"serial":')
    task_number(o, w, get(w, S))
    Q(',"helper":')
    task_render_helper(s, o, w)
    Q('}')
    if get(w, 48) != 0:
        return NO_SPACE
    return get(w, 56)

def serial_of(w:mutbuf, name:u64) -> u64:
    if kind(w, name) != 4 or count(w, name) < 1 or count(w, name) > 4:
        return NIL
    i = 0
    n = 0
    while i < count(w, name):
        c = byte(w, get(w, 88 + name * 56) + i)
        if c < 48 or c > 57 or (i > 0 and n == 0):
            return NIL
        n = n * 10 + c - 48
        i = i + 1
    return n

def named(w:mutbuf, table:u64, name:u64) -> u64:
    if ident(w, name) != 1:
        return NIL
    row = child(w, table)
    found = NIL
    while row != NIL:
        if equal(w, field(w, row, K_name), name) != 0:
            if found != NIL:
                return NIL
            found = row
        row = next_node(w, row)
    return found

def mask(w:mutbuf, list_id:u64) -> u64:
    if kind(w, list_id) != 5 or count(w, list_id) > 4:
        return NIL
    out = 0
    t = child(w, list_id)
    while t != NIL:
        i = effect(w, t)
        if i == 0 or (i & out) != 0:
            return NIL
        out = out | i
        t = next_node(w, t)
    return out

def same_state(w:mutbuf, a:u64, b:u64) -> u64:
    if shape(w, a, K_name | K_args) != 1 or shape(w, b, K_name | K_args) != 1:
        return 0
    if equal(w, field(w, a, K_name), field(w, b, K_name)) != 1:
        return 0
    left = field(w, a, K_args)
    right = field(w, b, K_args)
    if array(w, left, 2) != 1 or array(w, right, 2) != 1:
        return 0
    if equal(w, child(w, left), child(w, right)) != 1:
        return 0
    return equal(w, next_node(w, child(w, left)), next_node(w, child(w, right)))

def pair_parameters(w:mutbuf, type_id:u64) -> u64:
    params = field(w, type_id, K_params)
    if array(w, params, 2) != 1:
        return NIL
    a = child(w, params)
    b = next_node(w, a)
    if ident(w, a) != 1 or ident(w, b) != 1 or equal(w, a, b) == 1:
        return NIL
    return a

def pair_field(w:mutbuf, decl:u64, param:u64) -> u64:
    if shape(w, decl, K_name | K_type) != 1 or ident(w, field(w, decl, K_name)) != 1:
        return 0
    return equal(w, field(w, decl, K_type), param)

def check_pair(w:mutbuf, type_id:u64) -> u64:
    if shape(w, type_id, K_name | K_params | K_kind | K_fields) != 1:
        return 0
    if eq(w, field(w, type_id, K_kind), 'record') != 1:
        return 0
    a = pair_parameters(w, type_id)
    fields = field(w, type_id, K_fields)
    if a == NIL or array(w, fields, 2) != 1:
        return 0
    x = child(w, fields)
    y = next_node(w, x)
    if equal(w, field(w, x, K_name), field(w, y, K_name)) != 0:
        return 0
    return pair_field(w, x, a) & pair_field(w, y, next_node(w, a))

def check_fn(w:mutbuf, fn:u64, state:u64) -> u64:
    if shape(w, fn, K_name | K_params | K_returns | K_effects | K_entry | K_blocks) != 1:
        return 0
    params = field(w, fn, K_params)
    p = child(w, params)
    if array(w, params, 1) != 1 or shape(w, p, K_name | K_type) != 1:
        return 0
    if ident(w, field(w, p, K_name)) != 1:
        return 0
    return same_state(w, state, field(w, p, K_type))

def check_step(w:mutbuf, types:u64, state:u64, result:u64, step:u64, owner:u64, item:u64, scalar:u64) -> u64:
    if shape(w, step, K_name | K_args) != 1:
        return 0
    args = field(w, step, K_args)
    if array(w, args, 2) != 1 or same_state(w, child(w, args), state) != 1:
        return 0
    if equal(w, next_node(w, child(w, args)), result) != 1:
        return 0
    enum = named(w, types, field(w, step, K_name))
    if shape(w, enum, K_name | K_kind | K_params | K_variants) != 1:
        return 0
    if eq(w, field(w, enum, K_kind), 'enum') != 1:
        return 0
    a = pair_parameters(w, enum)
    rows = field(w, enum, K_variants)
    if a == NIL or array(w, rows, 2) != 1:
        return 0
    row = child(w, rows)
    index = 0
    offset = 1
    seen = 0
    put(w, E, 9)
    while row != NIL:
        if shape(w, row, K_name | K_fields) != 1:
            return 0
        members = field(w, row, K_fields)
        if array(w, members, 1) != 1:
            return 0
        variant = field(w, row, K_name)
        if eq(w, variant, 'pending') == 1:
            if pair_field(w, child(w, members), a) != 1:
                return 0
            seen = seen | 1
            put(w, S + 96, offset)
            put(w, E + offset * 8, owner)
            put(w, E + offset * 8 + 8, item)
            offset = offset + 2
        elif eq(w, variant, 'ready') == 1:
            if pair_field(w, child(w, members), next_node(w, a)) != 1:
                return 0
            seen = seen | 2
            put(w, S + 104, offset)
            put(w, S + 112, index)
            put(w, E + offset * 8, scalar)
            offset = offset + 1
        else:
            return 0
        row = next_node(w, row)
        index = index + 1
    return choose(seen == 3, 1, 0)

def resolve_task(w:mutbuf, types:u64, fns:u64, task:u64, op:u64) -> u64:
    if shape(w, task, K_name | K_params | K_kind | K_result | K_state | K_poll | K_cancel) != 1:
        return 0
    if named(w, types, field(w, task, K_name)) != task or array(w, field(w, task, K_params), 0) != 1:
        return 0
    state = field(w, task, K_state)
    result = field(w, task, K_result)
    if shape(w, state, K_name | K_args) != 1 or array(w, field(w, state, K_args), 2) != 1:
        return 0
    if check_pair(w, named(w, types, field(w, state, K_name))) != 1:
        return 0
    first = child(w, field(w, state, K_args))
    owner = primitive_id(w, first)
    item = primitive_id(w, next_node(w, first))
    scalar = primitive_id(w, result)
    if owner != 13 and owner != 16:
        return 0
    if item < 3 or item > 12 or scalar < 3 or scalar > 12:
        return 0
    poll = field(w, task, K_poll)
    cancel = field(w, task, K_cancel)
    p = named(w, fns, poll)
    c = named(w, fns, cancel)
    if p == c or check_fn(w, p, state) != 1 or check_fn(w, c, state) != 1:
        return 0
    if array(w, field(w, p, K_returns), 1) != 1 or array(w, field(w, c, K_returns), 0) != 1:
        return 0
    if check_step(w, types, state, result, child(w, field(w, p, K_returns)), owner, item, scalar) != 1:
        return 0
    pe = mask(w, field(w, p, K_effects))
    ce = mask(w, field(w, c, K_effects))
    if pe > 15 or ce > 15:
        return 0
    effects = 9
    if op == 2:
        effects = effects | pe
    if op == 3:
        effects = effects | ce
    put(w, S + 64, 5)
    put(w, S + 72, 2)
    put(w, S + 80, 1)
    put(w, S + 88, 4)
    put(w, S + 120, poll)
    put(w, S + 128, cancel)
    put(w, S + 136, effects)
    put(w, T, 7)
    put(w, T + 8, 13)
    put(w, T + 16, owner)
    put(w, T + 24, item)
    put(w, T + 32, scalar)
    put(w, U, owner)
    put(w, U + 8, item)
    put(w, R, scalar)
    return 1

def task_source_name(s:readbuf, o:mutbuf, w:mutbuf, node:u64) -> u64:
    append_byte(o, w, 34)
    i = 0
    while i < count(w, node):
        append_byte(o, w, byte(w, get(w, 88 + node * 56) + i))
        i = i + 1
    append_byte(o, w, 34)
    return 0
'''


# JSON object keys in the same order as the Core canonical encoding.
CANONICAL = r'''
def render_helper(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    emit_text(o, w, '{"blocks":[')
    render_block(s, o, w, B)
    index = 2
    while index < get(w, S + 40):
        append_byte(o, w, 44)
        render_block(s, o, w, B + index * 128)
        index = index + 1
    append_byte(o, w, 44)
    render_block(s, o, w, B + 128)
    emit_text(o, w, '],"effects":')
    render_effects(o, w, get(w, S + 136))
    emit_text(o, w, ',"entry":')
    generated(o, w, get(w, B))
    emit_text(o, w, ',"name":')
    generated(o, w, get(w, S + 56))
    emit_text(o, w, ',"params":')
    render_params(o, w, get(w, B + 8), T, get(w, S + 64))
    emit_text(o, w, ',"returns":')
    operation = get(w, S + 48)
    if operation == 4:
        render_types(o, w, R, get(w, S + 80))
    elif operation == 5:
        render_types(o, w, 0, 0)
    else:
        render_types(o, w, T, get(w, S + 64))
    emit_text(o, w, '}')
    return 0

def render_block(s:readbuf, o:mutbuf, w:mutbuf, at:u64) -> u64:
    emit_text(o, w, '{"id":')
    generated(o, w, get(w, at))
    emit_text(o, w, ',"ops":[')
    op = get(w, at + 32)
    previous = 0
    while op != 0:
        if previous != 0:
            append_byte(o, w, 44)
        render_instruction(s, o, w, op)
        previous = 1
        op = get(w, op + 56)
    emit_text(o, w, '],"params":')
    render_params(o, w, get(w, at + 8), get(w, at + 16), get(w, at + 24))
    emit_text(o, w, ',"term":')
    render_term(o, w, at)
    append_byte(o, w, 125)
    return 0

def render_instruction(s:readbuf, o:mutbuf, w:mutbuf, at:u64) -> u64:
    code = get(w, at)
    emit_text(o, w, '{"args":')
    render_names(o, w, get(w, at + 8), get(w, at + 16))
    emit_text(o, w, ',"attrs":{')
    if code == 1:
        emit_text(o, w, '"value":')
        typ = get(w, get(w, at + 32))
        if typ == 1:
            emit_text(o, w, 'false')
        elif typ == 2:
            emit_text(o, w, 'null')
        else:
            number(o, w, get(w, at + 48))
    if code == 6:
        emit_text(o, w, '"function":')
        source_name(s, o, w, get(w, at + 48))
    emit_text(o, w, '},"op":"')
    instruction_name(o, w, code)
    emit_text(o, w, '","out":')
    render_params(o, w, get(w, at + 24), get(w, at + 32), get(w, at + 40))
    emit_text(o, w, '}')
    return 0

def render_edge(o:mutbuf, w:mutbuf, target:u64, args:u64, count:u64) -> u64:
    emit_text(o, w, '{"args":')
    render_names(o, w, args, count)
    emit_text(o, w, ',"target":')
    generated(o, w, get(w, target))
    append_byte(o, w, 125)
    return 0

def render_term(o:mutbuf, w:mutbuf, at:u64) -> u64:
    kind = get(w, at + 48)
    if kind == 1:
        emit_text(o, w, '{"op":"ret","values":')
        render_names(o, w, get(w, at + 56), get(w, at + 64))
        append_byte(o, w, 125)
    elif kind == 2:
        emit_text(o, w, '{"code":"user","op":"trap"}')
    else:
        emit_text(o, w, '{"cond":')
        generated(o, w, get(w, at + 56))
        emit_text(o, w, ',"else":')
        render_edge(o, w, get(w, at + 96), get(w, at + 104), get(w, at + 112))
        emit_text(o, w, ',"op":"branch","then":')
        render_edge(o, w, get(w, at + 72), get(w, at + 80), get(w, at + 88))
        append_byte(o, w, 125)
    return 0
'''


def generate(root, record, *, body=None, extra_keys=(), extra_constants=None,
             module='selfhost_exec', canonical=False):
    sys.path[:0] = [str(root/'experiments/hia_a64_self'),str(root)]
    from author import source
    from tools import generate_hia_task_helpers as task, generate_hia_core_json_frontend as core
    from hashlib import sha256
    if sha256(record.read_bytes()).hexdigest() != 'a29a07dd44228568e62c4a532a8b410879e679f15ef8db31637586874a1ad984':
        raise ValueError("unexpected record generator")
    borrowed = runpy.run_path(str(record))['BODY']
    common = borrowed[borrowed.index('def array('):borrowed.index('def find_field(')]
    # The JSON decoder owns the first MiB. The task builder owns the second.
    constants = dict(task.CONSTANTS)
    for k in ('S','T','U','R','E','B','HEAP'):
        constants[k] += 1 << 20
    constants['NIL'] = 2**64-1
    if extra_constants:
        constants.update(extra_constants)
    original, original_body = task.CONSTANTS, task.BODY
    try:
        task.CONSTANTS = constants
        if canonical:
            effect = task.BODY[task.BODY.index('def render_effects('):task.BODY.index('def render_block(')]
            task.BODY = task.BODY[:task.BODY.index('def render_helper(')] + effect + CANONICAL
        nodes = ast.parse(task.source_program()).body
    finally:
        task.CONSTANTS, task.BODY = original, original_body
    selected = {}
    keep = False
    for node in nodes:
        if node.name == 'refuse':
            keep = True
        if node.name == 'render_term':
            keep = False
            selected[node.name] = node
        elif keep or node.name in ('type_name','instruction_name'):
            if node.name not in ('append_byte','emit','source_name'):
                selected[node.name] = node

    class Prefix(ast.NodeTransformer):
        def visit_Call(self, node):
            node = self.generic_visit(node)
            if node.func.id in selected or node.func.id == 'source_name':
                node.func.id = 'task_' + node.func.id
            return node

    generated = []
    for name,node in selected.items():
        node.name = 'task_'+name
        generated.append(ast.unparse(Prefix().visit(node)))
    keys = ('types','fields','kind','variants','poll','cancel','state','result','document','serial')
    text = (PROGRAM if body is None else body) + common
    ids = [('primitive_id',enumerate(task.PRIMITIVES,1)),
           ('effect',zip((1,2,4,8),('alloc','read','write','trap'))),
           ('action',enumerate(('start','poll','cancel','join','close'),1))]
    for name,table in ids:
        text += f'\ndef {name}(w:mutbuf, node:u64) -> u64:\n'
        for code,key in table:
            text += f'    if eq(w, node, {key!r}) == 1:\n        return {code}\n'
        text += '    return 0\n'

    class Literals(ast.NodeTransformer):
        def visit_Expr(self, node):
            call = node.value
            if isinstance(call, ast.Call) and call.func.id == 'Q' and len(call.args[0].value) > 24:
                v = call.args[0].value
                return [self.visit(ast.parse('Q('+repr(v[i:i+24])+')').body[0])
                        for i in range(0, len(v), 24)]
            return self.generic_visit(node)

        def visit_Call(self, node):
            if node.func.id in ('eq','match_prefix','Q'):
                if node.func.id == 'Q':
                    node.func.id = 'emit'
                    node.args[:0] = [ast.Name('o',ast.Load()),ast.Name('w',ast.Load())]
                if node.func.id == 'eq':
                    node.func.id = 'text_is'
                node.args[-1:] = [ast.Constant(v) for v in core.packed(node.args[-1].value)]
            return self.generic_visit(node)

        def visit_Name(self, node):
            return ast.Constant(constants[node.id]) if node.id in constants else node

    frontend = ast.unparse(ast.fix_missing_locations(Literals().visit(ast.parse(text))))
    frontend += '\n' + core.FRONTEND[core.FRONTEND.index('def kind('):]
    frontend += '\n' + '\n'.join(generated)
    base = core.KEYS
    try:
        core.KEYS = tuple(dict.fromkeys(base + keys + tuple(extra_keys)))
        program = core.source_program(frontend_text=frontend)
    finally:
        core.KEYS = base
    return source(text=program, module=module)


if __name__ == '__main__':
    sys.stdout.buffer.write(generate(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(),
                                     canonical=True))
