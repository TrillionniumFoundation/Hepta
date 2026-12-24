"""Author a HIA-native assembly-to-Core representation frontend.

The resulting image parses text and writes JSON itself. Successful syntax
translation grants no Core admission or executable authority: the existing
whole-program verifier is still mandatory.
"""
from __future__ import annotations
import ast
from pathlib import Path
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions
from tools.generate_hia_assembly_v2_frontend import SOURCE as V2_SOURCE
from tools.generate_hia_json_preflight import SOURCE as JSON_SOURCE

ROOT = Path(__file__).resolve().parents[1]
SOURCE_PATH = ROOT / 'examples/hia_bootstrap/assembly_core_frontend.hepta'

# Header words hold output/error/version/counts/parser phase and source
# positions. JSON scanner state [4096,4768) and keys [8192,40960) are disjoint.
SOURCE = r'''
def parse(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(w) < 65536:
        return 4294967293
    if length(s) > 1048576:
        return 4294967294
    positions = 0
    if load_word(w, 136) == 1:
        positions = 1
    fill_range(w, 0, 256, 0)
    store_word(w, 136, positions)
    valid = text_valid(s)
    if valid != 0:
        return valid
    start = 0
    number = 1
    while start < length(s):
        stop = start
        while stop < length(s) and byte(s, stop) != 10:
            stop = stop + 1
        end = stop
        if end > start and byte(s, end - 1) == 13:
            end = end - 1
        store_word(w, 112, number)
        store_word(w, 120, start)
        store_word(w, 216, 0)
        result = line(s, o, w, start, end)
        if result != 0:
            return result
        if load_word(w, 8) != 0:
            return load_word(w, 8)
        if load_word(w, 16) == 2 and load_word(w, 216) != 0:
            width = load_word(w, 216)
            total = load_word(w, 224) + width
            rows = load_word(w, 248) + 1
            if width > 16385 or total > 1048576 or rows >= 16384:
                return 4294967294
            store_word(w, 224, total)
            store_word(w, 248, rows)
        start = stop + 1
        number = number + 1
    if load_word(w, 48) != 1:
        return 4294967295
    if load_word(w, 24) == 0:
        emit(o, w, L_empty_functions)
    else:
        emit(o, w, L_close_module)
    if load_word(w, 8) != 0:
        return load_word(w, 8)
    return load_word(w, 0)

def line(s:readbuf, o:mutbuf, w:mutbuf, start:u64, end:u64) -> u64:
    start = ascii_space(s, start, end)
    end = ascii_trim(s, start, end)
    if start == end:
        return 0
    phase = load_word(w, 48)
    if phase == 0:
        if byte(s, start) == 35:
            store_word(w, 56, 1)
            return 0
        return header(s, o, w, start, end)
    if load_word(w, 16) == 2:
        end = ascii_trim(s, start, comment_end(s, start, end))
        if start == end:
            return 0
    if phase == 1:
        if matches(s, start, end, L_exports) == 1:
            if load_word(w, 24) != 0 or load_word(w, 56) != 0:
                return 4294967295
            close = close_paren(s, start + 7, end)
            if close + 1 != end:
                return 4294967295
            emit(o, w, L_exports_json)
            mark(w, 2, 2, 0, start, end, 18446744073709551615, 18446744073709551615, 1)
            result = list_json(s, o, w, start + 8, close, 0, 0)
            store_word(w, 216, 10 + load_word(w, 232))
            store_word(w, 56, 1)
            return result
        return function(s, o, w, start, end)
    if matches(s, start, end, L_end) == 1 and end - start == 3:
        if phase != 4:
            return 4294967295
        emit(o, w, L_close_function)
        store_word(w, 216, 4)
        store_word(w, 48, 1)
        return 0
    if matches(s, start, end, L_block) == 1 and space(s, start + 5, end) > start + 5:
        return block(s, o, w, start, end)
    if phase != 3:
        return 4294967295
    return operation(s, o, w, start, end)

def header(s:readbuf, o:mutbuf, w:mutbuf, start:u64, end:u64) -> u64:
    version = 0
    if matches(s, start, end, L_v1) == 1:
        version = 1
    if matches(s, start, end, L_v2) == 1:
        version = 2
    if version == 0 or start + 10 >= end or space(s, start + 10, end) == start + 10:
        return 4294967295
    if version == 1 and load_word(w, 56) != 0:
        return 4294967295
    if version == 2:
        end = ascii_trim(s, start, comment_end(s, start, end))
    schema = space(s, start + 10, end)
    if schema + 20 >= end or matches(s, schema, end, L_core) == 0:
        return 4294967295
    revision = byte(s, schema + 19)
    if revision < 54 or revision > 57:
        return 4294967295
    module = space(s, schema + 20, end)
    if module == schema + 20 or module == end or name_end(s, module, end) != end:
        return 4294967295
    emit(o, w, L_schema)
    copy(s, o, w, schema, schema + 20)
    emit(o, w, L_module)
    copy(s, o, w, module, end)
    append(o, w, 34)
    store_word(w, 16, version)
    store_word(w, 48, 1)
    store_word(w, 56, 0)
    store_word(w, 128, revision)
    store_word(w, 216, 33 + end - module)
    mark(w, 1, 1, 0, module, end, module, end, 0)
    return 0

def function(s:readbuf, o:mutbuf, w:mutbuf, start:u64, end:u64) -> u64:
    if matches(s, start, end, L_fn) == 0 or space(s, start + 2, end) == start + 2:
        return 4294967295
    count = load_word(w, 24)
    if count >= 256:
        return 4294967294
    name = space(s, start + 2, end)
    open = name_end(s, name, end)
    close = close_paren(s, open, end)
    if open == name or close == 18446744073709551615:
        return 4294967295
    store_word(w, 24, count + 1)
    store_word(w, 48, 2)
    store_word(w, 96, 0)
    store_word(w, 160, name)
    store_word(w, 168, open)
    store_word(w, 216, 30 + open - name)
    mark(w, 3, 3, 0, start, end, 18446744073709551615, 18446744073709551615, 1)
    if count == 0:
        emit(o, w, L_functions)
    else:
        append(o, w, 44)
    emit(o, w, L_name)
    copy(s, o, w, name, open)
    emit(o, w, L_params)
    result = list_json(s, o, w, open + 1, close, 1, 11)
    store_word(w, 216, load_word(w, 216) + load_word(w, 232))
    if result != 0:
        return result
    store_word(w, 64, open + 1)
    store_word(w, 72, close)
    at = space(s, close + 1, end)
    if matches(s, at, end, L_arrow) == 0:
        return 4294967295
    open = space(s, at + 2, end)
    close = close_paren(s, open, end)
    if close == 18446744073709551615:
        return 4294967295
    emit(o, w, L_returns)
    result = list_json(s, o, w, open + 1, close, 0, 0)
    store_word(w, 216, load_word(w, 216) + load_word(w, 232))
    if result != 0:
        return result
    at = space(s, close + 1, end)
    if at == close + 1 or matches(s, at, end, L_effects) == 0:
        return 4294967295
    open = at + 7
    close = close_paren(s, open, end)
    if close == 18446744073709551615:
        return 4294967295
    emit(o, w, L_effects_json)
    result = list_json(s, o, w, open + 1, close, 0, 0)
    store_word(w, 216, load_word(w, 216) + load_word(w, 232))
    if result != 0:
        return result
    at = space(s, close + 1, end)
    if at == close + 1 or matches(s, at, end, L_entry) == 0:
        return 4294967295
    name = at + 6
    close = name_end(s, name, end)
    if close == name or close >= end or byte(s, close) != 41:
        return 4294967295
    emit(o, w, L_entry_json)
    copy(s, o, w, name, close)
    append(o, w, 34)
    store_word(w, 80, name)
    store_word(w, 88, close)
    store_word(w, 216, load_word(w, 216) + close - name)
    at = space(s, close + 1, end)
    if at == end and at != close + 1:
        return 4294967295
    if at != end:
        if at == close + 1 or matches(s, at, end, L_loans) == 0 or load_word(w, 128) < 56:
            return 4294967295
        close = close_paren(s, at + 12, end)
        if close + 1 != end:
            return 4294967295
        result = json_region(s, w, at + 13, close, 257, 2)
        if result != 0:
            return result
        if loans(s, w, at + 13, close) == 0:
            return 4294967295
        emit(o, w, L_loans_json)
        copy(s, o, w, at + 13, close)
        store_word(w, 216, load_word(w, 216) + 15 + json_size(s, at + 13, close))
    emit(o, w, L_blocks)
    return 0
def block(s:readbuf, o:mutbuf, w:mutbuf, start:u64, end:u64) -> u64:
    if load_word(w, 48) == 3:
        return 4294967295
    count = load_word(w, 32)
    if count >= 4096:
        return 4294967294
    name = space(s, start + 5, end)
    open = name_end(s, name, end)
    close = close_paren(s, open, end)
    if open == name or close + 1 != end:
        return 4294967295
    if load_word(w, 96) != 0:
        append(o, w, 44)
    store_word(w, 96, load_word(w, 96) + 1)
    store_word(w, 48, 3)
    store_word(w, 176, name)
    store_word(w, 184, open)
    store_word(w, 216, 9 + open - name)
    mark(w, 4, 4, 0, start, end, 18446744073709551615, 18446744073709551615, 1)
    emit(o, w, L_id)
    copy(s, o, w, name, open)
    emit(o, w, L_params)
    at = space(s, open + 1, close)
    result = 0
    if at < close and byte(s, at) == 42 and space(s, at + 1, close) == close:
        if load_word(w, 16) != 2 or equal(s, name, open, load_word(w, 80), load_word(w, 88)) == 0:
            return 4294967295
        store_word(w, 192, open + 1)
        store_word(w, 200, close)
        result = list_json(s, o, w, load_word(w, 64), load_word(w, 72), 1, 26)
    else:
        result = list_json(s, o, w, open + 1, close, 1, 12)
    if result != 0:
        return result
    emit(o, w, L_ops)
    store_word(w, 216, load_word(w, 216) + load_word(w, 232))
    store_word(w, 32, count + 1)
    store_word(w, 104, 0)
    return 0

def operation(s:readbuf, o:mutbuf, w:mutbuf, start:u64, end:u64) -> u64:
    if matches(s, start, end, L_ret) == 1:
        close = close_paren(s, start + 3, end)
        if close + 1 != end:
            return 4294967295
        emit(o, w, L_ret_json)
        result = list_json(s, o, w, start + 4, close, 0, 15)
        store_word(w, 216, 8 + load_word(w, 232))
        if result != 0:
            return result
        emit(o, w, L_close_term)
        mark(w, 6, 6, 0, start, end, 18446744073709551615, 18446744073709551615, 1)
        store_word(w, 48, 4)
        return 0
    if matches(s, start, end, L_jump) == 1 and space(s, start + 4, end) > start + 4:
        emit(o, w, L_jump_json)
        store_word(w, 216, 10)
        next = target(s, o, w, space(s, start + 4, end), end, 21)
        if next != end:
            return 4294967295
        emit(o, w, L_close_term)
        mark(w, 6, 6, 0, start, end, 18446744073709551615, 18446744073709551615, 1)
        store_word(w, 48, 4)
        return 0
    if matches(s, start, end, L_branch) == 1 and space(s, start + 6, end) > start + 6:
        at = space(s, start + 6, end)
        stop = name_end(s, at, end)
        if stop == at or space(s, stop, end) == stop:
            return 4294967295
        emit(o, w, L_branch_json)
        copy(s, o, w, at, stop)
        mark(w, 8, 19, 0, at, stop, at, stop, 0)
        store_word(w, 216, 16 + stop - at)
        emit(o, w, L_then)
        next = target(s, o, w, space(s, stop, end), end, 22)
        if next == 18446744073709551615 or space(s, next, end) == next:
            return 4294967295
        emit(o, w, L_else)
        next = target(s, o, w, space(s, next, end), end, 23)
        if next != end:
            return 4294967295
        emit(o, w, L_close_branch)
        mark(w, 6, 6, 0, start, end, 18446744073709551615, 18446744073709551615, 1)
        store_word(w, 48, 4)
        return 0
    if matches(s, start, end, L_trap) == 1 and space(s, start + 4, end) > start + 4:
        at = space(s, start + 4, end)
        if at == end or name_end(s, at, end) != end:
            return 4294967295
        emit(o, w, L_trap_json)
        copy(s, o, w, at, end)
        emit(o, w, L_close_trap)
        store_word(w, 216, 8 + end - at)
        mark(w, 6, 6, 0, start, end, 18446744073709551615, 18446744073709551615, 1)
        store_word(w, 48, 4)
        return 0
    return instruction(s, o, w, start, end)

def instruction(s:readbuf, o:mutbuf, w:mutbuf, start:u64, end:u64) -> u64:
    equal_at = start
    while equal_at < end and byte(s, equal_at) != 61:
        equal_at = equal_at + 1
    if equal_at == start or equal_at == end:
        return 4294967295
    count = load_word(w, 40)
    if count >= 16384:
        return 4294967294
    mark(w, 5, 5, 0, start, end, 18446744073709551615, 18446744073709551615, 1)
    if load_word(w, 104) != 0:
        append(o, w, 44)
    emit(o, w, L_out)
    store_word(w, 216, 8)
    left = space(s, start, equal_at)
    no_outputs = left < equal_at and byte(s, left) == 95 and space(s, left + 1, equal_at) == equal_at
    rhs = space(s, equal_at + 1, end)
    short_const = load_word(w, 16) == 2 and matches(s, rhs, end, L_const) == 1 and space(s, rhs + 5, end) > rhs + 5
    if no_outputs:
        if short_const:
            return 4294967295
        emit(o, w, L_empty)
        store_word(w, 216, 9)
    else:
        result = list_json(s, o, w, start, equal_at, 1, 13)
        store_word(w, 216, 8 + load_word(w, 232))
        if result != 0:
            return result
    if short_const:
        value = space(s, rhs + 5, end)
        if literal(s, value, end) == 0:
            return 4294967295
        emit(o, w, L_const_json)
        copy(s, o, w, value, end)
        emit(o, w, L_close_term)
        store_word(w, 216, load_word(w, 216) + 16 + json_size(s, value, end))
        mark(w, 14, 27, 0, value, end, 18446744073709551615, 18446744073709551615, 1)
    else:
        short_call = load_word(w, 16) == 2 and matches(s, rhs, end, L_call) == 1 and space(s, rhs + 4, end) > rhs + 4
        if short_call:
            name = space(s, rhs + 4, end)
            open = name_end(s, name, end)
            close = close_paren(s, open, end)
            if open == name or close + 1 != end:
                return 4294967295
            emit(o, w, L_call_json)
            result = list_json(s, o, w, open + 1, close, 0, 14)
            store_word(w, 216, load_word(w, 216) + 20 + open - name + load_word(w, 232))
            if result != 0:
                return result
            emit(o, w, L_function_json)
            copy(s, o, w, name, open)
            emit(o, w, L_close_trap)
            mark(w, 14, 27, 0, name, open, 18446744073709551615, 18446744073709551615, 1)
            mark(w, 9, 20, 0, name, open, name, open, 0)
        else:
            open = opcode_end(s, rhs, end)
            close = close_paren(s, open, end)
            if open == rhs or close == 18446744073709551615:
                return 4294967295
            emit(o, w, L_op)
            copy(s, o, w, rhs, open)
            emit(o, w, L_args)
            result = list_json(s, o, w, open + 1, close, 0, 14)
            store_word(w, 216, load_word(w, 216) + open - rhs + load_word(w, 232))
            if result != 0:
                return result
            emit(o, w, L_attrs)
            at = space(s, close + 1, end)
            if at == end:
                emit(o, w, L_empty_attrs)
            else:
                if at == close + 1 or byte(s, at) != 123:
                    return 4294967295
                result = json_region(s, w, at, end, 2048, 16)
                if result != 0:
                    return result
                copy(s, o, w, at, end)
                canonical = json_size(s, at, end)
                if canonical > 2:
                    store_word(w, 216, load_word(w, 216) + 1 + canonical)
                    mark(w, 13, 25, 0, at, end, 18446744073709551615, 18446744073709551615, 1)
                    if open - rhs == 4 and matches(s, rhs, open, L_call) == 1:
                        call_function_position(s, w, at, end)
            append(o, w, 125)
    store_word(w, 40, count + 1)
    store_word(w, 104, load_word(w, 104) + 1)
    return 0

def call_function_position(s:readbuf, w:mutbuf, start:u64, end:u64) -> u64:
    # The unchanged strict JSON preflight has already admitted this complete
    # object. Walk decoded string boundaries in the original bytes; do not
    # search a repeated spelling or recover a position from canonical output.
    if load_word(w, 136) != 1:
        return 0
    at = start
    depth = 0
    while at < end:
        ch = byte(s, at)
        if ch == 34:
            at = at + 1
            count = 0
            same = True
            reading = True
            while reading:
                decoded = json_decoded(s, at, end)
                ch = decoded & 4294967295
                at = decoded >> 32
                if ch == 1114112:
                    reading = False
                else:
                    # Little-endian ASCII bytes of the exact key "function".
                    if count >= 8 or ch != ((7957695015192261990 >> (count * 8)) & 255):
                        same = False
                    count = count + 1
            if depth == 1 and same and count == 8:
                colon = ascii_space(s, at, end)
                if colon < end and byte(s, colon) == 58:
                    value = ascii_space(s, colon + 1, end)
                    if value < end and byte(s, value) == 34:
                        begin = value + 1
                        at = begin
                        reading = True
                        while reading:
                            decoded = json_decoded(s, at, end)
                            ch = decoded & 4294967295
                            at = decoded >> 32
                            if ch == 1114112:
                                reading = False
                        mark(w, 9, 20, 0, begin, at - 1, begin, at - 1, 2)
                        return 0
        else:
            if ch == 123 or ch == 91:
                depth = depth + 1
            if ch == 125 or ch == 93:
                depth = depth - 1
            at = at + 1
    return 0

def target(s:readbuf, o:mutbuf, w:mutbuf, start:u64, end:u64, role:u64) -> u64:
    open = name_end(s, start, end)
    close = close_paren(s, open, end)
    if open == start or close == 18446744073709551615:
        return 18446744073709551615
    emit(o, w, L_target)
    copy(s, o, w, start, open)
    mark(w, 10, role, 0, start, open, start, open, 0)
    emit(o, w, L_args)
    result = list_json(s, o, w, open + 1, close, 0, role - 5)
    store_word(w, 216, load_word(w, 216) + open - start + load_word(w, 232))
    if result != 0:
        store_word(w, 8, result)
        return 18446744073709551615
    return close + 1
def list_json(s:readbuf, o:mutbuf, w:mutbuf, start:u64, end:u64, typed:u64, role:u64) -> u64:
    append(o, w, 91)
    store_word(w, 232, 0)
    at = space(s, start, end)
    count = 0
    while at < end:
        if count >= 256:
            return 4294967294
        stop = name_end(s, at, end)
        if stop == at:
            return 4294967295
        store_word(w, 232, load_word(w, 232) + stop - at + choose(count == 0, 0, 1))
        if role != 0:
            kind = choose(typed == 1, 7, 8)
            if role == 26:
                mark(w, 12, role, count, load_word(w, 192), load_word(w, 200), at, stop, 0)
            else:
                mark(w, kind, role, count, at, stop, at, stop, 0)
        if count != 0:
            append(o, w, 44)
        if typed == 1:
            emit(o, w, L_name)
        else:
            append(o, w, 34)
        copy(s, o, w, at, stop)
        append(o, w, 34)
        at = space(s, stop, end)
        if typed == 1:
            if at == end or byte(s, at) != 58:
                return 4294967295
            at = space(s, at + 1, end)
            stop = name_end(s, at, end)
            if stop == at:
                return 4294967295
            store_word(w, 232, load_word(w, 232) + 1 + stop - at)
            emit(o, w, L_type)
            copy(s, o, w, at, stop)
            emit(o, w, L_close_value)
            at = space(s, stop, end)
        count = count + 1
        if at < end:
            if byte(s, at) != 44:
                return 4294967295
            at = space(s, at + 1, end)
            if at == end:
                return 4294967295
    append(o, w, 93)
    return 0

def loans(s:readbuf, w:mutbuf, start:u64, end:u64) -> u64:
    at = space(s, start, end)
    if at == end or byte(s, at) != 91:
        return 0
    at = space(s, at + 1, end)
    count = 0
    while at < end and byte(s, at) != 93:
        if count >= 256:
            return 0
        if matches(s, at, end, L_null) == 1:
            mark(w, 11, 24, count, at, at + 4, 18446744073709551615, 18446744073709551615, 3)
            at = at + 4
        else:
            if byte(s, at) != 34:
                return 0
            at = at + 1
            begin = at
            width = 0
            reading = True
            while reading:
                decoded = json_decoded(s, at, end)
                ch = decoded & 4294967295
                if ch == 1114112:
                    reading = False
                else:
                    if initial(ch) == 0 and (width == 0 or ch < 48 or ch > 57):
                        return 0
                    width = width + 1
                    if width > 128:
                        return 0
                at = decoded >> 32
            if width == 0:
                return 0
            mark(w, 11, 24, count, begin, at - 1, begin, at - 1, 2)
        count = count + 1
        at = space(s, at, end)
        if at < end and byte(s, at) != 93:
            if byte(s, at) != 44:
                return 0
            at = space(s, at + 1, end)
            if at == end or byte(s, at) == 93:
                return 0
    if at == end or byte(s, at) != 93 or space(s, at + 1, end) != end:
        return 0
    return 1

def json_region(s:readbuf, w:mutbuf, start:u64, end:u64, nodes:u64, depth:u64) -> u64:
    result = json_preflight(s, w, start, end, nodes, depth)
    if result == 2:
        return 4294967294
    if result != 0:
        return 4294967295
    return 0

def json_size(s:readbuf, start:u64, end:u64) -> u64:
    # Count the existing renderer's compact, ensure_ascii=False JSON bytes.
    # Key sorting does not change length. This scans only already admitted
    # JSON regions or the strict const literal, and never grants admission.
    total = 0
    at = start
    while at < end:
        ch = byte(s, at)
        if ch == 32 or ch == 9 or ch == 10 or ch == 13:
            at = at + 1
        else:
            if ch == 34:
                total = total + 2
                at = at + 1
                reading = True
                while reading:
                    unit = json_decoded(s, at, end)
                    cp = unit & 4294967295
                    if cp == 1114112:
                        reading = False
                    else:
                        if cp > 1114111:
                            return 8388609
                        width = 1
                        if cp == 34 or cp == 92 or cp == 8 or cp == 9 or cp == 10 or cp == 12 or cp == 13:
                            width = 2
                        else:
                            if cp < 32:
                                width = 6
                            else:
                                if cp >= 128:
                                    width = 2
                                if cp >= 2048:
                                    width = 3
                                if cp >= 65536:
                                    width = 4
                        total = total + width
                    at = unit >> 32
            else:
                total = total + 1
                if ch == 45 and at + 1 < end and byte(s, at + 1) == 48:
                    at = at + 1
                at = at + 1
    return total

def close_paren(s:readbuf, start:u64, end:u64) -> u64:
    if start >= end or byte(s, start) != 40:
        return 18446744073709551615
    at = start + 1
    while at < end and byte(s, at) != 41:
        if byte(s, at) == 40:
            return 18446744073709551615
        at = at + 1
    if at == end:
        return 18446744073709551615
    return at

def opcode_end(s:readbuf, start:u64, end:u64) -> u64:
    if start >= end or initial(byte(s, start)) == 0:
        return start
    at = start + 1
    while at < end:
        ch = byte(s, at)
        if initial(ch) == 0 and (ch < 48 or ch > 57) and ch != 46:
            return at
        at = at + 1
        if at - start > 128:
            return start
    return at

def ascii_space(s:readbuf, start:u64, end:u64) -> u64:
    while start < end and (byte(s, start) == 32 or byte(s, start) == 9):
        start = start + 1
    return start

def ascii_trim(s:readbuf, start:u64, end:u64) -> u64:
    while end > start and (byte(s, end - 1) == 32 or byte(s, end - 1) == 9):
        end = end - 1
    return end

def space(s:readbuf, start:u64, end:u64) -> u64:
    going = True
    while going and start < end:
        count = space_width(s, start, end)
        if count == 0:
            going = False
        else:
            start = start + count
    return start

def space_width(s:readbuf, start:u64, end:u64) -> u64:
    if start >= end:
        return 0
    ch = byte(s, start)
    if ch == 32 or ch == 9:
        return 1
    if end - start >= 2 and ch == 194:
        tail = byte(s, start + 1)
        if tail == 133 or tail == 160:
            return 2
    if end - start >= 3:
        if ch == 225 and byte(s, start + 1) == 154 and byte(s, start + 2) == 128:
            return 3
        if ch == 226:
            mid = byte(s, start + 1)
            tail = byte(s, start + 2)
            if mid == 128 and ((tail >= 128 and tail <= 138) or tail == 168 or tail == 169 or tail == 175):
                return 3
            if mid == 129 and tail == 159:
                return 3
        if ch == 227 and byte(s, start + 1) == 128 and byte(s, start + 2) == 128:
            return 3
    return 0

def copy(s:readbuf, o:mutbuf, w:mutbuf, start:u64, end:u64) -> u64:
    while start < end:
        append(o, w, byte(s, start))
        start = start + 1
    return 0

def append(o:mutbuf, w:mutbuf, value:u64) -> u64:
    at = load_word(w, 0)
    if at >= length(o) or at >= 8388608:
        store_word(w, 8, 4294967294)
    else:
        store(o, at, value)
        store_word(w, 0, at + 1)
    return 0

def mark(w:mutbuf, kind:u64, path:u64, item:u64, start:u64, end:u64, value_start:u64, value_end:u64, flags:u64) -> u64:
    if load_word(w, 136) != 1:
        return 0
    count = load_word(w, 144)
    at = 65536 + count * 128
    if at + 128 > length(w):
        store_word(w, 8, 4294967294)
        return 0
    fill_range(w, at, 128, 255)
    store_word(w, at, kind)
    store_word(w, at + 8, path)
    store_word(w, at + 40, item)
    store_word(w, at + 48, start)
    store_word(w, at + 56, end)
    store_word(w, at + 64, value_start)
    store_word(w, at + 72, value_end)
    store_word(w, at + 80, load_word(w, 112))
    store_word(w, at + 88, flags)
    if path > 2:
        store_word(w, at + 16, load_word(w, 24) - 1)
        store_word(w, at + 96, load_word(w, 160))
        store_word(w, at + 104, load_word(w, 168))
        if path != 3 and path != 11 and path != 24:
            store_word(w, at + 24, load_word(w, 96) - 1)
            store_word(w, at + 112, load_word(w, 176))
            store_word(w, at + 120, load_word(w, 184))
    if path == 5 or path == 13 or path == 14 or path == 20 or path == 25 or path == 27:
        store_word(w, at + 32, load_word(w, 104))
    store_word(w, 144, count + 1)
    return 0
'''

LITERALS = {
    'v1':'hia-asm.v1', 'v2':'hia-asm.v2', 'core':'hepta.hia.program.v',
    'exports':'exports(', 'fn':'fn', 'end':'end', 'block':'block',
    'arrow':'->', 'effects':'effects(', 'entry':'entry(', 'loans':'return_loans(',
    'ret':'ret(', 'jump':'jump', 'branch':'branch', 'trap':'trap',
    'const':'const', 'call':'call', 'true':'true', 'false':'false', 'null':'null',
    'schema':'{"schema":"', 'module':'","module":"',
    'exports_json':',"exports":', 'functions':',"functions":[',
    'empty_functions':',"functions":[]}', 'close_module':']}',
    'name':'{"name":"', 'params':'","params":', 'returns':',"returns":',
    'effects_json':',"effects":', 'entry_json':',"entry":"',
    'loans_json':',"return_loans":', 'blocks':',"blocks":[',
    'close_function':']}', 'id':'{"id":"', 'ops':',"ops":[',
    'ret_json':'],"term":{"op":"ret","values":',
    'jump_json':'],"term":{"op":"jump",',
    'branch_json':'],"term":{"op":"branch","cond":"',
    'then':'","then":{', 'else':'},"else":{', 'close_branch':'}}}',
    'trap_json':'],"term":{"op":"trap","code":"',
    'close_term':'}}', 'close_trap':'"}}',
    'target':'"target":"', 'args':'","args":',
    'out':'{"out":', 'empty':'[]',
    'const_json':',"op":"const","args":[],"attrs":{"value":',
    'call_json':',"op":"call","args":', 'function_json':',"attrs":{"function":"',
    'op':',"op":"', 'attrs':',"attrs":', 'empty_attrs':'{}',
    'type':',"type":"', 'close_value':'"}',
}


def _json_nodes():
    """Relocate the existing strict scanner into disjoint private regions."""
    # Key occupancy depends on the region's bytes, not its absolute offset
    # in the assembly file. This is the scanner's original bound for that
    # exact input slice; using the enclosing file offset wastes large clears.
    source = JSON_SOURCE.replace('(length(s) >> 2) + 1', '((end - start) >> 2) + 1')
    nodes = [n for n in ast.parse(source).body if n.name not in ('get', 'put')]
    originals = {n.name for n in nodes}
    for node in nodes:
        node.args.args = [a for a in node.args.args if a.arg != 'o']
        if node.name == 'preflight':
            node.returns = ast.Name(id='u64')
            node.args.args.extend(ast.arg(arg=x, annotation=ast.Name(id='u64'))
                                  for x in ('start', 'end', 'maximum', 'maximum_depth'))
            node.body = [s for s in node.body if not (isinstance(s, ast.Assign)
                         and isinstance(s.targets[0], ast.Name)
                         and s.targets[0].id in ('maximum', 'maximum_depth'))]
        else:
            node.args.args.append(ast.arg(arg='end', annotation=ast.Name(id='u64')))

    class Relocate(ast.NodeTransformer):
        def __init__(self):
            self.function = ''

        def visit_FunctionDef(self, node):
            self.function = node.name
            node = self.generic_visit(node)
            node.name = 'json_' + node.name
            return node

        def visit_Call(self, node):
            name = node.func.id
            if name in ('get', 'put'):
                region = node.args[0].id
                args = [ast.Name(id='w'), ast.BinOp(left=self.visit(node.args[1]),
                        op=ast.Add(), right=ast.Constant(8192 if region == 'o' else 4096))]
                if name == 'put':
                    value = self.visit(node.args[2])
                    if (self.function == 'preflight' and region == 'w'
                            and isinstance(node.args[1], ast.Constant) and node.args[1].value == 0
                            and isinstance(node.args[2], ast.Constant) and node.args[2].value == 0):
                        value = ast.Name(id='start')
                    args.append(value)
                return ast.Call(func=ast.Name(id='load_word' if name == 'get' else 'store_word'),
                                args=args, keywords=[])
            if name == 'length':
                region = node.args[0].id
                if region == 's':
                    return ast.Name(id='end')
                if region in ('o', 'w'):
                    return ast.BinOp(left=ast.Call(func=ast.Name(id='length'),
                        args=[ast.Name(id='w')], keywords=[]), op=ast.Sub(),
                        right=ast.Constant(8192 if region == 'o' else 4096))
            if name in originals:
                args = [self.visit(x) for x in node.args
                        if not (isinstance(x, ast.Name) and x.id == 'o')]
                args.append(ast.Name(id='end'))
                return ast.Call(func=ast.Name(id='json_' + name), args=args, keywords=[])
            return self.generic_visit(node)

    return [Relocate().visit(node) for node in nodes]


def source_program():
    helpers = {'text_valid', 'name_end', 'initial', 'comment_end', 'equal',
               'matches', 'emit', 'literal'}
    nodes = ast.parse(SOURCE).body
    nodes += [node for node in ast.parse(V2_SOURCE).body if node.name in helpers]
    nodes += _json_nodes()
    literals = {}
    for name, value in LITERALS.items():
        raw = value.encode('ascii')
        if len(raw) > 48:
            raise ValueError('literal exceeds six words')
        literals['L_' + name] = [len(raw), *(int.from_bytes(raw[i:i+8], 'little')
                                             for i in (0, 8, 16, 24, 32, 40))]
    for node in nodes:
        if node.name == 'emit':
            node.args.args.extend(ast.arg(arg=x, annotation=ast.Name(id='u64')) for x in ('d','e','f'))
            loop = next(s for s in node.body if isinstance(s, ast.While))
            before = next(i for i, s in enumerate(loop.body) if isinstance(s, ast.Expr)
                          and isinstance(s.value, ast.Call) and s.value.func.id == 'append')
            loop.body[before:before] = ast.parse('''
if i >= 24:
    word = d
    shift = (i - 24) * 8
if i >= 32:
    word = e
    shift = (i - 32) * 8
if i >= 40:
    word = f
    shift = (i - 40) * 8
''').body

    class Expand(ast.NodeTransformer):
        def visit_Call(self, node):
            node = self.generic_visit(node)
            args = []
            for arg in node.args:
                if isinstance(arg, ast.Name) and arg.id in literals:
                    values = literals[arg.id]
                    if node.func.id == 'matches':
                        if values[0] > 24:
                            raise ValueError('keyword exceeds matcher words')
                        values = values[:4]
                    args.extend(ast.Constant(value) for value in values)
                else:
                    args.append(arg)
            node.args = args
            return node

    tree = ast.Module(body=nodes, type_ignores=[])
    return ast.unparse(ast.fix_missing_locations(Expand().visit(tree)))


def document():
    nodes = ast.parse(source_program()).body
    names = {node.name: 'f' + str(i) for i, node in enumerate(nodes)}
    signatures = {n.name: ([a.annotation.id for a in n.args.args], n.returns.id) for n in nodes}
    total = total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = Builder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({'name': names[node.name], 'params': [builder.param(p) for p in builder.params],
                          'returns': [builder.returns], 'effects': ['read', 'write', 'trap'],
                          'entry': 'b0', 'blocks': builder.blocks})
    return compact_authoring_cfg({'schema': 'hepta.hia.program.v9',
                                  'module': 'assembly_core_frontend', 'functions': functions})


def main():
    result = document()
    SOURCE_PATH.write_text(render_assembly(result))
    print(SOURCE_PATH.name, SOURCE_PATH.stat().st_size,
          sum(len(block['ops']) for fn in result['functions'] for block in fn['blocks']))


if __name__ == '__main__':
    main()
