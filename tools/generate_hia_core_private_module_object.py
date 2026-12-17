"""Author a separate current-Core private-slot native module producer.

Generated HIA consumes HIACPR01, admits real bodies, and emits x86-64 text
and typed ELF relocations. Private RDI/RSI/RDX calls, stack/depth guards,
general CFG and borrowed-origin checks are retained. Generation is development
work, not native qualification. Old two-pointer profiles remain separate.
"""
from __future__ import annotations
import ast
from hashlib import sha256
import json
from pathlib import Path
import re
from tools import generate_hia_selfhost as base
from tools import generate_hia_scalar_module_object as legacy
from tools.hia_selfhost_module_cut import OPERATIONS

PROFILE = 'hia.core-private-slots-budget.v1-linux-x86_64'
MAGIC = int.from_bytes(b'HIACPR01', 'little')
ELF_FLAGS = int.from_bytes(b'HCP1', 'little')
NAMESPACE_PREFIX = b'.hia_core_slots_budget_v1.'
MBASE = 1035264
IMPORTS = MBASE + 256
EXPORTS = MBASE + 1280
assert base.CONST_FLAGS + 2048 <= MBASE
assert EXPORTS + 128 * 32 == 1040640 < 1048576
SOURCE_PATH = Path(__file__).resolve().parents[1] / 'examples/hia_bootstrap/core_private_module_object.hepta'

OWN = r'''
def compile(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(w) < 1048576 or length(o) > 1048576:
        return 4294967294
    if length(s) > 1048576:
        return 4294967295
    fill_range(w, 0, 1048576, 0)
    if module_frame(s, w) == 0:
        return 4294967295
    round = 0
    phase = 0
    while round < 4:
        phase = 0
        if round > 1:
            phase = round - 1
        fill_range(w, 0, 2048, 0)
        put(w, 48, phase)
        put(w, 248, 4)
        put(w, 432, 0)
        if round == 0:
            put(w, 432, 1)
        put(w, 64, get(w, MBASE + 16))
        put(w, 1024, get(w, MBASE + 48))
        put(w, MBASE + 56, 0)
        put(w, 0, get(w, MBASE + 32))
        next_token(s, w)
        expect(s, w, @hia-asm.v1@)
        expect(s, w, @hepta.hia.program.v9@)
        put(w, SCHEMA_STATE, @hepta.hia.program.v9@)
        if get(w, 32) != 0:
            return 4294967295
        identifier(s, w)
        if module_equal(s, get(w, 456), get(w, 464), 64, get(w, MBASE + 8)) == 0:
            return 4294967295
        next_token(s, w)
        expect(s, w, 10)
        # Private imports never enter a public wrapper or reset the budget.
        put(w, 640, 1)
        put(w, 232, 1)
        elf_begin(o, w)
        put(w, 240, get(w, 56))
        while get(w, 8) == @fn@ and get(w, 40) == 0:
            parse_function(s, o, w)
        expect(s, w, 0)
        if get(w, 64) <= get(w, MBASE + 16) or get(w, 40) != 0:
            return 4294967295
        if round == 0:
            put(w, MBASE + 48, get(w, 64))
        else:
            if get(w, 64) != get(w, MBASE + 48):
                return 4294967295
            module_exports(s, w)
        if get(w, 40) != 0:
            return 4294967295
        if phase > 0:
            module_finish(s, o, w)
        if phase == 1 and get(w, 56) > length(o):
            return 4294967294
        round = round + 1
    fix_all(o, w)
    if get(w, 40) != 0:
        return 4294967295
    return get(w, 56)
'''

OWN += r'''
def module_type(t:u64) -> u64:
    if t >= 1 and t <= 7:
        return 1
    return 0

def module_signature(w:mutbuf, fb:u64, count:u64, result:u64) -> u64:
    if count == 0 or count > 16 or (result != 1 and result != 3):
        return 0
    i = 0
    t = 0
    while i < count:
        t = get(w, fb + 48 + i * 8)
        if t != 1 and t != 5 and t != 6 and t != 7:
            return 0
        i = i + 1
    return 1

def read_type(s:readbuf, w:mutbuf) -> u64:
    token = get(w, 8)
    next_token(s, w)
    if token < @u64@ or token > @mutbuf@:
        return fail(w, 41)
    return token - @u64@ + 1

def read_result_types(s:readbuf, w:mutbuf) -> u64:
    t = read_type(s, w)
    if t != 1 and t != 3:
        return fail(w, 3)
    expect(s, w, 41)
    if get(w, 48) == 0:
        fb = FBASE + get(w, 72) * FSTRIDE
        put(w, fb + 184, 1)
        put(w, fb + 192, t)
    account_nodes(w, 1)
    return t

def read_return_loans(s:readbuf, w:mutbuf) -> u64:
    if get(w, 8) == @return_loans@:
        return fail(w, 65)
    return 0

def read_outputs(s:readbuf, w:mutbuf) -> u64:
    v = 0
    t = 0
    count = 0
    if get(w, 8) == 95:
        expect(s, w, 95)
    else:
        v = expect(s, w, 256)
        put(w, RESULT_NAMES, get(w, 456))
        put(w, RESULT_NAMES + 8, get(w, 464))
        expect(s, w, 58)
        t = read_type(s, w)
        if t > 5:
            return fail(w, 21)
        count = 1
    put(w, 288, count)
    put(w, RESULT_OUTPUTS, v)
    put(w, RESULT_OUTPUTS + 8, t)
    return 0

def return_results(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    fb = FBASE + get(w, 72) * FSTRIDE
    expect(s, w, 40)
    v = expect(s, w, 256)
    t = variable(w, v)
    if t != get(w, fb + 32) or (t != 1 and t != 3):
        return fail(w, 13)
    expect(s, w, 41)
    loan_finish(w)
    account_nodes(w, 4)
    if get(w, 256) == 0:
        load_var(o, w, 0, v, 0)
        mem(o, w, 139, 2, 5, 18446744073709551608)
        mem(o, w, 137, 0, 2, 0)
        emit(o, w, 201)
        emit(o, w, 195)
    return 0

def call_results(o:mutbuf, w:mutbuf, callee:u64) -> u64:
    if get(w, 40) != 0:
        return 0
    fb = FBASE + callee * FSTRIDE
    if get(w, 288) != 1:
        return fail(w, 24)
    v = get(w, RESULT_OUTPUTS)
    t = get(w, RESULT_OUTPUTS + 8)
    if t != 1 and t != 3:
        return fail(w, 24)
    if get(w, 48) > 0 and t != get(w, fb + 32):
        return fail(w, 24)
    define(w, v, t)
    if get(w, 40) != 0:
        return 0
    if get(w, 256) == 0:
        mem(o, w, 139, 0, 5, 0 - frame(w) + 512)
        store_var(o, w, v, 0)
    return 0

def fix_all(o:mutbuf, w:mutbuf) -> u64:
    i = 0
    at = 0
    kind = 0
    target = 0
    pos = 0
    while i < get(w, 224):
        at = get(w, FIXBASE + i * 24)
        kind = get(w, FIXBASE + i * 24 + 8)
        target = get(w, FIXBASE + i * 24 + 16)
        if kind == 1:
            if target >= get(w, 64):
                return fail(w, 44)
            if target >= get(w, MBASE + 16):
                pos = get(w, FBASE + target * FSTRIDE)
                write4(o, at, pos - at - 4)
        else:
            if kind != 2 or target >= get(w, 80):
                return fail(w, 44)
            pos = get(w, BBASE + target * BSTRIDE)
            write4(o, at, pos - at - 4)
        i = i + 1
    return 0
'''


def _raw_definition(source, name):
    matches = list(re.finditer(r'(?m)^def ' + re.escape(name) + r'\(', source))
    if len(matches) != 1:
        raise ValueError('native author definition is not unique: ' + name)
    start = matches[0].start()
    following = re.search(r'(?m)^def ', source[matches[0].end():])
    end = matches[0].end() + following.start() if following else len(source)
    return source[start:end].rstrip() + '\n'


def _once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('current compiler boundary changed: ' + old[:80])
    return text.replace(old, new, 1)


def _expand(text):
    text = text.replace('NAMESPACE_PREFIX_SIZE', str(len(NAMESPACE_PREFIX)))
    text = text.replace('NAMESPACE_PREFIX_EMIT', legacy._emissions(NAMESPACE_PREFIX))
    text = text.replace('SECTION_NAMES_EMIT', legacy._emissions(legacy.SECTION_NAMES))
    constants = {name: value for name, value in vars(base).items() if type(value) is int}
    constants.update(MBASE=MBASE, IMPORTS=IMPORTS, EXPORTS=EXPORTS, MAGIC=MAGIC, ELF_FLAGS=ELF_FLAGS)
    for name, value in constants.items():
        text = re.sub(r'\b' + re.escape(name) + r'\b', str(value), text)
    for word, value in base.W.items():
        text = text.replace('@' + word + '@', str(value))
    return text


def _definitions(source):
    nodes = ast.parse(source).body
    if not all(isinstance(node, ast.FunctionDef) for node in nodes):
        raise ValueError('native source must consist only of actual function definitions')
    result = {node.name: ast.get_source_segment(source, node) + '\n' for node in nodes}
    if len(result) != len(nodes):
        raise ValueError('duplicate native author definitions')
    return result


def _instruction():
    text = _raw_definition(base.SOURCE, 'instruction')
    text = _once(text, 'owned_read_outputs(s, w)', 'read_outputs(s, w)')
    old = '''    x = get(w, 288)
    if x > 1 and op != @call@ and op != @buffer.try_new@ and op != @chain.try_push@ and op != @chain.pop@:
        return fail(w, 66)
    if (t >= 6 and t <= 9) and op != @borrow.read@ and op != @borrow.mut@ and op != @call@ and (op < @buffer.new@ or op > @chain.head_mut@):
        fail(w, 21)
'''
    predicate = ' and '.join('op != @' + op + '@' for op in sorted(OPERATIONS))
    text = _once(text, old, '    if t > 5 or get(w, 288) > 1:\n'
                 '        return fail(w, 66)\n'
                 '    if ' + predicate + ':\n        return fail(w, 36)\n')
    text = _once(text, '''    if op >= @buffer.new@ and op <= @chain.head_mut@:
        owned_instruction(o, w, op, n, a, at)
        owned_define_outputs(w)
        if get(w, 40) != 0:
            return 0
        if op == @chain.head_read@ or op == @chain.head_mut@:
            loan_produce(w, v, a)
        expect(s, w, 10)
        return 0
''', '')
    # Retain the entire original argument-staging, same-function tail-call,
    # current RDX load and E8/relocation branch without changing a byte.
    text = _once(text, '            owner_call_consume(w, n)\n', '')
    text = _once(text, '''                if get(w, 8) == @checked@:
                    x = 1
                    require_effects(w, 8)
                    next_token(s, w)
                else:
                    expect(s, w, @wrap@)
''', '                expect(s, w, @wrap@)\n')
    text = _once(text, '''                if op >= @borrow.read@ and op <= @loan.end@:
                    loan_operation(w, op, n, a, at, t)
                else:
                    if op >= @bit.not@ and op <= @int.neg.checked@ and op != @select@:
                        checked_integer(o, w, op, n, a, b, at, bt, t)
                    else:
                        operation_dispatch(o, w, op, n, a, b, at, bt, t)
''', '''                if op == @int.div.checked@ or op == @int.rem.checked@:
                    checked_integer(o, w, op, n, a, b, at, bt, t)
                else:
                    operation_dispatch(o, w, op, n, a, b, at, bt, t)
''')
    text = _once(text, '''        if op == @borrow.read@ or op == @borrow.mut@:
            loan_produce(w, v, a)
            load_var(o, w, 0, a, 1)
            store_var(o, w, v, 1)
            load_var(o, w, 0, a, 0)
''', '')
    text = _once(text, '''        if op != @buffer.store@ and op != @buffer.swap@ and op != @loan.end@ and (op < @buffer.fill@ or op > @buffer.move_within@) and op != @buffer.store.u64.le@ and op != @buffer.store.u64.be@:
''', '''        if op != @buffer.store@ and op != @buffer.fill_range@ and op != @buffer.store.u64.le@:
''')
    return _expand(text)


def _module_definitions():
    keep = ('module_uint', 'module_equal', 'module_name', 'module_frame',
            'module_exports', 'module_hex', 'module_namespace_size',
            'module_namespace', 'module_symbol', 'module_finish', 'relocation')
    fragments = {name: _raw_definition(legacy.SOURCE, name) for name in keep}
    frame = fragments['module_frame']
    frame = _once(frame, 'if pos > length(s) or 168 > length(s) - pos:',
                  'if pos > length(s) or 176 > length(s) - pos:')
    frame = _once(frame, 'if count > 16 or module_type(result) == 0:',
                  'if count == 0 or count > 16 or (result != 1 and result != 3):')
    frame = _once(frame, '''        fb = FBASE + i * FSTRIDE
        put(w, fb + 24, count)''', '''        effects = module_uint(s, pos + 40)
        if effects != 14:
            return 0
        fb = FBASE + i * FSTRIDE
        put(w, fb + 176, effects)
        put(w, fb + 192, result)
        put(w, fb + 24, count)''')
    frame = _once(frame, 'value = module_uint(s, pos + 40 + j * 8)',
                  'value = module_uint(s, pos + 48 + j * 8)')
    frame = _once(frame, '        pos = pos + 168\n',
                  '        if module_signature(w, fb, count, result) != 1:\n'
                  '            return 0\n        pos = pos + 176\n')
    frame = _once(frame, '''        pos = pos + na
        if module_name(s, w, pos, nf) == 0:
            return 0
        j = 0
        while j < i:
''', '''        pos = pos + na
        if module_name(s, w, pos, nf) == 0:
            return 0
        if module_equal(s, pos - na, na, pos, nf) == 0:
            return 0
        j = 0
        while j < i:
''')
    fragments['module_frame'] = frame
    size = fragments['module_namespace_size']
    fragments['module_namespace_size'] = _once(size, 'NAMESPACE_PREFIX_SIZE + 16 +',
                                                'NAMESPACE_PREFIX_SIZE + 19 +')
    namespace = fragments['module_namespace']
    fragments['module_namespace'] = _once(namespace, '''    module_hex(o, w, get(w, fb + 32), 2)
    emit(o, w, 0)''', '''    module_hex(o, w, get(w, fb + 32), 2)
    emit(o, w, 101)
    module_hex(o, w, get(w, fb + 176), 2)
    emit(o, w, 0)''')
    finish = fragments['module_finish']
    finish = _once(finish, 'np = get(w, 648)', 'np = 0')
    finish = _once(finish, 'ma = record + 168 + module_uint(s, record)',
                   'ma = record + 176 + module_uint(s, record)')
    finish = _once(finish, '''        put(o, 40, headers)
        write4(o, 60, 262151)''', '''        put(o, 40, headers)
        write4(o, 48, ELF_FLAGS)
        write4(o, 60, 262151)''')
    node = ast.parse(_expand(finish)).body[0]
    filtered = []
    removed = 0
    for statement in node.body:
        if (isinstance(statement, ast.While) and isinstance(statement.test, ast.Compare)
                and len(statement.test.comparators) == 1
                and isinstance(statement.test.comparators[0], ast.Name)
                and statement.test.comparators[0].id == 'np'):
            removed += 1
        else:
            filtered.append(statement)
    if removed != 3:
        raise ValueError('legacy public-wrapper loops changed')
    node.body = filtered
    fragments['module_finish'] = ast.unparse(node) + '\n'
    return _definitions('\n'.join(_expand(text) for text in fragments.values()))


def source_program():
    original = _definitions(base.source_program())
    definitions = dict(original)
    definitions.update(_module_definitions())
    definitions.update(_definitions(_expand(OWN)))
    definitions['instruction'] = _instruction()
    function = _raw_definition(base.SOURCE, 'parse_function')
    function = _once(function, '''    effects = parse_effects(s, w)
    if get(w, 48) == 0:''', '''    effects = parse_effects(s, w)
    if effects != 14 or module_signature(w, fb, count, rt) != 1:
        return fail(w, 65)
    if get(w, 48) == 0:''')
    definitions['parse_function'] = _expand(function)
    selected, pending = set(), ['compile']
    while pending:
        name = pending.pop()
        if name in selected:
            continue
        selected.add(name)
        for call in ast.walk(ast.parse(definitions[name])):
            if isinstance(call, ast.Call) and isinstance(call.func, ast.Name):
                if call.func.id in definitions:
                    pending.append(call.func.id)
    ordered = ['compile', *(name for name in definitions if name in selected and name != 'compile')]
    text = '\n'.join(definitions[name] for name in ordered)
    preserved = ('function_start', 'frame', 'copy_argument', 'load_var', 'store_var',
                 'mem', 'tail_self_call', 'parse_block', 'edge', 'check_graph',
                 'loan_call', 'loan_incoming', 'loan_transfer', 'word_memory',
                 'checked_integer')
    for name in preserved:
        if definitions[name] != original[name] or name not in selected:
            raise ValueError('current private ABI definition was not preserved: ' + name)
    forbidden = ('wrapper', 'export_wrapper', 'cli_begin', 'cli_finish', 'owned_instruction',
                 'chain_drop_helper', 'check_calls')
    if any(name in selected for name in forbidden):
        raise ValueError('a different entry, allocator or acyclic ABI leaked into the profile')
    return text


def document():
    nodes = ast.parse(source_program()).body
    base.strip_redundant_store_masks(nodes)
    base.fold_authoring_literals(nodes)
    names = base._source_function_names(nodes)
    signatures = {node.name: ([arg.annotation.id for arg in node.args.args], node.returns.id)
                  for node in nodes}
    total = base.total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = base.Builder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({'name': names[node.name], 'params': [builder.param(p) for p in builder.params],
                          'returns': [builder.returns], 'effects': ['read', 'write', 'trap'],
                          'entry': 'b0', 'blocks': builder.blocks})
    doc = {'schema': 'hepta.hia.program.v9', 'module': 'selfhost', 'functions': functions}
    doc = base.fold_single_use_authoring_casts(doc)
    doc = base.compact_authoring_cfg(doc)
    blocks = [block for fn in doc['functions'] for block in fn['blocks']]
    counts = {'functions': len(doc['functions']), 'blocks': len(blocks),
              'operations': sum(len(block['ops']) for block in blocks)}
    if counts['functions'] > 128 or counts['blocks'] > 1536 or counts['operations'] > 8192:
        raise ValueError('new native author exceeds unchanged compiler capacities: ' + str(counts))
    if any(len(fn['blocks']) > 256 for fn in doc['functions']):
        raise ValueError('new native author exceeds original per-function block bound')
    if any(len(block['params']) > 16 for block in blocks):
        raise ValueError('new native author exceeds original logical slot bound')
    return doc, names, counts


def main():
    import argparse
    from hepta.hia_agent_assembly import render_assembly
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    doc, names, counts = document()
    raw = render_assembly(doc).encode()
    if args.check:
        if SOURCE_PATH.read_bytes() != raw:
            raise SystemExit('generated current-Core module producer is stale')
    else:
        SOURCE_PATH.parent.mkdir(parents=True, exist_ok=True)
        SOURCE_PATH.write_bytes(raw)
    print(json.dumps({'profile': PROFILE, 'source': str(SOURCE_PATH), **counts,
                      'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
                      'native_executed': False}))


if __name__ == '__main__':
    main()
