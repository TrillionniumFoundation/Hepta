"""Retained development-author SHA profiles for the two original CNF roles.

These fragments are high-level author input, not executable Python. The two
published CNF roles have different compression schedules; neither tracks the
independently evolving native cold-stream optimizer. Keep the complete SHA
state and the SHA_BASE relocation explicit in each original author profile.

The scalar profile is recovered from generate_hia_cold_sha_alias.py at
90a231f00e5ca0881aab02895146b8a06d0d07a9. The call profile is recovered from
that author at 49c8d1ff2d402f73f08894973315cb44375d13f4 (also identical at
27f685815e91774d9055c944438b8853ce8a378a). Recovery is a source provenance
statement, not inherited execution qualification. Complete current authors
must reproduce their checked-in HIA bytes, and state controls compare both
fragments with the current complete SHA transition.

Original complete role identities:
  general_cnf.hepta, 375940 bytes:
    cfa0efc88f6ba4d27fb53786c1b0e7cb372051c85f41e5159af97bd21e66d404
  general_call_cnf.hepta, 416699 bytes:
    75235b250357625c032f21e976b0c71f82da56686a66c30cdb1d6e0cd7c83a6e
"""

_SCALAR = r"""def sha_initialize(w: mutbuf) -> u64:
    word_store(w, SHA_BASE + 0, 1116352408)
    word_store(w, SHA_BASE + 8, 1899447441)
    word_store(w, SHA_BASE + 16, 3049323471)
    word_store(w, SHA_BASE + 24, 3921009573)
    word_store(w, SHA_BASE + 32, 961987163)
    word_store(w, SHA_BASE + 40, 1508970993)
    word_store(w, SHA_BASE + 48, 2453635748)
    word_store(w, SHA_BASE + 56, 2870763221)
    word_store(w, SHA_BASE + 64, 3624381080)
    word_store(w, SHA_BASE + 72, 310598401)
    word_store(w, SHA_BASE + 80, 607225278)
    word_store(w, SHA_BASE + 88, 1426881987)
    word_store(w, SHA_BASE + 96, 1925078388)
    word_store(w, SHA_BASE + 104, 2162078206)
    word_store(w, SHA_BASE + 112, 2614888103)
    word_store(w, SHA_BASE + 120, 3248222580)
    word_store(w, SHA_BASE + 128, 3835390401)
    word_store(w, SHA_BASE + 136, 4022224774)
    word_store(w, SHA_BASE + 144, 264347078)
    word_store(w, SHA_BASE + 152, 604807628)
    word_store(w, SHA_BASE + 160, 770255983)
    word_store(w, SHA_BASE + 168, 1249150122)
    word_store(w, SHA_BASE + 176, 1555081692)
    word_store(w, SHA_BASE + 184, 1996064986)
    word_store(w, SHA_BASE + 192, 2554220882)
    word_store(w, SHA_BASE + 200, 2821834349)
    word_store(w, SHA_BASE + 208, 2952996808)
    word_store(w, SHA_BASE + 216, 3210313671)
    word_store(w, SHA_BASE + 224, 3336571891)
    word_store(w, SHA_BASE + 232, 3584528711)
    word_store(w, SHA_BASE + 240, 113926993)
    word_store(w, SHA_BASE + 248, 338241895)
    word_store(w, SHA_BASE + 256, 666307205)
    word_store(w, SHA_BASE + 264, 773529912)
    word_store(w, SHA_BASE + 272, 1294757372)
    word_store(w, SHA_BASE + 280, 1396182291)
    word_store(w, SHA_BASE + 288, 1695183700)
    word_store(w, SHA_BASE + 296, 1986661051)
    word_store(w, SHA_BASE + 304, 2177026350)
    word_store(w, SHA_BASE + 312, 2456956037)
    word_store(w, SHA_BASE + 320, 2730485921)
    word_store(w, SHA_BASE + 328, 2820302411)
    word_store(w, SHA_BASE + 336, 3259730800)
    word_store(w, SHA_BASE + 344, 3345764771)
    word_store(w, SHA_BASE + 352, 3516065817)
    word_store(w, SHA_BASE + 360, 3600352804)
    word_store(w, SHA_BASE + 368, 4094571909)
    word_store(w, SHA_BASE + 376, 275423344)
    word_store(w, SHA_BASE + 384, 430227734)
    word_store(w, SHA_BASE + 392, 506948616)
    word_store(w, SHA_BASE + 400, 659060556)
    word_store(w, SHA_BASE + 408, 883997877)
    word_store(w, SHA_BASE + 416, 958139571)
    word_store(w, SHA_BASE + 424, 1322822218)
    word_store(w, SHA_BASE + 432, 1537002063)
    word_store(w, SHA_BASE + 440, 1747873779)
    word_store(w, SHA_BASE + 448, 1955562222)
    word_store(w, SHA_BASE + 456, 2024104815)
    word_store(w, SHA_BASE + 464, 2227730452)
    word_store(w, SHA_BASE + 472, 2361852424)
    word_store(w, SHA_BASE + 480, 2428436474)
    word_store(w, SHA_BASE + 488, 2756734187)
    word_store(w, SHA_BASE + 496, 3204031479)
    word_store(w, SHA_BASE + 504, 3329325298)
    word_store(w, SHA_BASE + 1024, 1779033703)
    word_store(w, SHA_BASE + 1032, 3144134277)
    word_store(w, SHA_BASE + 1040, 1013904242)
    word_store(w, SHA_BASE + 1048, 2773480762)
    word_store(w, SHA_BASE + 1056, 1359893119)
    word_store(w, SHA_BASE + 1064, 2600822924)
    word_store(w, SHA_BASE + 1072, 528734635)
    word_store(w, SHA_BASE + 1080, 1541459225)
    word_store(w, SHA_BASE + 1088, 0)
    word_store(w, SHA_BASE + 1096, 0)
    word_store(w, SHA_BASE + 1104, 1)
    word_store(w, SHA_BASE + 1176, 3554263975777875528)
    return 0

def sha_compress(w: mutbuf) -> u64:
    i = 0
    while i < 16:
        source_at = 1112 + i * 4
        schedule_at = 512 + i * 8
        cold_input_word = word_load_be(w, SHA_BASE + source_at)
        word_store(w, SHA_BASE + schedule_at, cold_input_word >> 32)
        word_store(w, SHA_BASE + (schedule_at + 8), cold_input_word & 4294967295)
        cold_input_word = word_load_be(w, SHA_BASE + (source_at + 8))
        word_store(w, SHA_BASE + (schedule_at + 16), cold_input_word >> 32)
        word_store(w, SHA_BASE + (schedule_at + 24), cold_input_word & 4294967295)
        i = i + 4
    while i < 64:
        schedule_at = 512 + i * 8
        x = word_load(w, SHA_BASE + (schedule_at - 120))
        y = word_load(w, SHA_BASE + (schedule_at - 16))
        cold_x = x * 4294967297
        cold_y = y * 4294967297
        sx = cold_x >> 7 ^ cold_x >> 18 ^ x >> 3
        sy = cold_y >> 17 ^ cold_y >> 19 ^ y >> 10
        value = word_load(w, SHA_BASE + (schedule_at - 128)) + sx + word_load(w, SHA_BASE + (schedule_at - 56)) + sy & 4294967295
        word_store(w, SHA_BASE + schedule_at, value)
        x = word_load(w, SHA_BASE + (schedule_at - 112))
        y = word_load(w, SHA_BASE + (schedule_at - 8))
        cold_x = x * 4294967297
        cold_y = y * 4294967297
        sx = cold_x >> 7 ^ cold_x >> 18 ^ x >> 3
        sy = cold_y >> 17 ^ cold_y >> 19 ^ y >> 10
        value = word_load(w, SHA_BASE + (schedule_at - 120)) + sx + word_load(w, SHA_BASE + (schedule_at - 48)) + sy & 4294967295
        word_store(w, SHA_BASE + (schedule_at + 8), value)
        x = word_load(w, SHA_BASE + (schedule_at - 104))
        y = word_load(w, SHA_BASE + schedule_at)
        cold_x = x * 4294967297
        cold_y = y * 4294967297
        sx = cold_x >> 7 ^ cold_x >> 18 ^ x >> 3
        sy = cold_y >> 17 ^ cold_y >> 19 ^ y >> 10
        value = word_load(w, SHA_BASE + (schedule_at - 112)) + sx + word_load(w, SHA_BASE + (schedule_at - 40)) + sy & 4294967295
        word_store(w, SHA_BASE + (schedule_at + 16), value)
        x = word_load(w, SHA_BASE + (schedule_at - 96))
        y = word_load(w, SHA_BASE + (schedule_at + 8))
        cold_x = x * 4294967297
        cold_y = y * 4294967297
        sx = cold_x >> 7 ^ cold_x >> 18 ^ x >> 3
        sy = cold_y >> 17 ^ cold_y >> 19 ^ y >> 10
        value = word_load(w, SHA_BASE + (schedule_at - 104)) + sx + word_load(w, SHA_BASE + (schedule_at - 32)) + sy & 4294967295
        word_store(w, SHA_BASE + (schedule_at + 24), value)
        i = i + 4
    a = word_load(w, SHA_BASE + 1024)
    b = word_load(w, SHA_BASE + 1032)
    c = word_load(w, SHA_BASE + 1040)
    d = word_load(w, SHA_BASE + 1048)
    e = word_load(w, SHA_BASE + 1056)
    f = word_load(w, SHA_BASE + 1064)
    g = word_load(w, SHA_BASE + 1072)
    h = word_load(w, SHA_BASE + 1080)
    i = 0
    round_at = i * 8
    s1 = (e >> 6 | e << 26) ^ (e >> 11 | e << 21) ^ (e >> 25 | e << 7)
    choose_bits = g ^ e & (f ^ g)
    t1 = h + s1 + choose_bits + word_load(w, SHA_BASE + round_at) + word_load(w, SHA_BASE + (round_at + 512))
    s0 = (a >> 2 | a << 30) ^ (a >> 13 | a << 19) ^ (a >> 22 | a << 10)
    majority = a & b | c & (a | b)
    t2 = s0 + majority
    h = g
    g = f
    f = e
    e = d + t1 & 4294967295
    d = c
    c = b
    b = a
    a = t1 + t2 & 4294967295
    cold_e = e * 4294967297
    s1 = cold_e >> 6 ^ cold_e >> 11 ^ cold_e >> 25
    choose_bits = g ^ e & (f ^ g)
    t1 = h + s1 + choose_bits + word_load(w, SHA_BASE + (round_at + 8)) + word_load(w, SHA_BASE + (round_at + 520))
    cold_a = a * 4294967297
    s0 = cold_a >> 2 ^ cold_a >> 13 ^ cold_a >> 22
    majority = a & b | c & (a | b)
    t2 = s0 + majority
    h = g
    g = f
    f = e
    e = d + t1 & 4294967295
    d = c
    c = b
    b = a
    a = t1 + t2 & 4294967295
    cold_e = e * 4294967297
    s1 = cold_e >> 6 ^ cold_e >> 11 ^ cold_e >> 25
    choose_bits = g ^ e & (f ^ g)
    t1 = h + s1 + choose_bits + word_load(w, SHA_BASE + (round_at + 16)) + word_load(w, SHA_BASE + (round_at + 528))
    cold_a = a * 4294967297
    s0 = cold_a >> 2 ^ cold_a >> 13 ^ cold_a >> 22
    majority = a & b | c & (a | b)
    t2 = s0 + majority
    h = g
    g = f
    f = e
    e = d + t1 & 4294967295
    d = c
    c = b
    b = a
    a = t1 + t2 & 4294967295
    cold_e = e * 4294967297
    s1 = cold_e >> 6 ^ cold_e >> 11 ^ cold_e >> 25
    choose_bits = g ^ e & (f ^ g)
    t1 = h + s1 + choose_bits + word_load(w, SHA_BASE + (round_at + 24)) + word_load(w, SHA_BASE + (round_at + 536))
    cold_a = a * 4294967297
    s0 = cold_a >> 2 ^ cold_a >> 13 ^ cold_a >> 22
    majority = a & b | c & (a | b)
    t2 = s0 + majority
    h = g
    g = f
    f = e
    e = d + t1 & 4294967295
    d = c
    c = b
    b = a
    a = t1 + t2 & 4294967295
    i = i + 4
    while i < 64:
        round_at = i * 8
        cold_e = e * 4294967297
        s1 = cold_e >> 6 ^ cold_e >> 11 ^ cold_e >> 25
        choose_bits = g ^ e & (f ^ g)
        t1 = h + s1 + choose_bits + word_load(w, SHA_BASE + round_at) + word_load(w, SHA_BASE + (round_at + 512))
        cold_a = a * 4294967297
        s0 = cold_a >> 2 ^ cold_a >> 13 ^ cold_a >> 22
        majority = a & b | c & (a | b)
        t2 = s0 + majority
        h = g
        g = f
        f = e
        e = d + t1 & 4294967295
        d = c
        c = b
        b = a
        a = t1 + t2 & 4294967295
        cold_e = e * 4294967297
        s1 = cold_e >> 6 ^ cold_e >> 11 ^ cold_e >> 25
        choose_bits = g ^ e & (f ^ g)
        t1 = h + s1 + choose_bits + word_load(w, SHA_BASE + (round_at + 8)) + word_load(w, SHA_BASE + (round_at + 520))
        cold_a = a * 4294967297
        s0 = cold_a >> 2 ^ cold_a >> 13 ^ cold_a >> 22
        majority = a & b | c & (a | b)
        t2 = s0 + majority
        h = g
        g = f
        f = e
        e = d + t1 & 4294967295
        d = c
        c = b
        b = a
        a = t1 + t2 & 4294967295
        cold_e = e * 4294967297
        s1 = cold_e >> 6 ^ cold_e >> 11 ^ cold_e >> 25
        choose_bits = g ^ e & (f ^ g)
        t1 = h + s1 + choose_bits + word_load(w, SHA_BASE + (round_at + 16)) + word_load(w, SHA_BASE + (round_at + 528))
        cold_a = a * 4294967297
        s0 = cold_a >> 2 ^ cold_a >> 13 ^ cold_a >> 22
        majority = a & b | c & (a | b)
        t2 = s0 + majority
        h = g
        g = f
        f = e
        e = d + t1 & 4294967295
        d = c
        c = b
        b = a
        a = t1 + t2 & 4294967295
        cold_e = e * 4294967297
        s1 = cold_e >> 6 ^ cold_e >> 11 ^ cold_e >> 25
        choose_bits = g ^ e & (f ^ g)
        t1 = h + s1 + choose_bits + word_load(w, SHA_BASE + (round_at + 24)) + word_load(w, SHA_BASE + (round_at + 536))
        cold_a = a * 4294967297
        s0 = cold_a >> 2 ^ cold_a >> 13 ^ cold_a >> 22
        majority = a & b | c & (a | b)
        t2 = s0 + majority
        h = g
        g = f
        f = e
        e = d + t1 & 4294967295
        d = c
        c = b
        b = a
        a = t1 + t2 & 4294967295
        i = i + 4
    word_store(w, SHA_BASE + 1024, word_load(w, SHA_BASE + 1024) + a & 4294967295)
    word_store(w, SHA_BASE + 1032, word_load(w, SHA_BASE + 1032) + b & 4294967295)
    word_store(w, SHA_BASE + 1040, word_load(w, SHA_BASE + 1040) + c & 4294967295)
    word_store(w, SHA_BASE + 1048, word_load(w, SHA_BASE + 1048) + d & 4294967295)
    word_store(w, SHA_BASE + 1056, word_load(w, SHA_BASE + 1056) + e & 4294967295)
    word_store(w, SHA_BASE + 1064, word_load(w, SHA_BASE + 1064) + f & 4294967295)
    word_store(w, SHA_BASE + 1072, word_load(w, SHA_BASE + 1072) + g & 4294967295)
    word_store(w, SHA_BASE + 1080, word_load(w, SHA_BASE + 1080) + h & 4294967295)
    return 0
"""

_CALL = r"""def sha_initialize(w: mutbuf) -> u64:
    word_store(w, SHA_BASE + 0, 1116352408)
    word_store(w, SHA_BASE + 8, 1899447441)
    word_store(w, SHA_BASE + 16, 3049323471)
    word_store(w, SHA_BASE + 24, 3921009573)
    word_store(w, SHA_BASE + 32, 961987163)
    word_store(w, SHA_BASE + 40, 1508970993)
    word_store(w, SHA_BASE + 48, 2453635748)
    word_store(w, SHA_BASE + 56, 2870763221)
    word_store(w, SHA_BASE + 64, 3624381080)
    word_store(w, SHA_BASE + 72, 310598401)
    word_store(w, SHA_BASE + 80, 607225278)
    word_store(w, SHA_BASE + 88, 1426881987)
    word_store(w, SHA_BASE + 96, 1925078388)
    word_store(w, SHA_BASE + 104, 2162078206)
    word_store(w, SHA_BASE + 112, 2614888103)
    word_store(w, SHA_BASE + 120, 3248222580)
    word_store(w, SHA_BASE + 128, 3835390401)
    word_store(w, SHA_BASE + 136, 4022224774)
    word_store(w, SHA_BASE + 144, 264347078)
    word_store(w, SHA_BASE + 152, 604807628)
    word_store(w, SHA_BASE + 160, 770255983)
    word_store(w, SHA_BASE + 168, 1249150122)
    word_store(w, SHA_BASE + 176, 1555081692)
    word_store(w, SHA_BASE + 184, 1996064986)
    word_store(w, SHA_BASE + 192, 2554220882)
    word_store(w, SHA_BASE + 200, 2821834349)
    word_store(w, SHA_BASE + 208, 2952996808)
    word_store(w, SHA_BASE + 216, 3210313671)
    word_store(w, SHA_BASE + 224, 3336571891)
    word_store(w, SHA_BASE + 232, 3584528711)
    word_store(w, SHA_BASE + 240, 113926993)
    word_store(w, SHA_BASE + 248, 338241895)
    word_store(w, SHA_BASE + 256, 666307205)
    word_store(w, SHA_BASE + 264, 773529912)
    word_store(w, SHA_BASE + 272, 1294757372)
    word_store(w, SHA_BASE + 280, 1396182291)
    word_store(w, SHA_BASE + 288, 1695183700)
    word_store(w, SHA_BASE + 296, 1986661051)
    word_store(w, SHA_BASE + 304, 2177026350)
    word_store(w, SHA_BASE + 312, 2456956037)
    word_store(w, SHA_BASE + 320, 2730485921)
    word_store(w, SHA_BASE + 328, 2820302411)
    word_store(w, SHA_BASE + 336, 3259730800)
    word_store(w, SHA_BASE + 344, 3345764771)
    word_store(w, SHA_BASE + 352, 3516065817)
    word_store(w, SHA_BASE + 360, 3600352804)
    word_store(w, SHA_BASE + 368, 4094571909)
    word_store(w, SHA_BASE + 376, 275423344)
    word_store(w, SHA_BASE + 384, 430227734)
    word_store(w, SHA_BASE + 392, 506948616)
    word_store(w, SHA_BASE + 400, 659060556)
    word_store(w, SHA_BASE + 408, 883997877)
    word_store(w, SHA_BASE + 416, 958139571)
    word_store(w, SHA_BASE + 424, 1322822218)
    word_store(w, SHA_BASE + 432, 1537002063)
    word_store(w, SHA_BASE + 440, 1747873779)
    word_store(w, SHA_BASE + 448, 1955562222)
    word_store(w, SHA_BASE + 456, 2024104815)
    word_store(w, SHA_BASE + 464, 2227730452)
    word_store(w, SHA_BASE + 472, 2361852424)
    word_store(w, SHA_BASE + 480, 2428436474)
    word_store(w, SHA_BASE + 488, 2756734187)
    word_store(w, SHA_BASE + 496, 3204031479)
    word_store(w, SHA_BASE + 504, 3329325298)
    word_store(w, SHA_BASE + 1024, 1779033703)
    word_store(w, SHA_BASE + 1032, 3144134277)
    word_store(w, SHA_BASE + 1040, 1013904242)
    word_store(w, SHA_BASE + 1048, 2773480762)
    word_store(w, SHA_BASE + 1056, 1359893119)
    word_store(w, SHA_BASE + 1064, 2600822924)
    word_store(w, SHA_BASE + 1072, 528734635)
    word_store(w, SHA_BASE + 1080, 1541459225)
    word_store(w, SHA_BASE + 1088, 0)
    word_store(w, SHA_BASE + 1096, 0)
    word_store(w, SHA_BASE + 1104, 1)
    word_store(w, SHA_BASE + 1176, 3554263975777875528)
    return 0

def sha_compress(w: mutbuf) -> u64:
    i = 0
    while i < 16:
        source_at = 1112 + i * 4
        schedule_at = 512 + i * 8
        cold_input_word = word_load_be(w, SHA_BASE + source_at)
        word_store(w, SHA_BASE + schedule_at, cold_input_word >> 32)
        word_store(w, SHA_BASE + (schedule_at + 8), cold_input_word & 4294967295)
        cold_input_word = word_load_be(w, SHA_BASE + (source_at + 8))
        word_store(w, SHA_BASE + (schedule_at + 16), cold_input_word >> 32)
        word_store(w, SHA_BASE + (schedule_at + 24), cold_input_word & 4294967295)
        i = i + 4
    while i < 64:
        schedule_at = 512 + i * 8
        x = word_load(w, SHA_BASE + (schedule_at - 120))
        y = word_load(w, SHA_BASE + (schedule_at - 16))
        sx = (x >> 7 | x << 25) ^ (x >> 18 | x << 14) ^ x >> 3
        sy = (y >> 17 | y << 15) ^ (y >> 19 | y << 13) ^ y >> 10
        value = word_load(w, SHA_BASE + (schedule_at - 128)) + sx + word_load(w, SHA_BASE + (schedule_at - 56)) + sy & 4294967295
        word_store(w, SHA_BASE + schedule_at, value)
        x = word_load(w, SHA_BASE + (schedule_at - 112))
        y = word_load(w, SHA_BASE + (schedule_at - 8))
        sx = (x >> 7 | x << 25) ^ (x >> 18 | x << 14) ^ x >> 3
        sy = (y >> 17 | y << 15) ^ (y >> 19 | y << 13) ^ y >> 10
        value = word_load(w, SHA_BASE + (schedule_at - 120)) + sx + word_load(w, SHA_BASE + (schedule_at - 48)) + sy & 4294967295
        word_store(w, SHA_BASE + (schedule_at + 8), value)
        x = word_load(w, SHA_BASE + (schedule_at - 104))
        y = word_load(w, SHA_BASE + schedule_at)
        sx = (x >> 7 | x << 25) ^ (x >> 18 | x << 14) ^ x >> 3
        sy = (y >> 17 | y << 15) ^ (y >> 19 | y << 13) ^ y >> 10
        value = word_load(w, SHA_BASE + (schedule_at - 112)) + sx + word_load(w, SHA_BASE + (schedule_at - 40)) + sy & 4294967295
        word_store(w, SHA_BASE + (schedule_at + 16), value)
        x = word_load(w, SHA_BASE + (schedule_at - 96))
        y = word_load(w, SHA_BASE + (schedule_at + 8))
        sx = (x >> 7 | x << 25) ^ (x >> 18 | x << 14) ^ x >> 3
        sy = (y >> 17 | y << 15) ^ (y >> 19 | y << 13) ^ y >> 10
        value = word_load(w, SHA_BASE + (schedule_at - 104)) + sx + word_load(w, SHA_BASE + (schedule_at - 32)) + sy & 4294967295
        word_store(w, SHA_BASE + (schedule_at + 24), value)
        i = i + 4
    a = word_load(w, SHA_BASE + 1024)
    b = word_load(w, SHA_BASE + 1032)
    c = word_load(w, SHA_BASE + 1040)
    d = word_load(w, SHA_BASE + 1048)
    e = word_load(w, SHA_BASE + 1056)
    f = word_load(w, SHA_BASE + 1064)
    g = word_load(w, SHA_BASE + 1072)
    h = word_load(w, SHA_BASE + 1080)
    i = 0
    while i < 64:
        round_at = i * 8
        s1 = (e >> 6 | e << 26) ^ (e >> 11 | e << 21) ^ (e >> 25 | e << 7)
        choose_bits = g ^ e & (f ^ g)
        t1 = h + s1 + choose_bits + word_load(w, SHA_BASE + round_at) + word_load(w, SHA_BASE + (round_at + 512))
        s0 = (a >> 2 | a << 30) ^ (a >> 13 | a << 19) ^ (a >> 22 | a << 10)
        majority = a & b | c & (a | b)
        t2 = s0 + majority
        h = g
        g = f
        f = e
        e = d + t1 & 4294967295
        d = c
        c = b
        b = a
        a = t1 + t2 & 4294967295
        s1 = (e >> 6 | e << 26) ^ (e >> 11 | e << 21) ^ (e >> 25 | e << 7)
        choose_bits = g ^ e & (f ^ g)
        t1 = h + s1 + choose_bits + word_load(w, SHA_BASE + (round_at + 8)) + word_load(w, SHA_BASE + (round_at + 520))
        s0 = (a >> 2 | a << 30) ^ (a >> 13 | a << 19) ^ (a >> 22 | a << 10)
        majority = a & b | c & (a | b)
        t2 = s0 + majority
        h = g
        g = f
        f = e
        e = d + t1 & 4294967295
        d = c
        c = b
        b = a
        a = t1 + t2 & 4294967295
        s1 = (e >> 6 | e << 26) ^ (e >> 11 | e << 21) ^ (e >> 25 | e << 7)
        choose_bits = g ^ e & (f ^ g)
        t1 = h + s1 + choose_bits + word_load(w, SHA_BASE + (round_at + 16)) + word_load(w, SHA_BASE + (round_at + 528))
        s0 = (a >> 2 | a << 30) ^ (a >> 13 | a << 19) ^ (a >> 22 | a << 10)
        majority = a & b | c & (a | b)
        t2 = s0 + majority
        h = g
        g = f
        f = e
        e = d + t1 & 4294967295
        d = c
        c = b
        b = a
        a = t1 + t2 & 4294967295
        s1 = (e >> 6 | e << 26) ^ (e >> 11 | e << 21) ^ (e >> 25 | e << 7)
        choose_bits = g ^ e & (f ^ g)
        t1 = h + s1 + choose_bits + word_load(w, SHA_BASE + (round_at + 24)) + word_load(w, SHA_BASE + (round_at + 536))
        s0 = (a >> 2 | a << 30) ^ (a >> 13 | a << 19) ^ (a >> 22 | a << 10)
        majority = a & b | c & (a | b)
        t2 = s0 + majority
        h = g
        g = f
        f = e
        e = d + t1 & 4294967295
        d = c
        c = b
        b = a
        a = t1 + t2 & 4294967295
        i = i + 4
    word_store(w, SHA_BASE + 1024, word_load(w, SHA_BASE + 1024) + a & 4294967295)
    word_store(w, SHA_BASE + 1032, word_load(w, SHA_BASE + 1032) + b & 4294967295)
    word_store(w, SHA_BASE + 1040, word_load(w, SHA_BASE + 1040) + c & 4294967295)
    word_store(w, SHA_BASE + 1048, word_load(w, SHA_BASE + 1048) + d & 4294967295)
    word_store(w, SHA_BASE + 1056, word_load(w, SHA_BASE + 1056) + e & 4294967295)
    word_store(w, SHA_BASE + 1064, word_load(w, SHA_BASE + 1064) + f & 4294967295)
    word_store(w, SHA_BASE + 1072, word_load(w, SHA_BASE + 1072) + g & 4294967295)
    word_store(w, SHA_BASE + 1080, word_load(w, SHA_BASE + 1080) + h & 4294967295)
    return 0
"""


def sha_source(profile="scalar"):
    """Return the explicit original SHA author profile for one CNF role."""
    if profile == "scalar":
        return _SCALAR
    if profile == "call":
        return _CALL
    raise ValueError("unknown CNF SHA author profile: " + repr(profile))
