# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Widen the AAPCS64 profile without rewriting the incoming HIA declarations."""
from pathlib import Path
import sys


def extend(emit, once):
    body = once(emit.BODY, "if here >= 24576", "if here >= 65536")
    body = once(body, "    return emit(w, choose(read == 1, 0xf94003e0, 0xf90003e0)", """    if offset >= 32768:
        emit(w, 0x914023ec)
        return emit(w, choose(read == 1, 0xf9400180, 0xf9000180) | (((offset - 32768) >> 3) << 10) | reg)
    return emit(w, choose(read == 1, 0xf94003e0, 0xf90003e0)""")
    body = once(body, """    if words > 8:
        public = 0""", """    store_word(w, META + 88, 0)
    if words > 8:
        public = 0
        if exported(w, fn) == 1:
            if words > 128 or count(w, field(w, fn, K_effects)) != 0:
                return 0
            if count(w, field(w, fn, K_blocks)) != 1 or count(w, returns) != 1:
                return 0
            if type_id(w, child(w, returns)) != 7:
                return 0
            v = child(w, field(w, b, K_params))
            while v != NONE:
                if value_type(w, v) != 7:
                    return 0
                v = next_node(w, v)
            store_word(w, META + 88, 1)
            public = 1""")
    body = once(body, "        if count(w, field(w, b, K_params)) > 32 or prepare(",
                """        limit = choose(load_word(w, META + 88) == 1, 128, 63)
        if count(w, field(w, b, K_params)) > limit or prepare(""")
    body = once(body, "    if enter_values(w, field(w, entry, K_params), 1) == 0:",
                """    if load_word(w, META + 88) == 1:
        wide_params(w, field(w, entry, K_params))
    elif enter_values(w, field(w, entry, K_params), 1) == 0:""")
    body = once(body, "        if target == NONE or reloc(w, 0x94000000, target) == 0:",
                """        if target == NONE:
            return 0
        if exported(w, target) == 1 and count(w, field(w, ins, K_args)) > 8:
            return 0
        if reloc(w, 0x94000000, target) == 0:""")
    # Parameter i >= 8 occupies a fresh 8-byte slot above the caller SP.
    # x12 and x8 are scratch. At most 128 local parameter slots, all below 32 KiB.
    emit.BODY = body + """
def wide_params(w:mutbuf, array:u64) -> u64:
    emit(w, 0x914003ec | ((load_word(w, PAGES)+1) << 10))
    index = 0
    v = child(w, array)
    while v != NONE:
        if index < 8:
            narrow(w, index, 32)
            mem(w, 0, index, slot(w, v))
        else:
            emit(w, 0xb9400188 | ((index-8) << 11))
            mem(w, 0, 8, slot(w, v))
        index = index + 1
        v = next_node(w, v)
    return 1
"""


def source(root, owned, typed):
    sys.path[:0] = [str(owned), str(typed)]
    import emit
    import generate
    old = emit.source

    def render(root):
        extend(emit, generate.once)
        return old(root)

    emit.source = render
    return generate.source(root, owned)


if __name__ == "__main__":
    sys.stdout.buffer.write(source(*(Path(p).resolve(strict=True) for p in sys.argv[1:])))
