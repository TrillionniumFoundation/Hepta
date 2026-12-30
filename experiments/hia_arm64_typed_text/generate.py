# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Rebuild the HIA source in a fresh interpreter. No target program input."""
from pathlib import Path
import sys


def once(body, marker, replacement):
    if body.count(marker) != 1:
        raise ValueError(marker)
    return body.replace(marker, replacement)


def source(root, owned):
    sys.path.insert(0, str(owned))
    sys.path.insert(0, str(root))
    import emit
    from tools import generate_hia_program_shape as shape
    shape.PROGRAM = once(shape.PROGRAM, "get(w, 8) * 4", "get(w, 8) * 3")
    emit.OPS += ("bit.or", "bool.or", "bit.not", "int.shl.checked", "buffer.load.u64.le",
                 "buffer.store.u64.le", "int.neg.checked", "int.rem.checked")
    body = once(emit.BODY, "        while p < bound:", """        negative = choose(byte(s, p) == 45, 1, 0)
        p = p + negative
        while p < bound:""")
    body = once(body, "    emit(w, 0xd2800000 | ((n & 65535) << 5))", """        if negative == 1:
            n = 0 - n
    emit(w, 0xd2800000 | ((n & 65535) << 5))""")
    body = once(body, "    elif op == OP_buffer_len:", """    elif op == OP_buffer_load_u64_le or op == OP_buffer_store_u64_le:
        emit(w, 0xeb01005f)
        guard(w, 9, 2)
        emit(w, 0xcb020024)
        emit(w, 0xf100209f)
        guard(w, 2, 2)
        emit(w, choose(op == OP_buffer_load_u64_le, 0xf8626800, 0xf8226803))
    elif op == OP_buffer_len:""")
    body = once(body, "get(w, 8) > 17000", "get(w, 8) > 18000")
    start = body.index("    if signed == 1 or to_type")
    end = body.index("    if op == OP_int_add_wrap:", start)
    body = body[:start] + """    if signed == 1 or to_type == 3 or to_type == 4:
        if op == OP_int_cast:
            if cast_mode(w, child(w, attrs)) == 1:
                if signed == 0 or (to_type != 3 and to_type != 4):
                    return 0
                if to_type == 3:
                    return fit_signed_word(w)
                return 1
        elif op == OP_int_div_checked or op == OP_int_rem_checked:
            emit(w, 0xb5000041)
            emit(w, 0xd42000a0)
            emit(w, 0xb100043f)
            if to_type == 3:
                emit(w, 0x540000c1)
                emit(w, 0xd2b00002)
                emit(w, 0x93407c42)
            else:
                emit(w, 0x540000a1)
                emit(w, 0xd2f00002)
            emit(w, 0xeb02001f)
            guard(w, 1, 4)
            if op == OP_int_rem_checked:
                emit(w, 0x9ac10c02)
                emit(w, 0x9b018040)
            else:
                emit(w, 0x9ac10c00)
            return 1
        elif op != OP_select and (op < OP_compare_eq or op > OP_compare_ge):
            if op == OP_int_mul_checked:
                emit(w, 0x9b417c02)
                emit(w, 0x9b017c00)
                emit(w, 0xeb80fc5f)
                guard(w, 0, 4)
                if to_type == 3:
                    return fit_signed_word(w)
                return 1
            if op == OP_int_sub_checked:
                emit(w, choose(to_type == 3, 0xcb010000, 0xeb010000))
            elif op == OP_int_add_checked:
                emit(w, 0xab010000)
            elif op == OP_int_neg_checked:
                emit(w, 0xeb0003e0)
            else:
                return 0
            if to_type == 3:
                return fit_signed_word(w)
            guard(w, 7, 4)
            return 1
""" + body[end:]
    body = once(body, "    elif op == OP_int_shr_checked:", """    elif op == OP_int_shl_checked or op == OP_int_shr_checked:""")
    body = once(body, "        emit(w, 0x9ac12400)", """        emit(w, choose(op == OP_int_shl_checked, 0x9ac12000, 0x9ac12400))""")
    body = once(body, "    elif op == OP_bit_xor:", """    elif op == OP_bit_not:
        emit(w, 0xaa2003e0)
    elif op == OP_bit_or or op == OP_bool_or:
        emit(w, 0xaa010000)
    elif op == OP_int_rem_checked:
        emit(w, 0xb5000041)
        emit(w, 0xd42000a0)
        emit(w, 0x9ac10802)
        emit(w, 0x9b018040)
    elif op == OP_bit_xor:""")
    # Only non-leading entry blocks require an extra branch. The relocation
    # refers to the block identity, so backedges to entry skip argument setup.
    emit.OPS += ("bool.not", "buffer.fill", "buffer.copy")
    body = once(body, "    param = child(w, field(w, b, K_params))", """    first = b
    while b != NONE and same_text(w, field(w, b, K_id), field(w, fn, K_entry)) == 0:
        b = next_node(w, b)
    if b == NONE:
        return 0
    store_word(w, META + 80, b)
    param = child(w, field(w, b, K_params))""")
    body = once(body, """    if same_text(w, field(w, b, K_id), field(w, fn, K_entry)) == 0:
        return 0""", "    b = first")
    body = once(body, """    if enter_values(w, field(w, b, K_params), 1) == 0:
        return 0""", """    entry = load_word(w, META + 80)
    if enter_values(w, field(w, entry, K_params), 1) == 0:
        return 0
    if entry != b:
        reloc(w, 0x14000000, entry)""")
    body = once(body, "    elif op == OP_bit_not:", "    elif op == OP_bit_not or op == OP_bool_not:")
    body = once(body, "    elif op == OP_buffer_fill_range:", """    elif op == OP_buffer_copy:
        emit(w, 0xaa0403e6)
        emit(w, 0xd2800004)
        emit(w, 0xd2800005)
        range_op(w, 0)
    elif op == OP_buffer_fill:
        emit(w, 0xaa0203e4)
        emit(w, 0xaa0103e3)
        emit(w, 0xd2800002)
        fill_bytes(w)
    elif op == OP_buffer_fill_range:""")
    emit.BODY = body + """
def fit_signed_word(w:mutbuf) -> u64:
    emit(w, 0x93407c01)
    emit(w, 0xeb01001f)
    guard(w, 0, 4)
    return 1
"""
    return emit.source(root)


if __name__ == "__main__":
    sys.stdout.buffer.write(source(*(Path(p).resolve(strict=True) for p in sys.argv[1:])))
