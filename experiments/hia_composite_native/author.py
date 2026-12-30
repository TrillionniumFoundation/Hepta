"""Generate record lowering as ordinary HIA v9 assembly using the repository HIA builder."""
import argparse
import ast
from pathlib import Path
import sys

# The JSON decoder uses [0, 64 + 56 * nodes + input_bytes). Bounded by 589888.
# The lowering tables start at 1 MiB. All offsets are relative to the scratch buffer.
CONSTANTS = dict(NIL=(1 << 64)-1, HEADER=1048576, RECORD_NAME=1048576, NFIELDS=1048584,
                 LOANS=1048592, NAMES=1048600, ACTIVE=1048608, SERIAL=1048616, VERSION=1048624,
                 BLOCKS=1048632, FIRST=1048640, DEFS=1052672, FIELDS=1049600, FRESH=1048576,
                 BOOL=1, SIZE=2, U8=3, OWNER=13, READ=14, MUT=15, RECORD=64, PART=256)
TYPES = ('bool', 'usize', 'u8', 'u16', 'u32', 'u64', 'i8', 'i16', 'i32', 'i64',
         'isize', 'unit', 'buffer', 'readbuf', 'mutbuf')
PRIMITIVES = ('const', 'buffer.try_new', 'buffer.new', 'buffer.len', 'buffer.load',
              'buffer.store', 'borrow.read', 'borrow.mut', 'owner.move', 'owner.drop',
              'loan.end', 'int.add.wrap', 'int.sub.wrap', 'int.mul.wrap', 'int.add.checked')

BODY = r'''
def lower(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) > 131072 or length(w) < 1110016 or length(o) < 1048576:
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
    put(w, LOANS, 0)
    put(w, NAMES, 0)
    put(w, SERIAL, 0)
    if shape(w, 0, K_schema | K_module | K_types | K_functions) != 1:
        return INVALID
    schema = field(w, 0, K_schema)
    if eq(w, schema, 'hepta.hia.composite.v1') == 1:
        put(w, VERSION, 1)
    elif eq(w, schema, 'hepta.hia.composite.v3') == 1:
        put(w, VERSION, 3)
    else:
        return INVALID
    module = field(w, 0, K_module)
    if ident(w, module) != 1 or declaration(w, field(w, 0, K_types)) != 1:
        return INVALID
    functions = field(w, 0, K_functions)
    if array(w, functions, 1) != 1:
        return INVALID
    fn = child(w, functions)
    if signature(w, fn) != 1:
        return INVALID
    Q('{"exports":[')
    string(o, w, field(w, fn, K_name))
    Q('],"functions":[{"blocks":[')
    block = child(w, get(w, BLOCKS))
    while block != NIL:
        if lower_block(s, o, w, block) != 1:
            return INVALID
        block = next_node(w, block)
        if block != NIL:
            Q(',')
    Q('],"effects":')
    render_fragment(s, o, w, field(w, fn, K_effects))
    Q(',"entry":')
    string(o, w, field(w, fn, K_entry))
    Q(',"name":')
    string(o, w, field(w, fn, K_name))
    Q(',"params":')
    render_fragment(s, o, w, field(w, fn, K_params))
    Q(',"returns":')
    render_fragment(s, o, w, field(w, fn, K_returns))
    Q('}],"module":')
    string(o, w, module)
    if get(w, VERSION) == 1:
        Q(',"schema":"hepta.hia.program.v6"}')
    else:
        Q(',"schema":"hepta.hia.program.v7"}')
    if get(w, 48) != 0:
        return NO_SPACE
    return get(w, 56)

def array(w:mutbuf, node:u64, n:u64) -> u64:
    return choose(kind(w, node) == 5 and count(w, node) == n, 1, 0)

def equal(w:mutbuf, x:u64, y:u64) -> u64:
    if kind(w, x) != 4 or kind(w, y) != 4 or count(w, x) != count(w, y):
        return 0
    a = get(w, 88 + x * 56)
    b = get(w, 88 + y * 56)
    i = 0
    while i < count(w, x):
        if byte(w, a + i) != byte(w, b + i):
            return 0
        i = i + 1
    return 1

def ident(w:mutbuf, x:u64) -> u64:
    if kind(w, x) != 4 or count(w, x) == 0 or count(w, x) > 128:
        return 0
    at = get(w, 88 + x * 56)
    if count(w, x) >= 11 and match_prefix(w, at, 'h2internal_') == 1:
        return 0
    if count(w, x) >= 6 and match_prefix(w, at, '__hia_') == 1:
        return 0
    i = 0
    while i < count(w, x):
        c = byte(w, at + i)
        if c != 95 and (c < 65 or c > 90) and (c < 97 or c > 122):
            if i == 0 or c < 48 or c > 57:
                return 0
        i = i + 1
    return 1

def match_prefix(w:mutbuf, at:u64, n:u64, a:u64, b:u64, c:u64) -> u64:
    return same(w, at, n, n, a, b, c)

def find_field(w:mutbuf, name:u64) -> u64:
    i = 0
    while i < get(w, NFIELDS):
        if equal(w, name, get(w, FIELDS + i * 24)) == 1:
            return i
        i = i + 1
    return NIL

def declaration(w:mutbuf, types:u64) -> u64:
    if array(w, types, 1) != 1:
        return 0
    record = child(w, types)
    if shape(w, record, K_params | K_name | K_fields | K_kind) != 1:
        return 0
    if eq(w, field(w, record, K_kind), 'record') != 1 or array(w, field(w, record, K_params), 0) != 1:
        return 0
    name = field(w, record, K_name)
    if ident(w, name) != 1 or primitive(w, name) != 0 or eq(w, name, 'chain') == 1:
        return 0
    put(w, RECORD_NAME, name)
    fields = field(w, record, K_fields)
    if kind(w, fields) != 5 or count(w, fields) == 0 or count(w, fields) > 6:
        return 0
    put(w, NFIELDS, 0)
    item = child(w, fields)
    owned = 0
    while item != NIL:
        if shape(w, item, K_name | K_type) != 1:
            return 0
        key = field(w, item, K_name)
        if ident(w, key) != 1 or find_field(w, key) != NIL:
            return 0
        ref = field(w, item, K_type)
        t = primitive(w, ref)
        if t == 0:
            return 0
        if t == OWNER:
            owned = 1
        if t == READ or t == MUT:
            put(w, LOANS, 1)
        at = FIELDS + get(w, NFIELDS) * 24
        put(w, at, key)
        put(w, at + 8, t)
        put(w, at + 16, ref)
        put(w, NFIELDS, get(w, NFIELDS) + 1)
        item = next_node(w, item)
    return owned

def type_of(w:mutbuf, ref:u64) -> u64:
    if kind(w, ref) == 4:
        if equal(w, ref, get(w, RECORD_NAME)) == 1:
            return RECORD
        return primitive(w, ref)
    if get(w, VERSION) != 3 or get(w, LOANS) != 0:
        return 0
    if shape(w, ref, K_partial | K_initialized) != 1:
        return 0
    if equal(w, field(w, ref, K_partial), get(w, RECORD_NAME)) != 1:
        return 0
    initialized = field(w, ref, K_initialized)
    if kind(w, initialized) != 5 or count(w, initialized) > get(w, NFIELDS):
        return 0
    mask = 0
    item = child(w, initialized)
    while item != NIL:
        index = find_field(w, item)
        if index == NIL:
            return 0
        bit = 1 << index
        if bit <= mask:
            return 0
        mask = mask | bit
        item = next_node(w, item)
    return PART + mask

def lookup(w:mutbuf, name:u64) -> u64:
    at = DEFS
    while at < DEFS + get(w, NAMES) * 112:
        if equal(w, get(w, at), name) == 1:
            return at
        at = at + 112
    return 0

def value(w:mutbuf, name:u64) -> u64:
    at = lookup(w, name)
    if at == 0 or get(w, at + 16) != get(w, ACTIVE) or get(w, at + 24) != 0:
        return 0
    return at

def define(w:mutbuf, param:u64) -> u64:
    if shape(w, param, K_name | K_type) != 1 or get(w, NAMES) >= 384:
        return 0
    name = field(w, param, K_name)
    if ident(w, name) != 1 or lookup(w, name) != 0:
        return 0
    t = type_of(w, field(w, param, K_type))
    if t == 0:
        return 0
    at = DEFS + get(w, NAMES) * 112
    put(w, NAMES, get(w, NAMES) + 1)
    put(w, at, name)
    put(w, at + 8, t)
    put(w, at + 16, get(w, ACTIVE))
    put(w, at + 24, 0)
    put(w, at + 32, name)
    put(w, at + 96, 0)
    return at

def bind(w:mutbuf, param:u64, expected:u64) -> u64:
    at = define(w, param)
    if at == 0 or get(w, at + 8) != expected:
        return 0
    return at

def consume(w:mutbuf, at:u64) -> u64:
    if get(w, at + 8) >= OWNER:
        put(w, at + 24, 1)
    return 0

def fresh(w:mutbuf) -> u64:
    put(w, SERIAL, get(w, SERIAL) + 1)
    return FRESH + get(w, SERIAL)

def block_by_name(w:mutbuf, name:u64) -> u64:
    item = child(w, get(w, BLOCKS))
    while item != NIL:
        if equal(w, field(w, item, K_id), name) == 1:
            return item
        item = next_node(w, item)
    return NIL

def signature(w:mutbuf, fn:u64) -> u64:
    if shape(w, fn, K_name | K_params | K_returns | K_effects | K_entry | K_blocks) != 1:
        return 0
    if ident(w, field(w, fn, K_name)) != 1:
        return 0
    blocks = field(w, fn, K_blocks)
    if kind(w, blocks) != 5 or count(w, blocks) == 0 or count(w, blocks) > 8:
        return 0
    put(w, BLOCKS, blocks)
    entry = block_by_name(w, field(w, fn, K_entry))
    if entry == NIL:
        return 0
    params = field(w, fn, K_params)
    returns = field(w, fn, K_returns)
    if kind(w, params) != 5 or kind(w, returns) != 5 or kind(w, field(w, fn, K_effects)) != 5:
        return 0
    item = child(w, returns)
    while item != NIL:
        t = primitive(w, item)
        if t == 0 or t >= OWNER:
            return 0
        item = next_node(w, item)
    block = child(w, blocks)
    while block != NIL:
        if shape(w, block, K_id | K_params | K_ops | K_term) != 1:
            return 0
        key = field(w, block, K_id)
        if ident(w, key) != 1 or block_by_name(w, key) != block:
            return 0
        put(w, ACTIVE, block)
        if parameters(w, field(w, block, K_params), choose(block == entry, params, NIL)) != 1:
            return 0
        block = next_node(w, block)
    return 1

def parameters(w:mutbuf, params:u64, signature:u64) -> u64:
    if kind(w, params) != 5 or count(w, params) > 16:
        return 0
    if signature != NIL and count(w, signature) != count(w, params):
        return 0
    ref = child(w, signature)
    item = child(w, params)
    while item != NIL:
        at = define(w, item)
        if at == 0:
            return 0
        t = get(w, at + 8)
        if t > RECORD:
            return 0
        if signature != NIL:
            if t >= OWNER or shape(w, ref, K_name | K_type) != 1:
                return 0
            if equal(w, field(w, ref, K_name), get(w, at)) != 1 or primitive(w, field(w, ref, K_type)) != t:
                return 0
            ref = next_node(w, ref)
        if t == RECORD:
            i = 0
            while i < get(w, NFIELDS):
                put(w, at + 40 + i * 8, fresh(w))
                i = i + 1
        item = next_node(w, item)
    return 1
'''

RECORDS = r'''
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
    if eq(w, op, 'record.make') == 1:
        if shape(w, attrs, 0) != 1 or array(w, out, 1) != 1 or count(w, args) != get(w, NFIELDS):
            return 0
        return make(w, child(w, args), child(w, out))
    if eq(w, op, 'record.begin') == 1:
        if shape(w, attrs, 0) != 1 or array(w, out, 1) != 1 or count(w, args) != 0:
            return 0
        at = bind(w, child(w, out), PART)
        if at == 0:
            return 0
        put(w, at + 32, token_owner(o, w))
        return 1
    if count(w, args) < 1:
        return 0
    src = value(w, child(w, args))
    if src == 0 or get(w, src + 8) < RECORD:
        return 0
    if eq(w, op, 'record.insert') == 1:
        if shape(w, attrs, K_field) != 1 or count(w, args) != 2 or count(w, out) != 1:
            return 0
        other = value(w, next_node(w, child(w, args)))
        return insert(w, src, other, child(w, out), field(w, attrs, K_field))
    if count(w, args) != 1:
        return 0
    if eq(w, op, 'record.take') == 1:
        if shape(w, attrs, K_field) != 1 or count(w, out) != 2 or get(w, VERSION) != 3 or get(w, LOANS) != 0:
            return 0
        return take(o, w, src, child(w, out), field(w, attrs, K_field))
    if eq(w, op, 'record.get') == 1:
        if shape(w, attrs, K_field) != 1 or count(w, out) != 1:
            return 0
        idx = find_field(w, field(w, attrs, K_field))
        if idx == NIL or get(w, FIELDS + idx * 24 + 8) >= OWNER:
            return 0
        if (available(w, src) & (1 << idx)) == 0:
            return 0
        return alias(w, child(w, out), src, idx)
    if shape(w, attrs, 0) != 1:
        return 0
    if eq(w, op, 'record.unpack') == 1:
        if get(w, src + 8) != RECORD or count(w, out) != get(w, NFIELDS):
            return 0
        return unpack(w, src, child(w, out))
    if eq(w, op, 'record.finish') == 1:
        if get(w, src + 8) != PART + (1 << get(w, NFIELDS)) - 1 or count(w, out) != 1:
            return 0
        dst = bind(w, child(w, out), RECORD)
        if dst == 0:
            return 0
        copy_fields(w, dst, src)
        drop_token(o, w, src)
        return 1
    if eq(w, op, 'record.abandon') == 1:
        if get(w, src + 8) != PART or count(w, out) != 0:
            return 0
        drop_token(o, w, src)
        return 1
    return 0

def make(w:mutbuf, arg:u64, param:u64) -> u64:
    # Consume each resource before reading the next field. A repeated owner fails.
    i = 0
    while arg != NIL:
        at = value(w, arg)
        if at == 0 or get(w, at + 8) != get(w, FIELDS + i * 24 + 8):
            return 0
        consume(w, at)
        put(w, FIELDS + 256 + i * 8, get(w, at + 32))
        arg = next_node(w, arg)
        i = i + 1
    dst = bind(w, param, RECORD)
    if dst == 0:
        return 0
    i = 0
    while i < get(w, NFIELDS):
        put(w, dst + 40 + i * 8, get(w, FIELDS + 256 + i * 8))
        i = i + 1
    return 1

def alias(w:mutbuf, param:u64, src:u64, i:u64) -> u64:
    dst = bind(w, param, get(w, FIELDS + i * 24 + 8))
    if dst == 0:
        return 0
    put(w, dst + 32, get(w, src + 40 + i * 8))
    return 1

def unpack(w:mutbuf, src:u64, param:u64) -> u64:
    i = 0
    while param != NIL:
        if alias(w, param, src, i) != 1:
            return 0
        param = next_node(w, param)
        i = i + 1
    consume(w, src)
    return 1

def available(w:mutbuf, src:u64) -> u64:
    t = get(w, src + 8)
    if t == RECORD:
        return (1 << get(w, NFIELDS)) - 1
    return t - PART

def copy_fields(w:mutbuf, dst:u64, src:u64) -> u64:
    mask = available(w, src)
    i = 0
    while i < get(w, NFIELDS):
        if (mask & (1 << i)) != 0:
            put(w, dst + 40 + i * 8, get(w, src + 40 + i * 8))
        i = i + 1
    return 0

def insert(w:mutbuf, src:u64, other:u64, param:u64, key:u64) -> u64:
    if get(w, src + 8) < PART or other == 0:
        return 0
    i = find_field(w, key)
    if i == NIL or get(w, FIELDS + i * 24 + 8) != get(w, other + 8):
        return 0
    bit = 1 << i
    if (available(w, src) & bit) != 0:
        return 0
    dst = bind(w, param, get(w, src + 8) + bit)
    if dst == 0:
        return 0
    copy_fields(w, dst, src)
    put(w, dst + 32, get(w, src + 32))
    put(w, dst + 40 + i * 8, get(w, other + 32))
    consume(w, src)
    consume(w, other)
    return 1

def take(o:mutbuf, w:mutbuf, src:u64, out:u64, key:u64) -> u64:
    i = find_field(w, key)
    if i == NIL:
        return 0
    mask = available(w, src)
    if (mask & (1 << i)) == 0:
        return 0
    typ = get(w, FIELDS + i * 24 + 8)
    dst = bind(w, out, typ)
    rest = bind(w, next_node(w, out), PART + mask - (1 << i))
    if dst == 0 or rest == 0:
        return 0
    copy_fields(w, rest, src)
    token = get(w, src + 32)
    if get(w, src + 8) == RECORD:
        token = token_owner(o, w)
    put(w, rest + 32, token)
    name = get(w, src + 40 + i * 8)
    if typ == OWNER:
        moved = fresh(w)
        separate(o, w)
        Q('{"args":[')
        string(o, w, name)
        Q('],"attrs":{},"op":"owner.move","out":[{"name":')
        string(o, w, moved)
        Q(',"type":"buffer"}]}')
        name = moved
    put(w, dst + 32, name)
    consume(w, src)
    return 1

def token_owner(o:mutbuf, w:mutbuf) -> u64:
    zero = fresh(w)
    owner = fresh(w)
    ok = fresh(w)
    separate(o, w)
    Q('{"args":[],"attrs":{"value":0},"op":"const","out":[{"name":')
    string(o, w, zero)
    Q(',"type":"usize"}]}')
    separate(o, w)
    Q('{"args":[')
    string(o, w, zero)
    Q('],"attrs":{},"op":"buffer.try_new","out":[{"name":')
    string(o, w, owner)
    Q(',"type":"buffer"},{"name":')
    string(o, w, ok)
    Q(',"type":"bool"}]}')
    return owner

def drop_token(o:mutbuf, w:mutbuf, src:u64) -> u64:
    separate(o, w)
    Q('{"args":[')
    string(o, w, get(w, src + 32))
    Q('],"attrs":{},"op":"owner.drop","out":[]}')
    consume(w, src)
    return 0

def primitive_op(s:readbuf, o:mutbuf, w:mutbuf, ins:u64) -> u64:
    op = field(w, ins, K_op)
    attrs = field(w, ins, K_attrs)
    if eq(w, op, 'const') == 1:
        if shape(w, attrs, K_value) != 1 or kind(w, field(w, attrs, K_value)) > 3:
            return 0
    elif shape(w, attrs, 0) != 1:
        return 0
    eating = eq(w, op, 'owner.move') | eq(w, op, 'owner.drop') | eq(w, op, 'loan.end')
    separate(o, w)
    Q('{"args":[')
    arg = child(w, field(w, ins, K_args))
    while arg != NIL:
        at = value(w, arg)
        if at == 0 or get(w, at + 8) >= RECORD:
            return 0
        string(o, w, get(w, at + 32))
        if eating == 1:
            consume(w, at)
        arg = next_node(w, arg)
        if arg != NIL:
            Q(',')
    Q('],"attrs":')
    render_fragment(s, o, w, attrs)
    Q(',"op":')
    string(o, w, op)
    Q(',"out":')
    out = field(w, ins, K_out)
    param = child(w, out)
    while param != NIL:
        dst = define(w, param)
        if dst == 0 or get(w, dst + 8) >= RECORD:
            return 0
        param = next_node(w, param)
    render_fragment(s, o, w, out)
    Q('}')
    return 1
'''

FLOW = r'''
def lower_block(s:readbuf, o:mutbuf, w:mutbuf, block:u64) -> u64:
    put(w, ACTIVE, block)
    put(w, FIRST, 1)
    Q('{"id":')
    string(o, w, field(w, block, K_id))
    Q(',"ops":[')
    ops = field(w, block, K_ops)
    if kind(w, ops) != 5 or count(w, ops) > 128:
        return 0
    item = child(w, ops)
    while item != NIL:
        if instruction(s, o, w, item) != 1:
            return 0
        item = next_node(w, item)
    Q('],"params":[')
    param = child(w, field(w, block, K_params))
    while param != NIL:
        at = lookup(w, field(w, param, K_name))
        if at == 0:
            return 0
        if get(w, at + 8) == RECORD:
            flatten(o, w, at, 1)
        else:
            render_fragment(s, o, w, param)
        param = next_node(w, param)
        if param != NIL:
            Q(',')
    Q('],"term":')
    if terminate(o, w, field(w, block, K_term)) != 1:
        return 0
    Q('}')
    return 1

def flatten(o:mutbuf, w:mutbuf, at:u64, declaration:u64) -> u64:
    i = 0
    while i < get(w, NFIELDS):
        if i != 0:
            Q(',')
        if declaration == 1:
            Q('{"name":')
        string(o, w, get(w, at + 40 + i * 8))
        if declaration == 1:
            Q(',"type":')
            string(o, w, get(w, FIELDS + i * 24 + 16))
            Q('}')
        i = i + 1
    return 0

def transferred(w:mutbuf, edge:u64) -> u64:
    at = DEFS
    while at < DEFS + get(w, NAMES) * 112:
        if get(w, at + 16) == get(w, ACTIVE) and get(w, at + 8) >= OWNER and get(w, at + 24) == 0:
            if edge == 0 or get(w, at + 96) != edge:
                return 0
        at = at + 112
    return 1

def transfer(o:mutbuf, w:mutbuf, edge:u64, jump:u64) -> u64:
    target = field(w, edge, K_target)
    label = block_by_name(w, target)
    if label == NIL:
        return 0
    params = field(w, label, K_params)
    args = field(w, edge, K_args)
    if array(w, args, count(w, params)) != 1:
        return 0
    arg = child(w, args)
    param = child(w, params)
    Q('{"args":[')
    while arg != NIL:
        src = value(w, arg)
        if src == 0 or get(w, src + 8) != type_of(w, field(w, param, K_type)):
            return 0
        if get(w, src + 8) >= OWNER:
            if get(w, src + 96) == edge:
                return 0
            put(w, src + 96, edge)
        if get(w, src + 8) == RECORD:
            flatten(o, w, src, 0)
        else:
            string(o, w, get(w, src + 32))
        arg = next_node(w, arg)
        param = next_node(w, param)
        if arg != NIL:
            Q(',')
    Q('],')
    if jump == 1:
        Q('"op":"jump",')
    Q('"target":')
    string(o, w, target)
    Q('}')
    return transferred(w, edge)

def terminate(o:mutbuf, w:mutbuf, term:u64) -> u64:
    op = field(w, term, K_op)
    if eq(w, op, 'jump') == 1:
        if shape(w, term, K_op | K_args | K_target) != 1:
            return 0
        return transfer(o, w, term, 1)
    if eq(w, op, 'branch') == 1:
        if shape(w, term, K_op | K_cond | K_then | K_else) != 1:
            return 0
        cond = value(w, field(w, term, K_cond))
        if cond == 0 or get(w, cond + 8) != BOOL:
            return 0
        left = field(w, term, K_then)
        right = field(w, term, K_else)
        if shape(w, left, K_args | K_target) != 1 or shape(w, right, K_args | K_target) != 1:
            return 0
        Q('{"cond":')
        string(o, w, get(w, cond + 32))
        Q(',"else":')
        if transfer(o, w, right, 0) != 1:
            return 0
        Q(',"op":"branch","then":')
        if transfer(o, w, left, 0) != 1:
            return 0
        Q('}')
        return 1
    if eq(w, op, 'ret') != 1 or shape(w, term, K_op | K_values) != 1:
        return 0
    values = field(w, term, K_values)
    if kind(w, values) != 5:
        return 0
    Q('{"op":"ret","values":[')
    arg = child(w, values)
    while arg != NIL:
        src = value(w, arg)
        if src == 0 or get(w, src + 8) >= OWNER:
            return 0
        string(o, w, get(w, src + 32))
        arg = next_node(w, arg)
        if arg != NIL:
            Q(',')
    Q(']}')
    return transferred(w, 0)

def separate(o:mutbuf, w:mutbuf) -> u64:
    if get(w, FIRST) == 0:
        Q(',')
    put(w, FIRST, 0)
    return 0

def string(o:mutbuf, w:mutbuf, name:u64) -> u64:
    if name >= FRESH:
        Q('"h2internal_')
        n = name - FRESH
        divisor = 1000
        started = 0
        while divisor > 0:
            digit = 0
            while n >= divisor:
                n = n - divisor
                digit = digit + 1
            if digit != 0 or started == 1 or divisor == 1:
                append_byte(o, w, 48 + digit)
                started = 1
            if divisor == 1000:
                divisor = 100
            elif divisor == 100:
                divisor = 10
            elif divisor == 10:
                divisor = 1
            else:
                divisor = 0
        Q('"')
    else:
        append_string(o, w, get(w, 88 + name * 56), count(w, name))
    return 0
'''


def generate(root):
    sys.path[:0] = [str(root / 'experiments/hia_a64_self'), str(root)]
    from author import source
    from tools import generate_hia_core_json_frontend as json_hia
    json_hia.KEYS += ('types', 'fields', 'kind', 'field', 'initialized', 'partial', 'value')
    literals = {}

    def literal(text):
        key = 'fragment' + str(len(literals))
        literals[key] = text
        return ast.Name(id='L_'+key, ctx=ast.Load())

    class Expand(ast.NodeTransformer):
        def visit_Expr(self, node):
            call = node.value
            if isinstance(call, ast.Call) and call.func.id == 'Q':
                value = call.args[0].value
                parts = []
                for i in range(0, len(value), 24):
                    part = ast.parse('emit(o, w)').body[0]
                    part.value.args.append(literal(value[i:i+24]))
                    parts.append(part)
                return parts
            return self.generic_visit(node)

        def visit_Call(self, node):
            node = self.generic_visit(node)
            if node.func.id in ('eq', 'match_prefix'):
                if node.func.id == 'eq':
                    node.func.id = 'text_is'
                node.args[-1] = literal(node.args[-1].value)
            return node

        def visit_Name(self, node):
            if node.id in CONSTANTS:
                return ast.Constant(CONSTANTS[node.id])
            return node

    text = BODY + RECORDS + FLOW
    for func, values in [('primitive', TYPES), ('allowed', PRIMITIVES)]:
        text += f'\ndef {func}(w:mutbuf, x:u64) -> u64:\n'
        for i, name in enumerate(values, 1):
            result = i if func == 'primitive' else 1
            text += f'    if eq(w, x, {name!r}) == 1:\n        return {result}\n'
        text += '    return 0\n'
    front = ast.unparse(ast.fix_missing_locations(Expand().visit(ast.parse(text))))
    front += '\n' + json_hia.FRONTEND[json_hia.FRONTEND.index('def kind('):]
    program = json_hia.source_program(frontend_text=front, literal_values=literals)
    return source(text=program, module='record_lower')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    opts = parser.parse_args()
    sys.stdout.buffer.write(generate(opts.root.resolve(strict=True)))
