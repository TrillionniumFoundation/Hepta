"""Construct the exact F25 original-five recipe and data-only tree/commit pack."""
import ast
import base64
import difflib
import hashlib
import json
from pathlib import Path
import struct
import zlib
import yaml

ROOT = Path(__file__).resolve().parent
ACTUAL = ROOT.parent / 'f25-cold-policy-history-v1/complete-artifact/files'
HEAD = '524da27dc40a5f88911699710be27be7696259ab'
TREE = '298381dd3d654ec436f9527eabde6d0d75fcec6b'
OLD = '19770161b2589ff80457482f96f8006b3da81693'
OLD_TREE = '2de877afbc69f2f5dd81028499aec3d63f68014c'


def identity(kind, raw):
    return hashlib.sha1(kind.encode() + b' ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(), 'git_blob': identity('blob', raw)}


def save(name, raw):
    with (ROOT / name).open('xb') as stream:
        stream.write(raw)
    return pin(raw)


def json_bytes(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()


def tree_objects(rows):
    top = {}
    for row in rows:
        node = top
        parts = row['path'].split('/')
        for part in parts[:-1]:
            node = node.setdefault(part, {})
        assert parts[-1] not in node
        node[parts[-1]] = (row['mode'], row['git_blob'])
    objects = {}
    def encode(node):
        pairs = []
        for name, value in node.items():
            if isinstance(value, dict):
                oid = encode(value)
                pairs.append((name.encode() + b'/', b'40000 ' + name.encode() + b'\0' + bytes.fromhex(oid)))
            else:
                mode, oid = value
                pairs.append((name.encode(), mode.encode() + b' ' + name.encode() + b'\0' + bytes.fromhex(oid)))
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
    old_driver = (ROOT / 'reference_run_original_five_v2.py').read_bytes()
    assert pin(old_driver)['git_blob'] == 'e6f15fcd011122a1d77eefc62c6af5dfc1281edd'
    old_prepare = (ROOT / 'reference_prepare_remote_v2.py').read_bytes()
    assert pin(old_prepare)['git_blob'] == 'bfb803f099fe81aa148e8b2102aea73e68763070'
    replacements = [
        ('hia-f23-core-package-a0c846c577cc-v2', 'hia-f25-core-package-a0c846c577cc-v1', 1),
        ('9bc700ad066756e89f02071f6796804fd7fb21d9', HEAD, 1), ('3bec677c931562458f2351f4bb98c9ef02bd0c32', TREE, 1),
        ('== 8599', '== 8600', 1), ('== 563683947', '== 563857282', 1),
        ('all_8599_source_files_unchanged', 'all_8600_source_files_unchanged', 1),
        ('hia.f23.original-native-package-five-steps', 'hia.f25.original-native-package-five-steps', 3),
    ]
    driver = old_driver.decode()
    for before, after, count in replacements:
        assert driver.count(before) == count, before
        driver = driver.replace(before, after)
    restored = driver
    for before, after, count in reversed(replacements):
        assert restored.count(after) == count, after
        restored = restored.replace(after, before)
    assert restored.encode() == old_driver
    old_ast, new_ast = ast.parse(old_driver), ast.parse(driver)
    def literal(tree, name):
        return ast.literal_eval(next(n.value for n in tree.body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in n.targets)))
    old_spec, spec = literal(old_ast, 'SPEC'), literal(new_ast, 'SPEC')
    assert old_spec == spec
    workflow_raw = (ROOT / 'reference-hia-core.yml').read_bytes()
    assert pin(workflow_raw)['git_blob'] == spec['workflow_git_blob'] == 'd8c89453f4f81244c5442abefa0b51c0145e7cd8'
    assert pin(workflow_raw)['sha256'] == spec['workflow_sha256']
    workflow = yaml.safe_load(workflow_raw)
    native_steps = workflow['jobs']['native']['steps']
    for row in spec['rows']:
        original = native_steps[row['yaml_step_zero_based']]
        assert original.get('name') in (None, row['name']) and original['run'] == row['script']
        assert hashlib.sha256(original['run'].encode()).hexdigest() == row['script_sha256']
        assert original.get('timeout-minutes') == row['step_timeout_minutes']
    assert len(spec['rows']) == 5 and [r['ci_step'] for r in spec['rows']] == [7, 8, 9, 10, 11]
    new_driver_raw = driver.encode()
    save('run_original_five.py', new_driver_raw)
    save('original-five.spec.json', json_bytes(spec))
    before = json.loads((ACTUAL / 'source-before.json').read_bytes())
    after = json.loads((ACTUAL / 'source-after.json').read_bytes())
    old_tree, old_objects = tree_objects(before)
    new_tree, new_objects = tree_objects(after)
    assert old_tree == OLD_TREE and new_tree == TREE
    publication = json.loads((ROOT / 'f25-publication.json').read_bytes())
    assert publication['commit'] == HEAD and publication['tree'] == TREE and publication['parent'] == OLD
    changes = publication['changes']
    packet = json.loads((ACTUAL / 'candidate-source-changes.json').read_bytes())
    actual_new = {row['path']: base64.b64decode(row['after_base64'], validate=True) for row in packet['changed']}
    assert {row['path'] for row in changes} == set(actual_new) and len(changes) == 4
    for row in changes:
        assert identity('blob', actual_new[row['path']]) == row['sha']
    raw_commit = (ROOT / 'f25-commit.raw').read_bytes()
    assert identity('commit', raw_commit) == HEAD
    objects = [('tree', oid, raw) for oid, raw in sorted(new_objects.items()) if oid not in old_objects]
    objects.append(('commit', HEAD, raw_commit))
    pack = bytearray(b'PACK' + struct.pack('>II', 2, len(objects)))
    for kind, oid, raw in objects:
        code = {'commit': 1, 'tree': 2}[kind]
        assert identity(kind, raw) == oid
        pack.extend(pack_header(code, len(raw)))
        pack.extend(zlib.compress(raw))
    pack.extend(hashlib.sha1(pack).digest())
    # Independent framed reading checks every complete object and the trailer;
    # no tree, pack, commit, test or product is executed.
    cursor = 12
    reconstructed = []
    for _ in range(len(objects)):
        first = pack[cursor]
        cursor += 1
        kind = (first >> 4) & 7
        size, shift, current = first & 15, 4, first
        while current & 128:
            current = pack[cursor]
            cursor += 1
            size |= (current & 127) << shift
            shift += 7
        decoder = zlib.decompressobj()
        remaining = bytes(pack[cursor:-20])
        decoded = decoder.decompress(remaining)
        assert decoder.eof and len(decoded) == size
        consumed = len(remaining) - len(decoder.unused_data)
        cursor += consumed
        tag = {1: 'commit', 2: 'tree'}[kind]
        reconstructed.append((tag, identity(tag, decoded), decoded))
    assert cursor == len(pack) - 20 and reconstructed == objects
    assert hashlib.sha1(pack[:-20]).digest() == pack[-20:]
    prepare_raw = (ROOT / 'prepare_f25.py').read_bytes()
    ast.parse(prepare_raw)
    materialization = {
        'schema': 'hepta.f25.original-five.materialization-input.v1',
        'head': HEAD, 'tree': TREE, 'parent': OLD, 'changes': changes,
        'pack_base64': base64.b64encode(pack).decode(), 'pack_sha256': hashlib.sha256(pack).hexdigest(),
        'commit_raw_sha256': hashlib.sha256(raw_commit).hexdigest(),
        'driver': driver, 'driver_sha256': hashlib.sha256(new_driver_raw).hexdigest(),
        'source_blob_method': 'Full actual authoring source file read, pin verification and git hash-object --stdin; four blobs are not substituted by the pack.',
    }
    materialization_raw = json_bytes(materialization)
    assert len(materialization_raw) < 1024 * 1024
    save('materialization-input.json', materialization_raw)
    save('source-transfer.pack.base64', base64.b64encode(pack) + b'\n')
    diffs = {}
    for name, old, new in [('driver', old_driver, new_driver_raw), ('prepare', old_prepare, prepare_raw)]:
        for direction, left, right in [('forward', old, new), ('inverse', new, old)]:
            raw = ''.join(difflib.unified_diff(left.decode().splitlines(keepends=True), right.decode().splitlines(keepends=True), fromfile='a/' + name + '.py', tofile='b/' + name + '.py')).encode()
            diffs[name + '-' + direction] = save(name + '-' + direction + '.diff', raw)
    record = {
        'schema': 'hepta.f25-original-five.source-only-review.v1', 'native_executed': False,
        'remote_materialization_executed': False, 'original_driver': pin(old_driver), 'new_driver': pin(new_driver_raw),
        'original_prepare': pin(old_prepare), 'new_prepare': pin(prepare_raw),
        'whole_driver_inverse_equal': True, 'constant_only_replacements': replacements,
        'all_five_scripts_full_bytes_equal_to_original_workflow': True,
        'workflow': pin(workflow_raw), 'yaml_parser_version': yaml.__version__,
        'before_tree': old_tree, 'after_tree': new_tree, 'before_files': len(before), 'after_files': len(after),
        'actual_four_source_blobs_match_frozen_product': True,
        'pack': pin(pack), 'packed_objects': [{'kind': kind, 'git_object': oid, 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()} for kind, oid, raw in objects],
        'pack_full_decoded_objects_equal': True, 'canonical_commit_sha': HEAD,
        'source_blobs_taken_from_actual_authored_worktree_only': True,
        'materialization_input': pin(materialization_raw), 'diffs': diffs,
        'tmpdir_changed': False, 'tmp_quota_pass_claimed': False,
    }
    save('source-review.json', json_bytes(record))
    base = '/home/qian-qi/HeptaRuntimeTasks/hia-f25-core-package-a0c846c577cc-v1'
    request = {
        'schema': 'hepta.f25-original-five.request.v1', 'status': 'NOT_RUN_HOLD_FOR_ROOT_REVIEW',
        'repository': 'TrillionniumFoundation/Hepta', 'head': HEAD, 'tree': TREE, 'parent': OLD,
        'prepare': pin(prepare_raw), 'driver': pin(new_driver_raw), 'materialization_input': pin(materialization_raw),
        'original_workflow': pin(workflow_raw), 'steps': [{k: v for k, v in row.items() if k != 'script'} for row in spec['rows']],
        'new_owned_base': base, 'new_worktree': base + '/frozen-source', 'original_f23_reference_unchanged': True,
        'prior_actual_source_authoring': {'job': '1a240c42723-e37d-938b', 'actual_report': 'b2155e7c0c5bb92ee4385d74ebb7003fb32cb806', 'root_report': '7c5ed78450839ce062e0f584a7aba4ece01da506', 'complete_zip_sha256': '9988af2f8e7f63a670724f2b2bbfe7ae33c4124995c640b904f1764fdafcbcf7'},
        'source_counts': {'before': 8600, 'after': 8600, 'after_bytes': 563857282},
        'prepare_command': ['/usr/bin/python3', '-I', '-B', '-c', prepare_raw.decode()],
        'prepare_stdin_file': 'materialization-input.json', 'prepare_timeout_seconds': 180,
        'prepare_idempotency_key': 'hia-f25-original-five-prepare-a0c846c577cc-v1',
        'original_five_command': ['/usr/bin/python3', '-I', '-B', base + '/run_original_five.py'],
        'original_five_cwd': base + '/frozen-source', 'original_five_timeout_seconds': 3600,
        'original_five_idempotency_key': 'hia-f25-original-five-run-a0c846c577cc-v1',
        'original_cold_qualification_seconds': 180, 'original_cold_cleanup_seconds': 3,
        'original_cold_observer_outer_seconds': 756,
        'original_step_timeout_minutes': [row['step_timeout_minutes'] for row in spec['rows']],
        'original_step_scripts_and_environment_except_task_paths_unchanged': True,
        'tmpdir_override_added': False, 'delete_any_previous_tmp_directory': False,
        'default_tmp_edquot_remains_historical_actual_failure': True,
        'historical_f24_ci_failure_preserved': 'Three original bootstrap journals independently end at sequence1102/op6 unequal historical assembly assertion. F25 repairs the historical policy source lane; original whole-image comparison remains required by this fresh cold run. Prior F23 inner0/outer74 remains a separate historical failure.',
        'reference_f23_checkout': '/home/qian-qi/HeptaRuntimeTasks/hia-f23-core-package-a0c846c577cc-v2/frozen-source',
        'reference_f23_source_inventory_sha256': 'b4bc6eaf17e20b5f256687b25877be60ed570f7c4ad0ca5dc70e14aacf94087e',
        'exact_f24_parent_all_8600_git_entries_checked_before_new_worktree': True,
        'whole_cold_qualified': False, 'whole_ci_qualified': False, 'installed_qualified': False,
    }
    save('REQUEST.json', json_bytes(request))
    print(json.dumps({'driver': pin(new_driver_raw), 'prepare': pin(prepare_raw), 'input': pin(materialization_raw),
                      'request': pin(json_bytes(request)), 'packed_objects': len(objects), 'pack_bytes': len(pack),
                      'five_scripts_exact': True, 'native_executed': False}, sort_keys=True))


if __name__ == '__main__':
    main()
