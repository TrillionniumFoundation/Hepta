"""Independent full-data peer for Root's fixed inline source; no project imports."""
from pathlib import Path
import ast
import copy
import hashlib
import json
import os
import stat
import time
import traceback

P = Path('/tmp/hia-private-header-inline-core-002')
OUT = Path('/tmp/hia-generic-budgeted-core-001/inline-source-peer-v1')


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def wire(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()


def stamp(s):
    return [s.st_dev, s.st_ino, s.st_mode, s.st_nlink, s.st_uid, s.st_gid,
            s.st_size, s.st_mtime_ns, s.st_ctime_ns]


def capture(path):
    before = path.lstat()
    assert stat.S_ISREG(before.st_mode) and before.st_nlink == 1
    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
    try:
        assert stamp(os.fstat(fd)) == stamp(before)
        pieces = []
        while True:
            b = os.read(fd, 65536)
            if not b:
                break
            pieces.append(b)
        after = os.fstat(fd)
    finally:
        os.close(fd)
    raw = b''.join(pieces)
    assert stamp(before) == stamp(after) == stamp(path.lstat())
    assert len(raw) == before.st_size
    return raw, {'pin': pin(raw), 'physical': stamp(after), 'mode': stat.S_IMODE(after.st_mode)}


def main():
    OUT.mkdir(mode=0o700)
    started = time.monotonic_ns()
    result = {'schema': 'hepta.audit.independent-inline-source-peer.v1', 'status': 'FAIL',
              'project_imports': 0, 'native_calls': 0, 'source_data_operations_repeated': 0,
              'finite_budget_equivalence_proved': False, 'machine_code_qualified': False}
    records, raws = {}, {}

    def read(path):
        path = Path(path)
        raw, observed = capture(path)
        name = str(path)
        if name in records:
            assert observed == records[name] and raw == raws[name]
        records[name], raws[name] = observed, raw
        return raw

    try:
        public = json.loads(read(P / 'PUBLIC_SOURCE.json'))
        assert public['commit'] == '943c2b5ff362d50d2bf13260279776fe5ef10884'
        assert public['parent'] == 'd451e62cab847b6ef90e19644303652c935d8148'
        for row in public['new_files']:
            raw = read(P / 'source' / row['path'])
            assert len(raw) == row['bytes'] and pin(raw)['git_blob'] == row['git_blob']
        author = read(P / 'source/tools/generate_hia_private_header_inline_core.py')
        assert pin(author)['git_blob'] == '533af5afa5b5d90107fb2c0eab90523904c93d75'
        ast.parse(author)
        observer = read(P / 'observe_source_data.py')
        literals = {node.targets[0].id: ast.literal_eval(node.value)
                    for node in ast.parse(observer).body
                    if isinstance(node, ast.Assign) and len(node.targets) == 1
                    and isinstance(node.targets[0], ast.Name) and node.targets[0].id == 'INPUTS'}
        config_raw = read(P / 'SOURCE_DATA_INPUTS.json')
        assert pin(config_raw) == literals['INPUTS']
        config = json.loads(config_raw)
        original_result = read(P / 'source-data-attempt001/RESULT.json')
        r = json.loads(original_result)
        assert r['passed'] is True and r['before'] == r['after'] and r['all_inputs_unchanged'] is True
        assert r['native_component_calls'] == r['vm_calls'] == r['external_assembler_calls'] == 0
        assert r['forbidden_events'] == r['unexpected_project_files'] == []
        assert r['elapsed_ns'] < 180 * 10**9
        assert r['source_profile'] == 'hepta.hia.private-header-inline-core.v1'
        assert len(config['inputs']) == 169 and len(r['before']) == 171
        for row in config['inputs']:
            raw = read(row['path'])
            assert pin(raw) == row['pin'] == r['before'][row['path']]['pin']
            assert records[row['path']]['mode'] == row['mode']
        allowed = {row['path'] for row in config['inputs']}
        assert set(r['loaded_project_files']) <= allowed
        sequence = ['generate', 'check', 'hia-requests', 'hia-requests-check',
                    'core-requests', 'core-requests-check']
        assert [call['name'] for call in r['calls']] == sequence
        for call in r['calls']:
            assert call['returncode'] == 0
            for stream in ('stdout', 'stderr'):
                raw = read(P / 'source-data-attempt001' / (call['name'] + '.' + stream))
                assert pin(raw) == call[stream]
                if stream == 'stderr':
                    assert raw == b''
        for name, expected in r['products'].items():
            assert pin(read(P / 'source-data-attempt001' / name)) == expected
        parent_raw = read(P / 'inputs/PARENT.core.json')
        current_raw = read(P / 'source/examples/hia_bootstrap/selfhost_private_header_inline.core.json')
        assert pin(parent_raw)['git_blob'] == '4411ae7de7fb94ac192cdb5e07f388fd7016caa5'
        assert pin(current_raw)['git_blob'] == '3a92fbde255f8a07550def4182fa8688cd6945d2'
        parent, current = json.loads(parent_raw), json.loads(current_raw)
        assert wire(parent) == parent_raw and wire(current) == current_raw
        assert [f['name'] for f in parent['functions']] == ['f' + str(i) for i in range(128)]
        assert [f['name'] for f in current['functions']] == ['f' + str(i) for i in range(128)]
        helper = parent['functions'][127]
        assert helper == current['functions'][127]
        assert helper['params'] == [{'name': 'v0', 'type': 'mutbuf'}, {'name': 'v1', 'type': 'u64'}]
        assert helper['returns'] == ['u64'] and helper['effects'] == ['read', 'write', 'trap']
        assert len(helper['blocks']) == 1 and helper['blocks'][0]['term'] == {'op': 'ret', 'values': ['v5']}
        body = helper['blocks'][0]['ops']
        assert [op['op'] for op in body] == ['int.cast', 'buffer.load.u64.le', 'const', 'bit.and']
        rebuilt = copy.deepcopy(parent)
        replacements = []
        for fi, (old_function, new_function) in enumerate(zip(parent['functions'], current['functions'], strict=True)):
            assert {k: v for k, v in old_function.items() if k != 'blocks'} == {k: v for k, v in new_function.items() if k != 'blocks'}
            assert len(old_function['blocks']) == len(new_function['blocks'])
            occupied = {p['name'] for b in old_function['blocks'] for p in
                        [*b['params'], *(o for op in b['ops'] for o in op['out'])]}
            occupied.update(p['name'] for p in old_function['params'])
            for bi, (old_block, new_block) in enumerate(zip(old_function['blocks'], new_function['blocks'], strict=True)):
                assert {k: v for k, v in old_block.items() if k != 'ops'} == {k: v for k, v in new_block.items() if k != 'ops'}
                cursor, changed_ops = 0, []
                for oi, original in enumerate(old_block['ops']):
                    if original['op'] == 'call' and original['attrs'].get('function') == 'f127':
                        assert original['attrs'] == {'function': 'f127'}
                        assert len(original['args']) == 2 and len(original['out']) == 1
                        selected = new_block['ops'][cursor:cursor + 4]
                        assert len(selected) == 4
                        fresh = [op['out'][0]['name'] for op in selected[:3]]
                        assert len(set(fresh)) == 3 and not set(fresh).intersection(occupied)
                        occupied.update(fresh)
                        mapping = {'v0': original['args'][0], 'v1': original['args'][1],
                                   'v2': fresh[0], 'v3': fresh[1], 'v4': fresh[2],
                                   'v5': original['out'][0]['name']}
                        actual = copy.deepcopy(body)
                        for op in actual:
                            op['args'] = [mapping[name] for name in op['args']]
                            for output in op['out']:
                                output['name'] = mapping[output['name']]
                        assert actual == selected
                        changed_ops.extend(actual)
                        replacements.append({'function': old_function['name'], 'block': old_block['id'],
                                             'old_index': oi, 'new_index': cursor,
                                             'original': original, 'replacement': selected})
                        cursor += 4
                    else:
                        assert new_block['ops'][cursor] == original
                        changed_ops.append(copy.deepcopy(original))
                        cursor += 1
                assert cursor == len(new_block['ops'])
                rebuilt['functions'][fi]['blocks'][bi]['ops'] = changed_ops
        assert len(replacements) == 179 and rebuilt == current and wire(rebuilt) == current_raw
        inverse = copy.deepcopy(current)
        by_name = {f['name']: f for f in inverse['functions']}
        for edit in reversed(replacements):
            block = next(b for b in by_name[edit['function']]['blocks'] if b['id'] == edit['block'])
            at = edit['new_index']
            assert block['ops'][at:at + 4] == edit['replacement']
            block['ops'][at:at + 4] = [edit['original']]
        assert wire(inverse) == parent_raw
        assert sum(len(b['ops']) for f in current['functions'] for b in f['blocks']) == 8724
        relation = json.loads(read(P / 'source-data-attempt001/INLINE_RELATION.json'))
        assert relation['edits'] == replacements
        requests = json.loads(read(P / 'source-data-attempt001/hia-requests/requests.json'))
        core_requests = json.loads(read(P / 'source-data-attempt001/core-requests/requests.json'))
        projection = json.loads(read(P / 'source-data-attempt001/hia-requests/projection.json'))
        partition = json.loads(read(P / 'source/examples/hia_bootstrap/selfhost_private_header_inline.partition.json'))
        assert requests['module_requests'] == core_requests['module_requests']
        assert projection['partition'] == partition and partition['scope'] == 'whole-program' and partition['root'] is None
        assert requests['whole_core_admitted'] and requests['all_source_functions_projected_once']
        assert requests['native_abi_qualified'] is requests['object_emitted'] is requests['target_executed'] is False
        assert requests['limits'] == {'function_blocks': 256, 'module_blocks': 1536,
                                      'module_functions_and_imports': 128,
                                      'module_ordinary_operations': 8192, 'modules': 64}
        assert not projection['omitted_function_indices'] and projection['whole_program_coverage']
        function_map = {f['name']: f for f in current['functions']}
        owners = {name: m['name'] for m in partition['modules'] for name in m['functions']}
        assert len(owners) == 128 and set(owners) == set(function_map)
        module_rows = []
        external_edges = []
        for request, module in zip(requests['module_requests'], partition['modules'], strict=True):
            names = module['functions']
            defined = [function_map[name] for name in names]
            assert request['json_input']['core']['functions'] == defined
            assert request['source_function_indices'] == [int(name[1:]) for name in names]
            calls = [op['attrs']['function'] for f in defined for b in f['blocks'] for op in b['ops'] if op['op'] == 'call']
            imported = sorted(set(calls) - set(names), key=lambda name: int(name[1:]))
            expected_imports = []
            for name in imported:
                target = function_map[name]
                expected_imports.append({'alias': name, 'symbol': name, 'module': owners[name],
                    'params': [p['type'] for p in target['params']], 'returns': target['returns'], 'effects': target['effects']})
            assert request['json_input']['imports'] == expected_imports
            external_edges.extend((module['name'], owners[name]) for name in imported)
            blocks = sum(len(f['blocks']) for f in defined)
            operations = sum(len(b['ops']) for f in defined for b in f['blocks'])
            max_blocks = max(len(f['blocks']) for f in defined)
            max_values = max(len({p['name'] for b in f['blocks'] for p in
                                 [*b['params'], *(out for op in b['ops'] for out in op['out'])]}) for f in defined)
            assert len(names) + len(imported) <= 128 and blocks <= 1536 and operations <= 8192
            assert max_blocks <= 256 and max_values <= 2048
            module_rows.append({'module': module['name'], 'definitions': len(names), 'imports': len(imported),
                                'blocks': blocks, 'ordinary_operations': operations,
                                'maximum_function_blocks': max_blocks, 'maximum_allocated_values': max_values,
                                'external_call_sites': sum(name in imported for name in calls)})
        assert [row['ordinary_operations'] for row in module_rows] == [4917, 3807]
        assert [row['imports'] for row in module_rows] == [52, 0]
        assert set(external_edges) == {('compiler_core_frontend', 'compiler_core_helpers')}
        after = {name: capture(Path(name))[1] for name in records}
        assert after == records
        result.update(status='SOURCE_AND_COMPLETE_DATA_PEER_PASS',
                      actual_source_commit=public['commit'], author=pin(author),
                      original_result=pin(original_result), original_elapsed_ns=r['elapsed_ns'],
                      actual_fixed_input_rows=len(config['inputs']), original_physical_before_after_equal=True,
                      complete_files_read=len(records), complete_bytes_read=sum(row['pin']['bytes'] for row in records.values()),
                      all_peer_inputs_physically_unchanged=True, full_parent=pin(parent_raw), full_current=pin(current_raw),
                      complete_forward_and_inverse_byte_equal=True, replacements=len(replacements),
                      all_function_metadata_and_CFG_edges_preserved=True, helper_retained=True,
                      modules=module_rows, module_dependency_edges=[list(x) for x in sorted(set(external_edges))],
                      next_native_component_calls_not_run=True)
    except BaseException as error:
        result['error'] = {'type': type(error).__name__, 'message': str(error), 'traceback': traceback.format_exc()}
    finally:
        result['elapsed_ns'] = time.monotonic_ns() - started
        (OUT / 'FILES.json').write_bytes((json.dumps(records, sort_keys=True, indent=2) + '\n').encode())
        (OUT / 'READBACK.json').write_bytes((json.dumps(result, sort_keys=True, indent=2) + '\n').encode())
        print(json.dumps(result, sort_keys=True))
    return 0 if result['status'] == 'SOURCE_AND_COMPLETE_DATA_PEER_PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
