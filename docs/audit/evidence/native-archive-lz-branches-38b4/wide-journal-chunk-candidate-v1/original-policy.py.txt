def advance(s: readbuf, o: mutbuf, w: mutbuf) -> u32:
    if length(o) != 128 or length(w) != 4194304:
        return 0
    p = word_load(w, 0)
    r = word_load(w, 8)
    if p < 100:
        return admit_step(s, o, w, p, r)
    if p < 200:
        return running(s, o, w, p, r)
    if p < 250:
        return transfer(s, o, w, p, r)
    if p < 300:
        return hashing(s, o, w, p, r)
    if p >= 1600 and p < 1700:
        return frame_step(s, o, w, p, r)
    if p >= 1000 and p < 1100:
        return journal(s, o, w, p, r)
    if p >= 1100 and p < 1200:
        return archive_step(s, o, w, p, r)
    return dispatch(s, o, w, p, r)

def admit_step(s: readbuf, o: mutbuf, w: mutbuf, p: u64, r: u64) -> u32:
    if p == 0:
        constants(w)
        if request(s, w) == 0:
            return finish(o, w, 65)
        fill_range(w, 3342336, 524288, 0)
        fill_range(w, 3932160, 262144, 0)
        chunk_digest_reset(w)
        return call(o, w, 1, 110, 0, 0, 0, 0, 0, 0, 0)
    if failed(r):
        return finish(o, w, 74)
    if p == 1:
        if uint(s, 8) != 0 and uint(s, 8) != r:
            return finish(o, w, 65)
        return call(o, w, 2, 157, 1, 15, 0, 0, 0, 0, 0)
    if p == 2:
        return call(o, w, 3, 39, 0, 0, 0, 0, 0, 0, 0)
    if p == 3:
        put(w, 16, r)
        return call(o, w, 4, 107, 0, 0, 0, 0, 0, 0, 0)
    if p == 4:
        put(w, 24, r)
        return call(o, w, 5, 5, uint(s, 24), 1200, 0, 0, 0, 0, 12)
    if p == 5:
        if getn(w, 1224, 4) & 61440 != 16384 or getn(w, 1224, 4) & 63 != 0 or getn(w, 1228, 4) != word_load(w, 24):
            return finish(o, w, 65)
        return call(o, w, 6, 5, uint(s, 56), 1200, 0, 0, 0, 0, 12)
    if p == 6:
        if getn(w, 1224, 4) & 61440 != 32768 or getn(w, 1224, 4) & 63 != 0 or getn(w, 1228, 4) != word_load(w, 24) or (word_load(w, 1216) > 1) or (word_load(w, 1248) != 0):
            return finish(o, w, 65)
        return call(o, w, 7, 5, uint(s, 48), 1200, 0, 0, 0, 0, 12)
    if p == 7:
        if getn(w, 1224, 4) & 61440 != 32768 or word_load(w, 1248) != uint(s, 72):
            return finish(o, w, 65)
        return call(o, w, 8, 72, uint(s, 48), 1034, 0, 0, 0, 0, 0)
    if p == 8:
        if r & 15 != 15:
            return finish(o, w, 65)
        return hash_view(o, w, uint(s, 48), 0, uint(s, 72), 9)
    if p == 9:
        if same_input(s, w, 88, 4096, 32) == 0:
            return finish(o, w, 65)
        put(w, 1501000, 0)
        return import_inspect(s, o, w)
    if p == 10:
        at = 128 + word_load(w, 1501000) * 192
        if getn(w, 1224, 4) & 61440 != 32768 or word_load(w, 1248) != uint(s, at + 8):
            return finish(o, w, 65)
        return call(o, w, 11, 72, uint(s, at), 1034, 0, 0, 0, 0, 0)
    if p == 11:
        if r & 15 != 15:
            return finish(o, w, 65)
        at = 128 + word_load(w, 1501000) * 192
        return hash_view(o, w, uint(s, at), 0, uint(s, at + 8), 12)
    if p == 12:
        at = 128 + word_load(w, 1501000) * 192
        if same_input(s, w, at + 32, 4096, 32) == 0:
            return finish(o, w, 65)
        put(w, 1501000, word_load(w, 1501000) + 1)
        return import_inspect(s, o, w)
    if p == 13:
        if word_load(w, 60000) != 3544416814584908104 or word_load(w, 60008) != uint(s, 80) or word_load(w, 60016) != 0 or (word_load(w, 60024) != 0):
            return finish(o, w, 65)
        put(w, 1500000, 32)
        put(w, 1500008, 0)
        return resume(s, o, w, 300)
    return finish(o, w, 65)

def request(s: readbuf, w: mutbuf) -> u64:
    if length(s) < 320 or length(s) > 12416 or uint(s, 0) != 3544423360115067208:
        return 0
    count = uint(s, 64)
    if count == 0 or count > 64 or length(s) != 128 + count * 192 or (uint(s, 120) != 0):
        return 0
    if uint(s, 8) == 1 or uint(s, 8) > 2147483647 or uint(s, 16) == 0:
        return 0
    if uint(s, 72) < 32 or uint(s, 72) > 67108864 or uint(s, 80) == 0 or (uint(s, 80) > 65536):
        return 0
    i = 0
    while i < 5:
        fd = uint(s, 24 + i * 8)
        if fd < 3 or fd > 2147483647:
            return 0
        j = 0
        while j < i:
            if fd == uint(s, 24 + j * 8):
                return 0
            j = j + 1
        i = i + 1
    fast = 0
    cold = 0
    i = 0
    while i < count:
        at = 128 + i * 192
        fd = uint(s, at)
        size = uint(s, at + 8)
        n = uint(s, at + 16)
        if fd < 3 or fd > 2147483647 or size > 67108864 or (n == 0) or (n > 127) or (uint(s, at + 24) != 0):
            return 0
        if fd == uint(s, 24) or fd == uint(s, 48) or fd == uint(s, 56):
            return 0
        j = 0
        while j < 128:
            c = byte(s, at + 64 + j)
            if j < n and (c < 33 or c > 126) or (j >= n and c != 0):
                return 0
            j = j + 1
        j = 0
        while j < i:
            before = 128 + j * 192
            if fd == uint(s, before) or (uint(s, before + 16) == n and input_equal(s, at + 64, before + 64, n) == 1):
                return 0
            j = j + 1
        if fd == uint(s, 32):
            fast = fast + 1
        if fd == uint(s, 40):
            cold = cold + 1
        i = i + 1
    return choose(fast == 1 and cold == 1, 1, 0)

def import_inspect(s: readbuf, o: mutbuf, w: mutbuf) -> u32:
    if word_load(w, 1501000) == uint(s, 64):
        return reading(o, w, uint(s, 48), 60000, 32, 0, 13)
    at = 128 + word_load(w, 1501000) * 192
    return call(o, w, 10, 5, uint(s, at), 1200, 0, 0, 0, 0, 12)

def dispatch(s: readbuf, o: mutbuf, w: mutbuf, p: u64, r: u64) -> u32:
    if failed(r):
        return finish(o, w, 74)
    if p == 300:
        return call(o, w, 301, 228, 1, 1400, 0, 0, 0, 0, 12)
    if p == 301:
        if now(w) >= uint(s, 16):
            return finish(o, w, 124)
        if word_load(w, 1500008) == uint(s, 80):
            if word_load(w, 1500000) != uint(s, 72):
                return finish(o, w, 65)
            return call(o, w, 1050, 74, uint(s, 56), 0, 0, 0, 0, 0, 0)
        if word_load(w, 1500000) > uint(s, 72) or uint(s, 72) - word_load(w, 1500000) < 32:
            return finish(o, w, 65)
        return reading(o, w, uint(s, 48), 1500500, 32, word_load(w, 1500000), 302)
    if p == 302:
        if node(w) == 0:
            return finish(o, w, 65)
        n = word_load(w, 1500032) * 8 + word_load(w, 1500040)
        if n > uint(s, 72) - word_load(w, 1500000) - 32:
            return finish(o, w, 65)
        put(w, 1500048, word_load(w, 1500000) + 32 + n)
        if n == 0:
            return perform(s, o, w)
        return reading(o, w, uint(s, 48), 2097152, n, word_load(w, 1500000) + 32, 303)
    if p == 303:
        return perform(s, o, w)
    if p == 310:
        put(w, 1500064, 1)
        return journal_start(s, o, w)
    if p >= 320 and p <= 323:
        return shared(s, o, w, p, r)
    if p >= 340 and p <= 343:
        return compare_step(s, o, w, p, r)
    if p == 350:
        n = argument(w, 2)
        value = getn(w, 62000, n)
        if value & argument(w, 4) != argument(w, 3) & argument(w, 4):
            return finish(o, w, 1)
        return journal_start(s, o, w)
    if p == 360:
        return seal_buffer(o, w, 4096, 32, 310)
    if p >= 370 and p <= 373:
        return publish_file(s, o, w, p, r)
    if p == 392:
        return number_step(s, o, w, 392)
    if p == 391:
        return result_part(s, o, w, 391)
    if p == 380:
        put(w, 1500104, word_load(w, 1500104) + 1)
        return dropping(s, o, w)
    return finish(o, w, 65)

def node(w: mutbuf) -> u64:
    op = word_load(w, 1500500)
    id = word_load(w, 1500508)
    n = word_load(w, 1500516)
    size = word_load(w, 1500524)
    if op == 0 or op > 17 or n > 128 or (size > 1048576):
        return 0
    if op == 6 or op == 7 or op == 11 or (op == 12):
        if id != 0:
            return 0
    elif id == 0 or id > 4096 or word_load(w, 1048576 + id * 32) != 0:
        return 0
    put(w, 1500016, op)
    put(w, 1500024, id)
    put(w, 1500032, n)
    put(w, 1500040, size)
    put(w, 1500056, 2097152 + n * 8)
    put(w, 1500064, 0)
    put(w, 1500072, 0)
    put(w, 1500080, 0)
    put(w, 144, 0)
    put(w, 152, 0)
    return 1

def argument(w: mutbuf, index: u64) -> u64:
    if index >= word_load(w, 1500032):
        return 18446744073709551615
    return word_load(w, 2097152 + index * 8)

def handle(w: mutbuf, id: u64) -> u64:
    if id == 0 or id > 4096:
        return 0
    at = 1048576 + id * 32
    return choose(word_load(w, at) >= 3, at, 0)

def perform(s: readbuf, o: mutbuf, w: mutbuf) -> u32:
    op = word_load(w, 1500016)
    n = word_load(w, 1500032)
    size = word_load(w, 1500040)
    data = word_load(w, 1500056)
    if op == 1:
        if n != 0 or size == 0 or size > 127:
            return finish(o, w, 65)
        i = 0
        while i < uint(s, 64):
            at = 128 + i * 192
            if uint(s, at + 16) == size and same_input(s, w, at + 64, data, size) == 1:
                put(w, 144, uint(s, at))
                put(w, 152, uint(s, at + 8))
                return journal_start(s, o, w)
            i = i + 1
        return finish(o, w, 65)
    if op == 2:
        if n != 0:
            return finish(o, w, 65)
        return seal_buffer(o, w, data, size, 310)
    if op == 3:
        row = handle(w, argument(w, 0))
        offset = argument(w, 1)
        count = argument(w, 2)
        if n != 3 or size != 0 or row == 0 or (offset > word_load(w, row + 8)):
            return finish(o, w, 65)
        count = choose(count == 18446744073709551615, word_load(w, row + 8) - offset, count)
        if count > word_load(w, row + 8) - offset:
            return finish(o, w, 65)
        view(w, 0, word_load(w, row), offset, count)
        return frame(o, w, 6144, 0, 330000, 1, 310)
    if op == 4:
        if n == 0 or size != 0:
            return finish(o, w, 65)
        i = 0
        while i < n:
            row = handle(w, argument(w, i))
            if row == 0:
                return finish(o, w, 65)
            view(w, i, word_load(w, row), 0, word_load(w, row + 8))
            i = i + 1
        return frame(o, w, 6144, 0, 330000, n, 310)
    if op == 5:
        return run_start(s, o, w)
    if op == 6:
        return compare_step(s, o, w, 340, 0)
    if op == 7:
        row = handle(w, argument(w, 0))
        offset = argument(w, 1)
        count = argument(w, 2)
        if n != 5 or size != 0 or row == 0 or (count == 0) or (count > 8) or (offset > word_load(w, row + 8)) or (count > word_load(w, row + 8) - offset):
            return finish(o, w, 65)
        return reading(o, w, word_load(w, row), 62000, count, offset, 350)
    if op == 8 or op == 16 or op == 17:
        return shared(s, o, w, 320, 0)
    if op == 9 or op == 10 or op == 13:
        row = handle(w, argument(w, 0))
        if n != 1 or size != 0 or row == 0:
            return finish(o, w, 65)
        if op == 13:
            return hash_view(o, w, word_load(w, row), 0, word_load(w, row + 8), 360)
        put(w, 62000, choose(op == 9, word_load(w, row), word_load(w, row + 8)))
        return seal_buffer(o, w, 62000, 8, 310)
    if op == 11:
        if n == 0 or size != 0:
            return finish(o, w, 65)
        put(w, 1500104, 0)
        return dropping(s, o, w)
    if op == 12:
        return publish_file(s, o, w, 370, 0)
    if op == 14:
        return result_part(s, o, w, 390)
    if op == 15:
        return number_step(s, o, w, 390)
    return finish(o, w, 65)

def number_step(s: readbuf, o: mutbuf, w: mutbuf, phase: u64) -> u32:
    if phase == 390:
        row = handle(w, argument(w, 0))
        offset = argument(w, 1)
        width = argument(w, 2)
        if word_load(w, 1500032) != 6 or word_load(w, 1500040) != 0 or row == 0 or (width == 0) or (width > 8) or (argument(w, 3) > 1) or (offset > word_load(w, row + 8)) or (width > word_load(w, row + 8) - offset):
            return finish(o, w, 65)
        return reading(o, w, word_load(w, row), 62000, width, offset, 392)
    value = getn(w, 62000, argument(w, 2))
    amount = argument(w, 4)
    maximum = argument(w, 5)
    if argument(w, 3) == 0:
        if amount > maximum or value > maximum - amount:
            return finish(o, w, 65)
        value = value + amount
    else:
        if value < amount:
            return finish(o, w, 65)
        value = value - amount
        if value > maximum:
            return finish(o, w, 65)
    put(w, 62000, value)
    return seal_buffer(o, w, 62000, 8, 310)

def result_part(s: readbuf, o: mutbuf, w: mutbuf, phase: u64) -> u32:
    row = handle(w, argument(w, 0))
    part = argument(w, 1)
    if phase == 390:
        if word_load(w, 1500032) != 2 or word_load(w, 1500040) != 0 or row == 0 or (word_load(w, row + 24) != 2) or (word_load(w, row + 8) < 64) or (part > 4):
            return finish(o, w, 65)
        return reading(o, w, word_load(w, row), 62000, 64, 0, 391)
    if word_load(w, 62000) != 3544423420244609352 or word_load(w, 62056) != 0 or word_load(w, 62040) > 1:
        return finish(o, w, 65)
    out = word_load(w, 62008)
    err = word_load(w, 62016)
    receipt = word_load(w, 62024)
    shared = word_load(w, 62032)
    request = word_load(w, 62048)
    if out > 16777216 or err > 16777216 or receipt > 4194304 or (shared > 1048576) or (request > 65536) or (word_load(w, row + 8) != 64 + out + err + receipt + shared + request):
        return finish(o, w, 65)
    offset = 64
    size = receipt
    if part == 1:
        offset = offset + receipt
        size = out
    if part == 2:
        offset = offset + receipt + out
        size = err
    if part == 3:
        offset = offset + receipt + out + err
        size = shared
    if part == 4:
        offset = offset + receipt + out + err + shared
        size = request
    view(w, 0, word_load(w, row), offset, size)
    return frame(o, w, 6144, 0, 330000, 1, 310)

def shared(s: readbuf, o: mutbuf, w: mutbuf, p: u64, r: u64) -> u32:
    if p == 320:
        row = handle(w, argument(w, 0))
        operation = word_load(w, 1500016)
        limit = choose(operation == 17, 1048712, choose(operation == 16, 1048584, 1048576))
        if word_load(w, 1500032) != 1 or word_load(w, 1500040) != 0 or row == 0 or (word_load(w, row + 8) > limit):
            return finish(o, w, 65)
        if operation == 16 and word_load(w, row + 8) < 8:
            return finish(o, w, 65)
        if operation == 17 and word_load(w, row + 8) != 1048712:
            return finish(o, w, 65)
        put(w, 1500104, row)
        return call(o, w, 321, 319, 600000, 2, 0, 0, 0, 0, 3)
    if p == 321:
        if r < 3:
            return finish(o, w, 74)
        put(w, 1500112, r)
        return call(o, w, 322, 77, r, choose(word_load(w, word_load(w, 1500104) + 8) == 0, 1, word_load(w, word_load(w, 1500104) + 8)), 0, 0, 0, 0, 0)
    if p == 322:
        row = word_load(w, 1500104)
        return copying(o, w, word_load(w, row), word_load(w, 1500112), 0, word_load(w, row + 8), 323)
    if p == 323:
        put(w, 144, word_load(w, 1500112))
        put(w, 152, word_load(w, word_load(w, 1500104) + 8))
        put(w, 1500064, 1)
        put(w, 1500072, choose(word_load(w, 1500016) == 17, 4, choose(word_load(w, 1500016) == 16, 3, 1)))
        return call(o, w, 1000, 72, word_load(w, 144), 1033, 7, 0, 0, 0, 0)
    return finish(o, w, 65)

def compare_step(s: readbuf, o: mutbuf, w: mutbuf, p: u64, r: u64) -> u32:
    if p == 340:
        a = handle(w, argument(w, 0))
        b = handle(w, argument(w, 1))
        if word_load(w, 1500032) != 3 or word_load(w, 1500040) != 0 or a == 0 or (b == 0) or (argument(w, 2) > 1):
            return finish(o, w, 65)
        if word_load(w, a + 8) != word_load(w, b + 8):
            if argument(w, 2) == 1:
                return journal_start(s, o, w)
            return finish(o, w, 1)
        put(w, 1500104, 0)
        put(w, 1500112, 0)
        return compare_step(s, o, w, 341, 0)
    if p == 341:
        row = handle(w, argument(w, 0))
        if word_load(w, 1500104) == word_load(w, row + 8):
            if argument(w, 2) != word_load(w, 1500112):
                return finish(o, w, 1)
            return journal_start(s, o, w)
        count = minimum(65536, word_load(w, row + 8) - word_load(w, 1500104))
        put(w, 1500120, count)
        return reading(o, w, word_load(w, row), 700000, count, word_load(w, 1500104), 342)
    if p == 342:
        row = handle(w, argument(w, 1))
        return reading(o, w, word_load(w, row), 800000, word_load(w, 1500120), word_load(w, 1500104), 343)
    if p == 343:
        if same(w, 700000, 800000, word_load(w, 1500120)) == 0:
            put(w, 1500112, 1)
        put(w, 1500104, word_load(w, 1500104) + word_load(w, 1500120))
        return resume(s, o, w, 341)
    return finish(o, w, 65)

def dropping(s: readbuf, o: mutbuf, w: mutbuf) -> u32:
    while word_load(w, 1500104) < word_load(w, 1500032):
        row = handle(w, argument(w, word_load(w, 1500104)))
        if row == 0:
            return finish(o, w, 65)
        fd = word_load(w, row)
        own = word_load(w, row + 16)
        put(w, row, 0)
        if own == 1:
            return call(o, w, 380, 3, fd, 0, 0, 0, 0, 0, 0)
        put(w, 1500104, word_load(w, 1500104) + 1)
    return journal_start(s, o, w)

def publish_file(s: readbuf, o: mutbuf, w: mutbuf, p: u64, r: u64) -> u32:
    if p == 370:
        row = handle(w, argument(w, 0))
        size = word_load(w, 1500040)
        if word_load(w, 1500032) != 1 or size == 0 or size > 127 or (row == 0):
            return finish(o, w, 65)
        i = 0
        while i < size:
            c = byte(w, word_load(w, 1500056) + i)
            if (c < 48 or c > 57) and (c < 65 or c > 90) and (c < 97 or c > 122) and (c != 45) and (c != 46) and (c != 95):
                return finish(o, w, 65)
            i = i + 1
        if byte(w, word_load(w, 1500056)) == 46:
            return finish(o, w, 65)
        copyw(w, 62000, word_load(w, 1500056), size)
        store(w, 62000 + size, 0)
        put(w, 1500104, row)
        return call(o, w, 371, 257, uint(s, 24), 62000, 655553, 384, 0, 0, 12)
    if p == 371:
        if r < 3:
            return finish(o, w, 74)
        put(w, 1500112, r)
        row = word_load(w, 1500104)
        return copying(o, w, word_load(w, row), r, 0, word_load(w, row + 8), 372)
    if p == 372:
        return call(o, w, 373, 74, word_load(w, 1500112), 0, 0, 0, 0, 0, 0)
    if p == 373:
        return call(o, w, 1000, 3, word_load(w, 1500112), 0, 0, 0, 0, 0, 0)
    return finish(o, w, 65)

def run_start(s: readbuf, o: mutbuf, w: mutbuf) -> u32:
    image = handle(w, argument(w, 0))
    source = handle(w, argument(w, 1))
    seconds = argument(w, 2)
    shared = argument(w, 3)
    mode = argument(w, 4)
    if word_load(w, 1500032) < 5 or word_load(w, 1500032) > 21 or image == 0 or (source == 0) or (word_load(w, image + 8) < 176) or (mode > 1) or (word_load(w, 1500040) < 8):
        return finish(o, w, 65)
    if seconds != 15 and seconds != 20 and (seconds != 180):
        return finish(o, w, 65)
    if shared != 0:
        row = handle(w, shared)
        if row == 0 or word_load(w, row + 24) != 1 or word_load(w, row + 8) > 1048576:
            return finish(o, w, 65)
    put(w, 520, word_load(w, image))
    put(w, 528, word_load(w, source))
    put(w, 536, mode)
    put(w, 544, seconds)
    put(w, 552, 0)
    if word_load(w, image + 16) == 1:
        return call(o, w, 100, 91, word_load(w, image), 320, 0, 0, 0, 0, 0)
    return resume(s, o, w, 100)

def running(s: readbuf, o: mutbuf, w: mutbuf, p: u64, r: u64) -> u32:
    if p >= 150:
        return run_child(s, o, w, p, r)
    if p == 112 and r == 18446744073709551612:
        return call(o, w, 112, 61, word_load(w, 592), 600, 0, 0, 0, 0, 12)
    if failed(r):
        return finish(o, w, 74)
    if p == 100:
        return call(o, w, 101, 8, word_load(w, 528), 0, 0, 0, 0, 0, 0)
    if p == 101:
        if r != 0:
            return finish(o, w, 65)
        return call(o, w, 102, 319, 600000, 2, 0, 0, 0, 0, 3)
    if p == 102:
        if r < 3:
            return finish(o, w, 74)
        put(w, 560 + word_load(w, 552) * 8, r)
        return call(o, w, 103, 91, r, 384, 0, 0, 0, 0, 0)
    if p == 103:
        put(w, 552, word_load(w, 552) + 1)
        if word_load(w, 552) < 4:
            return call(o, w, 102, 319, 600000, 2, 0, 0, 0, 0, 3)
        return call(o, w, 104, 228, 1, 1400, 0, 0, 0, 0, 12)
    if p == 104:
        if now(w) >= uint(s, 16) or job_request(s, w) == 0:
            return finish(o, w, 65)
        return writing(o, w, word_load(w, 584), 458752, word_load(w, 608), 105)
    if p == 105:
        return call(o, w, 106, 72, word_load(w, 584), 1033, 15, 0, 0, 0, 0)
    if p == 106:
        put(w, 3904, 600024)
        put(w, 3912, 18446744073709551615)
        put(w, 4056, 0)
        put(w, 0, 110)
        put(o, 0, 3904)
        put(o, 8, 2)
        put(o, 16, 4000)
        return 2
    if p == 110:
        return call(o, w, 111, 57, 0, 0, 0, 0, 0, 0, 0)
    if p == 111:
        if r == 0:
            return call(o, w, 150, 157, 1, 15, 0, 0, 0, 0, 0)
        put(w, 592, r)
        return call(o, w, 112, 61, r, 600, 0, 0, 0, 0, 12)
    if p == 112:
        if r != word_load(w, 592):
            return finish(o, w, 74)
        put(w, 1500400, getn(w, 600, 4))
        put(w, 552, 0)
        return call(o, w, 113, 5, word_load(w, 560), 1200, 0, 0, 0, 0, 12)
    if p == 113:
        size = word_load(w, 1248)
        index = word_load(w, 552)
        if getn(w, 1224, 4) & 61440 != 32768 or size > choose(index == 2, 4194304, 16777216):
            return finish(o, w, 74)
        put(w, 1500416 + index * 8, size)
        put(w, 552, index + 1)
        if index < 2:
            return call(o, w, 113, 5, word_load(w, 560 + (index + 1) * 8), 1200, 0, 0, 0, 0, 12)
        if size < choose(word_load(w, 536) == 0, 128, 256):
            put(w, 1500080, 74)
            return make_result(s, o, w)
        return reading(o, w, word_load(w, 576), 5376, choose(word_load(w, 536) == 0, 128, 256), 0, 114)
    if p == 114:
        if custody(w) == 0:
            put(w, 1500080, 74)
        return make_result(s, o, w)
    if p == 115:
        put(w, 1500304, word_load(w, 144))
        put(w, 1500312, word_load(w, 152))
        put(w, 552, 0)
        return call(o, w, 116, 3, word_load(w, 560), 0, 0, 0, 0, 0, 0)
    if p == 116:
        put(w, 552, word_load(w, 552) + 1)
        if word_load(w, 552) < 4:
            return call(o, w, 116, 3, word_load(w, 560 + word_load(w, 552) * 8), 0, 0, 0, 0, 0, 0)
        put(w, 144, word_load(w, 1500304))
        put(w, 152, word_load(w, 1500312))
        put(w, 1500064, 1)
        put(w, 1500072, 2)
        return journal_start(s, o, w)
    return finish(o, w, 65)

def job_request(s: readbuf, w: mutbuf) -> u64:
    at = 458752
    mode = word_load(w, 536)
    argc = word_load(w, word_load(w, 1500056))
    if argc == 0 or argc > 64:
        return 0
    passed = word_load(w, 1500032) - 5 + choose(argument(w, 3) == 0, 0, 1)
    if passed > 16:
        return 0
    if mode == 0:
        put(w, at, 3544405840977021256)
        put(w, at + 8, word_load(w, 16))
        put(w, at + 16, minimum(uint(s, 16), now(w) + word_load(w, 544) * 1000000000))
        put(w, at + 24, word_load(w, 520))
        put(w, at + 32, word_load(w, 528))
        put(w, at + 40, word_load(w, 560))
        put(w, at + 48, word_load(w, 568))
        put(w, at + 56, uint(s, 24))
        put(w, at + 64, word_load(w, 576))
        put(w, at + 72, argc)
        put(w, at + 80, 4)
        put(w, at + 88, 16777216)
        put(w, at + 96, 16777216)
        put(w, at + 104, 3000000000)
        put(w, at + 112, 0)
        put(w, at + 120, 0)
    else:
        put(w, at, 3544428904682965320)
        put(w, at + 8, word_load(w, 16))
        put(w, at + 16, now(w))
        put(w, at + 24, now(w) + word_load(w, 544) * 1000000000)
        put(w, at + 32, word_load(w, 544))
        put(w, at + 40, word_load(w, 520))
        put(w, at + 48, word_load(w, 528))
        put(w, at + 56, word_load(w, 560))
        put(w, at + 64, word_load(w, 568))
        put(w, at + 72, word_load(w, 576))
        put(w, at + 80, uint(s, 24))
        put(w, at + 88, argc)
        put(w, at + 96, 4)
        put(w, at + 104, passed)
        put(w, at + 112, 0)
        put(w, at + 120, 0)
    at = at + 128
    cursor = word_load(w, 1500056) + 8
    end = word_load(w, 1500056) + word_load(w, 1500040)
    i = 0
    while i < argc:
        if cursor > end or end - cursor < 8:
            return 0
        size = word_load(w, cursor)
        cursor = cursor + 8
        if size > 4095 or size > end - cursor or at - 458752 + size + 9 > 65000:
            return 0
        j = 0
        while j < size:
            if byte(w, cursor + j) == 0:
                return 0
            j = j + 1
        at = arg(w, at, cursor, size)
        cursor = cursor + size
        i = i + 1
    if cursor != end:
        return 0
    at = arg(w, at, 600064, 5)
    at = arg(w, at, 600080, 12)
    at = arg(w, at, 600104, 14)
    at = arg(w, at, 600128, 6)
    if mode == 0 and passed != 0:
        put(w, at, 3544407975525435720)
        put(w, at + 8, passed)
        at = at + 16
    if argument(w, 3) != 0:
        put(w, at, word_load(w, handle(w, argument(w, 3))))
        at = at + 8
    i = 5
    while i < word_load(w, 1500032):
        row = handle(w, argument(w, i))
        if row == 0:
            return 0
        put(w, at, word_load(w, row))
        at = at + 8
        i = i + 1
    put(w, 608, at - 458752)
    return choose(at - 458752 <= 65536, 1, 0)

def run_child(s: readbuf, o: mutbuf, w: mutbuf, p: u64, r: u64) -> u32:
    if failed(r) or p == 153:
        return finish(o, w, 127)
    if p == 150:
        return call(o, w, 151, 110, 0, 0, 0, 0, 0, 0, 0)
    if p == 151:
        if r != word_load(w, 16):
            return finish(o, w, 127)
        return call(o, w, 152, 33, word_load(w, 584), 0, 0, 0, 0, 0, 0)
    return call(o, w, 153, 322, choose(word_load(w, 536) == 0, uint(s, 32), uint(s, 40)), 600048, 4000, 4056, 4096, 0, 252)

def custody(w: mutbuf) -> u64:
    if word_load(w, 536) == 0:
        if word_load(w, 1500400) != 0 or word_load(w, 1500432) != 128 or word_load(w, 5376) != 3544423351558687048:
            return 0
        if word_load(w, 5392) != 0 or word_load(w, 5416) != word_load(w, 1500416) or word_load(w, 5424) != word_load(w, 1500416) or (word_load(w, 5432) != word_load(w, 1500424)) or (word_load(w, 5440) != word_load(w, 1500424)):
            return 0
        if word_load(w, 5448) != 0 or word_load(w, 5456) != 0 or word_load(w, 5464) != 0 or (word_load(w, 5472) != 1) or (word_load(w, 5480) != 1) or (word_load(w, 5496) != 1):
            return 0
        return 1
    if word_load(w, 1500400) != 0 and word_load(w, 1500400) != 256 or word_load(w, 5376) != 3544423407124826440:
        return 0
    if word_load(w, 5392) != word_load(w, 592) or word_load(w, 5400) != word_load(w, 16) or word_load(w, 5424) != word_load(w, 544):
        return 0
    if word_load(w, 5384) == 0 and word_load(w, 1500400) != 0 or (word_load(w, 5384) == 1 and word_load(w, 1500400) != 256):
        return 0
    if word_load(w, 5384) > 1 or word_load(w, 5456) != 0 or word_load(w, 5464) != 1 or (word_load(w, 5472) != 1) or (word_load(w, 5480) != 1) or (word_load(w, 5488) != 0) or (word_load(w, 5496) != 0):
        return 0
    if word_load(w, 5512) != 0 or word_load(w, 5544) != 0 or word_load(w, 5552) != 1 or (word_load(w, 5568) != 0) or (word_load(w, 1500432) != 256 + word_load(w, 5520) * 48 + word_load(w, 5504) * 40):
        return 0
    return 1

def make_result(s: readbuf, o: mutbuf, w: mutbuf) -> u32:
    put(w, 6144, 3544423420244609352)
    put(w, 6152, word_load(w, 1500416))
    put(w, 6160, word_load(w, 1500424))
    put(w, 6168, word_load(w, 1500432))
    size = 0
    shared = 0
    if argument(w, 3) != 0:
        row = handle(w, argument(w, 3))
        size = word_load(w, row + 8)
        shared = word_load(w, row)
    put(w, 6176, size)
    put(w, 6184, word_load(w, 536))
    put(w, 6192, word_load(w, 608))
    put(w, 6200, 0)
    view(w, 0, word_load(w, 576), 0, word_load(w, 1500432))
    view(w, 1, word_load(w, 560), 0, word_load(w, 1500416))
    view(w, 2, word_load(w, 568), 0, word_load(w, 1500424))
    if shared != 0:
        view(w, 3, shared, 0, size)
        view(w, 4, word_load(w, 584), 0, word_load(w, 608))
        return frame(o, w, 6144, 64, 330000, 5, 115)
    view(w, 3, word_load(w, 584), 0, word_load(w, 608))
    return frame(o, w, 6144, 64, 330000, 4, 115)

def journal_start(s: readbuf, o: mutbuf, w: mutbuf) -> u32:
    return resume(s, o, w, 1000)

def journal(s: readbuf, o: mutbuf, w: mutbuf, p: u64, r: u64) -> u32:
    if failed(r):
        return finish(o, w, 74)
    if p == 1000:
        put(w, 1501200, 0)
        put(w, 1500200, word_load(w, 144))
        put(w, 1500208, word_load(w, 152))
        put(w, 1500216, word_load(w, 1500064))
        put(w, 1500224, word_load(w, 1500072))
        put(w, 62000, 3544416788815104328)
        put(w, 62008, word_load(w, 1500008))
        put(w, 62016, word_load(w, 1500016))
        put(w, 62024, word_load(w, 1500024))
        put(w, 62032, word_load(w, 1500032))
        put(w, 62040, word_load(w, 1500040))
        put(w, 62048, word_load(w, 152))
        put(w, 62056, word_load(w, 1500080))
        journal_body_size = word_load(w, 1500032) * 8 + word_load(w, 1500040)
        if word_load(w, 1500040) == 0 and journal_body_size != 0 and journal_body_size <= 32:
            copyw(w, 62064, 2097152, journal_body_size)
            return archive_memory(s, o, w, 62000, 64 + journal_body_size, 1002)
        return archive_memory(s, o, w, 62000, 64, 1001)
    if p == 1001:
        return archive_memory(s, o, w, 2097152, word_load(w, 1500032) * 8 + word_load(w, 1500040), 1002)
    if p == 1002:
        if word_load(w, 1500016) == 5 and word_load(w, 1500208) >= 64:
            return reading(o, w, word_load(w, 1500200), 62064, 64, 0, 1003)
        return archive_file(s, o, w, word_load(w, 1500200), word_load(w, 1500208), 1004)
    if p == 1003:
        result_partition(w, word_load(w, 1500208))
        return archive_file(s, o, w, word_load(w, 1500200), word_load(w, 1500208), 1004)
    if p == 1004:
        if word_load(w, 1500080) != 0:
            return finish(o, w, word_load(w, 1500080))
        id = word_load(w, 1500024)
        if id != 0:
            row = 1048576 + id * 32
            put(w, row, word_load(w, 1500200))
            put(w, row + 8, word_load(w, 1500208))
            put(w, row + 16, word_load(w, 1500216))
            put(w, row + 24, word_load(w, 1500224))
        put(w, 1500000, word_load(w, 1500048))
        put(w, 1500008, word_load(w, 1500008) + 1)
        return resume(s, o, w, 300)
    if p == 1050:
        if word_load(w, 1500248) != 1:
            return finish(o, w, 74)
        copyw(w, 4160, 1008000, 1184)
        return sha(o, w, 1053, 2, 1)
    if p == 1053:
        if r != 32:
            return finish(o, w, 74)
        copyw(w, 1500320, 4096, 32)
        return hash_view(o, w, uint(s, 56), 0, word_load(w, 1500128), 1051)
    if p == 1051:
        if same(w, 1500320, 4096, 32) == 0:
            return finish(o, w, 74)
        put(w, 62000, 3544415710778313032)
        put(w, 62008, word_load(w, 1500008))
        put(w, 62016, uint(s, 72))
        put(w, 62024, word_load(w, 1500128))
        copyw(w, 62032, 4096, 32)
        put(w, 1500104, 0)
        return call(o, w, 1052, 1, 1, 62000, 64, 0, 0, 0, 12)
    if p == 1052:
        if r == 0 or r > 64 - word_load(w, 1500104):
            return finish(o, w, 74)
        put(w, 1500104, word_load(w, 1500104) + r)
        if word_load(w, 1500104) < 64:
            return call(o, w, 1052, 1, 1, 62000 + word_load(w, 1500104), 64 - word_load(w, 1500104), 0, 0, 0, 12)
        return finish(o, w, 0)
    return finish(o, w, 65)

def result_partition(w: mutbuf, size: u64) -> u64:
    put(w, 1501200, 0)
    if size < 64 or word_load(w, 62064) != 3544423420244609352 or word_load(w, 62104) > 1 or (word_load(w, 62120) != 0):
        return 0
    position = 64
    put(w, 1501216, position)
    amount = word_load(w, 62088)
    if amount > size - position:
        return 0
    position = position + amount
    put(w, 1501224, position)
    amount = word_load(w, 62072)
    if amount > size - position:
        return 0
    position = position + amount
    put(w, 1501232, position)
    amount = word_load(w, 62080)
    if amount > size - position:
        return 0
    position = position + amount
    put(w, 1501240, position)
    shared = word_load(w, 62096)
    if shared > size - position:
        return 0
    prefix = minimum(8, shared)
    put(w, 1501248, position + prefix)
    position = position + shared
    put(w, 1501256, position)
    amount = word_load(w, 62112)
    if amount > size - position:
        return 0
    position = position + amount
    put(w, 1501264, position)
    if position != size:
        return 0
    put(w, 1501208, 0)
    put(w, 1501200, 1)
    return 1

def archive_count(w: mutbuf, remaining: u64) -> u64:
    count = minimum(16384, remaining)
    if word_load(w, 1501200) != 1:
        return count
    position = word_load(w, 1500264)
    index = word_load(w, 1501208)
    while index < 7:
        end = word_load(w, 1501216 + index * 8)
        if end > position:
            put(w, 1501208, index)
            return minimum(count, end - position)
        index = index + 1
    put(w, 1501208, index)
    return count

def archive_memory(s: readbuf, o: mutbuf, w: mutbuf, buffer: u64, size: u64, after: u64) -> u32:
    if buffer > 4194304 or size > 4194304 - buffer:
        return finish(o, w, 65)
    put(w, 1500256, 0)
    put(w, 1500264, buffer)
    put(w, 1500272, size)
    put(w, 1500280, after)
    return resume(s, o, w, 1100)

def archive_file(s: readbuf, o: mutbuf, w: mutbuf, file: u64, size: u64, after: u64) -> u32:
    put(w, 1500256, file)
    put(w, 1500264, 0)
    put(w, 1500272, size)
    put(w, 1500280, after)
    return resume(s, o, w, 1100)

def archive_step(s: readbuf, o: mutbuf, w: mutbuf, phase: u64, r: u64) -> u32:
    if failed(r):
        return finish(o, w, 74)
    if phase == 1100:
        remaining = word_load(w, 1500272)
        if remaining == 0:
            return resume(s, o, w, word_load(w, 1500280))
        count = archive_count(w, remaining)
        put(w, 1500288, count)
        if word_load(w, 1500256) == 0:
            copyw(w, 700000, word_load(w, 1500264), count)
            return resume(s, o, w, 1101)
        return reading(o, w, word_load(w, 1500256), 700000, count, word_load(w, 1500264), 1101)
    if phase == 1101:
        count = word_load(w, 1500288)
        put(w, 1501288, 0)
        if count >= 64:
            if raw_index_enabled(w, count) == 0:
                return resume(s, o, w, 1140)
            put(w, 1501288, 1)
            fingerprint = chunk_fingerprint(w, 700000, count)
            put(w, 1501280, fingerprint)
            slot = 3932160 + (fingerprint & 4095) * 64
            offset = word_load(w, slot + 8)
            amount = word_load(w, slot + 24)
            if word_load(w, slot) == fingerprint and word_load(w, slot + 16) == count and (offset != 0) and (amount >= 64) and (amount <= 65536):
                offset = offset - 1
                if offset < word_load(w, 1500128) and amount <= word_load(w, 1500128) - offset:
                    put(w, 1501296, offset)
                    put(w, 1501304, amount)
                    copyw(w, 1501320, slot + 32, 32)
                    return reading(o, w, uint(s, 56), 3866624, amount, offset, 1130)
        return resume(s, o, w, 1140)
    if phase == 1130:
        amount = word_load(w, 1501304)
        fingerprint = chunk_fingerprint(w, 3866624, amount)
        slot = chunk_cache_slot(fingerprint)
        if word_load(w, slot) != fingerprint or word_load(w, slot + 8) != word_load(w, 1501296) + 1 or word_load(w, slot + 16) != amount or (same(w, slot + 24, 1501320, 32) == 0):
            return resume(s, o, w, 1140)
        put(w, 1501440, 0)
        put(w, 1501448, fingerprint)
        if chunk_digest_lookup(w, 3866624, amount, fingerprint) == 1:
            put(w, 1501440, 1)
            put(w, 0, 1133)
            put(w, 8, 32)
            return 4
        return sha(o, w, 1131, 0, 1)
    if phase == 1131:
        if r != 0:
            return finish(o, w, 74)
        copyw(w, 65537, 3866624, word_load(w, 1501304))
        return sha(o, w, 1132, 1, word_load(w, 1501304) + 1)
    if phase == 1132:
        if r != 0:
            return finish(o, w, 74)
        return sha(o, w, 1133, 2, 1)
    if phase == 1133:
        if r != 32 or same(w, 4096, 1501320, 32) == 0:
            return finish(o, w, 74)
        if word_load(w, 1501440) == 0:
            chunk_digest_store(w, 3866624, word_load(w, 1501304), word_load(w, 1501448))
        copyw(w, 800000, 3866624, word_load(w, 1501304))
        if unpack_chunk(w, word_load(w, 1501304)) != word_load(w, 1500288) or chunk_equal(w, word_load(w, 1500288)) == 0:
            return resume(s, o, w, 1140)
        put(w, 800000, 3688547331399043400)
        put(w, 800008, word_load(w, 1500288))
        put(w, 800016, 8)
        put(w, 800024, 3)
        put(w, 800032, word_load(w, 1501296))
        put(w, 1500296, 40)
        put(w, 1501104, 0)
        return archive_ready(o, w)
    if phase == 1140:
        amount = pack_chunk(w, word_load(w, 1500288))
        if amount == 0 or unpack_chunk(w, amount) != word_load(w, 1500288) or chunk_equal(w, word_load(w, 1500288)) == 0:
            return finish(o, w, 74)
        put(w, 1500296, amount)
        put(w, 1501104, 0)
        if amount >= 64:
            put(w, 1501112, chunk_fingerprint(w, 800000, amount))
            put(w, 1501104, 1)
            put(w, 1501440, 0)
            if chunk_digest_lookup(w, 800000, amount, word_load(w, 1501112)) == 1:
                put(w, 1501440, 1)
                put(w, 0, 1122)
                put(w, 8, 32)
                return 4
            return sha(o, w, 1120, 0, 1)
        return archive_ready(o, w)
    if phase == 1120:
        if r != 0:
            return finish(o, w, 74)
        copyw(w, 65537, 800000, word_load(w, 1500296))
        return sha(o, w, 1121, 1, word_load(w, 1500296) + 1)
    if phase == 1121:
        if r != 0:
            return finish(o, w, 74)
        return sha(o, w, 1122, 2, 1)
    if phase == 1122:
        if r != 32:
            return finish(o, w, 74)
        if word_load(w, 1501440) == 0:
            chunk_digest_store(w, 800000, word_load(w, 1500296), word_load(w, 1501112))
        copyw(w, 1501160, 4096, 32)
        fingerprint = word_load(w, 1501112)
        slot = chunk_cache_slot(fingerprint)
        amount = word_load(w, 1500296)
        offset = word_load(w, slot + 8)
        if offset != 0 and word_load(w, slot) == fingerprint and (word_load(w, slot + 16) == amount):
            if same(w, slot + 24, 1501160, 32) == 1:
                offset = offset - 1
                if offset < word_load(w, 1500128) and amount <= word_load(w, 1500128) - offset:
                    put(w, 1501120, offset)
                    return reading(o, w, uint(s, 56), 3866624, amount, offset, 1111)
        return archive_ready(o, w)
    if phase == 1111:
        amount = word_load(w, 1500296)
        if same(w, 800000, 3866624, amount) == 0:
            return finish(o, w, 74)
        copyw(w, 800000, 3866624, amount)
        if unpack_chunk(w, amount) != word_load(w, 1500288) or chunk_equal(w, word_load(w, 1500288)) == 0:
            return finish(o, w, 74)
        raw_cache_store(w, word_load(w, 1501120), amount)
        put(w, 800000, 3688547331399043400)
        put(w, 800008, word_load(w, 1500288))
        put(w, 800016, 8)
        put(w, 800024, 3)
        put(w, 800032, word_load(w, 1501120))
        put(w, 1500296, 40)
        put(w, 1501104, 0)
        return archive_ready(o, w)
    if phase == 1110:
        if r != 0:
            return finish(o, w, 74)
        put(w, 1500248, 1)
        copyw(w, 1008000, 4160, 1184)
        return archive_hash(o, w)
    if phase == 1103:
        if r != 0:
            return finish(o, w, 74)
        copyw(w, 1008000, 4160, 1184)
        return writing_at(o, w, uint(s, 56), 800000, word_load(w, 1500296), word_load(w, 1500128), 1104)
    if phase == 1104:
        if word_load(w, 1501104) != 0:
            chunk_cache_store(w, word_load(w, 1501112), word_load(w, 1500128), word_load(w, 1500296))
            copyw(w, chunk_cache_slot(word_load(w, 1501112)) + 24, 1501160, 32)
            raw_cache_store(w, word_load(w, 1500128), word_load(w, 1500296))
        amount = word_load(w, 1500288)
        put(w, 1500240, word_load(w, 1500240) + amount)
        put(w, 1500128, word_load(w, 1500128) + word_load(w, 1500296))
        put(w, 1500264, word_load(w, 1500264) + amount)
        put(w, 1500272, word_load(w, 1500272) - amount)
        return resume(s, o, w, 1100)
    return finish(o, w, 65)

def chunk_digest_reset(w: mutbuf) -> u64:
    fill_range(w, 1501408, 64, 0)
    fill_range(w, 1507328, 65536, 0)
    return 0

def chunk_digest_lookup(w: mutbuf, source: u64, amount: u64, fingerprint: u64) -> u64:
    if amount < 64 or amount > 65536:
        return 0
    index = word_load(w, chunk_cache_slot(fingerprint) + 56)
    if index == 0 or index > 1024:
        return 0
    row = 1507328 + (index - 1) * 64
    if word_load(w, row + 8) != amount or word_load(w, row + 16) != fingerprint:
        return 0
    start = word_load(w, row)
    end = word_load(w, 1501408)
    if start >= end or end - start > 524288:
        return 0
    at = start & 524287
    if at > 524288 - amount or same(w, 1572864 + at, source, amount) == 0:
        return 0
    copyw(w, 4096, row + 24, 32)
    return 1

def chunk_digest_store(w: mutbuf, source: u64, amount: u64, fingerprint: u64) -> u64:
    if amount < 64 or amount > 65536:
        return 0
    start = word_load(w, 1501408)
    if start > 18446744073708961792:
        chunk_digest_reset(w)
        start = 0
    rounded = amount + 7 & 18446744073709551608
    at = start & 524287
    if rounded > 524288 - at:
        start = start + 524288 - at
    end = start + rounded
    first = word_load(w, 1501416)
    count = word_load(w, 1501424)
    while count != 0 and (count == 1024 or end - word_load(w, 1507328 + first * 64) > 524288):
        put(w, 1507328 + first * 64 + 8, 0)
        first = first + 1 & 1023
        count = count - 1
    index = first + count & 1023
    row = 1507328 + index * 64
    put(w, row + 8, 0)
    put(w, row, start)
    put(w, row + 16, fingerprint)
    copyw(w, row + 24, 4096, 32)
    copyw(w, 1572864 + (start & 524287), source, amount)
    put(w, row + 8, amount)
    put(w, 1501408, end)
    put(w, 1501416, first)
    put(w, 1501424, count + 1)
    put(w, chunk_cache_slot(fingerprint) + 56, index + 1)
    return 0

def raw_cache_store(w: mutbuf, offset: u64, amount: u64) -> u64:
    if word_load(w, 1500288) < 64 or amount < 64 or word_load(w, 1501288) == 0:
        return 0
    fingerprint = word_load(w, 1501280)
    slot = 3932160 + (fingerprint & 4095) * 64
    put(w, slot, fingerprint)
    put(w, slot + 8, offset + 1)
    put(w, slot + 16, word_load(w, 1500288))
    put(w, slot + 24, amount)
    copyw(w, slot + 32, 1501160, 32)
    return 0

def archive_ready(o: mutbuf, w: mutbuf) -> u32:
    if word_load(w, 1500248) == 0:
        return sha(o, w, 1110, 0, 1)
    return archive_hash(o, w)

def archive_hash(o: mutbuf, w: mutbuf) -> u32:
    copyw(w, 4160, 1008000, 1184)
    copyw(w, 65537, 800000, word_load(w, 1500296))
    return sha(o, w, 1103, 1, word_load(w, 1500296) + 1)

def now(w: mutbuf) -> u64:
    return word_load(w, 1400) * 1000000000 + word_load(w, 1408)

def input_equal(s: readbuf, a: u64, b: u64, n: u64) -> u64:
    i = 0
    while i < n:
        if byte(s, a + i) != byte(s, b + i):
            return 0
        i = i + 1
    return 1

def raw_index_enabled(w: mutbuf, size: u64) -> u64:
    if length(w) != 4194304 or size < 64 or size > 16384:
        return 1
    first = word_load(w, 700000)
    span = size - 8
    if word_load(w, 700000 + (span >> 3)) != first:
        return 1
    if word_load(w, 700000 + (span * 2 >> 3)) != first:
        return 1
    if word_load(w, 700000 + (span * 3 >> 3)) != first:
        return 1
    if word_load(w, 700000 + (span * 4 >> 3)) != first:
        return 1
    if word_load(w, 700000 + (span * 5 >> 3)) != first:
        return 1
    if word_load(w, 700000 + (span * 6 >> 3)) != first:
        return 1
    if word_load(w, 700000 + span) != first:
        return 1
    return 0

def pack_chunk_rle(w: mutbuf, size: u64) -> u64:
    if size == 0 or size > 65504:
        return 0
    pos = 0
    literal = 0
    output = 800032
    while pos + 24 <= size:
        value = word_load(w, 700000 + pos)
        if value == word_load(w, 700008 + pos) and value == word_load(w, 700016 + pos):
            if pos != literal:
                put(w, output, (pos - literal) * 2)
                move_within(w, output + 8, 700000 + literal, pos - literal)
                output = output + 8 + pos - literal
            count = 3
            while pos + count * 8 + 64 <= size and word_load(w, 700000 + pos + (count + 0) * 8) ^ value | word_load(w, 700000 + pos + (count + 1) * 8) ^ value | word_load(w, 700000 + pos + (count + 2) * 8) ^ value | word_load(w, 700000 + pos + (count + 3) * 8) ^ value | word_load(w, 700000 + pos + (count + 4) * 8) ^ value | word_load(w, 700000 + pos + (count + 5) * 8) ^ value | word_load(w, 700000 + pos + (count + 6) * 8) ^ value | word_load(w, 700000 + pos + (count + 7) * 8) ^ value == 0:
                count = count + 8
            while pos + count * 8 + 8 <= size and word_load(w, 700000 + pos + count * 8) == value:
                count = count + 1
            put(w, output, count * 2 + 1)
            put(w, output + 8, value)
            output = output + 16
            pos = pos + count * 8
            literal = pos
        else:
            pos = pos + 8
    if literal < size:
        put(w, output, (size - literal) * 2)
        move_within(w, output + 8, 700000 + literal, size - literal)
        output = output + 8 + size - literal
    compressed = output - 800032
    mode = 1
    if compressed >= size:
        compressed = size
        mode = 0
        move_within(w, 800032, 700000, size)
    put(w, 800000, 3544432143323187528)
    put(w, 800008, size)
    put(w, 800016, compressed)
    put(w, 800024, mode)
    return 32 + compressed

def unpack_chunk_rle(w: mutbuf, encoded: u64) -> u64:
    if encoded < 33 or encoded > 65536 or (word_load(w, 800000) != 3544432143323187528 and word_load(w, 800000) != 3616489737361115464):
        return 0
    size = word_load(w, 800008)
    payload = word_load(w, 800016)
    mode = word_load(w, 800024)
    if size == 0 or size > 65504 or payload != encoded - 32 or (mode > 1):
        return 0
    if mode == 0:
        if payload != size:
            return 0
        copyw(w, 940000, 800032, size)
        return size
    pos = 800032
    end = 800000 + encoded
    out = 0
    while pos < end:
        if end - pos < 8:
            return 0
        token = word_load(w, pos)
        amount = token >> 1
        pos = pos + 8
        if amount == 0:
            return 0
        if token & 1 == 0:
            if amount > end - pos or amount > size - out:
                return 0
            copyw(w, 940000 + out, pos, amount)
            pos = pos + amount
            out = out + amount
        else:
            if end - pos < 8 or amount > size - out >> 3:
                return 0
            value = word_load(w, pos)
            pos = pos + 8
            byte_value = value & 255
            if value == byte_value * 72340172838076673:
                fill_range(w, 940000 + out, amount * 8, byte_value)
                out = out + amount * 8
            else:
                i = 0
                while i < amount:
                    put(w, 940000 + out, value)
                    out = out + 8
                    i = i + 1
    if pos != end or out != size:
        return 0
    return size

def chunk_equal(w: mutbuf, size: u64) -> u64:
    i = 0
    while i + 64 <= size:
        if word_load(w, 700000 + i + 0) ^ word_load(w, 940000 + i + 0) | word_load(w, 700000 + i + 8) ^ word_load(w, 940000 + i + 8) | word_load(w, 700000 + i + 16) ^ word_load(w, 940000 + i + 16) | word_load(w, 700000 + i + 24) ^ word_load(w, 940000 + i + 24) | word_load(w, 700000 + i + 32) ^ word_load(w, 940000 + i + 32) | word_load(w, 700000 + i + 40) ^ word_load(w, 940000 + i + 40) | word_load(w, 700000 + i + 48) ^ word_load(w, 940000 + i + 48) | word_load(w, 700000 + i + 56) ^ word_load(w, 940000 + i + 56) != 0:
            return 0
        i = i + 64
    while i + 8 <= size:
        if word_load(w, 700000 + i) != word_load(w, 940000 + i):
            return 0
        i = i + 8
    while i < size:
        if byte(w, 700000 + i) != byte(w, 940000 + i):
            return 0
        i = i + 1
    return 1

def pack_lz(w: mutbuf, size: u64, best: u64) -> u64:
    fill_range(w, 3276800, 16384, 0)
    pos = 0
    literal = 0
    output = 0
    while pos + 8 <= size:
        value = word_load(w, 700000 + pos)
        dictionary_fold = value ^ value >> 26
        slot = (dictionary_fold ^ dictionary_fold >> 13 ^ value >> 52) & 8191
        at = 3276800 + slot * 2
        previous = word_load(w, at) & 65535
        store(w, at, pos + 1 & 255)
        store(w, at + 1, pos + 1 >> 8)
        matched = 0
        if previous != 0:
            candidate = previous - 1
            if candidate < pos and word_load(w, 700000 + candidate) == value:
                matched = 8
                while pos + matched + 8 <= size and word_load(w, 700000 + pos + matched) == word_load(w, 700000 + candidate + matched):
                    matched = matched + 8
                while pos + matched < size and byte(w, 700000 + pos + matched) == byte(w, 700000 + candidate + matched):
                    matched = matched + 1
        if matched >= 8:
            count = pos - literal
            needed = 5
            if count != 0:
                needed = needed + 3 + count
            if output + needed >= best:
                return 0
            if count != 0:
                store(w, 880000 + output, 0)
                store(w, 880001 + output, count & 255)
                store(w, 880002 + output, count >> 8)
                move_within(w, 880003 + output, 700000 + literal, count)
                output = output + 3 + count
            distance = pos - (previous - 1)
            store(w, 880000 + output, 1)
            store(w, 880001 + output, matched & 255)
            store(w, 880002 + output, matched >> 8)
            store(w, 880003 + output, distance & 255)
            store(w, 880004 + output, distance >> 8)
            output = output + 5
            pos = pos + matched
            literal = pos
        else:
            pos = pos + 1
    if literal != size:
        count = size - literal
        if output + 3 + count >= best:
            return 0
        store(w, 880000 + output, 0)
        store(w, 880001 + output, count & 255)
        store(w, 880002 + output, count >> 8)
        move_within(w, 880003 + output, 700000 + literal, count)
        output = output + 3 + count
    if output == 0 or output >= best:
        return 0
    return output

def pack_chunk(w: mutbuf, size: u64) -> u64:
    result = pack_chunk_rle(w, size)
    if result == 0:
        return 0
    put(w, 800000, 3616489737361115464)
    best = result - 32
    if best < 64:
        return result
    compressed = pack_lz(w, size, best)
    if compressed == 0:
        return result
    move_within(w, 800032, 880000, compressed)
    put(w, 800016, compressed)
    put(w, 800024, 2)
    return 32 + compressed

def unpack_chunk(w: mutbuf, encoded: u64) -> u64:
    if encoded < 33 or encoded > 65536:
        return 0
    magic = word_load(w, 800000)
    if magic != 3544432143323187528 and magic != 3616489737361115464:
        return 0
    size = word_load(w, 800008)
    payload = word_load(w, 800016)
    mode = word_load(w, 800024)
    if size == 0 or size > 65504 or payload != encoded - 32 or (mode > 2):
        return 0
    if mode < 2:
        return unpack_chunk_rle(w, encoded)
    if magic != 3616489737361115464:
        return 0
    pos = 800032
    end = 800000 + encoded
    out = 0
    while pos < end:
        if end - pos < 3:
            return 0
        token_word = word_load(w, pos)
        token = token_word & 255
        amount = token_word >> 8 & 65535
        pos = pos + 3
        if amount == 0:
            return 0
        if token == 0:
            if amount > end - pos or amount > size - out:
                return 0
            move_within(w, 940000 + out, pos, amount)
            pos = pos + amount
            out = out + amount
        else:
            if token != 1 or amount < 8 or end - pos < 2:
                return 0
            distance = word_load(w, pos) & 65535
            pos = pos + 2
            if distance == 0 or distance > out or amount > size - out:
                return 0
            copy_forward(w, 940000 + out, 940000 + out - distance, amount, distance)
            out = out + amount
    if pos != end or out != size:
        return 0
    return size

def copy_forward(w: mutbuf, to: u64, source: u64, size: u64, distance: u64) -> u64:
    if distance != 0 and to >= source and (to - source == distance) and (to <= length(w)) and (size <= length(w) - to):
        first = choose(distance < size, distance, size)
        move_within(w, to, source, first)
        written = first
        while written < size:
            amount = choose(written < size - written, written, size - written)
            move_within(w, to + written, to, amount)
            written = written + amount
        return 0
    i = 0
    if distance >= 8:
        while i + 8 <= size:
            value = word_load(w, source + i)
            store(w, to + i, value & 255)
            store(w, to + i + 1, value >> 8 & 255)
            store(w, to + i + 2, value >> 16 & 255)
            store(w, to + i + 3, value >> 24 & 255)
            store(w, to + i + 4, value >> 32 & 255)
            store(w, to + i + 5, value >> 40 & 255)
            store(w, to + i + 6, value >> 48 & 255)
            store(w, to + i + 7, value >> 56 & 255)
            i = i + 8
    while i < size:
        store(w, to + i, byte(w, source + i))
        i = i + 1
    return 0

def chunk_fingerprint(w: mutbuf, start: u64, size: u64) -> u64:
    value = 14695981039346656037
    at = 0
    while size - at >= 64:
        value = (value ^ word_load(w, start + at)) * 1099511628211
        value = (value ^ word_load(w, start + at + 8)) * 1099511628211
        value = (value ^ word_load(w, start + at + 16)) * 1099511628211
        value = (value ^ word_load(w, start + at + 24)) * 1099511628211
        value = (value ^ word_load(w, start + at + 32)) * 1099511628211
        value = (value ^ word_load(w, start + at + 40)) * 1099511628211
        value = (value ^ word_load(w, start + at + 48)) * 1099511628211
        value = (value ^ word_load(w, start + at + 56)) * 1099511628211
        at = at + 64
    while size - at >= 8:
        value = (value ^ word_load(w, start + at)) * 1099511628211
        at = at + 8
    while at < size:
        value = (value ^ byte(w, start + at)) * 1099511628211
        at = at + 1
    return value

def chunk_cache_slot(fingerprint: u64) -> u64:
    return 3342336 + (fingerprint & 8191) * 64

def chunk_cache_store(w: mutbuf, fingerprint: u64, offset: u64, amount: u64) -> u64:
    slot = chunk_cache_slot(fingerprint)
    put(w, slot, fingerprint)
    put(w, slot + 8, offset + 1)
    put(w, slot + 16, amount)
    return 0

def writing(o: mutbuf, w: mutbuf, fd: u64, buffer: u64, count: u64, resume: u64) -> u32:
    return writing_at(o, w, fd, buffer, count, 0, resume)

def writing_at(o: mutbuf, w: mutbuf, fd: u64, buffer: u64, count: u64, offset: u64, resume: u64) -> u32:
    if count == 0:
        put(w, 0, resume)
        put(w, 8, 0)
        return 4
    put(w, 768, fd)
    put(w, 776, buffer)
    put(w, 784, count)
    put(w, 792, offset)
    put(w, 800, resume)
    return call(o, w, 200, 18, fd, buffer, count, offset, 0, 0, 12)

def reading(o: mutbuf, w: mutbuf, fd: u64, buffer: u64, count: u64, offset: u64, resume: u64) -> u32:
    put(w, 808, fd)
    put(w, 816, buffer)
    put(w, 824, count)
    put(w, 832, offset)
    put(w, 840, resume)
    return call(o, w, 201, 17, fd, buffer, count, offset, 0, 0, 12)

def copying(o: mutbuf, w: mutbuf, source: u64, target: u64, offset: u64, count: u64, resume: u64) -> u32:
    if count == 0:
        put(w, 0, resume)
        put(w, 8, 0)
        return 4
    put(w, 848, source)
    put(w, 856, target)
    put(w, 864, count)
    put(w, 872, offset)
    put(w, 880, resume)
    return call(o, w, 202, 40, target, source, 872, count, 0, 0, 48)

def transfer(s: readbuf, o: mutbuf, w: mutbuf, phase: u64, r: u64) -> u32:
    if phase == 200:
        if r == 18446744073709551612:
            return call(o, w, 200, 18, word_load(w, 768), word_load(w, 776), word_load(w, 784), word_load(w, 792), 0, 0, 12)
        if failed(r) or r == 0 or r > word_load(w, 784):
            return finish(o, w, 74)
        put(w, 776, word_load(w, 776) + r)
        put(w, 784, word_load(w, 784) - r)
        put(w, 792, word_load(w, 792) + r)
        if word_load(w, 784) != 0:
            return call(o, w, 200, 18, word_load(w, 768), word_load(w, 776), word_load(w, 784), word_load(w, 792), 0, 0, 12)
        return resume(s, o, w, word_load(w, 800))
    if phase == 201:
        if r == 18446744073709551612:
            return call(o, w, 201, 17, word_load(w, 808), word_load(w, 816), word_load(w, 824), word_load(w, 832), 0, 0, 12)
        if failed(r) or r == 0 or r > word_load(w, 824):
            return finish(o, w, 74)
        put(w, 816, word_load(w, 816) + r)
        put(w, 824, word_load(w, 824) - r)
        put(w, 832, word_load(w, 832) + r)
        if word_load(w, 824) != 0:
            return call(o, w, 201, 17, word_load(w, 808), word_load(w, 816), word_load(w, 824), word_load(w, 832), 0, 0, 12)
        return resume(s, o, w, word_load(w, 840))
    if phase == 202:
        if r == 18446744073709551612:
            return call(o, w, 202, 40, word_load(w, 856), word_load(w, 848), 872, word_load(w, 864), 0, 0, 48)
        if failed(r) or r == 0 or r > word_load(w, 864):
            return finish(o, w, 74)
        put(w, 864, word_load(w, 864) - r)
        if word_load(w, 864) != 0:
            return call(o, w, 202, 40, word_load(w, 856), word_load(w, 848), 872, word_load(w, 864), 0, 0, 48)
        return resume(s, o, w, word_load(w, 880))
    if failed(r):
        return finish(o, w, 74)
    if phase == 210:
        if r < 3:
            return finish(o, w, 74)
        put(w, 888, r)
        return call(o, w, 213, 91, r, 384, 0, 0, 0, 0, 0)
    if phase == 213:
        return writing(o, w, word_load(w, 888), word_load(w, 904), word_load(w, 912), 211)
    if phase == 211:
        return call(o, w, 212, 72, word_load(w, 888), 1033, 15, 0, 0, 0, 0)
    if phase == 212:
        put(w, 144, word_load(w, 888))
        put(w, 152, word_load(w, 912))
        return resume(s, o, w, word_load(w, 896))
    return finish(o, w, 65)

def seal_buffer(o: mutbuf, w: mutbuf, buffer: u64, count: u64, resume: u64) -> u32:
    if buffer > 4194304 or count > 4194304 - buffer:
        return finish(o, w, 65)
    put(w, 896, resume)
    put(w, 904, buffer)
    put(w, 912, count)
    return call(o, w, 210, 319, 600000, 2, 0, 0, 0, 0, 3)

def hash_view(o: mutbuf, w: mutbuf, file: u64, offset: u64, size: u64, resume: u64) -> u32:
    put(w, 40, file)
    put(w, 48, size)
    put(w, 56, 0)
    put(w, 64, offset)
    put(w, 72, resume)
    return sha(o, w, 250, 0, 1)

def hashing(s: readbuf, o: mutbuf, w: mutbuf, phase: u64, r: u64) -> u32:
    if phase == 250 or phase == 252:
        if r != 0:
            return finish(o, w, 74)
        if word_load(w, 56) == word_load(w, 48):
            return sha(o, w, 253, 2, 1)
        return call(o, w, 251, 17, word_load(w, 40), 65537, minimum(65536, word_load(w, 48) - word_load(w, 56)), word_load(w, 64) + word_load(w, 56), 0, 0, 12)
    if phase == 251:
        if r == 18446744073709551612:
            return call(o, w, 251, 17, word_load(w, 40), 65537, minimum(65536, word_load(w, 48) - word_load(w, 56)), word_load(w, 64) + word_load(w, 56), 0, 0, 12)
        if failed(r) or r == 0 or r > minimum(65536, word_load(w, 48) - word_load(w, 56)):
            return finish(o, w, 74)
        put(w, 56, word_load(w, 56) + r)
        return sha(o, w, 252, 1, r + 1)
    if phase == 253:
        if r != 32:
            return finish(o, w, 74)
        return resume(s, o, w, word_load(w, 72))
    return finish(o, w, 65)

def frame(o: mutbuf, w: mutbuf, header: u64, size: u64, parts: u64, count: u64, after: u64) -> u32:
    if count > 128 or size > 65536:
        return finish(o, w, 65)
    put(w, 3080, after)
    put(w, 3088, parts)
    put(w, 3096, count)
    put(w, 3104, 0)
    put(w, 3112, header)
    put(w, 3120, size)
    put(w, 3128, size)
    put(w, 3136, 0)
    return call(o, w, 1600, 319, 600000, 2, 0, 0, 0, 0, 3)

def frame_step(s: readbuf, o: mutbuf, w: mutbuf, phase: u64, r: u64) -> u32:
    if phase == 1600:
        if r < 3:
            return finish(o, w, 74)
        put(w, 3072, r)
        return call(o, w, 1607, 91, r, 384, 0, 0, 0, 0, 0)
    if phase == 1607:
        return writing(o, w, word_load(w, 3072), word_load(w, 3112), word_load(w, 3120), 1601)
    if phase == 1601:
        return call(o, w, 1602, 8, word_load(w, 3072), word_load(w, 3120), 0, 0, 0, 0, 0)
    if phase == 1602 or phase == 1603:
        if phase == 1602 and r != word_load(w, 3120):
            return finish(o, w, 74)
        if phase == 1603:
            put(w, 3104, word_load(w, 3104) + 1)
        if word_load(w, 3104) == word_load(w, 3096):
            return call(o, w, 1604, 72, word_load(w, 3072), 1033, 15, 0, 0, 0, 0)
        row = word_load(w, 3088) + word_load(w, 3104) * 24
        if word_load(w, row) < 3 or word_load(w, row + 16) > 67108864 or word_load(w, 3128) > 67108864 - word_load(w, row + 16):
            return finish(o, w, 65)
        if word_load(w, 3136) != 0:
            if word_load(w, 3128) + word_load(w, row + 16) > 67108856:
                return finish(o, w, 65)
            put(w, 6144, word_load(w, row + 16))
            return writing_at(o, w, word_load(w, 3072), 6144, 8, word_load(w, 3128), 1605)
        put(w, 3128, word_load(w, 3128) + word_load(w, row + 16))
        return copying(o, w, word_load(w, row), word_load(w, 3072), word_load(w, row + 8), word_load(w, row + 16), 1603)
    if phase == 1605:
        put(w, 3128, word_load(w, 3128) + 8)
        return call(o, w, 1606, 8, word_load(w, 3072), word_load(w, 3128), 0, 0, 0, 0, 0)
    if phase == 1606:
        if r != word_load(w, 3128):
            return finish(o, w, 74)
        row = word_load(w, 3088) + word_load(w, 3104) * 24
        put(w, 3128, word_load(w, 3128) + word_load(w, row + 16))
        return copying(o, w, word_load(w, row), word_load(w, 3072), word_load(w, row + 8), word_load(w, row + 16), 1603)
    if phase == 1604:
        put(w, 144, word_load(w, 3072))
        put(w, 152, word_load(w, 3128))
        return resume(s, o, w, word_load(w, 3080))
    return finish(o, w, 65)

def view(w: mutbuf, index: u64, file: u64, offset: u64, size: u64) -> u64:
    put(w, 330000 + index * 24, file)
    put(w, 330008 + index * 24, offset)
    put(w, 330016 + index * 24, size)
    return 0

def resume(s: readbuf, o: mutbuf, w: mutbuf, phase: u64) -> u32:
    put(w, 0, phase)
    put(w, 8, 0)
    return 4

def sha(o: mutbuf, w: mutbuf, phase: u64, operation: u64, count: u64) -> u32:
    store(w, 65536, operation)
    put(w, 0, phase)
    put(o, 0, count)
    return 3

def call(o: mutbuf, w: mutbuf, phase: u64, number: u64, a: u64, b: u64, c: u64, d: u64, e: u64, f: u64, mask: u64) -> u32:
    if length(w) >= 8 and length(o) >= 64:
        word_store(w, 0, phase)
        word_store(o, 0, number)
        word_store(o, 8, a)
        word_store(o, 16, b)
        word_store(o, 24, c)
        word_store(o, 32, d)
        word_store(o, 40, e)
        word_store(o, 48, f)
        word_store(o, 56, mask)
        return 1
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

def finish(o: mutbuf, w: mutbuf, code: u64) -> u32:
    return call(o, w, 99999, 60, code, 0, 0, 0, 0, 0, 0)

def minimum(a: u64, b: u64) -> u64:
    return choose(a < b, a, b)

def arg(w: mutbuf, at: u64, source: u64, count: u64) -> u64:
    put(w, at, count)
    copyw(w, at + 8, source, count)
    store(w, at + 8 + count, 0)
    return at + 9 + count

def same(w: mutbuf, a: u64, b: u64, count: u64) -> u64:
    i = 0
    if a <= length(w) and b <= length(w) and (count <= length(w) - a) and (count <= length(w) - b):
        while i + 8 <= count:
            if word_load(w, a + i) != word_load(w, b + i):
                return 0
            i = i + 8
    while i < count:
        if byte(w, a + i) != byte(w, b + i):
            return 0
        i = i + 1
    return 1

def same_input(s: readbuf, w: mutbuf, a: u64, b: u64, count: u64) -> u64:
    i = 0
    if a <= length(s) and b <= length(w) and (count <= length(s) - a) and (count <= length(w) - b):
        while i + 8 <= count:
            if word_load(s, a + i) != word_load(w, b + i):
                return 0
            i = i + 8
    while i < count:
        if byte(s, a + i) != byte(w, b + i):
            return 0
        i = i + 1
    return 1

def copyw(w: mutbuf, target: u64, source: u64, count: u64) -> u64:
    if target <= length(w) and source <= length(w) and (count <= length(w) - target) and (count <= length(w) - source):
        if target <= source and count <= source - target or (source <= target and count <= target - source):
            move_within(w, target, source, count)
            return 0
    i = 0
    while i < count:
        store(w, target + i, byte(w, source + i))
        i = i + 1
    return 0

def failed(value: u64) -> bool:
    return value >> 63 != 0

def uint(s: readbuf, at: u64) -> u64:
    return word_load(s, at)

def get(w: mutbuf, at: u64) -> u64:
    return word_load(w, at)

def getn(w: mutbuf, at: u64, count: u64) -> u64:
    i = 0
    value = 0
    while i < count:
        value = value | byte(w, at + i) << i * 8
        i = i + 1
    return value

def put(w: mutbuf, at: u64, value: u64) -> u64:
    if at <= length(w) and 8 <= length(w) - at:
        word_store(w, at, value)
        return 0
    store(w, at, value >> 0 & 255)
    store(w, at + 1, value >> 8 & 255)
    store(w, at + 2, value >> 16 & 255)
    store(w, at + 3, value >> 24 & 255)
    store(w, at + 4, value >> 32 & 255)
    store(w, at + 5, value >> 40 & 255)
    store(w, at + 6, value >> 48 & 255)
    store(w, at + 7, value >> 56 & 255)
    return 0

def constants(w: mutbuf) -> u64:
    put(w, 600000, 7236281173031348584)
    put(w, 600008, 474080899117)
    put(w, 600024, 7236281173031348584)
    put(w, 600032, 110416787694381)
    put(w, 600048, 0)
    put(w, 600064, 263206486352)
    put(w, 600080, 6137917272620941644)
    put(w, 600088, 942491220)
    put(w, 600104, 4845112664518509388)
    put(w, 600112, 61767104615726)
    put(w, 600128, 74029486398036)
    return 0
