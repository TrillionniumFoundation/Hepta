# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Author the higher-capacity HIA emitter in a fresh Python process."""
import inspect
from pathlib import Path
import sys


def extend(emit, once):
    from tools import generate_hia_program_shape as shape
    shape.PROGRAM = once(shape.PROGRAM, "put(o, 48, 262144)", "put(o, 48, 1048576)")
    body = once(emit.BODY,"length(o) < 4194304 or length(w) < 4194304 or length(s) > 262144",
                "length(o) < 33554432 or length(w) < 16777216 or length(s) > 1048576")
    body = once(body,"get(w, 8) > 18000","get(w, 8) > 112000")
    body = once(body,"count(w, blocks) > 96","count(w, blocks) > 512")
    # Up to fourteen internal words in x0..x9 and x13..x16. The arena uses
    # x10:x11 and the AAPCS64/high-slot adapters reserve x12.
    i = body.index("def enter_values(")
    j = body.index("def generate_function(")
    part = body[i:j]
    if part.count("if reg >= 10 or (bits == 128 and reg >= 9)") != 2:
        raise ValueError("register contract")
    part = part.replace("if reg >= 10 or (bits == 128 and reg >= 9)",
                        "if reg >= 14 or (bits == 128 and reg >= 13)")
    part = part.replace("mem(w, 1, reg,", "mem(w, 1, actual(reg),")
    part = part.replace("mem(w, 0, reg,", "mem(w, 0, actual(reg),")
    part = part.replace("narrow(w, reg, bits)", "narrow(w, actual(reg), bits)")
    part = once(part, "0x93407c00 | (reg << 5) | reg",
                "0x93407c00 | (actual(reg) << 5) | actual(reg)")
    body = body[:i] + part + body[j:] + """
def actual(reg:u64) -> u64:
    return choose(reg < 10, reg, reg+3)
"""
    body = once(body,"    if load_word(w, WRAP) == 1:", """    if load_word(w, WRAP) == 1 and get(w, 8) > 18000:
        emit(w, 0xd280800c)
        emit(w, 0xd14007ff)
        emit(w, 0xf90003fe)
        emit(w, 0xf100058c)
        emit(w, 0x54ffffa1)
        emit(w, 0x910043ea)
        emit(w, 0x915003eb)
        emit(w, 0x94000004)
        emit(w, 0xf94003fe)
        emit(w, 0x915003ff)
        emit(w, 0xd65f03c0)
    elif load_word(w, WRAP) == 1:""")
    emit.BODY = once(body,"    emit(w, 0xd2820008)",
                     "    emit(w, choose(get(w, 8) > 18000, 0xd2a00808, 0xd2820008))")


def source(root, owned, typed, wide):
    sys.path[:0] = [str(owned), str(typed), str(wide)]
    import emit
    import generate
    import expand
    original = inspect.getsource(emit.source)
    original = generate.once(original, "MAP=1500000, META=1900000, FIX=2000000, IMAGE=2200000, CALL=3000000",
                             "MAP=8388608, META=10485760, FIX=10551296, IMAGE=11534336, CALL=12582912")

    def render(root):
        extend(emit, generate.once)
        namespace = dict(vars(emit))
        exec(original,namespace)
        return namespace["source"](root)

    emit.source = render
    return expand.source(root,owned,typed)


if __name__ == "__main__":
    sys.stdout.buffer.write(source(*(Path(p).resolve(strict=True) for p in sys.argv[1:])))
