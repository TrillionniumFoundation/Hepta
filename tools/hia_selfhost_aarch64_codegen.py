"""HIA authoring source for a distinct A64 selfhost output target.

These functions execute in the compiled HIA compiler. They write real A64
instructions and CALL26 relocations; no assembler, LLVM or host code generator
participates in a compilation performed by the resulting compiler image.
The retained scanner, verifier, ownership rules and resource budgets are supplied
by generate_hia_selfhost_aarch64, with a separately bound source identity.
"""
from __future__ import annotations


SOURCE = r'''
def a64_register(reg:u64) -> u64:
    return (313494142585353 >> (reg * 8)) & 255

def a64_constant(o:mutbuf, w:mutbuf, reg:u64, value:u64) -> u64:
    half = 0
    opcode = 3531603968
    while half < 4:
        emit4(o, w, opcode | (half << 21) | (((value >> (half * 16)) & 65535) << 5) | reg)
        opcode = 4068474880
        half = half + 1
    return 0

def a64_guard(o:mutbuf, w:mutbuf, condition:u64) -> u64:
    emit4(o, w, 1409286144 | (2 << 5) | condition)
    emit4(o, w, 3558866944)
    return 0

def wrapper(o:mutbuf, w:mutbuf) -> u64:
    emit4(o, w, 2847898621)
    emit4(o, w, 2432697341)
    emit4(o, w, 3506439167 | (64 << 10))
    i = 0
    while i < 6:
        emit4(o, w, 2852127712 | (i << 16) | 9)
        mem(o, w, 137, 0, 5, 0 - 64 + i * 8)
        i = i + 1
    mem(o, w, 141, 7, 5, 0 - 64)
    mem(o, w, 141, 6, 5, 0 - 8)
    a64_constant(o, w, 2, CALL_BUDGET)
    relocation(o, w, 1, 0)
    mem(o, w, 139, 0, 5, 0 - 8)
    emit4(o, w, 2852127712 | (9 << 16))
    emit4(o, w, 2432697279)
    emit4(o, w, 2831252477)
    emit4(o, w, 3596551104)
    return 0

def function_start(o:mutbuf, w:mutbuf) -> u64:
    if get(w, 48) == 0:
        return 0
    fb = FBASE + get(w, 72) * FSTRIDE
    put(w, fb, get(w, 56))
    a64_constant(o, w, 16, 511)
    emit4(o, w, 3925868544 | (16 << 16) | (2 << 5) | 12)
    emit4(o, w, 3942645791 | (12 << 5) | (31 << 16))
    a64_guard(o, w, 1)
    a64_constant(o, w, 16, (frame(w) + 16) * 512 + 1)
    emit4(o, w, 3942645791 | (16 << 16) | (2 << 5))
    a64_guard(o, w, 2)
    emit4(o, w, 3405774848 | (16 << 16) | (2 << 5) | 2)
    emit4(o, w, 2847898621)
    emit4(o, w, 2432697341)
    remain = frame(w)
    amount = 0
    while remain > 0:
        amount = remain
        if amount > 4096:
            amount = 4096
        if amount == 4096:
            emit4(o, w, 3510634495)
        else:
            emit4(o, w, 3506439167 | (amount << 10))
        emit4(o, w, 4181722092)
        remain = remain - amount
    mem(o, w, 137, 2, 5, 0 - 16)
    mem(o, w, 137, 6, 5, 0 - 8)
    i = 0
    t = 0
    while i < get(w, fb + 24):
        t = get(w, fb + 48 + i * 8)
        mem(o, w, 139, 0, 7, i * 16)
        store_var(o, w, i, 0)
        if t >= 6 and t <= 9:
            mem(o, w, 139, 0, 7, i * 16 + 8)
            store_var(o, w, i, 1)
        i = i + 1
    if get(w, fb + 264) != 0:
        relocation(o, w, 2, get(w, fb + 8) + get(w, fb + 264))
    return 0

def load_var(o:mutbuf, w:mutbuf, reg:u64, v:u64, word:u64) -> u64:
    if word == 0 and v < 2048:
        if byte(w, CONST_FLAGS + v) == 1:
            return a64_constant(o, w, a64_register(reg), get(w, CONST_VALUES + v * 8))
    return mem(o, w, 139, reg, 5, 0 - 32 - v * 16 + word * 8)

def mem(o:mutbuf, w:mutbuf, opcode:u64, reg:u64, base:u64, disp:u64) -> u64:
    rd = a64_register(reg)
    rn = a64_register(base)
    if disp != 0:
        if (disp >> 63) != 0:
            a64_constant(o, w, 16, 0 - disp)
            emit4(o, w, 3407896576 | (16 << 16) | (rn << 5) | 16)
        else:
            a64_constant(o, w, 16, disp)
            emit4(o, w, 2334154752 | (16 << 16) | (rn << 5) | 16)
        rn = 16
    if opcode == 139:
        emit4(o, w, 4181721088 | (rn << 5) | rd)
    else:
        if opcode == 137:
            emit4(o, w, 4177526784 | (rn << 5) | rd)
        else:
            if opcode != 141:
                return fail(w, 69)
            emit4(o, w, 2432696320 | (rn << 5) | rd)
    return 0

def normalize(o:mutbuf, w:mutbuf, t:u64) -> u64:
    if t == 16:
        emit4(o, w, 3531603977)
        return 0
    bits = 64
    if t == 5:
        bits = 1
    else:
        bits = integer_width(t)
    if bits < 64:
        opcode = 3544186880
        if signed_type(t) == 1:
            opcode = 2470445056
        emit4(o, w, opcode | ((bits - 1) << 10) | (9 << 5) | 9)
    return 0

def relocation(o:mutbuf, w:mutbuf, kind:u64, target:u64) -> u64:
    n = get(w, 224)
    if n >= MAX_RELOCATIONS:
        return fail(w, 44)
    if get(w, 48) == 2:
        put(w, FIXBASE + n * 24, get(w, 56))
        put(w, FIXBASE + n * 24 + 8, kind)
        put(w, FIXBASE + n * 24 + 16, target)
    put(w, 224, n + 1)
    opcode = 2483027968
    if kind == 2:
        opcode = 335544320
    emit4(o, w, opcode)
    return 0

def fix_all(o:mutbuf, w:mutbuf) -> u64:
    i = 0
    at = 0
    kind = 0
    target = 0
    pos = 0
    opcode = 0
    while i < get(w, 224):
        at = get(w, FIXBASE + i * 24)
        kind = get(w, FIXBASE + i * 24 + 8)
        target = get(w, FIXBASE + i * 24 + 16)
        if kind != 3:
            opcode = 2483027968
            if kind == 4:
                pos = get(w, 368)
            else:
                if kind == 1:
                    pos = get(w, FBASE + target * FSTRIDE)
                else:
                    opcode = 335544320
                    pos = get(w, BBASE + target * BSTRIDE)
            if ((at | pos) & 3) != 0:
                return fail(w, 69)
            write4(o, at, opcode | (((pos - at) >> 2) & 67108863))
        i = i + 1
    return 0

def owned_branch(o:mutbuf, w:mutbuf, condition:u64) -> u64:
    if condition != 0:
        cond = 0
        if condition == 133:
            cond = 1
        else:
            if condition == 136:
                cond = 4
            else:
                if condition == 131:
                    cond = 2
                else:
                    if condition == 135:
                        cond = 8
                    else:
                        if condition == 142:
                            cond = 13
                        else:
                            if condition != 132:
                                return fail(w, 69)
        emit4(o, w, 1409286144 | (2 << 5) | (cond ^ 1))
    at = get(w, 56)
    emit4(o, w, 335544320)
    return at

def owned_patch(o:mutbuf, w:mutbuf, at:u64) -> u64:
    if get(w, 48) == 2:
        write4(o, at, 335544320 | (((get(w, 56) - at) >> 2) & 67108863))
    return 0

def owned_immediate(o:mutbuf, w:mutbuf, value:u64, out:u64, word:u64) -> u64:
    a64_constant(o, w, 9, value)
    store_var(o, w, out, word)
    return 0

def owned_import(o:mutbuf, w:mutbuf, symbol:u64) -> u64:
    if get(w, 232) != 1 or symbol > 1:
        return fail(w, 64)
    put(w, 344, get(w, 344) + 1)
    relocation(o, w, 3, symbol)
    emit4(o, w, 2852127721)
    return 0

def owned_allocate_libc(o:mutbuf, w:mutbuf, size:u64, out:u64, ok:u64, trapping:u64) -> u64:
    load_var(o, w, 6, size, 0)
    emit4(o, w, 3942645791 | (31 << 16) | (1 << 5))
    empty = owned_branch(o, w, 132)
    oversize = owned_branch(o, w, 136)
    a64_constant(o, w, 0, 1)
    owned_import(o, w, 0)
    emit4(o, w, 3942645791 | (31 << 16) | (9 << 5))
    failed = owned_branch(o, w, 132)
    store_var(o, w, out, 0)
    load_var(o, w, 0, size, 0)
    store_var(o, w, out, 1)
    if trapping == 0:
        owned_immediate(o, w, 1, ok, 0)
    done = owned_branch(o, w, 0)
    owned_patch(o, w, empty)
    owned_immediate(o, w, 0, out, 0)
    owned_immediate(o, w, 0, out, 1)
    if trapping == 0:
        owned_immediate(o, w, 1, ok, 0)
    empty_done = owned_branch(o, w, 0)
    owned_patch(o, w, oversize)
    owned_patch(o, w, failed)
    if trapping == 1:
        emit4(o, w, 3558866944)
    else:
        owned_immediate(o, w, 0, out, 0)
        owned_immediate(o, w, 0, out, 1)
        owned_immediate(o, w, 0, ok, 0)
    owned_patch(o, w, done)
    owned_patch(o, w, empty_done)
    return 0

def owned_drop_libc(o:mutbuf, w:mutbuf, source:u64) -> u64:
    load_var(o, w, 7, source, 0)
    emit4(o, w, 3942645791 | (31 << 16))
    empty = owned_branch(o, w, 132)
    owned_import(o, w, 1)
    owned_patch(o, w, empty)
    return 0

def export_wrapper(o:mutbuf, w:mutbuf, record:u64) -> u64:
    f = get(w, record + 24)
    fb = FBASE + f * FSTRIDE
    count = get(w, fb + 24)
    frame_size = (count + 4) * 16
    put(w, record + 32, get(w, 56))
    emit4(o, w, 2847898621)
    emit4(o, w, 2432697341)
    emit4(o, w, 3506439167 | (frame_size << 10))
    i = 0
    while i < count:
        if i < 8:
            emit4(o, w, 2852127712 | (i << 16) | 9)
        else:
            mem(o, w, 139, 0, 5, 16 + (i - 8) * 8)
        normalize(o, w, get(w, fb + 48 + i * 8))
        mem(o, w, 137, 0, 5, 0 - frame_size + i * 16)
        i = i + 1
    mem(o, w, 141, 7, 5, 0 - frame_size)
    mem(o, w, 141, 6, 5, 0 - 64)
    a64_constant(o, w, 2, CALL_BUDGET)
    relocation(o, w, 1, f)
    if get(w, fb + 184) == 0:
        emit4(o, w, 3531603977)
    else:
        mem(o, w, 139, 0, 5, 0 - 64)
        normalize(o, w, get(w, fb + 32))
    emit4(o, w, 2852127712 | (9 << 16))
    emit4(o, w, 2432697279)
    emit4(o, w, 2831252477)
    emit4(o, w, 3596551104)
    put(w, record + 40, get(w, 56) - get(w, record + 32))
    return 0

def operation(o:mutbuf, w:mutbuf, op:u64, n:u64, a:u64, b:u64, at:u64, bt:u64, t:u64) -> u64:
    if op == @select@:
        return select_scalar(o, w, n, a, b, at, bt, t)
    if op == @buffer.len@:
        if n != 1 or at < 6 or at > 8 or t != 2:
            fail(w, 28)
        load_var(o, w, 0, a, 1)
        return 0
    if op == @buffer.swap@:
        loan_access(w, a)
        if n != 3 or t != 0 or at != 7 or bt != 2 or variable(w, get(w, ARGS + 16)) != 2:
            fail(w, 57)
        load_var(o, w, 1, b, 0)
        load_var(o, w, 2, a, 1)
        emit4(o, w, 3942645791 | (2 << 16) | (10 << 5))
        a64_guard(o, w, 3)
        load_var(o, w, 6, get(w, ARGS + 16), 0)
        emit4(o, w, 3942645791 | (2 << 16) | (1 << 5))
        a64_guard(o, w, 3)
        load_var(o, w, 0, a, 0)
        emit4(o, w, 2332033024 | (9 << 16) | (10 << 5) | 10)
        emit4(o, w, 2332033024 | (9 << 16) | (1 << 5) | 1)
        emit4(o, w, 960495616 | (10 << 5) | 2)
        emit4(o, w, 960495616 | (1 << 5) | 9)
        emit4(o, w, 956301312 | (10 << 5) | 9)
        emit4(o, w, 956301312 | (1 << 5) | 2)
        return 0
    load_var(o, w, 0, a, 0)
    if op == @bool.not@:
        if n != 1 or at != 5 or t != 5:
            fail(w, 31)
        a64_constant(o, w, 16, 1)
        emit4(o, w, 3388997632 | (16 << 16) | (9 << 5) | 9)
        return 0
    if n != 2:
        fail(w, 32)
    load_var(o, w, 1, b, 0)
    if op >= @compare.eq@ and op <= @compare.ge@:
        if (integer_type(at) != 1 and (at != 5 or (op != @compare.eq@ and op != @compare.ne@))) or at != bt or t != 5:
            fail(w, 33)
        emit4(o, w, 3942645791 | (10 << 16) | (9 << 5))
        cond = 0
        if op == @compare.ne@:
            cond = 1
        if op == @compare.lt@:
            cond = 3
        if op == @compare.le@:
            cond = 9
        if op == @compare.gt@:
            cond = 8
        if op == @compare.ge@:
            cond = 2
        if signed_type(at) == 1:
            if op == @compare.lt@:
                cond = 11
            if op == @compare.le@:
                cond = 13
            if op == @compare.gt@:
                cond = 12
            if op == @compare.ge@:
                cond = 10
        emit4(o, w, 2594113504 | ((cond ^ 1) << 12) | 9)
        return 0
    if at != bt or t != at or t == 0:
        fail(w, 34)
    if op == @bool.and@ or op == @bool.or@:
        if t != 5:
            fail(w, 35)
    else:
        if integer_type(t) != 1:
            fail(w, 35)
    opcode = 0
    if op == @int.add.wrap@:
        opcode = 2332033024
    else:
        if op == @int.sub.wrap@:
            opcode = 3405774848
        else:
            if op == @int.mul.wrap@:
                opcode = 2600500224
            else:
                if op == @bit.and@ or op == @bool.and@:
                    opcode = 2315255808
                else:
                    if op == @bit.or@ or op == @bool.or@:
                        opcode = 2852126720
                    else:
                        if op == @bit.xor@:
                            opcode = 3388997632
                        else:
                            if op == @int.shl.checked@ or op == @int.shr.checked@:
                                a64_constant(o, w, 16, integer_width(t))
                                emit4(o, w, 3942645791 | (16 << 16) | (10 << 5))
                                a64_guard(o, w, 3)
                                opcode = 2596282368
                                if op == @int.shr.checked@:
                                    opcode = 2596283392
                                    if signed_type(t) == 1:
                                        opcode = 2596284416
                            else:
                                return fail(w, 36)
    emit4(o, w, opcode | (10 << 16) | (9 << 5) | 9)
    normalize(o, w, t)
    return 0

def checked_integer(o:mutbuf, w:mutbuf, op:u64, n:u64, a:u64, b:u64, at:u64, bt:u64, t:u64) -> u64:
    if signed_type(at) == 1:
        return signed_integer(o, w, op, n, a, b, at, bt, t)
    load_var(o, w, 0, a, 0)
    if op == @bit.not@:
        if n != 1 or at < 1 or (at > 4 and at != 10) or t != at:
            fail(w, 31)
        emit4(o, w, 2854224864 | (9 << 16) | 9)
        normalize(o, w, t)
        return 0
    if op == @int.neg.checked@:
        if n != 1 or at < 1 or (at > 4 and at != 10) or t != at:
            fail(w, 31)
        emit4(o, w, 3942645791 | (31 << 16) | (9 << 5))
        a64_guard(o, w, 0)
        return 0
    if n != 2 or at != bt or t != at or t == 0 or (t > 4 and t != 10):
        fail(w, 34)
    load_var(o, w, 1, b, 0)
    if op == @int.div.checked@ or op == @int.rem.checked@:
        emit4(o, w, 3942645791 | (31 << 16) | (10 << 5))
        a64_guard(o, w, 1)
        emit4(o, w, 2596276224 | (10 << 16) | (9 << 5) | 11)
        emit4(o, w, 2600501248 | (10 << 16) | (9 << 10) | (11 << 5) | 2)
        reg = 11
        if op == @int.rem.checked@:
            reg = 2
        emit4(o, w, 2852127712 | (reg << 16) | 9)
        return 0
    if op == @int.mul.checked@:
        emit4(o, w, 2613083136 | (10 << 16) | (9 << 5) | 11)
        emit4(o, w, 2600500224 | (10 << 16) | (9 << 5) | 9)
        emit4(o, w, 3942645791 | (31 << 16) | (11 << 5))
        a64_guard(o, w, 0)
    else:
        if op != @int.add.checked@ and op != @int.sub.checked@:
            return fail(w, 36)
        opcode = 2868903936
        condition = 3
        if op == @int.sub.checked@:
            opcode = 3942645760
            condition = 2
        emit4(o, w, opcode | (10 << 16) | (9 << 5) | 9)
        a64_guard(o, w, condition)
    if (op == @int.add.checked@ or op == @int.mul.checked@) and (t == 3 or t == 4 or t == 10):
        emit4(o, w, 2852127712 | (9 << 16) | 10)
        normalize(o, w, t)
        emit4(o, w, 3942645791 | (10 << 16) | (9 << 5))
        a64_guard(o, w, 0)
    normalize(o, w, t)
    return 0

def signed_integer(o:mutbuf, w:mutbuf, op:u64, n:u64, a:u64, b:u64, at:u64, bt:u64, t:u64) -> u64:
    if t != at:
        return fail(w, 34)
    if op == @bit.not@ or op == @int.neg.checked@:
        if n != 1:
            return fail(w, 31)
        load_var(o, w, 0, a, 0)
        if op == @bit.not@:
            emit4(o, w, 2854224864 | (9 << 16) | 9)
            normalize(o, w, t)
            return 0
        emit4(o, w, 3942645760 | (9 << 16) | (31 << 5) | 9)
        a64_guard(o, w, 7)
    else:
        if n != 2 or at != bt:
            return fail(w, 34)
        load_var(o, w, 0, a, 0)
        load_var(o, w, 1, b, 0)
        if op == @int.div.checked@ or op == @int.rem.checked@:
            emit4(o, w, 3942645791 | (31 << 16) | (10 << 5))
            a64_guard(o, w, 1)
            a64_constant(o, w, 16, 0 - (1 << (integer_width(t) - 1)))
            emit4(o, w, 3942645791 | (16 << 16) | (9 << 5))
            ordinary = owned_branch(o, w, 133)
            a64_constant(o, w, 16, 18446744073709551615)
            emit4(o, w, 3942645791 | (16 << 16) | (10 << 5))
            a64_guard(o, w, 1)
            owned_patch(o, w, ordinary)
            emit4(o, w, 2596277248 | (10 << 16) | (9 << 5) | 11)
            emit4(o, w, 2600501248 | (10 << 16) | (9 << 10) | (11 << 5) | 2)
            reg = 11
            if op == @int.rem.checked@:
                reg = 2
            emit4(o, w, 2852127712 | (reg << 16) | 9)
            return 0
        if op == @int.mul.checked@:
            emit4(o, w, 2604694528 | (10 << 16) | (9 << 5) | 11)
            emit4(o, w, 2600500224 | (10 << 16) | (9 << 5) | 9)
            emit4(o, w, 2470445056 | (63 << 16) | (63 << 10) | (9 << 5) | 12)
            emit4(o, w, 3942645791 | (12 << 16) | (11 << 5))
            a64_guard(o, w, 0)
        else:
            opcode = 2868903936
            if op == @int.sub.checked@:
                opcode = 3942645760
            else:
                if op != @int.add.checked@:
                    return fail(w, 36)
            emit4(o, w, opcode | (10 << 16) | (9 << 5) | 9)
            a64_guard(o, w, 7)
    emit4(o, w, 2852127712 | (9 << 16) | 10)
    normalize(o, w, t)
    emit4(o, w, 3942645791 | (10 << 16) | (9 << 5))
    a64_guard(o, w, 0)
    return 0

def cast_integer(o:mutbuf, w:mutbuf, t:u64, checked:u64, at:u64) -> u64:
    if checked == 1:
        if signed_type(at) != signed_type(t):
            emit4(o, w, 3942645791 | (31 << 16) | (9 << 5))
            a64_guard(o, w, 5)
        emit4(o, w, 2852127712 | (9 << 16) | 10)
        normalize(o, w, t)
        emit4(o, w, 3942645791 | (10 << 16) | (9 << 5))
        a64_guard(o, w, 0)
        return 0
    normalize(o, w, t)
    return 0

def select_scalar(o:mutbuf, w:mutbuf, n:u64, a:u64, b:u64, at:u64, bt:u64, t:u64) -> u64:
    if n != 3 or at != 5 or scalar_type(bt) != 1 or t != bt or variable(w, get(w, ARGS + 16)) != bt:
        fail(w, 60)
    load_var(o, w, 2, a, 0)
    load_var(o, w, 1, b, 0)
    load_var(o, w, 0, get(w, ARGS + 16), 0)
    emit4(o, w, 3942645791 | (31 << 16) | (2 << 5))
    emit4(o, w, 2592079872 | (9 << 16) | (1 << 12) | (10 << 5) | 9)
    return 0

def bulk_range_guard(o:mutbuf, w:mutbuf, buffer:u64, offset:u64, size:u64) -> u64:
    load_var(o, w, 0, buffer, 1)
    load_var(o, w, 1, offset, 0)
    emit4(o, w, 3942645791 | (9 << 16) | (10 << 5))
    a64_guard(o, w, 9)
    emit4(o, w, 3405774848 | (10 << 16) | (9 << 5) | 9)
    load_var(o, w, 1, size, 0)
    emit4(o, w, 3942645791 | (9 << 16) | (10 << 5))
    a64_guard(o, w, 9)
    return 0

def word_memory(o:mutbuf, w:mutbuf, op:u64, n:u64, a:u64, b:u64, at:u64, bt:u64, t:u64) -> u64:
    word = op >= @buffer.load.u64.le@
    if word and get(w, SCHEMA_STATE) != @hepta.hia.program.v9@:
        return fail(w, 68)
    loan_access(w, a)
    if (at != 6 and at != 7) or bt != 2:
        return fail(w, 29)
    is_load = op == @buffer.load@ or op == @buffer.load.u64.le@ or op == @buffer.load.u64.be@
    value_type = choose(word, 1, 4)
    if is_load:
        if n != 2 or t != value_type:
            return fail(w, 30)
    else:
        if n != 3 or t != 0 or at != 7 or variable(w, get(w, ARGS + 16)) != value_type:
            return fail(w, 30)
    load_var(o, w, 1, b, 0)
    load_var(o, w, 2, a, 1)
    emit4(o, w, 3942645791 | (2 << 16) | (10 << 5))
    if word:
        a64_guard(o, w, 9)
        emit4(o, w, 3405774848 | (10 << 16) | (2 << 5) | 2)
        a64_constant(o, w, 16, 8)
        emit4(o, w, 3942645791 | (16 << 16) | (2 << 5))
        a64_guard(o, w, 2)
    else:
        a64_guard(o, w, 3)
    load_var(o, w, 0, a, 0)
    emit4(o, w, 2332033024 | (10 << 16) | (9 << 5) | 9)
    if is_load:
        if word:
            emit4(o, w, 4181721088 | (9 << 5) | 9)
            if op == @buffer.load.u64.be@:
                emit4(o, w, 3670019072 | (9 << 5) | 9)
        else:
            emit4(o, w, 960495616 | (9 << 5) | 9)
    else:
        load_var(o, w, 2, get(w, ARGS + 16), 0)
        if word:
            if op == @buffer.store.u64.be@:
                emit4(o, w, 3670019072 | (2 << 5) | 2)
            emit4(o, w, 4177526784 | (9 << 5) | 2)
        else:
            emit4(o, w, 956301312 | (9 << 5) | 2)
    return 0

def bulk_buffer(o:mutbuf, w:mutbuf, op:u64, n:u64, a:u64, b:u64, at:u64, bt:u64, t:u64) -> u64:
    loan_access(w, a)
    if at != 7 or t != 0:
        return fail(w, 61)
    c = get(w, ARGS + 16)
    d = get(w, ARGS + 24)
    e = get(w, ARGS + 32)
    if op == @buffer.fill@:
        if n != 2 or bt != 4:
            return fail(w, 61)
        load_var(o, w, 1, a, 1)
        load_var(o, w, 0, b, 0)
        load_var(o, w, 7, a, 0)
        A64_FILL_FRAGMENT
        return 0
    if op == @buffer.fill_range@:
        if n != 4 or bt != 2 or variable(w, c) != 2 or variable(w, d) != 4:
            return fail(w, 61)
        bulk_range_guard(o, w, a, b, c)
    else:
        if op == @buffer.move_within@:
            if n != 4 or bt != 2 or variable(w, c) != 2 or variable(w, d) != 2:
                return fail(w, 61)
            bulk_range_guard(o, w, a, b, d)
            bulk_range_guard(o, w, a, c, d)
        else:
            if bt != 6:
                return fail(w, 61)
            loan_access(w, b)
            if get(w, 264) == 1 and get(w, CAPBASE + a * 24) == get(w, CAPBASE + b * 24):
                return fail(w, 62)
            if op == @buffer.copy@:
                if n != 3 or variable(w, c) != 2:
                    return fail(w, 61)
                load_var(o, w, 1, c, 0)
                load_var(o, w, 0, a, 1)
                emit4(o, w, 3942645791 | (9 << 16) | (10 << 5))
                a64_guard(o, w, 9)
                load_var(o, w, 0, b, 1)
                emit4(o, w, 3942645791 | (9 << 16) | (10 << 5))
                a64_guard(o, w, 9)
            else:
                if op != @buffer.copy_range@ or n != 5 or variable(w, c) != 2 or variable(w, d) != 2 or variable(w, e) != 2:
                    return fail(w, 61)
                bulk_range_guard(o, w, a, c, e)
                bulk_range_guard(o, w, b, d, e)
    emit4(o, w, 3942645791 | (31 << 16) | (10 << 5))
    done = owned_branch(o, w, 132)
    load_var(o, w, 7, a, 0)
    if op == @buffer.fill_range@:
        load_var(o, w, 0, b, 0)
        emit4(o, w, 2332033024 | (9 << 16))
        load_var(o, w, 0, d, 0)
        A64_FILL_FRAGMENT
    else:
        if op == @buffer.move_within@:
            load_var(o, w, 6, a, 0)
            load_var(o, w, 0, b, 0)
            emit4(o, w, 2332033024 | (9 << 16))
            load_var(o, w, 0, c, 0)
            emit4(o, w, 2332033024 | (9 << 16) | (1 << 5) | 1)
            A64_MOVE_FRAGMENT
        else:
            load_var(o, w, 6, b, 0)
            if op == @buffer.copy_range@:
                load_var(o, w, 0, c, 0)
                emit4(o, w, 2332033024 | (9 << 16))
                load_var(o, w, 0, d, 0)
                emit4(o, w, 2332033024 | (9 << 16) | (1 << 5) | 1)
            A64_COPY_FRAGMENT
    owned_patch(o, w, done)
    return 0

def chain_store_transfer(o:mutbuf, w:mutbuf, out:u64, payload:u64, ok:u64) -> u64:
    store_var(o, w, out, 0)
    emit4(o, w, 3531603977)
    store_var(o, w, out, 1)
    emit4(o, w, 2852127712 | (10 << 16) | 9)
    store_var(o, w, payload, 0)
    emit4(o, w, 2852127712 | (2 << 16) | 9)
    store_var(o, w, payload, 1)
    emit4(o, w, 2852127712 | (3 << 16) | 9)
    store_var(o, w, ok, 0)
    return 0
'''


def _fragments():
    """Author fixed A64 fragments; the delivered HIA writes these instructions."""
    import struct
    from hepta.hia_machine_aarch64_direct import A64Code

    fragments = {}
    code = A64Code()
    code.test('x10', 'x10'); code.jcc('e', 'done')
    code.label('loop'); code.store_u8('x0', 0, 'x9')
    code.alu_imm('add', 'x0', 1); code.alu_imm('sub', 'x10', 1)
    code.jcc('ne', 'loop'); code.label('done')
    fragments['fill'] = code.finalize()

    code = A64Code()
    code.test('x10', 'x10'); code.jcc('e', 'done')
    code.label('loop'); code.load_u8('x9', 'x1'); code.store_u8('x0', 0, 'x9')
    code.alu_imm('add', 'x0', 1); code.alu_imm('add', 'x1', 1)
    code.alu_imm('sub', 'x10', 1); code.jcc('ne', 'loop'); code.label('done')
    fragments['copy'] = code.finalize()

    code = A64Code()
    code.test('x10', 'x10'); code.jcc('e', 'done')
    code.cmp('x0', 'x1'); code.jcc('be', 'forward')
    code.add('x0', 'x10'); code.add('x1', 'x10')
    code.label('backward'); code.alu_imm('sub', 'x0', 1); code.alu_imm('sub', 'x1', 1)
    code.load_u8('x9', 'x1'); code.store_u8('x0', 0, 'x9')
    code.alu_imm('sub', 'x10', 1); code.jcc('ne', 'backward'); code.jmp('done')
    code.label('forward'); code.load_u8('x9', 'x1'); code.store_u8('x0', 0, 'x9')
    code.alu_imm('add', 'x0', 1); code.alu_imm('add', 'x1', 1)
    code.alu_imm('sub', 'x10', 1); code.jcc('ne', 'forward'); code.label('done')
    fragments['move'] = code.finalize()

    code = A64Code()
    code.alu_imm('sub', 'sp', 32)
    for offset, reg in enumerate(('x0', 'x1', 'x2')):
        code.store('sp', offset * 8, reg)
    code.mov_imm('x0', 1); code.mov_imm('x1', 24); code.call('calloc')
    code.load('x0', 'sp'); code.load('x10', 'sp', 8); code.load('x2', 'sp', 16)
    code.alu_imm('add', 'sp', 32)
    code.test('x9', 'x9'); code.jcc('e', 'failed')
    code.store('x9', 0, 'x10'); code.store('x9', 8, 'x2'); code.store('x9', 16, 'x0')
    code.mov_imm('x10', 0); code.mov_imm('x2', 0); code.mov_imm('x3', 1); code.jmp('done')
    code.label('failed'); code.mov_rr('x9', 'x0'); code.mov_imm('x3', 0)
    code.label('done'); fragments['push'] = code.finalize()

    code = A64Code()
    code.test('x0', 'x0'); code.jcc('e', 'empty')
    code.alu_imm('sub', 'sp', 32)
    for offset, reg, source_offset in ((0, 'x9', 16), (8, 'x10', 0), (16, 'x2', 8)):
        code.load(reg, 'x0', source_offset); code.store('sp', offset, reg)
    code.call('free')
    for offset, reg in ((0, 'x9'), (8, 'x10'), (16, 'x2')):
        code.load(reg, 'sp', offset)
    code.alu_imm('add', 'sp', 32); code.mov_imm('x3', 1); code.jmp('done')
    code.label('empty')
    for reg in ('x9', 'x10', 'x2', 'x3'):
        code.mov_imm(reg, 0)
    code.label('done'); fragments['pop'] = code.finalize()

    code = A64Code()
    code.push('x29'); code.mov_rr('x29', 'sp'); code.alu_imm('sub', 'sp', 16)
    code.store('x29', -8, 'x0'); code.label('loop')
    code.load('x2', 'x29', -8); code.test('x2', 'x2'); code.jcc('e', 'done')
    code.load('x9', 'x2', 16); code.store('x29', -16, 'x9')
    code.load('x0', 'x2'); code.test('x0', 'x0'); code.jcc('e', 'node')
    code.call('free'); code.label('node'); code.load('x0', 'x29', -8); code.call('free')
    code.load('x9', 'x29', -16); code.store('x29', -8, 'x9'); code.jmp('loop')
    code.label('done'); code.leave(); code.ret(); fragments['drop'] = code.finalize()

    code = A64Code()
    code.test('x9', 'x9'); code.jcc('ne', 'present'); code.ud2()
    code.label('present'); code.load('x2', 'x9', 8); code.load('x9', 'x9')
    fragments['head'] = code.finalize()
    code = A64Code(); code.test('x9', 'x9'); code.setcc('e', 'x9')
    fragments['is_empty'] = code.finalize()

    def lines(name, parts):
        raw, relocations = parts
        calls = {row['offset']: row for row in relocations}
        result = []
        for offset in range(0, len(raw), 4):
            value = struct.unpack_from('<I', raw, offset)[0]
            if offset in calls:
                row = calls[offset]
                if (row['type'], row['addend'], value) != (283, 0, 0x94000000):
                    raise ValueError('unreviewed A64 allocator call')
                symbol = {'calloc': 0, 'free': 1}[row['symbol']]
                # owned_import emits the following MOV x9,x0 itself. The fixed
                # A64Code fragment already contains that instruction, so retain
                # only relocation here and keep the original following bytes.
                result.append('put(w, 344, get(w, 344) + 1)')
                result.append(f'relocation(o, w, 3, {symbol})')
            else:
                result.append(f'emit4(o, w, {value})')
        return result

    return {name: lines(name, parts) for name, parts in fragments.items()}


def source_program():
    import re
    result = SOURCE
    fragments = _fragments()
    for name in ('fill', 'copy', 'move'):
        token = 'A64_' + name.upper() + '_FRAGMENT'
        pattern = re.compile(r'(?m)^([ ]*)' + token + r'$')
        result, count = pattern.subn(lambda match: '\n'.join(match[1] + row for row in fragments[name]), result)
        if count != (2 if name == 'fill' else 1):
            raise ValueError('A64 bulk fragment count drift')
    for name in ('push', 'pop', 'drop', 'head', 'is_empty'):
        result += '\ndef chain_bytes_' + name + '(o:mutbuf, w:mutbuf) -> u64:\n'
        result += '\n'.join('    ' + row for row in fragments[name]) + '\n    return 0\n'
    return result
