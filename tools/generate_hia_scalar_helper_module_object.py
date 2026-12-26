"""Author a separate finite compiler-helper module profile.

This v2 adds only the pure predicates used by real scalar compiler helpers.
Actual read/write/trap declarations are retained and carried by native internal
symbols. Memory/resource operations and general CFG remain unsupported. The
original v1 source, packet, factory, namespace and effect-zero rules are intact.
"""
from __future__ import annotations
import ast
from pathlib import Path
from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_selfhost as base
from tools.hia_selfhost_limits import MODULE_MAX_INSTRUCTIONS, MODULE_MAX_RELOCATIONS
from tools import generate_hia_scalar_module_object as v1

PROFILE = 'hia.scalar-helper-slots.v2-linux-x86_64'
MAGIC = int.from_bytes(b'HIAMODC2', 'little')
MBASE, IMPORTS, EXPORTS = v1.MBASE, v1.IMPORTS, v1.EXPORTS
SOURCE_PATH = Path(__file__).resolve().parents[1] / 'examples/hia_bootstrap/scalar_helper_module_object.hepta'
REUSED = v1.REUSED + ('parse_effects', 'require_effects', 'select_scalar')
NAMESPACE_PREFIX = b'.hia_slots_v2_declared.'
SECTION_NAMES = v1.SECTION_NAMES

def _replace_once(source, before, after):
    if source.count(before) != 1:
        raise ValueError('retained v1 module source changed at a helper-profile boundary')
    return source.replace(before, after, 1)

# Mechanical reuse retains v1's parser, four admission/emission passes, slot
# layout, ELF writer, local relocations and public wrappers. Every replacement
# is anchored exactly once; an upstream change fails generation explicitly.
PATCHES = (
    # protocol version
    (r"""module_uint(s, 8) != 1""", r"""module_uint(s, 8) != 2"""),
    # complete 22-word import bounds
    (r"""168 > length(s) - pos""", r"""176 > length(s) - pos"""),
    # initialize declaration mask loop slot
    (r"""    result = 0
    fb = 0
""", r"""    result = 0
    effects = 0
    fb = 0
"""),
    # full-width declaration mask
    (r"""        result = module_uint(s, pos + 32)
        if count > 16 or module_type(result) == 0:""", r"""        result = module_uint(s, pos + 32)
        effects = module_uint(s, pos + 168)
        if effects > 14 or (effects & 1) != 0:
            return 0
        if count > 16 or module_type(result) == 0:"""),
    # fixed import declaration identity
    (r"""        put(w, fb + 32, result)
        put(w, fb + 184, 1)""", r"""        put(w, fb + 32, result)
        put(w, fb + 176, effects)
        put(w, fb + 184, 1)"""),
    # import names begin after effect word
    (r"""        pos = pos + 168
""", r"""        pos = pos + 176
"""),
    # retain actual function declarations
    (r"""        put(w, fb + 176, 0)
""", r""""""),
    # exact declared mask on every pass
    (r"""    expect(s, w, 40)
    expect(s, w, 41)
    separated(w)
    expect(s, w, @entry@)""", r"""    expect(s, w, 40)
    effects = parse_effects(s, w)
    if effects > 14 or (effects & 1) != 0:
        return fail(w, 65)
    if get(w, 432) == 1:
        put(w, fb + 176, effects)
    else:
        if effects != get(w, fb + 176):
            return fail(w, 65)
    separated(w)
    expect(s, w, @entry@)"""),
    # closed predicate operation subset
    (r"""and op != @bit.xor@:
""", r"""and op != @bit.xor@ and op != @compare.eq@ and op != @compare.le@ and op != @compare.ge@ and op != @bool.and@ and op != @bool.or@ and op != @select@:
"""),
    # callee declaration covered at every actual call
    (r"""                if n != get(w, fb + 24) or t != get(w, fb + 32):
                    return fail(w, 24)
""", r"""                if n != get(w, fb + 24) or t != get(w, fb + 32):
                    return fail(w, 24)
                require_effects(w, get(w, fb + 176))
                if get(w, 40) != 0:
                    return 0
"""),
    # native closed predicate dispatch
    (r"""            if n != 2:
                return fail(w, 32)
            a = get(w, ARGS)
            b = get(w, ARGS + 8)
            if variable(w, a) != t or variable(w, b) != t or t == 5:
                return fail(w, 34)
            module_operation(o, w, op, a, b, t)
""", r"""            module_value_operation(o, w, op, n, t)
"""),
    # fixed two-hex-digit mask namespace length
    (r"""return NAMESPACE_PREFIX_SIZE + 16 + nm + nf + count * 2""", r"""return NAMESPACE_PREFIX_SIZE + 19 + nm + nf + count * 2"""),
    # declared mask in native exact-match symbols
    (r"""    module_hex(o, w, get(w, fb + 32), 2)
    emit(o, w, 0)""", r"""    module_hex(o, w, get(w, fb + 32), 2)
    emit(o, w, 101)
    module_hex(o, w, get(w, fb + 176), 2)
    emit(o, w, 0)"""),
    # undefined symbol names use v2 frame
    (r"""        ma = record + 168 + module_uint(s, record)""", r"""        ma = record + 176 + module_uint(s, record)"""),
)

PREDICATES = r"""
def module_value_operation(o:mutbuf, w:mutbuf, op:u64, n:u64, t:u64) -> u64:
    if n < 2:
        return fail(w, 32)
    a = get(w, ARGS)
    b = get(w, ARGS + 8)
    at = variable(w, a)
    bt = variable(w, b)
    if op == @select@:
        return select_scalar(o, w, n, a, b, at, bt, t)
    if n != 2:
        return fail(w, 32)
    if op == @compare.eq@ or op == @compare.le@ or op == @compare.ge@:
        if at != bt or t != 5 or (at == 5 and op != @compare.eq@):
            return fail(w, 33)
        load_var(o, w, 0, a, 0)
        load_var(o, w, 1, b, 0)
        emit(o, w, 72)
        emit(o, w, 57)
        emit(o, w, 200)
        cond = 148
        if op == @compare.le@:
            cond = 150
        if op == @compare.ge@:
            cond = 147
        emit(o, w, 15)
        emit(o, w, cond)
        emit(o, w, 192)
        emit(o, w, 15)
        emit(o, w, 182)
        emit(o, w, 192)
        return 0
    if op == @bool.and@ or op == @bool.or@:
        if at != 5 or bt != 5 or t != 5:
            return fail(w, 35)
        load_var(o, w, 0, a, 0)
        load_var(o, w, 1, b, 0)
        emit(o, w, 72)
        if op == @bool.and@:
            emit(o, w, 33)
        else:
            emit(o, w, 9)
        emit(o, w, 200)
        normalize(o, w, t)
        return 0
    if at != t or bt != t or t == 5:
        return fail(w, 34)
    return module_operation(o, w, op, a, b, t)
"""

def _extended_source():
    result = v1.SOURCE
    for before, after in PATCHES:
        result = _replace_once(result, before, after)
    return result + '\n' + PREDICATES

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
    own = own.replace('NAMESPACE_PREFIX_EMIT', v1._emissions(NAMESPACE_PREFIX))
    own = own.replace('SECTION_NAMES_EMIT', v1._emissions(SECTION_NAMES))
    for key in ('MBASE', 'IMPORTS', 'EXPORTS', 'MAGIC'):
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
        raise ValueError('duplicate or incorrect native helper module entry')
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
        'module': 'selfhost', 'functions': functions})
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
        raise SystemExit('usage: python -m tools.generate_hia_scalar_helper_module_object [--check]')
    source = render_assembly(document())
    if sys.argv[1:]:
        if not SOURCE_PATH.is_file() or SOURCE_PATH.read_bytes() != source.encode():
            raise SystemExit('generated scalar helper module object source is stale')
    else:
        SOURCE_PATH.write_text(source)
    print(SOURCE_PATH)

if __name__ == '__main__':
    main()
