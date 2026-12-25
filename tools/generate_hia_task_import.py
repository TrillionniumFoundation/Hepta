"""Author the closed cooperative-task profile in HIA.

The frontend derives its task protocol, layout, calls, and branch labels
from the input. Fixed helper bodies implement the five state transitions.
No fixture, file path, source hash, or host tool is consulted at runtime.
"""
from pathlib import Path
import re

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_primitive_import import HELPERS as EXPORTS
from tools.generate_hia_record_import import (
    BASE, ROOT, CELLS, STRUCTURE, CFG, render_document,
)
from tools.generate_hia_enum_import import KEYS, LITERALS as ENUM_VALUES


PATH = Path(__file__).resolve().parents[1] / "examples/hia_bootstrap/task_import.hepta"
FIELDS = KEYS + ("state", "result", "poll", "cancel", "function")
LITERALS = dict(ENUM_VALUES, v2="hepta.hia.composite.v2", task="task", pending="pending",
                ready="ready", create_task="task.create", task_state="task.state",
                start="task.start", poll="task.poll", cancel="task.cancel",
                join="task.join", close_task="task.close", empty_chain=":chain = chain.empty()\n",
                push="chain.try_push", pop="chain.pop", mut="mutbuf", read="readbuf",
                lo=":u8", size="usize", wide="u64", small="u32", byte_type="u8",
                out_zero=' = const() {"value":0}', underscore_line="  _ = ",
                direct_call=' = call(', helper_name=') {"function":"', suffix='"}\n',
                output_bool="bool", eff_read="read", eff_write="write", eff_alloc="alloc")
# 256 bytes precede the binding table. Serial numbers of locally generated
# value names are per-function. Export sorting has its own disjoint region.
SLOTS = {k: BASE + 8 * i for i, k in enumerate((
    "STATE", "OWNER", "RESULT", "TASK", "STEP", "SUM", "FUNS", "POLL", "CANCEL",
    "CURRENT", "NHELP", "ORDER",
), 8)}

HEADER = r'''
    if output_profile != 1 or length(o) < 2098176 or get(w, 8) > 32768:
        return 4294967291
    if shape(w, 0, K_schema | K_module | K_types | K_functions) == 0:
        return 4294967291
    schema = field(w, 0, K_schema)
    put(o, PARTIAL, text_is(w, schema, L_v2))
    if text_is(w, schema, L_v1) == 0 and get(o, PARTIAL) == 0:
        return 4294967291
    module = field(w, 0, K_module)
    if identifier(w, module) == 0 or text_is(w, module, L_selfhost_exec) == 1 or text_is(w, module, L_selfhost_elf) == 1:
        return 4294967291
    functions = field(w, 0, K_functions)
    if kind(w, functions) != 5 or count(w, functions) < 3 or count(w, functions) > 16:
        return 4294967291
    put(o, FUNS, functions)
    put(o, NHELP, 0)
    if declarations(o, w, field(w, 0, K_types)) == 0 or signatures(o, w) == 0:
        return 4294967291
    emit(o, w, L_header)
    emit(o, w, L_hepta_hia_program_v8)
    emit(o, w, L_space)
    token(o, w, module, 0)
    emit(o, w, L_lf)
    emit(o, w, L_exports_open)
    if infer_exports(o, w, functions) == 0:
        return 4294967291
    emit(o, w, L_close_lf)
    fn = child(w, functions)
    while fn != MISSING:
        if task_function(s, o, w, fn) == 0 or get(w, 48) != 0:
            return 4294967291
        fn = next_node(w, fn)
    i = 0
    while i < get(o, NHELP):
        helper(o, w, get(o, ORDER + 8 * i))
        i = i + 1
    if get(w, 48) != 0:
        return get(w, 48)
    return get(w, 56)

def primitive(w:mutbuf, typ:u64) -> u64:
    return scalar(w, typ) | linear(w, typ) | text_is(w, typ, L_chain)

def plain(o:mutbuf, w:mutbuf, typ:u64) -> u64:
    if get(o, PARTIAL) == 0 and text_is(w, typ, L_chain) == 1:
        return 0
    return primitive(w, typ)

def valid_param(w:mutbuf, name:u64, own:u64) -> u64:
    return choose(identifier(w, name) == 1 and primitive(w, name) == 0 and equivalent(w, name, own) == 0, 1, 0)

def field_spec(w:mutbuf, n:u64, t:u64) -> u64:
    if shape(w, n, K_name | K_type) == 0 or identifier(w, field(w, n, K_name)) == 0:
        return 0
    return equivalent(w, t, field(w, n, K_type))

def variant_spec(w:mutbuf, n:u64, t:u64) -> u64:
    if shape(w, n, K_name | K_fields) == 0 or identifier(w, field(w, n, K_name)) == 0:
        return 0
    fields = field(w, n, K_fields)
    if array_size(w, fields, 1) == 0:
        return 0
    return field_spec(w, child(w, fields), t)

def save_decl(o:mutbuf, addr:u64, node:u64) -> u64:
    if get(o, addr) != MISSING:
        return 0
    put(o, addr, node)
    return 1

def declaration(o:mutbuf, w:mutbuf, decl:u64) -> u64:
    params = field(w, decl, K_params)
    cat = field(w, decl, K_kind)
    fields = field(w, decl, K_fields)
    if text_is(w, cat, L_task) == 1:
        if shape(w, decl, K_name | K_kind | K_params | K_state | K_result | K_poll | K_cancel) == 0:
            return 0
        if array_size(w, params, 0) == 0:
            return 0
        return save_decl(o, TASK, decl)
    if text_is(w, cat, L_rec) == 1 and array_size(w, params, 0) == 1:
        if shape(w, decl, K_name | K_kind | K_params | K_fields) == 0 or array_size(w, fields, 3) == 0:
            return 0
        return save_decl(o, MEMBERS, decl)
    if array_size(w, params, 2) == 0:
        return 0
    left = child(w, params)
    right = next_node(w, left)
    name = field(w, decl, K_name)
    if valid_param(w, left, name) == 0 or valid_param(w, right, name) == 0 or equivalent(w, left, right) == 1:
        return 0
    if text_is(w, cat, L_rec) == 1:
        if shape(w, decl, K_name | K_kind | K_params | K_fields) == 0 or array_size(w, fields, 2) == 0:
            return 0
        first = child(w, fields)
        last = next_node(w, first)
        if field_spec(w, first, left) == 0 or field_spec(w, last, right) == 0:
            return 0
        if equivalent(w, field(w, first, K_name), field(w, last, K_name)) == 1:
            return 0
        return save_decl(o, RECORD, decl)
    variants = field(w, decl, K_variants)
    if text_is(w, cat, L_enum_kind) == 0 or shape(w, decl, K_name | K_kind | K_params | K_variants) == 0:
        return 0
    if array_size(w, variants, 2) == 0:
        return 0
    first = child(w, variants)
    last = next_node(w, first)
    if variant_spec(w, first, left) == 0 or variant_spec(w, last, right) == 0:
        return 0
    if equivalent(w, field(w, first, K_name), field(w, last, K_name)) == 1:
        return 0
    if text_is(w, field(w, first, K_name), L_pending) == 1 and text_is(w, field(w, last, K_name), L_ready) == 1:
        return save_decl(o, STEP, decl)
    return save_decl(o, SUM, decl)

def frame_decl(o:mutbuf, w:mutbuf) -> u64:
    if get(o, MEMBERS) == MISSING:
        return 1
    fields = field(w, get(o, MEMBERS), K_fields)
    first = child(w, fields)
    if field_spec(w, first, get(o, OWNER)) == 0:
        return 0
    item = next_node(w, first)
    i = 1
    while item != MISSING:
        if shape(w, item, K_name | K_type) == 0 or identifier(w, field(w, item, K_name)) == 0:
            return 0
        typ = field(w, item, K_type)
        if (i == 1 and text_is(w, typ, L_mut) == 0) or (i == 2 and text_is(w, typ, L_read) == 0):
            return 0
        prev = first
        while prev != item:
            if equivalent(w, field(w, item, K_name), field(w, prev, K_name)) == 1:
                return 0
            prev = next_node(w, prev)
        i = i + 1
        item = next_node(w, item)
    return 1

def declarations(o:mutbuf, w:mutbuf, types:u64) -> u64:
    if kind(w, types) != 5 or count(w, types) < 3 or count(w, types) > 5:
        return 0
    put(o, TASK, MISSING)
    put(o, STEP, MISSING)
    put(o, RECORD, MISSING)
    put(o, SUM, MISSING)
    put(o, MEMBERS, MISSING)
    decl = child(w, types)
    while decl != MISSING:
        name = field(w, decl, K_name)
        if identifier(w, name) == 0 or primitive(w, name) == 1:
            return 0
        prev = child(w, types)
        while prev != decl:
            if equivalent(w, name, field(w, prev, K_name)) == 1:
                return 0
            prev = next_node(w, prev)
        if declaration(o, w, decl) == 0:
            return 0
        decl = next_node(w, decl)
    if get(o, TASK) == MISSING or get(o, STEP) == MISSING or get(o, RECORD) == MISSING:
        return 0
    state = field(w, get(o, TASK), K_state)
    result = field(w, get(o, TASK), K_result)
    if shape(w, state, K_name | K_args) == 0 or equivalent(w, field(w, state, K_name), field(w, get(o, RECORD), K_name)) == 0:
        return 0
    args = field(w, state, K_args)
    if array_size(w, args, 2) == 0:
        return 0
    owner = child(w, args)
    if text_is(w, owner, L_buf) == 0 and (text_is(w, owner, L_chain) == 0 or get(o, PARTIAL) == 0):
        return 0
    if equivalent(w, next_node(w, owner), result) == 0:
        return 0
    if text_is(w, result, L_size) == 0 and text_is(w, result, L_wide) == 0 and text_is(w, result, L_small) == 0:
        return 0
    put(o, STATE, state)
    put(o, OWNER, owner)
    put(o, RESULT, result)
    return frame_decl(o, w)
'''

TYPES = r'''
def shape_of(o:mutbuf, w:mutbuf, typ:u64) -> u64:
    if kind(w, typ) == 4:
        if plain(o, w, typ) == 1:
            return 1
        if equivalent(w, typ, field(w, get(o, MEMBERS), K_name)) == 1:
            return 3
        if equivalent(w, typ, field(w, get(o, TASK), K_name)) == 1:
            return 5
        return 0
    if shape(w, typ, K_name | K_args) == 0 or array_size(w, field(w, typ, K_args), 2) == 0:
        return 0
    name = field(w, typ, K_name)
    left = child(w, field(w, typ, K_args))
    right = next_node(w, left)
    if equivalent(w, left, get(o, OWNER)) == 1:
        if equivalent(w, name, field(w, get(o, RECORD), K_name)) == 1 and equivalent(w, right, get(o, RESULT)) == 1:
            return 2
        if equivalent(w, name, field(w, get(o, SUM), K_name)) == 1 and equivalent(w, right, get(o, OWNER)) == 1:
            return 6
    if equivalent(w, name, field(w, get(o, STEP), K_name)) == 1 and equivalent(w, right, get(o, RESULT)) == 1:
        if shape(w, left, K_name | K_args) == 0 or equivalent(w, field(w, left, K_name), field(w, get(o, RECORD), K_name)) == 0:
            return 0
        parts = field(w, left, K_args)
        if array_size(w, parts, 2) == 1:
            a = child(w, parts)
            if equivalent(w, a, get(o, OWNER)) == 1 and equivalent(w, next_node(w, a), get(o, RESULT)) == 1:
                return 4
    return 0

def width(code:u64) -> u64:
    return choose(code == 6, 3, code)

def equal_type(o:mutbuf, w:mutbuf, a:u64, b:u64) -> u64:
    code = shape_of(o, w, a)
    if code == 1:
        return equivalent(w, a, b)
    return choose(code != 0 and code == shape_of(o, w, b), 1, 0)

def primitive_signature(o:mutbuf, w:mutbuf, params:u64, results:u64) -> u64:
    item = child(w, params)
    while item != MISSING:
        if plain(o, w, field(w, item, K_type)) == 0:
            return 0
        item = next_node(w, item)
    item = child(w, results)
    while item != MISSING:
        if plain(o, w, item) == 0:
            return 0
        item = next_node(w, item)
    return 1

def signature(o:mutbuf, w:mutbuf, fn:u64) -> u64:
    if shape(w, fn, K_name | K_params | K_returns | K_effects | K_entry | K_blocks) == 0:
        return 0
    params = field(w, fn, K_params)
    results = field(w, fn, K_returns)
    if kind(w, params) != 5 or kind(w, results) != 5 or count(w, params) > 16 or count(w, results) > 5:
        return 0
    blocks = field(w, fn, K_blocks)
    if kind(w, blocks) != 5 or count(w, blocks) == 0 or count(w, blocks) > 32:
        return 0
    start = child(w, blocks)
    if equivalent(w, field(w, start, K_id), field(w, fn, K_entry)) == 0:
        return 0
    args = field(w, start, K_params)
    if array_size(w, args, count(w, params)) == 0:
        return 0
    item = child(w, params)
    actual = child(w, args)
    while item != MISSING:
        if shape(w, item, K_type | K_name) == 0 or equivalent(w, field(w, item, K_name), field(w, actual, K_name)) == 0:
            return 0
        if equal_type(o, w, field(w, item, K_type), field(w, actual, K_type)) == 0:
            return 0
        item = next_node(w, item)
        actual = next_node(w, actual)
    name = field(w, fn, K_name)
    poll = equivalent(w, name, field(w, get(o, TASK), K_poll))
    cancel = equivalent(w, name, field(w, get(o, TASK), K_cancel))
    if poll + cancel == 0:
        return primitive_signature(o, w, params, results)
    if poll + cancel != 1 or count(w, params) != 1 or count(w, results) != poll:
        return 0
    if shape_of(o, w, field(w, child(w, params), K_type)) != 2:
        return 0
    if poll == 1:
        if shape_of(o, w, child(w, results)) != 4:
            return 0
        put(o, POLL, fn)
    else:
        put(o, CANCEL, fn)
    return 1

def signatures(o:mutbuf, w:mutbuf) -> u64:
    put(o, POLL, MISSING)
    put(o, CANCEL, MISSING)
    fn = child(w, get(o, FUNS))
    while fn != MISSING:
        name = field(w, fn, K_name)
        if identifier(w, name) == 0 or signature(o, w, fn) == 0:
            return 0
        prev = child(w, get(o, FUNS))
        while prev != fn:
            if equivalent(w, name, field(w, prev, K_name)) == 1:
                return 0
            prev = next_node(w, prev)
        fn = next_node(w, fn)
    return choose(get(o, POLL) != MISSING and get(o, CANCEL) != MISSING, 1, 0)

def part_type(o:mutbuf, w:mutbuf, code:u64, i:u64) -> u64:
    if code == 3:
        part = child(w, field(w, get(o, MEMBERS), K_fields))
        k = 0
        while k < i:
            k = k + 1
            part = next_node(w, part)
        return field(w, part, K_type)
    if code == 2:
        return choose(i == 0, get(o, OWNER), get(o, RESULT))
    if code == 6:
        return get(o, OWNER)
    if code == 4:
        return choose(i == 1, get(o, OWNER), get(o, RESULT))
    return choose(i == 2, get(o, OWNER), get(o, RESULT))

def render_type(o:mutbuf, w:mutbuf, code:u64, i:u64) -> u64:
    if code == 5:
        if i == 0:
            return emit(o, w, L_byte_type)
        if i == 1:
            return emit(o, w, L_buf)
    if (code == 4 or code == 6) and i == 0:
        return emit(o, w, L_small)
    return token(o, w, part_type(o, w, code, i), 0)

def flattened(o:mutbuf, w:mutbuf, pos:u64) -> u64:
    typ = get(o, pos + 16)
    code = shape_of(o, w, typ)
    if code == 0:
        return 0
    if code == 1:
        alias(o, w, get(o, pos + 32))
        emit(o, w, L_colon)
        token(o, w, typ, 0)
        return 1
    i = 0
    while i < width(code):
        if i != 0:
            emit(o, w, L_comma)
        n = fresh(o)
        put(o, pos + 64 + i * 8, n)
        alias(o, w, n)
        emit(o, w, L_colon)
        render_type(o, w, code, i)
        i = i + 1
    return 1

def block_params(o:mutbuf, w:mutbuf, params:u64) -> u64:
    if kind(w, params) != 5 or count(w, params) > 16:
        return 0
    item = child(w, params)
    while item != MISSING:
        pos = reserve(o, w, item)
        if pos == 0 or flattened(o, w, pos) == 0:
            return 0
        item = next_node(w, item)
        if item != MISSING:
            emit(o, w, L_comma)
    return 1

def render_value(o:mutbuf, w:mutbuf, pos:u64) -> u64:
    code = shape_of(o, w, get(o, pos + 16))
    if code == 0:
        return 0
    if code == 1:
        alias(o, w, get(o, pos + 32))
        return 1
    i = 0
    while i < width(code):
        if i != 0:
            emit(o, w, L_comma)
        alias(o, w, get(o, pos + 64 + i * 8))
        i = i + 1
    return 1
'''

OPERATIONS = r'''
def record_make(o:mutbuf, w:mutbuf, args:u64, outputs:u64) -> u64:
    item = child(w, outputs)
    code = shape_of(o, w, field(w, item, K_type))
    if count(w, outputs) != 1 or (code != 2 and code != 3) or count(w, args) != code:
        return 0
    pos = reserve(o, w, item)
    if pos == 0:
        return 0
    arg = child(w, args)
    i = 0
    while i < code:
        src = lookup(o, w, arg)
        if src == 0 or equivalent(w, get(o, src + 16), part_type(o, w, code, i)) == 0:
            return 0
        use(o, w, src)
        put(o, pos + 64 + i * 8, get(o, src + 32))
        arg = next_node(w, arg)
        i = i + 1
    return 1

def record_unpack(o:mutbuf, w:mutbuf, args:u64, outputs:u64) -> u64:
    pos = lookup(o, w, child(w, args))
    if pos == 0 or count(w, args) != 1:
        return 0
    code = shape_of(o, w, get(o, pos + 16))
    if (code != 2 and code != 3) or count(w, outputs) != code:
        return 0
    use(o, w, pos)
    item = child(w, outputs)
    i = 0
    while i < code:
        if bind(o, w, item, part_type(o, w, code, i), get(o, pos + 64 + i * 8)) == 0:
            return 0
        item = next_node(w, item)
        i = i + 1
    return 1

def owner_zero(o:mutbuf, w:mutbuf) -> u64:
    if text_is(w, get(o, OWNER), L_buf) == 1:
        return new_empty(o, w)
    n = fresh(o)
    emit(o, w, L_indent)
    alias(o, w, n)
    emit(o, w, L_empty_chain)
    return n

def number(o:mutbuf, w:mutbuf, role:u64, value:u64) -> u64:
    var = fresh(o)
    emit(o, w, L_indent)
    alias(o, w, var)
    emit(o, w, L_colon)
    if role == 0:
        emit(o, w, L_byte_type)
    else:
        if role == 1:
            emit(o, w, L_small)
        else:
            token(o, w, get(o, RESULT), 0)
    emit(o, w, L_open_const)
    append_byte(o, w, 48 + value)
    emit(o, w, L_end_value)
    return var

def construct(o:mutbuf, w:mutbuf, args:u64, outputs:u64, attrs:u64) -> u64:
    if count(w, args) != 1 or count(w, outputs) != 1 or shape(w, attrs, K_variant) == 0:
        return 0
    source = lookup(o, w, child(w, args))
    current = child(w, outputs)
    code = shape_of(o, w, field(w, current, K_type))
    if source == 0 or (code != 4 and code != 6):
        return 0
    decl = choose(code == 4, get(o, STEP), get(o, SUM))
    a = child(w, field(w, decl, K_variants))
    variant = field(w, attrs, K_variant)
    selected = equivalent(w, field(w, next_node(w, a), K_name), variant)
    if selected == 0 and equivalent(w, field(w, a, K_name), variant) == 0:
        return 0
    dest = reserve(o, w, current)
    if dest == 0:
        return 0
    typ = get(o, source + 16)
    use(o, w, source)
    put(o, dest + 64, number(o, w, 1, selected))
    if code == 6:
        if equivalent(w, typ, get(o, OWNER)) == 0:
            return 0
        put(o, dest + 72 + selected * 8, get(o, source + 32))
        put(o, dest + 80 - selected * 8, owner_zero(o, w))
        return 1
    if selected == 0:
        if shape_of(o, w, typ) != 2:
            return 0
        put(o, dest + 72, get(o, source + 64))
        put(o, dest + 80, get(o, source + 72))
        put(o, dest + 88, number(o, w, 2, 0))
    else:
        if equivalent(w, typ, get(o, RESULT)) == 0:
            return 0
        put(o, dest + 72, owner_zero(o, w))
        put(o, dest + 80, number(o, w, 2, 0))
        put(o, dest + 88, get(o, source + 32))
    return 1

def task_create(o:mutbuf, w:mutbuf, source:u64, outputs:u64) -> u64:
    if shape_of(o, w, get(o, source + 16)) != 2 or count(w, outputs) != 1:
        return 0
    item = child(w, outputs)
    if shape_of(o, w, field(w, item, K_type)) != 5:
        return 0
    use(o, w, source)
    pos = reserve(o, w, item)
    if pos == 0:
        return 0
    put(o, pos + 64, number(o, w, 0, 0))
    put(o, pos + 72, new_empty(o, w))
    put(o, pos + 80, get(o, source + 64))
    put(o, pos + 88, get(o, source + 72))
    put(o, pos + 96, number(o, w, 2, 0))
    return 1

def task_role(w:mutbuf, op:u64) -> u64:
    if text_is(w, op, L_start) == 1:
        return 1
    if text_is(w, op, L_poll) == 1:
        return 2
    if text_is(w, op, L_cancel) == 1:
        return 3
    if text_is(w, op, L_join) == 1:
        return 4
    if text_is(w, op, L_close_task) == 1:
        return 5
    if text_is(w, op, L_create_task) == 1:
        return 6
    if text_is(w, op, L_task_state) == 1:
        return 7
    return 0

def remember(o:mutbuf, role:u64) -> u64:
    i = 0
    while i < get(o, NHELP):
        if get(o, ORDER + 8 * i) == role:
            return 1
        i = i + 1
    if i >= 5:
        return 0
    put(o, ORDER + 8 * i, role)
    put(o, NHELP, i + 1)
    return 1

def transition(o:mutbuf, w:mutbuf, role:u64, args:u64, outputs:u64) -> u64:
    pos = lookup(o, w, child(w, args))
    if count(w, args) != 1 or pos == 0:
        return 0
    if role == 6:
        return task_create(o, w, pos, outputs)
    if shape_of(o, w, get(o, pos + 16)) != 5:
        return 0
    item = child(w, outputs)
    if count(w, outputs) != choose(role == 5, 0, 1):
        return 0
    if role == 7:
        if text_is(w, field(w, item, K_type), L_byte_type) == 0:
            return 0
        dest = reserve(o, w, item)
        if dest == 0:
            return 0
        put(o, dest + 32, get(o, pos + 64))
        return 1
    if remember(o, role) == 0:
        return 0
    use(o, w, pos)
    emit(o, w, L_indent)
    if role == 5:
        emit(o, w, L_underscore)
    else:
        dest = reserve(o, w, item)
        if dest == 0:
            return 0
        if role == 4:
            if equivalent(w, get(o, dest + 16), get(o, RESULT)) == 0:
                return 0
            put(o, dest + 32, fresh(o))
        else:
            if shape_of(o, w, get(o, dest + 16)) != 5:
                return 0
        if flattened(o, w, dest) == 0:
            return 0
    emit(o, w, L_direct_call)
    render_value(o, w, pos)
    emit(o, w, L_helper_name)
    emit(o, w, L_helper_prefix)
    append_byte(o, w, 48 + role)
    emit(o, w, L_suffix)
    return 1
'''

FLOW = r'''
def transfer(o:mutbuf, w:mutbuf, pos:u64, typ:u64) -> u64:
    if pos == 0 or equal_type(o, w, get(o, pos + 16), typ) == 0:
        return 0
    if scalar(w, typ) == 0:
        if get(o, pos + 48) == get(o, EPOCH):
            return 0
        put(o, pos + 48, get(o, EPOCH))
    return render_value(o, w, pos)

def conclude(o:mutbuf, w:mutbuf, term:u64) -> u64:
    values = field(w, term, K_values)
    returns = field(w, get(o, CURRENT), K_returns)
    if shape(w, term, K_op | K_values) == 0 or array_size(w, values, count(w, returns)) == 0:
        return 0
    put(o, EPOCH, get(o, EPOCH) + 1)
    emit(o, w, L_ret_open)
    arg = child(w, values)
    typ = child(w, returns)
    while arg != MISSING:
        if transfer(o, w, lookup(o, w, arg), typ) == 0:
            return 0
        arg = next_node(w, arg)
        typ = next_node(w, typ)
        if arg != MISSING:
            emit(o, w, L_comma)
    emit(o, w, L_close)
    return live_transferred(o, w)

def task_function(s:readbuf, o:mutbuf, w:mutbuf, fn:u64) -> u64:
    blocks = field(w, fn, K_blocks)
    put(o, CURRENT, fn)
    put(o, BLOCKS, blocks)
    put(o, BLOCK, child(w, blocks))
    put(o, NEXT, FIRST)
    put(o, EPOCH, 0)
    put(o, SERIAL, FRESH)
    emit(o, w, L_fn)
    token(o, w, field(w, fn, K_name), 0)
    emit(o, w, L_open)
    if block_params(o, w, field(w, fn, K_params)) == 0:
        return 0
    emit(o, w, L_returns)
    if fn == get(o, POLL):
        i = 0
        while i < 4:
            if i != 0:
                emit(o, w, L_comma)
            render_type(o, w, 4, i)
            i = i + 1
    else:
        tokens(o, w, field(w, fn, K_returns), 0)
    emit(o, w, L_effects)
    tokens(o, w, field(w, fn, K_effects), 0)
    emit(o, w, L_entry)
    token(o, w, field(w, fn, K_entry), 0)
    emit(o, w, L_close_lf)
    put(o, NEXT, FIRST)
    put(o, SERIAL, FRESH)
    block = child(w, blocks)
    while block != MISSING:
        if shape(w, block, K_id | K_params | K_ops | K_term) == 0 or identifier(w, field(w, block, K_id)) == 0:
            return 0
        put(o, BLOCK, block)
        if block_body(s, o, w, block) == 0 or get(w, 48) != 0:
            return 0
        block = next_node(w, block)
    emit(o, w, L_end)
    return 1

def check_call(o:mutbuf, w:mutbuf, attrs:u64, args:u64, outputs:u64) -> u64:
    if shape(w, attrs, K_function) == 0:
        return 0
    target = field(w, attrs, K_function)
    fn = child(w, get(o, FUNS))
    while fn != MISSING and equivalent(w, field(w, fn, K_name), target) == 0:
        fn = next_node(w, fn)
    if fn == MISSING or fn == get(o, POLL) or fn == get(o, CANCEL):
        return 0
    params = field(w, fn, K_params)
    results = field(w, fn, K_returns)
    if count(w, args) != count(w, params) or count(w, outputs) != count(w, results):
        return 0
    arg = child(w, args)
    param = child(w, params)
    while arg != MISSING:
        src = lookup(o, w, arg)
        if src == 0 or equivalent(w, get(o, src + 16), field(w, param, K_type)) == 0:
            return 0
        arg = next_node(w, arg)
        param = next_node(w, param)
    return 1

def case_target(o:mutbuf, w:mutbuf, cases:u64, variant:u64, mode:u64) -> u64:
    c = child(w, cases)
    while c != MISSING:
        if equivalent(w, field(w, c, K_variant), field(w, variant, K_name)) == 1:
            if shape(w, c, K_target | K_args | K_variant) == 0:
                return MISSING
            args = field(w, c, K_args)
            if array_size(w, args, 1) == 0 or equivalent(w, child(w, args), get(o, mode)) == 0:
                return MISSING
            target = field(w, c, K_target)
            block = child(w, get(o, BLOCKS))
            while block != MISSING:
                if equivalent(w, field(w, block, K_id), target) == 1:
                    parts = field(w, block, K_params)
                    if array_size(w, parts, 2) == 0:
                        return MISSING
                    a = child(w, parts)
                    if equivalent(w, field(w, a, K_type), get(o, OWNER)) == 0:
                        return MISSING
                    if text_is(w, field(w, next_node(w, a), K_type), L_byte_type) == 0:
                        return MISSING
                    return target
                block = next_node(w, block)
            return MISSING
        c = next_node(w, c)
    return MISSING

def dispatch(o:mutbuf, w:mutbuf, term:u64) -> u64:
    if shape(w, term, K_op | K_value | K_cases) == 0:
        return 0
    block = get(o, BLOCK)
    if array_size(w, field(w, block, K_params), 2) == 0 or array_size(w, field(w, block, K_ops), 0) == 0:
        return 0
    pos = lookup(o, w, field(w, term, K_value))
    if pos == 0 or shape_of(o, w, get(o, pos + 16)) != 6 or pos + 256 != get(o, NEXT):
        return 0
    mode = pos + 128
    if text_is(w, get(o, mode + 16), L_byte_type) == 0:
        return 0
    cases = field(w, term, K_cases)
    if array_size(w, cases, 2) == 0:
        return 0
    item = child(w, field(w, get(o, SUM), K_variants))
    left = case_target(o, w, cases, item, mode)
    right = case_target(o, w, cases, next_node(w, item), mode)
    if left == MISSING or right == MISSING:
        return 0
    return branches(o, w, pos, mode, left, right)
'''

# HIA helper templates are intentionally independent of user-defined names.
# Parameters in their own generated functions are ordinary local identifiers.
def vector(tag):
    return ",".join(tag + x for x in ("g", "t", "s", "n", "r"))


def formal(tag):
    return ",".join(name + ":" + t for name, t in zip(vector(tag).split(","),
                    ("u8", "buffer", "@owner@", "@result@", "@result@")))


def helper_template(role):
    returns = "@result@" if role == 4 else "" if role == 5 else "u8,buffer,@owner@,@result@,@result@"
    head = (f"fn h2internal_task_{role}({formal('a')}) -> ({returns}) effects(@effects@) entry(entry)\n"
            f"block entry({formal('a')})\n")
    if role == 3:
        head += ('  limit:u8 = const() {"value":2}\n'
                 '  live:bool = compare.lt(ag,limit)\n'
                 f'  branch live active({vector("a")}) check({vector("a")})\n'
                 f'block active({formal("b")})\n'
                 '  _ = call(bs,bn) {"function":"@cancel@"}\n'
                 '  gone:u8 = const() {"value":3}\n@padding@'
                 '  z:@result@ = const() {"value":0}\n'
                 '  y:@result@ = const() {"value":0}\n'
                 '  ret(gone,bt,pad,z,y)\n'
                 f'block check({formal("c")})\n'
                 '  maxv:u8 = const() {"value":3}\n'
                 '  legal:bool = compare.le(cg,maxv)\n'
                 f'  branch legal stable({vector("c")}) failed({vector("c")})\n'
                 f'block stable({formal("d")})\n'
                 f'  ret({vector("d")})\n')
    else:
        expected = {1: 0, 2: 1, 4: 2, 5: 3}[role]
        head += (f'  wanted:u8 = const() {{"value":{expected}}}\n'
                 '  allowed:bool = compare.eq(ag,wanted)\n'
                 f'  branch allowed active({vector("a")}) failed({vector("a")})\n'
                 f'block active({formal("b")})\n')
        if role == 1:
            head += '  live:u8 = const() {"value":1}\n  ret(live,bt,bs,bn,br)\n'
        if role == 2:
            head += ('  step:u32,own:@owner@,v:@result@,out:@result@ = call(bs,bn) {"function":"@poll@"}\n'
                     '  top:u32 = const() {"value":1}\n'
                     '  valid:bool = compare.le(step,top)\n'
                     '  branch valid decide(bt,step,own,v,out) invalid(bt,step,own,v,out)\n'
                     'block decide(tok:buffer,which:u32,os:@owner@,total:@result@,value:@result@)\n'
                     '  index:u32 = const() {"value":1}\n'
                     '  done:bool = compare.eq(which,index)\n'
                     '  complete:u8 = const() {"value":2}\n'
                     '  keep:u8 = const() {"value":1}\n'
                     '  state:u8 = select(done,complete,keep)\n'
                     '  ret(state,tok,os,total,value)\n'
                     'block invalid(it:buffer,ig:u32,io:@owner@,inumber:@result@,ir:@result@)\n'
                     '  trap user\n')
        if role in (4, 5):
            head += "  _ = owner.drop(bt)\n  _ = owner.drop(bs)\n"
            head += "  ret(br)\n" if role == 4 else "  ret()\n"
    return head + f'block failed({formal("f")})\n  trap user\nend\n'


def match_template():
    prefix = "h2internal_m"
    text = ""
    carry = "@first@,@mode@"
    for i in range(2):
        name = prefix + str(i)
        arm = name + "a"
        nxt = name + "n"
        tag = "@tag@" if not i else prefix + "0ng"
        text += (f'  {name}v:u32 = const() {{"value":{i}}}\n'
                 f'  {name}b:bool = compare.eq({tag},{name}v)\n'
                 f'  branch {name}b {arm}({carry}) {nxt}({carry})\n'
                 f'block {arm}({arm}g:u32,{arm}a:@owner@,{arm}b:@owner@,{arm}m:u8)\n'
                 f'  _ = owner.drop({arm}{"a" if i else "b"})\n'
                 f'  jump {"@right@" if i else "@left@"}({arm}{"b" if i else "a"},{arm}m)\n'
                 f'block {nxt}({nxt}g:u32,{nxt}a:@owner@,{nxt}b:@owner@,{nxt}m:u8)\n')
        carry = ",".join(nxt + k for k in "gabm")
    return text + "  trap user"


BINDINGS = {
    "owner": "token(o, w, get(o, OWNER), 0)", "result": "token(o, w, get(o, RESULT), 0)",
    "poll": "token(o, w, field(w, get(o, POLL), K_name), 0)",
    "cancel": "token(o, w, field(w, get(o, CANCEL), K_name), 0)",
    "left": "token(o, w, left, 0)", "right": "token(o, w, right, 0)",
    "effects": "helper_effects(o, w, role)", "padding": "owner_padding(o, w)",
    "mode": "alias(o, w, get(o, mode + 32))", "tag": "alias(o, w, get(o, pos + 64))",
    "first": "render_value(o, w, pos)",
}


def emit_template(text, literals, spaces=4):
    emitted = []
    for part in re.split(r"(@[a-z]+@)", text):
        if part.startswith("@"):
            emitted.append(BINDINGS[part[1:-1]])
        else:
            for start in range(0, len(part), 24):
                name = "fragment_" + str(len(literals))
                literals[name] = part[start:start + 24]
                emitted.append(f"emit(o, w, L_{name})")
    return "".join(" " * spaces + s + "\n" for s in emitted)


def templates(literals):
    literals.update(open_const=' = const() {"value":', helper_prefix='h2internal_task_',
                    alloc_comma="alloc,", read_comma="read,", comma_write=",write")
    s = """
def helper_effects(o:mutbuf, w:mutbuf, role:u64) -> u64:
    emit(o, w, L_alloc_comma)
    reads = 0
    writes = 0
    if role == 2 or role == 3:
        fn = choose(role == 2, get(o, POLL), get(o, CANCEL))
        effect = child(w, field(w, fn, K_effects))
        while effect != MISSING:
            reads = reads | text_is(w, effect, L_eff_read)
            writes = writes | text_is(w, effect, L_eff_write)
            effect = next_node(w, effect)
    if reads != 0:
        emit(o, w, L_read_comma)
    emit(o, w, L_trap)
    if writes != 0:
        emit(o, w, L_comma_write)
    return 1

def owner_padding(o:mutbuf, w:mutbuf) -> u64:
    if text_is(w, get(o, OWNER), L_buf) == 1:
"""
    s += emit_template('  zero:usize = const() {"value":0}\n  pad:buffer,ok:bool = buffer.try_new(zero)\n',
                       literals, 8)
    s += "    else:\n" + emit_template("  pad:chain = chain.empty()\n", literals, 8) + "    return 1\n\n"
    s += "def helper(o:mutbuf, w:mutbuf, role:u64) -> u64:\n"
    for role in range(1, 6):
        s += f"    if role == {role}:\n"
        s += emit_template(helper_template(role), literals, 8) + "        return 1\n"
    s += "    return fail(w)\n\n"
    s += "def branches(o:mutbuf, w:mutbuf, pos:u64, mode:u64, left:u64, right:u64) -> u64:\n"
    s += emit_template(match_template(), literals) + "    return 1\n"
    return s

def document():
    literals = LITERALS.copy()
    # Reuse exact decoder, name checks, SSA cells, primitive argument emission
    # and local-edge accounting. No inclusion of partial-record operations.
    head = ROOT[ROOT.index("def array_size("):ROOT.index("def primitive(")]
    head += ROOT[ROOT.index("def fresh("):]
    cells = CELLS[:CELLS.index("def full(")] + CELLS[CELLS.index("def bind("):CELLS.index("def move_out(")]
    ops = STRUCTURE[STRUCTURE.index("def operation("):STRUCTURE.index("    if text_is(w, op, L_insert)")]
    ops += """    if text_is(w, op, L_enum_make) == 1:
        return construct(o, w, args, outputs, attrs)
    if count(w, attrs) == 0:
        if text_is(w, op, L_make) == 1:
            return record_make(o, w, args, outputs)
        if text_is(w, op, L_unpack) == 1:
            return record_unpack(o, w, args, outputs)
        role = task_role(w, op)
        if role != 0:
            return transition(o, w, role, args, outputs)
    call_op = text_is(w, op, L_call)
    if call_op == 1:
        if check_call(o, w, attrs, args, outputs) == 0:
            return 0
"""
    tail = STRUCTURE[STRUCTURE.index("    emit(o, w, L_indent)\n    parameters(o, w, outputs"):]
    tail = tail.replace("primitive(w, ", "plain(o, w, ")
    tail = tail.replace("    arg = child(w, args)",
                        """    consumes = consumes | text_is(w, op, L_push) | text_is(w, op, L_pop)
    arg = child(w, args)""")
    tail = tail.replace("        if consumes == 1:", """        owner = text_is(w, get(o, src + 16), L_buf) | text_is(w, get(o, src + 16), L_chain)
        if consumes == 1 or (call_op == 1 and owner == 1):""")
    cfg = CFG[CFG.index("def live_transferred("):CFG.index("def transfer(")]
    cfg += CFG[CFG.index("def route("):CFG.index("        values = field(w, term, K_values)")]
    cfg += "        return conclude(o, w, term)\n"
    cfg += CFG[CFG.index("    if text_is(w, op, L_jump)"):CFG.index("    emit(o, w, L_indent)\n    if terminate(")]
    cfg += """    term = field(w, block, K_term)
    if text_is(w, field(w, term, K_op), L_match) == 1:
        if dispatch(o, w, term) == 0:
            return 0
    else:
        emit(o, w, L_indent)
        if terminate(o, w, term) == 0:
            return 0
    emit(o, w, L_lf)
    return 1
"""
    exports = EXPORTS.replace("is_scalar(", "scalar(").replace("1048576 +", "2097152 +")
    exports = exports.replace("1049600", "2098176")
    text = HEADER + head + cells + TYPES + OPERATIONS + ops + tail + FLOW + cfg + exports + templates(literals)
    text = re.sub(r"\b[A-Z]+\b", lambda m: str(SLOTS.get(m[0], m[0])), text)
    return render_document(text, literals, FIELDS, "task_import")


if __name__ == "__main__":
    PATH.write_text(render_assembly(document()), encoding="utf-8")
    print(PATH.name, PATH.stat().st_size)
