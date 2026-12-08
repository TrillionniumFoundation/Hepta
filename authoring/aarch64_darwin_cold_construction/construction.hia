def cold(s:readbuf, o:mutbuf, w:mutbuf, p:u64, r:u64) -> u32:
    if p == 0:
        if cold_master_admit(s) == 0:
            return finish(o, w, 65)
        cold_names(w)
        return call(o, w, 1001, 39, 0, 0, 0, 0, 0, 0, 0)
    if p != 1004 and p != 1005 and p != 1090 and p != 1094 and get(w, 24) != 0:
        if p == 1041:
            if r == 4:
                return cold_compare_read(o, w)
            put(w, 104, p)
            return clock(o, w, 300)
        if p == 1061 and r == 4:
            return cold_wire_write(o, w)
        if p == 1091 and r == 4:
            return cold_summary_write(s, o, w)
        return finish(o, w, 74)
    if p == 1001:
        if r != uint(s, 8):
            return finish(o, w, 65)
        return call(o, w, 1002, 20, 0, 0, 0, 0, 0, 0, 0)
    if p == 1002:
        if r < 2 or r > 2147483647:
            return finish(o, w, 65)
        put(w, COLD_BASE + 96, r)
        return call(o, w, 1003, 24, 0, 0, 0, 0, 0, 0, 0)
    if p == 1003:
        put(w, 48, r)
        return call(o, w, 1004, 18446744073709551527, 512, 0, 0, 0, 0, 0, 3)
    if p == 1004:
        if r != 0 or getn(w, 512, 4) == 0 or getn(w, 516, 4) == 0:
            return finish(o, w, 74)
        put(w, 160, getn(w, 512, 4))
        put(w, 168, getn(w, 516, 4))
        put(w, COLD_BASE + 104, duration(w, 180))
        if get(w, COLD_BASE + 104) == 0:
            return finish(o, w, 65)
        return clock(o, w, 1005)
    if p == 1005:
        if r > 18446744073709551615 - get(w, COLD_BASE + 104):
            return finish(o, w, 65)
        put(w, COLD_BASE, r)
        put(w, COLD_BASE + 8, r + get(w, COLD_BASE + 104))
        put(w, COLD_BASE + 112, 0)
        return call(o, w, 1006, 339, uint(s, 24), 2048, 0, 0, 0, 0, 12)
    if p == 1006:
        index = get(w, COLD_BASE + 112)
        if r != 0 or cold_master_stat(s, w, index) == 0:
            return finish(o, w, 65)
        copy(w, 2048, COLD_BASE + 1024 + index * 160, 144)
        return call(o, w, 1007, 92, uint(s, 24 + index * 8), 3, 0, 0, 0, 0, 0)
    if p == 1007:
        index = get(w, COLD_BASE + 112)
        wanted = 0
        if index >= 3 and index <= 5:
            wanted = 2
        if r & 12 != 0 or r & 3 != wanted:
            return finish(o, w, 65)
        index = index + 1
        put(w, COLD_BASE + 112, index)
        if index < 7:
            return call(o, w, 1006, 339, uint(s, 24 + index * 8), 2048, 0, 0, 0, 0, 12)
        put(w, COLD_BASE + 40, 1)
        put(w, COLD_BASE + 16, 1)
        return call(o, w, 1008, 13, uint(s, 72), 0, 0, 0, 0, 0, 0)
    if p == 1008:
        if r != 0:
            return finish(o, w, 74)
        return cold_allocate(s, o, w)
    if p == 1010:
        if r < 3 or r >= 32:
            return finish(o, w, 74)
        put(w, COLD_BASE + 48, r)
        return cold_begin(s, o, w)
    if p == 1040:
        if r != 0:
            put(w, 104, p)
            return clock(o, w, 300)
        put(w, COLD_BASE + 72, 0)
        return cold_compare_read(o, w)
    if p == 1041:
        at = get(w, COLD_BASE + 72)
        size = get(w, 248)
        if r > size - at:
            put(w, 104, p)
            return clock(o, w, 300)
        if r != 0:
            put(w, COLD_BASE + 72, at + r)
            return cold_compare_read(o, w)
        if at != size:
            put(w, 104, p)
            return clock(o, w, 300)
        i = 0
        while i < size:
            if byte(w, 1048576 + i) != byte(w, 2097152 + i):
                put(w, 104, 1042)
                return clock(o, w, 300)
            i = i + 1
        put(w, COLD_BASE + 88, get(w, COLD_BASE + 88) + 1)
        return clock(o, w, 300)
    if p == 1050:
        if r != 0:
            return finish(o, w, 74)
        return call(o, w, 1051, 6, get(w, 304), 0, 0, 0, 0, 0, 0)
    if p == 1051:
        if r != 0:
            return finish(o, w, 74)
        return call(o, w, 1052, 10, 65536, 0, 0, 0, 0, 0, 3)
    if p == 1052:
        if r != 0:
            return finish(o, w, 74)
        stage = get(w, COLD_BASE + 16)
        if stage == 6:
            return call(o, w, 1092, 95, uint(s, 48), 0, 0, 0, 0, 0, 0)
        mode = 256
        if stage & 1 == 0:
            mode = 320
        return call(o, w, 1053, 124, get(w, COLD_BASE + 48), mode, 0, 0, 0, 0, 0)
    if p == 1053:
        if r != 0:
            return finish(o, w, 74)
        return call(o, w, 1054, 95, get(w, COLD_BASE + 48), 0, 0, 0, 0, 0, 0)
    if p == 1054:
        if r != 0:
            return finish(o, w, 74)
        return call(o, w, 1055, 5, cold_output_name(w), 16777472, 0, 0, 0, 0, 3)
    if p == 1055:
        if r < 3 or r >= 32:
            return finish(o, w, 74)
        put(w, COLD_BASE + 256 + (get(w, COLD_BASE + 16) - 1) * 8, r)
        return call(o, w, 1056, 339, r, 2048, 0, 0, 0, 0, 12)
    if p == 1056:
        wanted = 33024
        if get(w, COLD_BASE + 16) & 1 == 0:
            wanted = 33088
        if r != 0 or getn(w, 2048, 4) != getn(w, 4416, 4) or get(w, 2056) != get(w, 4424):
            return finish(o, w, 65)
        if getn(w, 2052, 2) != wanted or getn(w, 2054, 2) != 1 or getn(w, 2064, 4) != get(w, 48) or get(w, 2144) != get(w, 248):
            return finish(o, w, 65)
        return call(o, w, 1057, 6, get(w, COLD_BASE + 48), 0, 0, 0, 0, 0, 0)
    if p == 1057:
        if r != 0:
            return finish(o, w, 74)
        if get(w, COLD_BASE + 16) & 1 != 0:
            return cold_wire_start(o, w)
        put(w, COLD_BASE + 16, get(w, COLD_BASE + 16) + 1)
        return cold_allocate(s, o, w)
    if p == 1060:
        if r < 3 or r >= 32:
            return finish(o, w, 74)
        put(w, COLD_BASE + 56, r)
        put(w, COLD_BASE + 72, 0)
        return cold_wire_write(o, w)
    if p == 1061:
        at = get(w, COLD_BASE + 72)
        size = get(w, COLD_BASE + 80)
        if r == 0 or r > size - at:
            return finish(o, w, 74)
        put(w, COLD_BASE + 72, at + r)
        if at + r < size:
            return cold_wire_write(o, w)
        return call(o, w, 1062, 124, get(w, COLD_BASE + 56), 256, 0, 0, 0, 0, 0)
    if p == 1062:
        if r != 0:
            return finish(o, w, 74)
        return call(o, w, 1063, 95, get(w, COLD_BASE + 56), 0, 0, 0, 0, 0, 0)
    if p == 1063:
        if r != 0:
            return finish(o, w, 74)
        return call(o, w, 1064, 5, cold_wire_name(w), 16777472, 0, 0, 0, 0, 3)
    if p == 1064:
        if r < 3 or r >= 32:
            return finish(o, w, 74)
        put(w, COLD_BASE + 64, r)
        put(w, COLD_BASE + 320 + ((get(w, COLD_BASE + 16) - 1) >> 1) * 8, r)
        return call(o, w, 1065, 6, get(w, COLD_BASE + 56), 0, 0, 0, 0, 0, 0)
    if p == 1065:
        if r != 0:
            return finish(o, w, 74)
        put(w, COLD_BASE + 16, get(w, COLD_BASE + 16) + 1)
        return cold_allocate(s, o, w)
    if p == 1092:
        if r != 0:
            return finish(o, w, 74)
        return clock(o, w, 1090)
    if p == 1090:
        if r < get(w, COLD_BASE) or r >= get(w, COLD_BASE + 8) or get(w, COLD_BASE + 16) != 6 or get(w, COLD_BASE + 88) != 4:
            return finish(o, w, 74)
        if cold_summary(s, w, r) != 1:
            return finish(o, w, 74)
        put(w, COLD_BASE + 72, 0)
        return cold_summary_write(s, o, w)
    if p == 1091:
        at = get(w, COLD_BASE + 72)
        if r == 0 or r > 512 - at:
            return finish(o, w, 74)
        put(w, COLD_BASE + 72, at + r)
        if at + r < 512:
            return cold_summary_write(s, o, w)
        return call(o, w, 1093, 95, uint(s, 64), 0, 0, 0, 0, 0, 0)
    if p == 1093:
        if r != 0:
            return finish(o, w, 74)
        return clock(o, w, 1094)
    if p == 1094:
        if r < get(w, COLD_BASE) or r >= get(w, COLD_BASE + 8):
            return finish(o, w, 74)
        return finish(o, w, 0)
    return finish(o, w, 65)

def cold_master_admit(s:readbuf) -> u64:
    if length(s) != 224 or uint(s, 0) != MAGIC_COLD_REQUEST or uint(s, 16) != 180:
        return 0
    if uint(s, 8) < 2 or uint(s, 8) > 2147483647:
        return 0
    if uint(s, 80) != 1007372 or uint(s, 88) != 476671 or uint(s, 96) != 115724:
        return 0
    if uint(s, 104) != 16777216 or uint(s, 112) != 0 or uint(s, 120) != 1:
        return 0
    i = 0
    while i < 7:
        fd = uint(s, 24 + i * 8)
        if fd < 3 or fd >= 32:
            return 0
        j = 0
        while j < i:
            if fd == uint(s, 24 + j * 8):
                return 0
            j = j + 1
        i = i + 1
    return cold_source_contract(s)

def cold_master_stat(s:readbuf, w:mutbuf, index:u64) -> u64:
    mode = getn(w, 2052, 2)
    if getn(w, 2064, 4) != get(w, 48) or mode & 63 != 0:
        return 0
    if index == 6:
        if mode & 61440 != 16384 or mode & 448 != 448:
            return 0
    else:
        if mode & 61440 != 32768 or getn(w, 2054, 2) != 1:
            return 0
        wanted = 0
        if index < 3:
            wanted = uint(s, 80 + index * 8)
        if get(w, 2144) != wanted:
            return 0
    j = 0
    while j < index:
        if getn(w, 2048, 4) == getn(w, COLD_BASE + 1024 + j * 160, 4) and get(w, 2056) == get(w, COLD_BASE + 1032 + j * 160):
            return 0
        j = j + 1
    return 1

def cold_output_name(w:mutbuf) -> u64:
    return 65568 + (get(w, COLD_BASE + 16) - 1) * 32

def cold_wire_name(w:mutbuf) -> u64:
    return 65760 + ((get(w, COLD_BASE + 16) - 1) >> 1) * 32

def cold_allocate(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if get(w, COLD_BASE + 16) == 6:
        put(w, COLD_BASE + 48, uint(s, 48))
        return cold_begin(s, o, w)
    return call(o, w, 1010, 5, cold_output_name(w), 16780034, 384, 0, 0, 0, 3)

def cold_begin(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    clear(w, 0, 1024)
    clear(w, ACTIVE_BASE, 192)
    put(w, ACTIVE_BASE, MAGIC_LEAF_REQUEST)
    put(w, ACTIVE_BASE + 8, uint(s, 8))
    stage = get(w, COLD_BASE + 16)
    if stage & 1 != 0:
        target = uint(s, 24)
        if stage > 1:
            target = get(w, COLD_BASE + 256 + (stage - 2) * 8)
        put(w, ACTIVE_BASE + 16, 20)
        put(w, ACTIVE_BASE + 24, target)
        put(w, ACTIVE_BASE + 32, uint(s, 32))
        put(w, ACTIVE_BASE + 80, uint(s, 80))
        put(w, ACTIVE_BASE + 88, uint(s, 88))
        cold_request_copy(s, w, 128, ACTIVE_BASE + 128, 32)
        cold_request_copy(s, w, 160, ACTIVE_BASE + 160, 32)
    else:
        put(w, ACTIVE_BASE + 16, 15)
        put(w, ACTIVE_BASE + 24, uint(s, 40))
        put(w, ACTIVE_BASE + 32, get(w, COLD_BASE + 64))
        put(w, ACTIVE_BASE + 80, uint(s, 96))
        put(w, ACTIVE_BASE + 88, get(w, COLD_BASE + 80))
        cold_request_copy(s, w, 192, ACTIVE_BASE + 128, 32)
        copy(w, COLD_BASE + 128, ACTIVE_BASE + 160, 32)
    put(w, ACTIVE_BASE + 40, get(w, COLD_BASE + 48))
    put(w, ACTIVE_BASE + 48, uint(s, 56))
    put(w, ACTIVE_BASE + 56, uint(s, 64))
    put(w, ACTIVE_BASE + 64, uint(s, 72))
    put(w, ACTIVE_BASE + 72, 1)
    put(w, ACTIVE_BASE + 96, 16777216)
    put(w, 272, get(w, COLD_BASE + 32))
    put(w, 584, get(w, COLD_BASE + 24))
    return admission(s, o, w, 0, 0)

def cold_request_copy(s:readbuf, w:mutbuf, source:u64, target:u64, size:u64) -> u64:
    i = 0
    while i < size:
        store(w, target + i, byte(s, source + i))
        i = i + 1
    return 0

def cold_compare(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if get(w, 80) != 0 or get(w, 96) != 0 or get(w, 312) != 0 or get(w, 320) != 0 or get(w, 104) != 0:
        return clock(o, w, 300)
    if cold_expected_output(s, w) == 0:
        put(w, 104, 1043)
        return clock(o, w, 300)
    if get(w, COLD_BASE + 16) < 3:
        return clock(o, w, 300)
    baseline = (get(w, COLD_BASE + 16) - 1) & 1
    fd = get(w, COLD_BASE + 256 + baseline * 8)
    return call(o, w, 1040, 199, fd, 0, 0, 0, 0, 0, 0)

def cold_compare_read(o:mutbuf, w:mutbuf) -> u32:
    at = get(w, COLD_BASE + 72)
    baseline = (get(w, COLD_BASE + 16) - 1) & 1
    fd = get(w, COLD_BASE + 256 + baseline * 8)
    return call(o, w, 1041, 3, fd, 2097152 + at, get(w, 248) - at + 1, 0, 0, 0, 12)

def cold_done(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    stage = get(w, COLD_BASE + 16)
    copy(w, 9064, COLD_BASE + 512 + (stage - 1) * 32, 32)
    put(w, COLD_BASE + 704 + (stage - 1) * 8, get(w, 248))
    return call(o, w, 1050, 6, get(w, 296), 0, 0, 0, 0, 0, 0)

def cold_wire_start(o:mutbuf, w:mutbuf) -> u32:
    size = get(w, 248)
    if size != 975332 or size > 1048544:
        return finish(o, w, 65)
    i = size
    while i > 0:
        i = i - 1
        store(w, 1048608 + i, byte(w, 1048576 + i))
    put(w, 1048576, MAGIC_MACH_PACKET)
    put(w, 1048584, size)
    put(w, 1048592, 0)
    put(w, 1048600, 3)
    put(w, COLD_BASE + 80, size + 32)
    if hash_blob(w, 1048576, size + 32, COLD_BASE + 128) != 32:
        return finish(o, w, 74)
    return call(o, w, 1060, 5, cold_wire_name(w), 16780034, 384, 0, 0, 0, 3)

def cold_wire_write(o:mutbuf, w:mutbuf) -> u32:
    at = get(w, COLD_BASE + 72)
    return call(o, w, 1061, 4, get(w, COLD_BASE + 56), 1048576 + at, get(w, COLD_BASE + 80) - at, 0, 0, 0, 12)

def cold_summary(s:readbuf, w:mutbuf, end:u64) -> u64:
    cold_request_copy(s, w, 0, 2097152, 224)
    if hash_blob(w, 2097152, 224, COLD_BASE + 832) != 32:
        return 0
    clear(w, 16384, 512)
    put(w, 16384, MAGIC_COLD_RECEIPT)
    put(w, 16392, 1)
    put(w, 16408, get(w, 32))
    put(w, 16416, uint(s, 8))
    put(w, 16424, 6)
    put(w, 16432, get(w, COLD_BASE + 88))
    put(w, 16440, 180)
    put(w, 16448, 3)
    put(w, 16456, get(w, COLD_BASE))
    put(w, 16464, get(w, COLD_BASE + 8))
    put(w, 16472, end)
    put(w, 16480, get(w, 160))
    put(w, 16488, get(w, 168))
    put(w, 16496, 3)
    put(w, 16504, 1048576)
    cold_request_copy(s, w, 160, 16512, 32)
    cold_request_copy(s, w, 128, 16544, 32)
    cold_request_copy(s, w, 192, 16576, 32)
    copy(w, COLD_BASE + 512, 16608, 192)
    copy(w, COLD_BASE + 832, 16800, 32)
    put(w, 16832, uint(s, 80))
    put(w, 16840, uint(s, 88))
    put(w, 16848, uint(s, 96))
    put(w, 16856, get(w, 248))
    return 1

def cold_summary_write(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    at = get(w, COLD_BASE + 72)
    return call(o, w, 1091, 4, uint(s, 64), 16384 + at, 512 - at, 0, 0, 0, 12)
