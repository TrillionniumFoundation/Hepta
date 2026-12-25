"""Author the opt-in, bounded, linear-record HIA frontend.

The Python code builds the frontend once. No Python is in the input or
execution path. The HIA program reads the original composite document,
checks nominal structure before erasure and emits ordinary assembly. The
native compiler must check the expanded program before producing an ELF.
"""
from pathlib import Path
import re

from hepta.hia_agent_assembly import render_assembly
from hepta.hia_opcodes import SCALARS
from tools.generate_hia_core_json_frontend import FRONTEND, KEYS, LITERALS, document as core_document


PATH = Path(__file__).resolve().parents[1] / "examples/hia_bootstrap/record_import.hepta"
FIELDS = KEYS + ("types", "kind", "fields", "partial", "initialized", "field")

# The decoded tree is in w. In o, assembly occupies [0, 1 MiB). The
# adjacent 256 bytes hold counters and pointers into the decoded tree.
# Up to 512 cells of 128 bytes follow. Each stores source name, block,
# type, consumed flag, alias or token, initialized mask, edge-use stamp,
# and up to eight aliases in declaration order starting at byte 64.
BASE = 1 << 20
CONSTANTS = dict(MISSING=(1 << 64) - 1, FRESH=1 << 21,
                 RECORD=BASE, MEMBERS=BASE+8, NEXT=BASE+16, SERIAL=BASE+24,
                 BLOCK=BASE+32, BLOCKS=BASE+40, PARTIAL=BASE+48, EPOCH=BASE+56,
                 FIRST=BASE+256, LAST=BASE+256+512*128)
VALUES = dict(LITERALS, v1="hepta.hia.composite.v1", v3="hepta.hia.composite.v3",
              reserved="__hia_", prefix="h2internal_", rec="record", chain="chain",
              make="record.make", unpack="record.unpack", begin="record.begin",
              insert="record.insert", take="record.take", finish="record.finish",
              abandon="record.abandon", drop="owner.drop", move="owner.move",
              release="loan.end", call="call", buf="buffer", rd="readbuf", wr="mutbuf",
              zero=':usize = const() {"val', zero_end='ue":0}\n', create=':bool = buffer.try_new(',
              own=':buffer,', dispose='  _ = owner.drop(', moved=':buffer = owner.move(')

ROOT = r'''
    if output_profile != 1 or length(o) < LAST or get(w, 8) > 32768:
        return 4294967291
    if shape(w, 0, K_schema | K_module | K_types | K_functions) == 0:
        return 4294967291
    schema = field(w, 0, K_schema)
    put(o, PARTIAL, text_is(w, schema, L_v3))
    if text_is(w, schema, L_v1) == 0 and get(o, PARTIAL) == 0:
        return 4294967291
    module = field(w, 0, K_module)
    if identifier(w, module) == 0 or text_is(w, module, L_selfhost_exec) == 1 or text_is(w, module, L_selfhost_elf) == 1:
        return 4294967291
    types = field(w, 0, K_types)
    if array_size(w, types, 1) == 0 or declaration(o, w, child(w, types)) == 0:
        return 4294967291
    functions = field(w, 0, K_functions)
    if array_size(w, functions, 1) == 0:
        return 4294967291
    fn = child(w, functions)
    if shape(w, fn, K_name | K_params | K_returns | K_effects | K_entry | K_blocks) == 0:
        return 4294967291
    name = field(w, fn, K_name)
    results = field(w, fn, K_returns)
    if identifier(w, name) == 0 or array_size(w, results, 1) == 0 or scalar(w, child(w, results)) == 0:
        return 4294967291
    params = field(w, fn, K_params)
    if kind(w, params) != 5 or count(w, params) > 16:
        return 4294967291
    item = child(w, params)
    while item != MISSING:
        if identifier(w, field(w, item, K_name)) == 0 or scalar(w, field(w, item, K_type)) == 0:
            return 4294967291
        item = next_node(w, item)
    emit(o, w, L_header)
    emit(o, w, L_hepta_hia_program_v8)
    emit(o, w, L_space)
    token(o, w, module, 0)
    emit(o, w, L_lf)
    emit(o, w, L_exports_open)
    token(o, w, name, 0)
    emit(o, w, L_close_lf)
    emit(o, w, L_fn)
    token(o, w, name, 0)
    emit(o, w, L_open)
    parameters(o, w, params, 0)
    emit(o, w, L_returns)
    tokens(o, w, results, 0)
    emit(o, w, L_effects)
    tokens(o, w, field(w, fn, K_effects), 0)
    emit(o, w, L_entry)
    token(o, w, field(w, fn, K_entry), 0)
    emit(o, w, L_close_lf)
    blocks = field(w, fn, K_blocks)
    if kind(w, blocks) != 5 or count(w, blocks) == 0 or count(w, blocks) > 32:
        return 4294967291
    put(o, BLOCKS, blocks)
    put(o, NEXT, FIRST)
    put(o, SERIAL, FRESH)
    put(o, EPOCH, 0)
    block = child(w, blocks)
    while block != MISSING:
        if shape(w, block, K_id | K_params | K_ops | K_term) == 0 or identifier(w, field(w, block, K_id)) == 0:
            return 4294967291
        put(o, BLOCK, block)
        if block_body(s, o, w, block) == 0 or get(w, 48) != 0:
            return 4294967291
        block = next_node(w, block)
    emit(o, w, L_end)
    if get(w, 48) != 0:
        return get(w, 48)
    return get(w, 56)

def array_size(w:mutbuf, node:u64, n:u64) -> u64:
    return choose(kind(w, node) == 5 and count(w, node) == n, 1, 0)

def equivalent(w:mutbuf, a:u64, b:u64) -> u64:
    if kind(w, a) != 4 or kind(w, b) != 4 or count(w, a) != count(w, b):
        return 0
    x = get(w, 88 + a * 56)
    y = get(w, 88 + b * 56)
    i = 0
    while i < count(w, a):
        if byte(w, x + i) != byte(w, y + i):
            return 0
        i = i + 1
    return 1

def identifier(w:mutbuf, node:u64) -> u64:
    if kind(w, node) != 4 or count(w, node) == 0 or count(w, node) > 128:
        return 0
    p = get(w, 88 + node * 56)
    if count(w, node) >= 6:
        if same(w, p, 6, L_reserved) == 1:
            return 0
    if count(w, node) >= 11:
        if same(w, p, 11, L_prefix) == 1:
            return 0
    i = 0
    while i < count(w, node):
        ch = byte(w, p + i)
        if (ch >= 65 and ch <= 90) or (ch >= 97 and ch <= 122) or ch == 95 or (i > 0 and ch >= 48 and ch <= 57):
            i = i + 1
        else:
            return 0
    return 1

def linear(w:mutbuf, typ:u64) -> u64:
    return choose(text_is(w, typ, L_buf) == 1 or text_is(w, typ, L_rd) == 1 or text_is(w, typ, L_wr) == 1, 1, 0)

def primitive(w:mutbuf, typ:u64) -> u64:
    return scalar(w, typ) | linear(w, typ)

def declaration(o:mutbuf, w:mutbuf, decl:u64) -> u64:
    if shape(w, decl, K_name | K_params | K_kind | K_fields) == 0:
        return 0
    name = field(w, decl, K_name)
    if identifier(w, name) == 0 or primitive(w, name) == 1 or text_is(w, name, L_chain) == 1:
        return 0
    if text_is(w, field(w, decl, K_kind), L_rec) == 0 or array_size(w, field(w, decl, K_params), 0) == 0:
        return 0
    members = field(w, decl, K_fields)
    if kind(w, members) != 5 or count(w, members) == 0 or count(w, members) > 8:
        return 0
    owns = 0
    item = child(w, members)
    while item != MISSING:
        if shape(w, item, K_name | K_type) == 0:
            return 0
        key = field(w, item, K_name)
        typ = field(w, item, K_type)
        if identifier(w, key) == 0 or primitive(w, typ) == 0:
            return 0
        if text_is(w, typ, L_buf) == 1:
            owns = 1
        else:
            if linear(w, typ) == 1:
                put(o, PARTIAL, 0)
        previous = child(w, members)
        while previous != item:
            if equivalent(w, key, field(w, previous, K_name)) == 1:
                return 0
            previous = next_node(w, previous)
        item = next_node(w, item)
    put(o, RECORD, name)
    put(o, MEMBERS, members)
    return owns

def fresh(o:mutbuf) -> u64:
    number = get(o, SERIAL) + 1
    put(o, SERIAL, number)
    return number

def alias(o:mutbuf, w:mutbuf, value:u64) -> u64:
    if value < FRESH:
        return token(o, w, value, 0)
    emit(o, w, L_prefix)
    n = value - FRESH
    rest = digit(o, w, n, n, 1000)
    rest = digit(o, w, n, rest, 100)
    rest = digit(o, w, n, rest, 10)
    append_byte(o, w, 48 + rest)
    return 0

def digit(o:mutbuf, w:mutbuf, n:u64, rest:u64, divisor:u64) -> u64:
    value = 48
    while rest >= divisor:
        value = value + 1
        rest = rest - divisor
    if n >= divisor:
        append_byte(o, w, value)
    return rest
'''

CELLS = r'''
def reserve(o:mutbuf, w:mutbuf, item:u64) -> u64:
    if shape(w, item, K_name | K_type) == 0 or get(o, NEXT) >= LAST:
        return 0
    name = field(w, item, K_name)
    if identifier(w, name) == 0:
        return 0
    pos = FIRST
    while pos < get(o, NEXT):
        if equivalent(w, get(o, pos), name) == 1:
            return 0
        pos = pos + 128
    put(o, pos, name)
    put(o, pos + 8, get(o, BLOCK))
    put(o, pos + 16, field(w, item, K_type))
    put(o, pos + 24, 0)
    put(o, pos + 32, name)
    put(o, pos + 40, 0)
    put(o, pos + 48, 0)
    put(o, NEXT, pos + 128)
    return pos

def lookup(o:mutbuf, w:mutbuf, name:u64) -> u64:
    pos = get(o, NEXT)
    while pos > FIRST:
        pos = pos - 128
        if get(o, pos + 8) != get(o, BLOCK):
            return 0
        if equivalent(w, get(o, pos), name) == 1:
            return choose(get(o, pos + 24) == 0, pos, 0)
    return 0

def use(o:mutbuf, w:mutbuf, pos:u64) -> u64:
    if pos == 0 or get(o, pos + 24) != 0:
        return 0
    if scalar(w, get(o, pos + 16)) == 0:
        put(o, pos + 24, 1)
    return 1

def full(o:mutbuf, w:mutbuf) -> u64:
    return (1 << count(w, get(o, MEMBERS))) - 1

def record_cell(o:mutbuf, w:mutbuf, item:u64) -> u64:
    if equivalent(w, field(w, item, K_type), get(o, RECORD)) == 0:
        return 0
    pos = reserve(o, w, item)
    if pos != 0:
        put(o, pos + 40, full(o, w))
    return pos

def partial_cell(o:mutbuf, w:mutbuf, item:u64, mask:u64) -> u64:
    typ = field(w, item, K_type)
    if get(o, PARTIAL) == 0 or shape(w, typ, K_partial | K_initialized) == 0:
        return 0
    if equivalent(w, field(w, typ, K_partial), get(o, RECORD)) == 0:
        return 0
    fields = field(w, typ, K_initialized)
    if kind(w, fields) != 5:
        return 0
    current = child(w, fields)
    part = child(w, get(o, MEMBERS))
    bit = 1
    while part != MISSING:
        if (mask & bit) != 0:
            if equivalent(w, field(w, part, K_name), current) == 0:
                return 0
            current = next_node(w, current)
        bit = bit * 2
        part = next_node(w, part)
    if current != MISSING:
        return 0
    pos = reserve(o, w, item)
    if pos != 0:
        put(o, pos + 40, mask)
    return pos

def copy_aliases(o:mutbuf, w:mutbuf, before:u64, after:u64) -> u64:
    i = 0
    while i < count(w, get(o, MEMBERS)):
        if (get(o, before + 40) & (1 << i)) != 0:
            put(o, after + 64 + i * 8, get(o, before + 64 + i * 8))
        i = i + 1
    return 1

def bind(o:mutbuf, w:mutbuf, output:u64, typ:u64, addr:u64) -> u64:
    if equivalent(w, field(w, output, K_type), typ) == 0:
        return 0
    pos = reserve(o, w, output)
    if pos == 0:
        return 0
    put(o, pos + 32, addr)
    return 1

def new_empty(o:mutbuf, w:mutbuf) -> u64:
    size = fresh(o)
    owner = fresh(o)
    ok = fresh(o)
    emit(o, w, L_indent)
    alias(o, w, size)
    emit(o, w, L_zero)
    emit(o, w, L_zero_end)
    emit(o, w, L_indent)
    alias(o, w, owner)
    emit(o, w, L_own)
    alias(o, w, ok)
    emit(o, w, L_create)
    alias(o, w, size)
    emit(o, w, L_close_lf)
    return owner

def move_out(o:mutbuf, w:mutbuf, typ:u64, addr:u64) -> u64:
    if text_is(w, typ, L_buf) == 0:
        return addr
    new_owner = fresh(o)
    emit(o, w, L_indent)
    alias(o, w, new_owner)
    emit(o, w, L_moved)
    alias(o, w, addr)
    emit(o, w, L_close_lf)
    return new_owner
'''

STRUCTURE = r'''
def record_make(o:mutbuf, w:mutbuf, args:u64, outputs:u64) -> u64:
    if count(w, outputs) != 1 or count(w, args) != count(w, get(o, MEMBERS)):
        return 0
    pos = record_cell(o, w, child(w, outputs))
    if pos == 0:
        return 0
    part = child(w, get(o, MEMBERS))
    arg = child(w, args)
    index = 0
    while part != MISSING:
        source = lookup(o, w, arg)
        if source == 0 or equivalent(w, get(o, source + 16), field(w, part, K_type)) == 0:
            return 0
        if use(o, w, source) == 0:
            return 0
        put(o, pos + 64 + index * 8, get(o, source + 32))
        index = index + 1
        part = next_node(w, part)
        arg = next_node(w, arg)
    return 1

def record_unpack(o:mutbuf, w:mutbuf, args:u64, outputs:u64) -> u64:
    if count(w, args) != 1 or count(w, outputs) != count(w, get(o, MEMBERS)):
        return 0
    pos = lookup(o, w, child(w, args))
    if pos == 0 or equivalent(w, get(o, pos + 16), get(o, RECORD)) == 0:
        return 0
    use(o, w, pos)
    item = child(w, outputs)
    part = child(w, get(o, MEMBERS))
    index = 0
    while part != MISSING:
        if bind(o, w, item, field(w, part, K_type), get(o, pos + 64 + index * 8)) == 0:
            return 0
        index = index + 1
        item = next_node(w, item)
        part = next_node(w, part)
    return 1

def close_record(o:mutbuf, w:mutbuf, args:u64, outputs:u64, finish:u64) -> u64:
    if count(w, args) != 1 or count(w, outputs) != finish:
        return 0
    source = lookup(o, w, child(w, args))
    if source == 0 or kind(w, get(o, source + 16)) != 6:
        return 0
    if get(o, source + 40) != finish * full(o, w):
        return 0
    use(o, w, source)
    if finish == 1:
        dest = record_cell(o, w, child(w, outputs))
        if dest == 0:
            return 0
        copy_aliases(o, w, source, dest)
    emit(o, w, L_dispose)
    alias(o, w, get(o, source + 32))
    emit(o, w, L_close_lf)
    return 1

def insert_field(o:mutbuf, w:mutbuf, source:u64, arg:u64, outputs:u64, typ:u64, i:u64) -> u64:
    if count(w, outputs) != 1 or kind(w, get(o, source + 16)) != 6:
        return 0
    mask = get(o, source + 40)
    supplied = lookup(o, w, arg)
    if (mask & (1 << i)) != 0 or supplied == 0 or equivalent(w, typ, get(o, supplied + 16)) == 0:
        return 0
    use(o, w, supplied)
    dest = partial_cell(o, w, child(w, outputs), mask | (1 << i))
    if dest == 0:
        return 0
    copy_aliases(o, w, source, dest)
    put(o, dest + 32, get(o, source + 32))
    put(o, dest + 64 + i * 8, get(o, supplied + 32))
    return 1

def take_field(o:mutbuf, w:mutbuf, source:u64, outputs:u64, typ:u64, i:u64) -> u64:
    mask = get(o, source + 40)
    if count(w, outputs) != 2 or (mask & (1 << i)) == 0:
        return 0
    dest = partial_cell(o, w, next_node(w, child(w, outputs)), mask ^ (1 << i))
    if dest == 0:
        return 0
    copy_aliases(o, w, source, dest)
    owner = get(o, source + 32)
    if kind(w, get(o, source + 16)) != 6:
        owner = new_empty(o, w)
    put(o, dest + 32, owner)
    moved = move_out(o, w, typ, get(o, source + 64 + i * 8))
    return bind(o, w, child(w, outputs), typ, moved)

def change_field(o:mutbuf, w:mutbuf, args:u64, outputs:u64, attrs:u64, insert:u64) -> u64:
    if get(o, PARTIAL) == 0 or count(w, args) != 1 + insert or shape(w, attrs, K_field) == 0:
        return 0
    source = lookup(o, w, child(w, args))
    if source == 0:
        return 0
    actual = get(o, source + 16)
    if kind(w, actual) != 6 and equivalent(w, actual, get(o, RECORD)) == 0:
        return 0
    use(o, w, source)
    key = field(w, attrs, K_field)
    part = child(w, get(o, MEMBERS))
    i = 0
    while part != MISSING:
        if equivalent(w, field(w, part, K_name), key) == 1:
            if insert == 1:
                return insert_field(o, w, source, next_node(w, child(w, args)), outputs, field(w, part, K_type), i)
            return take_field(o, w, source, outputs, field(w, part, K_type), i)
        part = next_node(w, part)
        i = i + 1
    return 0

def operation(s:readbuf, o:mutbuf, w:mutbuf, ins:u64) -> u64:
    if shape(w, ins, K_args | K_op | K_out | K_attrs) == 0:
        return 0
    op = field(w, ins, K_op)
    outputs = field(w, ins, K_out)
    args = field(w, ins, K_args)
    attrs = field(w, ins, K_attrs)
    if kind(w, outputs) != 5 or kind(w, args) != 5 or kind(w, attrs) != 6:
        return 0
    if text_is(w, op, L_insert) == 1 or text_is(w, op, L_take) == 1:
        return change_field(o, w, args, outputs, attrs, text_is(w, op, L_insert))
    if count(w, attrs) == 0:
        if text_is(w, op, L_make) == 1:
            return record_make(o, w, args, outputs)
        if text_is(w, op, L_unpack) == 1:
            return record_unpack(o, w, args, outputs)
        if text_is(w, op, L_finish) == 1 or text_is(w, op, L_abandon) == 1:
            return close_record(o, w, args, outputs, text_is(w, op, L_finish))
        if text_is(w, op, L_begin) == 1:
            if count(w, args) != 0 or count(w, outputs) != 1:
                return 0
            pos = partial_cell(o, w, child(w, outputs), 0)
            if pos == 0:
                return 0
            put(o, pos + 32, new_empty(o, w))
            return 1
    if text_is(w, op, L_call) == 1:
        return 0
    emit(o, w, L_indent)
    parameters(o, w, outputs, 1)
    emit(o, w, L_equal)
    token(o, w, op, 1)
    emit(o, w, L_open)
    consumes = text_is(w, op, L_drop) | text_is(w, op, L_move) | text_is(w, op, L_release)
    arg = child(w, args)
    while arg != MISSING:
        src = lookup(o, w, arg)
        if src == 0 or primitive(w, get(o, src + 16)) == 0:
            return 0
        if consumes == 1:
            use(o, w, src)
        alias(o, w, get(o, src + 32))
        arg = next_node(w, arg)
        if arg != MISSING:
            emit(o, w, L_comma)
    emit(o, w, L_close)
    if count(w, attrs) > 0:
        emit(o, w, L_space)
        render_fragment(s, o, w, attrs)
    emit(o, w, L_lf)
    item = child(w, outputs)
    while item != MISSING:
        if primitive(w, field(w, item, K_type)) == 0 or reserve(o, w, item) == 0:
            return 0
        item = next_node(w, item)
    return 1
'''

CFG = r'''
def block_params(o:mutbuf, w:mutbuf, params:u64) -> u64:
    if kind(w, params) != 5 or count(w, params) > 16:
        return 0
    item = child(w, params)
    while item != MISSING:
        typ = field(w, item, K_type)
        if primitive(w, typ) == 1:
            pos = reserve(o, w, item)
            if pos == 0:
                return 0
            token(o, w, get(o, pos), 0)
            emit(o, w, L_colon)
            token(o, w, typ, 0)
        else:
            pos = record_cell(o, w, item)
            if pos == 0:
                return 0
            part = child(w, get(o, MEMBERS))
            i = 0
            while part != MISSING:
                value = fresh(o)
                put(o, pos + 64 + i * 8, value)
                alias(o, w, value)
                emit(o, w, L_colon)
                token(o, w, field(w, part, K_type), 0)
                part = next_node(w, part)
                i = i + 1
                if part != MISSING:
                    emit(o, w, L_comma)
        item = next_node(w, item)
        if item != MISSING:
            emit(o, w, L_comma)
    return 1

def live_transferred(o:mutbuf, w:mutbuf) -> u64:
    pos = get(o, NEXT)
    while pos > FIRST:
        pos = pos - 128
        if get(o, pos + 8) != get(o, BLOCK):
            return 1
        if get(o, pos + 24) == 0 and scalar(w, get(o, pos + 16)) == 0:
            if get(o, pos + 48) != get(o, EPOCH):
                return 0
    return 1

def transfer(o:mutbuf, w:mutbuf, pos:u64, typ:u64) -> u64:
    if pos == 0 or equivalent(w, get(o, pos + 16), typ) == 0:
        return 0
    if scalar(w, typ) == 0:
        if get(o, pos + 48) == get(o, EPOCH):
            return 0
        put(o, pos + 48, get(o, EPOCH))
    if equivalent(w, typ, get(o, RECORD)) == 1:
        i = 0
        while i < count(w, get(o, MEMBERS)):
            if i != 0:
                emit(o, w, L_comma)
            alias(o, w, get(o, pos + 64 + i * 8))
            i = i + 1
    else:
        alias(o, w, get(o, pos + 32))
    return 1

def route(o:mutbuf, w:mutbuf, edge:u64) -> u64:
    target = field(w, edge, K_target)
    args = field(w, edge, K_args)
    block = child(w, get(o, BLOCKS))
    while block != MISSING and equivalent(w, target, field(w, block, K_id)) == 0:
        block = next_node(w, block)
    params = field(w, block, K_params)
    if block == MISSING or kind(w, params) != 5 or array_size(w, args, count(w, params)) == 0:
        return 0
    put(o, EPOCH, get(o, EPOCH) + 1)
    token(o, w, target, 0)
    emit(o, w, L_open)
    item = child(w, params)
    arg = child(w, args)
    while item != MISSING:
        if transfer(o, w, lookup(o, w, arg), field(w, item, K_type)) == 0:
            return 0
        item = next_node(w, item)
        arg = next_node(w, arg)
        if item != MISSING:
            emit(o, w, L_comma)
    emit(o, w, L_close)
    return live_transferred(o, w)

def terminate(o:mutbuf, w:mutbuf, term:u64) -> u64:
    op = field(w, term, K_op)
    if text_is(w, op, L_ret) == 1:
        values = field(w, term, K_values)
        if shape(w, term, K_op | K_values) == 0 or array_size(w, values, 1) == 0:
            return 0
        pos = lookup(o, w, child(w, values))
        if pos == 0 or scalar(w, get(o, pos + 16)) == 0:
            return 0
        put(o, EPOCH, get(o, EPOCH) + 1)
        emit(o, w, L_ret_open)
        alias(o, w, get(o, pos + 32))
        emit(o, w, L_close)
        return live_transferred(o, w)
    if text_is(w, op, L_jump) == 1:
        if shape(w, term, K_op | K_target | K_args) == 0:
            return 0
        emit(o, w, L_jump_space)
        return route(o, w, term)
    if text_is(w, op, L_branch) == 1:
        if shape(w, term, K_op | K_cond | K_then | K_else) == 0:
            return 0
        left = field(w, term, K_then)
        right = field(w, term, K_else)
        if shape(w, left, K_target | K_args) == 0 or shape(w, right, K_target | K_args) == 0:
            return 0
        cond = lookup(o, w, field(w, term, K_cond))
        if cond == 0 or scalar(w, get(o, cond + 16)) == 0:
            return 0
        emit(o, w, L_branch_space)
        alias(o, w, get(o, cond + 32))
        emit(o, w, L_space)
        if route(o, w, left) == 0:
            return 0
        emit(o, w, L_space)
        return route(o, w, right)
    return 0

def block_body(s:readbuf, o:mutbuf, w:mutbuf, block:u64) -> u64:
    emit(o, w, L_block)
    token(o, w, field(w, block, K_id), 0)
    emit(o, w, L_open)
    if block_params(o, w, field(w, block, K_params)) == 0:
        return 0
    emit(o, w, L_close_lf)
    ops = field(w, block, K_ops)
    if kind(w, ops) != 5 or count(w, ops) > 512:
        return 0
    ins = child(w, ops)
    while ins != MISSING:
        if operation(s, o, w, ins) == 0:
            return 0
        ins = next_node(w, ins)
    emit(o, w, L_indent)
    if terminate(o, w, field(w, block, K_term)) == 0:
        return 0
    emit(o, w, L_lf)
    return 1
'''


def render_document(front, values, keys, module):
    literals = values.copy()
    table = "\ndef scalar(w:mutbuf, node:u64) -> u64:\n"
    for name in sorted(SCALARS):
        literals["scalar_" + name] = name
        table += f"    if text_is(w, node, L_scalar_{name}) == 1:\n        return 1\n"
    table += "    return 0\n"
    body = FRONTEND[:FRONTEND.index("    fields = K_schema")] + front
    body += table + FRONTEND[FRONTEND.index("def parameters("):]
    body = re.sub(r"\b[A-Z]+\b", lambda m: str(CONSTANTS.get(m[0], m[0])), body)
    return core_document(frontend_text=body, literal_values=literals,
                         keys=keys, module=module)


def document():
    return render_document(ROOT + CELLS + STRUCTURE + CFG, VALUES, FIELDS, "record_import")


if __name__ == "__main__":
    PATH.write_text(render_assembly(document()), encoding="utf-8")
    print(PATH.name, PATH.stat().st_size)
