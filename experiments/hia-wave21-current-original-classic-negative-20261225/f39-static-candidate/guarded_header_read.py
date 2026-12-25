"""Explicit classic v9 author-text alternative only; never selected by default."""
OLD = '''def state_get32(w:mutbuf, at:u64) -> u64:
    value = byte(w, at)
    value = value | (byte(w, at + 1) << 8)
    value = value | (byte(w, at + 2) << 16)
    value = value | (byte(w, at + 3) << 24)
    return value
'''
NEW = '''def state_get32(w:mutbuf, at:u64) -> u64:
    size = length(w)
    if at <= size and 8 <= size - at:
        return load_word(w, at) & 4294967295
    value = byte(w, at)
    value = value | (byte(w, at + 1) << 8)
    value = value | (byte(w, at + 2) << 16)
    value = value | (byte(w, at + 3) << 24)
    return value
'''
def explicit_classic_author_text(original, *, byte_word_io=False):
    if type(original) is not str or type(byte_word_io) is not bool or byte_word_io:
        raise ValueError("candidate is restricted to explicit classic v9 source authoring")
    if original.count(OLD) != 1:
        raise ValueError("exact original state_get32 source anchor required")
    return original.replace(OLD, NEW, 1)
