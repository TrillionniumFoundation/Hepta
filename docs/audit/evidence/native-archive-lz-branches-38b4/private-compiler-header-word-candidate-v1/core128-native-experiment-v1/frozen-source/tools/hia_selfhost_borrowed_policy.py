"""Authoring text for a separate, entirely native borrowed-byte export chain.

The projector copies user bodies without interpreting them. The existing native
compiler remains their semantic authority. The adapter consumes that exact
call's retained function tables and code bytes; no host signature or code writer
is an input to its admission or emission policy.
"""

MAGIC = int.from_bytes(b"HIABABI1", "little")
HEADER = b"hia-asm.v1 hepta.hia.program.v9 selfhost_borrowed_bytes\n"
VERSION_AT = HEADER.index(b"v9") + 1
PROJECTED_HEADER = b"hia-asm.v1 hepta.hia.program.v9 selfhost_elf\n"
PRIVATE_NAME = b"hia_private_borrowed_entry"
DUMMY = (
    b"fn " + PRIVATE_NAME + b"(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)\n"
    b"block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)\n"
    b'  v3:u32 = const() {"value":0}\n'
    b"  ret(v3)\nend\n"
)
PREFIX = PROJECTED_HEADER + DUMMY


COMMON = r'''
def request_layout(s:readbuf, w:mutbuf) -> u64:
    if length(s) < 32 or length(s) > 1048576:
        return 0
    if word_load(s, 0) != @MAGIC@ or word_load(s, 8) != 1:
        return 0
    count = word_load(s, 16)
    size = word_load(s, 24)
    if count == 0 or count > 128:
        return 0
    start = 32 + count * 144
    if start > length(s) or size != length(s) - start or size <= @HEADER_SIZE@:
        return 0
    if source_header(s, start) == 0:
        return 0
    if reserved_identifier(s, start + @HEADER_SIZE@) == 1:
        return 0
    i = 0
    record = 0
    previous = 0
    j = 0
    extent = 0
    size = 0
    while i < count:
        record = 32 + i * 144
        extent = word_load(s, record)
        size = word_load(s, record + 8)
        if extent == 0 or extent > 1048576 or size == 0 or size > 128:
            return 0
        if public_name(s, record + 16, size) == 0:
            return 0
        j = size
        while j < 128:
            if byte(s, record + 16 + j) != 0:
                return 0
            j = j + 1
        previous = 0
        while previous < i:
            j = 32 + previous * 144
            if word_load(s, j + 8) == size and equal_bytes(s, j + 16, record + 16, size) == 1:
                return 0
            previous = previous + 1
        i = i + 1
    return start

def reserved_identifier(s:readbuf, at:u64) -> u64:
    begin = 0
    while at < length(s):
        if is_word(byte(s, at)) == 1:
            begin = at
            while at < length(s) and is_word(byte(s, at)) == 1:
                at = at + 1
            if match(s, begin, at - begin, @PRIVATE_SIZE@, @PRIVATE_WORDS@) == 1:
                return 1
        else:
            at = at + 1
    return 0

def equal_bytes(s:readbuf, first:u64, second:u64, size:u64) -> u64:
    i = 0
    while i < size:
        if byte(s, first + i) != byte(s, second + i):
            return 0
        i = i + 1
    return 1

def public_name(s:readbuf, start:u64, size:u64) -> u64:
    i = 0
    ch = 0
    while i < size:
        ch = byte(s, start + i)
        if (ch < 65 or ch > 90) and (ch < 97 or ch > 122) and ch != 95:
            if i == 0 or ch < 48 or ch > 57:
                return 0
        i = i + 1
    if size >= 6:
        if match(s, start, 6, 6, 104871984914271, 0, 0, 0) == 1:
            return 0
    if export_loader_hook(s, start, size) == 1:
        return 0
    if match(s, start, size, @PRIVATE_SIZE@, @PRIVATE_WORDS@) == 1:
        return 0
    return 1

def source_header(s:readbuf, start:u64) -> u64:
    if match(s, start, @HEADER_LEFT_SIZE@, @HEADER_LEFT_SIZE@, @HEADER_LEFT_WORDS@) == 0:
        return 0
    version = byte(s, start + @VERSION_AT@)
    if version < 54 or version > 57:
        return 0
    if match(s, start + @VERSION_AT@ + 1, @HEADER_RIGHT_SIZE@, @HEADER_RIGHT_SIZE@, @HEADER_RIGHT_WORDS@) == 0:
        return 0
    return 1
'''


PROJECTOR = r'''
def project(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(w) < 1048576 or length(o) > 1048576:
        return 4294967294
    start = request_layout(s, w)
    if start == 0:
        return 4294967295
    size = word_load(s, 24) - @HEADER_SIZE@ + @PREFIX_SIZE@
    if size > 1048576 or size > length(o):
        return 4294967294
    prefix(o)
    store(o, @VERSION_AT@, byte(s, start + @VERSION_AT@))
    at = start + @HEADER_SIZE@
    out = @PREFIX_SIZE@
    while at < length(s):
        store(o, out, byte(s, at))
        at = at + 1
        out = out + 1
    return size
'''


ADAPTER = r'''
def adapt(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(w) != 1048576 or length(o) > 1048576:
        return 4294967294
    if get(w, 40) != 0 or get(w, 64) < 2 or get(w, 64) > 128 or get(w, 232) != 1:
        return 4294967295
    size = get(w, 56)
    if size < 512 or size > length(o):
        return 4294967295
    if get(o, 0) != 282584257676671 or get(o, 16) != 4299030529:
        return 4294967295
    headers = get(o, 40)
    if headers < 64 or headers > size - 384:
        return 4294967295
    text_end = 64 + get(o, headers + 96)
    if text_end < 64 or text_end > headers:
        return 4294967295
    start = request_layout(s, w)
    if start == 0 or prepare_exports(s, w, start, text_end) == 0:
        return 4294967295
    put(w, 640, 1)
    put(w, 648, word_load(s, 16))
    put(w, 48, 1)
    put(w, 56, text_end)
    exports_finish(s, o, w)
    size = get(w, 56)
    if size > length(o):
        return 4294967294
    put(w, 48, 2)
    put(w, 56, text_end)
    exports_finish(s, o, w)
    if get(w, 56) != size:
        return 4294967295
    return size

def prepare_exports(s:readbuf, w:mutbuf, start:u64, text_end:u64) -> u64:
    i = 0
    incoming = 0
    record = 0
    target = 0
    fb = 0
    count = word_load(s, 16)
    while i < count:
        incoming = 32 + i * 144
        target = find_private(s, w, start, incoming + 16, word_load(s, incoming + 8))
        if target == 0:
            return 0
        fb = 4096 + target * 320
        if get(w, fb) < 64 or get(w, fb) >= text_end or public_signature(w, fb) == 0:
            return 0
        record = 1010448 + i * 48
        put(w, record, incoming + 16)
        put(w, record + 8, word_load(s, incoming + 8))
        put(w, record + 16, word_load(s, incoming))
        put(w, record + 24, target)
        i = i + 1
    return 1

def find_private(s:readbuf, w:mutbuf, start:u64, name:u64, size:u64) -> u64:
    f = 1
    fb = 0
    begin = 0
    while f < get(w, 64):
        fb = 4096 + f * 320
        begin = get(w, fb + 240)
        if begin < @PREFIX_SIZE@ or begin - @PREFIX_SIZE@ >= length(s) - start - @HEADER_SIZE@:
            return 0
        begin = start + begin - @PREFIX_DELTA@
        if size == get(w, fb + 248) and size <= length(s) - begin:
            if equal_bytes(s, name, begin, size) == 1:
                return f
        f = f + 1
    return 0

def public_signature(w:mutbuf, fb:u64) -> u64:
    count = get(w, fb + 24)
    if count == 0 or count > 16 or get(w, fb + 184) != 1 or get(w, fb + 32) != 3:
        return 0
    i = 0
    loans = 0
    typ = 0
    while i < count:
        typ = get(w, fb + 48 + i * 8)
        if typ == 0 or typ >= 16 or typ == 8 or typ == 9:
            return 0
        if typ == 6 or typ == 7:
            loans = loans + 1
        i = i + 1
    if loans == 0 or loans > 8:
        return 0
    return 1

def export_wrapper(o:mutbuf, w:mutbuf, record:u64) -> u64:
    fb = 4096 + get(w, record + 24) * 320
    frame_size = (get(w, fb + 24) + 4) * 16
    put(w, record + 32, get(w, 56))
    put(w, 1016, 0)
    emit_bytes(o, w, 3850979413, 4)
    emit_bytes(o, w, 15499592, 3)
    emit4(o, w, frame_size)
    save_arguments(o, w, fb, frame_size)
    range_guards(o, w, fb, frame_size, get(w, record + 16))
    alias_guards(o, w, fb, frame_size)
    mem(o, w, 141, 7, 5, 0 - frame_size)
    mem(o, w, 141, 6, 5, 18446744073709551552)
    emit(o, w, 186)
    emit4(o, w, @CALL_BUDGET@)
    emit(o, w, 232)
    emit4(o, w, get(w, fb) - get(w, 56) - 4)
    mem(o, w, 139, 0, 5, 18446744073709551552)
    normalize(o, w, 3)
    emit_bytes(o, w, 50121, 2)
    reject_blocks(o, w)
    put(w, record + 40, get(w, 56) - get(w, record + 32))
    return 0

def incoming_word(o:mutbuf, w:mutbuf, word:u64) -> u64:
    if word == 0:
        emit_bytes(o, w, 16288072, 3)
    if word == 1:
        emit_bytes(o, w, 15763784, 3)
    if word == 2:
        emit_bytes(o, w, 13666632, 3)
    if word == 3:
        emit_bytes(o, w, 13142344, 3)
    if word == 4:
        emit_bytes(o, w, 12618060, 3)
    if word == 5:
        emit_bytes(o, w, 13142348, 3)
    if word >= 6:
        mem(o, w, 139, 0, 5, 16 + (word - 6) * 8)
    return 0

def save_arguments(o:mutbuf, w:mutbuf, fb:u64, frame_size:u64) -> u64:
    i = 0
    word = 0
    typ = 0
    while i < get(w, fb + 24):
        typ = get(w, fb + 48 + i * 8)
        incoming_word(o, w, word)
        normalize(o, w, typ)
        mem(o, w, 137, 0, 5, 0 - frame_size + i * 16)
        word = word + 1
        if typ == 6 or typ == 7:
            incoming_word(o, w, word)
            mem(o, w, 137, 0, 5, 0 - frame_size + i * 16 + 8)
            word = word + 1
        i = i + 1
    return 0

def guard_branch(o:mutbuf, w:mutbuf, condition:u64, status:u64) -> u64:
    n = get(w, 1016)
    at = owned_branch(o, w, condition)
    put(w, 1024 + n * 16, at)
    put(w, 1032 + n * 16, status)
    put(w, 1016, n + 1)
    return 0

def range_guards(o:mutbuf, w:mutbuf, fb:u64, frame_size:u64, extent:u64) -> u64:
    i = 0
    typ = 0
    slot = 0
    empty = 0
    while i < get(w, fb + 24):
        typ = get(w, fb + 48 + i * 8)
        if typ == 6 or typ == 7:
            slot = 0 - frame_size + i * 16
            mem(o, w, 139, 1, 5, slot + 8)
            emit_bytes(o, w, 47688, 2)
            emit8(o, w, extent)
            emit_bytes(o, w, 13711688, 3)
            guard_branch(o, w, 135, 1)
            mem(o, w, 139, 0, 5, slot)
            emit_bytes(o, w, 13206856, 3)
            empty = owned_branch(o, w, 132)
            emit_bytes(o, w, 12617032, 3)
            guard_branch(o, w, 132, 2)
            emit_bytes(o, w, 13107528, 3)
            guard_branch(o, w, 130, 3)
            owned_patch(o, w, empty)
        i = i + 1
    return 0

def alias_guards(o:mutbuf, w:mutbuf, fb:u64, frame_size:u64) -> u64:
    i = 0
    j = 0
    left = 0
    right = 0
    while i < get(w, fb + 24):
        left = get(w, fb + 48 + i * 8)
        if left == 6 or left == 7:
            j = i + 1
            while j < get(w, fb + 24):
                right = get(w, fb + 48 + j * 8)
                if (right == 6 or right == 7) and (left == 7 or right == 7):
                    alias_pair(o, w, 0 - frame_size + i * 16, 0 - frame_size + j * 16)
                j = j + 1
        i = i + 1
    return 0

def alias_pair(o:mutbuf, w:mutbuf, left:u64, right:u64) -> u64:
    mem(o, w, 139, 1, 5, left + 8)
    emit_bytes(o, w, 13206856, 3)
    a = owned_branch(o, w, 132)
    mem(o, w, 139, 2, 5, right + 8)
    emit_bytes(o, w, 13796680, 3)
    b = owned_branch(o, w, 132)
    mem(o, w, 139, 0, 5, left)
    emit_bytes(o, w, 13107528, 3)
    mem(o, w, 139, 1, 5, right)
    emit_bytes(o, w, 13121864, 3)
    c = owned_branch(o, w, 134)
    emit_bytes(o, w, 13697352, 3)
    mem(o, w, 139, 0, 5, left)
    emit_bytes(o, w, 12663112, 3)
    d = owned_branch(o, w, 134)
    guard_branch(o, w, 0, 4)
    owned_patch(o, w, a)
    owned_patch(o, w, b)
    owned_patch(o, w, c)
    owned_patch(o, w, d)
    return 0

def reject_blocks(o:mutbuf, w:mutbuf) -> u64:
    status = 1
    i = 0
    while status <= 4:
        i = 0
        while i < get(w, 1016):
            if get(w, 1032 + i * 16) == status:
                owned_patch(o, w, get(w, 1024 + i * 16))
            i = i + 1
        emit_bytes(o, w, 47176, 2)
        emit8(o, w, status << 32)
        emit_bytes(o, w, 50121, 2)
        status = status + 1
    return 0
'''


def expanded(text):
    from tools.generate_hia_selfhost import CALL_BUDGET

    def words(raw):
        if len(raw) > 32:
            raise ValueError("literal exceeds the exact existing comparison helper")
        raw = raw.ljust(32, b"\0")
        return ", ".join(str(int.from_bytes(raw[i:i + 8], "little")) for i in range(0, 32, 8))

    values = {
        "MAGIC": MAGIC, "HEADER_SIZE": len(HEADER), "VERSION_AT": VERSION_AT,
        "PREFIX_SIZE": len(PREFIX), "PREFIX_DELTA": len(PREFIX) - len(HEADER),
        "PRIVATE_SIZE": len(PRIVATE_NAME), "PRIVATE_WORDS": words(PRIVATE_NAME),
        "HEADER_LEFT_SIZE": VERSION_AT, "HEADER_LEFT_WORDS": words(HEADER[:VERSION_AT]),
        "HEADER_RIGHT_SIZE": len(HEADER) - VERSION_AT - 1,
        "HEADER_RIGHT_WORDS": words(HEADER[VERSION_AT + 1:]), "CALL_BUDGET": CALL_BUDGET,
    }
    for key, value in values.items():
        text = text.replace("@" + key + "@", str(value))
    if "@" in text:
        raise ValueError("unexpanded borrowed policy constant")
    return text


def projector_source():
    source = expanded(PROJECTOR + COMMON)
    source += "\ndef prefix(o:mutbuf) -> u64:\n"
    for at in range(0, len(PREFIX), 8):
        value = PREFIX[at:at + 8]
        if len(value) == 8:
            source += f"    put(o, {at}, {int.from_bytes(value, 'little')})\n"
        else:
            for offset, byte in enumerate(value):
                source += f"    store(o, {at + offset}, {byte})\n"
    return source + "    return 0\n"


def adapter_source():
    return expanded(ADAPTER + COMMON)
