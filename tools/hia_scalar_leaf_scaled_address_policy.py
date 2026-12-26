"""HIA-owned frame admission and instruction bytes for explicit leaf v3.

The unchanged v2 entry retains whole-frame validation and inclusive lifetimes.
Only record form admission and the two explicit LEA encodings are extended.
"""
from tools.hia_scalar_leaf_immediates_policy import ENTRY_POLICY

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
        if literal != 0 or lhs >= index or form > 4:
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
            if form == 0 or form == 3:
                if embedded(s, w, rhs) != 0:
                    return BAD
                if form == 3 and opcode != 2:
                    return BAD
            else:
                if rhs == 0 or get(w, 64 + rhs * 32 + 8) != 1:
                    return BAD
                constant = get(w, 64 + rhs * 32 + 16)
                if form == 4:
                    if opcode != 4 or (constant != 3 and constant != 5 and constant != 9):
                        return BAD
                else:
                    if opcode == 4:
                        return BAD
                    if form == 1 and constant > 127:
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
    if form == 3 or form == 4:
        base = get(w, 64 + lhs * 32)
        operand = get(w, 64 + rhs * 32)
        scale = 0
        if form == 4:
            operand = base
            constant = get(w, 64 + rhs * 32 + 16)
            scale = 1
            if constant == 5:
                scale = 2
            elif constant == 9:
                scale = 3
        emit(o, w, 72 | ((destination >> 3) << 2) | ((operand >> 3) << 1) | (base >> 3))
        emit(o, w, 141)
        emit(o, w, ((destination & 7) << 3) | 4)
        emit(o, w, (scale << 6) | ((operand & 7) << 3) | (base & 7))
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
