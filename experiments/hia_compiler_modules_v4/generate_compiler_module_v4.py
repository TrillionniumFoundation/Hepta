"""Scratch-only HIA module producer for the actual validate_exports closure.

This source-authoring prototype retains typed imports, effects, SSA admission,
local callgraph checks, native relocations and the original 1 MiB workspace.
Its resource ABI is restricted to an external readbuf plus disjoint exclusive
mutbuf; it does not mint authority from descriptor words or a version marker.
"""
from __future__ import annotations

import ast
import hashlib
import json
import sys
from workspace import HERE, REPO
sys.path.insert(0, str(REPO))
from hepta.hia_agent_assembly import render_assembly
from hepta.hia_program import verify_program
from tools import generate_hia_selfhost as base
from tools import generate_hia_scalar_module_object as scalar
from tools import generate_hia_borrowed_cfg_module_object as prior
from tools.hia_authoring_cfg import thread_authoring_branches
from tools.hia_selfhost_limits import MODULE_MAX_INSTRUCTIONS, MODULE_MAX_RELOCATIONS, LEGACY_MODULE_LAYOUT

PROFILE = "hia.compiler-closure-slots.v4-linux-x86_64"
MAGIC = int.from_bytes(b"HIACMPC4", "little")
ELF_FLAGS = int.from_bytes(b"HCC4", "little")
# The current base producer uses the old module metadata range for literal
# flags/values and RAX tracking.  This profile uses the remaining free tail.
MBASE = 1040576
IMPORTS = MBASE + 256
EXPORTS = MBASE + 1280
NAMESPACE_PREFIX = b".hia_compiler_slots_v4."
PUBLIC_PREFIX = b".hia_compiler_v4_r6m7_r1_e0e_p"
SECTION_NAMES = scalar.SECTION_NAMES


# These two historical module profiles retain their own exact name helpers.
# Current compiler optimizations must not silently rewrite their pinned HIA.
# The fixed helper source is still compiled through the ordinary Builder,
# Core verifier and assembly renderer; no generated source is copied here.
LEGACY_NAME_HELPERS = r'''
def identifier(s:readbuf, w:mutbuf) -> u64:
    quoted = byte(w, 32)
    begin = state_get32(w, 24) + quoted
    size = state_get32(w, 0) - quoted - begin
    if size == 0 or size > 128:
        return fail(w, 67)
    i = 0
    h = 5381
    c = 0
    good = 0
    while i < size:
        c = byte(s, begin + i)
        good = 0
        if (c >= 65 and c <= 90) or (c >= 97 and c <= 122) or c == 95:
            good = 1
        if i != 0 and c >= 48 and c <= 57:
            good = 1
        if good == 0:
            return fail(w, 67)
        h = ((h * 33) ^ c) & 4294967295
        i = i + 1
    if size >= 6:
        if match(s, begin, 6, 6, 104871984914271, 0, 0, 0) == 1:
            return fail(w, 67)
    put(w, 456, begin)
    put(w, 464, size)
    put(w, 472, h)
    return 0

def read_value_name(s:readbuf, w:mutbuf, kind:u64) -> u64:
    quoted = 0
    if kind == 260:
        quoted = 1
    if byte(w, 32) != quoted:
        return fail(w, 48)
    identifier(s, w)
    if state_get32(w, 40) != 0:
        return 0
    slot = ((get(w, 472) * 2654435761) & 4294967295) >> 21
    probes = 0
    base = 0
    index = 0
    while probes < 2048:
        base = 955152 + slot * 24
        if byte(w, base + 8) == 0:
            index = get(w, 480)
            if index >= 2048:
                return fail(w, 37)
            put(w, base, get(w, 456))
            put(w, base + 8, byte(w, 464))
            put(w, base + 16, index)
            put(w, 480, index + 1)
            next_token(s, w)
            return index
        if same_identifier(s, w, base) == 1:
            index = get(w, base + 16)
            next_token(s, w)
            return index
        slot = (slot + 1) & 2047
        probes = probes + 1
    return fail(w, 37)
'''


def retained_helpers(original, names):
    definitions = {node.name: ast.get_source_segment(original, node)
                   for node in ast.parse(original).body}
    legacy = {node.name: ast.get_source_segment(LEGACY_NAME_HELPERS, node)
              for node in ast.parse(LEGACY_NAME_HELPERS).body}
    if set(legacy) != {'identifier', 'read_value_name'} or not set(legacy) <= set(names):
        raise ValueError('historical module name helper inventory changed')
    return [(legacy[name] if name in legacy else definitions[name]) + '\n'
            for name in names]


SIGNATURES = r'''
def borrowed_signature(w:mutbuf, fb:u64, count:u64, result:u64) -> u64:
    if count > 16 or result != 1:
        return 0
    i = 0
    if count > 0:
        if get(w, fb + 48) == 6:
            if count < 2 or get(w, fb + 56) != 7:
                return 0
            i = 2
        else:
            if get(w, fb + 48) == 7:
                i = 1
    while i < count:
        if get(w, fb + 48 + i * 8) != 1:
            return 0
        i = i + 1
    return 1

def signature_resources(w:mutbuf, fb:u64) -> u64:
    if get(w, fb + 24) == 0:
        return 0
    if get(w, fb + 48) == 6:
        return 2
    if get(w, fb + 48) == 7:
        return 1
    return 0

def module_scalar_type(t:u64) -> u64:
    if t == 1 or t == 2 or t == 4 or t == 5:
        return 1
    return 0

def module_type(t:u64) -> u64:
    if module_scalar_type(t) == 1 or t == 6 or t == 7:
        return 1
    return 0

def resource_argument(w:mutbuf, value:u64, t:u64) -> u64:
    if t == 6:
        if value != get(w, MBASE + 96):
            return 0
    if t == 7:
        if value != get(w, MBASE + 104):
            return 0
    return 1
'''

BLOCKS = r'''
def cfg_block(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    put(w, RAX_VALUE, 0)
    expect(s, w, @block@)
    separated(w)
    b = expect(s, w, 258)
    adjacent(w)
    if b != get(w, 96) or b >= 256 or get(w, 80) >= 1536:
        return fail(w, 11)
    put(w, 88, get(w, 80))
    put(w, 80, get(w, 80) + 1)
    bb = BBASE + get(w, 88) * BSTRIDE
    if get(w, 48) == 0:
        put(w, bb + 16, get(w, 72))
        put(w, bb + 288, 18446744073709551615)
        put(w, bb + 296, 18446744073709551615)
    else:
        put(w, bb, get(w, 56))
    n = parse_params(s, w, 0)
    account_nodes(w, 4 + n * 3)
    fb = FBASE + get(w, 72) * FSTRIDE
    resources = signature_resources(w, fb)
    if n < resources or n > 16:
        return fail(w, 7)
    if b == 0 and n != get(w, fb + 24):
        return fail(w, 9)
    if get(w, 48) == 0:
        put(w, bb + 8, n)
    else:
        if n != get(w, bb + 8):
            return fail(w, 19)
    put(w, MBASE + 96, 18446744073709551615)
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
        i = i + 1
    put(w, 96, b + 1)
    expect(s, w, 10)
    while get(w, 40) == 0 and instruction_ahead(s, w) != 0:
        module_instruction(s, o, w)
    if get(w, 8) == @ret@:
        next_token(s, w)
        adjacent(w)
        expect(s, w, 40)
        v = expect(s, w, 256)
        if variable(w, v) != 1:
            return fail(w, 24)
        expect(s, w, 41)
        account_nodes(w, 1)
        load_var(o, w, 0, v, 0)
        mem(o, w, 139, 6, 5, 18446744073709551608)
        mem(o, w, 137, 0, 6, 0)
        emit(o, w, 201)
        emit(o, w, 195)
    else:
        if get(w, 8) == @jump@:
            next_token(s, w)
            cfg_edge(s, o, w, 0)
        else:
            expect(s, w, @branch@)
            account_nodes(w, 1)
            separated(w)
            v = expect(s, w, 256)
            if variable(w, v) != 5:
                return fail(w, 14)
            load_var(o, w, 0, v, 0)
            emit_bytes(o, w, 12617032, 3)
            emit(o, w, 15)
            emit(o, w, 132)
            at = get(w, 56)
            emit4(o, w, 0)
            cfg_edge(s, o, w, 0)
            if get(w, 48) == 2:
                write4(o, at, get(w, 56) - at - 4)
            cfg_edge(s, o, w, 1)
    expect(s, w, 10)
    return 0

def cfg_edge(s:readbuf, o:mutbuf, w:mutbuf, arm:u64) -> u64:
    separated(w)
    b = expect(s, w, 258)
    adjacent(w)
    if b == 0 or b >= get(w, 488) or b >= 256:
        return fail(w, 18)
    fb = FBASE + get(w, 72) * FSTRIDE
    bid = get(w, fb + 8) + b
    if bid >= 1536:
        return fail(w, 18)
    bb = BBASE + bid * BSTRIDE
    n = module_arguments(s, w)
    account_nodes(w, 4 + n)
    resources = signature_resources(w, fb)
    if n < resources:
        return fail(w, 29)
    i = 0
    value = 0
    t = 0
    while i < n:
        value = get(w, ARGS + i * 8)
        t = variable(w, value)
        if i < resources:
            if t != get(w, fb + 48 + i * 8) or resource_argument(w, value, t) != 1:
                return fail(w, 29)
        else:
            if module_scalar_type(t) != 1:
                return fail(w, 29)
        i = i + 1
    if get(w, 48) == 0:
        put(w, BBASE + get(w, 88) * BSTRIDE + 288 + arm * 8, bid)
    if get(w, 432) == 0:
        if n != get(w, bb + 8) or get(w, bb + 16) != get(w, 72):
            return fail(w, 19)
        i = 0
        while i < n:
            value = get(w, ARGS + i * 8)
            t = variable(w, value)
            if t != get(w, bb + 40 + i * 16):
                return fail(w, 20)
            copy_argument(o, w, value, i, t)
            i = i + 1
        i = 0
        while i < n:
            value = get(w, bb + 32 + i * 16)
            t = get(w, bb + 40 + i * 16)
            mem(o, w, 139, 0, 5, 0 - frame(w) + i * 16)
            store_var(o, w, value, 0)
            if t == 6 or t == 7:
                mem(o, w, 139, 0, 5, 0 - frame(w) + i * 16 + 8)
                store_var(o, w, value, 1)
            i = i + 1
        emit(o, w, 233)
        relocation(o, w, 2, bid)
    return 0

def cfg_reachability(w:mutbuf) -> u64:
    fb = FBASE + get(w, 72) * FSTRIDE
    start = get(w, fb + 8)
    count = get(w, fb + 16)
    if count == 0 or count > 256 or start + count > 1536:
        return fail(w, 42)
    i = 0
    while i < count:
        put(w, BBASE + (start + i) * BSTRIDE + 24, 0)
        i = i + 1
    put(w, BBASE + start * BSTRIDE + 24, 1)
    put(w, QBASE, start)
    head = 0
    tail = 1
    bb = 0
    arm = 0
    target = 0
    while head < tail:
        bb = BBASE + get(w, QBASE + head * 8) * BSTRIDE
        head = head + 1
        arm = 0
        while arm < 2:
            target = get(w, bb + 288 + arm * 8)
            if target != 18446744073709551615:
                if target < start or target >= start + count:
                    return fail(w, 42)
                if get(w, BBASE + target * BSTRIDE + 16) != get(w, 72):
                    return fail(w, 42)
                if get(w, BBASE + target * BSTRIDE + 24) == 0:
                    if tail >= 256:
                        return fail(w, 42)
                    put(w, BBASE + target * BSTRIDE + 24, 1)
                    put(w, QBASE + tail * 8, target)
                    tail = tail + 1
            arm = arm + 1
    if tail != count:
        return fail(w, 43)
    return 0
'''

VALUE_OPERATIONS = r'''
def module_value_operation(o:mutbuf, w:mutbuf, op:u64, n:u64, t:u64) -> u64:
    a = get(w, ARGS)
    b = get(w, ARGS + 8)
    at = variable(w, a)
    bt = variable(w, b)
    if op == @select@:
        return select_scalar(o, w, n, a, b, at, bt, t)
    if n != 2:
        return fail(w, 32)
    if op == @buffer.load@:
        if (at != 6 and at != 7) or resource_argument(w, a, at) != 1 or bt != 2 or t != 4:
            return fail(w, 29)
        require_effects(w, 10)
        if get(w, 40) != 0:
            return 0
        load_var(o, w, 1, b, 0)
        load_var(o, w, 2, a, 1)
        emit_bytes(o, w, 3112727934482760, 7)
        load_var(o, w, 0, a, 0)
        emit_bytes(o, w, 781948813640, 6)
        return 0
    if op == @int.shl.checked@ or op == @int.shr.checked@:
        if at != 1 or bt != 1 or t != 1:
            return fail(w, 34)
        require_effects(w, 8)
        if get(w, 40) != 0:
            return 0
        load_var(o, w, 0, a, 0)
        load_var(o, w, 1, b, 0)
        emit_bytes(o, w, 796858348807488328, 8)
        if op == @int.shl.checked@:
            emit_bytes(o, w, 14734152, 3)
        else:
            emit_bytes(o, w, 15258440, 3)
        return 0
    condition = 0
    if op == @compare.eq@:
        condition = 148
    if op == @compare.ne@:
        condition = 149
    if op == @compare.lt@:
        condition = 146
    if op == @compare.le@:
        condition = 150
    if op == @compare.gt@:
        condition = 151
    if op == @compare.ge@:
        condition = 147
    if condition != 0:
        if at != 1 or bt != 1 or t != 5:
            return fail(w, 33)
        load_var(o, w, 0, a, 0)
        load_var(o, w, 1, b, 0)
        emit_bytes(o, w, 13121864, 3)
        emit(o, w, 15)
        emit(o, w, condition)
        emit(o, w, 192)
        emit_bytes(o, w, 12629519, 3)
        return 0
    if op == @bool.and@ or op == @bool.or@:
        if at != 5 or bt != 5 or t != 5:
            return fail(w, 33)
        load_var(o, w, 0, a, 0)
        load_var(o, w, 1, b, 0)
        emit(o, w, 72)
        if op == @bool.and@:
            emit(o, w, 33)
        else:
            emit(o, w, 9)
        emit(o, w, 200)
        return 0
    if at != t or bt != t or module_scalar_type(t) != 1 or t == 5:
        return fail(w, 34)
    return module_operation(o, w, op, a, b, t)
'''


def pseudo_source():
    replace = prior._replace_once
    define = prior._replace_definition
    own = prior.SOURCE
    own = replace(own, 'module_uint(s, 8) != 3', 'module_uint(s, 8) != 4')
    # Remove the old definitions before inserting multiple new definitions.
    own = define(own, 'module_type', '')
    own = define(own, 'borrowed_signature', SIGNATURES)
    own = replace(own, 'if count == 0 or count > 16 or result != 1:',
                  'if count > 16 or result != 1:')
    own = replace(own, '    # Three per-function reachable bits, not a new input or workspace bound.\n'
                  '    fill_range(w, MBASE + 104, 24, 0)\n'
                  '    put(w, MBASE + 104, 1)\n', '')
    own = replace(own, 'if get(w, 488) == 0 or get(w, 488) > 3:',
                  'if get(w, 488) == 0 or get(w, 488) > 256:')
    own = replace(own, '    if get(w, 96) != get(w, 488):\n'
                  '        return fail(w, 11)\n'
                  '    expect(s, w, @end@)',
                  '    if get(w, 96) != get(w, 488):\n'
                  '        return fail(w, 11)\n'
                  '    cfg_reachability(w)\n'
                  '    expect(s, w, @end@)')
    own = define(own, 'cfg_edge', '')
    own = define(own, 'cfg_block', BLOCKS)
    own = define(own, 'module_value_operation', VALUE_OPERATIONS)
    own = replace(own, '    if t == 7:\n        return fail(w, 37)',
                  '    if module_scalar_type(t) != 1:\n        return fail(w, 37)')
    own = replace(own, 'or (i == 0 and av != get(w, MBASE + 96))',
                  'or resource_argument(w, av, at) != 1')
    own = replace(own, 'if a != get(w, MBASE + 96) or variable(w, a) != 7',
                  'if a != get(w, MBASE + 104) or variable(w, a) != 7')
    own = replace(own, 'and op != @compare.eq@:',
                  'and op != @compare.eq@ and op != @compare.ne@ and op != @compare.lt@'
                  ' and op != @compare.le@ and op != @compare.gt@ and op != @compare.ge@'
                  ' and op != @bool.and@ and op != @bool.or@ and op != @select@:')
    own = replace(own, '        if get(w, fb + 184) != 1 or get(w, fb + 176) != 14:',
                  '        if get(w, fb + 24) != 2 or get(w, fb + 48) != 6 or get(w, fb + 56) != 7:\n'
                  '            return fail(w, 68)\n'
                  '        if get(w, fb + 184) != 1 or get(w, fb + 176) != 14:')
    return own


def source_program():
    original = base.source_program(byte_word_io=True, module_profile=True)
    retained = prior.REUSED + ('select_scalar',)
    if len(retained) != len(set(retained)):
        raise ValueError('retained helper set is not unique')
    fragments = retained_helpers(original, retained)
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
        value = LEGACY_MODULE_LAYOUT.get(key, getattr(base, key))
        own = own.replace(key, str(value))
    for key, value in base.W.items():
        own = own.replace('@' + key + '@', str(value))
    text = own + '\n' + '\n'.join(fragments)
    nodes = ast.parse(text).body
    names = [node.name for node in nodes]
    if len(names) != len(set(names)) or names[0] != 'compile':
        raise ValueError('duplicate or incorrect compiler module entry')
    return text


def counts(document):
    functions = document['functions']
    blocks = [block for function in functions for block in function['blocks']]
    return {'functions': len(functions), 'blocks': len(blocks),
            'ops': sum(len(block['ops']) for block in blocks),
            'max_function_blocks': max(len(function['blocks']) for function in functions),
            'max_block_params': max(len(block['params']) for block in blocks),
            'max_function_ssa': max(len({p['name'] for block in function['blocks']
                for p in [*block['params'], *(v for op in block['ops'] for v in op['out'])]})
                for function in functions)}


def document():
    nodes = ast.parse(source_program()).body
    names = base._source_function_names(nodes)
    signatures = {n.name: ([a.annotation.id for a in n.args.args], n.returns.id) for n in nodes}
    total = base.total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = base.Builder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({'name': names[node.name],
            'params': [builder.param(x) for x in builder.params],
            'returns': [builder.returns], 'effects': ['read', 'write', 'trap'],
            'entry': 'b0', 'blocks': builder.blocks})
    before = base.compact_authoring_cfg({'schema': 'hepta.hia.program.v8',
        'module': 'compiler_module_object_v4', 'functions': functions})
    after = thread_authoring_branches(before)
    actual = counts(after)
    limits = {'functions': 128, 'blocks': 1536, 'ops': 8192,
              'max_function_blocks': 256, 'max_block_params': 16,
              'max_function_ssa': 2048}
    if any(actual[key] > value for key, value in limits.items()):
        raise ValueError(f'unchanged capacities exceeded: {actual}')
    return after, before, names


def main():
    after, before, names = document()
    checked = verify_program(after).as_dict()
    source = render_assembly(checked)
    (HERE / 'compiler_module_v4.hepta').write_text(source)
    (HERE / 'compiler_module_v4.core.json').write_text(json.dumps(checked, indent=2) + '\n')
    (HERE / 'compiler_module_v4.authoring.py').write_text(source_program())
    report = {'profile': PROFILE, 'before': counts(before), 'after': counts(after),
              'source_bytes': len(source.encode()),
              'source_sha256': hashlib.sha256(source.encode()).hexdigest(),
              'module_metadata': {'start': MBASE, 'imports': IMPORTS,
                                  'exports': EXPORTS, 'end_exclusive': EXPORTS + 128 * 32},
              'functions': names}
    (HERE / 'source_report.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({key: value for key, value in report.items() if key != 'functions'}, indent=2))


if __name__ == '__main__':
    main()
