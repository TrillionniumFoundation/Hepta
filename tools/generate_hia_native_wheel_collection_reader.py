"""HIA streaming HIASET01 admission used only by the native wheel owner.

All extents, names, modes, global ordering, volume and member SHA256 values are
checked against the same sealed package FD. Only the twenty executable roles
needed by the original dispatcher qualification are materialized as sealed FDs.
The complete manifest remains available for the final receipt and writer.
"""

SOURCE = r'''def wheel_package(s:readbuf, o:mutbuf, w:mutbuf, phase:u64, r:u64) -> u32:
    if phase >= 7020 and phase < 7060:
        return wheel_members(s, o, w, phase, r)
    if phase >= 7060:
        return wheel_selected(s, o, w, phase, r)
    if phase == 7000:
        return call(o, w, 7001, 5, get(w, W_ORIGINAL), W_STAT, 0, 0, 0, 0, 12)
    if phase == 7001:
        if getn(w, W_STAT + 24, 4) & 61440 != 32768 or get(w, W_STAT + 48) != get(w, W_SIZE):
            return finish(o, w, 65)
        return hash_view(o, w, get(w, W_ORIGINAL), 0, get(w, W_SIZE), 7002)
    if phase == 7002:
        if same_input(s, w, length(s) - 48, 4096, 32) == 0:
            return finish(o, w, 65)
        return call(o, w, 7003, 5, get(w, W_ORIGINAL), 1200, 0, 0, 0, 0, 12)
    if phase == 7003:
        if wheel_same_stat(w, W_STAT, 1200) == 0:
            return finish(o, w, 65)
        return call(o, w, 7004, 5, get(w, W_PACKAGE), 1200, 0, 0, 0, 0, 12)
    if phase == 7004:
        if getn(w, 1224, 4) & 61440 != 32768 or get(w, 1248) != get(w, W_SIZE):
            return finish(o, w, 65)
        if same(w, W_STAT, 1200, 16) == 1:
            return finish(o, w, 65)
        return call(o, w, 7005, 72, get(w, W_PACKAGE), 1034, 0, 0, 0, 0, 0)
    if phase == 7005:
        if r & 15 != 15:
            return finish(o, w, 65)
        return hash_view(o, w, get(w, W_PACKAGE), 0, get(w, W_SIZE), 7006)
    if phase == 7006:
        if same_input(s, w, length(s) - 48, 4096, 32) == 0:
            return finish(o, w, 65)
        return reading(o, w, get(w, W_PACKAGE), W_MANIFEST, 64, 0, 7007)
    if phase == 7007:
        if get(w, W_MANIFEST) != MAGIC_SET or get(w, W_MANIFEST + 8) != 1 or get(w, W_MANIFEST + 56) != 0:
            return finish(o, w, 65)
        volumes = get(w, W_MANIFEST + 16)
        count = get(w, W_MANIFEST + 24)
        size = get(w, W_MANIFEST + 32)
        if volumes == 0 or volumes > 4 or count == 0 or count > 384:
            return finish(o, w, 65)
        if get(w, W_MANIFEST + 40) != get(w, W_SIZE) or size > 131072 or size > get(w, W_SIZE):
            return finish(o, w, 65)
        if size < 64 + volumes * 64 + count * 73:
            return finish(o, w, 65)
        put(w, W_VOLUMES, volumes)
        put(w, W_COUNT, count)
        put(w, W_MANIFEST_SIZE, size)
        put(w, W_DECLARED_PAYLOAD, get(w, W_MANIFEST + 48))
        return reading(o, w, get(w, W_PACKAGE), W_MANIFEST, size, 0, 7008)
    if phase == 7008:
        put(w, W_VOLUME, 0)
        put(w, W_GLOBAL, 0)
        put(w, W_TOTAL_PAYLOAD, 0)
        put(w, W_ROLE_MASK, 0)
        put(w, W_META, 64 + get(w, W_VOLUMES) * 64)
        put(w, W_VOLUME_OFFSET, get(w, W_MANIFEST_SIZE))
        return resume(s, o, w, 7010)
    if phase == 7010:
        if get(w, W_VOLUME) == get(w, W_VOLUMES):
            if get(w, W_GLOBAL) != get(w, W_COUNT) or get(w, W_META) != get(w, W_MANIFEST_SIZE):
                return finish(o, w, 65)
            if get(w, W_VOLUME_OFFSET) != get(w, W_SIZE) or get(w, W_TOTAL_PAYLOAD) != get(w, W_DECLARED_PAYLOAD):
                return finish(o, w, 65)
            if get(w, W_ROLE_MASK) != W_REQUIRED_MASK or get(w, 1599904) != N_REQUIRED:
                return finish(o, w, 65)
            return resume(s, o, w, 7110)
        row = W_MANIFEST + 64 + get(w, W_VOLUME) * 64
        size = get(w, row + 8)
        count = get(w, row + 24)
        if get(w, row) != get(w, W_VOLUME_OFFSET) or get(w, row + 16) != get(w, W_GLOBAL):
            return finish(o, w, 65)
        if size < 24 or size > 268435456 or size > get(w, W_SIZE) - get(w, W_VOLUME_OFFSET):
            return finish(o, w, 65)
        if count == 0 or count > 384 or count > get(w, W_COUNT) - get(w, W_GLOBAL):
            return finish(o, w, 65)
        put(w, W_VOLUME_SIZE, size)
        put(w, W_VOLUME_MEMBERS, count)
        return reading(o, w, get(w, W_PACKAGE), W_RECORD, 24, get(w, W_VOLUME_OFFSET), 7011)
    if phase == 7011:
        extended = get(w, W_VOLUME_MEMBERS) > 256 or get(w, W_VOLUME_SIZE) > 134217728
        if get(w, W_RECORD) != choose(extended, MAGIC_REL02, MAGIC_REL01):
            return finish(o, w, 65)
        if get(w, W_RECORD + 8) != get(w, W_VOLUME_MEMBERS) or get(w, W_RECORD + 16) != 0:
            return finish(o, w, 65)
        put(w, W_VOLUME_SEEN, 0)
        put(w, W_CURSOR, 24)
        return resume(s, o, w, 7020)
    if phase == 7012:
        row = W_MANIFEST + 64 + get(w, W_VOLUME) * 64
        if same(w, row + 32, 4096, 32) == 0:
            return finish(o, w, 65)
        put(w, W_VOLUME_OFFSET, get(w, W_VOLUME_OFFSET) + get(w, W_VOLUME_SIZE))
        put(w, W_VOLUME, get(w, W_VOLUME) + 1)
        return resume(s, o, w, 7010)
    return finish(o, w, 65)

def wheel_members(s:readbuf, o:mutbuf, w:mutbuf, phase:u64, r:u64) -> u32:
    if phase == 7020:
        if get(w, W_VOLUME_SEEN) == get(w, W_VOLUME_MEMBERS):
            if get(w, W_CURSOR) != get(w, W_VOLUME_SIZE):
                return finish(o, w, 65)
            return hash_view(o, w, get(w, W_PACKAGE), get(w, W_VOLUME_OFFSET), get(w, W_VOLUME_SIZE), 7012)
        if get(w, W_CURSOR) > get(w, W_VOLUME_SIZE) or get(w, W_VOLUME_SIZE) - get(w, W_CURSOR) < 24:
            return finish(o, w, 65)
        return reading(o, w, get(w, W_PACKAGE), W_RECORD, 24, get(w, W_VOLUME_OFFSET) + get(w, W_CURSOR), 7021)
    if phase == 7021:
        n = get(w, W_RECORD)
        mode = get(w, W_RECORD + 8)
        size = get(w, W_RECORD + 16)
        if n == 0 or n > 127 or n > get(w, W_VOLUME_SIZE) - get(w, W_CURSOR) - 24:
            return finish(o, w, 65)
        if mode != 256 and mode != 320:
            return finish(o, w, 65)
        data = get(w, W_CURSOR) + 24 + n
        if size > get(w, W_VOLUME_SIZE) - data:
            return finish(o, w, 65)
        meta = get(w, W_META)
        if meta > get(w, W_MANIFEST_SIZE) or get(w, W_MANIFEST_SIZE) - meta < 72 + n:
            return finish(o, w, 65)
        row = W_MANIFEST + meta
        if get(w, row) != n or get(w, row + 8) != mode or get(w, row + 16) != size:
            return finish(o, w, 65)
        if get(w, row + 24) != get(w, W_VOLUME) or get(w, row + 32) != data:
            return finish(o, w, 65)
        if wheel_name(w, row + 72, n) == 0:
            return finish(o, w, 65)
        if get(w, W_GLOBAL) != 0 and wheel_ordered(w, get(w, W_PREVIOUS) + 72, get(w, get(w, W_PREVIOUS)), row + 72, n) == 0:
            return finish(o, w, 65)
        put(w, W_CURRENT_ROW, row)
        put(w, W_NAME_SIZE, n)
        put(w, W_MEMBER_SIZE, size)
        put(w, W_MEMBER_MODE, mode)
        put(w, W_MEMBER_OFFSET, get(w, W_VOLUME_OFFSET) + data)
        put(w, W_CURSOR, data + size)
        return reading(o, w, get(w, W_PACKAGE), W_RECORD + 24, n, get(w, W_VOLUME_OFFSET) + data - n, 7022)
    if phase == 7022:
        row = get(w, W_CURRENT_ROW)
        if same(w, row + 72, W_RECORD + 24, get(w, W_NAME_SIZE)) == 0:
            return finish(o, w, 65)
        return hash_view(o, w, get(w, W_PACKAGE), get(w, W_MEMBER_OFFSET), get(w, W_MEMBER_SIZE), 7023)
    if phase == 7023:
        row = get(w, W_CURRENT_ROW)
        if same(w, row + 40, 4096, 32) == 0:
            return finish(o, w, 65)
        size = get(w, W_MEMBER_SIZE)
        if get(w, W_TOTAL_PAYLOAD) > W_SET_LIMIT or size > W_SET_LIMIT - get(w, W_TOTAL_PAYLOAD):
            return finish(o, w, 65)
        put(w, W_TOTAL_PAYLOAD, get(w, W_TOTAL_PAYLOAD) + size)
        required = wheel_role(w, row + 72, get(w, W_NAME_SIZE))
        put(w, W_SELECTED, required)
        if required == 0:
            return resume(s, o, w, 7070)
        if get(w, W_MEMBER_MODE) != 320 or size < 176 or size > 67108864:
            return finish(o, w, 65)
        if get(w, W_ROLE_MASK) & (1 << (required - 1)) != 0:
            return finish(o, w, 65)
        return reading(o, w, get(w, W_PACKAGE), W_RECORD, 7, get(w, W_MEMBER_OFFSET), 7060)
    return finish(o, w, 65)

def wheel_selected(s:readbuf, o:mutbuf, w:mutbuf, phase:u64, r:u64) -> u32:
    if phase == 7060:
        if getn(w, W_RECORD, 7) != 282584257676671:
            return finish(o, w, 65)
        return extract_view(o, w, get(w, W_PACKAGE), get(w, W_MEMBER_OFFSET), get(w, W_MEMBER_SIZE), 7061)
    if phase == 7061:
        if get(w, 1599904) >= N_REQUIRED:
            return finish(o, w, 65)
        row = 1600000 + get(w, 1599904) * 160
        put(w, row, get(w, 144))
        put(w, row + 8, get(w, 152))
        put(w, row + 16, get(w, W_NAME_SIZE))
        copyw(w, row + 32, get(w, W_CURRENT_ROW) + 72, get(w, W_NAME_SIZE))
        put(w, 1599904, get(w, 1599904) + 1)
        put(w, W_ROLE_MASK, get(w, W_ROLE_MASK) | (1 << (get(w, W_SELECTED) - 1)))
        return call(o, w, 7070, 91, get(w, 144), 320, 0, 0, 0, 0, 0)
    if phase == 7070:
        put(w, W_PREVIOUS, get(w, W_CURRENT_ROW))
        put(w, W_META, get(w, W_META) + 72 + get(w, W_NAME_SIZE))
        put(w, W_VOLUME_SEEN, get(w, W_VOLUME_SEEN) + 1)
        put(w, W_GLOBAL, get(w, W_GLOBAL) + 1)
        return resume(s, o, w, 7020)
    return finish(o, w, 65)

def wheel_same_stat(w:mutbuf, a:u64, b:u64) -> u64:
    if same(w, a, b, 40) == 0 or same(w, a + 48, b + 48, 8) == 0:
        return 0
    return same(w, a + 88, b + 88, 32)

def wheel_name(w:mutbuf, at:u64, n:u64) -> u64:
    i = 0
    while i < n:
        ch = byte(w, at + i)
        if (ch < 48 or ch > 57) and (ch < 65 or ch > 90) and (ch < 97 or ch > 122):
            if i == 0 or (ch != 46 and ch != 95 and ch != 45):
                return 0
        i = i + 1
    return 1

def wheel_ordered(w:mutbuf, a:u64, an:u64, b:u64, bn:u64) -> u64:
    i = 0
    while i < an and i < bn:
        if byte(w, a + i) < byte(w, b + i):
            return 1
        if byte(w, a + i) > byte(w, b + i):
            return 0
        i = i + 1
    return choose(an < bn, 1, 0)

def wheel_role(w:mutbuf, name:u64, n:u64) -> u64:
    i = 0
    while i < N_REQUIRED:
        row = C_REQUIRED + i * 16
        if get(w, row + 8) == n and same(w, get(w, row), name, n) == 1:
            return i + 1
        i = i + 1
    return 0
'''
