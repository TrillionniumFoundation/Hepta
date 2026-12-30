# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Create the HIA source for one explicit Darwin target in a fresh interpreter."""
from hashlib import sha256
from pathlib import Path
import sys

TARGETS = {"arm64-apple-macos13": (1, 13), "arm64-apple-ios16.0": (2, 16)}

# The caller first assigns symbols, places code starting at scratch offset 64
# and resolves every branch. All function bodies stay in the same section.
MACH = """
def object_file(w:mutbuf, o:mutbuf) -> u64:
    text_end = load_word(w, PC)
    functions = field(w, 0, K_functions)
    n = count(w, functions)
    if n == 0 or text_end <= 64 or text_end > 524288:
        return 0
    size = text_end - 64
    syms = (320 + size + 7) & 4294967288
    strings = syms + 16*n
    if strings >= 1048576:
        return 0
    fill_range(o, 0, 1048576, 0)
    pos = 64
    while pos < text_end:
        store_word(o, pos + 256, load_word(w, IMAGE+pos))
        pos = pos+8
    index = 0
    cursor = strings+1
    binding = 0
    locals_count = 0
    while binding < 2:
        fn = child(w, functions)
        while fn != NONE:
            if exported(w, fn) == binding:
                name = field(w, fn, K_name)
                if count(w, name) + 2 > 1048576 - cursor:
                    return 0
                entry = syms + 16*index
                store_word(o, entry, (cursor-strings) | ((14 + binding) << 32) | (1 << 40))
                store_word(o, entry+8, slot(w, fn)-64)
                store(o, cursor, 95)
                cursor = cursor+1
                j = 0
                while j < count(w, name):
                    store(o, cursor, byte(w, get(w, 64+56*name+24)+j))
                    cursor = cursor + 1
                    j = j + 1
                cursor = cursor + 1
                index = index + 1
            fn = next_node(w, fn)
        if binding == 0:
            locals_count = index
        binding = binding + 1
    used = (cursor + 7) & 4294967288
    if index != n or used > 1048576:
        return 0
    store_word(o, 0, 0x0100000cfeedfacf)
    store_word(o, 8, 1 << 32)
    store_word(o, 16, 4 | (280 << 32))
    store_word(o, 32, 25 | (152 << 32))
    store_word(o, 64, size)
    store_word(o, 72, 320)
    store_word(o, 80, size)
    store_word(o, 88, 7 | (7 << 32))
    store_word(o, 96, 1)
    store_word(o, 104, 0x747865745f5f)
    store_word(o, 120, 0x545845545f5f)
    store_word(o, 144, size)
    store_word(o, 152, 320 | (4 << 32))
    store_word(o, 160, syms)
    store_word(o, 168, 0x80000400)
    store_word(o, 184, 50 | (24 << 32))
    store_word(o, 192, PLATFORM | (MINIMUM << 48))
    store_word(o, 208, 2 | (24 << 32))
    store_word(o, 216, syms | (n << 32))
    store_word(o, 224, strings | ((used-strings) << 32))
    store_word(o, 232, 11 | (80 << 32))
    store_word(o, 240, locals_count << 32)
    store_word(o, 248, locals_count | ((n-locals_count) << 32))
    store_word(o, 256, n)
    return used
"""


def create(root, owned, typed, target):
    platform, minimum = TARGETS[target]
    sys.path[:0] = [str(typed), str(owned), str(root)]
    for path, pin in (
        (owned/"emit.py", "7da5ef4837b643f5849a6a53be795690458625c79c298f9305ae953ba7999b30"),
        (typed/"generate.py", "91e958de950c1beaa7e946dfb40c079e402eff3e709d57e5b786ac1ed3fbb561"),
    ):
        if sha256(path.read_bytes()).hexdigest() != pin:
            raise ValueError(path.name)
    import generate
    import emit
    once = generate.once
    # Each page touches memory before the next SP decrement. Only the bottom
    # record at [SP,SP+16) is live. HIA edge temporaries begin at SP+16.
    text = emit.BODY
    if text.count("emit(w, 0xf90003fe)") != 2 or text.count("emit(w, 0xf94003fe)") != 2:
        raise ValueError("frame shape")
    text = text.replace("emit(w, 0xf90003fe)", "emit(w, 0xa9007bfd)")
    text = text.replace("emit(w, 0xf94003fe)", "emit(w, 0xa9407bfd)")
    text = once(text, "        emit(w, 0x910043ea)",
                "        emit(w, 0x910003fd)\n        emit(w, 0x910043ea)")
    text = once(text, "    b = child(w, blocks)\n    if enter_values",
                "    emit(w, 0x910003fd)\n    b = child(w, blocks)\n    if enter_values")
    before = text[:text.index("def object_file(")]
    after = text[text.index("def section("):]
    emit.BODY = before + MACH.replace("PLATFORM", str(platform)).replace("MINIMUM", str(minimum)) + after
    return generate.source(root, owned)


if __name__ == "__main__":
    sys.stdout.buffer.write(create(*(Path(x).resolve(strict=True) for x in sys.argv[1:4]), sys.argv[4]))
