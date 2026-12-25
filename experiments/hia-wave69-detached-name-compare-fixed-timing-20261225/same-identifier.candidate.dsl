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
    # Only complete groups wholly inside both original lexical spans.
    # If private record bounds are not established, keep the original loop.
    n = length(s)
    if size >= 8 and size <= 128 and begin <= n and other <= n and size <= n - begin and size <= n - other:
        while size - i >= 8:
            if load_word(s, begin + i) != load_word(s, other + i):
                return 0
            i = i + 8
    while i < size:
        if byte(s, begin + i) != byte(s, other + i):
            return 0
        i = i + 1
    return 1
