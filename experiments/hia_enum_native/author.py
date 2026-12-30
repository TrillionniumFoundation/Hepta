"""Extend the typed HIA record lowerer with finite generic enum layouts and match."""
from hashlib import sha256
import argparse
from pathlib import Path
import sys

RECORD_BASE = 'a29a07dd44228568e62c4a532a8b410879e679f15ef8db31637586874a1ad984'
TABLES = dict(ENUM=1048648, NVAR=1048656, NTYPE=1048664, BOUND=1048672, U32=5,
              TYPES=1048704, VARIANTS=1048896, CARRY=1096000, TOTAL=1096400)

DECLARATIONS = r'''
def parameter_number(w:mutbuf, name:u64) -> u64:
    i = 0
    while i < get(w, NTYPE):
        if equal(w, get(w, TYPES + i * 24), name) == 1:
            return i + 1
        i = i + 1
    return 0

def variant(w:mutbuf, name:u64) -> u64:
    i = 0
    while i < get(w, NVAR):
        if equal(w, name, get(w, VARIANTS + i * 32)) == 1:
            return VARIANTS + i * 32
        i = i + 1
    return 0

def declare_enum(w:mutbuf, decl:u64) -> u64:
    if get(w, VERSION) != 1 or shape(w, decl, K_name | K_params | K_kind | K_variants) != 1:
        return 0
    name = field(w, decl, K_name)
    if ident(w, name) != 1 or primitive(w, name) != 0 or eq(w, name, 'chain') == 1:
        return 0
    params = field(w, decl, K_params)
    if kind(w, params) != 5 or count(w, params) < 1 or count(w, params) > 5:
        return 0
    put(w, ENUM, 1)
    put(w, BOUND, 0)
    put(w, NTYPE, 0)
    put(w, RECORD_NAME, name)
    item = child(w, params)
    while item != NIL:
        if ident(w, item) != 1 or equal(w, item, name) == 1 or primitive(w, item) != 0 or eq(w, item, 'chain') == 1:
            return 0
        if parameter_number(w, item) != 0:
            return 0
        put(w, TYPES + get(w, NTYPE) * 24, item)
        put(w, NTYPE, get(w, NTYPE) + 1)
        item = next_node(w, item)
    choices = field(w, decl, K_variants)
    if kind(w, choices) != 5 or count(w, choices) < 1 or count(w, choices) > 5:
        return 0
    put(w, NFIELDS, 1)
    put(w, FIELDS + 8, U32)
    put(w, FIELDS + 16, NIL)
    put(w, NVAR, 0)
    item = child(w, choices)
    while item != NIL:
        if declare_variant(w, item) != 1:
            return 0
        item = next_node(w, item)
    return 1

def declare_variant(w:mutbuf, item:u64) -> u64:
    if shape(w, item, K_name | K_fields) != 1:
        return 0
    label = field(w, item, K_name)
    if ident(w, label) != 1 or variant(w, label) != 0:
        return 0
    fields = field(w, item, K_fields)
    start = get(w, NFIELDS)
    if kind(w, fields) != 5 or count(w, fields) + start > 6:
        return 0
    at = VARIANTS + get(w, NVAR) * 32
    put(w, at, label)
    put(w, at + 8, start)
    put(w, at + 16, count(w, fields))
    put(w, at + 24, get(w, NVAR))
    put(w, NVAR, get(w, NVAR) + 1)
    current = child(w, fields)
    while current != NIL:
        if shape(w, current, K_name | K_type) != 1:
            return 0
        name = field(w, current, K_name)
        if ident(w, name) != 1:
            return 0
        i = start
        while i < get(w, NFIELDS):
            if equal(w, name, get(w, FIELDS + i * 24)) == 1:
                return 0
            i = i + 1
        ref = field(w, current, K_type)
        t = primitive(w, ref)
        p = parameter_number(w, ref)
        if t > OWNER or (t == 0 and p == 0):
            return 0
        put(w, FIELDS + i * 24, name)
        put(w, FIELDS + i * 24 + 8, t)
        put(w, FIELDS + i * 24 + 16, ref)
        put(w, FIELDS + 512 + i * 8, p)
        put(w, NFIELDS, i + 1)
        current = next_node(w, current)
    return 1

def instantiate(w:mutbuf, ref:u64) -> u64:
    if shape(w, ref, K_name | K_args) != 1 or equal(w, field(w, ref, K_name), get(w, RECORD_NAME)) != 1:
        return 0
    args = field(w, ref, K_args)
    if array(w, args, get(w, NTYPE)) != 1:
        return 0
    arg = child(w, args)
    at = TYPES
    while arg != NIL:
        t = primitive(w, arg)
        if t == 0 or t > OWNER:
            return 0
        if get(w, BOUND) != 0:
            if get(w, at + 8) != t:
                return 0
        else:
            put(w, at + 8, t)
            put(w, at + 16, arg)
        arg = next_node(w, arg)
        at = at + 24
    if get(w, BOUND) == 0:
        owner = 0
        i = 1
        while i < get(w, NFIELDS):
            idx = get(w, FIELDS + 512 + i * 8)
            if idx != 0:
                pos = TYPES + (idx - 1) * 24
                put(w, FIELDS + i * 24 + 8, get(w, pos + 8))
                put(w, FIELDS + i * 24 + 16, get(w, pos + 16))
            if get(w, FIELDS + i * 24 + 8) == OWNER:
                owner = 1
            i = i + 1
        if owner == 0:
            return 0
        put(w, BOUND, 1)
    return RECORD
'''

MAKE = r'''
def operation(o:mutbuf, w:mutbuf, op:u64, args:u64, attrs:u64, out:u64) -> u64:
    if array(w, out, 1) != 1:
        return 0
    if eq(w, op, 'enum.tag') == 1:
        if count(w, args) != 1 or shape(w, attrs, 0) != 1:
            return 0
        src = value(w, child(w, args))
        if src == 0 or get(w, src + 8) != RECORD:
            return 0
        dst = bind(w, child(w, out), U32)
        if dst == 0:
            return 0
        put(w, dst + 32, get(w, src + 40))
        return 1
    if eq(w, op, 'enum.make') != 1 or shape(w, attrs, K_variant) != 1:
        return 0
    selected = variant(w, field(w, attrs, K_variant))
    if selected == 0 or count(w, args) != get(w, selected + 16):
        return 0
    declaration = child(w, out)
    if instantiate(w, field(w, declaration, K_type)) != RECORD:
        return 0
    i = get(w, selected + 8)
    arg = child(w, args)
    while arg != NIL:
        src = value(w, arg)
        if src == 0 or get(w, src + 8) != get(w, FIELDS + i * 24 + 8):
            return 0
        put(w, FIELDS + 256 + i * 8, get(w, src + 32))
        consume(w, src)
        arg = next_node(w, arg)
        i = i + 1
    dst = bind(w, declaration, RECORD)
    if dst == 0:
        return 0
    put(w, dst + 40, literal(o, w, 0, get(w, selected + 24)))
    i = 1
    while i < get(w, NFIELDS):
        start = get(w, selected + 8)
        part = 0
        if i >= start and i < start + get(w, selected + 16):
            part = get(w, FIELDS + 256 + i * 8)
        elif get(w, FIELDS + i * 24 + 8) == OWNER:
            part = token_owner(o, w)
        else:
            part = literal(o, w, i, 0)
        put(w, dst + 40 + i * 8, part)
        i = i + 1
    return 1

def type_name(o:mutbuf, w:mutbuf, name:u64) -> u64:
    if name == NIL:
        Q('"u32"')
    else:
        string(o, w, name)
    return 0

def literal(o:mutbuf, w:mutbuf, index:u64, number:u64) -> u64:
    separate(o, w)
    name = fresh(w)
    Q('{"args":[],"attrs":{"value":')
    t = get(w, FIELDS + index * 24 + 8)
    if t == BOOL:
        Q('false')
    elif t == 12:
        Q('null')
    else:
        append_byte(o, w, 48 + number)
    Q('},"op":"const","out":[{"name":')
    string(o, w, name)
    Q(',"type":')
    type_name(o, w, get(w, FIELDS + index * 24 + 16))
    Q('}]}')
    return name
'''

CARRIED = r'''
def carried(w:mutbuf, name:u64) -> u64:
    i = 0
    while i < get(w, TOTAL):
        if get(w, CARRY + i * 24) == name:
            return i
        i = i + 1
    return NIL

def remember(w:mutbuf, name:u64, ref:u64) -> u64:
    if carried(w, name) != NIL:
        return 1
    if get(w, TOTAL) >= 16:
        return 0
    at = CARRY + get(w, TOTAL) * 24
    put(w, at, name)
    put(w, at + 8, ref)
    put(w, TOTAL, get(w, TOTAL) + 1)
    return 1

def gather(w:mutbuf, src:u64) -> u64:
    put(w, TOTAL, 0)
    at = DEFS
    while at < DEFS + get(w, NAMES) * 112:
        if get(w, at + 16) == get(w, ACTIVE) and get(w, at + 24) == 0:
            if at == src:
                i = 0
                while i < get(w, NFIELDS):
                    if remember(w, get(w, at + 40 + i * 8), get(w, FIELDS + i * 24 + 16)) != 1:
                        return 0
                    i = i + 1
            else:
                if get(w, at + 8) >= RECORD:
                    return 0
                parent = get(w, 72 + get(w, at) * 56)
                if remember(w, get(w, at + 32), field(w, parent, K_type)) != 1:
                    return 0
        at = at + 112
    return 1

def reserve(w:mutbuf) -> u64:
    base = fresh(w)
    i = 1
    while i < get(w, TOTAL):
        fresh(w)
        i = i + 1
    return base

def mapped(w:mutbuf, base:u64, index:u64) -> u64:
    if base == 0:
        return get(w, CARRY + index * 24)
    return base + index

def carry_list(o:mutbuf, w:mutbuf, base:u64, params:u64) -> u64:
    i = 0
    while i < get(w, TOTAL):
        if i != 0:
            Q(',')
        if params == 1:
            Q('{"name":')
        string(o, w, mapped(w, base, i))
        if params == 1:
            Q(',"type":')
            type_name(o, w, get(w, CARRY + i * 24 + 8))
            Q('}')
        i = i + 1
    return 0

def which_case(w:mutbuf, cases:u64, name:u64) -> u64:
    item = child(w, cases)
    while item != NIL:
        if equal(w, field(w, item, K_variant), name) == 1:
            return item
        item = next_node(w, item)
    return NIL
'''

MATCH = r'''
def decision(o:mutbuf, w:mutbuf, src:u64, before:u64, index:u64) -> u64:
    expected = literal(o, w, 0, index)
    pred = fresh(w)
    separate(o, w)
    Q('{"args":[')
    string(o, w, mapped(w, before, carried(w, get(w, src + 40))))
    Q(',')
    string(o, w, expected)
    Q('],"attrs":{},"op":"compare.eq","out":[{"name":')
    string(o, w, pred)
    Q(',"type":"bool"}]}')
    return pred

def conditional(o:mutbuf, w:mutbuf, pred:u64, before:u64, left:u64, right:u64) -> u64:
    Q('{"cond":')
    string(o, w, pred)
    Q(',"else":{"args":[')
    carry_list(o, w, before, 0)
    Q('],"target":')
    string(o, w, right)
    Q('},"op":"branch","then":{"args":[')
    carry_list(o, w, before, 0)
    Q('],"target":')
    string(o, w, left)
    Q('}}}')
    return 0

def begin_generated(o:mutbuf, w:mutbuf, name:u64) -> u64:
    Q(',{"id":')
    string(o, w, name)
    Q(',"ops":[')
    put(w, FIRST, 1)
    return 0

def end_generated(o:mutbuf, w:mutbuf, base:u64) -> u64:
    Q('],"params":[')
    carry_list(o, w, base, 1)
    Q('],"term":')
    return 0

def render_arm(o:mutbuf, w:mutbuf, src:u64, alt:u64, case:u64, base:u64) -> u64:
    start = get(w, alt + 8)
    width = get(w, alt + 16)
    i = 1
    while i < get(w, NFIELDS):
        if i < start or i >= start + width:
            if get(w, FIELDS + i * 24 + 8) == OWNER:
                separate(o, w)
                Q('{"args":[')
                string(o, w, base + carried(w, get(w, src + 40 + i * 8)))
                Q('],"attrs":{},"op":"owner.drop","out":[]}')
        i = i + 1
    end_generated(o, w, base)
    return arm_jump(o, w, src, case, base, start, width)

def arm_jump(o:mutbuf, w:mutbuf, src:u64, case:u64, base:u64, start:u64, width:u64) -> u64:
    target = field(w, case, K_target)
    label = block_by_name(w, target)
    if label == NIL:
        return 0
    args = field(w, case, K_args)
    params = field(w, label, K_params)
    if kind(w, args) != 5 or count(w, args) + width != count(w, params):
        return 0
    param = child(w, params)
    Q('{"args":[')
    i = 0
    while i < width:
        if i != 0:
            Q(',')
        if get(w, FIELDS + (start + i) * 24 + 8) != primitive(w, field(w, param, K_type)):
            return 0
        slot = carried(w, get(w, src + 40 + (start + i) * 8))
        if slot == NIL:
            return 0
        string(o, w, base + slot)
        i = i + 1
        param = next_node(w, param)
    arg = child(w, args)
    while arg != NIL:
        at = value(w, arg)
        if at == 0 or get(w, at + 8) != primitive(w, field(w, param, K_type)):
            return 0
        if get(w, at + 8) >= OWNER:
            if get(w, at + 96) == case:
                return 0
            put(w, at + 96, case)
        if i != 0:
            Q(',')
        slot = carried(w, get(w, at + 32))
        if slot == NIL:
            return 0
        string(o, w, base + slot)
        arg = next_node(w, arg)
        param = next_node(w, param)
        i = i + 1
    Q('],"op":"jump","target":')
    string(o, w, target)
    Q('}}')
    return transferred(w, case)

def match_blocks(s:readbuf, o:mutbuf, w:mutbuf, block:u64, term:u64) -> u64:
    if shape(w, term, K_op | K_value | K_cases) != 1:
        return 0
    src = value(w, field(w, term, K_value))
    if src == 0 or get(w, src + 8) != RECORD:
        return 0
    cases = field(w, term, K_cases)
    if array(w, cases, get(w, NVAR)) != 1 or gather(w, src) != 1:
        return 0
    consume(w, src)
    i = 0
    before = 0
    while i < get(w, NVAR):
        alt = VARIANTS + i * 32
        case = which_case(w, cases, get(w, alt))
        if shape(w, case, K_variant | K_args | K_target) != 1:
            return 0
        arm = reserve(w)
        left = fresh(w)
        pred = decision(o, w, src, before, i)
        after = reserve(w)
        right = fresh(w)
        if i == 0:
            if end_original(s, o, w, block) != 1:
                return 0
        else:
            end_generated(o, w, before)
        conditional(o, w, pred, before, left, right)
        begin_generated(o, w, left)
        if render_arm(o, w, src, alt, case, arm) != 1:
            return 0
        begin_generated(o, w, right)
        before = after
        i = i + 1
    end_generated(o, w, before)
    Q('{"code":"user","op":"trap"}}')
    return 1
'''


def generate(root, base):
    path = base / 'author.py'
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != RECORD_BASE:
        raise ValueError('unexpected record author')
    ns = dict(__name__='hia_record_author')
    exec(compile(raw, str(path), 'exec'), ns)
    from tools import generate_hia_core_json_frontend as json_hia
    json_hia.KEYS += ('variants', 'variant', 'cases')
    ns['CONSTANTS'].update(TABLES)

    def edit(name, original, replacement):
        if ns[name].count(original) != 1:
            raise ValueError('record source changed: '+original)
        ns[name] = ns[name].replace(original, replacement)

    edit('BODY', '    put(w, LOANS, 0)', '    put(w, LOANS, 0)\n    put(w, ENUM, 0)')
    edit('BODY', '    record = child(w, types)', '''    record = child(w, types)
    if eq(w, field(w, record, K_kind), 'enum') == 1:
        return declare_enum(w, record)''')
    edit('BODY', '    if kind(w, ref) == 4:', '''    if get(w, ENUM) != 0:
        if kind(w, ref) == 4:
            return primitive(w, ref)
        return instantiate(w, ref)
    if kind(w, ref) == 4:''')
    edit('BODY', '    if get(w, 48) != 0:', '''    if get(w, ENUM) != 0 and get(w, BOUND) == 0:
        return INVALID
    if get(w, 48) != 0:''')
    edit('RECORDS', '        return primitive_op(s, o, w, ins)', '''        return primitive_op(s, o, w, ins)
    if get(w, ENUM) != 0:
        return operation(o, w, op, args, attrs, out)''')
    edit('FLOW', '            string(o, w, get(w, FIELDS + i * 24 + 16))',
         '            type_name(o, w, get(w, FIELDS + i * 24 + 16))')
    edit('FLOW', """    Q('],"params":[')""", """    term = field(w, block, K_term)
    if get(w, ENUM) != 0 and eq(w, field(w, term, K_op), 'match') == 1:
        return match_blocks(s, o, w, block, term)
    if end_original(s, o, w, block) != 1:
        return 0
    if terminate(o, w, term) != 1:
        return 0
    Q('}')
    return 1

def end_original(s:readbuf, o:mutbuf, w:mutbuf, block:u64) -> u64:
    Q('],"params":[')""")
    edit('FLOW', """    if terminate(o, w, field(w, block, K_term)) != 1:
        return 0
    Q('}')
    return 1""", '    return 1')
    ns['FLOW'] += DECLARATIONS + MAKE + CARRIED + MATCH
    result = ns['generate'](root)
    if not result.startswith(b'hia-asm.v1 hepta.hia.program.v9 record_lower\n'):
        raise ValueError('unexpected module profile')
    return result.replace(b' record_lower\n', b' nominal_lower\n', 1)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root', type=Path)
    cli.add_argument('records', type=Path)
    opts = cli.parse_args()
    sys.path.insert(0, str(opts.root.resolve()))
    sys.stdout.buffer.write(generate(opts.root.resolve(), opts.records.resolve()))
