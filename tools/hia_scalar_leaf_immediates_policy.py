"""HIA author-source for the separate v2 immediate-form native producer.

All embedded-constant rules and signed-immediate choices are checked here, in
the HIA program. The host serializer does not supply a checked-plan receipt.
The old v1 admission and emission sources remain unchanged.
"""

ENTRY_POLICY = r'''
def scalar_leaf(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(o) < OUTPUT_BYTES or length(w) < WORKSPACE_BYTES:
        return ABI
    if length(s) < 65 or length(s) > MAX_FRAME:
        return BAD
    if admit(s, w) != 0:
        return BAD
    zero(o, 0, 64)
    put(w, 0, 64)
    move(o, w, word(s, 40), 7)
    count = word(s, 16)
    index = 1
    while index <= count:
        instruction(s, o, w, index)
        index = index + 1
    returned = word(s, 24)
    move(o, w, 0, get(w, 64 + returned * 32))
    immediate(o, w, 0, 4, 255)
    emit(o, w, 195)
    return object_file(s, o, w)

def admit(s:readbuf, w:mutbuf) -> u64:
    if word(s, 0) != MAGIC or word(s, 8) != FRAME_VERSION:
        return BAD
    count = word(s, 16)
    returned = word(s, 24)
    namesize = word(s, 32)
    incoming = word(s, 40)
    if count > MAX_OPS or returned > count or namesize == 0 or namesize > MAX_NAME:
        return BAD
    if value_register(incoming) == 0 or word(s, 48) != 0 or word(s, 56) != 0:
        return BAD
    nameat = 64 + count * 64
    if length(s) != nameat + namesize:
        return BAD
    index = 0
    while index < namesize:
        if name_character(byte(s, nameat + index), choose(index == 0, 1, 0)) == 0:
            return BAD
        index = index + 1
    if reserved_name(s, nameat, namesize) != 0:
        return BAD
    put(w, 64, incoming)
    put(w, 72, 0)
    put(w, 80, 0)
    put(w, 88, 0)
    index = 1
    while index <= count:
        if record(s, w, index) != 0:
            return BAD
        index = index + 1
    if embedded(s, w, returned) != 0:
        return BAD
    put(w, 64 + returned * 32 + 24, count + 1)
    left = 0
    while left <= count:
        right = left + 1
        while right <= count:
            if get(w, 64 + left * 32) == get(w, 64 + right * 32):
                if get(w, 64 + left * 32 + 24) >= right:
                    return BAD
            right = right + 1
        left = left + 1
    return 0

def embedded(s:readbuf, w:mutbuf, value:u64) -> u64:
    if value == 0:
        return 0
    if get(w, 64 + value * 32 + 8) != 1:
        return 0
    return choose(word(s, 64 + (value - 1) * 64 + 40) == 1, 1, 0)
'''

RECORD_POLICY = r'''
def record(s:readbuf, w:mutbuf, index:u64) -> u64:
    at = 64 + (index - 1) * 64
    opcode = word(s, at)
    destination = word(s, at + 8)
    lhs = word(s, at + 16)
    rhs = word(s, at + 24)
    literal = word(s, at + 32)
    form = word(s, at + 40)
    if opcode == 0 or opcode > 8 or value_register(destination) == 0:
        return BAD
    if word(s, at + 48) != 0 or word(s, at + 56) != 0:
        return BAD
    if opcode == 1:
        if lhs != 0 or rhs != 0 or literal > 255 or form > 1:
            return BAD
    else:
        if literal != 0 or lhs >= index or form > 2:
            return BAD
        if embedded(s, w, lhs) != 0:
            return BAD
        put(w, 64 + lhs * 32 + 24, index)
        if opcode == 8:
            if rhs != 0 or form != 0:
                return BAD
        else:
            if rhs >= index:
                return BAD
            if form == 0:
                if embedded(s, w, rhs) != 0:
                    return BAD
            else:
                if opcode == 4 or rhs == 0:
                    return BAD
                if get(w, 64 + rhs * 32 + 8) != 1:
                    return BAD
                if form == 1 and get(w, 64 + rhs * 32 + 16) > 127:
                    return BAD
            put(w, 64 + rhs * 32 + 24, index)
    put(w, 64 + index * 32, destination)
    put(w, 64 + index * 32 + 8, opcode)
    put(w, 64 + index * 32 + 16, literal)
    put(w, 64 + index * 32 + 24, index)
    return 0
'''

EMISSION = r'''
def instruction(s:readbuf, o:mutbuf, w:mutbuf, index:u64) -> u64:
    at = 64 + (index - 1) * 64
    opcode = word(s, at)
    destination = word(s, at + 8)
    lhs = word(s, at + 16)
    rhs = word(s, at + 24)
    literal = word(s, at + 32)
    form = word(s, at + 40)
    if opcode == 1:
        if form == 0:
            emit(o, w, 72 | (destination >> 3))
            emit(o, w, 184 + (destination & 7))
            little(o, w, literal, 8)
        return 0
    move(o, w, destination, get(w, 64 + lhs * 32))
    if form != 0:
        group = 0
        if opcode == 3:
            group = 5
        elif opcode == 5:
            group = 4
        elif opcode == 6:
            group = 1
        elif opcode == 7:
            group = 6
        emit(o, w, 72 | (destination >> 3))
        emit(o, w, choose(form == 1, 131, 129))
        emit(o, w, 192 | (group << 3) | (destination & 7))
        little(o, w, get(w, 64 + rhs * 32 + 16), choose(form == 1, 1, 4))
        return 0
    if opcode == 8:
        emit(o, w, 72 | (destination >> 3))
        emit(o, w, 247)
        emit(o, w, 208 | (destination & 7))
        return 0
    operand = get(w, 64 + rhs * 32)
    if opcode == 4:
        rr(o, w, 15, 175, destination, operand)
        return 0
    operation = 1
    if opcode == 3:
        operation = 41
    elif opcode == 5:
        operation = 33
    elif opcode == 6:
        operation = 9
    elif opcode == 7:
        operation = 49
    rr(o, w, operation, 0, operand, destination)
    return 0
'''
