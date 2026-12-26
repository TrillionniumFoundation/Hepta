"""Author a finite typed HIA-to-HIA module object producer.

Only source authoring happens here. The generated HIA parses declarations and
real function bodies, checks types, emits x86-64 text/undefined symbols/RELA and
writes the complete ELF object. Existing compiler limits and default grammar
remain unchanged. No import body or host call substitutes for an external call.
"""
from __future__ import annotations
import ast
from pathlib import Path
from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_selfhost as base
from tools.hia_selfhost_limits import MODULE_MAX_INSTRUCTIONS, MODULE_MAX_RELOCATIONS

PROFILE = 'hia.scalar-module-slots.v1-linux-x86_64'
MAGIC = int.from_bytes(b'HIAMODC1', 'little')
MBASE = 1021888
IMPORTS = MBASE + 256
EXPORTS = MBASE + 1280
SOURCE_PATH = Path(__file__).resolve().parents[1] / 'examples/hia_bootstrap/scalar_module_object.hepta'
REUSED = (
    'next_token', 'keyword', 'is_word', 'decimal', 'match', 'identifier',
    'same_identifier', 'lookup_identifier', 'read_function_name', 'read_value_name',
    'reserved_function', 'parse_params', 'define', 'variable', 'fail', 'put', 'get',
    'state_put32', 'state_get32', 'adjacent', 'separated', 'scalar_literal',
    'integer_type', 'integer_width', 'signed_type', 'scalar_type', 'frame', 'load_var', 'store_var',
    'copy_argument', 'function_start', 'mem', 'normalize', 'emit', 'emit4', 'emit8',
    'emit_bytes', 'write4', 'align8', 'elf_begin', 'elf_section', 'export_wrapper',
    'read_exports', 'validate_exports', 'export_loader_hook', 'account_nodes',
    'check_calls',
)

SOURCE = r'''

def compile(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(w) < 1048576:
        return 4294967294
    if length(s) > 1048576:
        return 4294967295
    if length(o) > 1048576:
        return 4294967294
    fill_range(w, 0, 1048576, 0)
    if module_frame(s, w) == 0:
        return 4294967295
    round = 0
    phase = 0
    while round < 4:
        phase = 0
        if round > 1:
            phase = round - 1
        fill_range(w, 0, 2048, 0)
        put(w, 48, phase)
        put(w, 248, 4)
        put(w, 432, 0)
        if round == 0:
            put(w, 432, 1)
        put(w, 64, get(w, MBASE + 16))
        put(w, 1024, get(w, MBASE + 48))
        put(w, MBASE + 56, 0)
        put(w, 0, get(w, MBASE + 32))
        next_token(s, w)
        expect(s, w, @hia-asm.v1@)
        expect(s, w, @hepta.hia.program.v8@)
        if get(w, 32) != 0:
            fail(w, 67)
        identifier(s, w)
        if module_equal(s, get(w, 456), get(w, 464), 64, get(w, MBASE + 8)) == 0:
            fail(w, 67)
        next_token(s, w)
        expect(s, w, 10)
        read_exports(s, w)
        put(w, 232, 1)
        put(w, 640, 1)
        elf_begin(o, w)
        put(w, 240, get(w, 56))
        while get(w, 8) == @fn@ and get(w, 40) == 0:
            module_function(s, o, w)
        expect(s, w, 0)
        if get(w, 64) <= get(w, MBASE + 16):
            fail(w, 1)
        if get(w, 40) != 0:
            return 4294967295
        if round == 0:
            put(w, MBASE + 48, get(w, 64))
        else:
            if get(w, 64) != get(w, MBASE + 48):
                return 4294967295
        if round == 1:
            check_calls(w)
        if round > 0:
            validate_exports(s, w)
            module_exports(s, w)
        if get(w, 40) != 0:
            return 4294967295
        if phase > 0:
            module_finish(s, o, w)
        if phase == 1 and get(w, 56) > length(o):
            return 4294967294
        round = round + 1
    fix_all(o, w)
    if get(w, 40) != 0:
        return 4294967295
    return get(w, 56)

def module_uint(s:readbuf, at:u64) -> u64:
    value = 0
    i = 0
    while i < 8:
        value = value | (byte(s, at + i) << (i * 8))
        i = i + 1
    return value

def module_type(t:u64) -> u64:
    if (t >= 1 and t <= 5) or t == 10:
        return 1
    return 0

def module_equal(s:readbuf, a:u64, an:u64, b:u64, bn:u64) -> u64:
    if an != bn:
        return 0
    i = 0
    while i < an:
        if byte(s, a + i) != byte(s, b + i):
            return 0
        i = i + 1
    return 1

def module_name(s:readbuf, w:mutbuf, at:u64, size:u64) -> u64:
    if size == 0 or size > 128 or at > length(s) or size > length(s) - at:
        return 0
    i = 0
    h = 5381
    c = 0
    good = 0
    while i < size:
        c = byte(s, at + i)
        good = 0
        if (c >= 65 and c <= 90) or (c >= 97 and c <= 122) or c == 95:
            good = 1
        if i != 0 and c >= 48 and c <= 57:
            good = 1
        if good == 0:
            return 0
        h = ((h * 33) ^ c) & 4294967295
        i = i + 1
    if size >= 6:
        if match(s, at, 6, 6, 104871984914271, 0, 0, 0) == 1:
            return 0
    if reserved_function(s, at, size) == 1:
        return 0
    put(w, 456, at)
    put(w, 464, size)
    put(w, 472, h)
    return 1

def module_frame(s:readbuf, w:mutbuf) -> u64:
    if length(s) < 64:
        return 0
    if module_uint(s, 0) != MAGIC or module_uint(s, 8) != 1:
        return 0
    nm = module_uint(s, 16)
    ni = module_uint(s, 24)
    ne = module_uint(s, 32)
    ns = module_uint(s, 40)
    if module_uint(s, 48) != 0 or module_uint(s, 56) != 0:
        return 0
    if ni > 127 or ne > 128 or ns == 0:
        return 0
    if module_name(s, w, 64, nm) == 0:
        return 0
    put(w, MBASE + 8, nm)
    put(w, MBASE + 16, ni)
    put(w, MBASE + 24, ne)
    pos = 64 + nm
    i = 0
    j = 0
    na = 0
    nt = 0
    nf = 0
    count = 0
    result = 0
    fb = 0
    value = 0
    while i < ni:
        if pos > length(s) or 168 > length(s) - pos:
            return 0
        put(w, IMPORTS + i * 8, pos)
        na = module_uint(s, pos)
        nt = module_uint(s, pos + 8)
        nf = module_uint(s, pos + 16)
        count = module_uint(s, pos + 24)
        result = module_uint(s, pos + 32)
        if count > 16 or module_type(result) == 0:
            return 0
        fb = FBASE + i * FSTRIDE
        put(w, fb + 24, count)
        put(w, fb + 32, result)
        put(w, fb + 184, 1)
        j = 0
        while j < 16:
            value = module_uint(s, pos + 40 + j * 8)
            if j < count:
                if module_type(value) == 0:
                    return 0
                put(w, fb + 48 + j * 8, value)
            else:
                if value != 0:
                    return 0
            j = j + 1
        pos = pos + 168
        if module_name(s, w, pos, na) == 0:
            return 0
        if lookup_identifier(s, w, FBASE + 240, FSTRIDE, i) != i:
            return 0
        put(w, fb + 240, pos)
        put(w, fb + 248, na)
        put(w, fb + 256, get(w, 472))
        pos = pos + na
        if module_name(s, w, pos, nt) == 0:
            return 0
        if module_equal(s, pos, nt, 64, nm) == 1:
            return 0
        pos = pos + nt
        if module_name(s, w, pos, nf) == 0:
            return 0
        pos = pos + nf
        i = i + 1
    i = 0
    while i < ne:
        if pos > length(s) or 16 > length(s) - pos:
            return 0
        na = module_uint(s, pos)
        nf = module_uint(s, pos + 8)
        put(w, EXPORTS + i * 32, pos)
        pos = pos + 16
        if module_name(s, w, pos, na) == 0:
            return 0
        pos = pos + na
        if module_name(s, w, pos, nf) == 0:
            return 0
        j = 0
        while j < i:
            if module_equal(s, pos, nf, get(w, EXPORTS + j * 32 + 16), get(w, EXPORTS + j * 32 + 24)) == 1:
                return 0
            j = j + 1
        put(w, EXPORTS + i * 32 + 16, pos)
        put(w, EXPORTS + i * 32 + 24, nf)
        pos = pos + nf
        i = i + 1
    if pos > length(s) or ns != length(s) - pos:
        return 0
    put(w, MBASE + 32, pos)
    put(w, MBASE + 40, ns)
    return 1

def expect(s:readbuf, w:mutbuf, kind:u64) -> u64:
    if kind == 256 or kind == 260:
        return read_value_name(s, w, kind)
    value = get(w, 16)
    if get(w, 8) != kind:
        fail(w, 45)
    if get(w, 40) == 0:
        next_token(s, w)
    return value

def read_type(s:readbuf, w:mutbuf) -> u64:
    token = get(w, 8)
    next_token(s, w)
    t = token - @u64@ + 1
    if token < @u64@ or token > @unit@ or module_type(t) == 0:
        return fail(w, 41)
    return t

def module_function(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    expect(s, w, @fn@)
    separated(w)
    f = read_function_name(s, w, 1)
    adjacent(w)
    if f != get(w, 64) or f >= 128:
        return fail(w, 2)
    put(w, 72, f)
    put(w, 64, f + 1)
    fb = FBASE + f * FSTRIDE
    if get(w, 432) == 1:
        put(w, fb + 8, get(w, 80))
        put(w, fb + 16, 1)
        put(w, fb + 40, 0)
        put(w, fb + 184, 1)
        put(w, fb + 264, 0)
    fill_range(w, 955152, 49152, 0)
    fill_range(w, VBASE, 32768, 0)
    put(w, 480, 0)
    put(w, 88, get(w, 80))
    put(w, 96, 0)
    count = parse_params(s, w, 1)
    account_nodes(w, 12 + count * 6)
    expect(s, w, 45)
    adjacent(w)
    expect(s, w, 62)
    expect(s, w, 40)
    rt = read_type(s, w)
    expect(s, w, 41)
    if get(w, 432) == 1:
        put(w, fb + 24, count)
        put(w, fb + 32, rt)
        put(w, fb + 176, 0)
    else:
        if count != get(w, fb + 24) or rt != get(w, fb + 32):
            fail(w, 24)
    separated(w)
    expect(s, w, @effects@)
    adjacent(w)
    expect(s, w, 40)
    expect(s, w, 41)
    separated(w)
    expect(s, w, @entry@)
    adjacent(w)
    expect(s, w, 40)
    adjacent(w)
    if get(w, 32) != 0:
        fail(w, 48)
    identifier(s, w)
    put(w, MBASE + 72, get(w, 456))
    put(w, MBASE + 80, get(w, 464))
    put(w, MBASE + 88, get(w, 472))
    next_token(s, w)
    adjacent(w)
    expect(s, w, 41)
    expect(s, w, 10)
    expect(s, w, @block@)
    separated(w)
    if get(w, 32) != 0:
        fail(w, 48)
    identifier(s, w)
    if same_identifier(s, w, MBASE + 72) != 1:
        fail(w, 9)
    next_token(s, w)
    adjacent(w)
    n = parse_params(s, w, 0)
    if n != count:
        fail(w, 9)
    expect(s, w, 10)
    function_start(o, w)
    while get(w, 8) != @ret@ and get(w, 40) == 0:
        module_instruction(s, o, w)
    expect(s, w, @ret@)
    adjacent(w)
    expect(s, w, 40)
    v = expect(s, w, 256)
    if variable(w, v) != rt:
        fail(w, 24)
    expect(s, w, 41)
    expect(s, w, 10)
    expect(s, w, @end@)
    expect(s, w, 10)
    load_var(o, w, 0, v, 0)
    normalize(o, w, rt)
    mem(o, w, 139, 6, 5, 18446744073709551608)
    mem(o, w, 137, 0, 6, 0)
    emit(o, w, 201)
    emit(o, w, 195)
    put(w, 80, get(w, 80) + 1)
    if get(w, 80) > 1536:
        fail(w, 3)
    return 0

def module_arguments(s:readbuf, w:mutbuf) -> u64:
    expect(s, w, 40)
    n = 0
    v = 0
    while get(w, 8) != 41 and get(w, 40) == 0:
        if n >= 16:
            return fail(w, 7)
        v = expect(s, w, 256)
        variable(w, v)
        put(w, ARGS + n * 8, v)
        n = n + 1
        if get(w, 8) != 41:
            expect(s, w, 44)
            if get(w, 8) == 41:
                fail(w, 10)
    expect(s, w, 41)
    return n

def module_instruction(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    if get(w, 112) >= MAX_INSTRUCTIONS:
        return fail(w, 54)
    put(w, 112, get(w, 112) + 1)
    v = expect(s, w, 256)
    expect(s, w, 58)
    t = read_type(s, w)
    expect(s, w, 61)
    op = get(w, 8)
    if op != @const@ and op != @call@ and op != @int.add.wrap@ and op != @int.sub.wrap@ and op != @int.mul.wrap@ and op != @bit.and@ and op != @bit.or@ and op != @bit.xor@:
        return fail(w, 36)
    next_token(s, w)
    adjacent(w)
    n = module_arguments(s, w)
    account_nodes(w, 9 + n)
    x = 0
    i = 0
    av = 0
    at = 0
    if op == @const@:
        separated(w)
        expect(s, w, 123)
        expect(s, w, @value@)
        expect(s, w, 58)
        x = scalar_literal(s, w, t)
        expect(s, w, 125)
        if n != 0:
            fail(w, 22)
        emit(o, w, 72)
        emit(o, w, 184)
        emit8(o, w, x)
    else:
        if op == @call@:
            separated(w)
            expect(s, w, 123)
            expect(s, w, @function@)
            expect(s, w, 58)
            x = read_function_name(s, w, 0)
            expect(s, w, 125)
            if get(w, 432) == 0:
                if x >= get(w, 1024) or x == get(w, 72):
                    return fail(w, 23)
                fb = FBASE + x * FSTRIDE
                if n != get(w, fb + 24) or t != get(w, fb + 32):
                    return fail(w, 24)
                if get(w, 48) == 0:
                    store(w, CBASE + get(w, 72) * 128 + x, 1)
                while i < n:
                    av = get(w, ARGS + i * 8)
                    at = variable(w, av)
                    if at != get(w, fb + 48 + i * 8):
                        return fail(w, 25)
                    copy_argument(o, w, av, i, at)
                    i = i + 1
                mem(o, w, 141, 7, 5, 0 - frame(w))
                mem(o, w, 141, 6, 5, 0 - frame(w) + 512)
                emit(o, w, 232)
                relocation(o, w, 1, x)
                mem(o, w, 139, 0, 5, 0 - frame(w) + 512)
                normalize(o, w, t)
        else:
            if n != 2:
                return fail(w, 32)
            a = get(w, ARGS)
            b = get(w, ARGS + 8)
            if variable(w, a) != t or variable(w, b) != t or t == 5:
                return fail(w, 34)
            module_operation(o, w, op, a, b, t)
    define(w, v, t)
    if get(w, 40) != 0:
        return 0
    store_var(o, w, v, 0)
    expect(s, w, 10)
    return 0

def module_operation(o:mutbuf, w:mutbuf, op:u64, a:u64, b:u64, t:u64) -> u64:
    load_var(o, w, 0, a, 0)
    load_var(o, w, 1, b, 0)
    emit(o, w, 72)
    if op == @int.add.wrap@:
        emit(o, w, 1)
        emit(o, w, 200)
    if op == @int.sub.wrap@:
        emit(o, w, 41)
        emit(o, w, 200)
    if op == @int.mul.wrap@:
        emit(o, w, 15)
        emit(o, w, 175)
        emit(o, w, 193)
    if op == @bit.and@:
        emit(o, w, 33)
        emit(o, w, 200)
    if op == @bit.or@:
        emit(o, w, 9)
        emit(o, w, 200)
    if op == @bit.xor@:
        emit(o, w, 49)
        emit(o, w, 200)
    normalize(o, w, t)
    return 0

def relocation(o:mutbuf, w:mutbuf, kind:u64, target:u64) -> u64:
    n = get(w, 224)
    if n >= MAX_RELOCATIONS:
        return fail(w, 44)
    if kind == 1 and target < get(w, MBASE + 16):
        put(w, MBASE + 56, get(w, MBASE + 56) + 1)
    if get(w, 48) == 2:
        put(w, FIXBASE + n * 24, get(w, 56))
        put(w, FIXBASE + n * 24 + 8, kind)
        put(w, FIXBASE + n * 24 + 16, target)
    put(w, 224, n + 1)
    emit4(o, w, 0)
    return 0

def fix_all(o:mutbuf, w:mutbuf) -> u64:
    i = 0
    at = 0
    target = 0
    while i < get(w, 224):
        at = get(w, FIXBASE + i * 24)
        target = get(w, FIXBASE + i * 24 + 16)
        if get(w, FIXBASE + i * 24 + 8) != 1:
            return fail(w, 44)
        if target >= get(w, MBASE + 16):
            if target >= get(w, 64):
                return fail(w, 44)
            write4(o, at, get(w, FBASE + target * FSTRIDE) - at - 4)
        i = i + 1
    return 0

def module_exports(s:readbuf, w:mutbuf) -> u64:
    i = 0
    j = 0
    f = 0
    record = 0
    n = get(w, MBASE + 24)
    while i < n:
        record = get(w, EXPORTS + i * 32)
        if module_name(s, w, record + 16, module_uint(s, record)) == 0:
            return fail(w, 68)
        f = lookup_identifier(s, w, FBASE + 240, FSTRIDE, get(w, 64))
        if f < get(w, MBASE + 16) or f == get(w, 64):
            return fail(w, 68)
        j = 0
        while j < i:
            if get(w, EXPORTS + j * 32 + 8) == f:
                return fail(w, 68)
            j = j + 1
        put(w, EXPORTS + i * 32 + 8, f)
        i = i + 1
    i = 0
    while i < get(w, 648):
        f = get(w, 1010448 + i * 48 + 24)
        j = 0
        while j < n and get(w, EXPORTS + j * 32 + 8) != f:
            j = j + 1
        if j == n:
            return fail(w, 68)
        i = i + 1
    return 0

def module_hex(o:mutbuf, w:mutbuf, value:u64, digits:u64) -> u64:
    n = digits
    shift = 0
    c = 0
    while n > 0:
        n = n - 1
        shift = n * 4
        c = (value >> shift) & 15
        if c < 10:
            c = c + 48
        else:
            c = c + 87
        emit(o, w, c)
    return 0

def module_namespace_size(nm:u64, nf:u64, count:u64) -> u64:
    return NAMESPACE_PREFIX_SIZE + 16 + nm + nf + count * 2

def module_namespace(s:readbuf, o:mutbuf, w:mutbuf, ma:u64, nm:u64, fa:u64, nf:u64, fb:u64) -> u64:
    NAMESPACE_PREFIX_EMIT
    emit(o, w, 109)
    module_hex(o, w, nm, 4)
    i = 0
    while i < nm:
        emit(o, w, byte(s, ma + i))
        i = i + 1
    emit(o, w, 102)
    module_hex(o, w, nf, 4)
    i = 0
    while i < nf:
        emit(o, w, byte(s, fa + i))
        i = i + 1
    emit(o, w, 112)
    count = get(w, fb + 24)
    module_hex(o, w, count, 2)
    i = 0
    while i < count:
        module_hex(o, w, get(w, fb + 48 + i * 8), 2)
        i = i + 1
    emit(o, w, 114)
    module_hex(o, w, get(w, fb + 32), 2)
    emit(o, w, 0)
    return 0

def module_symbol(o:mutbuf, w:mutbuf, name:u64, section:u64, value:u64, size:u64, hidden:u64) -> u64:
    emit8(o, w, name | (18 << 32) | (hidden << 40) | (section << 48))
    emit8(o, w, value)
    emit8(o, w, size)
    return 0

def module_finish(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    ni = get(w, MBASE + 16)
    ne = get(w, MBASE + 24)
    np = get(w, 648)
    put(w, MBASE + 64, get(w, 56))
    i = 0
    j = 0
    while i < np:
        export_wrapper(o, w, 1010448 + i * 48)
        i = i + 1
    text = get(w, 56) - 64
    align8(o, w)
    symbols = get(w, 56)
    emit8(o, w, 0)
    emit8(o, w, 0)
    emit8(o, w, 0)
    emit8(o, w, 281487861612544)
    emit8(o, w, 0)
    emit8(o, w, 0)
    string_size = 1
    f = 0
    fb = 0
    end = 0
    record = 0
    nm = 0
    nf = 0
    ma = 0
    fa = 0
    i = 0
    while i < ne:
        record = EXPORTS + i * 32
        f = get(w, record + 8)
        fb = FBASE + f * FSTRIDE
        end = get(w, MBASE + 64)
        if f + 1 < get(w, 64):
            end = get(w, FBASE + (f + 1) * FSTRIDE)
        module_symbol(o, w, string_size, 1, get(w, fb) - 64, end - get(w, fb), 2)
        string_size = string_size + module_namespace_size(get(w, MBASE + 8), get(w, record + 24), get(w, fb + 24)) + 1
        i = i + 1
    i = 0
    while i < np:
        record = 1010448 + i * 48
        module_symbol(o, w, string_size, 1, get(w, record + 32) - 64, get(w, record + 40), 0)
        string_size = string_size + get(w, record + 8) + 1
        i = i + 1
    i = 0
    while i < ni:
        record = get(w, IMPORTS + i * 8)
        module_symbol(o, w, string_size, 0, 0, 0, 2)
        string_size = string_size + module_namespace_size(module_uint(s, record + 8), module_uint(s, record + 16), get(w, FBASE + i * FSTRIDE + 24)) + 1
        i = i + 1
    strings = get(w, 56)
    emit(o, w, 0)
    i = 0
    while i < ne:
        record = EXPORTS + i * 32
        fb = FBASE + get(w, record + 8) * FSTRIDE
        module_namespace(s, o, w, 64, get(w, MBASE + 8), get(w, record + 16), get(w, record + 24), fb)
        i = i + 1
    i = 0
    while i < np:
        record = 1010448 + i * 48
        j = 0
        while j < get(w, record + 8):
            emit(o, w, byte(s, get(w, record) + j))
            j = j + 1
        emit(o, w, 0)
        i = i + 1
    i = 0
    while i < ni:
        record = get(w, IMPORTS + i * 8)
        nm = module_uint(s, record + 8)
        nf = module_uint(s, record + 16)
        ma = record + 168 + module_uint(s, record)
        fa = ma + nm
        module_namespace(s, o, w, ma, nm, fa, nf, FBASE + i * FSTRIDE)
        i = i + 1
    names = get(w, 56)
    SECTION_NAMES_EMIT
    align8(o, w)
    relocs = get(w, 56)
    i = 0
    target = 0
    if get(w, 48) == 1:
        while i < get(w, MBASE + 56):
            emit8(o, w, 0)
            emit8(o, w, 0)
            emit8(o, w, 0)
            i = i + 1
    else:
        while i < get(w, 224):
            record = FIXBASE + i * 24
            target = get(w, record + 16)
            if get(w, record + 8) == 1 and target < ni:
                emit8(o, w, get(w, record) - 64)
                emit8(o, w, ((2 + ne + np + target) << 32) | 4)
                emit8(o, w, 18446744073709551612)
            i = i + 1
    headers = get(w, 56)
    if get(w, 48) == 2:
        put(o, 40, headers)
        write4(o, 60, 262151)
    elf_section(o, w, 0, 0, 0, 0, 0, 0, 0)
    elf_section(o, w, 4294967297, 6, 64, text, 0, 16, 0)
    elf_section(o, w, 8589934599, 0, symbols, (2 + ne + np + ni) * 24, 8589934595, 8, 24)
    elf_section(o, w, 12884901903, 0, strings, string_size, 0, 1, 0)
    elf_section(o, w, 12884901911, 0, names, 60, 0, 1, 0)
    elf_section(o, w, 4294967329, 0, names + 60, 0, 0, 1, 0)
    elf_section(o, w, 17179869233, 0, relocs, get(w, MBASE + 56) * 24, 4294967298, 8, 24)
    return 0

'''

NAMESPACE_PREFIX = b'.hia_slots_v1_effect0.'
SECTION_NAMES = b'\0.text\0.symtab\0.strtab\0.shstrtab\0.note.GNU-stack\0.rela.text\0'
assert len(SECTION_NAMES) == 60
assert EXPORTS + 128 * 32 <= 1048576

def _emissions(raw):
    return '\n    '.join(
        f'emit_bytes(o, w, {int.from_bytes(raw[i:i+8], "little")}, {len(raw[i:i+8])})'
        for i in range(0, len(raw), 8))

def source_program():
    original = base.source_program(byte_word_io=True, module_profile=True)
    original_nodes = ast.parse(original).body
    definitions = {n.name: n for n in original_nodes}
    if len(definitions) != len(original_nodes) or not all(isinstance(n, ast.FunctionDef) for n in original_nodes):
        raise ValueError('original authoring definitions changed')
    fragments = []
    for name in REUSED:
        node = definitions.get(name)
        if node is None:
            raise ValueError('missing retained native implementation: ' + name)
        fragments.append(ast.get_source_segment(original, node) + '\n')
    own = SOURCE.replace('NAMESPACE_PREFIX_SIZE', str(len(NAMESPACE_PREFIX)))
    own = own.replace('NAMESPACE_PREFIX_EMIT', _emissions(NAMESPACE_PREFIX))
    own = own.replace('SECTION_NAMES_EMIT', _emissions(SECTION_NAMES))
    for key in ('MBASE', 'IMPORTS', 'EXPORTS', 'MAGIC'):
        own = own.replace(key, str(globals()[key]))
    for key in ('FBASE', 'FSTRIDE', 'BBASE', 'BSTRIDE', 'VBASE', 'ARGS', 'FIXBASE',
                'CBASE', 'CSTATE', 'MAX_INSTRUCTIONS', 'MAX_CORE_NODES', 'MAX_RELOCATIONS'):
        value = {'MAX_INSTRUCTIONS': MODULE_MAX_INSTRUCTIONS,
                 'MAX_RELOCATIONS': MODULE_MAX_RELOCATIONS}.get(key, getattr(base, key))
        own = own.replace(key, str(value))
    for key, value in base.W.items():
        own = own.replace('@' + key + '@', str(value))
    text = own + '\n' + '\n'.join(fragments)
    nodes = ast.parse(text).body
    names = [n.name for n in nodes]
    if len(names) != len(set(names)) or names[0] != 'compile':
        raise ValueError('duplicate or incorrect native module entry')
    # No external stub declarations or source rewrites enter the compiler's
    # own Core. These are all actual native functions; native import records
    # are input data checked by the module compiler at runtime.
    return text

def document():
    nodes = ast.parse(source_program()).body
    names = base._source_function_names(nodes)
    signatures = {n.name: ([a.annotation.id for a in n.args.args], n.returns.id) for n in nodes}
    total = base.total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = base.Builder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({'name': names[node.name],
            'params': [builder.param(x) for x in builder.params],
            'returns': [builder.returns], 'effects': ['read', 'write', 'trap'],
            'entry': 'b0', 'blocks': builder.blocks})
    result = base.compact_authoring_cfg({'schema': 'hepta.hia.program.v8',
        'module': 'selfhost', 'functions': functions})
    blocks = [b for f in result['functions'] for b in f['blocks']]
    if (len(result['functions']) > 128 or len(blocks) > 1536
            or any(len(f['blocks']) > 256 for f in result['functions'])
            or any(len(b['params']) > 16 for b in blocks)
            or any(len({p['name'] for b in f['blocks']
                        for p in [*b['params'], *(v for op in b['ops'] for v in op['out'])]}) > 2048
                   for f in result['functions'])
            or sum(len(b['ops']) for b in blocks) > MODULE_MAX_INSTRUCTIONS):
        raise ValueError('native module producer exceeds unchanged compiler capacities')
    return result

def main():
    import sys
    if sys.argv[1:] not in ([], ['--check']):
        raise SystemExit('usage: python -m tools.generate_hia_scalar_module_object [--check]')
    source = render_assembly(document())
    if sys.argv[1:]:
        if not SOURCE_PATH.is_file() or SOURCE_PATH.read_bytes() != source.encode():
            raise SystemExit('generated scalar module object source is stale')
    else:
        SOURCE_PATH.write_text(source)
    print(SOURCE_PATH)

if __name__ == '__main__':
    main()
