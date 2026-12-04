"""Independent complete-data review; never executes the proposed remote code."""
import ast
import base64
import hashlib
import json
from pathlib import Path
import struct
import zlib
import yaml

ROOT = Path(__file__).resolve().parent
WORK = ROOT.parent


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def unique(pairs):
    result = {}
    for key, value in pairs:
        assert key not in result
        result[key] = value
    return result


def parse(raw):
    return json.loads(raw, object_pairs_hook=unique)


def object_trees(rows):
    root, objects = {}, {}
    for row in rows:
        parts = row['path'].split('/')
        assert all(part not in ('', '.', '..') for part in parts)
        assert row['mode'] in ('100644', '100755')
        node = root
        for part in parts[:-1]:
            node = node.setdefault(part, {})
        assert parts[-1] not in node
        node[parts[-1]] = (row['mode'], row['git_blob'])
    def pack(node):
        entries = []
        for name, value in node.items():
            mode, sha = ('40000', pack(value)) if isinstance(value, dict) else value
            encoded = name.encode()
            key = encoded + (b'/' if mode == '40000' else b'')
            entries.append((key, mode.encode() + b' ' + encoded + b'\0' + bytes.fromhex(sha)))
        raw = b''.join(entry for _, entry in sorted(entries))
        sha = hashlib.sha1(b'tree ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
        objects[sha] = raw
        return sha
    return pack(root), objects


request_raw = (ROOT / 'REQUEST.json').read_bytes()
request = parse(request_raw)
mat_raw = (ROOT / 'materialization-input.json').read_bytes()
mat = parse(mat_raw)
driver = (ROOT / 'run_original_five.py').read_bytes()
prepare = (ROOT / 'prepare_f25.py').read_bytes()
old_driver = (ROOT / 'reference_run_original_five_v2.py').read_bytes()
old_prepare = (ROOT / 'reference_prepare_remote_v2.py').read_bytes()
audit = parse((ROOT / 'source-review.json').read_bytes())
assert pin(request_raw)['git_blob'] == '413793daded4a7e36ae7000157915d1139e38cf3'
assert pin(driver) == request['driver'] == audit['new_driver']
assert pin(prepare) == request['prepare'] == audit['new_prepare']
assert pin(mat_raw) == request['materialization_input'] == audit['materialization_input']
assert pin(old_driver) == audit['original_driver']
assert pin(old_driver)['git_blob'] == 'e6f15fcd011122a1d77eefc62c6af5dfc1281edd'
assert pin(old_prepare) == audit['original_prepare']
assert pin(old_prepare)['git_blob'] == 'bfb803f099fe81aa148e8b2102aea73e68763070'
assert request['prepare_command'] == ['/usr/bin/python3', '-I', '-B', '-c', prepare.decode()]
assert mat['driver'].encode() == driver
assert mat['driver_sha256'] == pin(driver)['sha256']
inverse = driver.decode()
for before, after, count in reversed(audit['constant_only_replacements']):
    assert inverse.count(after) == count
    inverse = inverse.replace(after, before, count)
assert inverse.encode() == old_driver
tree = ast.parse(driver)
old_tree = ast.parse(old_driver)
ast.parse(prepare)
def spec(tree):
    return ast.literal_eval(next(n.value for n in tree.body if isinstance(n, ast.Assign)
        and isinstance(n.targets[0], ast.Name) and n.targets[0].id == 'SPEC'))
selected = spec(tree)
assert selected == spec(old_tree)
workflow = (ROOT / 'reference-hia-core.yml').read_bytes()
assert pin(workflow) == request['original_workflow'] == audit['workflow']
assert pin(workflow)['git_blob'] == 'd8c89453f4f81244c5442abefa0b51c0145e7cd8'
jobs = yaml.safe_load(workflow)['jobs']
matched = []
for key, job in jobs.items():
    steps = job.get('steps', [])
    if all(len(steps) > row['yaml_step_zero_based']
           and steps[row['yaml_step_zero_based']].get('run') == row['script']
           and steps[row['yaml_step_zero_based']].get('timeout-minutes') == row['step_timeout_minutes']
           for row in selected['rows']):
        matched.append(key)
assert len(matched) == 1 and [row['ci_step'] for row in selected['rows']] == [7, 8, 9, 10, 11]
for row in selected['rows']:
    assert pin(row['script'].encode())['sha256'] == row['script_sha256']
assert request['original_cold_qualification_seconds'] == 180
assert request['original_cold_cleanup_seconds'] == 3
assert request['original_cold_observer_outer_seconds'] == 756
assert request['original_five_timeout_seconds'] == 3600
assert request['prepare_timeout_seconds'] == 180
assert request['tmpdir_override_added'] is False

actual = WORK / 'f25-cold-policy-history-v1/complete-artifact/files'
before, after = (parse((actual / name).read_bytes()) for name in ('source-before.json', 'source-after.json'))
bt, before_objects = object_trees(before)
at, after_objects = object_trees(after)
assert bt == '2de877afbc69f2f5dd81028499aec3d63f68014c'
assert at == request['tree'] == mat['tree'] == '298381dd3d654ec436f9527eabde6d0d75fcec6b'
assert request['parent'] == mat['parent'] == '19770161b2589ff80457482f96f8006b3da81693'
assert request['head'] == mat['head'] == '524da27dc40a5f88911699710be27be7696259ab'
assert len(before) == len(after) == 8600 and sum(row['bytes'] for row in after) == 563857282
publication = parse((WORK / 'f25-cold-policy-history-v1/root-actual-review/publication.json').read_bytes())
assert mat['changes'] == publication['changes'] and len(mat['changes']) == 4
new = {row['path']: row for row in after}
for row in mat['changes']:
    assert row['sha'] == new[row['path']]['git_blob'] and row['mode'] == new[row['path']]['mode']
    assert not row['path'].startswith('.github/')

packed = base64.b64decode(mat['pack_base64'], validate=True)
assert pin(packed) == audit['pack'] and pin(packed)['sha256'] == mat['pack_sha256']
assert packed[:8] == b'PACK\0\0\0\2' and hashlib.sha1(packed[:-20]).digest() == packed[-20:]
count, = struct.unpack_from('>I', packed, 8)
assert count == 8
position, objects, trees, commits = 12, [], {}, []
for _ in range(count):
    first = packed[position]
    position += 1
    kind, size, shift = first >> 4 & 7, first & 15, 4
    while first & 128:
        first = packed[position]
        position += 1
        size += (first & 127) << shift
        shift += 7
        assert shift <= 64
    assert kind in (1, 2)
    decoder = zlib.decompressobj()
    raw = decoder.decompress(packed[position:-20], size + 1)
    assert decoder.eof and not decoder.unconsumed_tail and len(raw) == size
    position += len(packed[position:-20]) - len(decoder.unused_data)
    tag = b'commit' if kind == 1 else b'tree'
    oid = hashlib.sha1(tag + b' ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
    if kind == 1:
        assert oid == request['head']
        assert raw == (ROOT / 'f25-commit.raw').read_bytes()
        assert hashlib.sha256(raw).hexdigest() == mat['commit_raw_sha256']
        assert raw.startswith(b'tree ' + at.encode() + b'\nparent ' + request['parent'].encode() + b'\n')
        assert raw.count(b'\nparent ') == 1
        commits.append(oid)
    else:
        assert raw == after_objects[oid] and oid not in trees
        trees[oid] = raw
    objects.append({'kind': tag.decode(), 'sha': oid, 'bytes': size})
assert position == len(packed) - 20 and commits == [request['head']]
assert set(trees) == set(after_objects) - set(before_objects)
result = {'schema': 'hepta.f25-original-five.root-request-review.v1',
          'status': 'REVIEWED_FOR_EXACT_MATERIALIZATION_AND_ORIGINAL_FIVE',
          'request': pin(request_raw), 'prepare': pin(prepare), 'driver': pin(driver),
          'materialization_input': pin(mat_raw), 'pack': pin(packed), 'pack_objects': objects,
          'source_before_tree': bt, 'source_after_tree': at, 'source_files': 8600,
          'source_bytes': 563857282, 'whole_driver_inverse_to_original_F23': True,
          'original_workflow': pin(workflow), 'matched_original_job': matched[0],
          'all_five_complete_step_scripts_and_timeouts_exact': True,
          'all_4_actual_source_blobs_match_frozen_product': True,
          'all_7_git_trees_independently_rebuilt_and_commit_exact': True,
          'original_native_owner_budget_seconds': 180, 'original_cleanup_seconds': 3,
          'original_cold_outer_seconds': 756, 'five_step_outer_seconds': 3600,
          'new_owned_worktree_only': request['new_worktree'],
          'default_tmpdir_unchanged': True, 'blocked_specialized_routes_retried': False,
          'original_source_and_qualification_scripts_modified': False,
          'native_execution_performed_in_this_review': False,
          'whole_original_cold_pass': False, 'whole_installed_pass': False}
(ROOT / 'root-request-review.json').write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
print(json.dumps({'status': result['status'], 'report': pin((ROOT / 'root-request-review.json').read_bytes()),
                  'matched_original_job': matched[0], 'pack_objects': len(objects)}))
