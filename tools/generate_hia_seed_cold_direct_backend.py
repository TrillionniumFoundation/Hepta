"""Author the direct-register successor of the private cold SHA compiler.

The complete predecessor stays available. This profile retains its admission,
resource bounds, scalar widths, traps and control-flow semantics. Ten physical
registers carry live dirty scalar values. Constants are materialized at first
use or a proven live boundary; each block boundary is analyzed at its own
instruction, and predecessor materialization remains outside a backedge target.
Every select operand uses the same live cache. Complete 32-bit and 64-bit
conversions retain their live source and use direct zero extension or copying. Nonvolatile registers are saved
and restored by the original SysV entry and the workspace remains one MiB.

This author only serializes HIA source. Production compilation, arithmetic and
buffer checks execute the generated native HIA, with no Python fallback.
"""
import argparse
import ast
import copy
from hashlib import sha256
from pathlib import Path

from tools.generate_hia_seed_cold_sha_backend import program as parent_program
from tools.generate_hia_worker_config_json import document
from hepta.hia_agent_assembly import render_assembly

PARENT_SHA256 = "26f0cdfdd12c92a13aeeda92c5a090af32a93705fa40ad0869bdebc0aba464df"
PROGRAM_SHA256 = '4f78af81a262c2f253e1ba389937bc1d2e25e57649f6bf5c93c768aa1526d60c'
SOURCE = "examples/hia_bootstrap/seed_cold_direct_backend.hepta"

CHANGED = ('generate', 'public_entry', 'instruction', 'scalar', 'resource', 'scalar_cache_reset', 'resource_fixed_access', 'extra_cache_clear', 'extra_cache_forget', 'extra_cached_load', 'extra_cache_assign', 'direct_read', 'direct_choose', 'direct_scalar', 'direct_copy_cast')
REMOVED = ('dead_store_required', 'constant_store_required', 'extra_cache_soon')
FUNCTION_ORDER = ('seed_cold_sha_backend', 'header', 'boundary', 'boundaries', 'instructions', 'data', 'register_list', 'edge_admit', 'zero_tail', 'scalar_admit', 'resource_admit', 'command', 'generate', 'enc', 'immediate', 'load', 'save', 'address', 'value_load', 'value_save', 'patch', 'absolute_target', 'failure', 'resolve', 'prologue', 'public_entry', 'function_entry', 'stage', 'edge', 'instruction', 'normalize', 'condition', 'scalar', 'resource', 'emit', 'valid', 'signed32', 'encode_data', 'encode_arithmetic', 'encode_control', 'rr', 'memory', 'little', 'word', 'put', 'get', 'mark_shift_entries', 'scalar_cache_reset', 'scalar_cached_load', 'scalar_cache_result', 'fixed_access_index', 'resource_fixed_access', 'copy_injective_edge', 'dead_store_clear', 'dead_store_list_read', 'dead_store_edge_live', 'dead_store_live', 'extra_cache_clear', 'extra_cache_forget', 'extra_cached_load', 'extra_cache_assign', 'direct_read', 'direct_choose', 'direct_scalar', 'direct_copy_cast')
REPLACEMENT_PROGRAM = r"""
def generate(s: readbuf, o: mutbuf, w: mutbuf) -> u64:
    put(w, 835072, 0)
    put(w, 835104, 1)
    put(w, 835112, 0)
    put(w, 835008, 0)
    constant_slot = 0
    while constant_slot < get(w, 56):
        put(w, 840000 + constant_slot * 16, 0)
        constant_slot = constant_slot + 1
    put(w, 0, 0)
    put(w, 16, 0)
    put(w, 24, 0)
    mark_shift_entries(s, w)
    dead_store_clear(s, w)
    cache_index = 0
    while cache_index < 10:
        put(w, 834008 + cache_index * 32, 0)
        cache_index = cache_index + 1
    scalar_cache_reset(s, o, w)
    public_entry(o, w)
    at = get(w, 40)
    owner = 0
    while at < get(w, 48):
        if owner + 1 < get(w, 72) and at == get(w, 304 + owner * 32):
            owner = owner + 1
        if at == get(w, 272 + owner * 32):
            put(w, 264 + owner * 32, get(w, 0))
            function_entry(o, w, get(w, 256 + owner * 32))
        put(w, 835008, at)
        if get(w, 8192 + (at - get(w, 40) >> 6) * 8) != 0:
            scalar_cache_reset(s, o, w)
        position = get(w, 0)
        instruction(s, o, w, at)
        put(w, 8192 + (at - get(w, 40) >> 6) * 8, position)
        at = at + 64
    put(w, 32, get(w, 0))
    enc(o, w, 32, 0, 0, 0, 0, 0)
    return 0

def public_entry(o: mutbuf, w: mutbuf) -> u64:
    prologue(o, w, 160)
    save(o, w, 3, 5, 0 - 144)
    save(o, w, 12, 5, 0 - 112)
    save(o, w, 13, 5, 0 - 120)
    save(o, w, 14, 5, 0 - 128)
    save(o, w, 15, 5, 0 - 136)
    save(o, w, 7, 5, 0 - 80)
    save(o, w, 6, 5, 0 - 72)
    save(o, w, 2, 5, 0 - 64)
    save(o, w, 1, 5, 0 - 56)
    save(o, w, 8, 5, 0 - 48)
    save(o, w, 9, 5, 0 - 40)
    address(o, w, 0, 5, 0 - 80)
    save(o, w, 0, 5, 0 - 104)
    address(o, w, 0, 5, 0 - 64)
    save(o, w, 0, 5, 0 - 96)
    address(o, w, 0, 5, 0 - 48)
    save(o, w, 0, 5, 0 - 88)
    address(o, w, 7, 5, 0 - 104)
    address(o, w, 6, 5, 0 - 32)
    patch(o, w, 35, 0, 9223372036854775808)
    load(o, w, 0, 5, 0 - 32)
    load(o, w, 12, 5, 0 - 112)
    load(o, w, 13, 5, 0 - 120)
    load(o, w, 14, 5, 0 - 128)
    load(o, w, 15, 5, 0 - 136)
    load(o, w, 3, 5, 0 - 144)
    normalize(o, w, 32)
    enc(o, w, 31, 0, 0, 0, 0, 0)
    enc(o, w, 30, 0, 0, 0, 0, 0)
    return 0

def instruction(s: readbuf, o: mutbuf, w: mutbuf, at: u64) -> u64:
    put(w, 835008, at)
    op = word(s, at)
    if op > 27 and op != 32:
        if op == 38:
            if choose(word(s, word(s, at + 8)) == 3 or word(s, word(s, at + 8)) == 4 or word(s, word(s, at + 8)) == 5 or (word(s, word(s, at + 8)) == 24) or (word(s, word(s, at + 8)) == 25) or (word(s, word(s, at + 8)) == 26), 1, 0) == 1:
                put(w, 216, 0)
                put(w, 232, 0)
                put(w, 835008, at)
            else:
                scalar_cache_reset(s, o, w)
        else:
            scalar_cache_reset(s, o, w)
    if op <= 27:
        if op == 25 and get(w, 840000 + word(s, at + 16) * 16) == get(w, 835104):
            constant_value = get(w, 840008 + word(s, at + 16) * 16)
            if word(s, at + 40) < 64:
                constant_value = constant_value & (1 << word(s, at + 40)) - 1
            put(w, 840008 + word(s, at + 8) * 16, constant_value)
            put(w, 840000 + word(s, at + 8) * 16, get(w, 835104))
            put(w, 835112, 1)
            extra_cache_forget(w, word(s, at + 8))
            if get(w, 216) != 0 and get(w, 208) == word(s, at + 8):
                put(w, 216, 0)
            if get(w, 232) != 0 and get(w, 224) == word(s, at + 8):
                put(w, 232, 0)
        else:
            scalar(s, o, w, at, op)
            put(w, 840000 + word(s, at + 8) * 16, 0)
    elif op == 32:
        put(w, 840008 + word(s, at + 8) * 16, word(s, at + 16))
        put(w, 840000 + word(s, at + 8) * 16, get(w, 835104))
        put(w, 835112, 1)
        extra_cache_forget(w, word(s, at + 8))
        if get(w, 216) != 0 and get(w, 208) == word(s, at + 8):
            put(w, 216, 0)
        if get(w, 232) != 0 and get(w, 224) == word(s, at + 8):
            put(w, 232, 0)
        return 0
    elif op == 33:
        stage(s, o, w, word(s, at + 16), word(s, at + 24))
        address(o, w, 7, 5, get(w, 96))
        address(o, w, 6, 5, get(w, 96))
        patch(o, w, 35, 0, 9223372036854775808 | word(s, at + 8))
        load(o, w, 0, 5, get(w, 96))
        value_save(o, w, 0, word(s, word(s, at + 32)))
    elif op == 34:
        value_load(o, w, 0, word(s, word(s, at + 8)))
        load(o, w, 6, 5, 0 - 8)
        save(o, w, 0, 6, 0)
        enc(o, w, 31, 0, 0, 0, 0, 0)
        enc(o, w, 30, 0, 0, 0, 0, 0)
    elif op == 35:
        enc(o, w, 32, 0, 0, 0, 0, 0)
    elif op == 36:
        edge(s, o, w, word(s, at + 8))
    elif op == 37:
        value_load(o, w, 0, word(s, at + 8))
        enc(o, w, 15, 0, 0, 0, 0, 0)
        other = patch(o, w, 34, 4, 0)
        edge(s, o, w, word(s, at + 16))
        absolute_target(w, other, get(w, 0))
        edge(s, o, w, word(s, at + 24))
    else:
        resource_fixed_access(s, o, w, at)
        constant_output = 0
        while constant_output < word(s, at + 40):
            put(w, 840000 + word(s, word(s, at + 32) + constant_output * 8) * 16, 0)
            constant_output = constant_output + 1
    return 0

def scalar(s: readbuf, o: mutbuf, w: mutbuf, at: u64, op: u64) -> u64:
    put(w, 835008, at)
    if direct_scalar(s, o, w, at, op) == 1:
        return 0
    if op == 9 or op == 10:
        if at >= get(w, 40) + 64 and get(w, 8192 + (at - get(w, 40) >> 6) * 8) == 0:
            if word(s, at - 64) == 32 and word(s, at - 56) == word(s, at + 24):
                shift = word(s, at - 48)
                width = word(s, at + 40)
                if shift < width:
                    scalar_cached_load(s, o, w, 0, word(s, at + 16))
                    enc(o, w, 17, 0, 0, shift, choose(op == 9, 0, 1), 0)
                    normalize(o, w, width)
                    scalar_cache_result(w, word(s, at + 8))
                    extra_cache_assign(s, o, w, 0, word(s, at + 8), 1)
                    return 0
    if get(w, 216) != 0 and get(w, 208) == word(s, at + 24) and (op == 1 or op == 3 or op == 12 or (op == 13) or (op == 14) or (op == 16) or (op == 17) or (op == 22) or (op == 23)):
        scalar_cached_load(s, o, w, 1, word(s, at + 16))
    else:
        scalar_cached_load(s, o, w, 0, word(s, at + 16))
        scalar_cached_load(s, o, w, 1, word(s, at + 24))
    width = word(s, at + 40)
    if op == 1:
        enc(o, w, 9, 0, 1, 0, 0, 0)
    elif op == 2:
        enc(o, w, 10, 0, 1, 0, 0, 0)
    elif op == 3:
        enc(o, w, 18, 0, 1, 0, 0, 0)
    elif op == 9 or op == 10:
        immediate(o, w, 11, width)
        enc(o, w, 14, 1, 11, 0, 0, 0)
        failure(o, w, 3)
        enc(o, w, 17, 0, 0, 0, choose(op == 9, 0, 1), 1)
    elif op == 12 or op == 13 or op == 14:
        enc(o, w, op - 1, 0, 1, 0, 0, 0)
    elif op == 15:
        enc(o, w, 24, 0, 0, 0, 0, 0)
    elif op >= 16 and op <= 21:
        enc(o, w, 14, 0, 1, 0, 0, 0)
        immediate(o, w, 0, 0)
        enc(o, w, 26, 0, 0, 0, condition(op), 0)
    elif op == 22 or op == 23:
        enc(o, w, choose(op == 22, 11, 12), 0, 1, 0, 0, 0)
    elif op == 24:
        enc(o, w, 15, 0, 0, 0, 0, 0)
        immediate(o, w, 0, 0)
        enc(o, w, 26, 0, 0, 0, 4, 0)
    elif op == 27:
        extra_cached_load(s, o, w, 2, word(s, at + 32))
        enc(o, w, 15, 0, 0, 0, 0, 0)
        enc(o, w, 2, 0, 2, 0, 0, 0)
        enc(o, w, 27, 0, 1, 0, 5, 0)
    normalize(o, w, width)
    scalar_cache_result(w, word(s, at + 8))
    extra_cache_assign(s, o, w, 0, word(s, at + 8), 1)
    return 0

def resource(s: readbuf, o: mutbuf, w: mutbuf, at: u64) -> u64:
    site = word(s, at + 8)
    code = word(s, site)
    inputs = word(s, at + 16)
    if choose(code == 3 or code == 4 or code == 5 or (code == 24) or (code == 25) or (code == 26), 1, 0) == 1:
        extra_cached_load(s, o, w, 0, word(s, inputs))
    else:
        value_load(o, w, 0, word(s, inputs))
    if code == 3:
        load(o, w, 0, 0, 8)
        extra_cache_assign(s, o, w, 0, word(s, word(s, at + 32)), 1)
        return 0
    if choose(code == 3 or code == 4 or code == 5 or (code == 24) or (code == 25) or (code == 26), 1, 0) == 1:
        extra_cached_load(s, o, w, 1, word(s, inputs + 8))
    else:
        value_load(o, w, 1, word(s, inputs + 8))
    load(o, w, 2, 0, 8)
    enc(o, w, 14, 1, 2, 0, 0, 0)
    if code == 4 or code == 5:
        failure(o, w, 3)
    else:
        failure(o, w, 7)
        enc(o, w, 10, 2, 1, 0, 0, 0)
        if code == 24 or code == 25 or code == 26:
            immediate(o, w, 11, 8)
            enc(o, w, 14, 2, 11, 0, 0, 0)
            failure(o, w, 2)
        else:
            if choose(code == 3 or code == 4 or code == 5 or (code == 24) or (code == 25) or (code == 26), 1, 0) == 1:
                extra_cached_load(s, o, w, 8, word(s, inputs + 16))
            else:
                value_load(o, w, 8, word(s, inputs + 16))
            enc(o, w, 14, 8, 2, 0, 0, 0)
            failure(o, w, 7)
    load(o, w, 0, 0, 0)
    enc(o, w, 9, 0, 1, 0, 0, 0)
    if code == 4:
        enc(o, w, 7, 0, 0, 0, 0, 0)
    elif code == 24 or code == 25:
        load(o, w, 0, 0, 0)
        if code == 25:
            emit(o, w, 72)
            emit(o, w, 15)
            emit(o, w, 200)
    elif code == 26:
        if choose(code == 3 or code == 4 or code == 5 or (code == 24) or (code == 25) or (code == 26), 1, 0) == 1:
            extra_cached_load(s, o, w, 2, word(s, inputs + 16))
        else:
            value_load(o, w, 2, word(s, inputs + 16))
        save(o, w, 2, 0, 0)
        return 0
    elif code == 5:
        if choose(code == 3 or code == 4 or code == 5 or (code == 24) or (code == 25) or (code == 26), 1, 0) == 1:
            extra_cached_load(s, o, w, 2, word(s, inputs + 16))
        else:
            value_load(o, w, 2, word(s, inputs + 16))
        enc(o, w, 8, 2, 0, 0, 0, 0)
        return 0
    else:
        enc(o, w, 2, 7, 0, 0, 0, 0)
        if choose(code == 3 or code == 4 or code == 5 or (code == 24) or (code == 25) or (code == 26), 1, 0) == 1:
            extra_cached_load(s, o, w, 0, word(s, inputs + 24))
        else:
            value_load(o, w, 0, word(s, inputs + 24))
        enc(o, w, 2, 1, 8, 0, 0, 0)
        enc(o, w, 15, 1, 1, 0, 0, 0)
        done = patch(o, w, 34, 4, 0)
        loop = get(w, 0)
        enc(o, w, 8, 0, 7, 0, 0, 0)
        enc(o, w, 16, 7, 0, 1, 0, 0)
        enc(o, w, 16, 1, 0, 1, 3, 0)
        patch(o, w, 34, 5, 4611686018427387904 | loop)
        absolute_target(w, done, get(w, 0))
        return 0
    extra_cache_assign(s, o, w, 0, word(s, word(s, at + 32)), 1)
    return 0

def scalar_cache_reset(s: readbuf, o: mutbuf, w: mutbuf) -> u64:
    extra_cache_clear(o, w)
    if get(w, 835112) == 1:
        at = get(w, 835008)
        low = get(w, 272)
        high = get(w, 48)
        owner = 0
        while owner + 1 < get(w, 72):
            boundary = get(w, 304 + owner * 32)
            if boundary > at:
                high = boundary
                owner = get(w, 72)
            else:
                low = boundary
                owner = owner + 1
        constant_slot = 0
        while constant_slot < get(w, 56):
            if get(w, 840000 + constant_slot * 16) == get(w, 835104):
                if dead_store_live(s, w, constant_slot, at, 4611686018427387904 | (get(w, 835104) << 12) + constant_slot + 1, 0, low, high) == 1:
                    immediate(o, w, 0, get(w, 840008 + constant_slot * 16))
                    value_save(o, w, 0, constant_slot)
            constant_slot = constant_slot + 1
    put(w, 835112, 0)
    put(w, 835104, get(w, 835104) + 1)
    put(w, 216, 0)
    put(w, 232, 0)
    return 0

def resource_fixed_access(s: readbuf, o: mutbuf, w: mutbuf, at: u64) -> u64:
    site = word(s, at + 8)
    code = word(s, site)
    inputs = word(s, at + 16)
    if code == 4 or code == 5 or code == 24 or (code == 25) or (code == 26):
        index = fixed_access_index(s, w, at, word(s, inputs + 8))
        if index != 18446744073709551615:
            width = choose(code == 4 or code == 5, 1, 8)
            if choose(code == 3 or code == 4 or code == 5 or (code == 24) or (code == 25) or (code == 26), 1, 0) == 1:
                extra_cached_load(s, o, w, 0, word(s, inputs))
            else:
                value_load(o, w, 0, word(s, inputs))
            load(o, w, 2, 0, 8)
            immediate(o, w, 11, index + width)
            enc(o, w, 14, 2, 11, 0, 0, 0)
            failure(o, w, 2)
            load(o, w, 0, 0, 0)
            if code == 5 or code == 26:
                if choose(code == 3 or code == 4 or code == 5 or (code == 24) or (code == 25) or (code == 26), 1, 0) == 1:
                    extra_cached_load(s, o, w, 2, word(s, inputs + 16))
                else:
                    value_load(o, w, 2, word(s, inputs + 16))
                if code == 5:
                    enc(o, w, 8, 2, 0, index, 0, 0)
                else:
                    save(o, w, 2, 0, index)
                return 0
            if code == 4:
                enc(o, w, 7, 0, 0, index, 0, 0)
            else:
                load(o, w, 0, 0, index)
                if code == 25:
                    emit(o, w, 72)
                    emit(o, w, 15)
                    emit(o, w, 200)
            extra_cache_assign(s, o, w, 0, word(s, word(s, at + 32)), 1)
            return 0
    return resource(s, o, w, at)

def extra_cache_clear(o: mutbuf, w: mutbuf) -> u64:
    index = 0
    while index < 10:
        row = 834000 + index * 32
        if get(w, row + 8) == 1 and get(w, row + 24) == 1:
            value_save(o, w, choose(index == 9, 3, choose(index < 3, 8 + index, choose(index < 5, index + 3, index + 7))), get(w, row))
        put(w, row + 8, 0)
        put(w, row + 24, 0)
        index = index + 1
    put(w, 835000, 0)
    return 0

def extra_cache_forget(w: mutbuf, slot: u64) -> u64:
    index = 0
    while index < 10:
        row = 834000 + index * 32
        if get(w, row) == slot:
            put(w, row + 8, 0)
            put(w, row + 24, 0)
        index = index + 1
    return 0

def extra_cached_load(s: readbuf, o: mutbuf, w: mutbuf, reg: u64, slot: u64) -> u64:
    if get(w, 840000 + slot * 16) == get(w, 835104):
        immediate(o, w, reg, get(w, 840008 + slot * 16))
        return 0
    index = 0
    while index < 10:
        row = 834000 + index * 32
        if get(w, row + 8) == 1 and get(w, row) == slot:
            enc(o, w, 2, reg, choose(index == 9, 3, choose(index < 3, 8 + index, choose(index < 5, index + 3, index + 7))), 0, 0, 0)
            put(w, 835000, get(w, 835000) + 1)
            put(w, row + 16, get(w, 835000))
            return 0
        index = index + 1
    return value_load(o, w, reg, slot)

def extra_cache_assign(s: readbuf, o: mutbuf, w: mutbuf, reg: u64, slot: u64, dirty: u64) -> u64:
    extra_cache_forget(w, slot)
    chosen = 0
    oldest = 18446744073709551615
    index = 0
    while index < 10:
        row = 834000 + index * 32
        if get(w, row + 8) == 0:
            chosen = index
            index = 10
        else:
            if get(w, row + 16) < oldest:
                chosen = index
                oldest = get(w, row + 16)
            index = index + 1
    row = 834000 + chosen * 32
    if get(w, row + 8) == 1 and get(w, row + 24) == 1:
        at = get(w, 835008)
        low = get(w, 272)
        high = get(w, 48)
        owner = 0
        while owner + 1 < get(w, 72):
            boundary = get(w, 304 + owner * 32)
            if boundary > at:
                high = boundary
                owner = get(w, 72)
            else:
                low = boundary
                owner = owner + 1
        if dead_store_live(s, w, get(w, row), at + 64, 9223372036854775808 | (at << 6) + chosen + 48, 0, low, high) == 1:
            value_save(o, w, choose(chosen == 9, 3, choose(chosen < 3, 8 + chosen, choose(chosen < 5, chosen + 3, chosen + 7))), get(w, row))
    enc(o, w, 2, choose(chosen == 9, 3, choose(chosen < 3, 8 + chosen, choose(chosen < 5, chosen + 3, chosen + 7))), reg, 0, 0, 0)
    put(w, row, slot)
    put(w, row + 8, 1)
    put(w, 835000, get(w, 835000) + 1)
    put(w, row + 16, get(w, 835000))
    put(w, row + 24, dirty)
    return 0

def direct_read(s: readbuf, o: mutbuf, w: mutbuf, slot: u64, scratch: u64) -> u64:
    if get(w, 840000 + slot * 16) == get(w, 835104):
        immediate(o, w, scratch, get(w, 840008 + slot * 16))
        return scratch
    index = 0
    while index < 10:
        row = 834000 + index * 32
        if get(w, row + 8) == 1 and get(w, row) == slot:
            put(w, 835000, get(w, 835000) + 1)
            put(w, row + 16, get(w, 835000))
            return choose(index == 9, 3, choose(index < 3, 8 + index, choose(index < 5, index + 3, index + 7)))
        index = index + 1
    value_load(o, w, scratch, slot)
    return scratch

def direct_choose(s: readbuf, o: mutbuf, w: mutbuf, at: u64, left: u64, right: u64) -> u64:
    low = get(w, 272)
    high = get(w, 48)
    target = word(s, at + 8)
    chosen = 18446744073709551615
    skip = 0
    index = 0
    while index < 10:
        row = 834000 + index * 32
        if get(w, row + 8) == 1 and get(w, row) == target:
            chosen = index
            skip = 1
        index = index + 1
    if chosen == 18446744073709551615:
        low = get(w, 272)
        high = get(w, 48)
        owner = 0
        while owner + 1 < get(w, 72):
            boundary = get(w, 304 + owner * 32)
            if boundary > at:
                high = boundary
                owner = get(w, 72)
            else:
                low = boundary
                owner = owner + 1
        index = 0
        while index < 10 and chosen == 18446744073709551615:
            row = 834000 + index * 32
            slot = get(w, row)
            if get(w, row + 8) == 1 and (slot == word(s, at + 16) or slot == word(s, at + 24)):
                if dead_store_live(s, w, slot, at + 64, 9223372036854775808 | (at << 6) + index + 1, 0, low, high) == 0:
                    chosen = index
                    skip = 1
            index = index + 1
    if chosen == 18446744073709551615:
        index = 0
        oldest = 18446744073709551615
        while index < 10:
            row = 834000 + index * 32
            physical = choose(index == 9, 3, choose(index < 3, 8 + index, choose(index < 5, index + 3, index + 7)))
            if get(w, row + 8) == 0:
                chosen = index
                index = 10
            else:
                if physical != left and physical != right and (get(w, row + 16) < oldest):
                    chosen = index
                    oldest = get(w, row + 16)
                index = index + 1
    row = 834000 + chosen * 32
    physical = choose(chosen == 9, 3, choose(chosen < 3, 8 + chosen, choose(chosen < 5, chosen + 3, chosen + 7)))
    if skip == 0 and get(w, row + 8) == 1 and (get(w, row + 24) == 1):
        if dead_store_live(s, w, get(w, row), at + 64, 9223372036854775808 | (at << 6) + chosen + 16, 0, low, high) == 1:
            value_save(o, w, physical, get(w, row))
    put(w, row, target)
    put(w, row + 8, 1)
    put(w, 835000, get(w, 835000) + 1)
    put(w, row + 16, get(w, 835000))
    put(w, row + 24, 1)
    return physical

def direct_scalar(s: readbuf, o: mutbuf, w: mutbuf, at: u64, op: u64) -> u64:
    if op == 25:
        return direct_copy_cast(s, o, w, at)
    if op != 1 and op != 2 and (op != 3) and (op != 9) and (op != 10) and (op != 12) and (op != 13) and (op != 14):
        return 0
    width = word(s, at + 40)
    known = 0
    constant = 0
    if get(w, 840000 + word(s, at + 24) * 16) == get(w, 835104):
        known = 1
        constant = get(w, 840008 + word(s, at + 24) * 16)
    if op == 9 or op == 10:
        if at >= get(w, 40) + 64 and get(w, 8192 + (at - get(w, 40) >> 6) * 8) == 0:
            if word(s, at - 64) == 32 and word(s, at - 56) == word(s, at + 24):
                known = 1
                constant = word(s, at - 48)
        if known == 0 or constant >= width:
            return 0
    mask32 = 0
    immediate_kind = 0
    if known == 1:
        if op == 12 and constant == 4294967295 and (width >= 32):
            mask32 = 1
        if signed32(constant) == 1:
            if op == 1 or op == 2 or op == 12 or (op == 13) or (op == 14):
                immediate_kind = 1
            elif op == 3:
                immediate_kind = 2
    left = direct_read(s, o, w, word(s, at + 16), 0)
    right = 1
    if op != 9 and op != 10 and (mask32 == 0) and (immediate_kind == 0):
        right = direct_read(s, o, w, word(s, at + 24), 1)
    destination = direct_choose(s, o, w, at, left, right)
    if destination == right and left != right:
        enc(o, w, 2, 2, right, 0, 0, 0)
        right = 2
    if destination != left and mask32 == 0:
        enc(o, w, 2, destination, left, 0, 0, 0)
    if mask32 == 1:
        if left >= 8 or destination >= 8:
            emit(o, w, 64 | left >> 3 << 2 | destination >> 3)
        emit(o, w, 137)
        emit(o, w, 192 | (left & 7) << 3 | destination & 7)
    elif immediate_kind != 0:
        if immediate_kind == 1:
            enc(o, w, 16, destination, 0, constant, choose(op == 1, 0, choose(op == 2, 3, choose(op == 12, 2, choose(op == 13, 1, 4)))), 0)
        else:
            emit(o, w, 72 | destination >> 3 << 2 | destination >> 3)
            emit(o, w, 105)
            emit(o, w, 192 | (destination & 7) << 3 | destination & 7)
            little(o, w, constant, 4)
    elif op == 1:
        enc(o, w, 9, destination, right, 0, 0, 0)
    elif op == 2:
        enc(o, w, 10, destination, right, 0, 0, 0)
    elif op == 3:
        enc(o, w, 18, destination, right, 0, 0, 0)
    elif op == 9 or op == 10:
        enc(o, w, 17, destination, 0, constant, choose(op == 9, 0, 1), 0)
    else:
        enc(o, w, op - 1, destination, right, 0, 0, 0)
    if width == 32 and mask32 == 0:
        if destination >= 8:
            emit(o, w, 69)
        emit(o, w, 137)
        emit(o, w, 192 | (destination & 7) << 3 | destination & 7)
    elif width < 32:
        immediate(o, w, 11, (1 << width) - 1)
        enc(o, w, 11, destination, 11, 0, 0, 0)
    put(w, 216, 0)
    put(w, 232, 0)
    put(w, 835072, get(w, 835072) + 1)
    return 1

def direct_copy_cast(s: readbuf, o: mutbuf, w: mutbuf, at: u64) -> u64:
    width = word(s, at + 40)
    if width != 32 and width != 64:
        return 0
    left = direct_read(s, o, w, word(s, at + 16), 0)
    destination = direct_choose(s, o, w, at, left, 1)
    if width == 32:
        if left >= 8 or destination >= 8:
            emit(o, w, 64 | left >> 3 << 2 | destination >> 3)
        emit(o, w, 137)
        emit(o, w, 192 | (left & 7) << 3 | destination & 7)
    elif destination != left:
        enc(o, w, 2, destination, left, 0, 0, 0)
    put(w, 216, 0)
    put(w, 232, 0)
    return 1
"""


def specialize(parent):
    if sha256(parent.encode()).hexdigest() != PARENT_SHA256:
        raise ValueError("complete private SHA predecessor differs")
    original = ast.parse(parent)
    previous = {node.name: node for node in original.body}
    if len(previous) != len(original.body):
        raise ValueError("duplicate predecessor function")
    replacement = ast.parse(REPLACEMENT_PROGRAM)
    changed = {node.name: node for node in replacement.body}
    if tuple(changed) != CHANGED or len(changed) != len(replacement.body):
        raise ValueError("direct-register replacement authority differs")
    members = {name: copy.deepcopy(node) for name, node in previous.items()
               if name not in REMOVED}
    members.update(changed)
    if set(members) != set(FUNCTION_ORDER) or len(FUNCTION_ORDER) != 65:
        raise ValueError("complete successor function set differs")
    successor = ast.Module(body=[members[name] for name in FUNCTION_ORDER],
                           type_ignores=[])
    raw = ast.unparse(ast.fix_missing_locations(successor)) + "\n"
    if sha256(raw.encode()).hexdigest() != PROGRAM_SHA256:
        raise ValueError("direct-register program differs")
    if restore_parent(raw, parent) != parent:
        raise ValueError("complete predecessor inverse differs")
    return raw


def restore_parent(successor, parent):
    if sha256(parent.encode()).hexdigest() != PARENT_SHA256:
        raise ValueError("unknown predecessor")
    if sha256(successor.encode()).hexdigest() != PROGRAM_SHA256:
        raise ValueError("unknown direct-register successor")
    original = ast.parse(parent)
    nodes = {node.name: node for node in ast.parse(successor).body}
    restored = ast.Module(body=[
        copy.deepcopy(node if node.name in CHANGED or node.name in REMOVED
                      else nodes[node.name])
        for node in original.body
    ], type_ignores=[])
    raw = ast.unparse(ast.fix_missing_locations(restored)) + "\n"
    if raw != parent:
        raise ValueError("unmodified predecessor function differs")
    return raw


def program():
    return specialize(parent_program())


def render():
    # Keep the actually qualified module identity and f0 entry unchanged.
    return render_assembly(document(program(), "seed_cold_sha_direct_backend")).encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    path = Path(__file__).resolve().parents[1] / SOURCE
    raw = render()
    if args.check:
        if path.read_bytes() != raw:
            raise SystemExit("direct-register HIA source differs")
    else:
        path.write_bytes(raw)
    print("COLD_DIRECT_BACKEND_SOURCE", len(raw), sha256(raw).hexdigest())


if __name__ == "__main__":
    main()
