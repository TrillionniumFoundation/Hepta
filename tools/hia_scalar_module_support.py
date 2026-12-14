"""Active author definitions for the finite slots-v1 module compiler.

These exact bounded helpers and the acyclic call checker belong to the typed
module producer at 9e6ffecbb022d18ebbacf97edbe96ec2878fb9f1. Its two-argument
internal slot ABI is independent of the recursive-budget ABI in the current
general selfhost compiler. Production consumes generated HIA only.
"""
CONSTANTS = {'ARGS': 569344,
 'BBASE': 45056,
 'BSTRIDE': 320,
 'CBASE': 858368,
 'CSTATE': 874752,
 'FBASE': 4096,
 'FIXBASE': 570368,
 'FSTRIDE': 320,
 'MAX_CORE_NODES': 262144,
 'MAX_INSTRUCTIONS': 8192,
 'MAX_RELOCATIONS': 12000,
 'VBASE': 536576}
WORDS = {'alloc': 377,
 'allocation': 390,
 'bit.and': 340,
 'bit.not': 361,
 'bit.or': 341,
 'bit.xor': 342,
 'block': 309,
 'bool': 324,
 'bool.and': 351,
 'bool.not': 353,
 'bool.or': 352,
 'borrow.mut': 375,
 'borrow.read': 374,
 'bounds': 391,
 'branch': 313,
 'buffer': 327,
 'buffer.copy': 371,
 'buffer.copy_range': 372,
 'buffer.fill': 369,
 'buffer.fill_range': 370,
 'buffer.len': 355,
 'buffer.load': 356,
 'buffer.move_within': 373,
 'buffer.new': 378,
 'buffer.store': 357,
 'buffer.swap': 360,
 'buffer.try_new': 379,
 'call': 358,
 'chain': 328,
 'chain.empty': 382,
 'chain.head_mut': 387,
 'chain.head_read': 386,
 'chain.is_empty': 385,
 'chain.pop': 384,
 'chain.try_push': 383,
 'checked': 388,
 'compare.eq': 345,
 'compare.ge': 350,
 'compare.gt': 349,
 'compare.le': 348,
 'compare.lt': 347,
 'compare.ne': 346,
 'const': 336,
 'division_by_zero': 392,
 'effects': 304,
 'end': 310,
 'entry': 308,
 'exports': 397,
 'false': 319,
 'fn': 303,
 'function': 317,
 'hepta.hia.program.v8': 301,
 'hia-asm.v1': 300,
 'i16': 334,
 'i32': 332,
 'i64': 330,
 'i8': 333,
 'int.add.checked': 362,
 'int.add.wrap': 337,
 'int.cast': 354,
 'int.div.checked': 366,
 'int.mul.checked': 365,
 'int.mul.wrap': 339,
 'int.neg.checked': 368,
 'int.rem.checked': 367,
 'int.shl.checked': 343,
 'int.shr.checked': 344,
 'int.sub.checked': 363,
 'int.sub.wrap': 338,
 'isize': 331,
 'jump': 312,
 'loan.end': 376,
 'mode': 315,
 'mutbuf': 326,
 'null': 389,
 'overflow': 393,
 'owner.drop': 381,
 'owner.move': 380,
 'read': 305,
 'readbuf': 325,
 'ret': 311,
 'return_loans': 395,
 'select': 364,
 'selfhost': 302,
 'selfhost_elf': 359,
 'selfhost_exec': 396,
 'trap': 307,
 'true': 318,
 'u16': 329,
 'u32': 322,
 'u64': 320,
 'u8': 323,
 'unit': 335,
 'user': 394,
 'usize': 321,
 'value': 314,
 'wrap': 316,
 'write': 306}
SUPPORT = r'''
def next_token(s:readbuf, w:mutbuf) -> u64:
    pos = state_get32(w, 0)
    state_put32(w, 120, pos)
    n = length(s)
    c = 0
    begin = 0
    quoted = 0
    kind = 0
    val = 0
    while pos < n and byte(s, pos) == 32:
        pos = pos + 1
    put(w, 16, 0)
    store(w, 32, 0)
    state_put32(w, 24, pos)
    if pos == n:
        state_put32(w, 8, 0)
        state_put32(w, 0, pos)
        return 0
    c = byte(s, pos)
    if c == 10 or c == 40 or c == 41 or c == 44 or c == 58 or c == 61 or c == 123 or c == 125 or c == 45 or c == 62 or c == 91 or c == 93:
        state_put32(w, 8, c)
        state_put32(w, 0, pos + 1)
        return 0
    if c == 95:
        if pos + 1 == n or is_word(byte(s, pos + 1)) == 0:
            state_put32(w, 8, 95)
            state_put32(w, 0, pos + 1)
            return 0
    if c == 34:
        quoted = 1
        store(w, 32, 1)
        pos = pos + 1
    begin = pos
    if quoted == 0 and c >= 48 and c <= 57:
        val = decimal(s, w, pos)
        state_put32(w, 8, 259)
        put(w, 16, val)
        return 0
    while pos < n and is_word(byte(s, pos)) == 1:
        pos = pos + 1
    if begin == pos:
        return fail(w, 46)
    state_put32(w, 0, pos)
    if quoted == 1:
        if pos >= n or byte(s, pos) != 34:
            return fail(w, 47)
        state_put32(w, 0, pos + 1)
    # The whole word and closing quote were checked above. Numeric SSA,
    # function and block spellings cannot be keywords; source_program checks
    # that table invariant before authoring. Identifier admission stays in
    # identifier(), including its length, suffix and reserved-name checks.
    if pos - begin >= 2:
        c = byte(s, begin)
        val = byte(s, begin + 1)
        if (c == 118 or c == 102 or c == 98) and val >= 48 and val <= 57:
            kind = 261
    if kind == 0:
        kind = keyword(s, begin, pos - begin)
    if kind == 0:
        kind = 261
    if quoted == 1:
        if kind != 314 and kind != 315 and kind != 316 and kind != 388 and kind != 317:
            kind = 261
    else:
        if kind == 314 or kind == 315 or kind == 316 or kind == 388 or kind == 317:
            kind = 261
    state_put32(w, 8, kind)
    return 0

def keyword(s:readbuf, begin:u64, size:u64) -> u64:
    if size > 32:
        return 0
    a = 0
    b = 0
    c = 0
    d = 0
    i = 0
    value = 0
    while i < size:
        value = byte(s, begin + i)
        if i < 8:
            a = a | (value << (i * 8))
        else:
            if i < 16:
                b = b | (value << ((i - 8) * 8))
            else:
                if i < 24:
                    c = c | (value << ((i - 16) * 8))
                else:
                    d = d | (value << ((i - 24) * 8))
        i = i + 1
    result = 0
    if size == 2:
        result = choose(a == 28262, 303, result)
        result = choose(a == 14453, 323, result)
        result = choose(a == 14441, 333, result)
        return result
    if size == 3:
        result = choose(a == 6581861, 310, result)
        result = choose(a == 7628146, 311, result)
        result = choose(a == 3421813, 320, result)
        result = choose(a == 3289973, 322, result)
        result = choose(a == 3551605, 329, result)
        result = choose(a == 3421801, 330, result)
        result = choose(a == 3289961, 332, result)
        result = choose(a == 3551593, 334, result)
        return result
    if size == 4:
        result = choose(a == 1684104562, 305, result)
        result = choose(a == 1885434484, 307, result)
        result = choose(a == 1886221674, 312, result)
        result = choose(a == 1701080941, 315, result)
        result = choose(a == 1885434487, 316, result)
        result = choose(a == 1702195828, 318, result)
        result = choose(a == 1819242338, 324, result)
        result = choose(a == 1953066613, 335, result)
        result = choose(a == 1819042147, 358, result)
        result = choose(a == 1819047278, 389, result)
        result = choose(a == 1919251317, 394, result)
        return result
    if size == 5:
        result = choose(a == 435744764535, 306, result)
        result = choose(a == 521611275877, 308, result)
        result = choose(a == 461229747298, 309, result)
        result = choose(a == 435761734006, 314, result)
        result = choose(a == 435728179558, 319, result)
        result = choose(a == 435845428085, 321, result)
        result = choose(a == 474214393955, 328, result)
        result = choose(a == 435845428073, 331, result)
        result = choose(a == 500152823651, 336, result)
        result = choose(a == 427071138913, 377, result)
        return result
    if size == 6:
        result = choose(a == 114776262931042, 313, result)
        result = choose(a == 112654349006189, 326, result)
        result = choose(a == 125779835254114, 327, result)
        result = choose(a == 125821846317410, 341, result)
        result = choose(a == 127970252186995, 364, result)
        result = choose(a == 126875187113826, 391, result)
        return result
    if size == 7:
        result = choose(a == 32497592573519461, 304, result)
        result = choose(a == 28839513075836274, 325, result)
        result = choose(a == 28268861341329762, 340, result)
        result = choose(a == 32210709311154530, 342, result)
        result = choose(a == 32210392523435874, 352, result)
        result = choose(a == 32773616314902882, 361, result)
        result = choose(a == 28259009574561891, 388, result)
        result = choose(a == 32497657166461029, 397, result)
        return result
    if size == 8:
        result = choose(a == 8391173024907027827, 302, result)
        result = choose(a == 7957695015192261990, 317, result)
        result = choose(a == 7236828503246597986, 351, result)
        result = choose(a == 8390045776481316706, 353, result)
        result = choose(a == 8391157609330404969, 354, result)
        result = choose(a == 7236832901325746028, 376, result)
        result = choose(a == 8606216600190023279, 393, result)
        return result
    if size == 9:
        result = choose(a == 8029969187350866019 and b == 112, 384, result)
        return result
    if size == 10:
        result = choose(a == 3345456959416527208 and b == 12662, 300, result)
        result = choose(a == 3343204061216075619 and b == 29029, 345, result)
        result = choose(a == 3343204061216075619 and b == 25966, 346, result)
        result = choose(a == 3343204061216075619 and b == 29804, 347, result)
        result = choose(a == 3343204061216075619 and b == 25964, 348, result)
        result = choose(a == 3343204061216075619 and b == 29799, 349, result)
        result = choose(a == 3343204061216075619 and b == 25959, 350, result)
        result = choose(a == 7795293784860161378 and b == 28261, 355, result)
        result = choose(a == 7867356919608012642 and b == 29813, 375, result)
        result = choose(a == 7939408972936017250 and b == 30565, 378, result)
        result = choose(a == 8029124779534350191 and b == 25974, 380, result)
        result = choose(a == 8242764286857738095 and b == 28783, 381, result)
        result = choose(a == 7598805550979902561 and b == 28271, 390, result)
        return result
    if size == 11:
        result = choose(a == 7795293784860161378 and b == 6578543, 356, result)
        result = choose(a == 8299696943125656930 and b == 7364983, 360, result)
        result = choose(a == 7362948220632593762 and b == 7105641, 369, result)
        result = choose(a == 7146775438518809954 and b == 7958639, 371, result)
        result = choose(a == 8227644889797652322 and b == 6578533, 374, result)
        result = choose(a == 7882757774531192931 and b == 7959664, 382, result)
        return result
    if size == 12:
        result = choose(a == 3342907191969738345 and b == 1885434487, 337, result)
        result = choose(a == 3342363011023400553 and b == 1885434487, 338, result)
        result = choose(a == 3345177735020703337 and b == 1885434487, 339, result)
        result = choose(a == 8299696943125656930 and b == 1701998452, 357, result)
        result = choose(a == 8391173024907027827 and b == 1718379871, 359, result)
        result = choose(a == 7809081716759618930 and b == 1936613743, 395, result)
        return result
    if size == 13:
        result = choose(a == 8391173024907027827 and b == 426904151391, 396, result)
        return result
    if size == 14:
        result = choose(a == 8371754537163584866 and b == 131277527153010, 379, result)
        result = choose(a == 8247267869371492451 and b == 114845100826489, 383, result)
        result = choose(a == 8316229238665603171 and b == 133541009384799, 385, result)
        result = choose(a == 7307141447157901411 and b == 128047694963809, 387, result)
        return result
    if size == 15:
        result = choose(a == 3345163467139346025 and b == 28259009574561891, 343, result)
        result = choose(a == 3346852316999609961 and b == 28259009574561891, 344, result)
        result = choose(a == 3342907191969738345 and b == 28259009574561891, 362, result)
        result = choose(a == 3342363011023400553 and b == 28259009574561891, 363, result)
        result = choose(a == 3345177735020703337 and b == 28259009574561891, 365, result)
        result = choose(a == 3347979251993570921 and b == 28259009574561891, 366, result)
        result = choose(a == 3345441639286206057 and b == 28259009574561891, 367, result)
        result = choose(a == 3343752772246072937 and b == 28259009574561891, 368, result)
        result = choose(a == 7307141447157901411 and b == 28254586009511009, 386, result)
        return result
    if size == 16:
        result = choose(a == 7957695010998479204 and b == 8030592661817221727, 392, result)
        return result
    if size == 17:
        result = choose(a == 7362948220632593762 and b == 7453001577199856745 and c == 101, 370, result)
        result = choose(a == 7146775438518809954 and b == 7453001577200709743 and c == 101, 372, result)
        return result
    if size == 18:
        result = choose(a == 7867351378898089314 and b == 7526756838665451119 and c == 28265, 373, result)
        return result
    if size == 20:
        result = choose(a == 7595371767660569960 and b == 7021788497383009889 and c == 947269229, 301, result)
        return result
    return result

def is_word(c:u64) -> u64:
    # Exact ASCII membership, with both shifts bounded before execution.
    # This also preserves the old refusal for every non-ASCII u64 value.
    if c < 64:
        return (288054454291267584 >> c) & 1
    if c < 128:
        return (576460745995190270 >> (c - 64)) & 1
    return 0

def decimal(s:readbuf, w:mutbuf, pos:u64) -> u64:
    n = length(s)
    value = 0
    count = 0
    c = 0
    first = 0
    while pos < n and byte(s, pos) >= 48 and byte(s, pos) <= 57:
        c = byte(s, pos) - 48
        if count == 0:
            first = c
        if value > 1844674407370955161 or (value == 1844674407370955161 and c > 5):
            fail(w, 52)
        value = value * 10 + c
        pos = pos + 1
        count = count + 1
    if count == 0 or (count > 1 and first == 0):
        fail(w, 53)
    state_put32(w, 0, pos)
    return value

def match(s:readbuf, begin:u64, size:u64, expected:u64, a:u64, b:u64, c:u64, d:u64) -> u64:
    if size != expected:
        return 0
    i = 0
    word = 0
    shift = 0
    while i < size:
        word = a
        shift = i
        if i >= 8:
            word = b
            shift = i - 8
        if i >= 16:
            word = c
            shift = i - 16
        if i >= 24:
            word = d
            shift = i - 24
        if byte(s, begin + i) != ((word >> (shift * 8)) & 255):
            return 0
        i = i + 1
    return 1

def identifier(s:readbuf, w:mutbuf) -> u64:
    quoted = byte(w, 32)
    begin = state_get32(w, 24) + quoted
    size = state_get32(w, 0) - quoted - begin
    if size == 0 or size > 128:
        return fail(w, 67)
    i = 0
    h = 5381
    c = 0
    good = 0
    while i < size:
        c = byte(s, begin + i)
        good = 0
        if (c >= 65 and c <= 90) or (c >= 97 and c <= 122) or c == 95:
            good = 1
        if i != 0 and c >= 48 and c <= 57:
            good = 1
        if good == 0:
            return fail(w, 67)
        h = ((h * 33) ^ c) & 4294967295
        i = i + 1
    if size >= 6:
        if match(s, begin, 6, 6, 104871984914271, 0, 0, 0) == 1:
            return fail(w, 67)
    put(w, 456, begin)
    put(w, 464, size)
    put(w, 472, h)
    return 0

def same_identifier(s:readbuf, w:mutbuf, base:u64) -> u64:
    # These private records are initialized with full words by identifier /
    # name discovery: sizes <=128, offsets <=1MiB, hashes <=2**32-1.
    # Generic get/put and the public byte ABI retain all 64 bits.
    size = byte(w, 464)
    if size != byte(w, base + 8):
        return 0
    begin = state_get32(w, 456)
    other = state_get32(w, base)
    i = 0
    while i < size:
        if byte(s, begin + i) != byte(s, other + i):
            return 0
        i = i + 1
    return 1

def lookup_identifier(s:readbuf, w:mutbuf, base:u64, stride:u64, count:u64) -> u64:
    i = 0
    record = 0
    if count == 0:
        return 0
    # This lookup and same_identifier only read the state; the target hash
    # cannot change between probes. Hashes still only filter exact bytes.
    target_hash = state_get32(w, 472)
    while i < count:
        record = base + i * stride
        if state_get32(w, record + 16) == target_hash:
            if same_identifier(s, w, record) == 1:
                return i
        i = i + 1
    return count

def read_function_name(s:readbuf, w:mutbuf, definition:u64) -> u64:
    if byte(w, 32) != 1 - definition:
        return fail(w, 49)
    identifier(s, w)
    if state_get32(w, 40) != 0:
        return 0
    if reserved_function(s, get(w, 456), get(w, 464)) == 1:
        return fail(w, 67)
    f = 0
    base = 0
    if definition == 1:
        f = byte(w, 64)
        if f >= 128:
            return fail(w, 2)
        base = 4096 + f * 320
        if byte(w, 48) == 0 and byte(w, 432) == 1:
            if lookup_identifier(s, w, 4096 + 240, 320, f) != f:
                return fail(w, 67)
            put(w, base + 240, get(w, 456))
            put(w, base + 248, get(w, 464))
            put(w, base + 256, get(w, 472))
        else:
            if same_identifier(s, w, base + 240) != 1:
                return fail(w, 67)
    else:
        # All signatures and exact names are discovered before any semantic
        # admission. No placeholder call graph or self-tail identity is used.
        if byte(w, 432) == 0:
            f = lookup_identifier(s, w, 4096 + 240, 320, get(w, 1024))
            if f == get(w, 1024):
                return fail(w, 23)
    next_token(s, w)
    return f

def read_value_name(s:readbuf, w:mutbuf, kind:u64) -> u64:
    quoted = 0
    if kind == 260:
        quoted = 1
    if byte(w, 32) != quoted:
        return fail(w, 48)
    identifier(s, w)
    if state_get32(w, 40) != 0:
        return 0
    slot = ((get(w, 472) * 2654435761) & 4294967295) >> 21
    probes = 0
    base = 0
    index = 0
    while probes < 2048:
        base = 955152 + slot * 24
        if byte(w, base + 8) == 0:
            index = get(w, 480)
            if index >= 2048:
                return fail(w, 37)
            put(w, base, get(w, 456))
            put(w, base + 8, byte(w, 464))
            put(w, base + 16, index)
            put(w, 480, index + 1)
            next_token(s, w)
            return index
        if same_identifier(s, w, base) == 1:
            index = get(w, base + 16)
            next_token(s, w)
            return index
        slot = (slot + 1) & 2047
        probes = probes + 1
    return fail(w, 37)

def reserved_function(s:readbuf, begin:u64, size:u64) -> u64:
    if match(s, begin, size, 5, 500136108641, 0, 0, 0) == 1:
        return 1
    if match(s, begin, size, 6, 109330211561827, 0, 0, 0) == 1:
        return 1
    if match(s, begin, size, 6, 109330211561837, 0, 0, 0) == 1:
        return 1
    if match(s, begin, size, 4, 1701147238, 0, 0, 0) == 1:
        return 1
    if match(s, begin, size, 6, 133523611411821, 0, 0, 0) == 1:
        return 1
    if match(s, begin, size, 7, 28559193597109613, 0, 0, 0) == 1:
        return 1
    if match(s, begin, size, 6, 127979077068141, 0, 0, 0) == 1:
        return 1
    return 0

def parse_params(s:readbuf, w:mutbuf, signature:u64) -> u64:
    expect(s, w, 40)
    count = 0
    v = 0
    t = 0
    base = 4096 + byte(w, 72) * 320
    while state_get32(w, 8) != 41 and state_get32(w, 40) == 0:
        v = expect(s, w, 256)
        expect(s, w, 58)
        t = read_type(s, w)
        if count >= 16:
            return fail(w, 7)
        if signature == 1:
            if v != count:
                fail(w, 8)
            if byte(w, 48) == 0:
                put(w, base + 48 + count * 8, t)
        else:
            define(w, v, t)
            if state_get32(w, 40) != 0:
                return 0
            if byte(w, 48) == 0:
                put(w, 45056 + state_get32(w, 88) * 320 + 32 + count * 16, v)
                put(w, 45056 + state_get32(w, 88) * 320 + 40 + count * 16, t)
            if state_get32(w, 96) == get(w, base + 264):
                if v != count or t != get(w, base + 48 + count * 8):
                    fail(w, 9)
        count = count + 1
        if state_get32(w, 8) != 41:
            expect(s, w, 44)
            if state_get32(w, 8) == 41:
                fail(w, 10)
    expect(s, w, 41)
    return count

def define(w:mutbuf, v:u64, t:u64) -> u64:
    if v >= 2048 or t == 0 or t > 16:
        return fail(w, 37)
    if byte(w, 536576 + v * 16) != 0:
        return fail(w, 38)
    put(w, 536576 + v * 16, t)
    store(w, 928528 + v, 0)
    put(w, 536576 + v * 16 + 8, state_get32(w, 88) + 1)
    if t >= 6 and t <= 9:
        put(w, 875776 + v * 24, v)
        put(w, 875776 + v * 24 + 8, 0)
        put(w, 875776 + v * 24 + 16, 1)
    fb = 4096 + byte(w, 72) * 320
    if byte(w, 48) == 0:
        if v > get(w, fb + 40):
            put(w, fb + 40, v)
    return 0

def variable(w:mutbuf, v:u64) -> u64:
    if v >= 2048:
        return fail(w, 39)
    if get(w, 536576 + v * 16 + 8) != state_get32(w, 88) + 1:
        return fail(w, 40)
    t = byte(w, 536576 + v * 16)
    if t == 0:
        return fail(w, 40)
    if byte(w, 264) == 1 and (t >= 6 and t <= 9) and byte(w, 875776 + v * 24 + 16) == 0:
        return fail(w, 62)
    return t

def fail(w:mutbuf, code:u64) -> u64:
    if state_get32(w, 40) == 0:
        state_put32(w, 40, code)
        state_put32(w, 104, state_get32(w, 24))
    return 0

def put(w:mutbuf, at:u64, value:u64) -> u64:
    store(w, at, value & 255)
    store(w, at + 1, (value >> 8) & 255)
    store(w, at + 2, (value >> 16) & 255)
    store(w, at + 3, (value >> 24) & 255)
    store(w, at + 4, (value >> 32) & 255)
    store(w, at + 5, (value >> 40) & 255)
    store(w, at + 6, (value >> 48) & 255)
    store(w, at + 7, (value >> 56) & 255)
    return 0

def get(w:mutbuf, at:u64) -> u64:
    value = byte(w, at)
    value = value | (byte(w, at + 1) << 8)
    value = value | (byte(w, at + 2) << 16)
    value = value | (byte(w, at + 3) << 24)
    value = value | (byte(w, at + 4) << 32)
    value = value | (byte(w, at + 5) << 40)
    value = value | (byte(w, at + 6) << 48)
    value = value | (byte(w, at + 7) << 56)
    return value

def state_put32(w:mutbuf, at:u64, value:u64) -> u64:
    store(w, at, value & 255)
    store(w, at + 1, (value >> 8) & 255)
    store(w, at + 2, (value >> 16) & 255)
    store(w, at + 3, (value >> 24) & 255)
    return 0

def state_get32(w:mutbuf, at:u64) -> u64:
    value = byte(w, at)
    value = value | (byte(w, at + 1) << 8)
    value = value | (byte(w, at + 2) << 16)
    value = value | (byte(w, at + 3) << 24)
    return value

def adjacent(w:mutbuf) -> u64:
    if state_get32(w, 24) != state_get32(w, 120):
        fail(w, 55)
    return 0

def separated(w:mutbuf) -> u64:
    if state_get32(w, 24) <= state_get32(w, 120):
        fail(w, 56)
    return 0

def scalar_literal(s:readbuf, w:mutbuf, t:u64) -> u64:
    if t == 5:
        if state_get32(w, 8) == 318:
            next_token(s, w)
            return 1
        expect(s, w, 319)
        return 0
    if t == 16:
        expect(s, w, 389)
        return 0
    if integer_type(t) != 1:
        return fail(w, 22)
    negative = 0
    x = 0
    width = integer_width(t)
    limit = 0
    if state_get32(w, 8) == 45:
        negative = 1
        next_token(s, w)
        adjacent(w)
    x = expect(s, w, 259)
    if signed_type(t) == 1:
        limit = 1 << (width - 1)
        if negative == 1:
            if x > limit:
                return fail(w, 22)
            return 0 - x
        if x >= limit:
            return fail(w, 22)
    else:
        if negative == 1:
            return fail(w, 22)
        if width < 64:
            if x >= (1 << width):
                return fail(w, 22)
    return x

def integer_type(t:u64) -> u64:
    if (t >= 1 and t <= 4) or (t >= 10 and t <= 15):
        return 1
    return 0

def integer_width(t:u64) -> u64:
    width = 64
    if t == 4 or t == 14:
        width = 8
    if t == 10 or t == 15:
        width = 16
    if t == 3 or t == 13:
        width = 32
    return width

def signed_type(t:u64) -> u64:
    if t >= 11 and t <= 15:
        return 1
    return 0

def scalar_type(t:u64) -> u64:
    if integer_type(t) == 1 or t == 5 or t == 16:
        return 1
    return 0

def frame(w:mutbuf) -> u64:
    return (get(w, 4096 + byte(w, 72) * 320 + 40) + 2) * 16 + 576

def load_var(o:mutbuf, w:mutbuf, reg:u64, v:u64, word:u64) -> u64:
    return mem(o, w, 139, reg, 5, 0 - 32 - v * 16 + word * 8)

def store_var(o:mutbuf, w:mutbuf, v:u64, word:u64) -> u64:
    return mem(o, w, 137, 0, 5, 0 - 32 - v * 16 + word * 8)

def copy_argument(o:mutbuf, w:mutbuf, v:u64, i:u64, t:u64) -> u64:
    load_var(o, w, 0, v, 0)
    mem(o, w, 137, 0, 5, 0 - frame(w) + i * 16)
    if t >= 6 and t <= 9:
        load_var(o, w, 0, v, 1)
        mem(o, w, 137, 0, 5, 0 - frame(w) + i * 16 + 8)
    return 0

def function_start(o:mutbuf, w:mutbuf) -> u64:
    if byte(w, 48) == 0:
        return 0
    fb = 4096 + byte(w, 72) * 320
    put(w, fb, state_get32(w, 56))
    emit(o, w, 85)
    emit(o, w, 72)
    emit(o, w, 137)
    emit(o, w, 229)
    remain = frame(w)
    amount = 0
    while remain > 0:
        amount = remain
        if amount > 4096:
            amount = 4096
        emit(o, w, 72)
        emit(o, w, 129)
        emit(o, w, 236)
        emit4(o, w, amount)
        emit(o, w, 72)
        emit(o, w, 139)
        emit(o, w, 4)
        emit(o, w, 36)
        remain = remain - amount
    mem(o, w, 137, 6, 5, 18446744073709551608)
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
        emit(o, w, 233)
        relocation(o, w, 2, get(w, fb + 8) + get(w, fb + 264))
    return 0

def mem(o:mutbuf, w:mutbuf, opcode:u64, reg:u64, base:u64, disp:u64) -> u64:
    emit(o, w, 72)
    emit(o, w, opcode)
    emit(o, w, 128 + reg * 8 + base)
    emit4(o, w, disp)
    return 0

def normalize(o:mutbuf, w:mutbuf, t:u64) -> u64:
    if t == 14:
        emit_bytes(o, w, 3233681224, 4)
    if t == 15:
        emit_bytes(o, w, 3233746760, 4)
    if t == 13:
        emit_bytes(o, w, 12608328, 3)
    if t == 16:
        emit_bytes(o, w, 49201, 2)
    if t == 4:
        emit(o, w, 72)
        emit(o, w, 37)
        emit4(o, w, 255)
    if t == 10:
        emit(o, w, 72)
        emit(o, w, 37)
        emit4(o, w, 65535)
    if t == 3:
        emit(o, w, 137)
        emit(o, w, 192)
    if t == 5:
        emit(o, w, 72)
        emit(o, w, 131)
        emit(o, w, 224)
        emit(o, w, 1)
    return 0

def emit(o:mutbuf, w:mutbuf, x:u64) -> u64:
    phase = byte(w, 48)
    if phase > 0:
        pos = state_get32(w, 56)
        if phase == 2:
            store(o, pos, x)
        state_put32(w, 56, pos + 1)
    return 0

def emit4(o:mutbuf, w:mutbuf, x:u64) -> u64:
    return emit_bytes(o, w, x, 4)

def emit8(o:mutbuf, w:mutbuf, x:u64) -> u64:
    return emit_bytes(o, w, x, 8)

def emit_bytes(o:mutbuf, w:mutbuf, x:u64, remaining:u64) -> u64:
    if remaining == 0:
        return 0
    phase = byte(w, 48)
    if phase == 0:
        return 0
    pos = state_get32(w, 56)
    if phase == 1 or (pos <= length(o) and remaining <= length(o) - pos):
        if phase == 2:
            i = 0
            while i < remaining:
                store(o, pos + i, x & 255)
                x = x >> 8
                i = i + 1
        state_put32(w, 56, pos + remaining)
        return 0
    # Real short-capacity calls retain the exact per-byte prefix writes and
    # counter updates before the original buffer.store trap. No trap is hidden.
    emit(o, w, x & 255)
    return emit_bytes(o, w, x >> 8, remaining - 1)

def write4(o:mutbuf, at:u64, x:u64) -> u64:
    i = 0
    while i < 4:
        store(o, at + i, x & 255)
        x = x >> 8
        i = i + 1
    return 0

def align8(o:mutbuf, w:mutbuf) -> u64:
    while (state_get32(w, 56) & 7) != 0:
        emit(o, w, 0)
    return 0

def elf_begin(o:mutbuf, w:mutbuf) -> u64:
    emit8(o, w, 282584257676671)
    emit8(o, w, 0)
    emit8(o, w, 4299030529)
    emit8(o, w, 0)
    emit8(o, w, 0)
    emit8(o, w, 0)
    emit8(o, w, 274877906944)
    emit8(o, w, 1125925680840704)
    return 0

def elf_section(o:mutbuf, w:mutbuf, kind:u64, flags:u64, offset:u64, size:u64, links:u64, alignment:u64, item_size:u64) -> u64:
    emit8(o, w, kind)
    emit8(o, w, flags)
    emit8(o, w, 0)
    emit8(o, w, offset)
    emit8(o, w, size)
    emit8(o, w, links)
    emit8(o, w, alignment)
    emit8(o, w, item_size)
    return 0

def export_wrapper(o:mutbuf, w:mutbuf, record:u64) -> u64:
    f = get(w, record + 24)
    fb = 4096 + f * 320
    count = get(w, fb + 24)
    frame_size = (count + 4) * 16
    put(w, record + 32, state_get32(w, 56))
    emit_bytes(o, w, 3850979413, 4)
    emit_bytes(o, w, 15499592, 3)
    emit4(o, w, frame_size)
    i = 0
    while i < count:
        if i == 0:
            emit_bytes(o, w, 16288072, 3)
        if i == 1:
            emit_bytes(o, w, 15763784, 3)
        if i == 2:
            emit_bytes(o, w, 13666632, 3)
        if i == 3:
            emit_bytes(o, w, 13142344, 3)
        if i == 4:
            emit_bytes(o, w, 12618060, 3)
        if i == 5:
            emit_bytes(o, w, 13142348, 3)
        if i >= 6:
            mem(o, w, 139, 0, 5, 16 + (i - 6) * 8)
        normalize(o, w, get(w, fb + 48 + i * 8))
        mem(o, w, 137, 0, 5, 0 - frame_size + i * 16)
        i = i + 1
    mem(o, w, 141, 7, 5, 0 - frame_size)
    mem(o, w, 141, 6, 5, 18446744073709551552)
    emit(o, w, 232)
    relocation(o, w, 1, f)
    if get(w, fb + 184) == 0:
        emit_bytes(o, w, 49201, 2)
    else:
        mem(o, w, 139, 0, 5, 18446744073709551552)
        normalize(o, w, get(w, fb + 32))
    emit_bytes(o, w, 50121, 2)
    put(w, record + 40, state_get32(w, 56) - get(w, record + 32))
    return 0

def read_exports(s:readbuf, w:mutbuf) -> u64:
    put(w, 640, 0)
    put(w, 648, 0)
    if state_get32(w, 8) != 397:
        return 0
    put(w, 640, 1)
    next_token(s, w)
    adjacent(w)
    expect(s, w, 40)
    n = 0
    record = 0
    while state_get32(w, 8) != 41 and state_get32(w, 40) == 0:
        if n >= 128 or byte(w, 32) != 0:
            return fail(w, 68)
        identifier(s, w)
        if state_get32(w, 40) != 0:
            return 0
        if lookup_identifier(s, w, 1010448, 48, n) != n:
            return fail(w, 68)
        if export_loader_hook(s, get(w, 456), get(w, 464)) == 1:
            return fail(w, 68)
        record = 1010448 + n * 48
        put(w, record, get(w, 456))
        put(w, record + 8, get(w, 464))
        put(w, record + 16, get(w, 472))
        next_token(s, w)
        n = n + 1
        if state_get32(w, 8) != 41:
            expect(s, w, 44)
            if state_get32(w, 8) == 41:
                return fail(w, 68)
    expect(s, w, 41)
    expect(s, w, 10)
    if n == 0 or byte(w, 232) == 2:
        return fail(w, 68)
    # Explicit native scalar exports select an ELF object independently of the
    # ordinary module label. Flat/stdio ABI would be ambiguous for this list.
    store(w, 232, 1)
    put(w, 648, n)
    account_nodes(w, n + 1)
    return 0

def validate_exports(s:readbuf, w:mutbuf) -> u64:
    i = 0
    record = 0
    f = 0
    fb = 0
    j = 0
    if get(w, 640) == 0 or byte(w, 432) == 1:
        return 0
    while i < get(w, 648):
        record = 1010448 + i * 48
        put(w, 456, get(w, record))
        put(w, 464, get(w, record + 8))
        put(w, 472, get(w, record + 16))
        f = lookup_identifier(s, w, 4096 + 240, 320, byte(w, 64))
        if f == byte(w, 64):
            return fail(w, 68)
        put(w, record + 24, f)
        fb = 4096 + f * 320
        if get(w, fb + 184) > 1:
            return fail(w, 68)
        if get(w, fb + 184) == 1:
            if scalar_type(get(w, fb + 32)) == 0:
                return fail(w, 68)
        j = 0
        while j < get(w, fb + 24):
            if scalar_type(get(w, fb + 48 + j * 8)) == 0 or get(w, fb + 48 + j * 8) == 16:
                return fail(w, 68)
            j = j + 1
        i = i + 1
    return 0

def export_loader_hook(s:readbuf, begin:u64, size:u64) -> u64:
    if match(s, begin, size, 5, 500136108641, 0, 0, 0) == 1:
        return 1
    if match(s, begin, size, 6, 109330211561827, 0, 0, 0) == 1:
        return 1
    if match(s, begin, size, 6, 109330211561837, 0, 0, 0) == 1:
        return 1
    if match(s, begin, size, 4, 1701147238, 0, 0, 0) == 1:
        return 1
    if match(s, begin, size, 6, 127979077068141, 0, 0, 0) == 1:
        return 1
    if match(s, begin, size, 6, 133523611411821, 0, 0, 0) == 1:
        return 1
    if match(s, begin, size, 7, 28559193597109613, 0, 0, 0) == 1:
        return 1
    if match(s, begin, size, 5, 499985049951, 0, 0, 0) == 1:
        return 1
    if match(s, begin, size, 5, 452823967327, 0, 0, 0) == 1:
        return 1
    if match(s, begin, size, 14, 8313484862005141343, 104863580184948, 0, 0) == 1:
        return 1
    if match(s, begin, size, 14, 7594862693843165023, 111576429125998, 0, 0) == 1:
        return 1
    if match(s, begin, size, 12, 7018964951538884447, 1701602414, 0, 0) == 1:
        return 1
    if match(s, begin, size, 25, 7450486912199182687, 4849625224053027689, 7809911718920744812, 101) == 1:
        return 1
    if match(s, begin, size, 27, 8243105053453601119, 6085037597357860709, 7013342044712878925, 6646882) == 1:
        return 1
    return 0

def account_nodes(w:mutbuf, amount:u64) -> u64:
    nodes = state_get32(w, 248) + amount
    state_put32(w, 248, nodes)
    if nodes > 262144:
        return fail(w, 58)
    return 0

def check_calls(w:mutbuf) -> u64:
    n = byte(w, 64)
    step = 0
    f = 0
    target = 0
    ready = 0
    pending = 0
    while step < n:
        f = 0
        pending = 0
        while f < n:
            # First scan every row, including already marked rows: malformed
            # targets must never be hidden by caller-supplied readiness bytes.
            # Thereafter this immutable graph cannot gain an invalid target,
            # and readiness only changes from zero to one.
            if step == 0 or get(w, 874752 + f * 8) == 0:
                ready = 1
                target = 0
                while target < 128:
                    if byte(w, 858368 + f * 128 + target) != 0:
                        if target >= n:
                            return fail(w, 55)
                        if get(w, 874752 + target * 8) == 0:
                            ready = 0
                    target = target + 1
                if ready == 1:
                    put(w, 874752 + f * 8, 1)
            if get(w, 874752 + f * 8) == 0:
                pending = pending + 1
            f = f + 1
        if pending == 0:
            return 0
        step = step + 1
    f = 0
    while f < n:
        if get(w, 874752 + f * 8) == 0:
            return fail(w, 56)
        f = f + 1
    return 0
'''


# Closed additions for the finite helper and borrowed v1/v2/v3 profiles.
# These six exact functions are the normal source_program() output of
# 208aaa493ddcb8f29aa8d2e64afe989eec9fd631. The original SUPPORT, constants,
# keyword table and two-argument slot ABI stay unchanged. The evolving general
# selfhost compiler is only the mechanical AST-to-Core author, not this owner's
# parser, effect checker, block-name map or keyword-number source.
EXTENDED_SUPPORT = SUPPORT + r'''
def parse_effects(s:readbuf, w:mutbuf) -> u64:
    mask = 0
    token = state_get32(w, 8)
    failed = state_get32(w, 40)
    while token != 41 and failed == 0:
        flag = 1
        if token != 377:
            if token < 305 or token > 307:
                return fail(w, 65)
            flag = 2 << (token - 305)
        if (mask & flag) != 0:
            return fail(w, 65)
        mask = mask | flag
        account_nodes(w, 1)
        next_token(s, w)
        if state_get32(w, 8) != 41:
            expect(s, w, 44)
            if state_get32(w, 8) == 41:
                return fail(w, 65)
        token = state_get32(w, 8)
        failed = state_get32(w, 40)
    expect(s, w, 41)
    return mask

def require_effects(w:mutbuf, required:u64) -> u64:
    declared = get(w, 4096 + byte(w, 72) * 320 + 176)
    if (declared & required) != required:
        return fail(w, 65)
    return 0

def select_scalar(o:mutbuf, w:mutbuf, n:u64, a:u64, b:u64, at:u64, bt:u64, t:u64) -> u64:
    if n != 3 or at != 5 or scalar_type(bt) != 1 or t != bt or variable(w, get(w, 569344 + 16)) != bt:
        fail(w, 60)
    # Core select(cond, true_value, false_value). Full-width moves preserve
    # the already-normalized scalar slots, including u64/usize high bits.
    load_var(o, w, 2, a, 0)
    load_var(o, w, 1, b, 0)
    load_var(o, w, 0, get(w, 569344 + 16), 0)
    # test rdx, rdx; cmovne rax, rcx
    emit(o, w, 72)
    emit(o, w, 133)
    emit(o, w, 210)
    emit(o, w, 72)
    emit(o, w, 15)
    emit(o, w, 69)
    emit(o, w, 193)
    return 0

def read_block_name(s:readbuf, w:mutbuf, definition:u64) -> u64:
    if byte(w, 32) != 0:
        return fail(w, 48)
    identifier(s, w)
    if state_get32(w, 40) != 0:
        return 0
    count = get(w, 488)
    index = lookup_identifier(s, w, 1004304, 24, count)
    if definition == 1:
        if index != count or count >= 256:
            return fail(w, 11)
        put(w, 1004304 + count * 24, get(w, 456))
        put(w, 1004304 + count * 24 + 8, get(w, 464))
        put(w, 1004304 + count * 24 + 16, get(w, 472))
        put(w, 488, count + 1)
    else:
        if index == count:
            return fail(w, 19)
    next_token(s, w)
    return index

def discover_blocks(s:readbuf, w:mutbuf) -> u64:
    # Lexical name discovery only. Every declaration, instruction and edge is
    # still admitted by the unchanged complete semantic passes afterwards.
    pos = state_get32(w, 0)
    token = state_get32(w, 8)
    value = get(w, 16)
    begin = state_get32(w, 24)
    quoted = byte(w, 32)
    previous = state_get32(w, 120)
    put(w, 488, 0)
    # Opaque line skipping is discovery only, never language admission. The
    # normal parser still validates every byte, opcode and edge afterwards.
    # Avoid lexing all instruction operands an extra time just to find labels.
    first_line = 1
    scan = 0
    while (first_line == 1 or state_get32(w, 8) != 310 or instruction_ahead(s, w) != 0) and state_get32(w, 40) == 0:
        if first_line == 0 and state_get32(w, 8) == 309 and instruction_ahead(s, w) == 0:
            next_token(s, w)
            read_block_name(s, w, 1)
        first_line = 0
        scan = state_get32(w, 0)
        while scan < length(s) and byte(s, scan) != 10:
            scan = scan + 1
        if scan == length(s):
            return fail(w, 46)
        state_put32(w, 0, scan + 1)
        next_token(s, w)
    state_put32(w, 0, pos)
    state_put32(w, 8, token)
    put(w, 16, value)
    state_put32(w, 24, begin)
    store(w, 32, quoted)
    state_put32(w, 120, previous)
    return 0

def instruction_ahead(s:readbuf, w:mutbuf) -> u64:
    # Distinguish contextual keyword SSA names from terminators without
    # consuming a token or speculatively reading past source length.
    pos = state_get32(w, 0)
    while pos < length(s) and byte(s, pos) == 32:
        pos = pos + 1
    if pos < length(s):
        c = byte(s, pos)
        if c == 58 or c == 44:
            return 1
        if state_get32(w, 8) == 95 and c == 61:
            return 2
    return 0
'''
