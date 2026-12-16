"""A separate reference VM candidate for guarded fixed-header step accounting.

The existing guarded-word VMs remain the complete parents. Only tick/f37 is
replaced. Its ordinary get/put/uint sequence remains the fallback, including
the counter write before a later input-range failure. No step budget changes.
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
PROFILES = {
    'owned': {
        'parent': 'examples/hia_bootstrap/cold_reference_word/owned_reference.hepta',
        'bytes': 287942,
        'sha256': '1c02032030248239a41eda6ab26c4afcbaf6c9946829b430990d1a788dc4b1e9',
        'output': 'examples/hia_bootstrap/cold_reference_tick/owned_reference.hepta',
        'module': 'owned_reference_tick_access',
    },
    'export-30m': {
        'parent': 'examples/hia_bootstrap/cold_reference_word/cold_export_reference_vm.hepta',
        'bytes': 287951,
        'sha256': 'c19b28fbb3e895602bfdbe20debe12147fc106f816a541c9a3a883468b86e93b',
        'output': 'examples/hia_bootstrap/cold_reference_tick/cold_export_reference_vm.hepta',
        'module': 'cold_export_reference_vm_tick_access',
    },
}
TARGET = 'f37'
ORIGINAL = '''def tick(s:readbuf, w:mutbuf) -> u64:
    steps = get(w, 0) + 1
    put(w, 0, steps)
    if steps > uint(s, 8, 8):
        return 0
    return 1
'''
GUARD = '''if length(w) >= 8 and length(s) >= 16:
    steps = wide_mut(w, 0) + 1
    wide_store(w, 0, steps)
    if steps > wide_read(s, 8):
        return 0
    return 1
'''
STUBS = '''
def get(w:mutbuf, at:u64) -> u64:
    return 0
def put(w:mutbuf, at:u64, value:u64) -> u64:
    return 0
def uint(s:readbuf, at:u64, size:u64) -> u64:
    return 0
def wide_mut(w:mutbuf, at:u64) -> u64:
    return 0
def wide_store(w:mutbuf, at:u64, value:u64) -> u64:
    return 0
def wide_read(s:readbuf, at:u64) -> u64:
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
                'complete tick fallback differs')
    return ast.unparse(ast.fix_missing_locations(current)) + '\n'


def helper(*, guarded):
    raw = render_assembly(document(helper_source(guarded=guarded) + STUBS,
                                   'reference_tick_access_helper')).encode()
    doc = json.loads(assemble_program(raw).canonical_bytes)
    require(len(doc['functions']) == 7, 'tick helper stub inventory differs')
    fn = copy.deepcopy(doc['functions'][0])
    fn['name'] = TARGET
    original_calls = {'f1': 'f82', 'f2': 'f84', 'f3': 'f81'}
    intrinsics = {'f4': ('load', 'mut'), 'f5': ('store', 'write'), 'f6': ('load', 'read')}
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
                    'unexpected tick helper call')
            counts[callee] += 1
            if callee in original_calls:
                op['attrs']['function'] = original_calls[callee]
                ops.append(op)
                continue
            access, label = intrinsics[callee]
            require(len(op['args']) == (3 if access == 'store' else 2),
                    'tick intrinsic arity differs')
            offset = 'reference_tick_' + label + '_offset'
            require(offset not in used, 'tick intrinsic temporary collides')
            ops.append({'op': 'int.cast', 'args': [op['args'][1]],
                        'attrs': {'mode': 'wrap'}, 'out': [{'name': offset, 'type': 'usize'}]})
            if access == 'store':
                require(all(value['name'] not in used for value in op['out']),
                        'discarded tick store value is used')
                ops.append({'op': 'buffer.store.u64.le',
                            'args': [op['args'][0], offset, op['args'][2]], 'attrs': {}, 'out': []})
            else:
                require(len(op['out']) == 1 and op['out'][0]['type'] == 'u64',
                        'tick load result differs')
                ops.append({'op': 'buffer.load.u64.le',
                            'args': [op['args'][0], offset], 'attrs': {}, 'out': op['out']})
        block['ops'] = ops
    require(all(counts[name] == 1 for name in original_calls), 'complete tick fallback call inventory differs')
    require(all(counts[name] == int(guarded) for name in intrinsics), 'tick intrinsic inventory differs')
    return fn


def parent_document(profile, *, root=ROOT):
    require(profile in PROFILES, 'unknown tick reference profile')
    spec = PROFILES[profile]
    path = Path(root) / spec['parent']
    require(path.is_file() and not path.is_symlink(), 'tick parent is not regular')
    raw = path.read_bytes()
    require(len(raw) == spec['bytes'] and sha256(raw).hexdigest() == spec['sha256'],
            'complete guarded-word parent source differs')
    parent = json.loads(assemble_program(raw).canonical_bytes)
    require([fn['name'] for fn in parent['functions']] == ['f' + str(i) for i in range(86)],
            'tick parent function inventory differs')
    require(parent['functions'][37] == helper(guarded=False), 'complete original tick function differs')
    return parent


def compose(profile, *, root=ROOT):
    parent = parent_document(profile, root=root)
    current = copy.deepcopy(parent)
    current['module'] = PROFILES[profile]['module']
    current['functions'][37] = helper(guarded=True)
    raw = render_assembly(current).encode()
    require(json.loads(assemble_program(raw).canonical_bytes) == current,
            'complete tick reference profile is not canonical')
    return current


def restore(current, profile, *, root=ROOT):
    parent = parent_document(profile, root=root)
    require(current == compose(profile, root=root), 'complete tick candidate differs')
    restored = copy.deepcopy(current)
    restored['module'] = parent['module']
    restored['functions'][37] = copy.deepcopy(parent['functions'][37])
    require(restored == parent, 'complete tick parent inverse differs')
    return restored


def rendered(profile, *, root=ROOT):
    current = compose(profile, root=root)
    restore(current, profile, root=root)
    return render_assembly(current).encode()


def main():
    for profile, spec in PROFILES.items():
        raw = rendered(profile)
        path = ROOT / spec['output']
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        print(profile, len(raw), sha256(raw).hexdigest(), flush=True)


if __name__ == '__main__':
    main()
