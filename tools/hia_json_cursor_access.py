"""Separate canonical-JSON cursor access candidate with a complete old fallback.

The parent is the guarded-word frontend actually selected by qualification
assembly. Only append_byte/f1 changes; byte order, alias-visible write order,
all diagnostics and admission/resource limits remain in the original program.
"""
from __future__ import annotations

import ast
import copy
from hashlib import sha256
import json
from pathlib import Path

from hepta.hia_agent_assembly import assemble_program, render_assembly
from tools.generate_hia_worker_config_json import document

ROOT = Path(__file__).resolve().parents[1]
PARENT = 'examples/hia_bootstrap/seed_front_bulk/json_canonical.hepta'
PARENT_BYTES = 113768
PARENT_SHA256 = '531e090f776f9b39a722fe64269e947672f334c0a20efeff217ae3b4fa83439d'
OUTPUT = 'examples/hia_bootstrap/seed_front_cursor/json_canonical.hepta'
TARGET = 'f1'
ORIGINAL = '''def append_byte(o:mutbuf, w:mutbuf, value:u64) -> u64:
    index = get(w, 56)
    store(o, index, value)
    put(w, 56, index + 1)
    return 0
'''
GUARD = '''if length(w) >= 64:
    index = wide_load(w, 56)
    store(o, index, value)
    wide_store(w, 56, index + 1)
    return 0
'''
STUBS = '''
def get(w:mutbuf, at:u64) -> u64:
    return 0
def put(w:mutbuf, at:u64, value:u64) -> u64:
    return 0
def wide_load(w:mutbuf, at:u64) -> u64:
    return 0
def wide_store(w:mutbuf, at:u64, value:u64) -> u64:
    return 0
'''


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def helper_source(*, guarded):
    original = ast.parse(ORIGINAL).body[0]
    current = copy.deepcopy(original)
    if guarded:
        current.body.insert(0, ast.parse(GUARD).body[0])
        require(ast.dump(ast.Module(body=current.body[1:], type_ignores=[]), include_attributes=False)
                == ast.dump(ast.Module(body=original.body, type_ignores=[]), include_attributes=False),
                'complete append_byte fallback differs')
    return ast.unparse(ast.fix_missing_locations(current)) + '\n'


def helper(*, guarded):
    raw = render_assembly(document(helper_source(guarded=guarded) + STUBS,
                                   'canonical_json_cursor_helper')).encode()
    doc = json.loads(assemble_program(raw).canonical_bytes)
    require(len(doc['functions']) == 5, 'cursor helper inventory differs')
    fn = copy.deepcopy(doc['functions'][0])
    fn['name'] = TARGET
    original_calls = {'f1': 'f20', 'f2': 'f21'}
    intrinsics = {'f3': 'load', 'f4': 'store'}
    counts = {name: 0 for name in (*original_calls, *intrinsics)}
    used = set()

    def visit(value):
        if isinstance(value, str):
            used.add(value)
        elif isinstance(value, list):
            for child in value:
                visit(child)
        elif isinstance(value, dict):
            for child in value.values():
                visit(child)

    for block in fn['blocks']:
        visit(block['term'])
        for op in block['ops']:
            visit(op['args'])
    for block in fn['blocks']:
        ops = []
        for op in block['ops']:
            if op['op'] != 'call':
                ops.append(op)
                continue
            callee = op['attrs'].get('function')
            require(set(op['attrs']) == {'function'} and callee in counts,
                    'unexpected cursor helper call')
            counts[callee] += 1
            if callee in original_calls:
                op['attrs']['function'] = original_calls[callee]
                ops.append(op)
                continue
            access = intrinsics[callee]
            require(len(op['args']) == (3 if access == 'store' else 2),
                    'cursor intrinsic arity differs')
            offset = 'canonical_cursor_' + access + '_offset'
            require(offset not in used, 'cursor intrinsic temporary collides')
            ops.append({'op': 'int.cast', 'args': [op['args'][1]],
                        'attrs': {'mode': 'wrap'}, 'out': [{'name': offset, 'type': 'usize'}]})
            if access == 'store':
                require(all(value['name'] not in used for value in op['out']),
                        'discarded cursor store value is used')
                ops.append({'op': 'buffer.store.u64.le',
                            'args': [op['args'][0], offset, op['args'][2]], 'attrs': {}, 'out': []})
            else:
                require(len(op['out']) == 1 and op['out'][0]['type'] == 'u64',
                        'cursor load result differs')
                ops.append({'op': 'buffer.load.u64.le', 'args': [op['args'][0], offset],
                            'attrs': {}, 'out': op['out']})
        block['ops'] = ops
    require(all(counts[name] == 1 for name in original_calls), 'complete cursor fallback call count differs')
    require(all(counts[name] == int(guarded) for name in intrinsics), 'cursor intrinsic count differs')
    return fn


def parent_document(*, root=ROOT):
    path = Path(root) / PARENT
    require(path.is_file() and not path.is_symlink(), 'cursor parent is not regular')
    raw = path.read_bytes()
    require(len(raw) == PARENT_BYTES and sha256(raw).hexdigest() == PARENT_SHA256,
            'complete actual guarded-word canonical source differs')
    parent = json.loads(assemble_program(raw).canonical_bytes)
    require([fn['name'] for fn in parent['functions']] == ['f' + str(i) for i in range(22)],
            'cursor parent function inventory differs')
    require(parent['functions'][1] == helper(guarded=False), 'complete original append_byte differs')
    return parent


def compose(*, root=ROOT):
    parent = parent_document(root=root)
    current = copy.deepcopy(parent)
    current['module'] = 'canonical_json_fixed_cursor'
    current['functions'][1] = helper(guarded=True)
    raw = render_assembly(current).encode()
    require(json.loads(assemble_program(raw).canonical_bytes) == current,
            'complete cursor candidate is not canonical')
    return current


def restore(current, *, root=ROOT):
    parent = parent_document(root=root)
    require(current == compose(root=root), 'complete cursor candidate differs')
    restored = copy.deepcopy(current)
    restored['module'] = parent['module']
    restored['functions'][1] = copy.deepcopy(parent['functions'][1])
    require(restored == parent, 'complete cursor parent inverse differs')
    return restored


def rendered(*, root=ROOT):
    current = compose(root=root)
    restore(current, root=root)
    return render_assembly(current).encode()


def main():
    raw = rendered()
    path = ROOT / OUTPUT
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
    print(len(raw), sha256(raw).hexdigest())


if __name__ == '__main__':
    main()
