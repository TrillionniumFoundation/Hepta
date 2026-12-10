"""Author the complete public selfhost continuation policy as bounded HIA.

The fixed Linux transport performs only sealed byte transfers and child
lifetimes. This image owns every D/E frame, continuation, diagnostic and final
Core equality decision. The original component limits remain independent.
"""
from __future__ import annotations

import argparse
import ast
from hashlib import sha256
import json
from pathlib import Path
import re

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_json_decode import source_program as json_source
from tools.generate_hia_sha256 import source_program as hash_source
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions
from tools.generate_hia_system_jobctl_request import RequestBuilder

ROOT = Path(__file__).resolve().parents[1]
SOURCE = 'examples/hia_bootstrap/core_public_selfhost_owner.hepta'
M = lambda value: int.from_bytes(value.encode('ascii'), 'little')
CONSTANTS = dict(WIRE=8 << 20, IMAGE=1 << 20, OUT=18 << 20, WORK=32 << 20,
    META=131072, PHASE=131072, STATUS=131080, OUTPUT_SIZE=131088, EXIT=131096,
    ORIGIN=131104, NOMINAL_PROFILE=131112, ORIGINAL_SIZE=131120,
    SOURCE_SIZE=131128, CORE_SIZE=131136, FIRST_STATUS=131144, FIRST_SIZE=131152,
    RAW_SIZE=131160, BINDING=131200, RAW_HASH=131328, ORIGINAL_HASH=131360,
    SOURCE_HASH=131392, ORIGINAL=1 << 20, CORE=9 << 20, DIAG=17 << 20,
    FRAME=M('HIAPUBD1'), NOMINAL=M('HIAVCF01'), TRAILER=M('HIAPOWN1'),
    NONE=(1 << 64) - 1)
TRAILER_BYTES = 224

POLICY = r'''
def owner(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(o) != OUT or length(w) != WORK:
        return 4294967293
    phase = get(w, PHASE)
    if phase == 0:
        return begin(s, o, w)
    if phase == 1:
        return first_public(s, o, w)
    if phase == 2:
        return admitted(s, o, w)
    if phase == 3:
        return final_public(s, o, w)
    if phase == 4:
        return diagnostic(s, o, w)
    return 4294967293

def begin(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) == 0 or length(s) > WIRE or get(w, STATUS) != 0:
        return 4294967295
    i = 0
    nonzero_compiler = 0
    nonzero_contract = 0
    while i < 64:
        if byte(w, BINDING + i) != byte(w, BINDING + 64 + i):
            return 4294967293
        if i < 32:
            nonzero_compiler = nonzero_compiler | byte(w, BINDING + i)
        else:
            nonzero_contract = nonzero_contract | byte(w, BINDING + i)
        i = i + 1
    if nonzero_compiler == 0 or nonzero_contract == 0:
        return 4294967293
    if widen(hash_piece(s, o, w, 0, length(s), 0)) != 32:
        return 4294967293
    copy_mut(o, w, 0, RAW_HASH, 32)
    put(w, RAW_SIZE, length(s))
    put(w, PHASE, 1)
    put(w, OUTPUT_SIZE, length(s))
    copy_input(s, o, 0, 0, length(s))
    return 1

def public_frame(s:readbuf, w:mutbuf) -> u64:
    if length(s) < 96 or length(s) > 96 + 2 * WIRE + IMAGE:
        return NONE
    if read_word(s, 0) != FRAME or read_word(s, 8) != 1:
        return NONE
    action = read_word(s, 16)
    profile = read_word(s, 24)
    canonical = read_word(s, 32)
    wire = read_word(s, 40)
    image = read_word(s, 48)
    exports = read_word(s, 56)
    names = read_word(s, 64)
    kind = read_word(s, 72)
    code = read_word(s, 80)
    message = read_word(s, 88)
    if canonical > WIRE or wire > WIRE or image > IMAGE or exports > wire or names > wire - exports:
        return NONE
    if action == 2:
        if get(w, STATUS) != 2 or canonical != 0 or wire != 0 or image != 0 or exports != 0 or names != 0:
            return NONE
        if message > WIRE + 262144 + 4096 or length(s) != 96 + message:
            return NONE
        if kind == 1 and profile == 1 and public_code(code) and message != 0:
            return 2
        if kind == 2 and profile == 0 and code == 0 and message != 0:
            return 2
        if kind == 3 and (profile == 2 or profile == 3) and code <= 4294967295 and message == 0:
            return 2
        if kind == 4 and profile == 0 and code == 0 and message != 0:
            return 2
        if kind == 5 and profile == 0 and (code == 4294967295 or code == 4294967292 or code == 4294967294) and message != 0:
            return 2
        return NONE
    if get(w, STATUS) != 0 or canonical == 0 or length(s) != 96 + canonical + wire + image:
        return NONE
    if kind != 0 or code != 0 or message != 0:
        return NONE
    if action == 1:
        if profile < 1 or profile > 5 or wire != 0 or image != 0 or exports != 0 or names != 0:
            return NONE
        return 1
    if action == 0 and profile >= 1 and profile <= 9 and wire != 0 and image >= 64 and names >= 2 and names <= 16898:
        return 0
    return NONE

def public_code(code:u64) -> bool:
    return (code >= 4294967285 and code <= 4294967295 and code != 4294967293) or code == 4294967284 or code == 4294967283 or code == 4294967282 or code == 4294967280 or code == 4294967279 or code == 4294967278

def first_public(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    action = public_frame(s, w)
    if action == NONE:
        return 4294967293
    if action == 2:
        copy_input(s, o, 0, 0, length(s))
        put(w, OUTPUT_SIZE, length(s))
        put(w, EXIT, 2)
        return 4
    n = read_word(s, 32)
    put(w, ORIGINAL_SIZE, n)
    if widen(hash_piece(s, o, w, 96, n, 0)) != 32:
        return 4294967293
    copy_mut(o, w, 0, ORIGINAL_HASH, 32)
    if action == 0:
        put(w, ORIGIN, 0)
        put(w, NOMINAL_PROFILE, 0)
        put(w, SOURCE_SIZE, n)
        copy_mut(w, o, ORIGINAL_HASH, 0, 32)
        copy_mut(o, w, 0, SOURCE_HASH, 32)
        return completed(s, o, w)
    put(w, ORIGIN, read_word(s, 24))
    copy_input(s, w, 96, ORIGINAL, n)
    copy_input(s, o, 96, 0, n)
    put(w, OUTPUT_SIZE, n)
    put(w, PHASE, 2)
    return 2

def admitted(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    status = get(w, STATUS)
    if status == 2 or status == 3:
        if length(s) > 65536:
            return 4294967293
        copy_input(s, w, 0, DIAG, length(s))
        put(w, FIRST_SIZE, length(s))
        put(w, FIRST_STATUS, status)
        copy_mut(w, o, ORIGINAL, 0, get(w, ORIGINAL_SIZE))
        put(w, OUTPUT_SIZE, get(w, ORIGINAL_SIZE))
        put(w, PHASE, 4)
        return 3
    if status != 0 or length(s) < 64 or read_word(s, 0) != NOMINAL:
        return 4294967293
    if read_word(s, 8) != 0 or read_word(s, 16) != 0 or read_word(s, 48) != 0 or read_word(s, 56) != 0:
        return 4294967293
    profile = read_word(s, 24)
    original = read_word(s, 32)
    core = read_word(s, 40)
    if profile > 4 or original == 0 or original > WIRE or core == 0 or core > WIRE or length(s) != 64 + original + core:
        return 4294967293
    if get(w, ORIGIN) != 5:
        if profile != get(w, ORIGIN) or original != get(w, ORIGINAL_SIZE):
            return 4294967293
        if equal_input(s, w, 64, ORIGINAL, original) == False:
            return 4294967293
    elif profile == 0:
        if original != core or equal_slices(s, 64, 64 + original, core) == False:
            return 4294967293
    put(w, NOMINAL_PROFILE, profile)
    put(w, SOURCE_SIZE, original)
    put(w, CORE_SIZE, core)
    if widen(hash_piece(s, o, w, 64, original, 0)) != 32:
        return 4294967293
    copy_mut(o, w, 0, SOURCE_HASH, 32)
    copy_input(s, w, 64 + original, CORE, core)
    copy_input(s, o, 64 + original, 0, core)
    put(w, OUTPUT_SIZE, core)
    put(w, PHASE, 3)
    return 1

def final_public(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if public_frame(s, w) != 0:
        return 4294967293
    n = read_word(s, 32)
    if n != get(w, CORE_SIZE) or equal_input(s, w, 96, CORE, n) == False:
        return 4294967293
    profile = get(w, NOMINAL_PROFILE)
    expected = 7
    if profile == 1:
        expected = 6
    if profile == 4:
        expected = 8
    if profile != 0 and read_word(s, 24) != expected:
        return 4294967293
    return completed(s, o, w)

def completed(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    n = length(s)
    if n > OUT - 224:
        return 4294967294
    copy_input(s, o, 0, 0, n)
    put(o, n, TRAILER)
    put(o, n + 8, 1)
    put(o, n + 16, get(w, ORIGIN))
    put(o, n + 24, get(w, NOMINAL_PROFILE))
    put(o, n + 32, get(w, RAW_SIZE))
    put(o, n + 40, get(w, ORIGINAL_SIZE))
    put(o, n + 48, get(w, SOURCE_SIZE))
    put(o, n + 56, 0)
    copy_mut(w, o, RAW_HASH, n + 64, 32)
    copy_mut(w, o, ORIGINAL_HASH, n + 96, 32)
    copy_mut(w, o, SOURCE_HASH, n + 128, 32)
    copy_mut(w, o, BINDING, n + 160, 64)
    put(w, OUTPUT_SIZE, n + 224)
    put(w, EXIT, 0)
    return 4

def diagnostic(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) == 0 or length(s) > 65536 or (get(w, STATUS) != 2 and get(w, STATUS) != 3):
        return 4294967293
    put(w, 48, 8)
    put(w, 56, 4)
    decoded_size = widen(decode_json(s, o, w))
    if decoded_size < 512 or decoded_size > 66048 or get(o, 8) != 8:
        return 4294967293
    if node(o, 0, 0) != 6 or node(o, 0, 32) != 3:
        return 4294967293
    rows = field(o, 0, 1)
    ok = field(o, 0, 2)
    status = field(o, 0, 3)
    if rows == NONE or ok == NONE or status == NONE or node(o, ok, 0) != 1 or string_is(o, status, 4) == False:
        return 4294967293
    if node(o, rows, 0) != 5 or node(o, rows, 32) != 1:
        return 4294967293
    row = node(o, rows, 24)
    if node(o, row, 0) != 6 or node(o, row, 32) != 3:
        return 4294967293
    code = field(o, row, 5)
    phase = field(o, row, 6)
    message = field(o, row, 7)
    if code == NONE or phase == NONE or message == NONE or node(o, message, 0) != 4:
        return 4294967293
    start = node(o, message, 24)
    n = node(o, message, 32)
    if n == 0 or n > 16384:
        return 4294967293
    count = 0
    i = 0
    while i < n:
        point = byte(o, start + i)
        if point < 128 or point >= 192:
            count = count + 1
        i = i + 1
    if count > 4096:
        return 4294967293
    if string_is(o, code, 8) and string_is(o, phase, 9):
        if get(w, STATUS) != 2 or semantic_code(o, start, n) == False:
            return 4294967293
        copy_mut(o, w, start, DIAG + 65536, n)
        return emit_refusal(o, w, 6, 2, n)
    if get(w, ORIGIN) != 5 or string_is(o, phase, 10) == False:
        return 4294967293
    expected = 2
    if string_is(o, code, 11) == False:
        if string_is(o, code, 12) == False:
            return 4294967293
        expected = 3
    if get(w, STATUS) != expected or get(w, FIRST_STATUS) != expected or get(w, FIRST_SIZE) != length(s):
        return 4294967293
    if equal_input(s, w, 0, DIAG, length(s)) == False:
        return 4294967293
    copy_mut(o, w, start, DIAG + 65536, n)
    return emit_refusal(o, w, 7, expected, n)

def emit_refusal(o:mutbuf, w:mutbuf, kind:u64, code:u64, n:u64) -> u32:
    i = 0
    while i < 96:
        store(o, i, 0)
        i = i + 1
    put(o, 0, FRAME)
    put(o, 8, 1)
    put(o, 16, 2)
    put(o, 24, get(w, ORIGIN))
    put(o, 72, kind)
    put(o, 80, code)
    put(o, 88, n)
    copy_mut(w, o, DIAG + 65536, 96, n)
    put(w, OUTPUT_SIZE, 96 + n)
    put(w, EXIT, 2)
    return 4

def semantic_code(o:mutbuf, at:u64, n:u64) -> bool:
    if n < 9 or label(o, at, 6) != 13:
        return False
    i = 6
    while i < n and i < 64:
        ch = byte(o, at + i)
        if ch == 58:
            return i > 6 and i + 1 < n and byte(o, at + i + 1) == 32
        if (ch < 65 or ch > 90) and (ch < 48 or ch > 57) and ch != 95:
            return False
        i = i + 1
    return False

def node(o:mutbuf, index:u64, slot:u64) -> u64:
    return get(o, 64 + index * 56 + slot)

def field(o:mutbuf, parent:u64, key:u64) -> u64:
    child = node(o, parent, 24)
    while child != NONE:
        if label(o, node(o, child, 40), node(o, child, 48)) == key:
            return child
        child = node(o, child, 16)
    return NONE

def string_is(o:mutbuf, index:u64, key:u64) -> bool:
    return node(o, index, 0) == 4 and label(o, node(o, index, 24), node(o, index, 32)) == key

def read_word(s:readbuf, at:u64) -> u64:
    return word_load(s, at)

def copy_input(s:readbuf, o:mutbuf, source:u64, target:u64, n:u64) -> u64:
    i = 0
    while i < n and n - i >= 8:
        word_store(o, target + i, word_load(s, source + i))
        i = i + 8
    while i < n:
        store(o, target + i, byte(s, source + i))
        i = i + 1
    return 0

def copy_mut(s:mutbuf, o:mutbuf, source:u64, target:u64, n:u64) -> u64:
    i = 0
    while i < n and n - i >= 8:
        word_store(o, target + i, word_load(s, source + i))
        i = i + 8
    while i < n:
        store(o, target + i, byte(s, source + i))
        i = i + 1
    return 0

def equal_input(s:readbuf, w:mutbuf, left:u64, right:u64, n:u64) -> bool:
    i = 0
    while i < n:
        if byte(s, left + i) != byte(w, right + i):
            return False
        i = i + 1
    return True

def equal_slices(s:readbuf, left:u64, right:u64, n:u64) -> bool:
    i = 0
    while i < n:
        if byte(s, left + i) != byte(s, right + i):
            return False
        i = i + 1
    return True
'''

LABELS = ('diagnostics', 'ok', 'status', 'error', 'code', 'phase', 'message',
          'E_DRIVER', 'driver', 'assembly_syntax', 'E_HIA_ASSEMBLY',
          'E_HIA_ASSEMBLY_LIMIT', 'E_HIA_')


def source_program():
    labels = '\ndef label(o:mutbuf, at:u64, n:u64) -> u64:\n'
    for index, value in enumerate(LABELS, 1):
        conditions = [f'n == {len(value)}']
        conditions += [f'byte(o, at + {i}) == {byte}' for i, byte in enumerate(value.encode())]
        labels += '    if ' + ' and '.join(conditions) + f':\n        return {index}\n'
    labels += '    return 0\n'
    # Exact SHA-256 rounds and padding, over a bounded read-only input slice.
    # Only the checked start/count/output offset are new; no hash primitives
    # or host callbacks enter the generated image.
    hashed = hash_source(word_memory=True, inline_helpers=True)
    hashed = hashed[:hashed.index('\ndef rotate(')]
    hashed = hashed.replace('def sha256(s: readbuf, o: mutbuf, w: mutbuf)',
        'def hash_piece(s: readbuf, o: mutbuf, w: mutbuf, start: u64, count: u64, output: u64)')
    hashed = hashed.replace('length(s) > 8388608 or length(o) < 32 or length(w) < 1088',
        'count > 8388608 or start > length(s) or count > length(s) - start or output > length(o) or length(o) - output < 32 or length(w) < 1088')
    hashed = hashed.replace('length(s)', 'count')
    hashed = hashed.replace('start > count or count > count - start', 'start > length(s) or count > length(s) - start')
    hashed = hashed.replace('padded_byte(s, block + i * 4 + j, padded)',
        'padded_byte(s, start, count, block + i * 4 + j, padded)')
    hashed = hashed.replace('store(o, i * 4 + j,', 'store(o, output + i * 4 + j,')
    # The inline SHA source and the retained helper have different annotation
    # formatting, so replace the helper as one explicit complete definition.
    hashed = hashed[:hashed.index('\ndef padded_byte(')] + '''
def padded_byte(s:readbuf, start:u64, count:u64, index:u64, total:u64) -> u64:
    if index < count:
        return byte(s, start + index)
    if index == count:
        return 128
    if index < total - 8:
        return 0
    return ((count << 3) >> ((total - 1 - index) * 8)) & 255
'''
    if 'def hash_piece(' not in hashed:
        raise ValueError('SHA authoring entry changed')
    decoded = json_source()
    nodes = ast.parse(POLICY + labels + hashed + decoded).body
    # All accesses in this program are guarded by the original buffer views;
    # checked word primitives preserve the existing get/put byte semantics.
    for index, node in enumerate(nodes):
        if node.name == 'get':
            nodes[index] = ast.parse('def get(w:mutbuf, index:u64) -> u64:\n    return word_load(w, index)\n').body[0]
        elif node.name == 'put':
            nodes[index] = ast.parse('def put(w:mutbuf, index:u64, value:u64) -> u64:\n    word_store(w, index, value)\n    return 0\n').body[0]
    source = '\n'.join(ast.unparse(node) for node in nodes) + '\n'
    for name, value in CONSTANTS.items():
        source = re.sub(r'\b' + name + r'\b', str(value), source)
    return source


def document():
    nodes = ast.parse(source_program()).body
    names = {node.name: 'f' + str(index) for index, node in enumerate(nodes)}
    if len(names) != len(nodes):
        raise ValueError('duplicate owner helper')
    signatures = {node.name: ([arg.annotation.id for arg in node.args.args], node.returns.id) for node in nodes}
    total = total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = RequestBuilder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({'name': names[node.name], 'params': [builder.param(v) for v in builder.params],
            'returns': [builder.returns], 'effects': ['read', 'write', 'trap'], 'entry': 'b0', 'blocks': builder.blocks})
    return compact_authoring_cfg({'schema': 'hepta.hia.program.v9', 'module': 'core_public_selfhost_owner', 'functions': functions})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    doc = document()
    raw = render_assembly(doc).encode('ascii')
    counts = {'functions': len(doc['functions']), 'blocks': sum(len(f['blocks']) for f in doc['functions']),
        'operations': sum(len(b['ops']) for f in doc['functions'] for b in f['blocks']),
        'max_function_blocks': max(len(f['blocks']) for f in doc['functions'])}
    if len(raw) > 1 << 20 or counts['functions'] > 128 or counts['blocks'] > 1536 or counts['operations'] > 8192 or counts['max_function_blocks'] > 256:
        raise ValueError('owner exceeds the unchanged compiler limits: ' + repr(counts))
    path = ROOT / SOURCE
    if args.check:
        if path.read_bytes() != raw:
            raise ValueError('retained public owner differs from its complete author')
    else:
        path.write_bytes(raw)
    print(json.dumps({'source': SOURCE, 'bytes': len(raw), 'sha256': sha256(raw).hexdigest(), 'counts': counts,
        'whole_cold_qualified': False, 'default_native_owner_installed': False}, sort_keys=True))


if __name__ == '__main__':
    main()
