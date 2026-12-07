"""Two explicit A64 instruction selectors for a separate compact profile.

Semantic admission, emitted-call conventions and resource limits are retained.
The source below is lowered to HIA; it executes inside the native compiler.
"""

SOURCE = r'''
def a64_constant(o:mutbuf, w:mutbuf, reg:u64, value:u64) -> u64:
    zeros = 0
    ones = 0
    remaining = value
    half = 0
    while half < 4:
        part = remaining & 65535
        if part == 0:
            zeros = zeros + 1
        if part == 65535:
            ones = ones + 1
        remaining = remaining >> 16
        half = half + 1
    use_ones = ones > zeros
    inverted = choose(use_ones, 65535, 0)
    opcode = choose(use_ones, 2457862144, 3531603968)
    default = inverted
    pending = 1
    half = 0
    remaining = value
    while half < 4:
        part = remaining & 65535
        if part != default:
            emit4(o, w, opcode | (half << 21) | ((part ^ inverted) << 5) | reg)
            opcode = 4068474880
            inverted = 0
            pending = 0
        remaining = remaining >> 16
        half = half + 1
    if pending == 1:
        emit4(o, w, opcode | reg)
    return 0

def mem(o:mutbuf, w:mutbuf, opcode:u64, reg:u64, base:u64, disp:u64) -> u64:
    rd = a64_register(reg)
    rn = a64_register(base)
    if opcode != 139 and opcode != 137 and opcode != 141:
        return fail(w, 69)
    negative = disp >> 63
    amount = choose(negative != 0, 0 - disp, disp)
    if opcode == 141 and amount <= 4095:
        word = choose(negative != 0, 3506438144, 2432696320)
        emit4(o, w, word | (amount << 10) | (rn << 5) | rd)
        return 0
    if opcode != 141:
        if disp <= 32760 and (disp & 7) == 0:
            word = 4177526784
            if opcode == 139:
                word = 4181721088
            emit4(o, w, word | ((disp >> 3) << 10) | (rn << 5) | rd)
            return 0
        if disp <= 255 or (negative != 0 and amount <= 256):
            word = 4160749568
            if opcode == 139:
                word = 4164943872
            emit4(o, w, word | ((disp & 511) << 12) | (rn << 5) | rd)
            return 0
    if disp != 0:
        a64_constant(o, w, 16, amount)
        word = choose(negative != 0, 3407896576, 2334154752)
        emit4(o, w, word | (16 << 16) | (rn << 5) | 16)
        rn = 16
    if opcode == 139:
        emit4(o, w, 4181721088 | (rn << 5) | rd)
    else:
        if opcode == 137:
            emit4(o, w, 4177526784 | (rn << 5) | rd)
        else:
            emit4(o, w, 2432696320 | (rn << 5) | rd)
    return 0
'''

PAIR_SOURCE = '''def a64_literal_pair(o:mutbuf, w:mutbuf, words:u64) -> u64:
    emit4(o, w, words & 4294967295)
    return emit4(o, w, words >> 32)
'''
