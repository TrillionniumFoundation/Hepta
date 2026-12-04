"""Author the independent reference ALU using ordinary HIA Core operations."""

import ast
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from hepta.hia_scalar_reference_native import (
    ALLOCATION_MAGIC, BYTE_MAGIC, CHAIN_MAGIC, DOMAIN_MAGIC, LOAN_MAGIC, MAGIC, OBSERVATION_MAGIC,
    ARENA_BYTES_MAGIC, OPCODES, OWNER_MAGIC, OWNER_RECORD_BYTES, RESULT, STORAGE_MAGIC,
)
from hepta.hia_opcodes import opcode_spec
from hepta.hia_scalar_reference_wire import (
    MAX_FRAME_WORDS, MAX_PACKET_BYTES, PROGRAM_MAGIC, PROGRAM_RESULT, RESOURCE_CODES, RESOURCE_KINDS,
    RESOURCE_PROGRAM_MAGIC, RESOURCE_SIGNATURES, RETURN_LOANS_CODE,
)
from tools.generate_hia_elf_linker import LinkerBuilder, SOURCE as STATIC_SOURCE
from tools.generate_hia_selfhost import compact_authoring_cfg, total_scalar_functions


SOURCE = '''
def execute(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 8:
        return 4294967295
    if uint(s, 0, 8) == @PROGRAM_MAGIC@ or uint(s, 0, 8) == @RESOURCE_PROGRAM_MAGIC@:
        return reference_program(s, o, w)
    if uint(s, 0, 8) == @BYTE_MAGIC@:
        return byte_operation(s, o, w)
    if uint(s, 0, 8) == @ALLOCATION_MAGIC@:
        return allocation_decision(s, o)
    if uint(s, 0, 8) == @DOMAIN_MAGIC@:
        return finite_arguments(s, o)
    if uint(s, 0, 8) == @OBSERVATION_MAGIC@:
        return same_observation(s)
    if uint(s, 0, 8) == @LOAN_MAGIC@:
        return loan_operation(s, o, w)
    if uint(s, 0, 8) == @CHAIN_MAGIC@:
        return chain_operation(s, o, w)
    if uint(s, 0, 8) == @OWNER_MAGIC@:
        return owner_operation(s, o, w)
    if uint(s, 0, 8) == @STORAGE_MAGIC@:
        return attach_storage(s, o, w)
    if uint(s, 0, 8) == @ARENA_BYTES_MAGIC@:
        return storage_bytes(s, o, w)
    if length(s) != 56:
        return 4294967295
    if length(o) < 24:
        return 4294967294
    if uint(s, 0, 8) != @MAGIC@:
        return 4294967295
    op = uint(s, 8, 8)
    width = uint(s, 16, 8)
    flags = uint(s, 24, 8)
    if op == 0 or op > @select@ or flags > 15:
        return 4294967295
    if width != 1 and width != 8 and width != 16 and width != 32 and width != 64:
        return 4294967295
    if width == 1 and (flags & 1) != 0:
        return 4294967295
    put(o, 0, @RESULT@)
    calculate(op, width, flags, uint(s, 32, 8), uint(s, 40, 8), uint(s, 48, 8), o, 8)
    return 24

def calculate(op:u64, width:u64, flags:u64, a:u64, b:u64, c:u64, o:mutbuf, at:u64) -> u64:
    wordmask = 18446744073709551615 >> (64 - width)
    signbit = 1 << (width - 1)
    signed = flags & 1
    negative_a = (flags >> 1) & 1
    negative_b = (flags >> 2) & 1
    value = 0
    error = 0
    if op <= @int.mul.checked@:
        checked = op >= @int.add.checked@
        if op == @int.add.wrap@ or op == @int.add.checked@:
            value = a + b
            if checked:
                if signed == 0 and value < a:
                    error = 1
                elif signed != 0 and (((a ^ value) & (b ^ value)) >> 63) != 0:
                    error = 1
        elif op == @int.sub.wrap@ or op == @int.sub.checked@:
            value = a - b
            if checked:
                if signed == 0 and a < b:
                    error = 1
                elif signed != 0 and (((a ^ b) & (a ^ value)) >> 63) != 0:
                    error = 1
        else:
            value = a * b
            if checked and product_fits(a, b, negative_a, negative_b, signed, wordmask, signbit) == 0:
                error = 1
        if checked and normalize(value, wordmask, signbit, signed) != value:
            error = 1
    elif op == @int.div.checked@ or op == @int.rem.checked@:
        if b == 0:
            error = 2
        elif signed != 0 and a == 0 - signbit and b == 18446744073709551615:
            error = 3
        else:
            lhs = magnitude(a, negative_a)
            rhs = magnitude(b, negative_b)
            if op == @int.div.checked@:
                value = lhs // rhs
                if negative_a != negative_b:
                    value = 0 - value
            else:
                value = lhs % rhs
                if negative_a != 0:
                    value = 0 - value
    elif op == @int.shl.checked@ or op == @int.shr.checked@:
        if b >= width:
            error = 4
        elif op == @int.shl.checked@:
            value = a << b
        else:
            value = a >> b
            if signed != 0 and negative_a != 0:
                value = value | (18446744073709551615 ^ (18446744073709551615 >> b))
    elif op == @int.neg.checked@:
        value = 0 - a
        if (signed == 0 and a != 0) or a == 0 - signbit or normalize(value, wordmask, signbit, signed) != value:
            error = 1
    elif op == @bit.and@ or op == @bool.and@:
        value = a & b
    elif op == @bit.or@ or op == @bool.or@:
        value = a | b
    elif op == @bit.xor@:
        value = a ^ b
    elif op == @bit.not@:
        value = a ^ 18446744073709551615
    elif op == @bool.not@:
        value = a ^ 1
    elif op >= @compare.eq@ and op <= @compare.ge@:
        value = comparison(op, a, b, negative_a, negative_b)
    elif op == @cast.wrap@ or op == @cast.checked@:
        value = normalize(a, wordmask, signbit, signed)
        if op == @cast.checked@:
            target_negative = 0
            if signed != 0 and (value >> 63) != 0:
                target_negative = 1
            if value != a or target_negative != negative_a:
                error = 1
    else:
        value = c
        if a != 0:
            value = b
    if error != 0:
        value = 0
    else:
        value = normalize(value, wordmask, signbit, signed)
    put(o, at, error)
    put(o, at + 8, value)
    return error

def product_fits(a:u64, b:u64, negative_a:u64, negative_b:u64, signed:u64, wordmask:u64, signbit:u64) -> u64:
    limit = wordmask
    if signed != 0:
        limit = signbit
        if negative_a == negative_b:
            limit = limit - 1
    lhs = magnitude(a, negative_a)
    rhs = magnitude(b, negative_b)
    if rhs != 0 and lhs > limit // rhs:
        return 0
    return 1

def magnitude(value:u64, negative:u64) -> u64:
    if negative == 0:
        return value
    return 0 - value

def normalize(value:u64, wordmask:u64, signbit:u64, signed:u64) -> u64:
    result = value & wordmask
    if signed != 0 and (result & signbit) != 0:
        result = result | (18446744073709551615 ^ wordmask)
    return result

def comparison(op:u64, a:u64, b:u64, negative_a:u64, negative_b:u64) -> u64:
    equal = a == b and negative_a == negative_b
    less = negative_a > negative_b or (negative_a == negative_b and a < b)
    matched = equal
    if op == @compare.ne@:
        matched = not equal
    elif op == @compare.lt@:
        matched = less
    elif op == @compare.le@:
        matched = less or equal
    elif op == @compare.gt@:
        matched = not less and not equal
    elif op == @compare.ge@:
        matched = not less
    if matched:
        return 1
    return 0

def reference_program(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    return reference_program_with_args(s, o, w, 0)

def reference_program_with_args(s:readbuf, o:mutbuf, w:mutbuf, preloaded:u64) -> u32:
    if length(s) < 72 or length(s) > @MAX_PACKET_BYTES@:
        return 4294967295
    if uint(s, 8, 8) == 0 or uint(s, 8, 8) > 10000000:
        return 4294967295
    depth = uint(s, 16, 8)
    registers = uint(s, 24, 8)
    bounce = uint(s, 32, 8)
    arguments = uint(s, 40, 8)
    arg_count = uint(s, 48, 8)
    result_count = uint(s, 56, 8)
    if depth == 0 or depth > 256 or registers == 0 or registers > @MAX_FRAME_WORDS@ or bounce == 0 or bounce > @MAX_FRAME_WORDS@ - registers:
        return 4294967295
    stride = (registers + bounce + 1) * 8
    if arg_count > registers or result_count > bounce or within(length(s), arguments, arg_count * 8) == 0:
        return 4294967295
    if length(w) < 64 + stride or length(o) < 32 + result_count * 8:
        return 4294967294
    resource = uint(s, 0, 8) == @RESOURCE_PROGRAM_MAGIC@
    if resource and length(o) < 32 + bounce * 8:
        return 4294967294
    start = uint(s, 64, 8)
    saved = get(w, 8)
    if saved == 0:
        put(w, 0, 0)
        put(w, 8, 0)
        put(w, 16, depth)
        put(w, 24, stride)
        put(w, 32, registers * 8)
        put(w, 40, 0)
        if preloaded == 0:
            i = 0
            while i < arg_count:
                put(w, 64 + i * 8, uint(s, arguments + i * 8, 8))
                i = i + 1
    else:
        if get(w, 16) != depth or get(w, 24) != stride or get(w, 32) != registers * 8:
            return 4294967295
        active_depth = get(w, 40)
        if active_depth >= depth or within(length(s), saved, 64) == 0:
            return 4294967295
        if length(w) < 64 + (active_depth + 1) * stride or get(w, 0) > uint(s, 8, 8):
            return 4294967295
        operation = uint(s, saved, 8)
        if operation == 38:
            if not resource or resume_resource(s, o, w) == 0:
                return 4294967295
        elif operation != 33:
            return 4294967295
    status = run_program(s, w, start)
    if status == 13:
        return resource_request(s, o, w)
    if status == 14:
        put(o, 0, @PROGRAM_RESULT@)
        put(o, 8, 14)
        put(o, 16, get(w, 0))
        put(o, 24, 64 + (get(w, 40) + 2) * stride)
        return 32
    if status >= 12:
        return 4294967295
    put(o, 0, @PROGRAM_RESULT@)
    put(o, 8, status)
    put(o, 16, get(w, 0))
    put(o, 24, get(w, 40))
    if status != 0:
        return 32
    i = 0
    while i < result_count:
        put(o, 32 + i * 8, get(w, 64 + registers * 8 + i * 8))
        i = i + 1
    return 32 + result_count * 8

def tick(s:readbuf, w:mutbuf) -> u64:
    steps = get(w, 0) + 1
    put(w, 0, steps)
    if steps > uint(s, 8, 8):
        return 0
    return 1

def gather(s:readbuf, w:mutbuf, listing:u64, count:u64, frame:u64, target:u64) -> u64:
    if count > @MAX_FRAME_WORDS@ or within(length(s), listing, count * 8) == 0:
        return 0
    i = 0
    while i < count:
        slot = uint(s, listing + i * 8, 8)
        if slot >= get(w, 32) // 8:
            return 0
        put(w, target + i * 8, get(w, frame + slot * 8))
        i = i + 1
    return 1

def run_program(s:readbuf, w:mutbuf, start:u64) -> u64:
    pc = start
    depth = 0
    stride = get(w, 24)
    saved = get(w, 8)
    resumed = saved != 0
    resumed_call = False
    if saved == 0:
        if tick(s, w) == 0:
            return 5
    else:
        pc = saved + 64
        if uint(s, saved, 8) == 33:
            pc = saved
            resumed_call = True
        depth = get(w, 40)
        put(w, 8, 0)
        put(w, 40, 0)
    frame = 64 + depth * stride
    while pc != 0:
        if within(length(s), pc, 64) == 0:
            return 12
        op = uint(s, pc, 8)
        if op == 39:
            # This synthetic return follows an already-charged validation
            # request. It is never a legal entry or jump target.
            if not resumed:
                return 12
        elif not resumed_call and tick(s, w) == 0:
            return 5
        resumed = False
        resumed_call = False
        if op >= 1 and op <= @select@:
            status = scalar_command(s, w, pc, frame, op)
            if status != 0:
                return status
            pc = pc + 64
        elif op == 32:
            slot = uint(s, pc + 8, 8)
            if slot >= get(w, 32) // 8:
                return 12
            put(w, frame + slot * 8, uint(s, pc + 16, 8))
            pc = pc + 64
        elif op == 33:
            if depth + 1 >= get(w, 16):
                return 6
            if length(w) < 64 + (depth + 2) * stride:
                put(w, 8, pc)
                put(w, 40, depth)
                return 14
            pc = enter_call(s, w, pc, frame)
            if pc == 0:
                return 12
            frame = frame + stride
            depth = depth + 1
            if tick(s, w) == 0:
                return 5
        elif op == 34 or op == 39:
            count = uint(s, pc + 16, 8)
            if count > (stride - get(w, 32) - 8) // 8:
                return 12
            if gather(s, w, uint(s, pc + 8, 8), count, frame, frame + get(w, 32)) == 0:
                return 12
            if depth == 0:
                if count != uint(s, 56, 8):
                    return 12
                return 0
            return_pc = get(w, frame + stride - 8)
            if complete_call(s, w, return_pc, frame, count) == 0:
                return 12
            frame = frame - stride
            depth = depth - 1
            pc = return_pc + 64
        elif op == 35:
            trap = uint(s, pc + 8, 8)
            if trap >= 5:
                return 12
            return 7 + trap
        elif op == 36 or op == 37:
            edge = uint(s, pc + 8, 8)
            if op == 37:
                if edge >= get(w, 32) // 8:
                    return 12
                if get(w, frame + edge * 8) != 0:
                    edge = uint(s, pc + 16, 8)
                else:
                    edge = uint(s, pc + 24, 8)
            pc = transfer(s, w, edge, frame)
        elif op == 38 and uint(s, 0, 8) == @RESOURCE_PROGRAM_MAGIC@:
            put(w, 8, pc)
            put(w, 40, depth)
            return 13
        else:
            return 12
    return 12

def resource_request(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    pc = get(w, 8)
    count = uint(s, pc + 24, 8)
    outputs = uint(s, pc + 40, 8)
    descriptor = uint(s, pc + 8, 8)
    if valid_resource_command(s, descriptor, count, outputs) == 0:
        return 4294967295
    registers = get(w, 32)
    stride = get(w, 24)
    if count > (stride - registers - 8) // 8:
        return 4294967295
    frame = 64 + get(w, 40) * stride
    bounce = frame + registers
    if gather(s, w, uint(s, pc + 16, 8), count, frame, bounce) == 0:
        return 4294967295
    put(o, 0, @PROGRAM_RESULT@)
    put(o, 8, 13)
    put(o, 16, get(w, 0))
    put(o, 24, descriptor)
    i = 0
    while i < count:
        put(o, 32 + i * 8, get(w, bounce + i * 8))
        i = i + 1
    return 32 + count * 8

def valid_resource_command(s:readbuf, site:u64, inputs:u64, outputs:u64) -> u64:
    extent = uint(s, 40, 8)
    if site < 72 or site % 8 != 0 or within(extent, site, 32) == 0:
        return 0
    code = uint(s, site, 8)
    kind = uint(s, site + 8, 8)
    if kind >= @RESOURCE_KINDS@ or uint(s, site + 16, 8) != inputs or uint(s, site + 24, 8) != outputs:
        return 0
    if code != @RETURN_LOANS_CODE@:
        signature = resource_signature(code)
        if ((signature >> kind) & 1) != 0 and (signature >> 8 & 255) == inputs and signature >> 16 == outputs:
            return 1
        return 0
    if kind != 0 or outputs == 0 or inputs <= outputs or outputs > (extent - site - 32) // 8:
        return 0
    restored = 0
    i = 0
    while i < outputs:
        origin = uint(s, site + 32 + i * 8, 8)
        if origin != 0:
            ordinal = origin >> 1
            if ordinal <= outputs or ordinal > inputs:
                return 0
            restored = 1
        i = i + 1
    return restored

def resource_signature(code:u64) -> u64:
@RESOURCE_SIGNATURES@
    return 0

def resume_resource(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    pc = get(w, 8)
    depth = get(w, 40)
    count = uint(s, pc + 40, 8)
    listing = uint(s, pc + 32, 8)
    stride = get(w, 24)
    registers = get(w, 32)
    if count > (stride - registers - 8) // 8 or within(length(s), listing, count * 8) == 0:
        return 0
    frame = 64 + depth * stride
    i = 0
    while i < count:
        slot = uint(s, listing + i * 8, 8)
        if slot >= registers // 8:
            return 0
        put(w, frame + slot * 8, get(o, 32 + i * 8))
        i = i + 1
    return 1

def scalar_command(s:readbuf, w:mutbuf, pc:u64, frame:u64, op:u64) -> u64:
    limit = get(w, 32) // 8
    target = uint(s, pc + 8, 8)
    one = uint(s, pc + 16, 8)
    two = uint(s, pc + 24, 8)
    three = uint(s, pc + 32, 8)
    if target >= limit or one >= limit or two >= limit or three >= limit:
        return 12
    width = uint(s, pc + 40, 8)
    if width != 1 and width != 8 and width != 16 and width != 32 and width != 64:
        return 12
    types = uint(s, pc + 48, 8)
    a = get(w, frame + one * 8)
    b = get(w, frame + two * 8)
    c = get(w, frame + three * 8)
    flags = (types & 1) | ((a >> 62) & types & 2) | ((b >> 61) & types & 4)
    status = calculate(op, width, flags, a, b, c, w, 48)
    if status != 0:
        put(w, 40, uint(s, pc + 56, 8))
        return status
    put(w, frame + target * 8, get(w, 56))
    return 0

def enter_call(s:readbuf, w:mutbuf, pc:u64, frame:u64) -> u64:
    callee = uint(s, pc + 8, 8)
    if callee >= 1024 or within(length(s), 64 + callee * 8, 8) == 0:
        return 0
    count = uint(s, pc + 24, 8)
    if count > get(w, 32) // 8:
        return 0
    child = frame + get(w, 24)
    if gather(s, w, uint(s, pc + 16, 8), count, frame, child) == 0:
        return 0
    bindings = uint(s, pc + 48, 8)
    bind_count = uint(s, pc + 56, 8)
    if bind_count > count or within(length(s), bindings, bind_count * 16) == 0:
        return 0
    i = 0
    while i < bind_count:
        src = uint(s, bindings + i * 16, 8)
        dst = uint(s, bindings + i * 16 + 8, 8)
        if src >= count or dst < count or dst >= get(w, 32) // 8:
            return 0
        put(w, child + dst * 8, get(w, child + src * 8))
        i = i + 1
    put(w, child + get(w, 24) - 8, pc)
    return uint(s, 64 + callee * 8, 8)

def complete_call(s:readbuf, w:mutbuf, pc:u64, child:u64, count:u64) -> u64:
    out = uint(s, pc + 32, 8)
    returns = uint(s, pc + 40, 8)
    if returns != count or within(length(s), out, returns * 8) == 0:
        return 0
    frame = child - get(w, 24)
    slot = 0
    while slot < returns:
        target = uint(s, out + slot * 8, 8)
        if target >= get(w, 32) // 8:
            return 0
        put(w, frame + target * 8, get(w, child + get(w, 32) + slot * 8))
        slot = slot + 1
    return 1

def transfer(s:readbuf, w:mutbuf, edge:u64, frame:u64) -> u64:
    if within(length(s), edge, 24) == 0:
        return 0
    count = uint(s, edge + 16, 8)
    if count > get(w, 32) // 8 or count > (get(w, 24) - get(w, 32) - 8) // 8:
        return 0
    bounce = frame + get(w, 32)
    if gather(s, w, uint(s, edge + 8, 8), count, frame, bounce) == 0:
        return 0
    i = 0
    while i < count:
        put(w, frame + i * 8, get(w, bounce + i * 8))
        i = i + 1
    return uint(s, edge, 8)

def byte_operation(s:readbuf, target:mutbuf, source:mutbuf) -> u32:
    if length(s) != 48:
        return 4294967295
    op = uint(s, 8, 8)
    offset = uint(s, 16, 8)
    other = uint(s, 24, 8)
    count = uint(s, 32, 8)
    value = uint(s, 40, 8)
    if op >= 7 and op <= 10:
        if within(length(target), offset, 8) == 0:
            return 4294967293
        if op <= 8 and length(source) < 8:
            return 4294967295
        result = word_memory(target, offset, op, value)
        if op <= 8:
            put(source, 0, result)
        return 0
    if op == 1 or op == 2 or op == 6:
        if offset >= length(target):
            return 4294967293
        if op == 1:
            return 256 + byte(target, offset)
        if op == 2:
            if value > 255:
                return 4294967295
            store(target, offset, value)
        else:
            if other >= length(target):
                return 4294967293
            original = byte(target, offset)
            store(target, offset, byte(target, other))
            store(target, other, original)
    elif op == 3 or op == 4 or op == 5:
        if within(length(target), offset, count) == 0:
            return 4294967293
        if op == 3:
            if value > 255:
                return 4294967295
            i = 0
            while i < count:
                store(target, offset + i, value)
                i = i + 1
        elif op == 4:
            if within(length(source), other, count) == 0:
                return 4294967293
            i = 0
            while i < count:
                store(target, offset + i, byte(source, other + i))
                i = i + 1
        else:
            if within(length(target), other, count) == 0:
                return 4294967293
            move_bytes(target, offset, other, count)
    else:
        return 4294967295
    return 0

def word_memory(target:mutbuf, at:u64, op:u64, value:u64) -> u64:
    if op == 7:
        return load_word_le(target, at)
    if op == 8:
        return load_word_be(target, at)
    if op == 9:
        store_word_le(target, at, value)
    else:
        store_word_be(target, at, value)
    return 0

def move_bytes(target:mutbuf, offset:u64, source:u64, count:u64) -> u64:
    if offset <= source:
        i = 0
        while i < count:
            store(target, offset + i, byte(target, source + i))
            i = i + 1
    else:
        i = count
        while i > 0:
            i = i - 1
            store(target, offset + i, byte(target, source + i))
    return 0

def allocation_decision(s:readbuf, o:mutbuf) -> u32:
    if length(s) != 48:
        return 4294967295
    if length(o) < 24:
        return 4294967294
    amount = uint(s, 8, 8)
    maximum = uint(s, 16, 8)
    live = uint(s, 24, 8)
    attempts = uint(s, 32, 8)
    if maximum > 1073741824 or live > maximum or attempts >= 10000000:
        return 4294967295
    status = allocation_status(amount, maximum, live, attempts, uint(s, 40, 8))
    if status >= 3:
        attempts = attempts + 1
    put(o, 0, @RESULT@)
    put(o, 8, status)
    put(o, 16, attempts)
    return 24

def allocation_status(amount:u64, maximum:u64, live:u64, attempts:u64, fail_at:u64) -> u64:
    if amount > 9223372036854775807:
        return 1
    if amount > maximum - live:
        return 2
    if amount == 0:
        return 0
    if attempts + 1 == fail_at:
        return 3
    return 4

def owner_operation(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) != 40 or length(w) < @OWNER_RECORD_BYTES@ or length(o) < 80:
        return 4294967295
    operation = uint(s, 8, 8)
    subject = uint(s, 16, 8)
    maximum = uint(s, 24, 8)
    live = get(w, 64)
    if operation > 4 or maximum > 1073741824 or live > maximum:
        return 4294967295
    put(o, 0, @RESULT@)
    put(o, 8, 0)
    put(o, 16, 0)
    if operation == 0:
        i = 24
        while i < 80:
            put(o, i, get(w, i))
            i = i + 8
    elif operation == 1:
        attempts = get(w, 24)
        if attempts >= 10000000:
            return 4294967295
        decision = allocation_status(subject, maximum, live, attempts, uint(s, 32, 8))
        if decision >= 3:
            put(w, 24, attempts + 1)
        put(o, 16, decision)
    elif operation == 2:
        if subject != 0:
            return 4294967295
        token = claim_owner(w, 0)
        if token == 0:
            put(o, 8, 3)
        put(o, 16, token >> 1)
    else:
        slot = arena_slot(w, (subject << 1) | 1, @OWNER_RECORD_BYTES@)
        if subject == 0 or subject >= 4611686018427387904 or slot == 0:
            put(o, 8, 1)
            return 80
        amount = get(w, slot + 16)
        put(o, 16, amount)
        put(o, 24, get(w, slot + 24))
        if operation == 4:
            drop_storage(w, slot)
    return 80

def drop_storage(w:mutbuf, slot:u64) -> u64:
    amount = get(w, slot + 16)
    if amount != 0:
        unlink_storage(w, slot)
        put(w, 40, get(w, 40) + 1)
        put(w, 64, get(w, 64) - amount)
    arena_release(w, slot, @OWNER_RECORD_BYTES@)
    put(w, 56, get(w, 56) + 1)
    return 0

def claim_owner(w:mutbuf, amount:u64) -> u64:
    token = arena_claim(w, @OWNER_RECORD_BYTES@)
    if token == 0:
        return 0
    slot = arena_slot(w, token, @OWNER_RECORD_BYTES@)
    put(w, slot + 16, amount)
    put(w, slot + 24, 0)
    put(w, slot + 32, 0)
    put(w, slot + 40, 0)
    put(w, 48, get(w, 48) + 1)
    if amount != 0:
        live = get(w, 64) + amount
        put(w, 32, get(w, 32) + 1)
        put(w, 64, live)
        if live > get(w, 72):
            put(w, 72, live)
    return token

def attach_storage(s:readbuf, backing:mutbuf, w:mutbuf) -> u32:
    if length(s) != 24 or length(w) < @OWNER_RECORD_BYTES@:
        return 4294967295
    return allocate_storage(backing, w, uint(s, 8, 8), uint(s, 16, 8))

def allocate_storage(backing:mutbuf, w:mutbuf, amount:u64, maximum:u64) -> u32:
    return allocate_storage_after_prefix(backing, w, amount, maximum, 0)

def allocate_storage_after_prefix(backing:mutbuf, w:mutbuf, amount:u64, maximum:u64, prefix:u64) -> u32:
    capacity = length(backing)
    live = get(w, 64)
    end = get(w, 96)
    if maximum > 1073741824 or live > maximum or amount == 0 or amount > maximum - live:
        return 4294967295
    if prefix > capacity or capacity - prefix > maximum or end < prefix or end > capacity or live > end - prefix:
        return 4294967295
    required = live + amount
    if required > capacity - prefix:
        put(w, 104, prefix + required)
        return 2
    token = claim_owner(w, amount)
    if token == 0:
        return 3
    if amount > capacity - end:
        end = compact_storage(backing, w)
    slot = arena_slot(w, token, @OWNER_RECORD_BYTES@)
    tail = get(w, 88)
    if tail == 0:
        put(w, 80, slot)
    else:
        put(w, tail + 32, slot)
    put(w, slot + 24, end)
    put(w, slot + 40, tail)
    put(w, 88, slot)
    put(w, 96, end + amount)
    fill_range(backing, end, amount, 0)
    put(w, 104, token >> 1)
    return 0

def owner_span(w:mutbuf, ident:u64, capacity:u64) -> u64:
    if ident == 0 or ident >= 4611686018427387904:
        return 0
    slot = arena_slot(w, (ident << 1) | 1, @OWNER_RECORD_BYTES@)
    if slot == 0 or within(capacity, get(w, slot + 24), get(w, slot + 16)) == 0:
        return 0
    return slot

def storage_bytes(s:readbuf, backing:mutbuf, w:mutbuf) -> u32:
    if length(s) != 64 or length(w) < @OWNER_RECORD_BYTES@:
        return 4294967295
    return access_storage(backing, w, uint(s, 8, 8), uint(s, 16, 8), uint(s, 24, 8), uint(s, 32, 8), uint(s, 40, 8), uint(s, 48, 8), uint(s, 56, 8))

def access_storage(backing:mutbuf, w:mutbuf, operation:u64, ident:u64, source:u64, offset:u64, other:u64, count:u64, value:u64) -> u32:
    if operation < 1 or operation > 10:
        return 4294967295
    slot = owner_span(w, ident, length(backing))
    if slot == 0:
        return 4294967295
    start = get(w, slot + 24)
    size = get(w, slot + 16)
    if operation >= 7:
        if within(size, offset, 8) == 0:
            return 4294967293
        result = word_memory(backing, start + offset, operation, value)
        if operation <= 8:
            put(w, 104, result)
        return 0
    if operation == 1 or operation == 2:
        if offset >= size:
            return 4294967293
        if operation == 1:
            return 256 + byte(backing, start + offset)
        if value > 255:
            return 4294967295
        store(backing, start + offset, value)
    elif operation == 6:
        if offset >= size or other >= size:
            return 4294967293
        if offset != other:
            previous = byte(backing, start + offset)
            store(backing, start + offset, byte(backing, start + other))
            store(backing, start + other, previous)
    else:
        if within(size, offset, count) == 0:
            return 4294967293
        if operation == 3:
            if value > 255:
                return 4294967295
            i = 0
            while i < count:
                store(backing, start + offset + i, value)
                i = i + 1
        elif operation == 4:
            if source == ident:
                return 4294967295
            source_slot = owner_span(w, source, length(backing))
            if source_slot == 0:
                return 4294967295
            if within(get(w, source_slot + 16), other, count) == 0:
                return 4294967293
            move_bytes(backing, start + offset, get(w, source_slot + 24) + other, count)
        else:
            if within(size, other, count) == 0:
                return 4294967293
            move_bytes(backing, start + offset, start + other, count)
    return 0

def compact_storage(backing:mutbuf, w:mutbuf) -> u64:
    slot = get(w, 80)
    end = 0
    while slot != 0:
        at = get(w, slot + 24)
        amount = get(w, slot + 16)
        if at != end:
            move_bytes(backing, end, at, amount)
            put(w, slot + 24, end)
        end = end + amount
        slot = get(w, slot + 32)
    return end

def unlink_storage(w:mutbuf, slot:u64) -> u64:
    next = get(w, slot + 32)
    prev = get(w, slot + 40)
    if prev == 0:
        put(w, 80, next)
    else:
        put(w, prev + 32, next)
    if next == 0:
        end = 0
        if prev != 0:
            end = get(w, prev + 24) + get(w, prev + 16)
        put(w, 88, prev)
        put(w, 96, end)
    else:
        put(w, next + 40, prev)
    return 0

def finite_arguments(s:readbuf, o:mutbuf) -> u32:
    if length(s) < 24:
        return 4294967295
    ordinal = uint(s, 8, 8)
    count = uint(s, 16, 8)
    if count > 12 or length(s) != 24 + count:
        return 4294967295
    output_size = 8 + 8 * count
    if length(o) < output_size:
        return 4294967294
    i = 0
    bits = 0
    while i < count:
        kind = byte(s, 24 + i)
        if kind == 1:
            bits = bits + 1
        elif kind == 8 or kind == 136:
            bits = bits + 8
        else:
            return 4294967295
        i = i + 1
    if bits > 12:
        return 4294967295
    cases = 1 << bits
    if ordinal >= cases:
        return 4294967295
    put(o, 0, cases)
    # The last argument changes fastest. The signed range starts at -128.
    while i > 0:
        i = i - 1
        kind = byte(s, 24 + i)
        width = kind & 127
        mask = (1 << width) - 1
        digit = ordinal & mask
        if kind == 136:
            digit = digit - 128
        put(o, 8 + 8 * i, digit)
        ordinal = ordinal >> width
    return output_size

def same_observation(s:readbuf) -> u32:
    if length(s) < 24:
        return 4294967295
    left = uint(s, 8, 8)
    right = uint(s, 16, 8)
    available = length(s) - 24
    if left > available or right != available - left:
        return 4294967295
    if left != right:
        return 0
    i = 0
    while i < left:
        if byte(s, 24 + i) != byte(s, 24 + left + i):
            return 0
        i = i + 1
    return 1

def arena_slot(w:mutbuf, token:u64, width:u64) -> u64:
    index = (token >> 1) & 16777215
    if (token & 1) == 0 or index == 0 or index > get(w, 8):
        return 0
    slot = width * index
    if within(length(w), slot, width) == 0:
        return 0
    if get(w, slot) != token:
        return 0
    return slot

def loan_slot(w:mutbuf, token:u64) -> u64:
    return arena_slot(w, token, 24)

def loan_root(w:mutbuf, token:u64) -> u64:
    remaining = get(w, 8)
    while (token & 1) != 0:
        slot = loan_slot(w, token)
        if slot == 0 or remaining == 0:
            return 0
        token = get(w, slot + 8)
        remaining = remaining - 1
    return token

def arena_claim(w:mutbuf, width:u64) -> u64:
    free = get(w, 16)
    index = free
    if index == 0:
        index = get(w, 8) + 1
    if index == 0 or index > 16777215 or within(length(w), index * width, width) == 0:
        return 0
    slot = index * width
    token = arena_renew(w, slot, width)
    if token == 0:
        return 0
    if free == 0:
        put(w, 8, index)
    else:
        put(w, 16, get(w, slot + 8))
    return token

def arena_renew(w:mutbuf, slot:u64, width:u64) -> u64:
    next_generation = get(w, 0) + 1
    if next_generation == 0 or next_generation > 549755813887:
        return 0
    token = (next_generation << 25) | ((slot // width) << 1) | 1
    put(w, 0, next_generation)
    put(w, slot, token)
    return token

def arena_release(w:mutbuf, slot:u64, width:u64) -> u64:
    put(w, slot, 0)
    put(w, slot + 8, get(w, 16))
    put(w, 16, slot // width)
    return 0

def loan_allocate(w:mutbuf, parent:u64, permission:u64) -> u64:
    token = arena_claim(w, 24)
    if token == 0:
        return 0
    slot = loan_slot(w, token)
    put(w, slot + 8, parent)
    put(w, slot + 16, permission)
    return token

def loan_operation(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) != 40 or length(w) < 24 or length(o) < 32:
        return 4294967295
    operation = uint(s, 8, 8)
    first = uint(s, 16, 8)
    second = uint(s, 24, 8)
    permission = uint(s, 32, 8)
    if operation < 1 or operation > 4 or permission > 1:
        return 4294967295
    root = loan_root(w, first)
    result = first
    status = 0
    slot = loan_slot(w, first)
    if root == 0:
        status = 1
    elif permission == 1 and slot != 0 and get(w, slot + 16) != 1:
        status = 2
    elif operation == 2:
        result = loan_allocate(w, first, permission)
        if result == 0:
            status = 3
    elif operation == 3:
        if slot == 0:
            status = 1
        else:
            arena_release(w, slot, 24)
            put(w, slot + 16, 0)
    elif operation == 4:
        restored = restore_loan(w, first, second, permission, root, slot)
        if restored == 0:
            status = 4
        elif restored == 1:
            status = 2
        elif restored == 2:
            result = 0
            status = 3
        else:
            result = restored
    put(o, 0, @RESULT@)
    put(o, 8, status)
    put(o, 16, result)
    put(o, 24, root)
    return 32

def restore_loan(w:mutbuf, first:u64, second:u64, permission:u64, root:u64, slot:u64) -> u64:
    origin = loan_slot(w, second)
    if slot == 0 or origin == 0 or loan_root(w, second) != root:
        return 0
    if permission == 1 and (get(w, origin + 16) & 1) != 1:
        return 1
    if first == second:
        restored = loan_allocate(w, first, permission)
        if restored == 0:
            return 2
        return restored
    if get(w, slot + 8) != second:
        return 0
    return first

def chain_slot(w:mutbuf, token:u64, kind:u64) -> u64:
    slot = arena_slot(w, token, 40)
    if slot == 0 or get(w, slot + 8) != kind:
        return 0
    return slot

def chain_reply(o:mutbuf, w:mutbuf, at:u64, status:u64, first:u64, payload:u64, storage:u64, present:u64) -> u32:
    put(o, at + 0, @RESULT@)
    put(o, at + 8, status)
    put(o, at + 16, first)
    put(o, at + 24, payload)
    put(o, at + 32, storage)
    put(o, at + 40, present)
    put(o, at + 48, get(w, 24))
    return 56

def chain_operation(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) != 48 or length(w) < 40 or length(o) < 56:
        return 4294967295
    return apply_chain_operation(o, w, 0, uint(s, 8, 8), uint(s, 16, 8),
                                 uint(s, 24, 8), uint(s, 32, 8), uint(s, 40, 8))

def apply_chain_operation(o:mutbuf, w:mutbuf, at:u64, op:u64, subject:u64, item:u64, space:u64, admitted:u64) -> u32:
    if length(w) < 40 or within(length(o), at, 56) == 0:
        return 4294967295
    if op < 1 or op > 6 or get(w, 0) >= 549755813885:
        return 4294967295
    if op == 1:
        token = arena_claim(w, 40)
        if token == 0:
            return chain_reply(o, w, at, 3, 0, 0, 0, 0)
        slot = arena_slot(w, token, 40)
        put(w, slot + 8, 1)
        put(w, slot + 16, 0)
        put(w, 24, get(w, 24) + 1)
        return chain_reply(o, w, at, 0, token, 0, 0, 0)
    if op == 6:
        node = chain_slot(w, subject, 2)
        if node == 0:
            return chain_reply(o, w, at, 1, 0, 0, 0, 0)
        tail = get(w, node + 16)
        payload = get(w, node + 24)
        storage = get(w, node + 32)
        arena_release(w, node, 40)
        return chain_reply(o, w, at, 0, tail, payload, storage, 1)
    slot = chain_slot(w, subject, 1)
    if slot == 0:
        return chain_reply(o, w, at, 1, 0, 0, 0, 0)
    head = get(w, slot + 16)
    node = chain_slot(w, head, 2)
    if head != 0 and node == 0:
        return chain_reply(o, w, at, 1, 0, 0, 0, 0)
    if op == 2:
        if head == 0:
            return chain_reply(o, w, at, 0, head, 0, 0, 0)
        return chain_reply(o, w, at, 0, head, get(w, node + 24), 0, 1)
    if op == 3:
        if admitted > 1:
            return 4294967295
        if admitted == 1:
            if item == 0 or space == 0 or item == space:
                return chain_reply(o, w, at, 1, 0, 0, 0, 0)
            new_head = arena_claim(w, 40)
            if new_head == 0:
                return chain_reply(o, w, at, 3, 0, 0, 0, 0)
            new_node = arena_slot(w, new_head, 40)
            put(w, new_node + 8, 2)
            put(w, new_node + 16, head)
            put(w, new_node + 24, item)
            put(w, new_node + 32, space)
            put(w, slot + 16, new_head)
        return chain_reply(o, w, at, 0, arena_renew(w, slot, 40), 0, 0, admitted)
    if op == 4:
        token = arena_renew(w, slot, 40)
        if head == 0:
            return chain_reply(o, w, at, 0, token, 0, 0, 0)
        put(w, slot + 16, get(w, node + 16))
        payload = get(w, node + 24)
        storage = get(w, node + 32)
        arena_release(w, node, 40)
        return chain_reply(o, w, at, 0, token, payload, storage, 1)
    arena_release(w, slot, 40)
    put(w, 24, get(w, 24) - 1)
    return chain_reply(o, w, at, 0, head, 0, 0, 0)
'''

class ReferenceBuilder(LinkerBuilder):
    def expr(self, value):
        if isinstance(value, ast.UnaryOp) and isinstance(value.op, ast.Not):
            return self.op('bool.not', [self.expr(value.operand)], 'bool')
        if isinstance(value, ast.Call) and value.func.id in ('load_word_le', 'load_word_be',
                                                              'store_word_le', 'store_word_be'):
            access, _, order = value.func.id.split('_')
            buffer, offset, *word = (self.expr(arg) for arg in value.args)
            args = [buffer, self.cast(offset, 'usize'), *word]
            return self.op(f'buffer.{access}.u64.{order}', args, 'u64' if access == 'load' else None)
        if isinstance(value, ast.Call) and value.func.id == 'copy_range':
            dest, source, *extent = (self.expr(arg) for arg in value.args)
            return self.op('buffer.copy_range', [dest, source, *(self.cast(word, 'usize') for word in extent)])
        if isinstance(value, ast.Call) and value.func.id == 'borrow_read':
            return self.op('borrow.read', [self.expr(value.args[0])], 'readbuf')
        if isinstance(value, ast.Call) and value.func.id == 'loan_end':
            return self.op('loan.end', [self.expr(value.args[0])])
        return super().expr(value)


def resource_signatures():
    terms = {}
    for operation, number in RESOURCE_CODES.items():
        spec = opcode_spec(operation)
        kinds = sum(1 << RESOURCE_KINDS.index(kind) for kind in RESOURCE_SIGNATURES[operation])
        signature = (len(spec.results) << 16) | (len(spec.operands) << 8) | kinds
        terms.setdefault(signature, []).append(f'code == {number}')
    return '\n'.join('    if ' + ' or '.join(codes) + f':\n        return {value}'
                     for value, codes in terms.items())


def source_program(*, prefix='', word_memory=False):
    if type(word_memory) is not bool:
        raise ValueError('reference word memory must be an explicit boolean')
    constants = {'MAGIC': MAGIC, 'BYTE_MAGIC': BYTE_MAGIC, 'ALLOCATION_MAGIC': ALLOCATION_MAGIC,
                 'DOMAIN_MAGIC': DOMAIN_MAGIC, 'OBSERVATION_MAGIC': OBSERVATION_MAGIC,
                 'LOAN_MAGIC': LOAN_MAGIC,
                 'CHAIN_MAGIC': CHAIN_MAGIC, 'OWNER_MAGIC': OWNER_MAGIC,
                 'STORAGE_MAGIC': STORAGE_MAGIC, 'OWNER_RECORD_BYTES': OWNER_RECORD_BYTES,
                 'ARENA_BYTES_MAGIC': ARENA_BYTES_MAGIC,
                 'RESULT': RESULT, 'PROGRAM_MAGIC': PROGRAM_MAGIC,
                 'RESOURCE_PROGRAM_MAGIC': RESOURCE_PROGRAM_MAGIC,
                 'PROGRAM_RESULT': PROGRAM_RESULT, 'MAX_FRAME_WORDS': MAX_FRAME_WORDS,
                 'MAX_PACKET_BYTES': MAX_PACKET_BYTES, 'RESOURCE_KINDS': len(RESOURCE_KINDS),
                 'RETURN_LOANS_CODE': RETURN_LOANS_CODE, **OPCODES}
    source = (prefix + SOURCE).replace('@RESOURCE_SIGNATURES@', resource_signatures())
    for name, number in constants.items():
        source = source.replace(f'@{name}@', str(number))
    support = '\ndef within(' + STATIC_SOURCE.split('\ndef within(', 1)[1]
    if word_memory:
        from tools.hia_reference_word_memory import guarded_support
        support = guarded_support(support)
    return source + support


def document(*, prefix='', module='scalar_reference', word_memory=False):
    nodes = ast.parse(source_program(prefix=prefix, word_memory=word_memory)).body
    names = {node.name: f'f{index}' for index, node in enumerate(nodes)}
    signatures = {node.name: ([arg.annotation.id for arg in node.args.args], node.returns.id) for node in nodes}
    total = total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = ReferenceBuilder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({'name': names[node.name], 'params': [builder.param(value) for value in builder.params],
                          'returns': [builder.returns], 'effects': ['read', 'write', 'trap'],
                          'entry': 'b0', 'blocks': builder.blocks})
    return compact_authoring_cfg({'schema': 'hepta.hia.program.v9', 'module': module,
                                  'functions': functions})


if __name__ == '__main__':
    output = Path(__file__).resolve().parents[1] / 'examples/hia_bootstrap/scalar_reference.hepta'
    output.write_text(render_assembly(document()))
