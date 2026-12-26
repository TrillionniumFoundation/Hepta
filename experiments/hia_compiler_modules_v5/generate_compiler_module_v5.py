"""Explicit v5 object experiment for the unchanged classic compiler bodies.

The new profile has position-indexed external formal origins, at most one
readbuf and two independent mutbufs, u64/u32 scalar results and strict tail
self calls. It keeps all original capacities. No v4 entry or default selector
is widened. Authoring this HIA source is not a selfhosting qualification.
"""
from __future__ import annotations

import ast
from hashlib import sha256
import json
import sys

from workspace_v5 import HERE, REPO
sys.path.insert(0, str(REPO / 'experiments/hia_compiler_modules_v4'))
from generate_compiler_module_v4 import counts, prior, scalar, base
import generate_compiler_module_v4 as v4
from hepta.hia_agent_assembly import render_assembly
from hepta.hia_program import verify_program
from tools.hia_authoring_cfg import thread_authoring_branches
from tools.hia_selfhost_limits import MODULE_MAX_INSTRUCTIONS, MODULE_MAX_RELOCATIONS

PROFILE = 'hia.classic-compiler-slots.v5-linux-x86_64'
MAGIC = int.from_bytes(b'HIACMPC5', 'little')
ELF_FLAGS = int.from_bytes(b'HCC5', 'little')
MBASE, IMPORTS, EXPORTS = v4.MBASE, v4.IMPORTS, v4.EXPORTS
NAMESPACE_PREFIX = b'.hia_compiler_slots_v5.'
PUBLIC_PREFIX = b'.hia_compiler_v5_r6m7m7_r3_e0e_p'
SECTION_NAMES = scalar.SECTION_NAMES

SIGNATURE = r'''
def borrowed_signature(w:mutbuf, fb:u64, count:u64, result:u64) -> u64:
    if count > 16 or (result != 1 and result != 3):
        return 0
    reads = 0
    muts = 0
    i = 0
    t = 0
    while i < count:
        t = get(w, fb + 48 + i * 8)
        if t == 6:
            reads = reads + 1
        else:
            if t == 7:
                muts = muts + 1
            else:
                if module_scalar_type(t) != 1:
                    return 0
        i = i + 1
    if reads > 1 or muts > 2:
        return 0
    return 1

def signature_resources(w:mutbuf, fb:u64) -> u64:
    i = 0
    extent = 0
    t = 0
    while i < get(w, fb + 24):
        t = get(w, fb + 48 + i * 8)
        if t == 6 or t == 7:
            extent = extent + 1
        i = i + 1
    return extent

def module_scalar_type(t:u64) -> u64:
    if t >= 1 and t <= 5:
        return 1
    return 0

def module_type(t:u64) -> u64:
    if module_scalar_type(t) == 1 or t == 6 or t == 7:
        return 1
    return 0

def resource_origin(w:mutbuf, value:u64, t:u64) -> u64:
    if t != 6 and t != 7:
        return 0
    fb = FBASE + get(w, 72) * FSTRIDE
    i = 0
    while i < get(w, fb + 24):
        if get(w, fb + 48 + i * 8) == t and get(w, MBASE + 96 + i * 8) == value:
            return i + 1
        i = i + 1
    return 0

def resource_argument(w:mutbuf, value:u64, t:u64) -> u64:
    if t == 6 or t == 7:
        if resource_origin(w, value, t) == 0:
            return 0
    return 1

def resource_block(w:mutbuf, fb:u64, bb:u64, n:u64) -> u64:
    # Scalar block parameters may disappear or move during the original CFG
    # authoring. Resource relative order is fixed, but an origin is always the
    # original function formal position, never the current block position.
    fill_range(w, MBASE + 96, 128, 255)
    formal = 0
    i = 0
    t = 0
    while i < n:
        t = get(w, bb + 40 + i * 16)
        if t == 6 or t == 7:
            while formal < get(w, fb + 24) and get(w, fb + 48 + formal * 8) != 6 and get(w, fb + 48 + formal * 8) != 7:
                formal = formal + 1
            if formal >= get(w, fb + 24) or t != get(w, fb + 48 + formal * 8):
                return fail(w, 29)
            put(w, MBASE + 96 + formal * 8, get(w, bb + 32 + i * 16))
            formal = formal + 1
        else:
            if module_scalar_type(t) != 1:
                return fail(w, 29)
        i = i + 1
    while formal < get(w, fb + 24) and get(w, fb + 48 + formal * 8) != 6 and get(w, fb + 48 + formal * 8) != 7:
        formal = formal + 1
    if formal != get(w, fb + 24):
        return fail(w, 29)
    return 1

def resource_edge(w:mutbuf, fb:u64, n:u64) -> u64:
    formal = 0
    i = 0
    value = 0
    t = 0
    while i < n:
        value = get(w, ARGS + i * 8)
        t = variable(w, value)
        if t == 6 or t == 7:
            while formal < get(w, fb + 24) and get(w, fb + 48 + formal * 8) != 6 and get(w, fb + 48 + formal * 8) != 7:
                formal = formal + 1
            if formal >= get(w, fb + 24) or t != get(w, fb + 48 + formal * 8) or resource_origin(w, value, t) != formal + 1:
                return fail(w, 29)
            formal = formal + 1
        else:
            if module_scalar_type(t) != 1:
                return fail(w, 29)
        i = i + 1
    while formal < get(w, fb + 24) and get(w, fb + 48 + formal * 8) != 6 and get(w, fb + 48 + formal * 8) != 7:
        formal = formal + 1
    if formal != get(w, fb + 24):
        return fail(w, 29)
    return 1
'''

ARGUMENTS = r'''
def module_arguments(s:readbuf, w:mutbuf) -> u64:
    expect(s, w, 40)
    n = 0
    v = 0
    t = 0
    origin = 0
    j = 0
    previous = 0
    while get(w, 8) != 41 and get(w, 40) == 0:
        if n >= 16:
            return fail(w, 7)
        v = expect(s, w, 256)
        t = variable(w, v)
        if t == 6 or t == 7:
            origin = resource_origin(w, v, t)
            if origin == 0:
                return fail(w, 29)
            j = 0
            while j < n:
                previous = get(w, ARGS + j * 8)
                if resource_origin(w, previous, variable(w, previous)) == origin:
                    return fail(w, 16)
                j = j + 1
        put(w, ARGS + n * 8, v)
        n = n + 1
        if get(w, 8) != 41:
            expect(s, w, 44)
            if get(w, 8) == 41:
                fail(w, 10)
    expect(s, w, 41)
    return n
'''

WRITE = r'''
def borrowed_store_instruction(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    expect(s, w, 95)
    expect(s, w, 61)
    op = get(w, 8)
    if op != @buffer.store@ and op != @buffer.fill_range@:
        return fail(w, 36)
    next_token(s, w)
    adjacent(w)
    n = module_arguments(s, w)
    account_nodes(w, 6 + n)
    a = get(w, ARGS)
    b = get(w, ARGS + 8)
    value = get(w, ARGS + 16)
    if variable(w, a) != 7 or resource_argument(w, a, 7) != 1 or variable(w, b) != 2:
        return fail(w, 29)
    require_effects(w, 12)
    if get(w, 40) != 0:
        return 0
    if op == @buffer.fill_range@:
        if n != 4 or variable(w, value) != 2 or variable(w, get(w, ARGS + 24)) != 4:
            return fail(w, 61)
        module_fill_range(o, w, a, b, value, get(w, ARGS + 24))
    else:
        if n != 3 or variable(w, value) != 4:
            return fail(w, 30)
        load_var(o, w, 1, b, 0)
        load_var(o, w, 2, a, 1)
        emit_bytes(o, w, 3112727934482760, 7)
        load_var(o, w, 0, a, 0)
        emit_bytes(o, w, 13107528, 3)
        load_var(o, w, 2, value, 0)
        emit_bytes(o, w, 4232, 2)
    expect(s, w, 10)
    return 0

def module_fill_range(o:mutbuf, w:mutbuf, a:u64, offset:u64, count:u64, value:u64) -> u64:
    # Both extent checks precede any pointer derivation or write, including
    # count == 0. The classic helper compares count <= extent - offset.
    bulk_range_guard(o, w, a, offset, count)
    emit_bytes(o, w, 567200548168, 5)
    done = get(w, 56)
    emit4(o, w, 0)
    load_var(o, w, 7, a, 0)
    load_var(o, w, 0, offset, 0)
    emit_bytes(o, w, 13041992, 3)
    load_var(o, w, 0, value, 0)
    emit_bytes(o, w, 11203580, 3)
    if get(w, 48) == 2:
        write4(o, done, get(w, 56) - done - 4)
    return 0
'''


def pseudo_source():
    replace, define = prior._replace_once, prior._replace_definition
    own = v4.pseudo_source()
    own = replace(own, 'module_uint(s, 8) != 4', 'module_uint(s, 8) != 5')
    for name in ('signature_resources', 'module_scalar_type', 'module_type', 'resource_argument'):
        own = define(own, name, '')
    own = define(own, 'borrowed_signature', SIGNATURE)
    own = define(own, 'module_arguments', ARGUMENTS)
    own = define(own, 'borrowed_store_instruction', WRITE)
    own = replace(own, 'if count > 16 or result != 1:',
                  'if count > 16 or (result != 1 and result != 3):')
    own = replace(own, '''    put(w, MBASE + 96, 18446744073709551615)
    put(w, MBASE + 104, 18446744073709551615)
    i = 0
    t = 0
    while i < n:
        t = get(w, bb + 40 + i * 16)
        if i < resources:
            if t != get(w, fb + 48 + i * 8):
                return fail(w, 29)
            if t == 6:
                put(w, MBASE + 96, get(w, bb + 32 + i * 16))
            else:
                put(w, MBASE + 104, get(w, bb + 32 + i * 16))
        else:
            if module_scalar_type(t) != 1:
                return fail(w, 29)
        i = i + 1''', '''    if resource_block(w, fb, bb, n) != 1:
        return 0''')
    own = replace(own, '''    while i < n:
        value = get(w, ARGS + i * 8)
        t = variable(w, value)
        if i < resources:
            if t != get(w, fb + 48 + i * 8) or resource_argument(w, value, t) != 1:
                return fail(w, 29)
        else:
            if module_scalar_type(t) != 1:
                return fail(w, 29)
        i = i + 1''', '''    if resource_edge(w, fb, n) != 1:
        return 0''')
    own = replace(own, '''    put(w, RAX_VALUE, 0)
    expect(s, w, @block@)''', '''    put(w, RAX_VALUE, 0)
    put(w, 256, 0)
    expect(s, w, @block@)''')
    own = replace(own, '''        if variable(w, v) != 1:
            return fail(w, 24)''', '''        if variable(w, v) != get(w, fb + 32):
            return fail(w, 24)
        if get(w, 256) != 0 and get(w, 256) != v + 1:
            return fail(w, 59)''')
    own = replace(own, '''        load_var(o, w, 0, v, 0)
        mem(o, w, 139, 6, 5, 18446744073709551608)
        mem(o, w, 137, 0, 6, 0)
        emit(o, w, 201)
        emit(o, w, 195)''', '''        if get(w, 256) == 0:
            load_var(o, w, 0, v, 0)
            normalize(o, w, get(w, fb + 32))
            mem(o, w, 139, 6, 5, 18446744073709551608)
            mem(o, w, 137, 0, 6, 0)
            emit(o, w, 201)
            emit(o, w, 195)''')
    own = replace(own, 'and op != @select@:', 'and op != @select@ and op != @buffer.len@:')
    own = replace(own, 'if x >= get(w, 1024) or x == get(w, 72):', 'if x >= get(w, 1024):')
    own = replace(own, '''                if get(w, 48) == 0:
                    store(w, CBASE + get(w, 72) * 128 + x, 1)''', '''                if x == get(w, 72):
                    put(w, 256, v + 1)
                else:
                    if get(w, 48) == 0:
                        store(w, CBASE + get(w, 72) * 128 + x, 1)''')
    own = replace(own, '''                    copy_argument(o, w, av, i, at)
                    i = i + 1''', '''                    if x == get(w, 72) and (at == 6 or at == 7):
                        if resource_origin(w, av, at) != i + 1:
                            return fail(w, 29)
                    copy_argument(o, w, av, i, at)
                    i = i + 1''')
    own = replace(own, '''                mem(o, w, 141, 7, 5, 0 - frame(w))
                mem(o, w, 141, 6, 5, 0 - frame(w) + 512)
                emit(o, w, 232)
                relocation(o, w, 1, x)
                mem(o, w, 139, 0, 5, 0 - frame(w) + 512)
                normalize(o, w, t)''', '''                if x == get(w, 72):
                    # All scalar and two-word resource arguments have been
                    # staged before any original entry slot is overwritten.
                    # Keep the same stack frame and original result pointer.
                    i = 0
                    while i < n:
                        mem(o, w, 139, 0, 5, 0 - frame(w) + i * 16)
                        store_var(o, w, i, 0)
                        at = get(w, fb + 48 + i * 8)
                        if at == 6 or at == 7:
                            mem(o, w, 139, 0, 5, 0 - frame(w) + i * 16 + 8)
                            store_var(o, w, i, 1)
                        i = i + 1
                    emit(o, w, 233)
                    relocation(o, w, 2, get(w, fb + 8))
                else:
                    mem(o, w, 141, 7, 5, 0 - frame(w))
                    mem(o, w, 141, 6, 5, 0 - frame(w) + 512)
                    emit(o, w, 232)
                    relocation(o, w, 1, x)
                    mem(o, w, 139, 0, 5, 0 - frame(w) + 512)
                    normalize(o, w, t)''')
    own = replace(own, '''    store_var(o, w, v, 0)
    expect(s, w, 10)
    return 0

def module_operation''', '''    if get(w, 256) == 0:
        store_var(o, w, v, 0)
    expect(s, w, 10)
    if get(w, 256) != 0 and get(w, 8) != @ret@:
        return fail(w, 59)
    return 0

def module_operation''')
    own = replace(own, '''if (at != 1 or t != 2) and (at != 4 or t != 1) and (at != 1 or t != 4):''',
                  '''if (at != 1 or t != 2) and (at != 4 or t != 1) and (at != 1 or t != 4) and (at != 2 or t != 1) and (at != 1 or t != 3):''')
    own = replace(own, '''    a = get(w, ARGS)
    b = get(w, ARGS + 8)
    at = variable(w, a)
    bt = variable(w, b)
    if op == @select@:''', '''    a = get(w, ARGS)
    at = variable(w, a)
    if op == @buffer.len@:
        if n != 1 or (at != 6 and at != 7) or t != 2 or resource_argument(w, a, at) != 1:
            return fail(w, 29)
        require_effects(w, 2)
        if get(w, 40) != 0:
            return 0
        load_var(o, w, 0, a, 1)
        return 0
    b = get(w, ARGS + 8)
    bt = variable(w, b)
    if op == @select@:''')
    own = replace(own, '''        if at != 1 or bt != 1 or t != 5:
            return fail(w, 33)''', '''        if at != bt or t != 5:
            return fail(w, 33)
        if at != 1 and (at != 5 or (op != @compare.eq@ and op != @compare.ne@)):
            return fail(w, 33)''')
    own = replace(own, '''        if get(w, fb + 24) != 2 or get(w, fb + 48) != 6 or get(w, fb + 56) != 7:
            return fail(w, 68)''', '''        if get(w, fb + 24) != 3 or get(w, fb + 32) != 3 or get(w, fb + 48) != 6 or get(w, fb + 56) != 7 or get(w, fb + 64) != 7:
            return fail(w, 68)''')
    return own


def source_program():
    original = base.source_program(byte_word_io=True, module_profile=True)
    definitions = {node.name: node for node in ast.parse(original).body}
    retained = prior.REUSED + ('select_scalar', 'bulk_range_guard')
    if len(retained) != len(set(retained)):
        raise ValueError('retained helper set is not unique')
    fragments = [ast.get_source_segment(original, definitions[name]) + '\n' for name in retained]
    own = pseudo_source().replace('NAMESPACE_PREFIX_SIZE', str(len(NAMESPACE_PREFIX)))
    own = own.replace('PUBLIC_PREFIX_SIZE', str(len(PUBLIC_PREFIX)))
    own = own.replace('PUBLIC_PREFIX_EMIT', scalar._emissions(PUBLIC_PREFIX))
    own = own.replace('NAMESPACE_PREFIX_EMIT', scalar._emissions(NAMESPACE_PREFIX))
    own = own.replace('SECTION_NAMES_EMIT', scalar._emissions(SECTION_NAMES))
    for key in ('MBASE', 'IMPORTS', 'EXPORTS', 'MAGIC', 'ELF_FLAGS'):
        own = own.replace(key, str(globals()[key]))
    for key in ('FBASE', 'FSTRIDE', 'BBASE', 'BSTRIDE', 'VBASE', 'ARGS', 'FIXBASE',
                'CBASE', 'CSTATE', 'MAX_INSTRUCTIONS', 'MAX_CORE_NODES',
                'MAX_RELOCATIONS', 'QBASE', 'RAX_VALUE'):
        value = {'MAX_INSTRUCTIONS': MODULE_MAX_INSTRUCTIONS,
                 'MAX_RELOCATIONS': MODULE_MAX_RELOCATIONS}.get(key, getattr(base, key))
        own = own.replace(key, str(value))
    for key, value in base.W.items():
        own = own.replace('@' + key + '@', str(value))
    text = own + '\n' + '\n'.join(fragments)
    nodes = ast.parse(text).body
    names = [node.name for node in nodes]
    if len(names) != len(set(names)) or names[0] != 'compile':
        raise ValueError('duplicate or incorrect compiler module entry')
    return text


def document():
    nodes = ast.parse(source_program()).body
    names = base._source_function_names(nodes)
    signatures = {n.name: ([a.annotation.id for a in n.args.args], n.returns.id) for n in nodes}
    total = base.total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = base.Builder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({'name': names[node.name], 'params': [builder.param(x) for x in builder.params],
                          'returns': [builder.returns], 'effects': ['read', 'write', 'trap'],
                          'entry': 'b0', 'blocks': builder.blocks})
    before = base.compact_authoring_cfg({'schema': 'hepta.hia.program.v8',
                                        'module': 'compiler_module_object_v5', 'functions': functions})
    after = thread_authoring_branches(before)
    limits = {'functions': 128, 'blocks': 1536, 'ops': 8192, 'max_function_blocks': 256,
              'max_block_params': 16, 'max_function_ssa': 2048}
    actual = counts(after)
    if any(actual[key] > value for key, value in limits.items()):
        raise ValueError(f'unchanged capacities exceeded: {actual}')
    return after, before, names


def main():
    after, before, names = document()
    checked = verify_program(after).as_dict()
    source = render_assembly(checked).encode()
    (HERE / 'compiler_module_v5.hepta').write_bytes(source)
    (HERE / 'compiler_module_v5.core.json').write_text(json.dumps(checked, indent=2) + '\n')
    (HERE / 'compiler_module_v5.authoring.py').write_text(source_program())
    report = {'profile': PROFILE, 'before': counts(before), 'after': counts(after),
              'source_bytes': len(source), 'source_sha256': sha256(source).hexdigest(),
              'module_metadata': {'start': MBASE, 'formal_origin_slots_start': MBASE + 96,
                                  'formal_origin_slots_end_exclusive': MBASE + 224,
                                  'imports': IMPORTS, 'exports': EXPORTS,
                                  'end_exclusive': EXPORTS + 128 * 32},
              'functions': names, 'full_compiler_selfhosting_qualified': False}
    (HERE / 'source_report.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({key: value for key, value in report.items() if key != 'functions'}, indent=2))


if __name__ == '__main__':
    main()
