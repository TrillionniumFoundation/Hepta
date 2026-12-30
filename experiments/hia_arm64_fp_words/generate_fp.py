# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Development-time authoring for the three HIA modules. Use a fresh process."""
from pathlib import Path
import runpy
import sys


PREFIX = "hia-asm.v1 hepta.hia.program."
TAG = PREFIX + "fp64_words_research.v1 "
ORDINARY = PREFIX + "v9 "


def token(name, tag):
    code = f"\ndef {name}(s:readbuf,p:u64) -> u64:\n"
    code += f"    if p+{len(tag)} > length(s):\n        return 0\n"
    for i in range(0, len(tag), 8):
        j = min(i, len(tag)-8)
        value = int.from_bytes(tag[j:j+8].encode(), "little")
        code += f"    if load_word(s,p+{j}) != {value}:\n        return 0\n"
    return code + "    return 1\n"


def copy(text, index, indent):
    return "".join(" "*indent+f"store(o,{index}+{i},{b})\n" for i,b in enumerate(text.encode()))


def dialect():
    # Prefix and replacements shrink. p always points into the original input.
    code = token("fp_header", TAG)
    for op in ("add", "mul"):
        code += token("fp_"+op, "f64.bits."+op+".rne(")
        code += token("wrap_"+op, "int."+op+".wrap")
    return code + f"""
def reframe(s:readbuf,o:mutbuf) -> u32:
    n = length(s)
    if n > 65536:
        return 0
{copy(ORDINARY, "0", 4)}    p = {len(TAG)}
    dst = {len(ORDINARY)}
    while p < n:
        if wrap_mul(s,p) == 1 or wrap_add(s,p) == 1:
            return 0
        if fp_mul(s,p) == 1 and byte(s,p-1) == 32:
{copy("int.mul.wrap", "dst", 12)}            p = p+16
            dst = dst+12
        elif fp_add(s,p) == 1 and byte(s,p-1) == 32:
{copy("int.add.wrap", "dst", 12)}            p = p+16
            dst = dst+12
        else:
            store(o,dst,byte(s,p))
            p = p+1
            dst = dst+1
    return 1073741824+dst
"""


def extend(emit, once, ops):
    body = once(emit.BODY, "    if widen(core_admission(s, o, w))",
                "    mode = load_word(w, 0)\n    if widen(core_admission(s, o, w))")
    body = once(body, "    fill_range(w, META, 1024, 0)", """    fill_range(w, META, 1024, 0)
    store_word(w, META + 96, mode)
    if mode == 1:
        if count(w, field(w, 0, K_functions)) != 1 or child(w, field(w, 0, K_exports)) != NONE:
            return INVALID
        fun = child(w, field(w, 0, K_functions))
        args = field(w, fun, K_params)
        results = field(w, fun, K_returns)
        if count(w, args) != 2 or count(w, results) != 1:
            return INVALID
        if value_type(w, child(w, args)) != 15 or value_type(w, next_node(w, child(w, args))) != 16:
            return INVALID
        if type_id(w, child(w, results)) != 7:
            return INVALID""")
    body = once(body, "def exported(w:mutbuf, fn:u64) -> u64:", """def exported(w:mutbuf, fn:u64) -> u64:
    if load_word(w, META + 96) == 1:
        return 1""")
    start = "\n    op = opcode(w, field(w, ins, K_op))\n"
    body = once(body, start, start+"""    if load_word(w, META + 96) == 1 and research_op(op) == 0:
        return 0
""")
    body = once(body, "    bits = width(to_type)", """    bits = width(to_type)
    if load_word(w, META + 96) == 1 and (op == OP_int_add_wrap or op == OP_int_mul_wrap):
        if to_type != 8 or from_type != 8:
            return 0
        emit(w, 0xd53b4402)
        emit(w, 0xd53b4423)
        emit(w, 0xd51b441f)
        emit(w, 0xd51b443f)
        emit(w, 0x9e670000)
        emit(w, 0x9e670021)
        emit(w, choose(op == OP_int_mul_wrap, 0x1e610800, 0x1e612800))
        emit(w, 0x9e660000)
        emit(w, 0xd51b4423)
        emit(w, 0xd51b4402)
        return 1""")
    body += "\ndef research_op(op:u64) -> u64:\n"
    for name in ops + ("int.add.wrap", "int.mul.wrap"):
        body += "    if op == OP_" + name.replace(".", "_") + ":\n        return 1\n"
    emit.BODY = body + "    return 0\n"


def source(root, prior, owned, typed, wide, out):
    sys.path[:0] = [str(prior), str(root)]
    import extend_owned
    from model_owned import once
    import object_writer
    import route
    ops = runpy.run_path(str(root/"experiments/hia_fp64_words/generate.py"))["OPS"]
    route.PROGRAM = once(route.PROGRAM, "    if n > 10:", """    if fp_header(s,0) == 1:
        return reframe(s,o)
    if n > 10:""") + dialect()
    (out/"route").write_bytes(route.source(root))

    program = once(object_writer.PROGRAM, "    cursor = 8816", "    cursor = 8848")
    program = once(program, "0x540009e8", "0x54001288")
    words = (0x36f7f760, 0xf94013e9, 0x12007400, 0xa90103e9, 0xd2a0790a,
             0xd2800029, 0xf9000149, 0x17ffffa7)
    end = "    word(o,8812,0xd65f03c0)\n"
    object_writer.PROGRAM = once(program, end, end+"".join(
        f"    word(o,{8816+4*i},{value:#x})\n" for i, value in enumerate(words)))
    (out/"writer").write_bytes(object_writer.source(root))

    original = extend_owned.extend

    def include_fp(emit, transform):
        original(emit, transform)
        extend(emit, transform, ops)

    extend_owned.extend = include_fp
    (out/"emit").write_bytes(extend_owned.source(root, owned, typed, wide))


if __name__ == "__main__":
    source(*(Path(p).resolve(strict=True) for p in sys.argv[1:]))
