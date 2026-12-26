"""Author the independent writable borrowed-u64 v2 object owner.

The original f36 body is already HIA. This profile makes its actual sequential
byte stores available through the typed module object chain. Only the original
first mutbuf descriptor may be written; remaining parameters are u64, the result
is u64, every function is one block and the declared effect mask is 14.
The HBR1 producer and its refusal of mutation are unchanged. HBW2 objects require
an external trusted adapter that owns an exclusive mutable region; pointer/length
and this marker alone never establish storage rights. Stores are not atomic.
"""
from __future__ import annotations
import ast
from pathlib import Path
from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_selfhost as base
from tools.hia_selfhost_limits import MODULE_MAX_INSTRUCTIONS, MODULE_MAX_RELOCATIONS
from tools import generate_hia_scalar_module_object as v1
from tools import generate_hia_scalar_helper_module_object as helper

PROFILE = 'hia.borrowed-write-u64-slots.v2-linux-x86_64'
MAGIC = int.from_bytes(b'HIABORW2', 'little')
ELF_FLAGS = int.from_bytes(b'HBW2', 'little')
MBASE, IMPORTS, EXPORTS = v1.MBASE, v1.IMPORTS, v1.EXPORTS
SOURCE_PATH = Path(__file__).resolve().parents[1] / 'examples/hia_bootstrap/borrowed_write_module_object.hepta'
REUSED = tuple(name for name in helper.REUSED
               if name not in ('validate_exports', 'export_wrapper', 'select_scalar'))
NAMESPACE_PREFIX = b'.hia_borrowed_slots_v2.'
PUBLIC_PREFIX = b'.hia_borrowed_v2_m7_r1_e0e_p'
SECTION_NAMES = v1.SECTION_NAMES

def _replace_once(source, before, after):
    if source.count(before) != 1:
        raise ValueError('retained helper source changed at a borrowed-profile boundary')
    return source.replace(before, after, 1)

PATCHES = (
    (r"""module_uint(s, 8) != 2""", r"""module_uint(s, 8) != 2"""),
    (r"""if (t >= 1 and t <= 5) or t == 10:""", r"""if t == 1 or t == 2 or t == 4 or t == 7:"""),
    (r"""        if effects > 14 or (effects & 1) != 0:
            return 0""", r"""        if effects != 14:
            return 0"""),
    (r"""        if count > 16 or module_type(result) == 0:""", r"""        if count == 0 or count > 16 or result != 1:"""),
    (r"""        pos = pos + 176
""", r"""        if borrowed_signature(w, fb, count, result) != 1:
            return 0
        pos = pos + 176
"""),
    (r"""    if effects > 14 or (effects & 1) != 0:
        return fail(w, 65)""", r"""    if effects != 14 or borrowed_signature(w, fb, count, rt) != 1:
        return fail(w, 65)"""),
    (r"""    t = read_type(s, w)
    expect(s, w, 61)""", r"""    t = read_type(s, w)
    if t == 7:
        return fail(w, 37)
    expect(s, w, 61)"""),
    (r"""    if op != @const@ and op != @call@ and op != @int.add.wrap@ and op != @int.sub.wrap@ and op != @int.mul.wrap@ and op != @bit.and@ and op != @bit.or@ and op != @bit.xor@ and op != @compare.eq@ and op != @compare.le@ and op != @compare.ge@ and op != @bool.and@ and op != @bool.or@ and op != @select@:""", r"""    if op != @const@ and op != @call@ and op != @int.add.wrap@ and op != @int.sub.wrap@ and op != @int.mul.wrap@ and op != @bit.and@ and op != @bit.or@ and op != @bit.xor@ and op != @int.cast@ and op != @buffer.load@ and op != @int.shl.checked@ and op != @int.shr.checked@:"""),
    (r"""                    if at != get(w, fb + 48 + i * 8):
                        return fail(w, 25)""", r"""                    if at != get(w, fb + 48 + i * 8) or (i == 0 and av != 0):
                        return fail(w, 25)"""),
    (r"""        else:
            module_value_operation(o, w, op, n, t)
""", r"""        else:
            if op == @int.cast@:
                account_nodes(w, 1)
                separated(w)
                expect(s, w, 123)
                expect(s, w, @mode@)
                expect(s, w, 58)
                expect(s, w, @wrap@)
                expect(s, w, 125)
                if n != 1:
                    return fail(w, 26)
                av = get(w, ARGS)
                at = variable(w, av)
                if (at != 1 or t != 2) and (at != 4 or t != 1) and (at != 1 or t != 4):
                    return fail(w, 26)
                load_var(o, w, 0, av, 0)
                normalize(o, w, t)
            else:
                module_value_operation(o, w, op, n, t)
"""),
    (r"""        string_size = string_size + get(w, record + 8) + 1""", r"""        string_size = string_size + PUBLIC_PREFIX_SIZE + 3 + get(w, record + 8) + 1"""),
    (r"""        record = 1010448 + i * 48
        j = 0
        while j < get(w, record + 8):
            emit(o, w, byte(s, get(w, record) + j))
            j = j + 1
        emit(o, w, 0)
        i = i + 1""", r"""        record = 1010448 + i * 48
        borrowed_public_name(s, o, w, record)
        i = i + 1"""),
    (r"""        put(o, 40, headers)
        write4(o, 60, 262151)""", r"""        put(o, 40, headers)
        write4(o, 48, ELF_FLAGS)
        write4(o, 60, 262151)"""),
)

VALUE_OPERATIONS = r"""
def module_value_operation(o:mutbuf, w:mutbuf, op:u64, n:u64, t:u64) -> u64:
    if n != 2:
        return fail(w, 32)
    a = get(w, ARGS)
    b = get(w, ARGS + 8)
    at = variable(w, a)
    bt = variable(w, b)
    if op == @buffer.load@:
        if a != 0 or at != 7 or bt != 2 or t != 4:
            return fail(w, 29)
        require_effects(w, 10)
        if get(w, 40) != 0:
            return 0
        load_var(o, w, 1, b, 0)
        load_var(o, w, 2, 0, 1)
        # Unsigned index < the original descriptor length before address use.
        emit_bytes(o, w, 3112727934482760, 7)
        load_var(o, w, 0, 0, 0)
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
        # Only count >= 64 traps. The shifted value has original u64 wrapping.
        emit_bytes(o, w, 796858348807488328, 8)
        if op == @int.shl.checked@:
            emit_bytes(o, w, 14734152, 3)
        else:
            # Unsigned u64 right shift, never arithmetic/sign-extending.
            emit_bytes(o, w, 15258440, 3)
        return 0
    if at != t or bt != t or t == 7:
        return fail(w, 34)
    return module_operation(o, w, op, a, b, t)
"""

BORROWED_ENTRY = r"""
def borrowed_signature(w:mutbuf, fb:u64, count:u64, result:u64) -> u64:
    if count == 0 or count > 16 or result != 1:
        return 0
    if get(w, fb + 48) != 7:
        return 0
    i = 1
    while i < count:
        if get(w, fb + 48 + i * 8) != 1:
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
        if borrowed_signature(w, fb, get(w, fb + 24), get(w, fb + 32)) != 1:
            return fail(w, 68)
        if get(w, fb + 184) != 1 or get(w, fb + 176) != 14:
            return fail(w, 68)
        put(w, record + 24, f)
        i = i + 1
    return 0

def export_wrapper(o:mutbuf, w:mutbuf, record:u64) -> u64:
    # Explicit two-pointer C entry: rdi -> 16-byte logical argument slots;
    # rsi -> one caller-owned u64 result. A trusted adapter owns both regions.
    f = get(w, record + 24)
    put(w, record + 32, get(w, 56))
    emit_bytes(o, w, 3850979413, 4)
    emit(o, w, 232)
    relocation(o, w, 1, f)
    emit_bytes(o, w, 49201, 2)
    emit_bytes(o, w, 50121, 2)
    put(w, record + 40, get(w, 56) - get(w, record + 32))
    return 0

def borrowed_public_name(s:readbuf, o:mutbuf, w:mutbuf, record:u64) -> u64:
    PUBLIC_PREFIX_EMIT
    fb = FBASE + get(w, record + 24) * FSTRIDE
    module_hex(o, w, get(w, fb + 24), 2)
    emit(o, w, 46)
    j = 0
    while j < get(w, record + 8):
        emit(o, w, byte(s, get(w, record) + j))
        j = j + 1
    emit(o, w, 0)
    return 0
"""

WRITE_OPERATION = r"""
def borrowed_store_instruction(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    # The caller counted exactly one original instruction before this branch.
    expect(s, w, 95)
    expect(s, w, 61)
    expect(s, w, @buffer.store@)
    adjacent(w)
    n = module_arguments(s, w)
    # The scalar module counter includes one conservative extra node. Keep
    # that policy for a zero-output operation (no three-node result record).
    account_nodes(w, 6 + n)
    if n != 3:
        return fail(w, 30)
    a = get(w, ARGS)
    b = get(w, ARGS + 8)
    value = get(w, ARGS + 16)
    if a != 0 or variable(w, a) != 7 or variable(w, b) != 2 or variable(w, value) != 4:
        return fail(w, 29)
    require_effects(w, 12)
    if get(w, 40) != 0:
        return 0
    load_var(o, w, 1, b, 0)
    load_var(o, w, 2, 0, 1)
    # Exact original cmp rcx,rdx; jb +2; ud2. No pointer addition or memory
    # access precedes the unsigned index < original descriptor length test.
    emit_bytes(o, w, 3112727934482760, 7)
    load_var(o, w, 0, 0, 0)
    emit_bytes(o, w, 13107528, 3)
    load_var(o, w, 2, value, 0)
    # Exact original mov byte ptr [rax],dl. Earlier stores remain visible
    # if a later source operation traps; there is no whole-word precheck.
    emit_bytes(o, w, 4232, 2)
    expect(s, w, 10)
    return 0
"""

def _extended_source():
    result = helper.SOURCE
    for before, after in PATCHES:
        result = _replace_once(result, before, after)
    result = _replace_once(result, helper.PREDICATES, VALUE_OPERATIONS)
    result = _replace_once(result, r"""    put(w, 112, get(w, 112) + 1)
    v = expect(s, w, 256)""", r"""    put(w, 112, get(w, 112) + 1)
    if get(w, 8) == 95:
        return borrowed_store_instruction(s, o, w)
    v = expect(s, w, 256)""")
    return result + '\n' + BORROWED_ENTRY + '\n' + WRITE_OPERATION

SOURCE = _extended_source()

def source_program():
    original = base.source_program(byte_word_io=True, module_profile=True)
    original_nodes = ast.parse(original).body
    definitions = {n.name: n for n in original_nodes}
    if len(definitions) != len(original_nodes) or not all(isinstance(n, ast.FunctionDef) for n in original_nodes):
        raise ValueError('original authoring definitions changed')
    fragments = []
    for name in REUSED:
        node = definitions.get(name)
        if node is None:
            raise ValueError('missing retained native implementation: ' + name)
        fragments.append(ast.get_source_segment(original, node) + '\n')
    own = SOURCE.replace('NAMESPACE_PREFIX_SIZE', str(len(NAMESPACE_PREFIX)))
    own = own.replace('PUBLIC_PREFIX_SIZE', str(len(PUBLIC_PREFIX)))
    own = own.replace('PUBLIC_PREFIX_EMIT', v1._emissions(PUBLIC_PREFIX))
    own = own.replace('NAMESPACE_PREFIX_EMIT', v1._emissions(NAMESPACE_PREFIX))
    own = own.replace('SECTION_NAMES_EMIT', v1._emissions(SECTION_NAMES))
    for key in ('MBASE', 'IMPORTS', 'EXPORTS', 'MAGIC', 'ELF_FLAGS'):
        own = own.replace(key, str(globals()[key]))
    for key in ('FBASE', 'FSTRIDE', 'BBASE', 'BSTRIDE', 'VBASE', 'ARGS', 'FIXBASE',
                'CBASE', 'CSTATE', 'MAX_INSTRUCTIONS', 'MAX_CORE_NODES', 'MAX_RELOCATIONS'):
        value = {'MAX_INSTRUCTIONS': MODULE_MAX_INSTRUCTIONS,
                 'MAX_RELOCATIONS': MODULE_MAX_RELOCATIONS}.get(key, getattr(base, key))
        own = own.replace(key, str(value))
    for key, value in base.W.items():
        own = own.replace('@' + key + '@', str(value))
    text = own + '\n' + '\n'.join(fragments)
    nodes = ast.parse(text).body
    names = [n.name for n in nodes]
    if len(names) != len(set(names)) or names[0] != 'compile':
        raise ValueError('duplicate or incorrect native borrowed module entry')
    # No external stub declarations or source rewrites enter the compiler's
    # own Core. These are all actual native functions; native import records
    # are input data checked by the module compiler at runtime.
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
        functions.append({'name': names[node.name],
            'params': [builder.param(x) for x in builder.params],
            'returns': [builder.returns], 'effects': ['read', 'write', 'trap'],
            'entry': 'b0', 'blocks': builder.blocks})
    result = base.compact_authoring_cfg({'schema': 'hepta.hia.program.v8',
        'module': 'borrowed_write_module_object', 'functions': functions})
    blocks = [b for f in result['functions'] for b in f['blocks']]
    if (len(result['functions']) > 128 or len(blocks) > 1536
            or any(len(f['blocks']) > 256 for f in result['functions'])
            or any(len(b['params']) > 16 for b in blocks)
            or any(len({p['name'] for b in f['blocks']
                        for p in [*b['params'], *(v for op in b['ops'] for v in op['out'])]}) > 2048
                   for f in result['functions'])
            or sum(len(b['ops']) for b in blocks) > MODULE_MAX_INSTRUCTIONS):
        raise ValueError('native module producer exceeds unchanged compiler capacities')
    return result

def main():
    import sys
    if sys.argv[1:] not in ([], ['--check']):
        raise SystemExit('usage: python -m tools.generate_hia_borrowed_write_module_object [--check]')
    source = render_assembly(document())
    if sys.argv[1:]:
        if not SOURCE_PATH.is_file() or SOURCE_PATH.read_bytes() != source.encode():
            raise SystemExit('generated borrowed module object source is stale')
    else:
        SOURCE_PATH.write_text(source)
    print(SOURCE_PATH)

if __name__ == '__main__':
    main()
