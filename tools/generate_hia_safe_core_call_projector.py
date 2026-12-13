"""Author a separate HIA machine projector with a bounded actual call stack.

The prior decoder/projector source and wire are unchanged. Reuse the reviewed
instruction-to-word semantics, with independently owned closure, frame,
per-activation visitation, stack-vector authority and exact return control.
This component's input is a complete native-decoded frame; byte/Core binding
and whole-service certificate ownership remain separately required.
"""
from __future__ import annotations

import ast
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from hepta import hia_safe_core_call_projector_native as wire
from tools import generate_hia_safe_core_x64_decode as base

SOURCE_PATH = "examples/hia_bootstrap/safe_core_call_projector.hepta"
FIELDS = dict(base.FIELDS)
for field in ("MV_FLAG_RESULT", "MV_ABORT", "MV_BRANCH_SEEN", "MV_PREFIX", "MV_BRANCHES", "MV_INDEX"):
    FIELDS[field] += wire.ABOVE_STACK_BYTES
FIELDS.update(
    CALL_WORKSPACE=wire.WORKSPACE, CALL_REQUEST=wire.REQUEST, MV_REPLY=wire.REPLY,
    CALL_FUNCTIONS=wire.FUNCTIONS, CALL_FUNCTION_ROW=wire.FUNCTION_ROW,
    CALL_FRAME_ROW=wire.FRAME_ROW, CALL_DEPTH=wire.CALL_DEPTH,
    CALL_MAX_STEPS=wire.MAX_STEPS, CALL_STATE=wire.STATE, CALL_METADATA=wire.METADATA,
    CALL_ACTUAL_CALLS=wire.ACTUAL_CALLS, CALL_INDEGREES=wire.INDEGREES,
    CALL_QUEUE=wire.QUEUE, CALL_FRAMES=wire.FRAMES, CALL_VISITS=wire.VISITS,
    CALL_MASKS=wire.MASKS, CALL_BITMAP=wire.MAX_INSTRUCTIONS // 8,
    MV_BRANCH_DEPTH=wire.BRANCH_DEPTH,
)

SOURCE = r'''
def project_calls(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(w) != CALL_WORKSPACE or length(o) != MV_HEADER + MV_COUNT * 40:
        return 0
    if length(s) < 64 or schedule_request(s, 0) != CALL_REQUEST:
        return 0
    count = schedule_request(s, 24)
    words = schedule_request(s, 16)
    if count == 0 or count > MAX_CODE or words > 6:
        return 0
    meta = 32 + count * 48
    if meta > length(s) - 32:
        return 0
    functions = schedule_request(s, meta)
    public_core = schedule_request(s, meta + 8)
    root = schedule_request(s, meta + 16)
    if functions < 3 or functions > CALL_FUNCTIONS or public_core >= functions - 1 or root >= functions:
        return 0
    if schedule_request(s, meta + 24) != 0 or length(s) != meta + 32 + functions * CALL_FUNCTION_ROW:
        return 0
    put(w, CALL_STATE, functions)
    put(w, CALL_STATE + 8, root)
    put(w, CALL_STATE + 16, public_core)
    put(w, CALL_STATE + 24, count)
    i = 0
    while i < functions * CALL_FUNCTION_ROW:
        store(w, CALL_METADATA + i, byte(s, meta + 32 + i))
        i = i + 1
    fill_range(w, MV_INDEX, MAX_TEXT * 8, 0)
    fill_range(w, CALL_ACTUAL_CALLS, CALL_FUNCTIONS * 64, 0)
    fill_range(w, CALL_INDEGREES, MAX_CODE * 8, 0)
    if call_instructions(s, w, count) == 0 or call_functions(w, functions, root, words) == 0:
        return 0
    if schedule_request(s, 8) != get(w, CALL_METADATA + root * CALL_FUNCTION_ROW):
        return 0
    if call_graph(s, w, count, functions) == 0:
        return 0
    put(w, MV_NODES, 0)
    i = 0
    while i < words:
        if mv_node(o, w, 1, 0, 0, 0) == 0:
            return 0
        i = i + 1
    i = 0
    while i < words:
        value = i + 1
        if root != functions - 1:
            width = get(w, CALL_METADATA + root * CALL_FUNCTION_ROW + 32 + i * 8)
            if width != 64:
                mask = mv_node(o, w, 2, 0, 0, (1 << width) - 1)
                if mask == 0:
                    return 0
                value = mv_node(o, w, 3, value - 1, mask - 1, 0)
                if value == 0:
                    return 0
        put(w, CALL_STATE + 144 + i * 8, value)
        i = i + 1
    put(w, MV_PREFIX, 0)
    return mv_tree(s, o, w, words, count)

def call_instructions(s:readbuf, w:mutbuf, count:u64) -> u64:
    i = 0
    pc = 0
    while i < count:
        row = 32 + i * 48
        size = schedule_request(s, row + 16)
        op = schedule_request(s, row + 8)
        if schedule_request(s, row) != pc or size == 0 or size > MAX_TEXT - pc:
            return 0
        if op == 0 or op > OP_IDIV:
            return 0
        put(w, MV_INDEX + pc * 8, i + 1)
        pc = pc + size
        i = i + 1
    put(w, CALL_STATE + 32, pc)
    return 1

def call_width(width:u64) -> bool:
    return width == 1 or width == 8 or width == 16 or width == 32 or width == 64

def call_functions(w:mutbuf, functions:u64, root:u64, words:u64) -> u64:
    i = 0
    while i < functions:
        row = CALL_METADATA + i * CALL_FUNCTION_ROW
        start = get(w, row)
        size = get(w, row + 8)
        arity = get(w, row + 16)
        if size == 0 or size > get(w, CALL_STATE + 32) or start > get(w, CALL_STATE + 32) - size:
            return 0
        if get(w, MV_INDEX + start * 8) == 0 or arity > 6 or call_width(get(w, row + 24)) == False:
            return 0
        j = 0
        while j < 6:
            width = get(w, row + 32 + j * 8)
            if j < arity:
                if call_width(width) == False:
                    return 0
            elif width != 0:
                return 0
            j = j + 1
        i = i + 1
    cursor = 0
    i = 0
    while i < functions:
        found = CALL_FUNCTIONS
        j = 0
        while j < functions:
            row = CALL_METADATA + j * CALL_FUNCTION_ROW
            if get(w, row) == cursor:
                if found != CALL_FUNCTIONS:
                    return 0
                found = j
            j = j + 1
        if found == CALL_FUNCTIONS:
            return 0
        cursor = cursor + get(w, CALL_METADATA + found * CALL_FUNCTION_ROW + 8)
        i = i + 1
    if cursor != get(w, CALL_STATE + 32) or words != get(w, CALL_METADATA + root * CALL_FUNCTION_ROW + 16):
        return 0
    public = CALL_METADATA + (functions - 1) * CALL_FUNCTION_ROW
    source = CALL_METADATA + get(w, CALL_STATE + 16) * CALL_FUNCTION_ROW
    j = 16
    while j < 80:
        if get(w, public + j) != get(w, source + j):
            return 0
        j = j + 8
    return 1

def call_owner(w:mutbuf, pc:u64) -> u64:
    i = 0
    while i < get(w, CALL_STATE):
        row = CALL_METADATA + i * CALL_FUNCTION_ROW
        if pc >= get(w, row) and pc - get(w, row) < get(w, row + 8):
            return i
        i = i + 1
    return CALL_FUNCTIONS

def call_edge(w:mutbuf, owner:u64, target:u64, removing:bool) -> u64:
    if target >= get(w, CALL_STATE + 32) or call_owner(w, target) != owner:
        return 0
    slot = get(w, MV_INDEX + target * 8)
    if slot == 0:
        return 0
    at = CALL_INDEGREES + (slot - 1) * 8
    degree = get(w, at)
    if removing:
        if degree == 0:
            return 0
        put(w, at, degree - 1)
        if degree == 1:
            last = get(w, CALL_STATE + 56)
            if last >= get(w, CALL_STATE + 24):
                return 0
            put(w, CALL_QUEUE + last * 8, slot - 1)
            put(w, CALL_STATE + 56, last + 1)
    else:
        put(w, at, degree + 1)
    return 1

def call_edges(s:readbuf, w:mutbuf, index:u64, removing:bool) -> u64:
    row = 32 + index * 48
    pc = schedule_request(s, row)
    owner = call_owner(w, pc)
    op = schedule_request(s, row + 8)
    next_pc = pc + schedule_request(s, row + 16)
    a = schedule_request(s, row + 24)
    if owner == CALL_FUNCTIONS or next_pc > get(w, CALL_METADATA + owner * CALL_FUNCTION_ROW) + get(w, CALL_METADATA + owner * CALL_FUNCTION_ROW + 8):
        return 0
    if op == OP_RET or op == OP_UD2 or op == OP_CALL and a == 18446744073709551615:
        return 1
    if op == OP_JMP:
        return call_edge(w, owner, a, removing)
    if call_edge(w, owner, next_pc, removing) == 0:
        return 0
    if op == OP_JCC:
        target = schedule_request(s, row + 32)
        if target != next_pc and call_edge(w, owner, target, removing) == 0:
            return 0
    return 1

def call_graph(s:readbuf, w:mutbuf, count:u64, functions:u64) -> u64:
    i = 0
    while i < count:
        if call_edges(s, w, i, False) == 0:
            return 0
        row = 32 + i * 48
        if schedule_request(s, row + 8) == OP_CALL:
            target = schedule_request(s, row + 24)
            if target != 18446744073709551615:
                callee = call_owner(w, target)
                owner = call_owner(w, schedule_request(s, row))
                if callee >= functions - 1 or target != get(w, CALL_METADATA + callee * CALL_FUNCTION_ROW):
                    return 0
                at = CALL_ACTUAL_CALLS + owner * 64 + callee * 8
                put(w, at, get(w, at) + 1)
        i = i + 1
    put(w, CALL_STATE + 48, 0)
    put(w, CALL_STATE + 56, 0)
    i = 0
    while i < count:
        if get(w, CALL_INDEGREES + i * 8) == 0:
            last = get(w, CALL_STATE + 56)
            put(w, CALL_QUEUE + last * 8, i)
            put(w, CALL_STATE + 56, last + 1)
        i = i + 1
    while get(w, CALL_STATE + 48) < get(w, CALL_STATE + 56):
        first = get(w, CALL_STATE + 48)
        put(w, CALL_STATE + 48, first + 1)
        if call_edges(s, w, get(w, CALL_QUEUE + first * 8), True) == 0:
            return 0
    if get(w, CALL_STATE + 56) != count:
        return 0
    sites = 0
    i = 0
    while i < functions:
        mask = 0
        j = 0
        while j < 8:
            expected = get(w, CALL_METADATA + i * CALL_FUNCTION_ROW + 80 + j * 8)
            actual = get(w, CALL_ACTUAL_CALLS + i * 64 + j * 8)
            if expected != actual or expected > 32 or j >= functions - 1 and expected != 0:
                return 0
            if i == functions - 1:
                if expected != choose(j == get(w, CALL_STATE + 16), 1, 0):
                    return 0
            else:
                sites = sites + expected
            if expected != 0:
                mask = mask | (1 << j)
            j = j + 1
        put(w, CALL_STATE + 64 + i * 8, mask)
        i = i + 1
    if sites == 0 or sites > 32:
        return 0
    k = 0
    while k < functions:
        i = 0
        while i < functions:
            at = CALL_STATE + 64 + i * 8
            if (get(w, at) & (1 << k)) != 0:
                put(w, at, get(w, at) | get(w, CALL_STATE + 64 + k * 8))
            i = i + 1
        k = k + 1
    i = 0
    while i < functions:
        if (get(w, CALL_STATE + 64 + i * 8) & (1 << i)) != 0:
            return 0
        i = i + 1
    return choose(get(w, CALL_STATE + 64 + (functions - 1) * 8) == (1 << (functions - 1)) - 1, 1, 0)

def call_frame(w:mutbuf) -> u64:
    return CALL_FRAMES + get(w, CALL_STATE + 40) * CALL_FRAME_ROW

def call_save_frame(w:mutbuf, depth:u64, function:u64, sp:u64, inputs:u64, output:u64, return_pc:u64) -> u64:
    row = CALL_FRAMES + depth * CALL_FRAME_ROW
    put(w, row, function)
    put(w, row + 8, sp)
    put(w, row + 16, inputs)
    put(w, row + 24, get(w, CALL_METADATA + function * CALL_FUNCTION_ROW + 16) * 8)
    put(w, row + 32, output)
    put(w, row + 40, return_pc)
    register = 0
    while register < 16:
        put(w, row + 64 + register * 8, get(w, register * 8))
        register = register + 1
    fill_range(w, CALL_VISITS + depth * CALL_BITMAP, CALL_BITMAP, 0)
    return 1

def mv_stack_position(address:u64) -> bool:
    return address >= MV_STACK_BASE and address <= MV_STACK_TOP + 128 and (address & 7) == 0

def mv_stack_slot(address:u64) -> u64:
    return MV_STACK + address - MV_STACK_BASE

def call_stack_pointer(address:u64) -> bool:
    return mv_stack_position(address) and address <= MV_STACK_TOP

def call_access(w:mutbuf, sp:u64, address:u64, writing:bool) -> bool:
    if mv_stack_position(address) == False:
        return False
    row = call_frame(w)
    limit = get(w, row + 8) + choose(writing, 0, 8)
    if address >= sp and address < limit:
        return True
    if get(w, row + 32) != 0 and address == get(w, row + 32):
        return True
    if writing == False and get(w, row + 16) != 0 and address >= get(w, row + 16):
        return address - get(w, row + 16) < get(w, row + 24)
    return False

def mv_prime_path(s:readbuf, w:mutbuf, words:u64, count:u64) -> u64:
    register = 0
    while register < 16:
        put(w, register * 8, MV_SAVED + register)
        register = register + 1
    fill_range(w, MV_STACK, MV_STACK_TOP - MV_STACK_BASE + 136, 0)
    put(w, 32, MV_STACK_TOP)
    put(w, MV_STACK + MV_STACK_TOP - MV_STACK_BASE, MV_CALLER)
    put(w, MV_LOW, MV_STACK_TOP)
    put(w, MV_PC, schedule_request(s, 8))
    put(w, MV_STEPS, 0)
    put(w, MV_DIV_GUARDS, 0)
    put(w, MV_FLAGS, 0)
    put(w, MV_BRANCH_SEEN, 0)
    put(w, CALL_STATE + 40, 0)
    root = get(w, CALL_STATE + 8)
    inputs = 0
    output = 0
    if root == get(w, CALL_STATE) - 1:
        i = 0
        while i < words:
            register = (caller_abi_rule(2) >> (4 * i)) & 15
            put(w, register * 8, get(w, CALL_STATE + 144 + i * 8))
            i = i + 1
    else:
        inputs = MV_STACK_TOP + 32
        output = MV_STACK_TOP + 96
        put(w, 56, inputs)
        put(w, 48, output)
        i = 0
        while i < words:
            put(w, mv_stack_slot(inputs + i * 8), get(w, CALL_STATE + 144 + i * 8))
            i = i + 1
    return call_save_frame(w, 0, root, MV_STACK_TOP, inputs, output, 18446744073709551615)

def call_mask(o:mutbuf, w:mutbuf, value:u64) -> u64:
    i = 0
    while i < value:
        row = MV_HEADER + i * 40
        width = get(o, row + 8)
        if call_width(width) == False:
            return 18446744073709551615
        mask = choose(width == 64, 18446744073709551615, (1 << (width & 63)) - 1)
        op = get(o, row)
        a = get(o, row + 16)
        b = get(o, row + 24)
        c = get(o, row + 32)
        if op == 2:
            mask = mask & c
        elif op == 3 or op == 4 or op == 5:
            if a >= i or b >= i:
                return 18446744073709551615
            left = get(w, CALL_MASKS + a * 8)
            right = get(w, CALL_MASKS + b * 8)
            mask = mask & choose(op == 3, left & right, left | right)
        elif op == 11:
            if a >= i or b >= i or c >= i:
                return 18446744073709551615
            mask = mask & (get(w, CALL_MASKS + b * 8) | get(w, CALL_MASKS + c * 8))
        elif op == 36 or op == 37:
            if a >= i or b >= i:
                return 18446744073709551615
            amount = MV_HEADER + b * 40
            if get(o, amount) == 2 and get(o, amount + 32) < 64:
                shift = get(o, amount + 32)
                left = get(w, CALL_MASKS + a * 8)
                if op == 36:
                    mask = mask & ((left & (18446744073709551615 >> shift)) << shift)
                else:
                    mask = mask & (left >> shift)
        elif op == 30:
            mask = 1
        put(w, CALL_MASKS + i * 8, mask)
        i = i + 1
    return get(w, CALL_MASKS + (value - 1) * 8)

def call_canonical(o:mutbuf, w:mutbuf, value:u64, width:u64) -> bool:
    if value == 0 or value > get(w, MV_NODES):
        return False
    if width == 64:
        return True
    mask = call_mask(o, w, value)
    return (mask & (18446744073709551615 << width)) == 0

def call_enter(o:mutbuf, w:mutbuf, target:u64, sp:u64) -> u64:
    function = call_owner(w, target)
    if function >= get(w, CALL_STATE) - 1 or target != get(w, CALL_METADATA + function * CALL_FUNCTION_ROW):
        return 0
    depth = get(w, CALL_STATE + 40)
    if depth + 1 >= CALL_DEPTH:
        return 0
    inputs = get(w, 56)
    output = get(w, 48)
    meta = CALL_METADATA + function * CALL_FUNCTION_ROW
    words = get(w, meta + 16)
    if mv_stack_position(inputs) == False or call_access(w, sp, output, True) == False:
        return 0
    if words != 0 and inputs < output + 8 and output < inputs + words * 8:
        return 0
    i = 0
    while i <= depth:
        frame = CALL_FRAMES + i * CALL_FRAME_ROW
        slot = get(w, frame + 8)
        if get(w, frame) == function or output == slot or words != 0 and inputs <= slot and slot < inputs + words * 8:
            return 0
        i = i + 1
    i = 0
    while i < words:
        address = inputs + i * 8
        if call_access(w, sp, address, False) == False:
            return 0
        if call_canonical(o, w, get(w, mv_stack_slot(address)), get(w, meta + 32 + i * 8)) == False:
            return 0
        i = i + 1
    next_pc = get(w, MV_PC)
    call_save_frame(w, depth + 1, function, sp - 8, inputs, output, next_pc)
    put(w, mv_stack_slot(sp - 8), MV_LOCAL_RETURN + next_pc)
    put(w, 32, sp - 8)
    put(w, CALL_STATE + 40, depth + 1)
    put(w, MV_PC, target)
    return 1

def call_return(o:mutbuf, w:mutbuf, sp:u64) -> u64:
    row = call_frame(w)
    if sp != get(w, row + 8) or call_access(w, sp, sp, False) == False:
        return 0
    depth = get(w, CALL_STATE + 40)
    return_pc = get(w, row + 40)
    expected = choose(depth == 0, MV_CALLER, MV_LOCAL_RETURN + return_pc)
    if get(w, mv_stack_slot(sp)) != expected:
        return 0
    register = 0
    while register < 16:
        if ((caller_abi_rule(1) >> register) & 1) != 0 and get(w, register * 8) != get(w, row + 64 + register * 8):
            return 0
        register = register + 1
    if get(w, row + 32) != 0:
        value = get(w, mv_stack_slot(get(w, row + 32)))
        width = get(w, CALL_METADATA + get(w, row) * CALL_FUNCTION_ROW + 24)
        if call_canonical(o, w, value, width) == False:
            return 0
        if depth == 0:
            put(w, 0, value)
    put(w, 32, sp + 8)
    if depth == 0:
        return 2
    put(w, CALL_STATE + 40, depth - 1)
    put(w, MV_PC, return_pc)
    return 1

def mv_control(o:mutbuf, w:mutbuf, op:u64, argument:u64, sp:u64) -> u64:
    if op == OP_PUSH or op == OP_CALL:
        if sp == MV_STACK_BASE or call_access(w, sp - 8, sp - 8, True) == False:
            return 0
        if sp - 8 < get(w, MV_LOW):
            put(w, MV_LOW, sp - 8)
        if op == OP_CALL:
            if (sp & 15) != 8:
                return 0
            if argument == 18446744073709551615:
                return 3
            return call_enter(o, w, argument, sp)
        if argument >= 16:
            return 0
        put(w, 32, sp - 8)
        put(w, mv_stack_slot(sp - 8), get(w, argument * 8))
        return 1
    if op == OP_RET:
        return call_return(o, w, sp)
    register = argument
    if op == OP_LEAVE:
        register = 5
        sp = get(w, 40)
    if register >= 16 or register == 4 or call_stack_pointer(sp) == False or call_access(w, sp, sp, False) == False:
        return 0
    put(w, register * 8, get(w, mv_stack_slot(sp)))
    put(w, 32, sp + 8)
    return 1

def mv_memory(w:mutbuf, op:u64, a:u64, b:u64, c:u64, sp:u64) -> u64:
    if op == OP_STORE:
        base = a
        displacement = b
        register = c
    else:
        base = b
        displacement = c
        register = a
    if base >= 16 or register >= 16:
        return 0
    origin = get(w, base * 8)
    address = origin + displacement
    if mv_stack_position(origin) == False or call_access(w, sp, address, op == OP_STORE) == False:
        return 0
    if op == OP_STORE:
        put(w, mv_stack_slot(address), get(w, register * 8))
    elif op == OP_LOAD:
        put(w, register * 8, get(w, mv_stack_slot(address)))
    else:
        put(w, register * 8, address)
    return 1

def mv_run_path(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    while get(w, MV_STEPS) < CALL_MAX_STEPS:
        pc = get(w, MV_PC)
        sp = get(w, 32)
        if pc >= get(w, CALL_STATE + 32) or call_stack_pointer(sp) == False:
            return 0
        slot = get(w, MV_INDEX + pc * 8)
        if slot == 0 or call_owner(w, pc) != get(w, call_frame(w)):
            return 0
        index = slot - 1
        visit = CALL_VISITS + get(w, CALL_STATE + 40) * CALL_BITMAP + (index >> 3)
        bit = 1 << (index & 7)
        if (byte(w, visit) & bit) != 0:
            return 0
        store(w, visit, byte(w, visit) | bit)
        row = 32 + index * 48
        if sp < get(w, MV_LOW):
            put(w, MV_LOW, sp)
        put(w, MV_PC, pc + schedule_request(s, row + 16))
        put(w, MV_STEPS, get(w, MV_STEPS) + 1)
        action = mv_step(s, o, w, row, sp)
        if action == 0:
            return 0
        if action == 2:
            value = get(w, 0)
            if value == 0 or value > get(w, MV_NODES):
                return 0
            stopped = mv_word(o, w, 2, 1, 0, 0, 0)
            if stopped == 0:
                return 0
            put(w, MV_ABORT, stopped)
            return value
        if action == 3:
            stopped = mv_word(o, w, 2, 1, 0, 0, 1)
            if stopped == 0:
                return 0
            put(w, MV_ABORT, stopped)
            return mv_node(o, w, 2, 0, 0, 0)
    return 0

def mv_next_terminal(s:readbuf, o:mutbuf, w:mutbuf, words:u64, count:u64) -> u64:
    # Own the complete call-path entry sequence. The current single-frame
    # decoder inlines its separate prevalidation path and no longer exports
    # this helper; neither its path ownership nor this call ABI is substituted.
    if mv_prime_path(s, w, words, count) == 0:
        return 0
    value = mv_run_path(s, o, w)
    if get(w, MV_BRANCH_SEEN) < get(w, MV_PREFIX):
        return 0
    return value

def mv_tree(s:readbuf, o:mutbuf, w:mutbuf, words:u64, count:u64) -> u64:
    steps = 0
    depth = 0
    paths = 0
    while paths < (1 << MV_BRANCH_DEPTH):
        value = mv_next_terminal(s, o, w, words, count)
        if value == 0:
            return 0
        steps = steps + get(w, MV_STEPS)
        if steps > CALL_MAX_STEPS:
            return 0
        path_depth = MV_STACK_TOP - get(w, MV_LOW)
        depth = choose(path_depth > depth, path_depth, depth)
        paths = paths + 1
        value = mv_fold_path(o, w, value)
        if value == 0:
            return 0
        if get(w, MV_PREFIX) == 0:
            return mv_finish_tree(o, w, value, steps, depth, paths)
    return 0
'''

def document():
    original = {node.name: node for node in ast.parse(base.SOURCE).body}
    additions = {node.name: node for node in ast.parse(SOURCE).body}
    original.update(additions)
    # Only the call-control operation needs the circuit output for canonical
    # argument/result facts. All other instruction rules retain their body.
    step = original["mv_step"]
    calls = [node for node in ast.walk(step)
             if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
             and node.func.id == "mv_control"]
    if len(calls) != 1 or len(calls[0].args) != 4:
        raise ValueError("reviewed machine control seam changed")
    calls[0].args.insert(0, ast.Name("o", ast.Load()))
    retained = {"project_calls"}
    while True:
        called = {call.func.id for name, node in original.items() if name in retained
                  for call in ast.walk(node) if isinstance(call, ast.Call)
                  and isinstance(call.func, ast.Name)}
        if called <= retained:
            break
        retained.update(called)
    nodes = [original["project_calls"], *(node for name, node in original.items()
             if name in retained and name != "project_calls")]

    class Constants(ast.NodeTransformer):
        def visit_Name(self, node):
            if node.id in FIELDS:
                return ast.copy_location(ast.Constant(FIELDS[node.id]), node)
            return node

    nodes = ast.fix_missing_locations(Constants().visit(ast.Module(body=nodes, type_ignores=[]))).body
    names = {node.name: "f" + str(index) for index, node in enumerate(nodes)}
    signatures = {node.name: ([arg.annotation.id for arg in node.args.args], node.returns.id) for node in nodes}
    total = base.total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = base.Builder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({"name": names[node.name], "params": [builder.param(value) for value in builder.params],
                          "returns": [builder.returns], "effects": ["read", "write", "trap"],
                          "entry": "b0", "blocks": builder.blocks})
    return base.compact_authoring_cfg({"schema": "hepta.hia.program.v8",
                                      "module": "safe_core_call_projector", "functions": functions})


if __name__ == "__main__":
    (Path(__file__).resolve().parents[1] / SOURCE_PATH).write_text(render_assembly(document()))
