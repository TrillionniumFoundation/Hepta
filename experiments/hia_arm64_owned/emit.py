# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Author a primitive, checked Core to Linux AArch64 ET_REL emitter in HIA."""
import ast
from pathlib import Path
import sys


OPS = (
    "const", "borrow.read", "borrow.mut", "loan.end", "owner.drop", "owner.move",
    "buffer.load", "buffer.store", "buffer.len", "buffer.new", "buffer.try_new",
    "buffer.copy_range", "buffer.move_within", "int.add.wrap", "int.sub.wrap", "int.mul.wrap",
    "int.add.checked", "int.sub.checked", "int.div.checked", "int.cast", "bit.xor",
    "bit.and", "bool.and", "compare.eq", "compare.ne", "compare.lt", "compare.le",
    "compare.gt", "compare.ge", "select", "call", "ret", "jump", "branch", "trap", "chain.empty", "int.mul.checked",
    "int.shr.checked", "chain.is_empty", "chain.try_push", "chain.pop",
    "chain.head_mut", "chain.head_read", "buffer.fill_range",
)

# Retain the decoded arena below MAP and all symbol records in o until
# emission ends. Per node, [MAP+16*i, +8] holds slot/PC and size/site.
# Branch records hold (instruction offset,target node). CALL maps
# function nodes to internal body offsets. The public entry sets
# x10/x11 to the current cursor and end of its local storage arena.
BODY = r'''
def emit_core(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(o) < 4194304 or length(w) < 4194304 or length(s) > 262144:
        return INVALID
    if widen(core_admission(s, o, w)) != 0 or get(w, 8) > 17000:
        return INVALID
    if get(o, 24) < 1 or get(o, 24) > 9:
        return INVALID
    fill_range(w, META, 1024, 0)
    store_word(w, PC, 64)
    fn = child(w, field(w, 0, K_functions))
    ordinal = 1
    while fn != NONE:
        put(o, 96, ordinal << 32)
        if generate_function(s, w, o, fn) == 0 or load_word(w, ERROR) != 0:
            return INVALID
        ordinal = ordinal + 1
        fn = next_node(w, fn)
    patch(w)
    return object_file(w, o)

def slot(w:mutbuf, node:u64) -> u64:
    return load_word(w, MAP + node*16)

def assign(w:mutbuf, node:u64, value:u64) -> u64:
    store_word(w, MAP + node*16, value)
    return 0

def extra(w:mutbuf, node:u64) -> u64:
    return load_word(w, MAP + node*16 + 8)

def width(typ:u64) -> u64:
    if typ == 5:
        return 8
    if typ == 7 or typ == 3:
        return 32
    if typ == 4 or typ == 8 or typ == 10 or typ == 14:
        return 64
    if typ == 11:
        return 1
    if typ == 13 or typ == 15 or typ == 16:
        return 128
    return 0

def write32(region:mutbuf, pos:u64, val:u64) -> u64:
    store(region, pos, val)
    store(region, pos+1, val >> 8)
    store(region, pos+2, val >> 16)
    store(region, pos+3, val >> 24)
    return 0

def emit(w:mutbuf, value:u64) -> u64:
    here = load_word(w, PC)
    if here >= 524288:
        store_word(w, ERROR, 1)
        return 0
    store_word(w, IMAGE + here, value & 4294967295)
    store_word(w, PC, here + 4)
    return here

def reloc(w:mutbuf, opcode:u64, node:u64) -> u64:
    n = load_word(w, FIXES)
    if n >= 4096:
        store_word(w, ERROR, 1)
        return 0
    store_word(w, FIX+16*n, emit(w, opcode))
    store_word(w, FIX+16*n+8, node)
    store_word(w, FIXES, n+1)
    return 1

def patch(w:mutbuf) -> u64:
    n = 0
    while n < load_word(w, FIXES):
        start = load_word(w, FIX+16*n)
        node = load_word(w, FIX+16*n+8)
        target = slot(w, node)
        pos = IMAGE+start
        if (load_word(w, pos) & 2147483648) != 0:
            target = load_word(w, CALL+node*8)
        encoded = load_word(w, pos) | (((target-start) >> 2) & 67108863)
        write32(w, pos, encoded)
        n = n + 1
    return 1

def mem(w:mutbuf, read:u64, reg:u64, offset:u64) -> u64:
    return emit(w, choose(read == 1, 0xf94003e0, 0xf90003e0) | ((offset >> 3) << 10) | reg)

def narrow(w:mutbuf, reg:u64, bits:u64) -> u64:
    if bits < 64:
        emit(w, 0xd3400000 | ((bits - 1) << 10) | (reg << 5) | reg)
    return 1

def guard(w:mutbuf, cc:u64, reason:u64) -> u64:
    emit(w, 0x54000040 | cc)
    return emit(w, 0xd4200000 | (reason << 5))

def prepare(w:mutbuf, array:u64) -> u64:
    v = child(w, array)
    while v != NONE:
        here = load_word(w, NEXT)
        if here >= 24576 or width(value_type(w, v)) == 0:
            return 0
        assign(w, v, here)
        store_word(w, MAP+v*16+8, 0)
        store_word(w, NEXT, here + 16)
        v = next_node(w, v)
    return 1

def plan(w:mutbuf, fn:u64) -> u64:
    store_word(w, NEXT, 1024)
    returns = field(w, fn, K_returns)
    result = child(w, returns)
    public = choose(count(w, returns) == 1, 1, 0)
    while result != NONE:
        t = type_id(w, result)
        if width(t) == 0:
            return 0
        if t >= 13:
            public = 0
        result = next_node(w, result)
    b = child(w, field(w, fn, K_blocks))
    param = child(w, field(w, b, K_params))
    words = 0
    while param != NONE:
        t = value_type(w, param)
        if t == 13 or t == 14:
            public = 0
        words = words + choose(width(t) == 128, 2, 1)
        param = next_node(w, param)
    if words > 8:
        public = 0
    if exported(w, fn) == 1:
        if public == 0:
            return 0
    elif child(w, field(w, 0, K_exports)) != NONE:
        public = 0
    store_word(w, WRAP, 0)
    effect = child(w, field(w, fn, K_effects))
    while effect != NONE:
        if text_is(w, effect, 5, 427071138913, 0, 0) != 0:
            store_word(w, WRAP, public)
        effect = next_node(w, effect)
    if same_text(w, field(w, b, K_id), field(w, fn, K_entry)) == 0:
        return 0
    ix = 0
    while b != NONE:
        if count(w, field(w, b, K_params)) > 32 or prepare(w, field(w, b, K_params)) == 0:
            return 0
        store_word(w, META+256+ix*8, b)
        ins = child(w, field(w, b, K_ops))
        while ins != NONE:
            if prepare(w, field(w, ins, K_out)) == 0:
                return 0
            op = opcode(w, field(w, ins, K_op))
            if op == 0:
                return 0
            ins = next_node(w, ins)
        ix = ix + 1
        b = next_node(w, b)
    store_word(w, PAGES, (load_word(w, NEXT) - 1) >> 12)
    return 1

def enter_values(w:mutbuf, array:u64, params:u64) -> u64:
    v = child(w, array)
    reg = 0
    while v != NONE:
        bits = width(value_type(w, v))
        if reg >= 10 or (bits == 128 and reg >= 9):
            return 0
        if params == 1:
            if value_type(w, v) == 3:
                emit(w, 0x93407c00 | (reg << 5) | reg)
            else:
                narrow(w, reg, bits)
        mem(w, 0, reg, slot(w, v))
        reg = reg + 1
        if bits == 128:
            mem(w, 0, reg, slot(w, v) + 8)
            reg = reg + 1
        v = next_node(w, v)
    return 1

def fetch(w:mutbuf, o:mutbuf, array:u64) -> u64:
    name = child(w, array)
    reg = 0
    while name != NONE:
        v = definition(w, o, name)
        bits = width(value_type(w, v))
        if reg >= 10 or (bits == 128 and reg >= 9):
            return 0
        mem(w, 1, reg, slot(w, v))
        reg = reg + 1
        if bits == 128:
            mem(w, 1, reg, slot(w, v)+8)
            reg = reg + 1
        name = next_node(w, name)
    return 1

def generate_function(s:readbuf, w:mutbuf, o:mutbuf, fn:u64) -> u64:
    blocks = field(w, fn, K_blocks)
    if count(w, blocks) > 96 or plan(w, fn) == 0:
        return 0
    assign(w, fn, load_word(w, PC))
    if load_word(w, WRAP) == 1:
        i = 0
        while i < 4:
            emit(w, 0xd14007ff)
            emit(w, 0xf90003fe)
            i = i + 1
        emit(w, 0x910043ea)
        emit(w, 0x914013eb)
        emit(w, 0x94000004)
        emit(w, 0xf94003fe)
        emit(w, 0x914013ff)
        emit(w, 0xd65f03c0)
    store_word(w, CALL+fn*8, load_word(w, PC))
    i = 0
    while i <= load_word(w, PAGES):
        emit(w, 0xd14007ff)
        emit(w, 0xf90003fe)
        i = i + 1
    b = child(w, blocks)
    if enter_values(w, field(w, b, K_params), 1) == 0:
        return 0
    ix = 0
    while b != NONE:
        assign(w, b, load_word(w, PC))
        store_word(w, INDEX, ix)
        ins = child(w, field(w, b, K_ops))
        while ins != NONE:
            if apply(s, w, o, ins) == 0:
                return 0
            ins = next_node(w, ins)
        if terminate(w, o, field(w, b, K_term)) == 0:
            return 0
        b = next_node(w, b)
        ix = ix + 1
    store_word(w, MAP+fn*16+8, load_word(w, PC) - slot(w, fn))
    return 1

def move_args(w:mutbuf, o:mutbuf, edge:u64) -> u64:
    target = symbol(w, o, field(w, edge, K_target), 2, 0, 0)
    b = load_word(w, META+256+target*8)
    args = field(w, edge, K_args)
    params = field(w, b, K_params)
    phase = 0
    while phase < 2:
        i = 0
        while i < count(w, args):
            actual = definition(w, o, item(w, args, i))
            source = slot(w, actual)
            dest = 16+16*i
            if phase == 1:
                source = dest
                dest = slot(w, item(w, params, i))
            mem(w, 1, 0, source)
            mem(w, 0, 0, dest)
            if value_type(w, actual) == 13 or value_type(w, actual) > 14:
                mem(w, 1, 0, source+8)
                mem(w, 0, 0, dest+8)
            i = i + 1
        phase = phase + 1
    return reloc(w, 0x14000000, b)

def terminate(w:mutbuf, o:mutbuf, t:u64) -> u64:
    op = opcode(w, field(w, t, K_op))
    if op == OP_ret:
        if fetch(w, o, field(w, t, K_values)) == 0:
            return 0
        emit(w, 0xf94003fe)
        emit(w, 0x914003ff | ((load_word(w, PAGES)+1) << 10))
        emit(w, 0xd65f03c0)
        return 1
    if op == OP_trap:
        if text_is(w, field(w, t, K_code), 4, 1919251317, 0, 0) == 0:
            return 0
        emit(w, 0xd4200020)
        return 1
    if op == OP_jump:
        return move_args(w, o, t)
    if op == OP_branch:
        mem(w, 1, 0, slot(w, definition(w, o, field(w, t, K_cond))))
        at = emit(w, 0)
        if move_args(w, o, field(w, t, K_then)) == 0:
            return 0
        write32(w, IMAGE+at, 0xb4000000 | ((load_word(w, PC)-at) << 3))
        return move_args(w, o, field(w, t, K_else))
    return 0

def allocate(w:mutbuf, optional:u64) -> u64:
    emit(w, 0xcb0a0162)
    emit(w, 0xd2820008)
    emit(w, 0xeb08005f)
    emit(w, 0x9a889042)
    emit(w, 0xeb02001f)
    if optional == 1:
        emit(w, 0x9a9f87e2)
        emit(w, 0x9a9f9001)
    else:
        guard(w, 9, 3)
        emit(w, 0xaa0003e1)
    emit(w, 0xaa0a03e0)
    emit(w, 0x8b01014a)
    emit(w, 0xaa0103e3)
    emit(w, 0xb4000083)
    emit(w, 0xd1000463)
    emit(w, 0x3823681f)
    emit(w, 0xb5ffffc3)
    return 1

def chain(w:mutbuf, op:u64) -> u64:
    if op == OP_chain_try_push:
        emit(w, 0xd2800003)
        emit(w, 0x91001d49)
        emit(w, 0x927df129)
        emit(w, 0xcb090168)
        emit(w, 0xf100611f)
        emit(w, 0x54000123)
        emit(w, 0xf9000120)
        emit(w, 0xf9000521)
        emit(w, 0xf9000922)
        emit(w, 0x9100612a)
        emit(w, 0xaa0903e0)
        emit(w, 0xd2800001)
        emit(w, 0xd2800002)
        emit(w, 0xd2800023)
    elif op == OP_chain_pop:
        emit(w, 0xd2800001)
        emit(w, 0xd2800002)
        emit(w, 0xd2800003)
        emit(w, 0xb40000a0)
        emit(w, 0xf9400401)
        emit(w, 0xf9400802)
        emit(w, 0xf9400000)
        emit(w, 0xd2800023)
    elif op == OP_chain_is_empty:
        emit(w, 0xf100001f)
        emit(w, 0x9a9f17e0)
    else:
        emit(w, 0xb5000040)
        emit(w, 0xd4200040)
        emit(w, 0xf9400801)
        emit(w, 0xf9400400)
    return 1

def fill_bytes(w:mutbuf) -> u64:
    emit(w, 0xeb01005f)
    guard(w, 9, 2)
    emit(w, 0xcb020021)
    emit(w, 0xeb01007f)
    guard(w, 9, 2)
    emit(w, 0x8b020000)
    emit(w, 0xb4000083)
    emit(w, 0xd1000463)
    emit(w, 0x38236804)
    emit(w, 0xb5ffffc3)
    return 1

def range_op(w:mutbuf, moving:u64) -> u64:
    if moving == 1:
        emit(w, 0xaa0403e6)
        emit(w, 0xaa0303e5)
        emit(w, 0xaa0203e4)
        emit(w, 0xaa0103e3)
        emit(w, 0xaa0003e2)
    emit(w, 0xeb01009f)
    guard(w, 9, 2)
    emit(w, 0xcb040027)
    emit(w, 0xeb0700df)
    guard(w, 9, 2)
    emit(w, 0xeb0300bf)
    guard(w, 9, 2)
    emit(w, 0xcb050067)
    emit(w, 0xeb0700df)
    guard(w, 9, 2)
    emit(w, 0x8b040000)
    emit(w, 0x8b050042)
    emit(w, 0xb4000186)
    emit(w, 0xeb02001f)
    emit(w, 0x540000c8)
    emit(w, 0x38401444)
    emit(w, 0x38001404)
    emit(w, 0xf10004c6)
    emit(w, 0x54ffffa1)
    emit(w, 0x14000005)
    emit(w, 0xd10004c6)
    emit(w, 0x38666844)
    emit(w, 0x38266804)
    emit(w, 0xb5ffffa6)
    return 1

def number(s:readbuf, w:mutbuf, value:u64) -> u64:
    n = 0
    if kind(w, value) == 2:
        n = 1
    if kind(w, value) == 3:
        p = get(w, 64 + value*56 + 24)
        bound = p + count(w, value)
        while p < bound:
            ch = byte(s, p)
            if ch < 48 or ch > 57:
                return 0
            n = n*10 + ch - 48
            p = p + 1
    emit(w, 0xd2800000 | ((n & 65535) << 5))
    emit(w, 0xf2a00000 | (((n >> 16) & 65535) << 5))
    emit(w, 0xf2c00000 | (((n >> 32) & 65535) << 5))
    emit(w, 0xf2e00000 | ((n >> 48) << 5))
    return 1

def compute(w:mutbuf, op:u64, to_type:u64, from_type:u64, attrs:u64) -> u64:
    bits = width(to_type)
    signed = choose(from_type == 3 or from_type == 4, 1, 0)
    checked = 0
    if signed == 1 or to_type == 3 or to_type == 4:
        if op == OP_int_cast:
            if cast_mode(w, child(w, attrs)) == 1:
                return 0
        elif op == OP_int_sub_checked and to_type == 3:
            emit(w, 0xcb010000)
            emit(w, 0x93407c01)
            emit(w, 0xeb01001f)
            guard(w, 0, 4)
            return 1
        elif op != OP_select and (op < OP_compare_eq or op > OP_compare_ge):
            return 0
    if op == OP_int_add_wrap:
        emit(w, 0x8b010000)
    elif op == OP_int_sub_wrap:
        emit(w, 0xcb010000)
    elif op == OP_int_mul_wrap:
        emit(w, 0x9b017c00)
    elif op == OP_int_mul_checked:
        emit(w, 0x9bc17c02)
        emit(w, 0xb4000042)
        emit(w, 0xd4200080)
        emit(w, 0x9b017c00)
        checked = 1
    elif op == OP_int_add_checked:
        emit(w, 0xab010000)
        guard(w, 3, 4)
        checked = 1
    elif op == OP_int_sub_checked:
        emit(w, 0xeb010000)
        guard(w, 2, 4)
    elif op == OP_int_shr_checked:
        emit(w, 0xf100003f | (bits << 10))
        guard(w, 3, 4)
        emit(w, 0x9ac12400)
    elif op == OP_int_div_checked:
        emit(w, 0xb5000041)
        emit(w, 0xd42000a0)
        emit(w, 0x9ac10800)
    elif op == OP_int_cast:
        checked = choose(cast_mode(w, child(w, attrs)) == 1, 1, 0)
    elif op == OP_bit_xor:
        emit(w, 0xca010000)
    elif op == OP_bit_and or op == OP_bool_and:
        emit(w, 0x8a010000)
    elif op == OP_select:
        emit(w, 0xf100001f)
        emit(w, 0x9a821020)
    elif op >= OP_compare_eq and op <= OP_compare_ge:
        emit(w, 0xeb01001f)
        cc = 0
        if op == OP_compare_ne:
            cc = 1
        elif op == OP_compare_lt:
            cc = choose(signed == 1, 11, 3)
        elif op == OP_compare_le:
            cc = choose(signed == 1, 13, 9)
        elif op == OP_compare_gt:
            cc = choose(signed == 1, 12, 8)
        elif op == OP_compare_ge:
            cc = choose(signed == 1, 10, 2)
        emit(w, 0x9a9f07e0 | ((cc ^ 1) << 12))
    else:
        return 0
    if bits < 64 and checked != 0:
        emit(w, 0xd340fc01 | (bits << 16))
        emit(w, 0xb4000041)
        emit(w, 0xd4200080)
    if to_type == 3:
        emit(w, 0x93407c00)
        return 1
    return narrow(w, 0, bits)

def apply(s:readbuf, w:mutbuf, o:mutbuf, ins:u64) -> u64:
    op = opcode(w, field(w, ins, K_op))
    attrs = field(w, ins, K_attrs)
    outputs = field(w, ins, K_out)
    if op == OP_loan_end or op == OP_owner_drop:
        return 1
    if fetch(w, o, field(w, ins, K_args)) == 0:
        return 0
    if op == OP_const:
        if number(s, w, child(w, attrs)) == 0:
            return 0
    elif op == OP_chain_empty:
        emit(w, 0xd2800000)
    elif op >= OP_chain_is_empty and op <= OP_chain_head_read:
        chain(w, op)
    elif op == OP_buffer_new or op == OP_buffer_try_new:
        allocate(w, choose(op == OP_buffer_try_new, 1, 0))
    elif op == OP_buffer_fill_range:
        fill_bytes(w)
    elif op == OP_buffer_load or op == OP_buffer_store:
        emit(w, 0xeb01005f)
        guard(w, 3, 2)
        emit(w, choose(op == OP_buffer_load, 0x38626800, 0x38226803))
    elif op == OP_buffer_len:
        emit(w, 0xaa0103e0)
    elif op == OP_buffer_copy_range or op == OP_buffer_move_within:
        range_op(w, choose(op == OP_buffer_move_within, 1, 0))
    elif op == OP_call:
        target = callee(w, o, child(w, attrs))
        if target == NONE or reloc(w, 0x94000000, target) == 0:
            return 0
    elif op != OP_borrow_read and op != OP_borrow_mut and op != OP_owner_move:
        if count(w, outputs) != 1 or compute(w, op, value_type(w, child(w, outputs)), value_type(w, argument(w, o, ins, 0)), attrs) == 0:
            return 0
    return enter_values(w, outputs, 0)

def exported(w:mutbuf, fn:u64) -> u64:
    e = child(w, field(w, 0, K_exports))
    while e != NONE:
        if same_text(w, field(w, fn, K_name), e) != 0:
            return 1
        e = next_node(w, e)
    return 0

def object_file(w:mutbuf, o:mutbuf) -> u64:
    text_end = load_word(w, PC)
    syms = (text_end+7) & 18446744073709551608
    functions = field(w, 0, K_functions)
    size = 24 * (count(w, functions)+1)
    strings = syms + size
    fill_range(o, 0, 1048576, 0)
    pos = 64
    while pos < text_end:
        store_word(o, pos, load_word(w, IMAGE+pos))
        pos = pos+8
    index = 1
    cursor = strings + 1
    binding = 0
    locals_count = 1
    while binding < 2:
        fn = child(w, functions)
        while fn != NONE:
            if exported(w, fn) == binding:
                name = field(w, fn, K_name)
                entry = syms + 24*index
                store_word(o, entry, (cursor-strings) | ((2 + binding*16) << 32) | (1 << 48))
                store_word(o, entry+8, slot(w, fn)-64)
                store_word(o, entry+16, extra(w, fn))
                j = 0
                while j < count(w, name):
                    store(o, cursor, byte(w, get(w, 64+56*name+24)+j))
                    cursor = cursor + 1
                    j = j + 1
                cursor = cursor + 1
                index = index + 1
            fn = next_node(w, fn)
        if binding == 0:
            locals_count = index
        binding = binding + 1
    section_names(o, cursor)
    table = (cursor + NAMES + 7) & 18446744073709551608
    store_word(o, 0, 0x10102464c457f)
    store_word(o, 16, 0x100b70001)
    store_word(o, 40, table)
    store_word(o, 48, 64 << 32)
    store_word(o, 56, 0x0004000500400000)
    section(o, table+64, 1, 1, 6, 64, text_end-64, 4)
    section(o, table+128, 7, 2, 0, syms, size, 8)
    store_word(o, table+168, 3 | (locals_count << 32))
    store_word(o, table+184, 24)
    section(o, table+192, 15, 3, 0, strings, cursor-strings, 1)
    section(o, table+256, 23, 3, 0, cursor, NAMES, 1)
    return table+320

def section(o:mutbuf, p:u64, name:u64, typ:u64, flags:u64, off:u64, size:u64, align:u64) -> u64:
    store_word(o, p, name | (typ << 32))
    store_word(o, p+8, flags)
    store_word(o, p+24, off)
    store_word(o, p+32, size)
    store_word(o, p+48, align)
    return 1
'''

def source(root):
    sys.path[:0] = [str(root/"experiments/hia_a64_self"), str(root)]
    from author import source as render
    from tools.generate_hia_core_admission import source_program, KEYS, packed
    names = b"\0.text\0.symtab\0.strtab\0.shstrtab\0"
    fields = {"K_"+name: 1 << i for i, name in enumerate(KEYS)}
    fields.update({"OP_"+name.replace(".", "_"): i for i, name in enumerate(OPS, 1)})
    fields.update(MAP=1500000, META=1900000, FIX=2000000, IMAGE=2200000, CALL=3000000, NAMES=len(names),
                  NONE=2**64-1)
    for i, name in enumerate(("PC", "NEXT", "FIXES", "INDEX", "PAGES", "ERROR", "WRAP")):
        fields[name] = fields["META"] + 8*i
    body = BODY + "\ndef opcode(w:mutbuf, tag:u64) -> u64:\n"
    for i, op in enumerate(OPS, 1):
        body += "    if text_is(w, tag, " + ", ".join(map(str,packed(op))) + ") == 1:\n"
        body += f"        return {i}\n"
    body += "    return 0\n\ndef section_names(o:mutbuf, p:u64) -> u64:\n"
    for i in range(0, len(names), 8):
        body += f"    store_word(o, p+{i}, {int.from_bytes(names[i:i+8], 'little')})\n"
    body += "    return 0\n"

    class Replace(ast.NodeTransformer):
        def visit_Name(self, node):
            return ast.Constant(fields[node.id]) if node.id in fields else node

    nodes = ast.fix_missing_locations(Replace().visit(ast.parse(body)))
    admission = ast.parse(source_program())
    for fn in admission.body:
        if fn.name == "get":
            fn.body = ast.parse("return load_word(w, index)").body
        if fn.name == "put":
            fn.body = ast.parse("store_word(w, index, value)\nreturn value").body
    combined = ast.unparse(nodes) + "\n" + ast.unparse(admission)
    return render(text=combined, module="selfhost_exec")


if __name__ == "__main__":
    sys.stdout.buffer.write(source(Path(sys.argv[1]).resolve(strict=True)))
