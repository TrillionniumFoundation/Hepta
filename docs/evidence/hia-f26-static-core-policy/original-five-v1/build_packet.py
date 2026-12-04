"""Build the exact original-five request from actual F26 source bytes and Git commit data."""
import ast
import base64
import hashlib
import json
from pathlib import Path
import struct
import zlib
import yaml

ROOT = Path(__file__).resolve().parent
ACTUAL = ROOT.parent / 'f26-core-static-policy-v1/complete-artifact/files'
HEAD = '3e09c2e943706e049a8bfdc65a85aaa705ce9e6b'
TREE = 'a1e9a0546f6a5a4c5932a4d1535f991f50087266'
PARENT = '524da27dc40a5f88911699710be27be7696259ab'
PARENT_TREE = '298381dd3d654ec436f9527eabde6d0d75fcec6b'
BASE = '/home/qian-qi/HeptaRuntimeTasks/hia-f26-core-package-a0c846c577cc-v1'


def identity(kind, raw):
    return hashlib.sha1(kind.encode() + b' ' + str(len(raw)).encode() + bytes([0]) + raw).hexdigest()


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(), 'git_blob': identity('blob', raw)}


def encode_json(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()


def save(name, raw):
    with (ROOT / name).open('xb') as stream:
        stream.write(raw)
    return pin(raw)


def trees(rows):
    top = {}
    for row in rows:
        node = top
        parts = row['path'].split('/')
        assert parts and all(part not in ('', '.', '..') for part in parts)
        assert row['mode'] in ('100644', '100755')
        for part in parts[:-1]:
            node = node.setdefault(part, {})
        assert parts[-1] not in node
        node[parts[-1]] = (row['mode'], row['git_blob'])
    objects = {}
    def encode(node):
        pairs = []
        for name, value in node.items():
            mode, oid = ('40000', encode(value)) if isinstance(value, dict) else value
            key = name.encode() + (b'/' if mode == '40000' else b'')
            pairs.append((key, mode.encode() + b' ' + name.encode() + bytes([0]) + bytes.fromhex(oid)))
        raw = b''.join(body for _, body in sorted(pairs))
        oid = identity('tree', raw)
        if oid in objects:
            assert objects[oid] == raw
        objects[oid] = raw
        return oid
    return encode(top), objects


def pack_header(kind, size):
    value = (kind << 4) | (size & 15)
    size >>= 4
    result = bytearray()
    while size:
        result.append(value | 128)
        value = size & 127
        size >>= 7
    result.append(value)
    return result


def main():
    before_raw, after_raw = ((ACTUAL / name).read_bytes() for name in ('source-before.json', 'source-after.json'))
    assert pin(before_raw)['sha256'] == 'c41992ac776305887710206c40154f602e015535aac9816d55e461a9bef52e7e'
    assert pin(after_raw)['sha256'] == '5a7cd5c6b32d16e7bd9c8114747d155d4f1da852969754dba1631d475f8121cd'
    before, after = json.loads(before_raw), json.loads(after_raw)
    assert before_raw == (ROOT.parent / 'f25-cold-policy-history-v1/complete-artifact/files/source-after.json').read_bytes()
    assert len(before) == 8600 and len(after) == 8602
    assert sum(row['bytes'] for row in before) == 563857282
    assert sum(row['bytes'] for row in after) == 563875787
    old_tree, old_objects = trees(before)
    new_tree, new_objects = trees(after)
    assert old_tree == PARENT_TREE and new_tree == TREE
    packet = json.loads((ACTUAL / 'candidate-source-changes.json').read_bytes())
    b, a = ({row['path']: row for row in rows} for rows in (before, after))
    changed = {name for name in a if a[name] != b.get(name)}
    assert set(b) <= set(a) and len(changed) == 6
    assert len(packet['changed']) == 6 and {row['path'] for row in packet['changed']} == changed
    changes = []
    for row in packet['changed']:
        name = row['path']
        raw = base64.b64decode(row['after_base64'], validate=True)
        assert row['after'] == a[name] and pin(raw) == {k: a[name][k] for k in ('bytes', 'sha256', 'git_blob')}
        if row['before'] is not None:
            previous = base64.b64decode(row['before_base64'], validate=True)
            assert row['before'] == b[name] and pin(previous) == {k: b[name][k] for k in ('bytes', 'sha256', 'git_blob')}
        else:
            assert name not in b and row['before_base64'] is None
        changes.append({'path': name, 'mode': a[name]['mode'], 'type': 'blob', 'sha': a[name]['git_blob']})
    commit_api = json.loads((ROOT / 'f26-commit-api.json').read_bytes())
    assert commit_api['sha'] == HEAD and commit_api['tree']['sha'] == TREE
    assert [row['sha'] for row in commit_api['parents']] == [PARENT]
    commit_raw = (ROOT / 'f26-commit.raw').read_bytes()
    assert identity('commit', commit_raw) == HEAD
    assert commit_raw.startswith(('tree ' + TREE + '\nparent ' + PARENT + '\n').encode())
    objects = [('tree', oid, raw) for oid, raw in sorted(new_objects.items()) if oid not in old_objects]
    objects.append(('commit', HEAD, commit_raw))
    pack = bytearray(b'PACK' + struct.pack('>II', 2, len(objects)))
    for kind, oid, raw in objects:
        assert identity(kind, raw) == oid
        pack.extend(pack_header({'commit': 1, 'tree': 2}[kind], len(raw)))
        pack.extend(zlib.compress(raw))
    pack.extend(hashlib.sha1(pack).digest())
    cursor = 12
    reconstructed = []
    for _ in objects:
        first = pack[cursor]; cursor += 1
        kind, size, shift, current = (first >> 4) & 7, first & 15, 4, first
        while current & 128:
            current = pack[cursor]; cursor += 1
            size |= (current & 127) << shift; shift += 7
        decoder = zlib.decompressobj()
        remaining = bytes(pack[cursor:-20]); decoded = decoder.decompress(remaining)
        assert decoder.eof and len(decoded) == size
        cursor += len(remaining) - len(decoder.unused_data)
        tag = {1: 'commit', 2: 'tree'}[kind]
        reconstructed.append((tag, identity(tag, decoded), decoded))
    assert cursor == len(pack) - 20 and reconstructed == objects
    assert hashlib.sha1(pack[:-20]).digest() == pack[-20:]
    driver, prepare = ((ROOT / name).read_bytes() for name in ('run_original_five.py', 'prepare_f26.py'))
    assert pin(driver)['git_blob'] == '3970fa203bac4059d36332f4923355300cd7c254'
    assert pin(prepare)['git_blob'] == '689b7360fdfa97b907cd66f1006d0a1b59a2f753'
    parsed = ast.parse(driver)
    spec = ast.literal_eval(next(n.value for n in parsed.body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'SPEC' for t in n.targets)))
    workflow_raw = (ROOT / 'reference-hia-core.yml').read_bytes()
    assert pin(workflow_raw)['git_blob'] == spec['workflow_git_blob'] == 'd8c89453f4f81244c5442abefa0b51c0145e7cd8'
    assert pin(workflow_raw)['sha256'] == spec['workflow_sha256']
    native_steps = yaml.safe_load(workflow_raw)['jobs']['native']['steps']
    for row in spec['rows']:
        original = native_steps[row['yaml_step_zero_based']]
        assert original.get('name') in (None, row['name']) and original['run'] == row['script']
        assert hashlib.sha256(original['run'].encode()).hexdigest() == row['script_sha256']
        assert original.get('timeout-minutes') == row['step_timeout_minutes']
    assert [r['ci_step'] for r in spec['rows']] == [7, 8, 9, 10, 11]
    materialization = {'schema': 'hepta.f26.original-five.materialization-input.v1',
        'head': HEAD, 'tree': TREE, 'parent': PARENT, 'changes': changes,
        'pack_base64': base64.b64encode(pack).decode(), 'pack_sha256': hashlib.sha256(pack).hexdigest(),
        'commit_raw_sha256': hashlib.sha256(commit_raw).hexdigest(),
        'driver': driver.decode(), 'driver_sha256': hashlib.sha256(driver).hexdigest(),
        'source_blob_method': 'All six exact files read from this completed native author worktree, fully pinned, then git hash-object --stdin; source blobs are not substituted by the tree/commit pack.'}
    input_raw = encode_json(materialization)
    assert len(input_raw) < 1024 * 1024
    save('materialization-input.json', input_raw)
    save('source-transfer.pack.base64', base64.b64encode(pack) + b'\n')
    record = {'schema': 'hepta.f26-original-five.complete-source-packet-review.v1',
        'head': HEAD, 'tree': TREE, 'parent': PARENT, 'before_tree': old_tree,
        'source_before': pin(before_raw), 'source_after': pin(after_raw),
        'before_files': len(before), 'after_files': len(after), 'changes': changes,
        'six_before_after_full_bytes_and_complete_trees_checked': True,
        'all_five_original_script_bytes_equal': True, 'workflow': pin(workflow_raw),
        'pack': pin(pack), 'packed_objects': [{'kind': kind, 'git_object': oid, 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()} for kind, oid, raw in objects],
        'pack_independent_framed_decode_full_equal': True, 'canonical_commit_full_sha_checked': True,
        'materialization_input': pin(input_raw), 'driver': pin(driver), 'prepare': pin(prepare),
        'native_executed': False, 'remote_materialization_executed': False}
    save('source-review.json', encode_json(record))
    request = {'schema': 'hepta.f26-original-five.request.v1', 'status': 'NOT_RUN_HOLD_FOR_ROOT_REVIEW',
        'repository': 'TrillionniumFoundation/Hepta', 'head': HEAD, 'tree': TREE, 'parent': PARENT,
        'prepare': pin(prepare), 'driver': pin(driver), 'materialization_input': pin(input_raw),
        'original_workflow': pin(workflow_raw), 'steps': [{k: v for k, v in row.items() if k != 'script'} for row in spec['rows']],
        'new_owned_base': BASE, 'new_worktree': BASE + '/frozen-source',
        'reference_f25_checkout': '/home/qian-qi/HeptaRuntimeTasks/hia-f25-core-package-a0c846c577cc-v1/frozen-source',
        'reference_f25_all_8600_source_bytes_and_nine_field_stamps_checked_before_and_after': True,
        'source_counts': {'before': 8600, 'before_bytes': 563857282, 'after': 8602, 'after_bytes': 563875787},
        'prior_actual_source_authoring': {'job': '1a241382929-e37d-9c3e', 'actual_report': 'a1bd41156e7fbde30fde74010e1188ad183affd3', 'complete_zip_sha256': '4412a2f2919360e69c457f808451d141ee6abf1647c0f797c42decf10bfd30bd', 'original_members': 266},
        'prepare_command': ['/usr/bin/python3', '-I', '-B', '-c', prepare.decode()],
        'prepare_stdin_file': 'materialization-input.json', 'prepare_timeout_seconds': 180,
        'prepare_idempotency_key': 'hia-f26-original-five-prepare-a0c846c577cc-v1',
        'original_five_command': ['/usr/bin/python3', '-I', '-B', BASE + '/run_original_five.py'],
        'original_five_cwd': BASE + '/frozen-source', 'original_five_timeout_seconds': 3600,
        'original_five_idempotency_key': 'hia-f26-original-five-run-a0c846c577cc-v1',
        'original_cold_qualification_seconds': 180, 'original_cold_cleanup_seconds': 3,
        'original_cold_observer_outer_seconds': 756,
        'original_step_scripts_and_environment_except_task_paths_unchanged': True,
        'tmpdir_override_added': False, 'delete_any_previous_tmp_directory': False,
        'default_tmp_edquot_remains_historical_actual_failure': True,
        'posix_profiles': {'reference_authored_and_new': {'100644': '0644', '100755': '0755'},
            'new_git_worktree_child_umask': '0022', 'parent_umask_changed': False,
            'reference_permissions_changed': False, 'all_nine_field_stamps_preserved': True},
        'historical_f25_package_failure_preserved': 'Original step11 returned 18 in source_core_application construction. Source-level complete record comparison identifies stale ordinal7 publish_program expected digest; original failing memfd wire was not captured. Current six-path repair must still pass the original full cold and packaging scripts.',
        'scope_exclusions': {'specialized_new_Worker43_observer': 'not included; previously refused task is not retried',
            'specialized_new_dynamic_address_or_write_alias_experiment': 'not included; previously refused task is not retried',
            'original_registered_five_scripts': 'exact full original workflow bytes, without an added experiment or changed entry point'},
        'whole_cold_qualified': False, 'whole_ci_qualified': False, 'installed_qualified': False}
    save('REQUEST.json', encode_json(request))
    print(json.dumps({'request': pin(encode_json(request)), 'prepare': pin(prepare), 'driver': pin(driver),
                      'input': pin(input_raw), 'pack_bytes': len(pack), 'packed_objects': len(objects)}, sort_keys=True))


if __name__ == '__main__':
    main()
