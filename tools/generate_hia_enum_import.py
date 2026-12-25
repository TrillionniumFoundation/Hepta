"""Author the HIA owned-enum entry, sharing the record entry's checked SSA spine.

Each variant has one generic field instantiated with buffer. Branch forwarding
uses the declared enum type. A match is exhaustive and its sole payload is
transferred exactly once after the inactive padding is dropped.
"""
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_record_import import (
    ROOT, CELLS, STRUCTURE, CFG, FIELDS, VALUES, render_document,
)


PATH = Path(__file__).resolve().parents[1] / "examples/hia_bootstrap/enum_import.hepta"
KEYS = FIELDS + ("variants", "variant", "cases", "value")
LITERALS = dict(VALUES, enum_kind="enum", enum_make="enum.make", match="match",
                uint=":u32", owner=":buffer", constant=':u32 = const() {"value":',
                end_value="}\n", compare=":bool = compare.eq(", invalid="  trap user",
                branch_line="  branch ", jump_line="  jump ")

DECL = r'''
def declaration(o:mutbuf, w:mutbuf, decl:u64) -> u64:
    if shape(w, decl, K_name | K_params | K_kind | K_variants) == 0:
        return 0
    name = field(w, decl, K_name)
    if identifier(w, name) == 0 or primitive(w, name) == 1 or text_is(w, name, L_chain) == 1:
        return 0
    variants = field(w, decl, K_variants)
    params = field(w, decl, K_params)
    if text_is(w, field(w, decl, K_kind), L_enum_kind) == 0 or kind(w, variants) != 5:
        return 0
    if count(w, variants) < 2 or count(w, variants) > 4 or array_size(w, params, count(w, variants)) == 0:
        return 0
    item = child(w, variants)
    param = child(w, params)
    while item != MISSING:
        if shape(w, item, K_name | K_fields) == 0:
            return 0
        key = field(w, item, K_name)
        if identifier(w, key) == 0 or identifier(w, param) == 0 or equivalent(w, name, param) == 1:
            return 0
        if primitive(w, param) == 1 or text_is(w, param, L_chain) == 1:
            return 0
        first = child(w, variants)
        earlier = child(w, params)
        while first != item:
            if equivalent(w, field(w, first, K_name), key) == 1 or equivalent(w, earlier, param) == 1:
                return 0
            first = next_node(w, first)
            earlier = next_node(w, earlier)
        fields = field(w, item, K_fields)
        part = child(w, fields)
        if array_size(w, fields, 1) == 0 or shape(w, part, K_name | K_type) == 0:
            return 0
        if identifier(w, field(w, part, K_name)) == 0 or equivalent(w, field(w, part, K_type), param) == 0:
            return 0
        item = next_node(w, item)
        param = next_node(w, param)
    put(o, RECORD, name)
    put(o, MEMBERS, variants)
    return 1

def enum_type(o:mutbuf, w:mutbuf, typ:u64) -> u64:
    if shape(w, typ, K_name | K_args) == 0 or equivalent(w, get(o, RECORD), field(w, typ, K_name)) == 0:
        return 0
    args = field(w, typ, K_args)
    if array_size(w, args, count(w, get(o, MEMBERS))) == 0:
        return 0
    arg = child(w, args)
    while arg != MISSING:
        if text_is(w, arg, L_buf) == 0:
            return 0
        arg = next_node(w, arg)
    return 1

def tag_literal(o:mutbuf, w:mutbuf, index:u64) -> u64:
    value = fresh(o)
    emit(o, w, L_indent)
    alias(o, w, value)
    emit(o, w, L_constant)
    append_byte(o, w, 48 + index)
    emit(o, w, L_end_value)
    return value

def construct(o:mutbuf, w:mutbuf, args:u64, outputs:u64, attrs:u64) -> u64:
    if count(w, args) != 1 or count(w, outputs) != 1 or shape(w, attrs, K_variant) == 0:
        return 0
    item = child(w, outputs)
    if enum_type(o, w, field(w, item, K_type)) == 0:
        return 0
    pos = lookup(o, w, child(w, args))
    if pos == 0 or text_is(w, get(o, pos + 16), L_buf) == 0:
        return 0
    use(o, w, pos)
    dest = reserve(o, w, item)
    if dest == 0:
        return 0
    variant = field(w, attrs, K_variant)
    current = child(w, get(o, MEMBERS))
    index = 0
    while current != MISSING and equivalent(w, variant, field(w, current, K_name)) == 0:
        index = index + 1
        current = next_node(w, current)
    if current == MISSING:
        return 0
    put(o, dest + 64, tag_literal(o, w, index))
    i = 0
    while i < count(w, get(o, MEMBERS)):
        v = get(o, pos + 32)
        if i != index:
            v = new_empty(o, w)
        put(o, dest + 72 + 8 * i, v)
        i = i + 1
    return 1

def formals(o:mutbuf, w:mutbuf, first:u64) -> u64:
    alias(o, w, first)
    emit(o, w, L_uint)
    i = 1
    while i <= count(w, get(o, MEMBERS)):
        emit(o, w, L_comma)
        alias(o, w, first + i)
        emit(o, w, L_owner)
        i = i + 1
    return 1

def block_params(o:mutbuf, w:mutbuf, params:u64) -> u64:
    if kind(w, params) != 5 or count(w, params) > 16:
        return 0
    item = child(w, params)
    while item != MISSING:
        pos = reserve(o, w, item)
        if pos == 0:
            return 0
        typ = get(o, pos + 16)
        if primitive(w, typ) == 1:
            token(o, w, get(o, pos), 0)
            emit(o, w, L_colon)
            token(o, w, typ, 0)
        else:
            if enum_type(o, w, typ) == 0:
                return 0
            i = 0
            while i <= count(w, get(o, MEMBERS)):
                put(o, pos + 64 + i * 8, fresh(o))
                i = i + 1
            formals(o, w, get(o, pos + 64))
        item = next_node(w, item)
        if item != MISSING:
            emit(o, w, L_comma)
    return 1

def transfer(o:mutbuf, w:mutbuf, pos:u64, typ:u64) -> u64:
    if pos == 0:
        return 0
    if scalar(w, typ) == 0:
        if get(o, pos + 48) == get(o, EPOCH):
            return 0
        put(o, pos + 48, get(o, EPOCH))
    if enum_type(o, w, typ) == 1:
        if enum_type(o, w, get(o, pos + 16)) == 0:
            return 0
        i = 0
        while i <= count(w, get(o, MEMBERS)):
            if i != 0:
                emit(o, w, L_comma)
            alias(o, w, get(o, pos + 64 + i * 8))
            i = i + 1
    else:
        if equivalent(w, get(o, pos + 16), typ) == 0:
            return 0
        alias(o, w, get(o, pos + 32))
    return 1
'''

MATCH = r'''
def arm_target(o:mutbuf, w:mutbuf, cases:u64, variant:u64) -> u64:
    item = child(w, cases)
    while item != MISSING:
        if equivalent(w, field(w, item, K_variant), field(w, variant, K_name)) == 1:
            if shape(w, item, K_variant | K_target | K_args) == 0 or array_size(w, field(w, item, K_args), 0) == 0:
                return MISSING
            target = field(w, item, K_target)
            block = child(w, get(o, BLOCKS))
            while block != MISSING:
                if equivalent(w, target, field(w, block, K_id)) == 1:
                    params = field(w, block, K_params)
                    if array_size(w, params, 1) == 0 or text_is(w, field(w, child(w, params), K_type), L_buf) == 0:
                        return MISSING
                    return target
                block = next_node(w, block)
            return MISSING
        item = next_node(w, item)
    return MISSING

def arm_header(o:mutbuf, w:mutbuf, start:u64) -> u64:
    emit(o, w, L_block)
    alias(o, w, start + count(w, get(o, MEMBERS)) + 1)
    emit(o, w, L_open)
    formals(o, w, start)
    emit(o, w, L_close_lf)
    return 0

def arm_jump(o:mutbuf, w:mutbuf, start:u64, first:u64) -> u64:
    alias(o, w, start + count(w, get(o, MEMBERS)) + 1)
    emit(o, w, L_open)
    alias(o, w, first)
    i = 1
    while i <= count(w, get(o, MEMBERS)):
        emit(o, w, L_comma)
        alias(o, w, first + i)
        i = i + 1
    emit(o, w, L_close)
    return 0

def arm_release(o:mutbuf, w:mutbuf, start:u64, selected:u64, target:u64) -> u64:
    arm_header(o, w, start)
    i = 0
    while i < count(w, get(o, MEMBERS)):
        if i != selected:
            emit(o, w, L_dispose)
            alias(o, w, start + 1 + i)
            emit(o, w, L_close_lf)
        i = i + 1
    emit(o, w, L_jump_line)
    token(o, w, target, 0)
    emit(o, w, L_open)
    alias(o, w, start + 1 + selected)
    emit(o, w, L_close_lf)
    return 0

def decision(o:mutbuf, w:mutbuf, i:u64, first:u64, target:u64) -> u64:
    arm = fresh(o)
    put(o, SERIAL, arm + count(w, get(o, MEMBERS)) + 1)
    expected = tag_literal(o, w, i)
    result = fresh(o)
    emit(o, w, L_indent)
    alias(o, w, result)
    emit(o, w, L_compare)
    alias(o, w, first)
    emit(o, w, L_comma)
    alias(o, w, expected)
    emit(o, w, L_close_lf)
    other = fresh(o)
    put(o, SERIAL, other + count(w, get(o, MEMBERS)) + 1)
    emit(o, w, L_branch_line)
    alias(o, w, result)
    emit(o, w, L_space)
    arm_jump(o, w, arm, first)
    emit(o, w, L_space)
    arm_jump(o, w, other, first)
    emit(o, w, L_lf)
    arm_release(o, w, arm, i, target)
    arm_header(o, w, other)
    return other

def dispatch(o:mutbuf, w:mutbuf, term:u64) -> u64:
    if shape(w, term, K_op | K_value | K_cases) == 0:
        return 0
    block = get(o, BLOCK)
    if array_size(w, field(w, block, K_params), 1) == 0 or array_size(w, field(w, block, K_ops), 0) == 0:
        return 0
    pos = lookup(o, w, field(w, term, K_value))
    if pos == 0 or enum_type(o, w, get(o, pos + 16)) == 0:
        return 0
    cases = field(w, term, K_cases)
    if array_size(w, cases, count(w, get(o, MEMBERS))) == 0:
        return 0
    item = child(w, get(o, MEMBERS))
    first = get(o, pos + 64)
    index = 0
    while item != MISSING:
        target = arm_target(o, w, cases, item)
        if target == MISSING:
            return 0
        first = decision(o, w, index, first, target)
        item = next_node(w, item)
        index = index + 1
    emit(o, w, L_invalid)
    return 1
'''


def document():
    # Only the declaration, nominal operations and formals change. Exhaustive
    # dispatch owns its entire decision chain, including the invalid-tag trap.
    head = ROOT[:ROOT.index("def declaration(")] + ROOT[ROOT.index("def fresh("):]
    head = head.replace("if text_is(w, schema, L_v1) == 0 and get(o, PARTIAL) == 0:",
                        "if text_is(w, schema, L_v1) == 0:")
    cells = CELLS[:CELLS.index("def full(")] + CELLS[CELLS.index("def new_empty("):CELLS.index("def move_out(")]
    operation = STRUCTURE[STRUCTURE.index("def operation("):STRUCTURE.index("    if text_is(w, op, L_insert)")]
    operation += """    if text_is(w, op, L_enum_make) == 1:
        return construct(o, w, args, outputs, attrs)
"""
    operation += STRUCTURE[STRUCTURE.index("    if text_is(w, op, L_call)"):]
    cfg = CFG[CFG.index("def live_transferred("):CFG.index("def transfer(")] + CFG[CFG.index("def route("):]
    end = "    emit(o, w, L_indent)\n    if terminate(o, w, field(w, block, K_term)) == 0:\n        return 0"
    assert cfg.count(end) == 1
    cfg = cfg.replace(end, """    term = field(w, block, K_term)
    if text_is(w, field(w, term, K_op), L_match) == 1:
        if dispatch(o, w, term) == 0:
            return 0
    else:
        emit(o, w, L_indent)
        if terminate(o, w, term) == 0:
            return 0""")
    return render_document(head + cells + DECL + operation + MATCH + cfg,
                           LITERALS, KEYS, "enum_import")


if __name__ == "__main__":
    PATH.write_text(render_assembly(document()), encoding="utf-8")
    print(PATH.name, PATH.stat().st_size)
