"""Author the independently versioned finite borrowed CFG v3 object owner.

The original f35/f38/f39 source is already HIA. This owner adds real conditional
branches and parallel edge-slot copies to the existing byte-store subset.
A function has one to three blocks in explicit topological declaration order,
entry first, and only strictly forward edges. Every reachable block receives
one first mutbuf and up to fifteen u64 values. This is not general CFG support.
The first descriptor has one external owned-exclusive origin; neither a marker
nor a pointer/length pair creates storage rights. Old v1/v2 owners are unchanged.
"""
from __future__ import annotations
import ast
from pathlib import Path
from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_selfhost as base
from tools.hia_selfhost_limits import MODULE_MAX_INSTRUCTIONS, MODULE_MAX_RELOCATIONS
from tools import generate_hia_scalar_module_object as v1
from tools import generate_hia_borrowed_write_module_object as prior

PROFILE = 'hia.borrowed-cfg-u64-slots.v3-linux-x86_64'
MAGIC = int.from_bytes(b'HIABORC3', 'little')
ELF_FLAGS = int.from_bytes(b'HBC3', 'little')
MBASE, IMPORTS, EXPORTS = v1.MBASE, v1.IMPORTS, v1.EXPORTS
SOURCE_PATH = Path(__file__).resolve().parents[1] / 'examples/hia_bootstrap/borrowed_cfg_module_object.hepta'
REUSED = prior.REUSED + ('read_block_name', 'discover_blocks', 'instruction_ahead')
NAMESPACE_PREFIX = b'.hia_borrowed_slots_v3.'
PUBLIC_PREFIX = b'.hia_borrowed_v3_m7_r1_e0e_p'
SECTION_NAMES = v1.SECTION_NAMES


def _replace_once(source, before, after):
    if source.count(before) != 1:
        raise ValueError('retained v2 owner changed at a finite CFG boundary')
    return source.replace(before, after, 1)


def _replace_definition(source, name, replacement):
    # Pseudo-source still contains fixed @keyword@ placeholders, so select
    # one complete top-level definition text before official AST lowering.
    needle = '\ndef ' + name + '('
    if source.count(needle) != 1:
        raise ValueError('retained definition is not unique: ' + name)
    start = source.index(needle) + 1
    end = source.find('\ndef ', start)
    if end < 0:
        end = len(source)
    return source[:start] + replacement.strip() + '\n' + source[end:]


PATCHES = (
    (r"""module_uint(s, 8) != 2""", r"""module_uint(s, 8) != 3"""),
    (r"""if t == 1 or t == 2 or t == 4 or t == 7:""", r"""if t == 1 or t == 2 or t == 4 or t == 5 or t == 7:"""),
    (r"""    if kind == 256 or kind == 260:
        return read_value_name(s, w, kind)""", r"""    if kind == 256 or kind == 260:
        return read_value_name(s, w, kind)
    if kind == 258:
        return read_block_name(s, w, 0)"""),
    (r"""and op != @int.shr.checked@:""", r"""and op != @int.shr.checked@ and op != @compare.eq@:"""),
    (r"""or (i == 0 and av != 0)""", r"""or (i == 0 and av != get(w, MBASE + 96))"""),
    (r"""if a != 0 or at != 7 or bt != 2 or t != 4:""", r"""if a != get(w, MBASE + 96) or at != 7 or bt != 2 or t != 4:"""),
    (r"""    if at != t or bt != t or t == 7:
        return fail(w, 34)""", r"""    if op == @compare.eq@:
        if at != 1 or bt != 1 or t != 5:
            return fail(w, 33)
        load_var(o, w, 0, a, 0)
        load_var(o, w, 1, b, 0)
        # CMP/SETE/MOVZX returns the exact bool used by the later branch.
        emit_bytes(o, w, 13121864, 3)
        emit_bytes(o, w, 12620815, 3)
        emit_bytes(o, w, 12629519, 3)
        return 0
    if at != t or bt != t or t == 5 or t == 7:
        return fail(w, 34)"""),
    (r"""if a != 0 or variable(w, a) != 7 or variable(w, b) != 2 or variable(w, value) != 4:""", r"""if a != get(w, MBASE + 96) or variable(w, a) != 7 or variable(w, b) != 2 or variable(w, value) != 4:"""),
)

CFG_FUNCTIONS = r"""
def module_function(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    expect(s, w, @fn@)
    separated(w)
    f = read_function_name(s, w, 1)
    adjacent(w)
    if f != get(w, 64) or f >= 128:
        return fail(w, 2)
    put(w, 72, f)
    put(w, 64, f + 1)
    fb = FBASE + f * FSTRIDE
    if get(w, 432) == 1:
        put(w, fb + 8, get(w, 80))
        put(w, fb + 40, 0)
        put(w, fb + 184, 1)
        put(w, fb + 264, 0)
    else:
        if get(w, fb + 8) != get(w, 80):
            return fail(w, 11)
    fill_range(w, 955152, 49152, 0)
    fill_range(w, VBASE, 32768, 0)
    # Three per-function reachable bits, not a new input or workspace bound.
    fill_range(w, MBASE + 104, 24, 0)
    put(w, MBASE + 104, 1)
    put(w, 480, 0)
    put(w, 88, get(w, 80))
    put(w, 96, 0)
    count = parse_params(s, w, 1)
    account_nodes(w, 7 + count * 3)
    expect(s, w, 45)
    adjacent(w)
    expect(s, w, 62)
    expect(s, w, 40)
    rt = read_type(s, w)
    expect(s, w, 41)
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
    if effects != 14 or borrowed_signature(w, fb, count, rt) != 1:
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
    if get(w, 488) == 0 or get(w, 488) > 3:
        return fail(w, 11)
    if expect(s, w, 258) != 0:
        return fail(w, 4)
    if get(w, 432) == 1:
        put(w, fb + 16, get(w, 488))
    else:
        if get(w, fb + 16) != get(w, 488):
            return fail(w, 11)
    adjacent(w)
    expect(s, w, 41)
    expect(s, w, 10)
    function_start(o, w)
    while get(w, 8) == @block@ and get(w, 40) == 0:
        cfg_block(s, o, w)
    if get(w, 96) != get(w, 488):
        return fail(w, 11)
    expect(s, w, @end@)
    expect(s, w, 10)
    return 0

def cfg_block(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    expect(s, w, @block@)
    separated(w)
    b = expect(s, w, 258)
    adjacent(w)
    if b != get(w, 96) or b >= 3 or get(w, 80) >= 1536:
        return fail(w, 11)
    if get(w, MBASE + 104 + b * 8) != 1:
        return fail(w, 43)
    put(w, 88, get(w, 80))
    put(w, 80, get(w, 80) + 1)
    bb = BBASE + get(w, 88) * BSTRIDE
    if get(w, 48) == 0:
        put(w, bb + 16, get(w, 72))
    else:
        put(w, bb, get(w, 56))
    n = parse_params(s, w, 0)
    account_nodes(w, 4 + n * 3)
    if n == 0 or n > 16:
        return fail(w, 7)
    if b == 0 and n != get(w, FBASE + get(w, 72) * FSTRIDE + 24):
        return fail(w, 9)
    if get(w, 48) == 0:
        put(w, bb + 8, n)
    else:
        if n != get(w, bb + 8):
            return fail(w, 19)
    if get(w, bb + 40) != 7:
        return fail(w, 29)
    i = 1
    while i < n:
        if get(w, bb + 40 + i * 16) != 1:
            return fail(w, 29)
        i = i + 1
    # Every block has exactly one resource formal, in slot zero. The entry
    # was checked against the function signature. Every incoming edge below
    # must transfer this same sole origin, never manufacture or alias it.
    put(w, MBASE + 96, get(w, bb + 32))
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
            cfg_edge(s, o, w)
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
            cfg_edge(s, o, w)
            if get(w, 48) == 2:
                write4(o, at, get(w, 56) - at - 4)
            cfg_edge(s, o, w)
    expect(s, w, 10)
    return 0

def cfg_edge(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    separated(w)
    b = expect(s, w, 258)
    adjacent(w)
    # Source declaration order is the explicit topological order. No edge
    # may target the current/earlier block, even if a branch is never taken.
    if b < get(w, 96) or b >= get(w, 488) or b >= 3:
        return fail(w, 18)
    fb = FBASE + get(w, 72) * FSTRIDE
    bid = get(w, fb + 8) + b
    if bid >= 1536:
        return fail(w, 18)
    bb = BBASE + bid * BSTRIDE
    n = module_arguments(s, w)
    account_nodes(w, 4 + n)
    if n == 0 or get(w, ARGS) != get(w, MBASE + 96):
        return fail(w, 29)
    i = 0
    while i < n:
        t = variable(w, get(w, ARGS + i * 8))
        if (i == 0 and t != 7) or (i != 0 and t != 1):
            return fail(w, 29)
        i = i + 1
    put(w, MBASE + 104 + b * 8, 1)
    if get(w, 432) == 0:
        if n != get(w, bb + 8) or get(w, bb + 16) != get(w, 72):
            return fail(w, 19)
        # Parallel transfer: capture every source word before replacing any
        # destination slot. The mutbuf's pointer AND length move together.
        i = 0
        while i < n:
            v = get(w, ARGS + i * 8)
            t = variable(w, v)
            if t != get(w, bb + 40 + i * 16):
                return fail(w, 20)
            copy_argument(o, w, v, i, t)
            i = i + 1
        i = 0
        while i < n:
            v = get(w, bb + 32 + i * 16)
            t = get(w, bb + 40 + i * 16)
            mem(o, w, 139, 0, 5, 0 - frame(w) + i * 16)
            store_var(o, w, v, 0)
            if t == 7:
                mem(o, w, 139, 0, 5, 0 - frame(w) + i * 16 + 8)
                store_var(o, w, v, 1)
            i = i + 1
        emit(o, w, 233)
        relocation(o, w, 2, bid)
    return 0
"""

CFG_FIXUPS = r"""
def fix_all(o:mutbuf, w:mutbuf) -> u64:
    i = 0
    at = 0
    target = 0
    kind = 0
    bb = 0
    fb = 0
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
"""

def _extended_source():
    result = prior.SOURCE
    for before, after in PATCHES:
        result = _replace_once(result, before, after)
    # The only descriptor reads in the value/store branches now use the
    # checked sole current-block resource formal, not a hard-coded SSA slot.
    if result.count('load_var(o, w, 2, 0, 1)') != 2 or result.count('load_var(o, w, 0, 0, 0)') != 2:
        raise ValueError('v2 descriptor-read inventory changed')
    result = result.replace('load_var(o, w, 2, 0, 1)', 'load_var(o, w, 2, a, 1)')
    result = result.replace('load_var(o, w, 0, 0, 0)', 'load_var(o, w, 0, a, 0)')
    result = _replace_definition(result, 'module_function', CFG_FUNCTIONS)
    result = _replace_definition(result, 'fix_all', CFG_FIXUPS)
    return result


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
        raise ValueError('duplicate or incorrect native finite CFG module entry')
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
        'module': 'borrowed_cfg_module_object', 'functions': functions})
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
        raise SystemExit('usage: python -m tools.generate_hia_borrowed_cfg_module_object [--check]')
    source = render_assembly(document())
    if sys.argv[1:]:
        if not SOURCE_PATH.is_file() or SOURCE_PATH.read_bytes() != source.encode():
            raise SystemExit('generated finite borrowed CFG module object source is stale')
    else:
        SOURCE_PATH.write_text(source)
    print(SOURCE_PATH)

if __name__ == '__main__':
    main()
