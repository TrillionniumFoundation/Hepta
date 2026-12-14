def put(w:mutbuf, at:u64, value:u64) -> u64:
    # The full checked word is equivalent only when all eight bytes fit.
    # Short destinations retain the original ordered prefix writes and fault.
    available = length(w)
    if at <= available and 8 <= available - at:
        word_store(w, at, value)
        return 0
    i = 0
    while i < 8:
        store(w, at + i, value & 255)
        value = value >> 8
        i = i + 1
    return 0
