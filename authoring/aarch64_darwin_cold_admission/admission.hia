def admit(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) != 4224:
        return 4294967295
    if length(o) < 128:
        return 4294967294
    if length(w) < 8192:
        return 4294967293
    if request_valid(s) == 0 or summary_valid(s) == 0:
        return 4294967295
    i = 0
    while i < 6:
        if stage_valid(s, i) == 0:
            return 4294967295
        i = i + 1
    if identities_valid(s) == 0:
        return 4294967295
    copy_input(s, w, 32, 2048, 224)
    if hash_blob(w, 2048, 224, 1088) != 32:
        return 4294967293
    if digest_equal(s, 4128, w, 1088) == 0:
        return 4294967295
    copy_input(s, w, 256, 2048, 3968)
    if hash_blob(w, 2048, 3968, 1120) != 32:
        return 4294967293
    if digest_equal(s, 0, w, 1120) == 0:
        return 4294967295
    put(o, 0, MAGIC_ADMISSION)
    put(o, 8, 1)
    put(o, 16, uint(s, 3736))
    put(o, 24, uint(s, 3744))
    put(o, 32, 6)
    put(o, 40, 4)
    put(o, 48, uint(s, 3784))
    put(o, 56, uint(s, 3800))
    i = 0
    while i < 64:
        store(o, 64 + i, byte(w, 1088 + i))
        i = i + 1
    return 128

def request_valid(s:readbuf) -> u64:
    if uint(s, 32) != MAGIC_REQUEST or uint(s, 48) != 180:
        return 0
    if pid_valid(uint(s, 40)) == 0:
        return 0
    if uint(s, 112) != 1007372 or uint(s, 120) != 476671 or uint(s, 128) != 115724:
        return 0
    if uint(s, 136) != 16777216 or uint(s, 144) != 0 or uint(s, 152) != 1:
        return 0
    i = 0
    while i < 7:
        fd = uint(s, 56 + i * 8)
        if fd < 3 or fd >= 32:
            return 0
        j = 0
        while j < i:
            if fd == uint(s, 56 + j * 8):
                return 0
            j = j + 1
        i = i + 1
    if compiler_digest(s, 160) == 0 or source_digest(s, 192) == 0 or packer_digest(s, 224) == 0:
        return 0
    return 1

def summary_valid(s:readbuf) -> u64:
    z = 3712
    if uint(s, z) != MAGIC_SUMMARY or uint(s, z + 8) != 1 or uint(s, z + 16) != 0:
        return 0
    owner = uint(s, z + 24)
    parent = uint(s, z + 32)
    if pid_valid(owner) == 0 or parent != uint(s, 40) or owner == parent:
        return 0
    if uint(s, z + 40) != 6 or uint(s, z + 48) != 4 or uint(s, z + 56) != 180 or uint(s, z + 64) != 3:
        return 0
    if uint(s, z + 112) != 3 or uint(s, z + 120) != 1048576:
        return 0
    numer = uint(s, z + 96)
    denom = uint(s, z + 104)
    if numer == 0 or numer > 4294967295 or denom == 0 or denom > 4294967295:
        return 0
    span = duration(numer, denom, 180)
    start = uint(s, z + 72)
    end = uint(s, z + 88)
    if span == 0 or start > 18446744073709551615 - span:
        return 0
    if uint(s, z + 80) != start + span or end < start or end >= start + span:
        return 0
    if equal(s, z + 128, 192, 32) == 0 or equal(s, z + 160, 160, 32) == 0 or equal(s, z + 192, 224, 32) == 0:
        return 0
    if uint(s, z + 448) != 1007372 or uint(s, z + 456) != 476671 or uint(s, z + 464) != 115724 or uint(s, z + 472) != 1007372:
        return 0
    if zero(s, z + 480, 32) == 0:
        return 0
    return 1

def stage_valid(s:readbuf, stage:u64) -> u64:
    birth = 256 + stage * 576
    leaf = birth + 64
    z = 3712
    if uint(s, birth) != MAGIC_BIRTH or uint(s, birth + 8) != 1 or uint(s, birth + 56) != 0:
        return 0
    if uint(s, leaf) != MAGIC_LEAF or uint(s, leaf + 8) != 1 or uint(s, leaf + 16) != 0:
        return 0
    owner = uint(s, z + 24)
    parent = uint(s, z + 32)
    child = uint(s, birth + 16)
    if pid_valid(child) == 0 or child == owner or child == parent:
        return 0
    if uint(s, birth + 24) == 0 or uint(s, birth + 32) >= 1000000:
        return 0
    if uint(s, birth + 40) != owner or uint(s, leaf + 24) != owner or uint(s, leaf + 32) != parent:
        return 0
    if equal(s, birth + 16, leaf + 40, 24) == 0:
        return 0
    if uint(s, leaf + 64) != 0 or uint(s, leaf + 72) != 1 or uint(s, leaf + 80) != 1:
        return 0
    numer = uint(s, z + 96)
    denom = uint(s, z + 104)
    if uint(s, leaf + 88) != numer or uint(s, leaf + 96) != denom:
        return 0
    seconds = 20
    if stage & 1 != 0:
        seconds = 15
    if uint(s, leaf + 104) != seconds:
        return 0
    start = uint(s, leaf + 112)
    previous = uint(s, z + 72)
    if stage > 0:
        previous = uint(s, leaf - 576 + 144)
    if start < previous:
        return 0
    span = duration(numer, denom, seconds)
    if span == 0 or start > 18446744073709551615 - span:
        return 0
    deadline = start + span
    if deadline > uint(s, z + 80):
        deadline = uint(s, z + 80)
    if deadline <= start or uint(s, leaf + 120) != deadline:
        return 0
    forked = uint(s, birth + 48)
    cleanup = uint(s, leaf + 128)
    end = uint(s, leaf + 144)
    if forked < start or forked >= deadline or cleanup < forked or end < cleanup or end > uint(s, z + 88):
        return 0
    span = duration(numer, denom, 3)
    if span == 0 or cleanup > 18446744073709551615 - span:
        return 0
    if uint(s, leaf + 136) != cleanup + span or end >= cleanup + span:
        return 0
    if zero(s, leaf + 152, 40) == 0:
        return 0
    if uint(s, leaf + 216) != 1 or uint(s, leaf + 224) != 10 or uint(s, leaf + 232) != 16777216 or uint(s, leaf + 240) != 32 or uint(s, leaf + 248) != 0:
        return 0
    if stage & 1 == 0:
        if uint(s, leaf + 192) != 1007372 or uint(s, leaf + 200) != 476671 or uint(s, leaf + 208) != 975332:
            return 0
        if equal(s, leaf + 256, 160, 32) == 0 or equal(s, leaf + 288, 192, 32) == 0 or flat_digest(s, leaf + 320) == 0:
            return 0
    else:
        if uint(s, leaf + 192) != 115724 or uint(s, leaf + 200) != 975364 or uint(s, leaf + 208) != 1007372:
            return 0
        if equal(s, leaf + 256, 224, 32) == 0 or wire_digest(s, leaf + 288) == 0 or equal(s, leaf + 320, 160, 32) == 0:
            return 0
    if equal(s, leaf + 320, z + 224 + stage * 32, 32) == 0:
        return 0
    if uint(s, leaf + 352) != 1 or uint(s, leaf + 360) != 0 or uint(s, leaf + 368) != 192:
        return 0
    if uint(s, leaf + 376) != 1 or uint(s, leaf + 384) != 1 or uint(s, leaf + 392) != 1:
        return 0
    if uint(s, leaf + 400) != 4194304 or uint(s, leaf + 408) != 1048576 or uint(s, leaf + 416) != 4:
        return 0
    if zero(s, leaf + 472, 40) == 0:
        return 0
    i = 0
    while i < stage:
        if child == uint(s, 256 + i * 576 + 16):
            return 0
        i = i + 1
    return 1

def identities_valid(s:readbuf) -> u64:
    index = 0
    while index < 18:
        stage = divide(index, 3)
        field = index - stage * 3
        at = 320 + stage * 576 + 424 + field * 16
        if uint(s, at) > 4294967295 or uint(s, at + 8) == 0:
            return 0
        role = file_role(stage, field)
        prior = 0
        while prior < index:
            old_stage = divide(prior, 3)
            old_field = prior - old_stage * 3
            old_at = 320 + old_stage * 576 + 424 + old_field * 16
            same = equal(s, at, old_at, 16)
            if role == file_role(old_stage, old_field):
                if same == 0:
                    return 0
            else:
                if same != 0:
                    return 0
            prior = prior + 1
        index = index + 1
    return 1

def file_role(stage:u64, field:u64) -> u64:
    if field == 2:
        return 3 + stage
    if field == 1:
        if stage & 1 == 0:
            return 1
        return 9 + (stage >> 1)
    if stage & 1 != 0:
        return 2
    if stage == 0:
        return 0
    return 2 + stage

def pid_valid(value:u64) -> u64:
    if value < 2 or value > 2147483647:
        return 0
    return 1

def duration(numerator:u64, denominator:u64, seconds:u64) -> u64:
    ns = seconds * 1000000000
    q = divide(ns, numerator)
    rem = ns - q * numerator
    tail = divide(rem * denominator + numerator - 1, numerator)
    if q > divide(18446744073709551615 - tail, denominator):
        return 0
    return q * denominator + tail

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

def equal(s:readbuf, a:u64, b:u64, count:u64) -> u64:
    i = 0
    while i < count:
        if byte(s, a + i) != byte(s, b + i):
            return 0
        i = i + 1
    return 1

def zero(s:readbuf, at:u64, count:u64) -> u64:
    i = 0
    while i < count:
        if byte(s, at + i) != 0:
            return 0
        i = i + 1
    return 1

def digest_equal(s:readbuf, a:u64, w:mutbuf, b:u64) -> u64:
    i = 0
    while i < 32:
        if byte(s, a + i) != byte(w, b + i):
            return 0
        i = i + 1
    return 1

def copy_input(s:readbuf, w:mutbuf, source:u64, target:u64, count:u64) -> u64:
    i = 0
    while i < count:
        store(w, target + i, byte(s, source + i))
        i = i + 1
    return 0

def uint(s:readbuf, at:u64) -> u64:
    value = 0
    i = 0
    while i < 8:
        value = value | (byte(s, at + i) << (i * 8))
        i = i + 1
    return value

def put(o:mutbuf, at:u64, value:u64) -> u64:
    i = 0
    while i < 8:
        store(o, at + i, value & 255)
        value = value >> 8
        i = i + 1
    return 0
