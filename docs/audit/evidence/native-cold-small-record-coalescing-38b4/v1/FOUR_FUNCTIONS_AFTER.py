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
        if journal_body_size != 0 and journal_body_size <= 1024:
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
