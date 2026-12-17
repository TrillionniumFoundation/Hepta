"""Author the ordinary request-journal state owner in HIA.

This is development-time HIA authoring, not a Python runtime decision table.
The image parses actual requests and observed rows, computes canonical hashes,
and emits transition instructions. SQLite and business-method effects remain
hosted. See docs/HIA_AGENT_JOURNAL_NATIVE.md for the current contract and its
exact published recovery provenance.
"""
from __future__ import annotations

import ast
import copy
from hashlib import sha256
import json
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions
from tools.generate_hia_worker_request import (
    ENTRY as WORKER_ENTRY, canonical_program as worker_canonical,
    data_source, decimal_program, format_program, hash_program, replace_once, renamed,
)
from tools.generate_hia_json_preflight import SOURCE as PREFLIGHT_SOURCE

SOURCE_PATH = 'examples/hia_bootstrap/agent_journal.hepta'
PRIVATE_BYTES = 32768
TOOLS = ('hia_describe', 'hia_artifact', 'hia_read', 'hia_context',
         'hia_inspect', 'hia_candidate', 'hia_verify', 'hia_emit',
         'hia_evaluate', 'hia_adopt', 'hia_rollback', 'hia_slot_status', 'hia_resource_read')
MAGIC = int.from_bytes(b'HIAJRN02', 'little')

ENTRY = r'''
def agent_journal(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(w) >= 8 and (get(w, 0) == 13 or get(w, 0) == 14):
        return response_envelope(s, o, w)
    if length(o) < 16777728 or length(w) < 4256 + 32768:
        return 4294967293
    stage = get(w, 0)
    digits = get(w, 8)
    p = length(w) - 32768
    if get(w, p + 344) > 1:
        return 4294967293
    if stage == 10:
        if get(w, p) != MAGIC_VALUE or get(w, p + 8) != 5:
            return 4294967293
        code = utf8_codec(s, o)
        if code != 0:
            return code
        put(w, p + 48, 13)
        copy_state(o, w)
        return 13
    bound = (length(s) + 1) >> 1
    bound = bound + 1
    if bound > 262144:
        bound = 262144
    if length(s) > 8388608 or length(o) < 16777728 or length(w) < 64 + bound * 56 + length(s) + 32768:
        return 4294967293
    if get(w, p + 336) > 262144 or length(w) < 64 + bound * 56 + length(s) + 32768 + get(w, p + 336):
        return 4294967293
    if get(w, p) == 0:
        put(w, p, MAGIC_VALUE)
    if get(w, p) != MAGIC_VALUE or stage > 12:
        return 4294967293
    put(w, p + 48, 0)
    put(w, p + 56, 0)
    put(w, p + 264, 0)
    put(w, p + 272, 0)
    put(w, p + 280, 0)
    put(w, p + 288, 0)
    put(w, p + 320, 0)
    put(w, p + 328, 0)
    parsed = False
    if stage == 0 or stage == 1 or stage == 3 or stage == 6 or (stage == 8 and length(s) != 0):
        put(o, 48, 262144)
        put(o, 56, 128)
        status = widen(decode_json(s, w, o))
        if status >= 4294967292:
            if stage == 3 and get(w, p + 344) == 0:
                return cached_diagnostic(s, o, w)
            return status
        # Cached JSON is materialized by the existing foreign numeric bridge.
        # Its lazy selected-converter and conversion error order are preserved.
        # Identity and terminal canonical bytes still use the HIA numeric core.
        if stage != 3:
            index = 0
            while index < get(w, 8):
                record = 64 + index * 56
                kind = get(w, record)
                start = get(w, record + 24)
                size = get(w, record + 32)
                if kind == 3:
                    count = size
                    if byte(s, start) == 45:
                        count = count - 1
                    if digits != 0 and count > digits:
                        return 4294967280
                if kind == 7:
                    if widen(decimal_convert(s, w, start, size)) != 8:
                        return 4294967280
                index = index + 1
        parsed = True
    else:
        if stage < 9 and length(s) != 0:
            return 4294967293
    answer = dispatch(s, o, w, stage)
    if parsed:
        restore_order(w)
        put(w, 56, 0)
    copy_state(o, w)
    return answer

def response_envelope(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(w) != 520 or length(o) < 192:
        return 4294967293
    completed = get(w, 0) == 13
    magic = get(w, 8)
    phase = get(w, 16)
    if completed and phase != 10:
        return 4294967293
    admitted = magic == MAGIC_VALUE and word_at(w, 200, 2) == 11634
    if admitted:
        if length(s) != 0 or phase == 11:
            return 4294967293
        end = admitted_response(o, w)
    else:
        # A read-only catalog check may initialize this session without
        # admitting a request. Its bound instruction is not a request ID.
        catalog_only = magic == MAGIC_VALUE and get(w, 56) == 12
        if completed or (magic != 0 and catalog_only == False) or phase != 0 or length(s) != 43:
            return 4294967293
        end = unadmitted_response(s, o)
        if end == 4294967293:
            return 4294967293
    if completed:
        completed_suffix(o, end)
        return end + COMPLETED_SUFFIX_BYTES
    rejected_suffix(o, end)
    return end + REJECTED_SUFFIX_BYTES

def admitted_response(o:mutbuf, w:mutbuf) -> u64:
    # The actual request ID was assigned during admission. A renderer cannot
    # replace it with an identifier supplied later by the service adapter.
    admitted_prefix(o, 0)
    index = 0
    while index < 66:
        store(o, RESPONSE_PREFIX_BYTES + index, byte(w, 200 + index))
        index = index + 1
    return RESPONSE_PREFIX_BYTES + 66

def unadmitted_response(s:readbuf, o:mutbuf) -> u64:
    if input_word(s, 0) != UNADMITTED_FIRST_WORD or byte(s, 8) != 101 or byte(s, 9) != 100 or byte(s, 10) != 45:
        return 4294967293
    index = 11
    while index < 43:
        digit = byte(s, index)
        if (digit < 48 or digit > 57) and (digit < 97 or digit > 102):
            return 4294967293
        index = index + 1
    unadmitted_prefix(o, 0)
    index = 0
    while index < 43:
        store(o, RESPONSE_PREFIX_BYTES + index, byte(s, index))
        index = index + 1
    return RESPONSE_PREFIX_BYTES + 43

def copy_state(o:mutbuf, w:mutbuf) -> u64:
    index = 0
    while index < 512:
        store(o, 16777216 + index, byte(w, length(w) - 32768 + index))
        index = index + 1
    return 0

def cached_diagnostic(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    original_reason = get(w, 32)
    original_position = get(w, 0)
    size = mask_numbers(s, o)
    put(w, 48, 262144)
    put(w, 56, 128)
    status = widen(diagnostic_preflight(o, w, size))
    if status == 1:
        put(o, 16777216, get(w, 32))
        return 4294967272
    if status == 2:
        return 4294967270
    if status == 4:
        return 4294967269
    if status == 0:
        return original_diagnostic(s, o, original_reason, original_position)
    return 4294967293

def original_diagnostic(s:readbuf, o:mutbuf, reason:u64, end:u64) -> u64:
    if end > length(s):
        return 4294967293
    position = 0
    line = 1
    column = 1
    index = 0
    while index < end:
        ch = byte(s, index)
        if (ch & 192) != 128:
            position = position + 1
            column = column + 1
        if ch == 10:
            line = line + 1
            column = 1
        index = index + 1
    put(o, 16777216, reason)
    put(o, 16777224, position)
    put(o, 16777232, line)
    put(o, 16777240, column)
    return 4294967268

def mask_numbers(s:readbuf, o:mutbuf) -> u64:
    # Reproduce the ordinary-data lexical projection over the entire wire,
    # including malformed strings whose lookahead reaches a later number.
    index = 0
    count = 0
    while index < length(s):
        ch = byte(s, index)
        if ch == 34:
            store(o, count, ch)
            count = count + 1
            index = index + 1
            inside = True
            while inside and index < length(s):
                ch = byte(s, index)
                store(o, count, ch)
                count = count + 1
                index = index + 1
                if ch == 92 and index < length(s):
                    store(o, count, byte(s, index))
                    count = count + 1
                    index = index + 1
                else:
                    if ch == 34:
                        inside = False
        else:
            end = index + 1
            fractional = False
            if ch == 45 or (ch >= 48 and ch <= 57):
                matched = atom(s, index)
                if matched != 4294967295:
                    end = matched
                    scan = index
                    while scan < end:
                        unit = byte(s, scan)
                        if unit == 46 or unit == 69 or unit == 101:
                            fractional = True
                        scan = scan + 1
            if fractional:
                store(o, count, 48)
                count = count + 1
                index = end
            else:
                while index < end:
                    store(o, count, byte(s, index))
                    count = count + 1
                    index = index + 1
    return count

def utf8_failure(o:mutbuf, start:u64, end:u64, reason:u64) -> u64:
    put(o, 16777216, start)
    put(o, 16777224, end)
    put(o, 16777232, reason)
    return 4294967271

def utf8_codec(s:readbuf, o:mutbuf) -> u64:
    index = 0
    while index < length(s):
        first = byte(s, index)
        if first < 128:
            index = index + 1
        else:
            width = 0
            if first >= 194 and first <= 223:
                width = 2
            if first >= 224 and first <= 239:
                width = 3
            if first >= 240 and first <= 244:
                width = 4
            if width == 0:
                return utf8_failure(o, index, index + 1, 1)
            offset = 1
            while offset < width:
                if index + offset >= length(s):
                    return utf8_failure(o, index, length(s), 3)
                unit = byte(s, index + offset)
                valid = unit >= 128 and unit <= 191
                if offset == 1:
                    if first == 224 and unit < 160:
                        valid = False
                    if first == 237 and unit > 159:
                        valid = False
                    if first == 240 and unit < 144:
                        valid = False
                    if first == 244 and unit > 143:
                        valid = False
                if valid == False:
                    return utf8_failure(o, index, index + offset, 2)
                offset = offset + 1
            index = index + width
    return 0

def dispatch(s:readbuf, o:mutbuf, w:mutbuf, stage:u64) -> u64:
    p = length(w) - 32768
    phase = get(w, p + 8)
    if stage == 0:
        if phase != 0:
            return 4294967293
        return prepare(s, o, w)
    if stage == 1:
        if phase != 1:
            return 4294967293
        return observe_row(w)
    if stage == 2:
        if phase != 2 or get(w, p + 40) != 0:
            return 4294967293
        put(w, p + 40, 1)
        put(w, p + 8, 3)
        return instruction(w, 1)
    if stage == 3:
        if phase != 5:
            return 4294967293
        put(w, p + 8, 6)
        if get(w, p + 16) == 7:
            if get(w, 64) != 6:
                return refuse(w, 16 + get(w, 64))
            status = field(w, 0, 5)
            if string_is(w, status, 1) == 1:
                return instruction(w, 6)
        return instruction(w, 5)
    if stage == 4:
        if phase != 7:
            return 4294967293
        put(w, p + 16, 3)
        put(w, p + 8, 4)
        return instruction(w, 1)
    if stage == 5:
        if phase != 3 and phase != 4:
            return 4294967293
        role = get(w, p + 16)
        if role < 1 or role > 12:
            return 4294967293
        put(w, p + 328, role)
        put(w, p + 8, 10)
        if get(w, p + 32) != 0:
            return instruction(w, 8)
        return instruction(w, 1)
    if stage == 6:
        if phase != 10 or get(w, p + 32) != 1:
            return 4294967293
        return inline_response(s, o, w)
    if stage == 7:
        if phase != 8 or get(w, p + 40) != 1:
            return 4294967293
        put(w, p + 40, 0)
        put(w, p + 8, 10)
        return instruction(w, 0)
    if stage == 8:
        if phase == 11:
            return 4294967293
        if length(s) == 0:
            put(w, p + 8, 11)
            return instruction(w, 0)
        return terminal_response(s, o, w)
    if stage == 9:
        if phase != 0:
            return 4294967293
        return bind_catalog(s, o, w)
    if stage == 11 or stage == 12:
        if phase != 3 and phase != 4:
            return 4294967293
        return admit_tool(s, w, stage)
    return 4294967293

def admit_tool(s:readbuf, w:mutbuf, stage:u64) -> u64:
    if length(s) < 24:
        return 4294967293
    actual = input_word(s, 0)
    expected = input_word(s, 8)
    context = input_word(s, 16)
    remaining = length(s) - 24
    if actual > remaining or expected != remaining - actual or context > 1:
        return 4294967293
    p = length(w) - 32768
    tool = get(w, p + 16)
    if stage == 11 and tool == 1:
        return instruction(w, 1)
    stale = 10
    if stage == 12:
        stale = 11
    if actual != expected:
        return refuse(w, stale)
    index = 0
    while index < actual:
        if byte(s, 24 + index) != byte(s, 24 + actual + index):
            return refuse(w, stale)
        index = index + 1
    if stage == 12 and context == 1:
        plan = 2
        if tool == 5 or tool == 11:
            plan = 1
        if tool == 6:
            plan = 3
        put(w, p + 320, plan)
    return instruction(w, 1)

def input_word(s:readbuf, start:u64) -> u64:
    value = 0
    index = 0
    while index < 8:
        value = value | (byte(s, start + index) << (index * 8))
        index = index + 1
    return value

def instruction(w:mutbuf, action:u64) -> u64:
    put(w, length(w) - 32768 + 48, action)
    return action

def refuse(w:mutbuf, error:u64) -> u64:
    put(w, length(w) - 32768 + 56, error)
    return instruction(w, 11)

def field(w:mutbuf, node:u64, key:u64) -> u64:
    if node == 18446744073709551615 or get(w, 64 + node * 56) != 6:
        return 18446744073709551615
    child = get(w, 64 + node * 56 + 24)
    while child != 18446744073709551615:
        record = 64 + child * 56
        if field_code(w, get(w, record + 40), get(w, record + 48)) == key:
            return child
        child = get(w, record + 16)
    return 18446744073709551615

def string_is(w:mutbuf, node:u64, value:u64) -> u64:
    if node == 18446744073709551615:
        return 0
    record = 64 + node * 56
    if get(w, record) != 4:
        return 0
    return choose(value_code(w, get(w, record + 24), get(w, record + 32)) == value, 1, 0)

def digest_into(o:mutbuf, w:mutbuf, count:u64, offset:u64) -> u64:
    if count >= 4294967000:
        return count
    if widen(hash_sha256(o, w, count)) != 32:
        return 4294967293
    index = 0
    while index < 32:
        value = byte(w, length(w) - 4096 + 1088 + index)
        store(w, offset + index * 2, hex_digit(value >> 4))
        store(w, offset + index * 2 + 1, hex_digit(value & 15))
        index = index + 1
    return 0

def prepare(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    p = length(w) - 32768
    if get(w, 64) != 6:
        return 4294967293
    tool = field(w, 0, 1)
    arguments = field(w, 0, 2)
    if tool == 18446744073709551615 or arguments == 18446744073709551615:
        return 4294967293
    backend = field(w, 0, 8)
    if backend == 18446744073709551615:
        if get(w, 96) != 2:
            return 4294967293
    else:
        if get(w, 96) != 3:
            return 4294967293
        record = 64 + backend * 56
        if get(w, record) != 4 or get(w, record + 32) != 64:
            return 4294967293
        start = get(w, record + 24)
        index = 0
        while index < 64:
            value = byte(w, start + index)
            if value < 48 or (value > 57 and value < 97) or value > 102:
                return 4294967293
            index = index + 1
    put(w, 56, 0)
    count = serialize(s, o, w, 0)
    status = digest_into(o, w, count, p + 64)
    if status != 0:
        return status
    store(w, p + 192, 114)
    store(w, p + 193, 45)
    index = 0
    while index < 64:
        store(w, p + 194 + index, byte(w, p + 64 + index))
        index = index + 1
    record = 64 + tool * 56
    kind = get(w, record)
    code = 0
    if kind == 4:
        code = tool_code(w, get(w, record + 24), get(w, record + 32))
    put(w, p + 16, code)
    if get(w, p + 336) != 0 and kind != 5:
        return 4294967293
    if kind == 5:
        error = array_tool_error(w)
        if error == 4294967293:
            return error
        return refuse(w, error)
    if kind == 6:
        return refuse(w, 5)
    if code == 0:
        return refuse(w, 1)
    if code == 13:
        put(w, p + 8, 7)
        return instruction(w, 7)
    put(w, p + 32, choose(code == 10 or code == 11, 1, 0))
    key_field = 3
    if code == 12:
        key_field = 9
    if code == 1:
        if field(w, arguments, 9) != 18446744073709551615:
            key_field = 9
    key = field(w, arguments, key_field)
    if key != 18446744073709551615:
        record = 64 + key * 56
        if get(w, record) == 4:
            start = get(w, record + 24)
            size = get(w, record + 32)
            characters = 0
            index = 0
            while index < size:
                if (byte(w, start + index) & 192) != 128:
                    characters = characters + 1
                index = index + 1
            if characters >= 1 and characters <= 192:
                put(w, 56, 0)
                key_prefix(o, w)
                append_string(o, w, start, size)
                key_tool(o, w)
                record = 64 + tool * 56
                append_string(o, w, get(w, record + 24), get(w, record + 32))
                append_byte(o, w, 125)
                status = digest_into(o, w, get(w, 56), p + 128)
                if status != 0:
                    return status
                put(w, p + 24, 1)
                put(w, p + 8, 1)
                return instruction(w, 2)
    put(w, p + 8, 4)
    return instruction(w, 1)

def array_tool_error(w:mutbuf) -> u64:
    # JSON erases Python tuple/list distinctions. The trusted bridge supplies
    # only raw type tags in source preorder; HIA decides the membership error.
    p = length(w) - 32768
    count = get(w, p + 336)
    if count == 0:
        return 4
    if byte(w, p - count) != 1:
        return 4294967293
    index = 0
    while index < count:
        tag = byte(w, p - count + index)
        if tag > 3:
            return 4294967293
        if tag == 2:
            return 8
        if tag == 3:
            return 9
        index = index + 1
    return 1

def observe_row(w:mutbuf) -> u64:
    p = length(w) - 32768
    if get(w, 64) == 0:
        put(w, p + 8, 2)
        return instruction(w, 3)
    if get(w, 64) != 6:
        return 4294967293
    digest = field(w, 0, 4)
    state = field(w, 0, 6)
    if digest == 18446744073709551615 or state == 18446744073709551615 or get(w, 96) != 2:
        return 4294967293
    record = 64 + digest * 56
    if get(w, record) != 4 or get(w, record + 32) != 64:
        return refuse(w, 2)
    start = get(w, record + 24)
    index = 0
    while index < 64:
        if byte(w, start + index) != byte(w, p + 64 + index):
            return refuse(w, 2)
        index = index + 1
    if string_is(w, state, 1) != 1:
        return refuse(w, 3)
    put(w, p + 8, 5)
    return instruction(w, 4)

def response_status(w:mutbuf) -> u64:
    node = field(w, 0, 5)
    if string_is(w, node, 1) == 1:
        return 1
    if string_is(w, node, 2) == 1:
        return 2
    return 0

def inline_response(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    p = length(w) - 32768
    if response_status(w) != 1:
        return 4294967293
    if get(w, p + 40) == 0:
        return instruction(w, 0)
    put(w, 56, 0)
    count = serialize(s, o, w, 0)
    if count >= 4294967000:
        return count
    put(w, p + 272, count)
    put(w, p + 264, 1)
    put(w, p + 288, 2)
    put(w, p + 8, 8)
    return instruction(w, 9)

def terminal_response(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    p = length(w) - 32768
    status = response_status(w)
    if status == 0:
        return 4294967293
    put(w, 56, 0)
    count = serialize(s, o, w, 0)
    if count >= 4294967000:
        return count
    put(w, p + 272, count)
    put(w, p + 264, status)
    put(w, p + 320, 8388608)
    put(w, 56, 0)
    cost_prefix(o, w)
    error = field(w, 0, 7)
    if error == 18446744073709551615:
        null_literal(o, w)
    else:
        count = subtree(s, o, w, error)
        if count >= 4294967000:
            return count
    cost_suffix(o, w)
    if get(w, 56) > 8388608:
        return 4294967274
    put(w, p + 280, get(w, 56))
    put(w, p + 288, 1 + get(w, p + 40) * 2)
    put(w, p + 8, 11)
    return instruction(w, 10)

def subtree(s:readbuf, o:mutbuf, w:mutbuf, node:u64) -> u64:
    record = 64 + node * 56
    parent = get(w, record + 8)
    sibling = get(w, record + 16)
    put(w, record + 8, 18446744073709551615)
    put(w, record + 16, 18446744073709551615)
    count = serialize(s, o, w, node)
    put(w, record + 8, parent)
    put(w, record + 16, sibling)
    return count

def word_at(w:mutbuf, start:u64, size:u64) -> u64:
    value = 0
    index = 0
    while index < size:
        value = value | (byte(w, start + index) << (index * 8))
        index = index + 1
    return value
'''


def matcher(name, values):
    result = f'\ndef {name}(w:mutbuf, start:u64, size:u64) -> u64:\n'
    groups = {}
    for number, value in enumerate(values, 1):
        raw = value.encode()
        groups.setdefault(len(raw), []).append((number, raw))
    for size, candidates in groups.items():
        result += f'    if size == {size}:\n'
        chunks = [(offset, min(8, size - offset)) for offset in range(0, size, 8)]
        for offset, count in chunks:
            result += f'        part{offset} = word_at(w, start + {offset}, {count})\n'
        for number, raw in candidates:
            checks = [f'part{offset} == {int.from_bytes(raw[offset:offset + count], "little")}'
                      for offset, count in chunks]
            result += '        if ' + ' and '.join(checks) + f':\n            return {number}\n'
        result += '        return 0\n'
    return result + '    return 0\n'


def literal(name, value):
    return '\n' + f'def {name}(o:mutbuf, w:mutbuf) -> u64:\n' + ''.join(
        f'    append_byte(o, w, {b})\n' for b in value) + '    return 0\n'


def response_recipe():
    from hepta.hia_agent_contract import VERSION

    def field(key, value=None, *, width=None):
        key = key.encode('ascii')
        if width is not None:
            return bytes((0, len(key), width)) + key
        if value is None:
            return bytes((1, len(key), 0)) + key
        text = value.encode('ascii')
        return bytes((0, len(key), len(text))) + key + text

    def writer(name, data):
        rows = [f'\ndef {name}(output:mutbuf, start:u64) -> u64:\n']
        chunks = range(0, len(data) - len(data) % 8, 8)
        for index in chunks:
            value = int.from_bytes(data[index:index + 8], 'little')
            rows.append(f'    put(output, start + {index}, {value})\n')
        for index in range(len(data) - len(data) % 8, len(data)):
            rows.append(f'    store(output, start + {index}, {data[index]})\n')
        rows.append('    return 0\n')
        return ''.join(rows)

    version = field('contract_version', VERSION)
    admitted = version + field('request_id', width=66)
    unadmitted = version + field('request_id', width=43)
    completed = field('status', 'completed') + field('result')
    rejected = field('status', 'rejected') + field('error')
    if len(admitted) != len(unadmitted) or len(admitted) + 66 + max(len(completed), len(rejected)) > 192:
        raise ValueError('journal response recipe exceeds its private envelope')
    functions = ''.join(writer(name, data) for name, data in (
        ('admitted_prefix', admitted), ('unadmitted_prefix', unadmitted),
        ('completed_suffix', completed), ('rejected_suffix', rejected),
    ))
    return len(admitted), len(completed), len(rejected), functions


def canonical_program():
    source = worker_canonical()
    source = replace_once(source, 'def serialize(s:readbuf, o:mutbuf, w:mutbuf) -> u64:',
                          'def serialize(s:readbuf, o:mutbuf, w:mutbuf, root:u64) -> u64:')
    source = replace_once(source, '    put(w, 56, 0)\n    node = 0\n', '    node = root\n')
    source = replace_once(source, '    store(o, index, value)\n',
                          '    store(o, get(w, length(w) - 32768 + 320) + index, value)\n')
    return source


def catalog_program():
    path = Path(__file__).resolve().parents[1] / 'docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json'
    raw = path.read_bytes()
    catalog = json.loads(raw)
    if tuple(row['name'] for row in catalog['tools']) != TOOLS[:-1]:
        raise ValueError('journal owner tool vocabulary changed')
    digest = sha256(raw).hexdigest().encode()
    check = ' or '.join(
        f'word_at(w, length(w) - 4096 + 1088 + {offset}, 8) != {int.from_bytes(bytes.fromhex(digest.decode())[offset:offset + 8], "little")}'
        for offset in range(0, 32, 8))
    return f'''
def bind_catalog(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    index = 0
    while index < length(s):
        store(o, index, byte(s, index))
        index = index + 1
    if widen(hash_sha256(o, w, length(s))) != 32:
        return 4294967293
    if {check}:
        return refuse(w, 7)
    return instruction(w, 12)
'''


def number_prefix_program():
    # Complete numeric prefixes for the HIA lexical projection. Incomplete
    # fractional/exponent suffixes stay in the projected input for preflight.
    tree = ast.parse(PREFLIGHT_SOURCE)
    atom = next(node for node in tree.body if node.name == 'atom')
    source = ast.unparse(atom)
    source = replace_once(source, '    if ch == 48:\n        return index + 1\n',
                          '    if ch == 48:\n        index = index + 1\n    else:\n')
    before, tail = source.split('    going = True\n', 1)
    loop, ending = tail.rsplit('    return index', 1)
    if ending.strip():
        raise ValueError('shared atom return changed')
    source = before + '        going = True\n' + ''.join(
        '    ' + line + '\n' for line in loop.splitlines()) + '''
    if index + 1 < size and byte(s, index) == 46:
        ch = byte(s, index + 1)
        if ch >= 48 and ch <= 57:
            index = index + 2
            going = True
            while going and index < size:
                ch = byte(s, index)
                if ch >= 48 and ch <= 57:
                    index = index + 1
                else:
                    going = False
    if index < size and (byte(s, index) == 101 or byte(s, index) == 69):
        exponent = index + 1
        if exponent < size and (byte(s, exponent) == 43 or byte(s, exponent) == 45):
            exponent = exponent + 1
        if exponent < size and byte(s, exponent) >= 48 and byte(s, exponent) <= 57:
            index = exponent + 1
            going = True
            while going and index < size:
                ch = byte(s, index)
                if ch >= 48 and ch <= 57:
                    index = index + 1
                else:
                    going = False
    return index
'''
    return source


def journal_data_source():
    # Ordinary JSON uses the longest complete number prefix. The surrounding
    # grammar diagnoses any incomplete suffix or missing separator. Reuse this
    # one HIA atom for both original-wire decoding and the lexical projection.
    tree = ast.parse(data_source())
    for index, node in enumerate(tree.body):
        if node.name == 'atom':
            tree.body[index] = ast.parse(number_prefix_program()).body[0]
            break
    else:
        raise ValueError('ordinary JSON atom disappeared')
    return ast.unparse(tree)


def diagnostic_program():
    # The projection occupies output; its key table and stack share disjoint
    # workspace regions. Each mutable owner is passed once. All grammar and
    # Unicode reason decisions remain the unchanged shared integer preflight.
    tree = ast.parse(PREFLIGHT_SOURCE)
    parameters = {node.name: [arg.arg for arg in node.args.args] for node in tree.body}
    class Projection(ast.NodeTransformer):
        def visit_FunctionDef(self, node):
            self.generic_visit(node)
            if 's' in parameters[node.name]:
                next(arg for arg in node.args.args if arg.arg == 's').annotation = ast.Name('mutbuf', ast.Load())
                node.args.args.append(ast.arg(arg='size', annotation=ast.Name('u64', ast.Load())))
            node.args.args = [arg for arg in node.args.args if arg.arg != 'o']
            return node
        def visit_Call(self, node):
            self.generic_visit(node)
            if isinstance(node.func, ast.Name):
                name = node.func.id
                if name == 'length' and isinstance(node.args[0], ast.Name):
                    if node.args[0].id == 's':
                        return ast.Name('size', ast.Load())
                    if node.args[0].id == 'o':
                        return ast.parse('length(w) - 4256 - 32768', mode='eval').body
                if name in ('get', 'put') and isinstance(node.args[0], ast.Name) and node.args[0].id == 'o':
                    node.args[0] = ast.Name('w', ast.Load())
                    node.args[1] = ast.BinOp(ast.Constant(4256), ast.Add(), node.args[1])
                if name in parameters:
                    if 'o' in parameters[name]:
                        node.args.pop(parameters[name].index('o'))
                    if 's' in parameters[name]:
                        node.args.append(ast.Name('size', ast.Load()))
            return node
    tree = ast.fix_missing_locations(Projection().visit(tree))
    # The scalar buffer accessors are exactly the existing decoder accessors.
    # Share them rather than consume extra blocks in the compiler's fixed
    # 1536-block profile; fail authoring if either dependency changes them.
    accessors = {node.name: ast.dump(node) for node in ast.parse(data_source()).body
                 if node.name in ('get', 'put')}
    for node in tree.body:
        if node.name in accessors and ast.dump(node) != accessors[node.name]:
            raise ValueError('diagnostic accessor no longer equals decoder accessor')
    tree.body = [node for node in tree.body if node.name not in accessors]
    return renamed(ast.unparse(tree), 'diagnostic_')


def journal_hash_program():
    """Expand only this journal's fixed eight-byte SHA word accesses.

    The original SHA body, full-width scratch words and access order remain
    intact. Every request still hashes the complete observed catalog. Keep
    this local so other composed owners retain their existing source images.
    """
    tree = ast.parse(hash_program())
    helpers = {'hash_get', 'hash_put'}
    found = set()
    initial = ast.dump(ast.parse('i = 0').body[0])
    condition = ast.dump(ast.parse('i < 8', mode='eval').body)
    increment = ast.dump(ast.parse('i = i + 1').body[0])
    for node in tree.body:
        if node.name not in helpers:
            continue
        found.add(node.name)
        loops = [(index, statement) for index, statement in enumerate(node.body)
                 if isinstance(statement, ast.While)]
        if len(loops) != 1:
            raise ValueError('journal SHA word helper no longer has one fixed loop')
        index, loop = loops[0]
        if (index == 0 or ast.dump(node.body[index - 1]) != initial
                or ast.dump(loop.test) != condition or loop.orelse
                or not loop.body or ast.dump(loop.body[-1]) != increment
                or any(isinstance(child, (ast.Break, ast.Continue, ast.While, ast.For))
                       for statement in loop.body for child in ast.walk(statement))):
            raise ValueError('journal SHA word loop changed its eight-byte contract')
        expanded = []
        for offset in range(8):
            class FixedIndex(ast.NodeTransformer):
                def visit_Name(self, name):
                    if name.id != 'i':
                        return name
                    if not isinstance(name.ctx, ast.Load):
                        raise ValueError('journal SHA word loop writes its fixed index')
                    return ast.copy_location(ast.Constant(offset), name)
            expanded.extend(FixedIndex().visit(copy.deepcopy(statement))
                            for statement in loop.body[:-1])
        node.body = node.body[:index - 1] + expanded + node.body[index + 1:]
    if found != helpers:
        raise ValueError('journal SHA word helpers changed their names')
    return ast.unparse(ast.fix_missing_locations(tree))


def source_program():
    restore = WORKER_ENTRY[WORKER_ENTRY.index('\ndef restore_order('):WORKER_ENTRY.index('\ndef request_fields(')]
    prefix_size, completed_size, rejected_size, recipes = response_recipe()
    entry = (ENTRY.replace('MAGIC_VALUE', str(MAGIC))
             .replace('RESPONSE_PREFIX_BYTES', str(prefix_size))
             .replace('COMPLETED_SUFFIX_BYTES', str(completed_size)).replace('REJECTED_SUFFIX_BYTES', str(rejected_size))
             .replace('UNADMITTED_FIRST_WORD', str(int.from_bytes(b'unadmitt', 'little'))))
    return '\n'.join((
        entry, recipes, catalog_program(),
        matcher('tool_code', TOOLS),
        matcher('field_code', ('tool', 'arguments', 'request_key', 'digest', 'status', 'state', 'error',
                               'selfhost_execution_backend', 'observation_id')),
        matcher('value_code', ('completed', 'rejected')),
        literal('key_prefix', b'{"key":'), literal('key_tool', b',"tool":'),
        literal('cost_prefix', b'{"error":'), literal('null_literal', b'null'),
        literal('cost_suffix', b',"replayed":false}'),
        restore, canonical_program(), journal_data_source(), diagnostic_program(),
        decimal_program(), format_program(), journal_hash_program(),
    ))


def document():
    nodes = ast.parse(source_program()).body
    if len({node.name for node in nodes}) != len(nodes):
        raise ValueError('duplicate composed HIA symbol')
    names = {node.name: 'f' + str(i) for i, node in enumerate(nodes)}
    signatures = {node.name: ([arg.annotation.id for arg in node.args.args], node.returns.id)
                  for node in nodes}
    total = total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = Builder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({'name': names[node.name],
                          'params': [builder.param(value) for value in builder.params],
                          'returns': [builder.returns], 'effects': ['read', 'write', 'trap'],
                          'entry': 'b0', 'blocks': builder.blocks})
    return compact_authoring_cfg({'schema': 'hepta.hia.program.v8',
                                  'module': 'agent_journal', 'functions': functions})


def main():
    path = Path(__file__).resolve().parents[1] / SOURCE_PATH
    path.write_text(render_assembly(document()))
    print(path.name, path.stat().st_size)


if __name__ == '__main__':
    main()
