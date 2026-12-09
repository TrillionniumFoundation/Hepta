def advance(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(o) != 128 or length(w) != 4194304:
        return 0
    p = get(w, 0)
    r = get(w, 8)
    if p < 20:
        return admission(s, o, w, p, r)
    if p < 100:
        return copying(s, o, w, p, r)
    if p < 200:
        return child(s, o, w, p, r)
    if p < 300:
        return watching(s, o, w, p, r)
    return publishing(s, o, w, p, r)

def admission(s:readbuf, o:mutbuf, w:mutbuf, p:u64, r:u64) -> u32:
    if p == 0:
        if admit(s) == 0:
            return finish(o, w, 65)
        constants(w)
        return call(o, w, 1, 39, 0, 0, 0, 0, 0, 0, 0)
    if p != 4 and p != 5 and get(w, 24) != 0:
        return finish(o, w, 74)
    if p == 1:
        if r != uint(s, 8):
            return finish(o, w, 65)
        put(w, 40, r)
        return call(o, w, 2, 20, 0, 0, 0, 0, 0, 0, 0)
    if p == 2:
        if r < 2 or r > 2147483647:
            return finish(o, w, 65)
        put(w, 32, r)
        return call(o, w, 3, 24, 0, 0, 0, 0, 0, 0, 0)
    if p == 3:
        put(w, 48, r)
        return call(o, w, 4, 18446744073709551527, 512, 0, 0, 0, 0, 0, 3)
    if p == 4:
        if r != 0 or getn(w, 512, 4) == 0 or getn(w, 516, 4) == 0:
            return finish(o, w, 74)
        put(w, 160, getn(w, 512, 4))
        put(w, 168, getn(w, 516, 4))
        put(w, 176, duration(w, uint(s, 16)))
        put(w, 184, duration(w, 3))
        if get(w, 176) == 0 or get(w, 184) == 0:
            return finish(o, w, 65)
        return clock(o, w, 5)
    if p == 5:
        if r > 18446744073709551615 - get(w, 176):
            return finish(o, w, 65)
        put(w, 120, r)
        put(w, 128, r + get(w, 176))
        put(w, 336, r)
        put(w, 192, 0)
        return call(o, w, 6, 339, uint(s, 24), 2048, 0, 0, 0, 0, 12)
    if p == 6:
        index = get(w, 192)
        if r != 0 or validate_stat(s, w, index) == 0:
            return finish(o, w, 65)
        copy(w, 2048, 4096 + index * 160, 144)
        return call(o, w, 7, 92, uint(s, 24 + index * 8), 3, 0, 0, 0, 0, 0)
    if p == 7:
        index = get(w, 192)
        if r & 12 != 0:
            return finish(o, w, 65)
        wanted = 0
        if index >= 2 and index <= 4:
            wanted = 2
        if r & 3 != wanted:
            return finish(o, w, 65)
        index = index + 1
        put(w, 192, index)
        if index < 6:
            return call(o, w, 6, 339, uint(s, 24 + index * 8), 2048, 0, 0, 0, 0, 12)
        put(w, 200, 0)
        return set_limit(o, w)
    if p == 8:
        if r != 0:
            return finish(o, w, 74)
        return call(o, w, 9, 194, limit_resource(get(w, 200)), 528, 0, 0, 0, 0, 12)
    if p == 9:
        value = limit_value(get(w, 200))
        if r != 0 or get(w, 528) != value or get(w, 536) != value:
            return finish(o, w, 74)
        index = get(w, 200) + 1
        put(w, 200, index)
        if index < 4:
            return set_limit(o, w)
        put(w, 576, 16386)
        return call(o, w, 10, 48, 1, 576, 584, 0, 0, 0, 60)
    if p == 10:
        if r != 0:
            return finish(o, w, 74)
        return call(o, w, 11, 362, 0, 0, 0, 0, 0, 0, 0)
    if p == 11:
        if r < 3 or r >= 32:
            return finish(o, w, 74)
        put(w, 272, r)
        event(w, 8192, 2, 65530, 0)
        event(w, 8224, 15, 65530, 0)
        event(w, 8256, get(w, 40), 65531, 2147483648)
        put(w, 592, 0)
        put(w, 600, 0)
        return call(o, w, 12, 363, r, 8192, 3, 0, 0, 592, 3084)
    if p == 12:
        if r != 0:
            return finish(o, w, 74)
        return call(o, w, 13, 39, 0, 0, 0, 0, 0, 0, 0)
    if p == 13:
        if r != get(w, 40):
            return finish(o, w, 65)
        return call(o, w, 14, 13, uint(s, 64), 0, 0, 0, 0, 0, 0)
    if p == 14:
        if r != 0:
            return finish(o, w, 74)
        return read_start(s, o, w, 0)
    return finish(o, w, 65)

def admit(s:readbuf) -> u64:
    if length(s) != 192 or uint(s, 0) != MAGIC_REQUEST:
        return 0
    seconds = uint(s, 16)
    if seconds != 15 and seconds != 20 and seconds != 180:
        return 0
    if uint(s, 8) < 2 or uint(s, 8) > 2147483647:
        return 0
    if uint(s, 72) != 1 or uint(s, 80) == 0 or uint(s, 80) > 1048576 or uint(s, 88) > 1048576:
        return 0
    if uint(s, 96) != 16777216 or uint(s, 104) != 0 or uint(s, 112) != 0 or uint(s, 120) != 0:
        return 0
    i = 0
    while i < 6:
        fd = uint(s, 24 + i * 8)
        if fd < 3 or fd >= 32:
            return 0
        j = 0
        while j < i:
            if fd == uint(s, 24 + j * 8):
                return 0
            j = j + 1
        i = i + 1
    return allowed_target(s)

def validate_stat(s:readbuf, w:mutbuf, index:u64) -> u64:
    mode = getn(w, 2052, 2)
    if getn(w, 2064, 4) != get(w, 48) or mode & 63 != 0:
        return 0
    if index == 5:
        if mode & 61440 != 16384 or mode & 448 != 448:
            return 0
    else:
        if mode & 61440 != 32768 or getn(w, 2054, 2) != 1:
            return 0
        expected = 0
        if index == 0:
            expected = uint(s, 80)
        if index == 1:
            expected = uint(s, 88)
        if get(w, 2144) != expected:
            return 0
    j = 0
    while j < index:
        if getn(w, 2048, 4) == getn(w, 4096 + j * 160, 4) and get(w, 2056) == get(w, 4104 + j * 160):
            return 0
        j = j + 1
    return 1

def set_limit(o:mutbuf, w:mutbuf) -> u32:
    value = limit_value(get(w, 200))
    put(w, 528, value)
    put(w, 536, value)
    return call(o, w, 8, 195, limit_resource(get(w, 200)), 528, 0, 0, 0, 0, 12)

def limit_resource(index:u64) -> u64:
    if index == 0:
        return 0
    if index == 1:
        return 1
    if index == 2:
        return 8
    return 4

def limit_value(index:u64) -> u64:
    if index == 0:
        return 10
    if index == 1:
        return 16777216
    if index == 2:
        return 32
    return 0

def duration(w:mutbuf, seconds:u64) -> u64:
    numerator = get(w, 160)
    denominator = get(w, 168)
    ns = seconds * 1000000000
    q = divide(ns, numerator)
    rem = ns - q * numerator
    tail = divide(rem * denominator + numerator - 1, numerator)
    if q > divide(18446744073709551615 - tail, denominator):
        return 0
    return q * denominator + tail

def read_start(s:readbuf, o:mutbuf, w:mutbuf, mode:u64) -> u32:
    put(w, 192, mode)
    put(w, 232, 0)
    return call(o, w, 20, 199, data_fd(s, w), 0, 0, 0, 0, 0, 0)

def data_fd(s:readbuf, w:mutbuf) -> u64:
    mode = get(w, 192)
    if mode == 3:
        return get(w, 296)
    if mode == 4:
        return get(w, 304)
    return uint(s, 24 + mode * 8)

def data_size(s:readbuf, w:mutbuf) -> u64:
    mode = get(w, 192)
    if mode == 0 or mode == 3:
        return uint(s, 80)
    if mode == 1 or mode == 4:
        return uint(s, 88)
    return get(w, 248)

def read_more(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    at = get(w, 232)
    return call(o, w, 21, 3, data_fd(s, w), 1048576 + at, data_size(s, w) - at + 1, 0, 0, 0, 12)

def copying(s:readbuf, o:mutbuf, w:mutbuf, p:u64, r:u64) -> u32:
    if p == 21 and get(w, 24) != 0 and r == 4:
        return read_more(s, o, w)
    if p == 24 and get(w, 24) != 0 and r == 4:
        return write_more(s, o, w)
    if p == 36:
        if get(w, 24) != 1 or r != 10:
            return finish(o, w, 65)
        put(w, 112, 1)
        return clock(o, w, 37)
    if p != 37 and get(w, 24) != 0:
        if p >= 40 and p <= 42:
            put(w, 104, p)
            return cleanup_start(o, w)
        return finish(o, w, 74)
    if p == 20:
        if r != 0:
            return finish(o, w, 74)
        return read_more(s, o, w)
    if p == 21:
        at = get(w, 232)
        size = data_size(s, w)
        if r > size - at:
            return finish(o, w, 65)
        if r != 0:
            put(w, 232, at + r)
            return read_more(s, o, w)
        if at != size:
            return finish(o, w, 65)
        mode = get(w, 192)
        slot = mode
        if mode >= 3:
            slot = mode - 3
        if hash_blob(w, 1048576, size, 9000 + slot * 32) != 32:
            return finish(o, w, 74)
        if mode != 2 and same_digest(s, w, 128 + slot * 32, 9000 + slot * 32) == 0:
            return finish(o, w, 65)
        return call(o, w, 22, 339, data_fd(s, w), 2048, 0, 0, 0, 0, 12)
    if p == 22:
        mode = get(w, 192)
        if r != 0:
            return finish(o, w, 74)
        if mode < 3:
            if same_stat(w, 2048, 4096 + mode * 160) == 0:
                return finish(o, w, 65)
        else:
            if get(w, 2144) != data_size(s, w) or getn(w, 2054, 2) != 1 or getn(w, 2064, 4) != get(w, 48):
                return finish(o, w, 65)
            wanted = 33024
            if mode == 3:
                wanted = 33088
            if getn(w, 2052, 2) != wanted:
                return finish(o, w, 65)
        if mode == 2:
            return clock(o, w, 300)
        if mode >= 3:
            return call(o, w, 34, 6, get(w, 288), 0, 0, 0, 0, 0, 0)
        return call(o, w, 23, 5, 65536 + mode * 16, 16780034, 384, 0, 0, 0, 3)
    if p == 23:
        if r < 3 or r >= 32:
            return finish(o, w, 74)
        put(w, 288, r)
        put(w, 240, 0)
        if data_size(s, w) != 0:
            return write_more(s, o, w)
        return copy_permissions(o, w)
    if p == 24:
        at = get(w, 240)
        size = data_size(s, w)
        if r == 0 or r > size - at:
            return finish(o, w, 74)
        put(w, 240, at + r)
        if at + r < size:
            return write_more(s, o, w)
        return copy_permissions(o, w)
    if p == 25:
        if r != 0:
            return finish(o, w, 74)
        return call(o, w, 26, 95, get(w, 288), 0, 0, 0, 0, 0, 0)
    if p == 26:
        if r != 0:
            return finish(o, w, 74)
        return call(o, w, 27, 5, 65536 + get(w, 192) * 16, 16777472, 0, 0, 0, 0, 3)
    if p == 27:
        if r < 3 or r >= 32:
            return finish(o, w, 74)
        mode = get(w, 192)
        put(w, 296 + mode * 8, r)
        return read_start(s, o, w, mode + 3)
    if p == 34:
        if r != 0:
            return finish(o, w, 74)
        if get(w, 192) == 3:
            put(w, 384, 1)
            return read_start(s, o, w, 1)
        return call(o, w, 35, 10, 65552, 0, 0, 0, 0, 0, 3)
    if p == 35:
        if r != 0:
            return finish(o, w, 74)
        put(w, 376, 1)
        return call(o, w, 43, 199, get(w, 304), 0, 0, 0, 0, 0, 0)
    if p == 43:
        if r != 0:
            return finish(o, w, 74)
        clear(w, 640, 8)
        return call(o, w, 36, 7, 18446744073709551615, 640, 1, 0, 0, 0, 12)
    if p == 37:
        if r < get(w, 336):
            return finish(o, w, 74)
        put(w, 336, r)
        if r >= get(w, 128):
            put(w, 96, 1)
            return clock(o, w, 300)
        put(w, 600, 0)
        return call(o, w, 38, 363, get(w, 272), 0, 0, 8320, 4, 592, 3264)
    if p == 38:
        if r != 0:
            put(w, 104, 38)
            return clock(o, w, 300)
        return call(o, w, 39, 2, 0, 0, 0, 0, 0, 0, 0)
    if p == 39:
        if get(w, 16) != 0:
            return call(o, w, 100, 39, 0, 0, 0, 0, 0, 0, 0)
        if r < 2 or r > 2147483647:
            return finish(o, w, 74)
        put(w, 56, r)
        put(w, 112, 0)
        return call(o, w, 40, 336, 2, r, 3, 0, 1024, 136, 768)
    if p == 40:
        if r != 136 or getn(w, 1036, 4) != get(w, 56) or getn(w, 1040, 4) != get(w, 32) or get(w, 1144) == 0:
            put(w, 104, 40)
            return cleanup_start(o, w)
        put(w, 64, get(w, 1144))
        put(w, 72, get(w, 1152))
        clear(w, 16384, 64)
        put(w, 16384, MAGIC_EVENT)
        put(w, 16392, 1)
        put(w, 16400, get(w, 56))
        put(w, 16408, get(w, 64))
        put(w, 16416, get(w, 72))
        put(w, 16424, get(w, 32))
        put(w, 16432, get(w, 336))
        put(w, 232, 0)
        return birth_write(s, o, w)
    if p == 41:
        at = get(w, 232)
        if r == 0 or r > 64 - at:
            put(w, 104, 41)
            return cleanup_start(o, w)
        put(w, 232, at + r)
        if at + r < 64:
            return birth_write(s, o, w)
        put(w, 352, 1)
        return call(o, w, 42, 95, uint(s, 56), 0, 0, 0, 0, 0, 0)
    if p == 42:
        if r != 0:
            put(w, 104, 42)
            return cleanup_start(o, w)
        return wait_child(o, w, 200)
    return finish(o, w, 65)

def birth_write(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    at = get(w, 232)
    return call(o, w, 41, 4, uint(s, 56), 16384 + at, 64 - at, 0, 0, 0, 12)

def copy_permissions(o:mutbuf, w:mutbuf) -> u32:
    mode = 256
    if get(w, 192) == 0:
        mode = 320
    return call(o, w, 25, 124, get(w, 288), mode, 0, 0, 0, 0, 0)

def write_more(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    at = get(w, 240)
    return call(o, w, 24, 4, get(w, 288), 1048576 + at, data_size(s, w) - at, 0, 0, 0, 12)

def child(s:readbuf, o:mutbuf, w:mutbuf, p:u64, r:u64) -> u32:
    if get(w, 24) != 0 and (p != 104 or r != 9):
        return finish(o, w, 127)
    if p == 100:
        if r != get(w, 32):
            return finish(o, w, 127)
        return call(o, w, 101, 90, get(w, 304), 0, 0, 0, 0, 0, 0)
    if p == 101:
        if r != 0:
            return finish(o, w, 127)
        return call(o, w, 102, 90, uint(s, 40), 1, 0, 0, 0, 0, 0)
    if p == 102:
        if r != 1:
            return finish(o, w, 127)
        return call(o, w, 103, 90, uint(s, 48), 2, 0, 0, 0, 0, 0)
    if p == 103:
        if r != 2:
            return finish(o, w, 127)
        put(w, 264, 3)
        return call(o, w, 104, 6, 3, 0, 0, 0, 0, 0, 0)
    if p == 104:
        at = get(w, 264) + 1
        put(w, 264, at)
        if at < 32:
            return call(o, w, 104, 6, at, 0, 0, 0, 0, 0, 0)
        put(w, 7168, 65536)
        put(w, 7176, 18446744073709551615)
        put(w, 7184, 18446744073709551615)
        put(w, 0, 105)
        put(o, 0, 7168)
        put(o, 8, 3)
        put(o, 16, 7232)
        return 2
    if p == 105:
        return call(o, w, 106, 48, 3, 584, 0, 0, 0, 0, 12)
    if p == 106:
        if r != 0:
            return finish(o, w, 127)
        return call(o, w, 107, 59, 65536, 7232, 7248, 0, 0, 0, 63)
    return finish(o, w, 127)

def wait_child(o:mutbuf, w:mutbuf, phase:u64) -> u32:
    clear(w, 640, 8)
    return call(o, w, phase, 7, get(w, 56), 640, 1, 0, 0, 0, 12)

def cleanup_start(o:mutbuf, w:mutbuf) -> u32:
    return clock(o, w, 220)

def watching(s:readbuf, o:mutbuf, w:mutbuf, p:u64, r:u64) -> u32:
    if p == 200 or p == 223:
        if get(w, 24) != 0:
            if r == 4:
                return wait_child(o, w, p)
            put(w, 104, p)
            return clock(o, w, 300)
        if r == get(w, 56):
            put(w, 80, getn(w, 640, 4))
            put(w, 88, 1)
            if p == 200:
                return cleanup_start(o, w)
            return no_children(o, w)
        if r != 0:
            put(w, 104, p)
            return cleanup_start(o, w)
        if p == 200:
            return clock(o, w, 201)
        return clock(o, w, 224)
    if p == 201:
        if r < get(w, 336):
            put(w, 104, 201)
            return cleanup_start(o, w)
        put(w, 336, r)
        if r >= get(w, 128):
            put(w, 96, 1)
            return cleanup_start(o, w)
        put(w, 600, 10000000)
        return call(o, w, 202, 363, get(w, 272), 0, 0, 8320, 4, 592, 3264)
    if p == 202:
        if get(w, 24) != 0:
            if r == 4:
                return wait_child(o, w, 200)
            put(w, 104, 202)
            return cleanup_start(o, w)
        if r == 0:
            return wait_child(o, w, 200)
        if r > 4:
            put(w, 104, 202)
            return cleanup_start(o, w)
        i = 0
        while i < r:
            at = 8320 + i * 32
            ident = get(w, at)
            filt = getn(w, at + 8, 2)
            flags = getn(w, at + 10, 2)
            if flags & 16384 != 0:
                put(w, 104, 202)
            elif filt == 65530 and (ident == 2 or ident == 15):
                put(w, 312, ident)
            elif filt == 65531 and ident == get(w, 40) and getn(w, at + 12, 4) & 2147483648 != 0:
                put(w, 320, 1)
            else:
                put(w, 104, 202)
            i = i + 1
        return cleanup_start(o, w)
    if p == 220:
        put(w, 136, r)
        if r > 18446744073709551615 - get(w, 184):
            put(w, 104, 220)
            return clock(o, w, 300)
        put(w, 144, r + get(w, 184))
        if get(w, 88) == 1:
            return no_children(o, w)
        return call(o, w, 221, 336, 2, get(w, 56), 3, 0, 1024, 136, 768)
    if p == 221:
        if get(w, 24) != 0 or r != 136:
            put(w, 104, 221)
            return wait_child(o, w, 223)
        if getn(w, 1036, 4) != get(w, 56) or getn(w, 1040, 4) != get(w, 32) or get(w, 1144) != get(w, 64) or get(w, 1152) != get(w, 72):
            put(w, 104, 221)
            return clock(o, w, 300)
        return call(o, w, 222, 37, get(w, 56), 9, 0, 0, 0, 0, 0)
    if p == 222:
        if get(w, 24) != 0 and r != 3:
            put(w, 104, 222)
        return wait_child(o, w, 223)
    if p == 224:
        if r >= get(w, 144):
            put(w, 104, 224)
            return clock(o, w, 300)
        return call(o, w, 225, 230, 0, 0, 10, 0, 0, 0, 0)
    if p == 225:
        return wait_child(o, w, 223)
    if p == 226:
        if get(w, 24) != 1 or r != 10:
            put(w, 104, 226)
            return clock(o, w, 300)
        put(w, 112, 1)
        return call(o, w, 240, 339, uint(s, 40), 2048, 0, 0, 0, 0, 12)
    if p == 240:
        if get(w, 24) != 0 or r != 0 or get(w, 2144) > 1048576 or same_identity(w, 2048, 4416) == 0:
            put(w, 104, 240)
            return clock(o, w, 300)
        put(w, 248, get(w, 2144))
        copy(w, 2048, 4416, 144)
        return call(o, w, 241, 339, uint(s, 48), 2048, 0, 0, 0, 0, 12)
    if p == 241:
        if get(w, 24) != 0 or r != 0 or get(w, 2144) != 0 or same_identity(w, 2048, 4576) == 0:
            put(w, 104, 241)
            return clock(o, w, 300)
        return read_start(s, o, w, 2)
    put(w, 104, p)
    return clock(o, w, 300)

def no_children(o:mutbuf, w:mutbuf) -> u32:
    clear(w, 640, 8)
    return call(o, w, 226, 7, 18446744073709551615, 640, 1, 0, 0, 0, 12)

def publishing(s:readbuf, o:mutbuf, w:mutbuf, p:u64, r:u64) -> u32:
    if p == 300:
        put(w, 152, r)
        status = 0
        if get(w, 80) != 0:
            status = 1
        if get(w, 96) != 0:
            status = 2
        if get(w, 312) != 0 or get(w, 320) != 0:
            status = 3
        if get(w, 104) != 0:
            status = 4
        if get(w, 56) != 0 and (get(w, 88) != 1 or get(w, 112) != 1 or r >= get(w, 144)):
            status = 5
        put(w, 360, status)
        receipt(s, w)
        put(w, 232, 0)
        return receipt_write(s, o, w)
    if get(w, 24) != 0:
        return finish(o, w, 74)
    if p == 301:
        at = get(w, 232)
        if r == 0 or r > 512 - at:
            return finish(o, w, 74)
        put(w, 232, at + r)
        if at + r < 512:
            return receipt_write(s, o, w)
        return call(o, w, 302, 95, uint(s, 56), 0, 0, 0, 0, 0, 0)
    if p == 302:
        if r != 0:
            return finish(o, w, 74)
        if get(w, 360) == 0:
            return finish(o, w, 0)
        return finish(o, w, 1)
    return finish(o, w, 74)

def receipt_write(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    at = get(w, 232)
    return call(o, w, 301, 4, uint(s, 56), 16384 + at, 512 - at, 0, 0, 0, 12)

def receipt(s:readbuf, w:mutbuf) -> u64:
    clear(w, 16384, 512)
    put(w, 16384, MAGIC_RECEIPT)
    put(w, 16392, 1)
    put(w, 16400, get(w, 360))
    put(w, 16408, get(w, 32))
    put(w, 16416, get(w, 40))
    put(w, 16424, get(w, 56))
    put(w, 16432, get(w, 64))
    put(w, 16440, get(w, 72))
    put(w, 16448, get(w, 80))
    put(w, 16456, get(w, 88))
    put(w, 16464, get(w, 112))
    put(w, 16472, get(w, 160))
    put(w, 16480, get(w, 168))
    put(w, 16488, uint(s, 16))
    put(w, 16496, get(w, 120))
    put(w, 16504, get(w, 128))
    put(w, 16512, get(w, 136))
    put(w, 16520, get(w, 144))
    put(w, 16528, get(w, 152))
    put(w, 16536, get(w, 96))
    put(w, 16544, get(w, 312))
    put(w, 16552, get(w, 320))
    put(w, 16560, get(w, 104))
    put(w, 16576, uint(s, 80))
    put(w, 16584, uint(s, 88))
    put(w, 16592, get(w, 248))
    put(w, 16600, 1)
    put(w, 16608, 10)
    put(w, 16616, 16777216)
    put(w, 16624, 32)
    copy(w, 9000, 16640, 96)
    put(w, 16736, get(w, 352))
    put(w, 16752, 192)
    put(w, 16760, get(w, 376))
    put(w, 16768, get(w, 384))
    put(w, 16776, 1)
    put(w, 16784, 4194304)
    put(w, 16792, 1048576)
    put(w, 16800, 4)
    put(w, 16808, getn(w, 4096, 4))
    put(w, 16816, get(w, 4104))
    put(w, 16824, getn(w, 4256, 4))
    put(w, 16832, get(w, 4264))
    put(w, 16840, getn(w, 4416, 4))
    put(w, 16848, get(w, 4424))
    return 0

def event(w:mutbuf, at:u64, ident:u64, filt:u64, flags:u64) -> u64:
    clear(w, at, 32)
    put(w, at, ident)
    put(w, at + 8, filt | 2162688 | (flags << 32))
    return 0

def same_stat(w:mutbuf, a:u64, b:u64) -> u64:
    i = 0
    while i < 144:
        if (i < 32 or i >= 48) and byte(w, a + i) != byte(w, b + i):
            return 0
        i = i + 1
    return 1

def same_identity(w:mutbuf, a:u64, b:u64) -> u64:
    i = 0
    while i < 24:
        if byte(w, a + i) != byte(w, b + i):
            return 0
        i = i + 1
    return 1

def same_digest(s:readbuf, w:mutbuf, a:u64, b:u64) -> u64:
    i = 0
    while i < 32:
        if byte(s, a + i) != byte(w, b + i):
            return 0
        i = i + 1
    return 1

def copy(w:mutbuf, source:u64, target:u64, size:u64) -> u64:
    i = 0
    while i < size:
        store(w, target + i, byte(w, source + i))
        i = i + 1
    return 0

def clear(w:mutbuf, at:u64, size:u64) -> u64:
    i = 0
    while i < size:
        store(w, at + i, 0)
        i = i + 1
    return 0

def divide(a:u64, b:u64) -> u64:
    q = 0
    rem = 0
    bit = 64
    while bit > 0:
        bit = bit - 1
        rem = (rem << 1) | ((a >> bit) & 1)
        if rem >= b:
            rem = rem - b
            q = q | (1 << bit)
    return q

def clock(o:mutbuf, w:mutbuf, phase:u64) -> u32:
    return call(o, w, phase, 18446744073709551612, 0, 0, 0, 0, 0, 0, 0)

def call(o:mutbuf, w:mutbuf, phase:u64, number:u64, a:u64, b:u64, c:u64, d:u64, e:u64, f:u64, mask:u64) -> u32:
    put(w, 0, phase)
    put(o, 0, number)
    put(o, 8, a)
    put(o, 16, b)
    put(o, 24, c)
    put(o, 32, d)
    put(o, 40, e)
    put(o, 48, f)
    put(o, 56, mask)
    return 1

def finish(o:mutbuf, w:mutbuf, code:u64) -> u32:
    return call(o, w, 999, 1, code, 0, 0, 0, 0, 0, 0)

def uint(s:readbuf, at:u64) -> u64:
    value = 0
    i = 0
    while i < 8:
        value = value | (byte(s, at + i) << (i * 8))
        i = i + 1
    return value

def get(w:mutbuf, at:u64) -> u64:
    return getn(w, at, 8)

def getn(w:mutbuf, at:u64, size:u64) -> u64:
    value = 0
    i = 0
    while i < size:
        value = value | (byte(w, at + i) << (i * 8))
        i = i + 1
    return value

def put(w:mutbuf, at:u64, value:u64) -> u64:
    i = 0
    while i < 8:
        store(w, at + i, (value >> (i * 8)) & 255)
        i = i + 1
    return 0
