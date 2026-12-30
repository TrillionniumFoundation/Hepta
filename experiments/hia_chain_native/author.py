"""Author the chain/task composite v2 profile as an ordinary HIA lowering kernel."""
from hashlib import sha256
from pathlib import Path
import argparse
import runpy
import sys


# The decoder uses the first MiB, the task builder the second. Keep the
# per-function tables, helper counter snapshots and layouts in the third.
TABLES = dict(HEADER=1048576, FRESH=1048576, BOOL=1, U8=7, U32=9, OWNER=13,
              READ=14, MUT=15, CHAIN=16, RECORD=64, PAIR=65, FRAME=66, STEP=67, TASK=68,
              NAMES=2097152, ACTIVE=2097160, SERIAL=2097168, BLOCKS=2097176, FIRST=2097184,
              NFIELDS=2097192, NVAR=2097200, TOTAL=2097208, TASK_DECL=2097216,
              STEP_DECL=2097224, RESULT_DECL=2097232, FRAME_DECL=2097240,
              NFRAME=2097248, NHELP=2097256, RETURNS=2097264, NEXPORTS=2097272,
              FIELDS=2097408, VARIANTS=2097664, CARRY=2097920, FRAME_TYPES=2098432,
              HELPERS=2098688, EXPORTS=2098944, DEFS=2101248)

BODY = r'''
def lower(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) > 131072 or length(w) < 2150400 or length(o) < 1048576:
        return NO_SPACE
    put(o, 48, 8192)
    put(o, 56, 64)
    decoded = widen(decode_json(s, w, o))
    if decoded >= 4294967292:
        return INVALID
    if decoded > HEADER:
        return NO_SPACE
    put(w, 48, 0)
    put(w, 56, 0)
    put(w, SERIAL, 0)
    put(w, NHELP, 0)
    put(w, NEXPORTS, 0)
    if shape(w, 0, K_schema | K_module | K_types | K_functions) != 1:
        return INVALID
    if eq(w, field(w, 0, K_schema), 'hepta.hia.composite.v2') != 1:
        return INVALID
    module = field(w, 0, K_module)
    functions = field(w, 0, K_functions)
    if ident(w, module) != 1 or kind(w, functions) != 5 or count(w, functions) > 24:
        return INVALID
    if declaration(w, field(w, 0, K_types), functions) != 1:
        return INVALID
    f = child(w, functions)
    while f != NIL:
        name = field(w, f, K_name)
        if named(w, functions, name) != f or mask(w, field(w, f, K_effects)) > 15:
            return INVALID
        if external(w, f) == 1:
            export_name(w, name)
        f = next_node(w, f)
    Q('{"exports":[')
    i = 0
    while i < get(w, NEXPORTS):
        if i != 0:
            Q(',')
        string(o, w, get(w, EXPORTS + i * 8))
        i = i + 1
    Q('],"functions":[')
    f = child(w, functions)
    while f != NIL:
        if lower_function(s, o, w, f) != 1:
            return INVALID
        f = next_node(w, f)
        if f != NIL:
            Q(',')
    i = 0
    while i < get(w, NHELP):
        at = HELPERS + i * 24
        if build_helper(s, w, get(w, at), get(w, at + 8)) != 1 or get(w, S) != get(w, at + 16):
            return INVALID
        Q(',')
        task_render_helper(s, o, w)
        i = i + 1
    Q('],"module":')
    string(o, w, module)
    Q(',"schema":"hepta.hia.program.v7"}')
    if get(w, SERIAL) > 8192 or get(w, 48) != 0:
        return NO_SPACE
    return get(w, 56)

def external(w:mutbuf, fn:u64) -> u64:
    item = child(w, field(w, fn, K_params))
    while item != NIL:
        t = primitive_id(w, field(w, item, K_type))
        if t == 0 or t >= OWNER:
            return 0
        item = next_node(w, item)
    item = child(w, field(w, fn, K_returns))
    while item != NIL:
        t = primitive_id(w, item)
        if t == 0 or t >= OWNER:
            return 0
        item = next_node(w, item)
    return 1

def before(w:mutbuf, left:u64, right:u64) -> u64:
    i = 0
    while i < count(w, left) and i < count(w, right):
        x = byte(w, get(w, 88 + left * 56) + i)
        y = byte(w, get(w, 88 + right * 56) + i)
        if x != y:
            return choose(x < y, 1, 0)
        i = i + 1
    return choose(i == count(w, left), 1, 0)

def export_name(w:mutbuf, name:u64) -> u64:
    index = get(w, NEXPORTS)
    put(w, NEXPORTS, index + 1)
    while index > 0:
        previous = get(w, EXPORTS + index * 8 - 8)
        if before(w, name, previous) == 0:
            put(w, EXPORTS + index * 8, name)
            return 1
        put(w, EXPORTS + index * 8, previous)
        index = index - 1
    put(w, EXPORTS, name)
    return 1

def lower_function(s:readbuf, o:mutbuf, w:mutbuf, fn:u64) -> u64:
    put(w, NAMES, 0)
    put(w, RETURNS, field(w, fn, K_returns))
    if signature(w, fn) != 1:
        return 0
    Q('{"blocks":[')
    block = child(w, get(w, BLOCKS))
    while block != NIL:
        if lower_block(s, o, w, block) != 1 or get(w, SERIAL) > 8192:
            return 0
        block = next_node(w, block)
        if block != NIL:
            Q(',')
    Q('],"effects":')
    render_fragment(s, o, w, field(w, fn, K_effects))
    Q(',"entry":')
    string(o, w, field(w, fn, K_entry))
    Q(',"name":')
    string(o, w, field(w, fn, K_name))
    Q(',"params":[')
    param = child(w, field(w, fn, K_params))
    while param != NIL:
        at = lookup(w, field(w, param, K_name))
        if at == 0:
            return 0
        flatten(o, w, at, 1)
        param = next_node(w, param)
        if param != NIL:
            Q(',')
    Q('],"returns":[')
    ret = child(w, get(w, RETURNS))
    while ret != NIL:
        t = type_of(w, ret)
        i = 0
        while i < width(w, t):
            if i != 0:
                Q(',')
            type_name(o, w, member(w, t, i))
            i = i + 1
        ret = next_node(w, ret)
        if ret != NIL:
            Q(',')
    Q(']}')
    return 1
'''


LAYOUT = r'''
def declaration(w:mutbuf, types:u64, functions:u64) -> u64:
    if kind(w, types) != 5 or count(w, types) < 3 or count(w, types) > 5:
        return 0
    task = NIL
    row = child(w, types)
    while row != NIL:
        name = field(w, row, K_name)
        if named(w, types, name) != row or primitive_id(w, name) != 0:
            return 0
        param = child(w, field(w, row, K_params))
        while param != NIL:
            if ident(w, param) != 1 or primitive_id(w, param) != 0 or equal(w, name, param) == 1:
                return 0
            param = next_node(w, param)
        if eq(w, field(w, row, K_kind), 'task') == 1:
            if task != NIL:
                return 0
            task = row
        row = next_node(w, row)
    if task == NIL or resolve_task(w, types, functions, task, 1) != 1 or get(w, U) != CHAIN:
        return 0
    put(w, TASK_DECL, task)
    pair = named(w, types, field(w, field(w, task, K_state), K_name))
    poll = named(w, functions, field(w, task, K_poll))
    step = named(w, types, field(w, child(w, field(w, poll, K_returns)), K_name))
    put(w, STEP_DECL, step)
    put(w, RESULT_DECL, NIL)
    put(w, FRAME_DECL, NIL)
    row = child(w, types)
    while row != NIL:
        if row != task and row != pair and row != step:
            kind_ref = field(w, row, K_kind)
            if eq(w, kind_ref, 'record') == 1:
                if get(w, FRAME_DECL) != NIL or check_frame(w, row) != 1:
                    return 0
                put(w, FRAME_DECL, row)
            elif eq(w, kind_ref, 'enum') == 1:
                if get(w, RESULT_DECL) != NIL or check_result(w, row) != 1:
                    return 0
                put(w, RESULT_DECL, row)
            else:
                return 0
        row = next_node(w, row)
    return 1

def check_frame(w:mutbuf, row:u64) -> u64:
    if shape(w, row, K_name | K_fields | K_kind | K_params) != 1 or array(w, field(w, row, K_params), 0) != 1:
        return 0
    fields = field(w, row, K_fields)
    if kind(w, fields) != 5 or count(w, fields) > 6:
        return 0
    put(w, NFRAME, count(w, fields))
    i = 0
    item = child(w, fields)
    owned = 0
    while item != NIL:
        if shape(w, item, K_name | K_type) != 1 or named(w, fields, field(w, item, K_name)) != item:
            return 0
        t = primitive_id(w, field(w, item, K_type))
        if t == 0:
            return 0
        if t == OWNER or t == CHAIN:
            owned = 1
        put(w, FRAME_TYPES + i * 8, t)
        i = i + 1
        item = next_node(w, item)
    return owned

def check_result(w:mutbuf, row:u64) -> u64:
    if shape(w, row, K_name | K_kind | K_params | K_variants) != 1:
        return 0
    param = pair_parameters(w, row)
    choices = field(w, row, K_variants)
    if param == NIL or array(w, choices, 2) != 1:
        return 0
    put(w, NFIELDS, 3)
    put(w, NVAR, 2)
    put(w, FIELDS + 8, U32)
    item = child(w, choices)
    i = 0
    while item != NIL:
        label = field(w, item, K_name)
        fields = field(w, item, K_fields)
        if shape(w, item, K_name | K_fields) != 1 or named(w, choices, label) != item:
            return 0
        if array(w, fields, 1) != 1 or pair_field(w, child(w, fields), param) != 1:
            return 0
        at = VARIANTS + i * 32
        put(w, at, label)
        put(w, at + 8, i + 1)
        put(w, at + 16, 1)
        put(w, at + 24, i)
        put(w, FIELDS + (i + 1) * 24 + 8, CHAIN)
        i = i + 1
        param = next_node(w, param)
        item = next_node(w, item)
    return 1

def type_of(w:mutbuf, ref:u64) -> u64:
    task = get(w, TASK_DECL)
    if kind(w, ref) == 4:
        if equal(w, ref, field(w, task, K_name)) == 1:
            return TASK
        if equal(w, ref, field(w, get(w, FRAME_DECL), K_name)) == 1:
            return FRAME
        return primitive_id(w, ref)
    if shape(w, ref, K_name | K_args) != 1 or array(w, field(w, ref, K_args), 2) != 1:
        return 0
    state = field(w, task, K_state)
    if same_state(w, ref, state) == 1:
        return PAIR
    first = child(w, field(w, ref, K_args))
    second = next_node(w, first)
    name = field(w, ref, K_name)
    if equal(w, name, field(w, get(w, STEP_DECL), K_name)) == 1:
        if same_state(w, first, state) == 1 and equal(w, second, field(w, task, K_result)) == 1:
            return STEP
    if equal(w, name, field(w, get(w, RESULT_DECL), K_name)) == 1:
        if primitive_id(w, first) == CHAIN and primitive_id(w, second) == CHAIN:
            return RECORD
    return 0

def width(w:mutbuf, t:u64) -> u64:
    if t == TASK:
        return 5
    if t == STEP:
        return 4
    if t == RECORD:
        return 3
    if t == PAIR:
        return 2
    if t == FRAME:
        return get(w, NFRAME)
    return 1

def member(w:mutbuf, t:u64, i:u64) -> u64:
    if t == TASK:
        return get(w, T + i * 8)
    if t == STEP:
        return get(w, E + i * 8)
    if t == RECORD:
        return get(w, FIELDS + i * 24 + 8)
    if t == PAIR:
        return get(w, U + i * 8)
    if t == FRAME:
        return get(w, FRAME_TYPES + i * 8)
    return t

def type_name(o:mutbuf, w:mutbuf, t:u64) -> u64:
    append_byte(o, w, 34)
    task_type_name(o, w, t)
    append_byte(o, w, 34)
    return 0

def flatten(o:mutbuf, w:mutbuf, at:u64, declaration:u64) -> u64:
    t = get(w, at + 8)
    i = 0
    while i < width(w, t):
        if i != 0:
            Q(',')
        if declaration == 1:
            Q('{"name":')
        if t < RECORD:
            string(o, w, get(w, at + 32))
        else:
            string(o, w, get(w, at + 40 + i * 8))
        if declaration == 1:
            Q(',"type":')
            type_name(o, w, member(w, t, i))
            Q('}')
        i = i + 1
    return 1
'''


OPS = r'''
def instruction(s:readbuf, o:mutbuf, w:mutbuf, ins:u64) -> u64:
    if shape(w, ins, K_op | K_args | K_out | K_attrs) != 1:
        return 0
    op = field(w, ins, K_op)
    args = field(w, ins, K_args)
    out = field(w, ins, K_out)
    attrs = field(w, ins, K_attrs)
    if kind(w, args) != 5 or kind(w, out) != 5 or kind(w, attrs) != 6:
        return 0
    if allowed(w, op) == 1:
        return primitive_op(s, o, w, ins)
    if eq(w, op, 'call') == 1:
        if shape(w, attrs, K_function) != 1:
            return 0
        return lower_call(o, w, field(w, attrs, K_function), args, out)
    if eq(w, op, 'enum.make') == 1:
        if shape(w, attrs, K_variant) != 1 or count(w, out) != 1 or count(w, args) != 1:
            return 0
        return make_enum(o, w, field(w, attrs, K_variant), child(w, args), child(w, out))
    if shape(w, attrs, 0) != 1:
        return 0
    if eq(w, op, 'record.make') == 1:
        if count(w, out) != 1:
            return 0
        return make_record(w, args, child(w, out))
    if count(w, args) != 1:
        return 0
    src = value(w, child(w, args))
    if src == 0:
        return 0
    t = get(w, src + 8)
    if eq(w, op, 'record.unpack') == 1:
        if (t != PAIR and t != FRAME) or count(w, out) != width(w, t):
            return 0
        i = 0
        item = child(w, out)
        while item != NIL:
            dst = bind(w, item, member(w, t, i))
            if dst == 0:
                return 0
            put(w, dst + 32, get(w, src + 40 + i * 8))
            item = next_node(w, item)
            i = i + 1
        consume(w, src)
        return 1
    if eq(w, op, 'enum.tag') == 1:
        if (t != STEP and t != RECORD) or count(w, out) != 1:
            return 0
        dst = bind(w, child(w, out), U32)
        if dst == 0:
            return 0
        put(w, dst + 32, get(w, src + 40))
        return 1
    return lower_task(s, o, w, op, src, out)

def lower_call(o:mutbuf, w:mutbuf, name:u64, args:u64, out:u64) -> u64:
    fn = named(w, field(w, 0, K_functions), name)
    params = field(w, fn, K_params)
    returns = field(w, fn, K_returns)
    if fn == NIL or array(w, params, count(w, args)) != 1 or array(w, returns, count(w, out)) != 1:
        return 0
    separate(o, w)
    Q('{"args":[')
    arg = child(w, args)
    param = child(w, params)
    while arg != NIL:
        at = value(w, arg)
        t = type_of(w, field(w, param, K_type))
        if at == 0 or get(w, at + 8) != t or t == READ or t == MUT or t == FRAME:
            return 0
        flatten(o, w, at, 0)
        consume(w, at)
        arg = next_node(w, arg)
        param = next_node(w, param)
        if arg != NIL:
            Q(',')
    Q('],"attrs":{"function":')
    string(o, w, name)
    Q('},"op":"call","out":[')
    item = child(w, out)
    ret = child(w, returns)
    while item != NIL:
        t = type_of(w, ret)
        dst = bind(w, item, t)
        if dst == 0:
            return 0
        if t >= RECORD:
            fresh_fields(w, dst, t)
        flatten(o, w, dst, 1)
        item = next_node(w, item)
        ret = next_node(w, ret)
        if item != NIL:
            Q(',')
    Q(']}')
    return 1

def fresh_fields(w:mutbuf, dst:u64, t:u64) -> u64:
    i = 0
    while i < width(w, t):
        put(w, dst + 40 + i * 8, fresh(w))
        i = i + 1
    return 1

def make_record(w:mutbuf, args:u64, param:u64) -> u64:
    t = type_of(w, field(w, param, K_type))
    if (t != PAIR and t != FRAME) or count(w, args) != width(w, t):
        return 0
    dst = bind(w, param, t)
    if dst == 0:
        return 0
    i = 0
    arg = child(w, args)
    while arg != NIL:
        at = value(w, arg)
        if at == 0 or get(w, at + 8) != member(w, t, i):
            return 0
        consume(w, at)
        put(w, dst + 40 + i * 8, get(w, at + 32))
        arg = next_node(w, arg)
        i = i + 1
    return 1

def make_enum(o:mutbuf, w:mutbuf, label:u64, arg:u64, param:u64) -> u64:
    src = value(w, arg)
    t = type_of(w, field(w, param, K_type))
    if src == 0 or (t != RECORD and t != STEP):
        return 0
    start = 0
    tag = 0
    expected = CHAIN
    if t == RECORD:
        chosen = variant(w, label)
        if chosen == 0:
            return 0
        start = get(w, chosen + 8)
        tag = get(w, chosen + 24)
    elif eq(w, label, 'pending') == 1:
        start = get(w, S + 96)
        tag = 1 - get(w, S + 112)
        expected = PAIR
    elif eq(w, label, 'ready') == 1:
        start = get(w, S + 104)
        tag = get(w, S + 112)
        expected = get(w, R)
    else:
        return 0
    if get(w, src + 8) != expected:
        return 0
    dst = bind(w, param, t)
    if dst == 0:
        return 0
    put(w, dst + 40, literal(o, w, U32, tag))
    i = 1
    while i < width(w, t):
        part = 0
        if i >= start and i < start + width(w, expected):
            if expected == PAIR:
                part = get(w, src + 40 + (i - start) * 8)
            else:
                part = get(w, src + 32)
        else:
            part = zero_value(o, w, member(w, t, i))
        put(w, dst + 40 + i * 8, part)
        i = i + 1
    consume(w, src)
    return 1

def literal(o:mutbuf, w:mutbuf, t:u64, number:u64) -> u64:
    separate(o, w)
    name = fresh(w)
    Q('{"args":[],"attrs":{"value":')
    append_byte(o, w, 48 + number)
    Q('},"op":"const","out":[{"name":')
    string(o, w, name)
    Q(',"type":')
    type_name(o, w, t)
    Q('}]}')
    return name

def zero_value(o:mutbuf, w:mutbuf, t:u64) -> u64:
    if t == CHAIN:
        name = fresh(w)
        separate(o, w)
        Q('{"args":[],"attrs":{},"op":"chain.empty","out":[{"name":')
        string(o, w, name)
        Q(',"type":"chain"}]}')
        return name
    if t == OWNER:
        return token_owner(o, w)
    return literal(o, w, t, 0)
'''


TASK_CALL = r'''
def lower_task(s:readbuf, o:mutbuf, w:mutbuf, op:u64, src:u64, out:u64) -> u64:
    t = get(w, src + 8)
    if eq(w, op, 'task.create') == 1:
        if t != PAIR or count(w, out) != 1:
            return 0
        dst = bind(w, child(w, out), TASK)
        if dst == 0:
            return 0
        put(w, dst + 40, zero_value(o, w, U8))
        put(w, dst + 48, zero_value(o, w, OWNER))
        put(w, dst + 56, get(w, src + 40))
        put(w, dst + 64, get(w, src + 48))
        put(w, dst + 72, zero_value(o, w, get(w, R)))
        consume(w, src)
        return 1
    if t != TASK:
        return 0
    if eq(w, op, 'task.state') == 1:
        if count(w, out) != 1:
            return 0
        dst = bind(w, child(w, out), U8)
        if dst == 0:
            return 0
        put(w, dst + 32, get(w, src + 40))
        return 1
    code = task_action(w, op)
    if code == 0:
        return 0
    dst = 0
    if code == 5:
        if count(w, out) != 0:
            return 0
    else:
        if count(w, out) != 1:
            return 0
        dst = bind(w, child(w, out), choose(code == 4, get(w, R), TASK))
        if dst == 0:
            return 0
        if code == 4:
            put(w, dst + 32, fresh(w))
        else:
            fresh_fields(w, dst, TASK)
    helper = acquire(s, w, code)
    if helper == 0:
        return 0
    separate(o, w)
    Q('{"args":[')
    flatten(o, w, src, 0)
    Q('],"attrs":{"function":')
    string(o, w, helper)
    Q('},"op":"call","out":[')
    if dst != 0:
        flatten(o, w, dst, 1)
    Q(']}')
    consume(w, src)
    return 1

def acquire(s:readbuf, w:mutbuf, code:u64) -> u64:
    at = HELPERS
    while at < HELPERS + get(w, NHELP) * 24:
        if get(w, at) == code:
            return FRESH + get(w, at + 8) + 1
        at = at + 24
    if get(w, NHELP) >= 5:
        return 0
    serial = get(w, SERIAL)
    if build_helper(s, w, code, serial) != 1 or get(w, S + 56) != serial + 1:
        return 0
    put(w, at, code)
    put(w, at + 8, serial)
    put(w, at + 16, get(w, S))
    put(w, NHELP, get(w, NHELP) + 1)
    put(w, SERIAL, get(w, S))
    return FRESH + serial + 1

def build_helper(s:readbuf, w:mutbuf, code:u64, serial:u64) -> u64:
    i = 0
    while i < 192:
        put(w, S + i, 0)
        i = i + 8
    put(w, S, serial)
    put(w, S + 16, HEAP)
    put(w, S + 48, code)
    if resolve_task(w, field(w, 0, K_types), field(w, 0, K_functions), get(w, TASK_DECL), code) != 1:
        return 0
    task_build(s, w)
    return choose(get(w, S + 8) == 0, 1, 0)
'''

RET = r'''
    values = field(w, term, K_values)
    if array(w, values, count(w, get(w, RETURNS))) != 1:
        return 0
    Q('{"op":"ret","values":[')
    arg = child(w, values)
    expected = child(w, get(w, RETURNS))
    while arg != NIL:
        src = value(w, arg)
        if src == 0 or get(w, src + 8) != type_of(w, expected):
            return 0
        flatten(o, w, src, 0)
        consume(w, src)
        arg = next_node(w, arg)
        expected = next_node(w, expected)
        if arg != NIL:
            Q(',')
    Q(']}')
    return transferred(w, 0)
'''


def checked(path, digest):
    if sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f"unexpected source {path.name}")
    return runpy.run_path(str(path))


def between(text, first, last=None):
    left = text.index('def ' + first + '(')
    right = len(text) if last is None else text.index('def ' + last + '(', left)
    return '\n' + text[left:right] + '\n'


def edit(text, old, new):
    if text.count(old) != 1:
        raise ValueError(old)
    return text.replace(old, new)


def generate(root, records, enums, tasks):
    record = records / 'author.py'
    base = checked(record, 'a29a07dd44228568e62c4a532a8b410879e679f15ef8db31637586874a1ad984')
    enum = checked(enums / 'author.py', 'b038241ad1000e1f9e04c4a7e05bdbf9eea2e8f18f7768af11c7dcdb1cbce069')
    task = checked(tasks / 'generate.py', '939381ca7fe597f2242188addf6dee6382a73ef98756300ebc72d38f81b94fbe')

    # Reserve all block parameters first, as required by the nominal naming order.
    defs = between(base['BODY'], 'lookup')
    for old, new in (
        ('count(w, blocks) > 8', 'count(w, blocks) > 32'),
        ('t = primitive(w, item)', 't = type_of(w, item)'),
        ('if t == 0 or t >= OWNER:', 'if t == 0 or t == FRAME or t == READ or t == MUT:'),
        ('if t > RECORD:', 'if signature != NIL and (t == FRAME or t == READ or t == MUT):'),
        ('if t >= OWNER or shape(w, ref,', 'if shape(w, ref,'),
        ('or primitive(w, field(w, ref, K_type))', 'or type_of(w, field(w, ref, K_type))'),
        ('if t == RECORD:', 'if t >= RECORD:'),
        ('while i < get(w, NFIELDS):', 'while i < width(w, t):')):
        defs = edit(defs, old, new)
    text = BODY + LAYOUT + defs + OPS + TASK_CALL
    text += between(task['PROGRAM'], 'named')
    text += between(base['RECORDS'], 'token_owner', 'drop_token')
    text += between(enum['DECLARATIONS'], 'variant', 'declare_enum')
    lower = between(base['RECORDS'], 'primitive_op')
    lower = edit(lower, '    elif shape(w, attrs, 0) != 1:', '''    elif eq(w, op, 'int.cast') == 1:
        if shape(w, attrs, K_mode) != 1 or eq(w, field(w, attrs, K_mode), 'wrap') != 1:
            return 0
    elif shape(w, attrs, 0) != 1:''')
    lower = edit(lower, " | eq(w, op, 'loan.end')",
                 " | eq(w, op, 'loan.end') | eq(w, op, 'chain.pop') | eq(w, op, 'chain.try_push')")
    text += lower
    prims = base['PRIMITIVES'] + (
        'int.cast', 'chain.empty', 'chain.pop', 'chain.try_push', 'chain.is_empty',
        'chain.head_mut', 'chain.head_read', 'compare.eq', 'compare.lt', 'compare.le')
    for key, values in [('allowed', prims),
                        ('task_action', ('task.start', 'task.poll', 'task.cancel', 'task.join', 'task.close'))]:
        text += f'\ndef {key}(w:mutbuf, op:u64) -> u64:\n'
        for i, name in enumerate(values, 1):
            value = i if key == 'task_action' else 1
            text += f'    if eq(w, op, {name!r}) == 1:\n        return {value}\n'
        text += '    return 0\n'

    flow = between(base['FLOW'], 'lower_block', 'flatten')
    flow = edit(flow, """    Q('],"params":[')""", """    term = field(w, block, K_term)
    if eq(w, field(w, term, K_op), 'match') == 1:
        return match_blocks(s, o, w, block, term)
    if end_original(s, o, w, block) != 1 or terminate(o, w, term) != 1:
        return 0
    Q('}')
    return 1

def end_original(s:readbuf, o:mutbuf, w:mutbuf, block:u64) -> u64:
    Q('],"params":[')""")
    flow = edit(flow, """    if terminate(o, w, field(w, block, K_term)) != 1:
        return 0
    Q('}')
    return 1""", '    return 1')
    flow = edit(flow, 'get(w, at + 8) == RECORD', 'get(w, at + 8) >= RECORD')
    edges = between(base['FLOW'], 'transferred', 'separate')
    edges = edit(edges, 'get(w, src + 8) == RECORD', 'get(w, src + 8) >= RECORD')
    text += flow + edges[:edges.index('    values = field(w, term, K_values)')] + RET
    text += between(base['FLOW'], 'separate')
    carried = edit(enum['CARRIED'], 'FIELDS + i * 24 + 16', 'FIELDS + i * 24 + 8')
    carried = edit(carried, 'field(w, parent, K_type)', 'get(w, at + 8)')
    carried = edit(carried, '                parent = get(w, 72 + get(w, at) * 56)\n', '')
    match = edit(enum['MATCH'], 'literal(o, w, 0, index)', 'literal(o, w, U32, index)')
    match = edit(match, '== OWNER:', '== CHAIN:')
    text += carried + match.replace('primitive(w,', 'primitive_id(w,')
    return task['generate'](root, record, body=text,
                            extra_keys=('value','variant','cases','function','mode'),
                            extra_constants=TABLES, module='chain_lower', canonical=True)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('root', 'records', 'enums', 'tasks'):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    sys.stdout.buffer.write(generate(*(path.resolve(strict=True) for path in vars(args).values())))
