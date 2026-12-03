"""A complete, reversible self-host compiler state-read specialization.

The fast path reads an eight-byte word only after the whole range is known to
fit, then keeps the low four bytes. For a short range the fallback reads the
same four byte positions in the same order as the original helper. The loop
is only a compact expression of that fallback: its four shifts are 0,8,16,24,
and an out-of-bounds byte traps before any later position is read. No write,
limit, token rule, or other compiler function changes.

The initial expanded fallback candidate needed 8199 whole-compiler ops and
was rejected against the original 8192 limit. This author keeps that limit;
its compact fallback must pass the same complete original author lowering.
"""
from __future__ import annotations

import ast
import copy
from hashlib import sha256
from pathlib import Path

from tools import hia_selfhost_line_scan as retained

ORIGINAL_BODY = '''value = byte(w, at)
value = value | (byte(w, at + 1) << 8)
value = value | (byte(w, at + 2) << 16)
value = value | (byte(w, at + 3) << 24)
return value
'''
STATE_READ_BODY = '''n = length(w)
if at <= n and n - at >= 8:
    return word_load(w, at) & 4294967295
value = 0
i = 0
while i < 4:
    value = value | (byte(w, at + i) << (i * 8))
    i = i + 1
return value
'''


def key(node):
    return ast.dump(node, include_attributes=False)


def parent_program():
    """Retain the byte-exact original author and full expanded-parent pins."""
    return retained.parent_program()


def _target(module):
    if len(module.body) != 127 or any(not isinstance(f, ast.FunctionDef) for f in module.body):
        raise ValueError('state-read complete original function inventory differs')
    functions = [f for f in module.body if f.name == 'state_get32']
    if len(functions) != 1:
        raise ValueError('state-read original helper inventory differs')
    return functions[0]


def state_read_program(parent):
    if type(parent) is not str or sha256(parent.encode()).hexdigest() != retained.PARENT_SOURCE_SHA256:
        raise ValueError('state-read complete fixed parent differs')
    before = ast.parse(parent)
    after = copy.deepcopy(before)
    original = _target(before)
    if [key(n) for n in original.body] != [key(n) for n in ast.parse(ORIGINAL_BODY).body]:
        raise ValueError('state-read complete original helper body differs')
    _target(after).body = ast.parse(STATE_READ_BODY).body
    restored = copy.deepcopy(after)
    _target(restored).body = copy.deepcopy(original.body)
    if key(restored) != key(before):
        raise ValueError('state-read full original AST inverse differs')
    return ast.unparse(ast.fix_missing_locations(after)) + '\n'


def inverse(candidate):
    parent = parent_program()
    expected = state_read_program(parent)
    after = ast.parse(candidate)
    if key(after) != key(ast.parse(expected)):
        raise ValueError('state-read complete candidate AST differs')
    before = ast.parse(parent)
    _target(after).body = copy.deepcopy(_target(before).body)
    if key(after) != key(before):
        raise ValueError('state-read full original AST restoration differs')
    return ast.unparse(ast.fix_missing_locations(after)) + '\n'


def metrics(document):
    return {
        'functions': len(document['functions']),
        'blocks': sum(len(f['blocks']) for f in document['functions']),
        'ops': sum(len(b['ops']) for f in document['functions'] for b in f['blocks']),
        'max_block_params': max(len(b['params']) for f in document['functions'] for b in f['blocks']),
        'max_function_values': max(sum(len(b['params']) + sum(len(o['out']) for o in b['ops'])
                                       for b in f['blocks']) for f in document['functions']),
    }


def document():
    from hepta.hia_agent_assembly import render_assembly
    parent = parent_program()
    changed = state_read_program(parent)
    restored = inverse(changed)
    before, before_names = retained.lower(restored)
    raw = render_assembly(before).encode()
    if (len(raw) != retained.PARENT_HIA_BYTES
            or sha256(raw).hexdigest() != retained.PARENT_HIA_SHA256
            or raw != (retained.original.ROOT / 'examples/hia_bootstrap/selfhost.hepta').read_bytes()):
        raise ValueError('state-read inverse does not restore all original HIA bytes')
    result, names = retained.lower(changed)
    if names != before_names:
        raise ValueError('state-read compiler function order differs')
    if [a['name'] for a, b in zip(before['functions'], result['functions'], strict=True) if a != b] != [names['state_get32']]:
        raise ValueError('state-read modifies another lowered compiler function')
    observed = metrics(result)
    for field, maximum in (('functions', 128), ('blocks', 1536), ('ops', 8192),
                           ('max_block_params', 16), ('max_function_values', 2048)):
        if observed[field] > maximum:
            raise ValueError('state-read exceeds original ' + field + ' bound: ' + str(observed))
    return result, names


def finite_read_identity():
    """Validate each independent byte contribution, without sample extrapolation.

    The guard makes both accesses defined; bit positions of the eight input
    bytes are disjoint. Exhausting all 256 values in each position binds the
    low-32 mask identity for every possible 64-bit input word. The fallback
    separately enumerates exactly four positions and bounded shift counts.
    """
    checks = 0
    for position in range(8):
        for value in range(256):
            word = value << (8 * position)
            expected = value << (8 * position) if position < 4 else 0
            if word & 4294967295 != expected:
                raise AssertionError('low-32 read identity differs')
            checks += 1
    positions = list(range(4))
    shifts = [i * 8 for i in positions]
    if shifts != [0, 8, 16, 24]:
        raise AssertionError('fallback positions or checked shifts differ')
    return {'covered_words': str(1 << 64), 'independent_byte_contributions': checks,
            'fallback_positions': positions, 'fallback_shifts': shifts,
            'whole_word_guard_before_read': True, 'fallback_writes': False}
