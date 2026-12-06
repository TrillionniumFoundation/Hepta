"""Author the batched HIA reference executor for a sealed finite domain."""

from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_scalar_reference import document
from tools.generate_hia_worker_finite_reference import CALL_PROFILE

SOURCE = Path('examples/hia_bootstrap/worker_finite_batch.hepta')
REQUEST = int.from_bytes(b'HIAVFB01', 'little')
CALL_REQUEST = int.from_bytes(b'HIAVFB02', 'little')
RESPONSE = int.from_bytes(b'HIAVFR01', 'little')

POLICY = r'''
# The program body uses the ordinary independent scalar-reference layout.
# The verifier-selected kind bytes follow the unused one-shot argument array.
# The original v1 profile permits exactly one frame. The explicit v2 profile
# independently checks the projected pure call graph inside the same mapping.
# Neither profile has resource, solver, launcher or allocation authority.
def finite_batch(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 84 or uint(s, 8, 8) != 10000:
        return 4294967293
    calls = uint(s, 0, 8) == CALL_REQUEST_TAG
    if calls:
        if uint(s, 16, 8) != 256:
            return 4294967293
    elif uint(s, 0, 8) != REQUEST_TAG or uint(s, 16, 8) != 1:
        return 4294967293
    arguments = uint(s, 40, 8)
    count = uint(s, 48, 8)
    results = uint(s, 56, 8)
    kinds = length(s) - 12
    if count > 12 or results > 1 or arguments < 72 or arguments > kinds or count * 8 > kinds - arguments:
        return 4294967293
    trailer = arguments + count * 8
    if calls == False and trailer != kinds:
        return 4294967293
    registers = uint(s, 24, 8)
    bounce = uint(s, 32, 8)
    if registers < count or registers > 8192 or bounce < results or bounce > 8192:
        return 4294967293
    if registers == 0 or bounce == 0 or length(w) < 72 + 8 * (registers + bounce):
        return 4294967293
    if calls and checked_call_profile(s, w, trailer, kinds, arguments, registers, bounce) == False:
        return 4294967293
    variants = domain_count(s, kinds, count)
    if variants == 0 or length(o) < 40 + variants * 40:
        return 4294967293
    case_index = 0
    while case_index < variants:
        clear_frame(w, registers + bounce)
        put(w, 8, 0)
        set_arguments(s, w, kinds, count, case_index)
        size = reference_program_with_args(s, o, w, 1)
        if append_terminal(o, 40 + case_index * 40, size, results) == False:
            return 4294967293
        case_index = case_index + 1
    put(o, 0, RESPONSE_TAG)
    put(o, 8, 0)
    put(o, 16, variants)
    put(o, 24, count)
    put(o, 32, results)
    return 40 + variants * 40

# A trailer cannot declare authority: rederive its depth from every immutable
# code row, including unreachable branches. Code intervals are contiguous;
# edges stay inside their owning function and calls use the exact entry table.
def checked_call_profile(s:readbuf, w:mutbuf, trailer:u64, end:u64, arguments:u64, registers:u64, bounce:u64) -> bool:
    if end - trailer < 64 or uint(s, trailer, 8) != CALL_PROFILE_TAG:
        return False
    count = uint(s, trailer + 8, 8)
    depth = uint(s, trailer + 16, 8)
    code_end = uint(s, trailer + 24, 8)
    if count < 2 or count > 1024 or depth < 2 or depth > 256 or end - trailer != 32 + 16 * count:
        return False
    # All multiplicands have already been bounded. Use the existing fixed
    # workspace, leaving a disjoint 8-byte depth row for each function.
    frames = 64 + 256 * (registers + bounce + 1) * 8
    if frames > length(w) or count * 8 > length(w) - frames:
        return False
    table = length(w) - count * 8
    start = 64 + count * 8
    if code_end < start or code_end > arguments:
        return False
    index = 0
    while index < count:
        row = trailer + 32 + 16 * index
        stop = uint(s, row + 8, 8)
        entry = uint(s, 64 + 8 * index, 8)
        if uint(s, row, 8) != start or stop <= start or stop > code_end or (stop - start) & 63 != 0:
            return False
        if entry < start or entry >= stop or (entry - start) & 63 != 0:
            return False
        if call_code(s, start, stop, count, code_end, arguments) == False:
            return False
        put(w, table + 8 * index, 0)
        start = stop
        index = index + 1
    if start != code_end:
        return False
    done = 0
    while done < count:
        prior = done
        index = 0
        while index < count:
            if get(w, table + 8 * index) == 0:
                row = trailer + 32 + 16 * index
                needed = ready_call_frames(s, w, table, uint(s, row, 8), uint(s, row + 8, 8))
                if needed > 256:
                    return False
                if needed != 0:
                    put(w, table + 8 * index, needed)
                    done = done + 1
            index = index + 1
        if done == prior:
            return False
    return get(w, table) == depth

def call_code(s:readbuf, start:u64, end:u64, count:u64, code_end:u64, arguments:u64) -> bool:
    pc = start
    while pc < end:
        op = uint(s, pc, 8)
        if op == 33:
            if uint(s, pc + 8, 8) >= count or uint(s, pc + 48, 8) != 0 or uint(s, pc + 56, 8) != 0:
                return False
        elif op == 36:
            if local_edge(s, uint(s, pc + 8, 8), start, end, code_end, arguments) == False:
                return False
        elif op == 37:
            if local_edge(s, uint(s, pc + 16, 8), start, end, code_end, arguments) == False:
                return False
            if local_edge(s, uint(s, pc + 24, 8), start, end, code_end, arguments) == False:
                return False
        elif (op < 1 or op > 27) and op != 32 and op != 34 and op != 35:
            return False
        if op != 34 and op != 35 and op != 36 and op != 37 and pc + 64 == end:
            return False
        pc = pc + 64
    return True

def local_edge(s:readbuf, edge:u64, start:u64, end:u64, code_end:u64, arguments:u64) -> bool:
    if edge < code_end or edge > arguments or arguments - edge < 24:
        return False
    target = uint(s, edge, 8)
    return target >= start and target < end and (target - start) & 63 == 0

def ready_call_frames(s:readbuf, w:mutbuf, table:u64, start:u64, end:u64) -> u64:
    depth = 1
    pc = start
    while pc < end:
        if uint(s, pc, 8) == 33:
            called = get(w, table + 8 * uint(s, pc + 8, 8))
            if called == 0:
                return 0
            if called + 1 > depth:
                depth = called + 1
        pc = pc + 64
    return depth

def domain_count(s:readbuf, kinds:u64, count:u64) -> u64:
    bits = 0
    at = 0
    while at < 12:
        kind = byte(s, kinds + at)
        if at < count:
            if kind != 1 and kind != 8 and kind != 136:
                return 0
            bits = bits + (kind & 127)
            if bits > 12:
                return 0
        elif kind != 0:
            return 0
        at = at + 1
    return 1 << bits

def clear_frame(w:mutbuf, words:u64) -> u64:
    at = 0
    while at < words:
        put(w, 64 + at * 8, 0)
        at = at + 1
    return 0

def set_arguments(s:readbuf, w:mutbuf, kinds:u64, count:u64, ordinal:u64) -> u64:
    # The last parameter changes fastest. Signed byte enumeration starts
    # from -128, exactly as in the existing independent reference ABI.
    while count > 0:
        count = count - 1
        kind = byte(s, kinds + count)
        width = kind & 127
        digit = ordinal & ((1 << width) - 1)
        if kind == 136:
            digit = digit - 128
        put(w, 64 + count * 8, digit)
        ordinal = ordinal >> width
    return 0

def append_terminal(o:mutbuf, at:u64, size:u64, results:u64) -> bool:
    if size != 32 and size != 40:
        return False
    status = get(o, 8)
    if status == 5 or status == 6 or status > 11:
        return False
    if (status == 0 and size != 32 + 8 * results) or (status != 0 and size != 32):
        return False
    put(o, at, get(o, 0))
    put(o, at + 8, status)
    put(o, at + 16, get(o, 16))
    put(o, at + 24, get(o, 24))
    if size == 40:
        put(o, at + 32, get(o, 32))
    else:
        put(o, at + 32, 0)
    return True
'''


if __name__ == '__main__':
    policy = POLICY.replace('CALL_REQUEST_TAG', str(CALL_REQUEST)).replace('CALL_PROFILE_TAG', str(CALL_PROFILE))
    policy = policy.replace('REQUEST_TAG', str(REQUEST)).replace('RESPONSE_TAG', str(RESPONSE))
    SOURCE.write_text(render_assembly(document(prefix=policy, module=SOURCE.stem)), encoding='utf-8')
