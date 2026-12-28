"""Author a private three-object static ELF64 linker as ordinary HIA v9."""
import ast
from author import source


TEXT = r'''
def link(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(w) < 4096 or length(o) < 65536:
        return NO_SPACE
    if length(s) < 32:
        return INVALID
    magic = load_word(s, 0)
    if magic != 0x314b4e494c414948 and magic != 0x324b4e494c414948:
        return INVALID
    fill_range(w, 0, 4096, 0)
    store_word(w, 624, choose(magic == 0x324b4e494c414948, 1, 0))
    i = 0
    pos = 32
    while i < 3:
        n = load_word(s, 8 + i * 8)
        if n < 64 or n > length(s) - pos:
            return INVALID
        if check_elf(s, w, i, pos, n) == 0:
            return INVALID
        pos = pos + n
        i = i + 1
    if pos != length(s) or layout(s, w) == 0:
        return INVALID
    used = load_word(w, 600)
    total = load_word(w, 608)
    memory = load_word(w, 616)
    if total > length(o):
        return NO_SPACE
    if bind(s, w) == 0:
        return INVALID
    fill_range(o, 0, total, 0)
    headers(o, used, total, memory)
    j = 0
    while j < 3:
        count = load_word(w, j * 16 + 8)
        k = 1
        while k < count:
            output_at = base(w, j, k)
            if output_at != 0:
                h = section(s, w, j, k)
                if load_word(s, h) >> 32 == 1:
                    input_at = load_word(w, j * 16) + load_word(s, h + 24)
                    copy(s, o, input_at, output_at, load_word(s, h + 32))
            k = k + 1
        j = j + 1
    if apply(s, o, w, 0, 4, 3) == 0 or apply(s, o, w, 0, 6, 5) == 0:
        return INVALID
    if apply(s, o, w, 1, 3, 2) == 0 or apply(s, o, w, 2, 2, 1) == 0:
        return INVALID
    return total

def check_elf(s:readbuf, w:mutbuf, obj:u64, pos:u64, size:u64) -> u64:
    if load_word(s, pos) != 0x10102464c457f or load_word(s, pos + 8) != 0:
        return 0
    if load_word(s, pos + 16) != 0x100b70001 or load_word(s, pos + 24) != 0 or load_word(s, pos + 32) != 0:
        return 0
    n = choose(obj == 0, 9, choose(obj == 1, 11, 7))
    names = choose(obj == 2, 5, 1)
    if load_word(s, pos + 48) != 0x4000000000 or load_word(s, pos + 56) != ((names << 48) | (n << 32) | 0x400000):
        return 0
    off = load_word(s, pos + 40)
    if off < 64 or off > size or (off & 7) != 0 or n * 64 != size - off:
        return 0
    store_word(w, obj * 16, pos)
    store_word(w, obj * 16 + 8, n)
    j = 0
    while j < 64:
        if load_word(s, pos + off + j) != 0:
            return 0
        j = j + 8
    i = 1
    while i < n:
        h = pos + off + i * 64
        kind = load_word(s, h) >> 32
        offset = load_word(s, h + 24)
        extent = load_word(s, h + 32)
        align = load_word(s, h + 48)
        if load_word(s, h + 16) != 0 or offset < 64 or offset > off:
            return 0
        if align == 0 or align > 16 or (align & (align - 1)) != 0 or offset & (align - 1) != 0:
            return 0
        if kind == 8:
            if obj != 1 or i != 5 or extent == 0 or extent > 8388608:
                return 0
        elif extent > off - offset:
            return 0
        if permitted(obj, i, kind, load_word(s, h + 8), extent) == 0:
            return 0
        i = i + 1
    return 1

def permitted(obj:u64, i:u64, kind:u64, flags:u64, size:u64) -> u64:
    if obj == 0:
        if i == 3 or i == 5:
            return choose(kind == 1 and flags == 6 and size >= 4 and (size & 3) == 0, 1, 0)
        if i == 4 or i == 6:
            return choose(kind == 4 and flags == 64, 1, 0)
        if i == 2:
            return choose(kind == 1 and flags == 6 and size == 0, 1, 0)
    elif obj == 1:
        if i == 2 or i == 4:
            return choose(kind == 1 and flags == 6 and size >= 4 and (size & 3) == 0, 1, 0)
        if i == 3:
            return choose(kind == 4 and flags == 64, 1, 0)
        if i == 5:
            return choose(kind == 8 and flags == 3, 1, 0)
        if i == 6:
            return choose(kind == 1 and flags == 50 and size > 0, 1, 0)
        if i == 7:
            return choose(kind == 1 and flags == 48, 1, 0)
        if i == 9:
            return choose(kind == 0x6fff4c03 and flags == 0x80000000, 1, 0)
    else:
        if i == 1:
            return choose(kind == 1 and flags == 6 and size >= 4 and size <= 589824 and (size & 3) == 0, 1, 0)
        if i == 2:
            return choose(kind == 4 and (flags == 64 or flags == 0), 1, 0)
        if i == 5:
            return choose(kind == 3 and flags == 0, 1, 0)
    if i == symtab(obj):
        return choose(kind == 2 and flags == 0 and size >= 24 and size <= 24576, 1, 0)
    if i == strings(obj):
        return choose(kind == 3 and flags == 0 and size > 0, 1, 0)
    return choose(kind == 1 and flags == 0 and size == 0, 1, 0)

def symtab(obj:u64) -> u64:
    return choose(obj == 0, 8, choose(obj == 1, 10, 3))

def strings(obj:u64) -> u64:
    return choose(obj == 2, 4, 1)

def section(s:readbuf, w:mutbuf, obj:u64, idx:u64) -> u64:
    pos = load_word(w, 16 * obj)
    return pos + load_word(s, pos + 40) + idx * 64

def base(w:mutbuf, obj:u64, idx:u64) -> u64:
    return load_word(w, 64 + obj * 128 + idx * 8)

def place(s:readbuf, w:mutbuf, obj:u64, idx:u64, cursor:u64) -> u64:
    start = (cursor + 15) & 0xfffffffffffffff0
    store_word(w, 64 + obj * 128 + idx * 8, start)
    return start + load_word(s, section(s, w, obj, idx) + 32)

def layout(s:readbuf, w:mutbuf) -> u64:
    end = place(s, w, 0, 3, 232)
    end = place(s, w, 0, 5, end)
    end = place(s, w, 1, 2, end)
    end = place(s, w, 1, 4, end)
    end = place(s, w, 1, 6, end)
    end = place(s, w, 2, 1, end)
    limit = (end + 65535) & 0xffffffffffff0000
    bss_end = place(s, w, 1, 5, limit)
    if limit > 1048576 or bss_end - limit > 8388608:
        return 0
    store_word(w, 600, end)
    store_word(w, 608, limit)
    store_word(w, 616, bss_end - limit)
    store_word(w, 512 + 8 * 8, base(w, 2, 1))
    store_word(w, 512 + 9 * 8, end)
    return 1

def name_id(s:readbuf, w:mutbuf, obj:u64, code:u64) -> u64:
    strings_at = section(s, w, obj, strings(obj))
    n = load_word(s, strings_at + 32)
    if code >= n:
        return 0
    p = load_word(w, 16 * obj) + load_word(s, strings_at + 24) + code
    left = n - code
    if obj == 2 and load_word(w, 624) == 1:
        return scalar_name(s, p, left)
    if equal(s, p, left, "_start") == 1:
        return 1
    if equal(s, p, left, "observe_leaf") == 1:
        return 2
    if equal(s, p, left, "observer_main") == 1:
        return 3
    if equal(s, p, left, "observer_context") == 1:
        return 4
    if equal(s, p, left, "abort") == 1:
        return 5
    if equal(s, p, left, "memset") == 1:
        return 6
    if load_word(w, 624) == 0 and equal(s, p, left, "f0") == 1:
        return 7
    if obj == 1 and load_word(w, 624) == 1 and equal(s, p, left, "__hia_scalar") == 1:
        return 7
    if equal(s, p, left, "__hia_begin") == 1:
        return 8
    if equal(s, p, left, "__hia_end") == 1:
        return 9
    if equal(s, p, left, "f2") == 1:
        return 10
    if equal(s, p, left, "f3") == 1:
        return 11
    return 0

def scalar_name(s:readbuf, p:u64, left:u64) -> u64:
    if left < 16 or load_word(s, p) != 0x74726f705f616968 or (load_word(s, p + 8) & 0xffffffffff) != 0x5f656c6261:
        return 0
    i = 13
    while i < left and i < 64:
        c = byte(s, p + i)
        if c == 0:
            return choose(i > 13, 7, 0)
        if c != 95 and (c < 97 or c > 122) and (c < 48 or c > 57):
            return 0
        i = i + 1
    return 0

def same(s:readbuf, at:u64, remaining:u64, n:u64, a:u64, b:u64) -> u64:
    if remaining <= n or byte(s, at + n) != 0:
        return 0
    i = 0
    part = a
    while i < n:
        if i == 8:
            part = b
        if byte(s, at + i) != (part & 255):
            return 0
        part = part >> 8
        i = i + 1
    return 1

def bind(s:readbuf, w:mutbuf) -> u64:
    obj = 0
    while obj < 3:
        h = section(s, w, obj, symtab(obj))
        if load_word(s, h + 40) & 0xffffffff != strings(obj) or load_word(s, h + 56) != 24:
            return 0
        start = load_word(w, 16 * obj) + load_word(s, h + 24)
        n = load_word(s, h + 32)
        at = 24
        while at < n:
            if n - at < 24:
                return 0
            p = start + at
            entry = load_word(s, p)
            sec = entry >> 48
            info = (entry >> 32) & 255
            if sec == 65521 and info == 4:
                if load_word(s, p + 8) != 0 or load_word(s, p + 16) != 0:
                    return 0
            elif sec >= load_word(w, 16 * obj + 8):
                return 0
            if info >= 16:
                key = name_id(s, w, obj, entry & 0xffffffff)
                if key == 0:
                    return 0
                if sec == 0:
                    if info != 16 or load_word(s, p + 8) != 0 or load_word(s, p + 16) != 0:
                        return 0
                elif publish(s, w, obj, key, p, sec, info) == 0:
                    return 0
            elif sec == 0:
                return 0
            at = at + 24
        obj = obj + 1
    i = 1
    while i <= 9:
        if load_word(w, 512 + i * 8) == 0:
            return 0
        i = i + 1
    return choose(load_word(w, 520) == 240, 1, 0)

def publish(s:readbuf, w:mutbuf, obj:u64, key:u64, p:u64, sec:u64, info:u64) -> u64:
    if key <= 2:
        if obj != 0 or sec != choose(key == 1, 3, 5):
            return 0
    elif key <= 6:
        if obj != 1 or (key == 4 and sec != 5) or (key != 4 and sec != 2 and sec != 4):
            return 0
    else:
        if obj != 2 or sec != 1 or key == 8 or key == 9:
            return 0
    if info != choose(key == 4, 17, 18):
        return 0
    extent = load_word(s, section(s, w, obj, sec) + 32)
    off = load_word(s, p + 8)
    size = load_word(s, p + 16)
    if off >= extent or size == 0 or size > extent - off or ((off | size) & 3) != 0:
        return 0
    if key == 7 and load_word(w, 624) == 1 and (off != 0 or size != extent):
        return 0
    if key <= 7:
        dest = 512 + key * 8
        if load_word(w, dest) != 0:
            return 0
        store_word(w, dest, base(w, obj, sec) + off)
    return 1

def resolve(s:readbuf, w:mutbuf, obj:u64, symbol:u64, addend:u64) -> u64:
    if symbol == 0 or symbol >= 1024 or addend > 8388608:
        return 0
    h = section(s, w, obj, symtab(obj))
    if (symbol + 1) * 24 > load_word(s, h + 32):
        return 0
    p = load_word(w, 16 * obj) + load_word(s, h + 24) + symbol * 24
    entry = load_word(s, p)
    sec = entry >> 48
    if sec >= load_word(w, 16 * obj + 8):
        return 0
    if sec == 0:
        key = name_id(s, w, obj, entry & 0xffffffff)
        if key == 0 or key > 9 or addend != 0:
            return 0
        return load_word(w, 512 + 8 * key)
    pos = base(w, obj, sec)
    n = load_word(s, section(s, w, obj, sec) + 32)
    off = load_word(s, p + 8)
    if pos == 0 or off >= n or addend >= n - off:
        return 0
    return pos + off + addend

def apply(s:readbuf, o:mutbuf, w:mutbuf, obj:u64, idx:u64, target:u64) -> u64:
    rel = section(s, w, obj, idx)
    if load_word(s, rel + 56) != 24 or load_word(s, rel + 40) != (symtab(obj) | (target << 32)):
        return 0
    size = load_word(s, section(s, w, obj, target) + 32)
    offset = load_word(w, obj * 16) + load_word(s, rel + 24)
    amount = load_word(s, rel + 32)
    k = 0
    limit = 0
    while k < amount:
        if amount - k < 24:
            return 0
        at = offset + k
        loc = load_word(s, at)
        info = load_word(s, at + 8)
        kind = info & 0xffffffff
        dest = resolve(s, w, obj, info >> 32, load_word(s, at + 16))
        if dest == 0 or loc < limit or loc > size - 4 or (loc & 3) != 0:
            return 0
        if (obj == 2 and kind != 283) or (kind == 283 and dest >= load_word(w, 600)):
            return 0
        if patch(o, base(w, obj, target) + loc, kind, dest) != 1:
            return 0
        limit = loc + 4
        k = k + 24
    return 1

def patch(o:mutbuf, loc:u64, kind:u64, dest:u64) -> u64:
    ins = byte(o, loc) | (byte(o, loc + 1) << 8) | (byte(o, loc + 2) << 16) | (byte(o, loc + 3) << 24)
    result = 0
    if kind == 283:
        if ins != 0x94000000 or (dest & 3) != 0:
            return 0
        result = ins | (((dest - loc) >> 2) & 0x3ffffff)
    elif kind == 275:
        if ins & 0xffffffe0 != 0x90000000:
            return 0
        pages = ((dest >> 12) - (loc >> 12)) & 0x1fffff
        result = ins | ((pages & 3) << 29) | ((pages >> 2) << 5)
    elif kind == 277:
        if ins & 0xfffffc00 != 0x91000000:
            return 0
        result = ins | ((dest & 4095) << 10)
    elif kind == 278:
        if ins & 0xffbffc00 != 0x39000000:
            return 0
        result = ins | ((dest & 4095) << 10)
    elif kind == 286:
        if ins & 0xffbffc00 != 0xf9000000 or dest & 7 != 0:
            return 0
        result = ins | ((dest & 4088) << 7)
    else:
        return 0
    store(o, loc, result)
    store(o, loc + 1, result >> 8)
    store(o, loc + 2, result >> 16)
    store(o, loc + 3, result >> 24)
    return 1

def copy(s:readbuf, o:mutbuf, start:u64, target:u64, n:u64) -> u64:
    i = 0
    while i + 8 <= n:
        store_word(o, target + i, load_word(s, start + i))
        i = i + 8
    while i < n:
        store(o, target + i, byte(s, start + i))
        i = i + 1
    return 0

def headers(o:mutbuf, used:u64, total:u64, memory:u64) -> u64:
    store_word(o, 0, 0x10102464c457f)
    store_word(o, 16, 0x100b70002)
    store_word(o, 24, 0x4000f0)
    store_word(o, 32, 64)
    store_word(o, 48, 0x38004000000000)
    store_word(o, 56, 3)
    segment(o, 64, 5, 0, used, used)
    segment(o, 120, 6, total, 0, memory)
    store_word(o, 176, 0x66474e551)
    store_word(o, 224, 16)
    return 0

def segment(o:mutbuf, at:u64, flags:u64, offset:u64, files:u64, memory:u64) -> u64:
    store_word(o, at, 1 | (flags << 32))
    store_word(o, at + 8, offset)
    store_word(o, at + 16, 4194304 + offset)
    store_word(o, at + 24, 4194304 + offset)
    store_word(o, at + 32, files)
    store_word(o, at + 40, memory)
    store_word(o, at + 48, 65536)
    return 0
'''


def assembly():
    class Words(ast.NodeTransformer):
        def visit_Call(self, node):
            if node.func.id == "equal":
                blob = node.args[3].value.encode()
                if not 0 < len(blob) <= 16:
                    raise ValueError("name extent")
                parts = [int.from_bytes(blob[i:i+8], "little") for i in range(0, 16, 8)]
                node.func.id = "same"
                node.args[3:] = [ast.Constant(n) for n in (len(blob), *parts)]
            return self.generic_visit(node)

    text = ast.unparse(ast.fix_missing_locations(Words().visit(ast.parse(TEXT))))
    return source(text=text, module="native64_static")
