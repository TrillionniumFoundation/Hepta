"""Unregistered v2 object adapter for the unchanged full selfhost source.

This successor reuses the frozen v1 container and selected original CFG/resource
kernel. It adds u32 results, bool parameters, buffer.fill_range, and the original
checked direct-self-tail transfer. It does not register an owner or change the
v1 frontend, linker, public descriptor, or owned-memory observer.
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
from tools import generate_hia_resource_module_object as v1
from tools import generate_hia_selfhost as base
from tools.hia_module_kernel_sources import SHARED_SEMANTICS, select_sources

PROFILE = 'hia.resource-module-kernel.v2-linux-x86_64'
MAGIC_BYTES = b'HIARSC02'
MAGIC = int.from_bytes(MAGIC_BYTES, 'little')
ELF_FLAGS = int.from_bytes(b'HRK2', 'little')
NAMESPACE_PREFIX = b'.hia_resource_kernel_v2.'
PUBLIC_PREFIX = b'.hia_resource_entry_v2.p'
SOURCE_PATH = ROOT / 'examples/hia_bootstrap/resource_module_object_v2.hepta'
LIMITS = dict(v1.LIMITS)
PARAMETER_CODES = (1, 5, 6, 7)
RESULT_CODES = (1, 3)
REUSED_BULK = ('bulk_range_guard', 'bulk_buffer', 'operation_dispatch')


def _once(source: str, before: str, after: str) -> str:
    if source.count(before) != 1:
        raise ValueError('frozen resource kernel boundary changed')
    return source.replace(before, after, 1)


def _raw_definition(source: str, name: str) -> str:
    """Locate one fixed macro-template declaration without evaluating it."""
    matches = list(re.finditer(r'^def ' + re.escape(name) + r'\(', source, re.MULTILINE))
    if len(matches) != 1:
        raise ValueError('missing or duplicate frozen definition: ' + name)
    start = matches[0].start()
    following = re.search(r'^def ', source[start + 1:], re.MULTILINE)
    end = len(source) if following is None else start + 1 + following.start()
    return source[start:end].rstrip() + '\n'


def _definition(source: str, name: str) -> str:
    nodes = [node for node in ast.parse(source).body
             if isinstance(node, ast.FunctionDef) and node.name == name]
    if len(nodes) != 1:
        raise ValueError('missing or duplicate original definition: ' + name)
    text = ast.get_source_segment(source, nodes[0])
    if text is None:
        raise ValueError('missing complete original definition')
    return text + '\n'


def _replace_definition(source: str, name: str, replacement: str) -> str:
    return _once(source, _raw_definition(source, name), replacement)


def _expand(source: str) -> str:
    source = source.replace('NAMESPACE_PREFIX_SIZE', str(len(NAMESPACE_PREFIX)))
    source = source.replace('NAMESPACE_PREFIX_EMIT', v1.scalar._emissions(NAMESPACE_PREFIX))
    source = source.replace('PUBLIC_PREFIX_SIZE', str(len(PUBLIC_PREFIX)))
    source = source.replace('PUBLIC_PREFIX_EMIT', v1.scalar._emissions(PUBLIC_PREFIX))
    values = {'MAGIC': MAGIC, 'ELF_FLAGS': ELF_FLAGS}
    source = re.sub(r'\b(MAGIC|ELF_FLAGS)\b',
                    lambda match: str(values[match.group()]), source)
    return v1._expand(source)


def retained_tail_transfer() -> str:
    """The original full staging-to-entry branch, with its original field reads.

    The surrounding v2 call adapter establishes the same argument/type/effect
    conditions and first stages every 16-byte slot using original copy_argument.
    This branch keeps the frame and result pointer and performs no native call.
    """
    original = _definition(base.source_program(), 'instruction')
    start = ('                if x == byte(w, 72):\n'
             '                    # All arguments were staged before overwriting any entry\n')
    stop = ('                else:\n'
            '                    mem(o, w, 141, 7, 5, 0 - frame(w))\n')
    if original.count(start) != 1 or original.count(stop) != 1:
        raise ValueError('original checked-tail transfer boundary changed')
    at = original.index(start)
    end = original.index(stop, at)
    return original[at:end]


def module_template() -> str:
    source = v1._module_template()
    source = _once(source, 'module_uint(s, 8) != 1', 'module_uint(s, 8) != 2')
    source = _once(source, 'if count > 16 or result != 1:',
                   'if count > 16 or (result != 1 and result != 3):')
    # Keep the one-result type row consistent with the actual imported type.
    source = _once(source, '        put(w, fb + 184, 1)\n        j = 0\n',
                   '        put(w, fb + 184, 1)\n        put(w, fb + 192, result)\n        j = 0\n')
    return source


def adapter_source() -> str:
    source = v1.ADAPTER
    source = _once(source, 'if t == 1 or t == 2 or t == 4 or t == 5 or t == 6 or t == 7:',
                   'if t == 1 or t == 2 or t == 3 or t == 4 or t == 5 or t == 6 or t == 7:')
    source = _once(source, 'if count > 16 or result != 1:',
                   'if count > 16 or (result != 1 and result != 3):')
    source = _once(source, 'if t != 1 and t != 6 and t != 7:',
                   'if t != 1 and t != 5 and t != 6 and t != 7:')
    source = _once(source, '        put(w, fb + 192, 1)\n', '')
    source = _once(source, '        put(w, fb + 32, rt)\n',
                   '        put(w, fb + 32, rt)\n        put(w, fb + 192, rt)\n')
    source = _once(source, '# No return_loans suffix: only one scalar u64 result is admitted.',
                   '# No return_loans suffix: exactly one u64 or u32 result is admitted.')
    # Bool is required for internal f110 and HIA-to-HIA typed calls. The
    # two-pointer public ABI has no argument canonicalizer: keep public bool
    # entries refused until an independent owner establishes exact 0/1 values.
    source = _once(source,
        '        if module_signature(w, fb, get(w, fb + 24), get(w, fb + 32)) != 1:\n'
        '            return fail(w, 68)\n',
        '        if module_signature(w, fb, get(w, fb + 24), get(w, fb + 32)) != 1:\n'
        '            return fail(w, 68)\n'
        '        j = 0\n'
        '        while j < get(w, fb + 24):\n'
        '            if get(w, fb + 48 + j * 8) == 5:\n'
        '                return fail(w, 68)\n'
        '            j = j + 1\n')
    instruction = _raw_definition(source, 'instruction')
    instruction = _once(instruction, 'and op != @buffer.store@:\n',
                        'and op != @buffer.store@ and op != @buffer.fill_range@:\n')
    instruction = _once(instruction,
        '    if (t == 0 and op != @buffer.store@) or (t != 0 and op == @buffer.store@):\n',
        '    if (t == 0 and op != @buffer.store@ and op != @buffer.fill_range@) or (t != 0 and (op == @buffer.store@ or op == @buffer.fill_range@)):\n')
    instruction = _once(instruction,
        '                # Intraprocedural backedges are supported; call recursion is\n'
        '                # not. The original ten-function target is an acyclic graph.\n'
        '                if x >= get(w, 1024) or x == get(w, 72):\n'
        '                    return fail(w, 23)\n',
        '                if x >= get(w, 1024):\n'
        '                    return fail(w, 23)\n'
        '                # Only direct self calls followed by ret of this exact SSA\n'
        '                # result are lowered below; non-self cycles remain rejected.\n'
        '                if x == get(w, 72):\n'
        '                    put(w, 256, v + 1)\n')
    instruction = _once(instruction,
        '                if get(w, 48) == 0:\n'
        '                    store(w, CBASE + get(w, 72) * 128 + x, 1)\n',
        '                if get(w, 48) == 0 and x != get(w, 72):\n'
        '                    store(w, CBASE + get(w, 72) * 128 + x, 1)\n')
    ordinary_call = (
        '                mem(o, w, 141, 7, 5, 0 - frame(w))\n'
        '                mem(o, w, 141, 6, 5, 0 - frame(w) + 512)\n'
        '                emit(o, w, 232)\n'
        '                relocation(o, w, 1, x)\n'
        '                mem(o, w, 139, 0, 5, 0 - frame(w) + 512)\n'
        '                normalize(o, w, t)\n')
    instruction = _once(instruction, ordinary_call,
        retained_tail_transfer() + '                else:\n'
        + ''.join('    ' + line if line.strip() else line
                  for line in ordinary_call.splitlines(keepends=True)))
    instruction = _once(instruction,
        '                operation(o, w, op, n, a, b, at, bt, t)\n',
        '                operation_dispatch(o, w, op, n, a, b, at, bt, t)\n')
    instruction = _once(instruction, '        store_var(o, w, v, 0)\n',
                        '        if get(w, 256) == 0:\n            store_var(o, w, v, 0)\n')
    instruction = _once(instruction, '    expect(s, w, 10)\n    return 0\n',
        '    expect(s, w, 10)\n'
        '    if get(w, 256) != 0 and get(w, 8) != @ret@:\n'
        '        return fail(w, 59)\n'
        '    return 0\n')
    source = _replace_definition(source, 'instruction', instruction)
    result = _raw_definition(source, 'return_results')
    result = _once(result, '    if variable(w, v) != 1:\n',
                   '    if variable(w, v) != get(w, FBASE + get(w, 72) * FSTRIDE + 32):\n')
    result = _once(result,
        '    load_var(o, w, 0, v, 0)\n'
        '    mem(o, w, 139, 2, 5, 18446744073709551608)\n'
        '    mem(o, w, 137, 0, 2, 0)\n'
        '    emit(o, w, 201)\n'
        '    emit(o, w, 195)\n',
        '    if get(w, 256) != 0:\n'
        '        if v + 1 != get(w, 256):\n'
        '            return fail(w, 59)\n'
        '    else:\n'
        '        load_var(o, w, 0, v, 0)\n'
        '        mem(o, w, 139, 2, 5, 18446744073709551608)\n'
        '        mem(o, w, 137, 0, 2, 0)\n'
        '        emit(o, w, 201)\n'
        '        emit(o, w, 195)\n')
    return _replace_definition(source, 'return_results', result)


def source_selection():
    original = base.source_program()
    selection = select_sources(original, _expand(module_template()),
                               _expand(adapter_source()))
    definitions = {name: (origin, text) for name, origin, text, _ in selection.definitions}
    for name in (*SHARED_SEMANTICS, *REUSED_BULK):
        if definitions.get(name) != ('kernel', _definition(original, name)):
            raise ValueError('original semantic source changed: ' + name)
    return selection


def source_program() -> str:
    return source_selection().source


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
    actual = v1.capacity(result)
    if any(actual[name] > LIMITS[name] for name in actual):
        raise ValueError('resource v2 producer exceeds unchanged capacities: '
                         + json.dumps(actual, sort_keys=True))
    return result


def main() -> None:
    if sys.argv[1:] not in ([], ['--check']):
        raise SystemExit('usage: python -I -B tools/generate_hia_resource_module_object_v2.py [--check]')
    doc = document()
    raw = render_assembly(doc).encode()
    if len(raw) > LIMITS['source_bytes']:
        raise ValueError('generated assembly exceeds unchanged source capacity')
    if sys.argv[1:]:
        if not SOURCE_PATH.is_file() or SOURCE_PATH.read_bytes() != raw:
            raise SystemExit('generated resource module v2 source is stale')
    else:
        SOURCE_PATH.parent.mkdir(parents=True, exist_ok=True)
        SOURCE_PATH.write_bytes(raw)
    print(json.dumps({'profile': PROFILE, 'bytes': len(raw),
                      'sha256': sha256(raw).hexdigest(), 'capacity': v1.capacity(doc)},
                     sort_keys=True))


if __name__ == '__main__':
    main()
