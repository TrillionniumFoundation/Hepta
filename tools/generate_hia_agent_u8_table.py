"""Native full-domain comparator for a fixed, pure unsigned-byte Core fragment.

The input is the result of the checked-in HIA assembly syntax pass after
a successful native ELF assembly. Produce an export name and all 256 values,
never execute a generated program. Decline all other forms.
"""
from tools.generate_hia_core_json_frontend import FRONTEND, KEYS, document


LITERALS = {"v8":"hepta.hia.program.v8", "byte":"u8", "ret":"ret",
            "const":"const", "add":"int.add.wrap", "sub":"int.sub.wrap",
            "mul":"int.mul.wrap", "and":"bit.and", "or":"bit.or", "xor":"bit.xor", "not":"bit.not"}

# 4096 records and 256 KiB of bytes end before position 524288. Each
# definition reserves a name, opcode, two arguments and one value byte.
PROGRAM = """
def table(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) > 262144 or length(o) < 65536 or length(w) < 1048576:
        return 0
    put(o, 48, 4096)
    put(o, 56, 32)
    if widen(decode_json(s, w, o)) >= 4294967292:
        return 0
    if shape(w, 0, K_schema | K_module | K_exports | K_functions) == 0:
        return 0
    if text_is(w, field(w, 0, K_schema), L_v8) == 0 or ident(w, field(w, 0, K_module)) == 0:
        return 0
    export = single(w, field(w, 0, K_exports))
    fn = single(w, field(w, 0, K_functions))
    if ident(w, export) == 0 or shape(w, fn, K_name | K_params | K_returns | K_effects | K_entry | K_blocks) == 0:
        return 0
    if identical(w, field(w, fn, K_name), export) == 0 or text_is(w, single(w, field(w, fn, K_returns)), L_byte) == 0:
        return 0
    effects = field(w, fn, K_effects)
    if kind(w, effects) != 5 or count(w, effects) != 0:
        return 0
    block = single(w, field(w, fn, K_blocks))
    if shape(w, block, K_id | K_params | K_ops | K_term) == 0:
        return 0
    if ident(w, field(w, fn, K_entry)) == 0 or identical(w, field(w, fn, K_entry), field(w, block, K_id)) == 0:
        return 0
    parameter = typed_name(w, field(w, fn, K_params))
    if parameter == NONE or identical(w, parameter, typed_name(w, field(w, block, K_params))) == 0:
        return 0
    ops = field(w, block, K_ops)
    if kind(w, ops) != 5 or count(w, ops) > 64:
        return 0
    put(w, 524288, parameter)
    index = 1
    op = child(w, ops)
    while op != NONE:
        if index > 64 or instruction(s, w, op, index) == 0:
            return 0
        op = next_node(w, op)
        index = index + 1
    term = field(w, block, K_term)
    if shape(w, term, K_op | K_values) == 0 or text_is(w, field(w, term, K_op), L_ret) == 0:
        return 0
    result = resolve(w, single(w, field(w, term, K_values)), index)
    if result == NONE:
        return 0
    size = count(w, export)
    put(o, 0, size)
    i = 0
    while i < 128:
        point = 0
        if i < size:
            point = byte(w, get(w, 64 + export * 56 + 24) + i)
        store(o, 8 + i, point)
        i = i + 1
    x = 0
    while x < 256:
        store(w, 528384, x)
        i = 1
        while i < index:
            store(w, 528384 + i, evaluate(w, i))
            i = i + 1
        store(o, 136 + x, byte(w, 528384 + result))
        x = x + 1
    return frame_data(o, w, index - 1, result, size)

def frame_data(o:mutbuf, w:mutbuf, total:u64, result:u64, size:u64) -> u64:
    # Keep the 392-byte table first. The following HIALFV02 frame contains
    # only semantic operands. Agent choices are filled separately by HIA.
    put(o, 392, 3616485360705554760)
    put(o, 400, 2)
    put(o, 408, total)
    put(o, 416, result)
    put(o, 424, size)
    put(o, 432, 0)
    put(o, 440, 0)
    put(o, 448, 0)
    i = 0
    while i < total:
        base = 456 + i * 64
        slot = 524288 + (i + 1) * 32
        op = get(w, slot + 8)
        first = get(w, slot + 16)
        put(o, base, op)
        put(o, base + 8, 0)
        put(o, base + 16, choose(op == 1, 0, first))
        put(o, base + 24, get(w, slot + 24))
        put(o, base + 32, choose(op == 1, first, 0))
        put(o, base + 40, 0)
        put(o, base + 48, 0)
        put(o, base + 56, 0)
        i = i + 1
    i = 0
    while i < size:
        store(o, 456 + total * 64 + i, byte(o, 8 + i))
        i = i + 1
    return 456 + total * 64 + size

def single(w:mutbuf, node:u64) -> u64:
    if kind(w, node) != 5 or count(w, node) != 1:
        return NONE
    return child(w, node)

def ident(w:mutbuf, node:u64) -> u64:
    if kind(w, node) != 4 or count(w, node) == 0 or count(w, node) > 128:
        return 0
    i = 0
    while i < count(w, node):
        point = byte(w, get(w, 64 + node * 56 + 24) + i)
        if point != 95 and (point < 65 or point > 90) and (point < 97 or point > 122):
            if i == 0 or point < 48 or point > 57:
                return 0
        i = i + 1
    return 1

def typed_name(w:mutbuf, names:u64) -> u64:
    node = single(w, names)
    if shape(w, node, K_name | K_type) == 0 or text_is(w, field(w, node, K_type), L_byte) == 0:
        return NONE
    name = field(w, node, K_name)
    if ident(w, name) == 0:
        return NONE
    return name

def identical(w:mutbuf, a:u64, b:u64) -> u64:
    if kind(w, a) != 4 or kind(w, b) != 4 or count(w, a) != count(w, b):
        return 0
    if count(w, a) > 128:
        return 0
    x = get(w, 64 + 56 * a + 24)
    y = get(w, 64 + 56 * b + 24)
    i = 0
    while i < count(w, a):
        if byte(w, x + i) != byte(w, y + i):
            return 0
        i = i + 1
    return 1

def resolve(w:mutbuf, name:u64, bound:u64) -> u64:
    i = 0
    while i < bound:
        if identical(w, get(w, 524288 + 32 * i), name) == 1:
            return i
        i = i + 1
    return NONE

def operation(w:mutbuf, op:u64) -> u64:
    if text_is(w, op, L_const) == 1:
        return 1
    if text_is(w, op, L_add) == 1:
        return 2
    if text_is(w, op, L_sub) == 1:
        return 3
    if text_is(w, op, L_mul) == 1:
        return 4
    if text_is(w, op, L_and) == 1:
        return 5
    if text_is(w, op, L_or) == 1:
        return 6
    if text_is(w, op, L_xor) == 1:
        return 7
    if text_is(w, op, L_not) == 1:
        return 8
    return 0

def instruction(s:readbuf, w:mutbuf, op:u64, index:u64) -> u64:
    if shape(w, op, K_op | K_args | K_attrs | K_out) == 0:
        return 0
    name = typed_name(w, field(w, op, K_out))
    if name == NONE or resolve(w, name, index) != NONE:
        return 0
    action = operation(w, field(w, op, K_op))
    args = field(w, op, K_args)
    attrs = field(w, op, K_attrs)
    if action == 0 or kind(w, args) != 5:
        return 0
    left = 0
    right = 0
    if action == 1:
        if count(w, args) != 0 or shape(w, attrs, K_value) == 0:
            return 0
        node = field(w, attrs, K_value)
        if kind(w, node) != 3 or count(w, node) < 1 or count(w, node) > 3:
            return 0
        offset = get(w, 64 + 56 * node + 24)
        i = 0
        while i < count(w, node):
            d = byte(s, offset + i)
            if d < 48 or d > 57:
                return 0
            left = 10 * left + d - 48
            i = i + 1
        if left > 255:
            return 0
    else:
        if shape(w, attrs, 0) == 0 or count(w, args) != choose(action == 8, 1, 2):
            return 0
        first = child(w, args)
        left = resolve(w, first, index)
        if action != 8:
            right = resolve(w, next_node(w, first), index)
        if left >= index or right >= index:
            return 0
    slot = 524288 + 32 * index
    put(w, slot, name)
    put(w, slot + 8, action)
    put(w, slot + 16, left)
    put(w, slot + 24, right)
    return 1

def evaluate(w:mutbuf, index:u64) -> u64:
    slot = 524288 + 32 * index
    op = get(w, slot + 8)
    value = get(w, slot + 16)
    if op == 1:
        return value
    a = byte(w, 528384 + value)
    b = byte(w, 528384 + get(w, slot + 24))
    if op == 2:
        return (a + b) & 255
    if op == 3:
        return (a - b) & 255
    if op == 4:
        return (a * b) & 255
    if op == 5:
        return a & b
    if op == 6:
        return a | b
    if op == 7:
        return a ^ b
    return a ^ 255
"""


def comparison_document():
    source = PROGRAM.replace("NONE", str(2**64 - 1)) + FRONTEND[FRONTEND.index("\ndef fail("):]
    return document(frontend_text=source, module="agent_u8_table", keys=(*KEYS, "value"),
                    literal_values=LITERALS)
