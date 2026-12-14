"""Author an explicit resource-module object using the original semantic kernel.

This increment emits typed internal symbols and explicit two-pointer C entries.
It supplies no linker, installed owner, or implicit helper selection. Scalar
functions and ordered readbuf/mutbuf parameters share the CFG and resource-origin
implementation. Declared effects are retained; allocation and returned loans
remain outside this profile. No existing module profile is changed.
"""
from __future__ import annotations

import ast
import json
import re
import sys
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_selfhost as base
from tools import generate_hia_scalar_module_object as scalar
from tools import generate_hia_scalar_helper_module_object as helper
from tools.hia_module_kernel_sources import select_sources

PROFILE = 'hia.resource-module-kernel.v1-linux-x86_64'
MAGIC_BYTES = b'HIARSC01'
MAGIC = int.from_bytes(MAGIC_BYTES, 'little')
ELF_FLAGS = int.from_bytes(b'HRK1', 'little')
MBASE, IMPORTS, EXPORTS = scalar.MBASE, scalar.IMPORTS, scalar.EXPORTS
NAMESPACE_PREFIX = b'.hia_resource_kernel_v1.'
PUBLIC_PREFIX = b'.hia_resource_entry_v1.p'
SOURCE_PATH = ROOT / 'examples/hia_bootstrap/resource_module_object.hepta'
LIMITS = {
    'source_bytes': 1048576, 'output_bytes': 1048576, 'workspace_bytes': 1048576,
    'functions': 128, 'blocks': 1536, 'blocks_per_function': 256,
    'parameters': 16, 'SSA': 2048, 'instructions': base.MAX_INSTRUCTIONS,
    'Core_nodes': base.MAX_CORE_NODES, 'relocations': base.MAX_RELOCATIONS,
}

# Parser/ABI policy only. Arithmetic, per-byte checks, parallel edge copying,
# CFG worklist replay, original-formal origins, and register/frame emission
# below these calls are selected unchanged from base.source_program().
ADAPTER = r'''
def module_type(t:u64) -> u64:
    if t == 1 or t == 2 or t == 4 or t == 5 or t == 6 or t == 7:
        return 1
    return 0

def module_signature(w:mutbuf, fb:u64, count:u64, result:u64) -> u64:
    if count > 16 or result != 1:
        return 0
    i = 0
    while i < count:
        t = get(w, fb + 48 + i * 8)
        if t != 1 and t != 6 and t != 7:
            return 0
        i = i + 1
    return 1

def validate_exports(s:readbuf, w:mutbuf) -> u64:
    if get(w, 640) == 0 or get(w, 432) == 1:
        return 0
    i = 0
    while i < get(w, 648):
        record = 1010448 + i * 48
        if get(w, record + 8) > 64:
            return fail(w, 68)
        put(w, 456, get(w, record))
        put(w, 464, get(w, record + 8))
        put(w, 472, get(w, record + 16))
        f = lookup_identifier(s, w, FBASE + 240, FSTRIDE, get(w, 64))
        if f < get(w, MBASE + 16) or f >= get(w, 64):
            return fail(w, 68)
        fb = FBASE + f * FSTRIDE
        if module_signature(w, fb, get(w, fb + 24), get(w, fb + 32)) != 1:
            return fail(w, 68)
        if get(w, fb + 184) != 1 or get(w, fb + 176) > 14 or (get(w, fb + 176) & 1) != 0:
            return fail(w, 68)
        if 33 + get(w, fb + 24) * 2 + get(w, record + 8) > 128:
            return fail(w, 68)
        put(w, record + 24, f)
        i = i + 1
    return 0

def export_wrapper(o:mutbuf, w:mutbuf, record:u64) -> u64:
    # Existing 13-byte two-pointer wrapper, now with a complete vector name.
    # RDI -> 16-byte slots; RSI -> caller-owned u64 result; RAX -> zero status.
    # A separate trusted owner must establish disjoint physical input regions.
    f = get(w, record + 24)
    put(w, record + 32, get(w, 56))
    emit_bytes(o, w, 3850979413, 4)
    emit(o, w, 232)
    relocation(o, w, 1, f)
    emit_bytes(o, w, 49201, 2)
    emit_bytes(o, w, 50121, 2)
    put(w, record + 40, get(w, 56) - get(w, record + 32))
    return 0

def resource_public_name(s:readbuf, o:mutbuf, w:mutbuf, record:u64) -> u64:
    PUBLIC_PREFIX_EMIT
    fb = FBASE + get(w, record + 24) * FSTRIDE
    count = get(w, fb + 24)
    module_hex(o, w, count, 2)
    i = 0
    while i < count:
        module_hex(o, w, get(w, fb + 48 + i * 8), 2)
        i = i + 1
    emit(o, w, 114)
    module_hex(o, w, get(w, fb + 32), 2)
    emit(o, w, 101)
    module_hex(o, w, get(w, fb + 176), 2)
    emit(o, w, 46)
    i = 0
    while i < get(w, record + 8):
        emit(o, w, byte(s, get(w, record) + i))
        i = i + 1
    emit(o, w, 0)
    return 0

def module_function(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    expect(s, w, @fn@)
    separated(w)
    if get(w, 32) != 0:
        return fail(w, 49)
    f = read_function_name(s, w, 1)
    adjacent(w)
    if f != get(w, 64) or f >= 128:
        return fail(w, 2)
    put(w, 72, f)
    put(w, 64, f + 1)
    put(w, 384, 0)
    put(w, 392, 0)
    fb = FBASE + f * FSTRIDE
    if get(w, 48) == 0:
        put(w, fb + 8, get(w, 80))
        put(w, fb + 40, 0)
        put(w, fb + 184, 1)
        put(w, fb + 192, 1)
    put(w, 480, 0)
    fill_range(w, 955152, 49152, 0)
    fill_range(w, VBASE, 32768, 0)
    count = parse_params(s, w, 1)
    if get(w, 40) != 0:
        return 0
    account_nodes(w, 8 + count * 3)
    expect(s, w, 45)
    adjacent(w)
    expect(s, w, 62)
    expect(s, w, 40)
    rt = read_type(s, w)
    expect(s, w, 41)
    if module_signature(w, fb, count, rt) != 1:
        return fail(w, 24)
    if get(w, 432) == 1:
        put(w, fb + 24, count)
        put(w, fb + 32, rt)
    else:
        if count != get(w, fb + 24) or rt != get(w, fb + 32):
            return fail(w, 24)
    separated(w)
    expect(s, w, @effects@)
    adjacent(w)
    expect(s, w, 40)
    effects = parse_effects(s, w)
    if effects > 14 or (effects & 1) != 0:
        return fail(w, 65)
    if get(w, 432) == 1:
        put(w, fb + 176, effects)
    else:
        if effects != get(w, fb + 176):
            return fail(w, 65)
    separated(w)
    expect(s, w, @entry@)
    adjacent(w)
    expect(s, w, 40)
    adjacent(w)
    discover_blocks(s, w)
    entry_block = expect(s, w, 258)
    if get(w, 432) == 1:
        put(w, fb + 264, entry_block)
    else:
        if entry_block != get(w, fb + 264):
            return fail(w, 4)
    adjacent(w)
    expect(s, w, 41)
    # No return_loans suffix: only one scalar u64 result is admitted.
    expect(s, w, 10)
    put(w, 96, 0)
    function_start(o, w)
    while get(w, 8) == @block@ and get(w, 40) == 0:
        parse_block(s, o, w)
    expect(s, w, @end@)
    expect(s, w, 10)
    if get(w, 96) == 0:
        return fail(w, 6)
    if get(w, 432) == 1:
        put(w, fb + 16, get(w, 96))
    else:
        if get(w, fb + 16) != get(w, 96):
            return fail(w, 6)
    if get(w, 48) == 0 and get(w, 432) == 0 and get(w, 40) == 0:
        check_graph(s, o, w)
    return 0

def instruction(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    if get(w, 112) >= MAX_INSTRUCTIONS:
        return fail(w, 54)
    put(w, 112, get(w, 112) + 1)
    v = 0
    t = 0
    if get(w, 8) == 95:
        expect(s, w, 95)
    else:
        v = expect(s, w, 256)
        expect(s, w, 58)
        t = read_type(s, w)
        # Borrowed identities enter through parameters and CFG edges only.
        if t == 6 or t == 7:
            return fail(w, 21)
    expect(s, w, 61)
    op = get(w, 8)
    if op != @const@ and op != @call@ and op != @int.cast@ and op != @int.add.wrap@ and op != @int.sub.wrap@ and op != @int.mul.wrap@ and op != @bit.and@ and op != @bit.or@ and op != @bit.xor@ and op != @int.shl.checked@ and op != @int.shr.checked@ and op != @compare.eq@ and op != @compare.ne@ and op != @compare.lt@ and op != @compare.le@ and op != @compare.gt@ and op != @compare.ge@ and op != @bool.and@ and op != @bool.or@ and op != @bool.not@ and op != @select@ and op != @buffer.len@ and op != @buffer.load@ and op != @buffer.store@:
        return fail(w, 36)
    if (t == 0 and op != @buffer.store@) or (t != 0 and op == @buffer.store@):
        return fail(w, 27)
    require_effects(w, instruction_effects(op))
    next_token(s, w)
    adjacent(w)
    n = args(s, w, 0)
    account_nodes(w, 5 + n)
    if t != 0:
        account_nodes(w, 3)
    a = 0
    b = 0
    at = 0
    bt = 0
    x = 0
    i = 0
    if n > 0:
        a = get(w, ARGS)
        at = variable(w, a)
    if n > 1:
        b = get(w, ARGS + 8)
        bt = variable(w, b)
    if get(w, 40) != 0:
        return 0
    if op == @const@:
        account_nodes(w, 1)
        separated(w)
        expect(s, w, 123)
        expect(s, w, @value@)
        expect(s, w, 58)
        x = scalar_literal(s, w, t)
        expect(s, w, 125)
        if n != 0:
            return fail(w, 22)
        emit(o, w, 72)
        emit(o, w, 184)
        emit8(o, w, x)
    else:
        if op == @call@:
            loan_call(w, n)
            account_nodes(w, 1)
            separated(w)
            expect(s, w, 123)
            expect(s, w, @function@)
            expect(s, w, 58)
            if get(w, 32) != 1:
                return fail(w, 49)
            x = read_function_name(s, w, 0)
            expect(s, w, 125)
            if get(w, 432) == 0:
                # Intraprocedural backedges are supported; call recursion is
                # not. The original ten-function target is an acyclic graph.
                if x >= get(w, 1024) or x == get(w, 72):
                    return fail(w, 23)
                fb = FBASE + x * FSTRIDE
                require_effects(w, get(w, fb + 176))
                if n != get(w, fb + 24) or t != get(w, fb + 32):
                    return fail(w, 24)
                if get(w, 48) == 0:
                    store(w, CBASE + get(w, 72) * 128 + x, 1)
                while i < n:
                    av = get(w, ARGS + i * 8)
                    typ = variable(w, av)
                    if typ != get(w, fb + 48 + i * 8):
                        return fail(w, 25)
                    copy_argument(o, w, av, i, typ)
                    i = i + 1
                mem(o, w, 141, 7, 5, 0 - frame(w))
                mem(o, w, 141, 6, 5, 0 - frame(w) + 512)
                emit(o, w, 232)
                relocation(o, w, 1, x)
                mem(o, w, 139, 0, 5, 0 - frame(w) + 512)
                normalize(o, w, t)
        else:
            if op == @int.cast@:
                account_nodes(w, 1)
                separated(w)
                expect(s, w, 123)
                expect(s, w, @mode@)
                expect(s, w, 58)
                expect(s, w, @wrap@)
                expect(s, w, 125)
                if n != 1 or integer_type(at) != 1 or integer_type(t) != 1:
                    return fail(w, 26)
                load_var(o, w, 0, a, 0)
                cast_integer(o, w, t, 0, at)
            else:
                operation(o, w, op, n, a, b, at, bt, t)
    if t != 0:
        define(w, v, t)
        if get(w, 40) != 0:
            return 0
        store_var(o, w, v, 0)
    expect(s, w, 10)
    return 0

def return_results(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    expect(s, w, 40)
    v = expect(s, w, 256)
    if variable(w, v) != 1:
        return fail(w, 13)
    expect(s, w, 41)
    loan_finish(w)
    account_nodes(w, 4)
    load_var(o, w, 0, v, 0)
    mem(o, w, 139, 2, 5, 18446744073709551608)
    mem(o, w, 137, 0, 2, 0)
    emit(o, w, 201)
    emit(o, w, 195)
    return 0

def fix_all(o:mutbuf, w:mutbuf) -> u64:
    i = 0
    while i < get(w, 224):
        at = get(w, FIXBASE + i * 24)
        kind = get(w, FIXBASE + i * 24 + 8)
        target = get(w, FIXBASE + i * 24 + 16)
        if kind == 1:
            if target >= get(w, MBASE + 16):
                if target >= get(w, 64):
                    return fail(w, 44)
                write4(o, at, get(w, FBASE + target * FSTRIDE) - at - 4)
        else:
            if kind != 2 or target >= get(w, 80):
                return fail(w, 44)
            bb = BBASE + target * BSTRIDE
            if get(w, bb + 16) >= get(w, 64):
                return fail(w, 44)
            fb = FBASE + get(w, bb + 16) * FSTRIDE
            if target < get(w, fb + 8) or target >= get(w, fb + 8) + get(w, fb + 16):
                return fail(w, 44)
            write4(o, at, get(w, bb) - at - 4)
        i = i + 1
    return 0
'''


def _replace_once(source: str, before: str, after: str) -> str:
    if source.count(before) != 1:
        raise ValueError('module container boundary changed')
    return source.replace(before, after, 1)


def _module_template() -> str:
    text = helper.SOURCE
    for before, after in (
        ('module_uint(s, 8) != 2', 'module_uint(s, 8) != 1'),
        ('if count > 16 or module_type(result) == 0:',
         'if count > 16 or result != 1:'),
        ('        pos = pos + 176\n',
         '        if module_signature(w, fb, count, result) != 1:\n'
         '            return 0\n'
         '        pos = pos + 176\n'),
        ('    if kind == 256 or kind == 260:\n',
         '    if kind == 258:\n'
         '        return read_block_name(s, w, 0)\n'
         '    if kind == 256 or kind == 260:\n'),
        ('        put(o, 40, headers)\n        write4(o, 60, 262151)',
         '        put(o, 40, headers)\n'
         '        write4(o, 48, ELF_FLAGS)\n'
         '        write4(o, 60, 262151)'),
        ('        string_size = string_size + get(w, record + 8) + 1',
         '        string_size = string_size + PUBLIC_PREFIX_SIZE + 10 + get(w, record + 8) + get(w, FBASE + get(w, record + 24) * FSTRIDE + 24) * 2'),
        ('        record = 1010448 + i * 48\n'
         '        j = 0\n'
         '        while j < get(w, record + 8):\n'
         '            emit(o, w, byte(s, get(w, record) + j))\n'
         '            j = j + 1\n'
         '        emit(o, w, 0)\n'
         '        i = i + 1',
         '        record = 1010448 + i * 48\n'
         '        resource_public_name(s, o, w, record)\n'
         '        i = i + 1'),
    ):
        text = _replace_once(text, before, after)
    return text


def _expand(source: str) -> str:
    source = source.replace('NAMESPACE_PREFIX_SIZE', str(len(NAMESPACE_PREFIX)))
    source = source.replace('NAMESPACE_PREFIX_EMIT', scalar._emissions(NAMESPACE_PREFIX))
    source = source.replace('PUBLIC_PREFIX_SIZE', str(len(PUBLIC_PREFIX)))
    source = source.replace('PUBLIC_PREFIX_EMIT', scalar._emissions(PUBLIC_PREFIX))
    source = source.replace('SECTION_NAMES_EMIT', scalar._emissions(scalar.SECTION_NAMES))
    values = {name: globals()[name] for name in ('MAGIC', 'ELF_FLAGS', 'MBASE', 'IMPORTS', 'EXPORTS')}
    values.update({name: getattr(base, name) for name in (
        'FBASE', 'FSTRIDE', 'BBASE', 'BSTRIDE', 'VBASE', 'ARGS', 'FIXBASE',
        'CBASE', 'CSTATE', 'MAX_INSTRUCTIONS', 'MAX_CORE_NODES', 'MAX_RELOCATIONS')})
    source = re.sub(r'\b(' + '|'.join(values) + r')\b',
                    lambda match: str(values[match.group()]), source)
    for word, number in base.W.items():
        source = source.replace('@' + word + '@', str(number))
    return source


def source_selection():
    return select_sources(base.source_program(), _expand(_module_template()),
                          _expand(ADAPTER))


def source_program() -> str:
    return source_selection().source


def capacity(document: dict) -> dict:
    functions = document['functions']
    blocks = [block for function in functions for block in function['blocks']]
    return {
        'functions': len(functions), 'blocks': len(blocks),
        'blocks_per_function': max(len(function['blocks']) for function in functions),
        'parameters': max(len(block['params']) for block in blocks),
        'SSA': max(len({value['name'] for block in function['blocks']
                       for value in [*block['params'], *(v for op in block['ops'] for v in op['out'])]})
                   for function in functions),
        'instructions': sum(len(block['ops']) for block in blocks),
    }


def document() -> dict:
    nodes = ast.parse(source_program()).body
    names = base._source_function_names(nodes)
    signatures = {node.name: ([arg.annotation.id for arg in node.args.args], node.returns.id)
                  for node in nodes}
    total = base.total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = base.Builder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({
            'name': names[node.name],
            'params': [builder.param(value) for value in builder.params],
            'returns': [builder.returns], 'effects': ['read', 'write', 'trap'],
            'entry': 'b0', 'blocks': builder.blocks,
        })
    result = base.compact_authoring_cfg({
        'schema': 'hepta.hia.program.v8', 'module': 'selfhost', 'functions': functions,
    })
    actual = capacity(result)
    if any(actual[name] > LIMITS[name] for name in actual):
        raise ValueError('resource module producer exceeds unchanged compiler capacities: '
                         + json.dumps(actual, sort_keys=True))
    return result


def main() -> None:
    if sys.argv[1:] not in ([], ['--check']):
        raise SystemExit('usage: python -I -B tools/generate_hia_resource_module_object.py [--check]')
    doc = document()
    raw = render_assembly(doc).encode()
    if len(raw) > LIMITS['source_bytes']:
        raise ValueError('generated assembly exceeds unchanged source capacity')
    if sys.argv[1:]:
        if not SOURCE_PATH.is_file() or SOURCE_PATH.read_bytes() != raw:
            raise SystemExit('generated resource module object source is stale')
    else:
        SOURCE_PATH.parent.mkdir(parents=True, exist_ok=True)
        SOURCE_PATH.write_bytes(raw)
    print(json.dumps({'profile': PROFILE, 'bytes': len(raw),
                      'sha256': sha256(raw).hexdigest(), 'capacity': capacity(doc)},
                     sort_keys=True))


if __name__ == '__main__':
    main()
