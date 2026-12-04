"""Recover exact materialization after observed reference/object-store disappearance."""
import ast
import base64
import datetime
import difflib
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
BEFORE = HERE.parent / 'f26-original-five-prepare-v1'


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + bytes([0]) + raw).hexdigest()}


def save(name, raw):
    with (HERE / name).open('xb') as stream:
        stream.write(raw)
    return pin(raw)


def encoded(value):
    return (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()


api = json.loads((HERE / 'parent-commit-api.json').read_bytes())
matches = []
for zone in ('+0000', '-0500'):
    for suffix in ('', '\n'):
        def who(key):
            item = api[key]
            seconds = int(datetime.datetime.fromisoformat(item['date'].replace('Z', '+00:00')).timestamp())
            return f"{item['name']} <{item['email']}> {seconds} {zone}"
        raw = (f"tree {api['tree']['sha']}\n" + ''.join(f"parent {p['sha']}\n" for p in api['parents']) +
               f"author {who('author')}\ncommitter {who('committer')}\n\n" + api['message'] + suffix).encode()
        if hashlib.sha1(b'commit ' + str(len(raw)).encode() + bytes([0]) + raw).hexdigest() == api['sha']:
            matches.append(raw)
assert len(matches) == 1 and api['sha'] == '524da27dc40a5f88911699710be27be7696259ab'
parent_commit = matches[0]
save('parent-commit.raw', parent_commit)
original = (BEFORE / 'prepare_f26.py').read_bytes()
assert pin(original)['git_blob'] == '689b7360fdfa97b907cd66f1006d0a1b59a2f753'

helpers = '''
def object_id(kind, raw):
    return hashlib.sha1(kind.encode() + b' ' + str(len(raw)).encode() + bytes([0]) + raw).hexdigest()


def parent_tree_objects(source_rows):
    top = {}
    for row in source_rows:
        parts = row['path'].split('/')
        assert parts and all(part not in ('', '.', '..') for part in parts)
        assert row['mode'] in ('100644', '100755')
        node = top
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
        oid = object_id('tree', raw)
        if oid in objects:
            assert objects[oid] == raw
        objects[oid] = raw
        return oid
    return encode(top), objects


def write_object(kind, raw, expected):
    assert object_id(kind, raw) == expected
    content = kind.encode() + b' ' + str(len(raw)).encode() + bytes([0]) + raw
    directory = OBJECTS / 'objects' / expected[:2]
    directory.mkdir(exist_ok=True)
    path = directory / expected[2:]
    if path.exists():
        assert zlib.decompress(path.read_bytes()) == content
    else:
        with path.open('xb') as stream:
            stream.write(zlib.compress(content, level=1))


'''

old_initial = """assert not BASE.exists() and not BASE.is_symlink()
assert git(PRIOR, 'rev-parse', 'HEAD').decode().strip() == REFERENCE_HEAD
assert git(PRIOR, 'rev-parse', 'HEAD^{tree}').decode().strip() == REFERENCE_TREE
assert not git(PRIOR, 'status', '--porcelain', '--untracked-files=all').strip()
assert git(AUTHORED, 'rev-parse', 'HEAD').decode().strip() == OLD
"""
new_initial = """assert not BASE.exists() and not BASE.is_symlink()
assert not MISSING_REFERENCE.exists() and not MISSING_REFERENCE.is_symlink()
authored_git_before, authored_git_info = physical(AUTHORED / '.git')
assert hashlib.sha256(authored_git_before).hexdigest() == '066a89cd3bd5ee712a9e8dfc2925b2485c62a6808d8c16879b296f80f91509ad'
authored_git_stamp = tuple(getattr(authored_git_info, field) for field in STAT_FIELDS)
parent_commit = base64.b64decode(request['parent_commit_base64'], validate=True)
assert object_id('commit', parent_commit) == OLD
assert hashlib.sha256(parent_commit).hexdigest() == request['parent_commit_sha256']
assert parent_commit.startswith(('tree ' + OLD_TREE + '\\n').encode())
"""
old_status = """assert set(git(AUTHORED, 'diff', '--name-only').decode().splitlines()) == changes & set(old_map)
new_paths = changes - set(old_map)
assert new_paths == {'tools/hia_core_static_policy.py', 'tests/test_hia_core_static_policy.py'}
assert set(git(AUTHORED, 'ls-files', '--others', '--exclude-standard').decode().splitlines()) == new_paths
"""
new_status = """assert set(old_map) <= set(new_map)
new_paths = changes - set(old_map)
assert new_paths == {'tools/hia_core_static_policy.py', 'tests/test_hia_core_static_policy.py'}
changes_raw, _ = physical(EVIDENCE / 'candidate-source-changes.json')
assert hashlib.sha256(changes_raw).hexdigest() == '5f9b2301167959d78dda22dc2e9ae45bf63c1e392c93440191a6761f794f5436'
changed_packet = json.loads(changes_raw)
assert len(changed_packet['changed']) == 6 and {row['path'] for row in changed_packet['changed']} == changes
historical_bytes = {}
for row in changed_packet['changed']:
    name = row['path']
    current = base64.b64decode(row['after_base64'], validate=True)
    assert row['after'] == new_map[name]
    assert full_pin(current) == {key: new_map[name][key] for key in ('bytes', 'sha256', 'git_blob')}
    if name in new_paths:
        assert row['before'] is None and row['before_base64'] is None
    else:
        historical = base64.b64decode(row['before_base64'], validate=True)
        assert row['before'] == old_map[name]
        assert full_pin(historical) == {key: old_map[name][key] for key in ('bytes', 'sha256', 'git_blob')}
        historical_bytes[name] = historical
assert len(historical_bytes) == 4
"""
old_parent = """reference_metadata_before = check_files(PRIOR, reference_before, REFERENCE_MODES)
assert git(PRIOR, 'rev-parse', OLD + '^{tree}').decode().strip() == OLD_TREE
base_rows = {}
for entry in git(PRIOR, 'ls-tree', '-rlz', '--full-tree', OLD).split(b'\\0'):
    if not entry:
        continue
    meta, name = entry.split(b'\\t', 1)
    mode, kind, oid, size = meta.decode().split()
    assert kind == 'blob'
    name = name.decode()
    assert name not in base_rows
    base_rows[name] = (mode, oid, int(size))
assert set(base_rows) == set(old_map)
for name, row in old_map.items():
    assert base_rows[name] == (row['mode'], row['git_blob'], row['bytes'])
authored_metadata_before = check_files(AUTHORED, after, STANDARD_MODES)
BASE.mkdir(mode=0o700)
started = time.monotonic_ns()
(BASE / 'materialization-input.json').write_bytes(request_raw)
(BASE / 'source-transfer.pack').write_bytes(pack)
"""
new_parent = """assert reference_before == before
parent_tree, parent_objects = parent_tree_objects(before)
assert parent_tree == OLD_TREE
authored_metadata_before = check_files(AUTHORED, after, STANDARD_MODES)
BASE.mkdir(mode=0o700)
started = time.monotonic_ns()
(BASE / 'materialization-input.json').write_bytes(request_raw)
(BASE / 'source-transfer.pack').write_bytes(pack)
init = subprocess.run(['/usr/bin/git', 'init', '--bare', '--object-format=sha1', str(OBJECTS)],
                      env=env, capture_output=True, timeout=60)
(BASE / 'git-init.stdout').write_bytes(init.stdout)
(BASE / 'git-init.stderr').write_bytes(init.stderr)
assert init.returncode == 0
for row in before:
    name = row['path']
    if name in historical_bytes:
        raw = historical_bytes[name]
    else:
        raw, _ = physical(AUTHORED / name)
    assert full_pin(raw) == {key: row[key] for key in ('bytes', 'sha256', 'git_blob')}
    write_object('blob', raw, row['git_blob'])
for oid, raw in parent_objects.items():
    write_object('tree', raw, oid)
write_object('commit', parent_commit, OLD)
with (OBJECTS / 'shallow').open('xb') as stream:
    stream.write((OLD + '\\n').encode())
subprocess.check_output(['/usr/bin/git', '--git-dir=' + str(OBJECTS), 'update-ref', 'refs/heads/frozen-parent', OLD], env=env, timeout=60)
subprocess.check_output(['/usr/bin/git', '--git-dir=' + str(OBJECTS), 'symbolic-ref', 'HEAD', 'refs/heads/frozen-parent'], env=env, timeout=60)
parent_checkout = subprocess.run(['/usr/bin/git', '--git-dir=' + str(OBJECTS), 'worktree', 'add', '--detach', str(PRIOR), OLD],
                                 env=env, capture_output=True, timeout=120, umask=0o022)
(BASE / 'parent-worktree.stdout').write_bytes(parent_checkout.stdout)
(BASE / 'parent-worktree.stderr').write_bytes(parent_checkout.stderr)
assert parent_checkout.returncode == 0
assert git(PRIOR, 'rev-parse', 'HEAD').decode().strip() == REFERENCE_HEAD
assert git(PRIOR, 'rev-parse', 'HEAD^{tree}').decode().strip() == REFERENCE_TREE
assert git(PRIOR, 'rev-parse', '--is-shallow-repository').strip() == b'true'
assert git(PRIOR, 'cat-file', 'commit', OLD) == parent_commit
assert not git(PRIOR, 'status', '--porcelain', '--untracked-files=all').strip()
reference_metadata_before = check_files(PRIOR, reference_before, REFERENCE_MODES)
base_rows = {}
for entry in git(PRIOR, 'ls-tree', '-rlz', '--full-tree', OLD).split(b'\\0'):
    if not entry:
        continue
    meta, name = entry.split(b'\\t', 1)
    mode, kind, oid, size = meta.decode().split()
    assert kind == 'blob'
    name = name.decode()
    assert name not in base_rows
    base_rows[name] = (mode, oid, int(size))
assert set(base_rows) == set(old_map)
for name, row in old_map.items():
    assert base_rows[name] == (row['mode'], row['git_blob'], row['bytes'])
"""
old_final = """assert git(AUTHORED, 'rev-parse', 'HEAD').decode().strip() == OLD
venv = BASE / 'package-venv-v1'
"""
new_final = """authored_git_after, authored_git_after_info = physical(AUTHORED / '.git')
assert authored_git_after == authored_git_before
assert tuple(getattr(authored_git_after_info, field) for field in STAT_FIELDS) == authored_git_stamp
assert not MISSING_REFERENCE.exists() and not MISSING_REFERENCE.is_symlink()
assert (OBJECTS / 'shallow').read_bytes() == (OLD + '\\n').encode()
fsck = subprocess.run(['/usr/bin/git', '--git-dir=' + str(OBJECTS), 'fsck', '--full', '--strict', '--no-reflogs'],
                      env=env, capture_output=True, timeout=60)
(BASE / 'git-fsck.stdout').write_bytes(fsck.stdout)
(BASE / 'git-fsck.stderr').write_bytes(fsck.stderr)
assert fsck.returncode == 0
venv = BASE / 'package-venv-v1'
"""
replacements = [
    ('import time\n', 'import time\nimport zlib\n', 1),
    ("PRIOR = Path('/home/qian-qi/HeptaRuntimeTasks/hia-f25-core-package-a0c846c577cc-v1/frozen-source')", "PRIOR = BASE / 'reference-f25'\nOBJECTS = BASE / 'source-objects.git'\nMISSING_REFERENCE = Path('/home/qian-qi/HeptaRuntimeTasks/hia-f25-core-package-a0c846c577cc-v1/frozen-source')", 1),
    ('hepta.f26.original-five.materialization-input.v1', 'hepta.f26.original-five.materialization-input.v2', 1),
    (old_initial, helpers + new_initial, 1), (old_status, new_status, 1),
    (old_parent, new_parent, 1), (old_final, new_final, 1),
    ('hepta.f26.original-five-materialization-posix-stamps.v1', 'hepta.f26.original-five-materialization-posix-stamps.v2', 1),
    ('hepta.hia.f26.original-package-prepare.v1', 'hepta.hia.f26.original-package-prepare.v2', 1),
    ("'all_git_blobs_verified': True, 'prior_f25_head_unchanged_and_all_bytes_clean': True,", "'all_git_blobs_verified': True, 'fresh_reconstructed_f25_reference_all_bytes_clean': True,\n          'missing_original_reference_reused': False, 'original_shared_object_store_repaired': False,\n          'private_object_store': str(OBJECTS), 'explicit_shallow_boundary': OLD,\n          'canonical_parent_commit': full_pin(parent_commit), 'full_history_claimed': False,\n          'git_fsck_exit_code': fsck.returncode, 'exact_four_recorded_before_sources_used': sorted(historical_bytes),", 1),
]
text = original.decode()
for left, right, count in replacements:
    assert text.count(left) == count, left[:120]
    text = text.replace(left, right)
restored = text
for left, right, count in reversed(replacements):
    assert restored.count(right) == count, right[:120]
    restored = restored.replace(right, left)
assert restored.encode() == original
ast.parse(text)
old_functions = {n.name: ast.dump(n, include_attributes=False) for n in ast.parse(original).body if isinstance(n, ast.FunctionDef)}
new_functions = {n.name: ast.dump(n, include_attributes=False) for n in ast.parse(text).body if isinstance(n, ast.FunctionDef)}
assert all(new_functions[name] == body for name, body in old_functions.items())
prepare = text.encode()
save('prepare_f26.py', prepare)
for direction, left, right in [('forward', original, prepare), ('inverse', prepare, original)]:
    save('prepare-' + direction + '.diff', ''.join(difflib.unified_diff(left.decode().splitlines(keepends=True), right.decode().splitlines(keepends=True), fromfile='a/prepare_f26.py', tofile='b/prepare_f26.py')).encode())
input_value = json.loads((BEFORE / 'materialization-input.json').read_bytes())
input_value['schema'] = 'hepta.f26.original-five.materialization-input.v2'
input_value['parent_commit_base64'] = base64.b64encode(parent_commit).decode()
input_value['parent_commit_sha256'] = hashlib.sha256(parent_commit).hexdigest()
input_raw = encoded(input_value)
save('materialization-input.json', input_raw)
driver = (BEFORE / 'run_original_five.py').read_bytes()
save('run_original_five.py', driver)
assert pin(driver)['git_blob'] == '3970fa203bac4059d36332f4923355300cd7c254'
request = json.loads((BEFORE / 'REQUEST.json').read_bytes())
request['schema'] = 'hepta.f26-original-five.request.v2'
request['prepare'] = pin(prepare)
request['materialization_input'] = pin(input_raw)
request['prepare_command'] = ['/usr/bin/python3', '-I', '-B', '-c', prepare.decode()]
request['prepare_idempotency_key'] = 'hia-f26-original-five-prepare-a0c846c577cc-v2'
request['prepare_cwd'] = '/home/qian-qi/HeptaRuntimeTasks/hia-f26-static-core-policy-a0c846c577cc-v1/source'
request['historical_missing_reference_checkout'] = request['reference_f25_checkout']
request['reference_f25_checkout'] = request['new_owned_base'] + '/reference-f25'
request['private_object_store'] = request['new_owned_base'] + '/source-objects.git'
request['explicit_shallow_boundary'] = '524da27dc40a5f88911699710be27be7696259ab'
request['full_history_claimed'] = False
request['reconstruction'] = 'Exact 8602 current physical files checked against the completed author inventory; the complete four original before byte records supply the exact F25 parent. All parent blobs/trees and its canonical commit are written to a new private object store, checked by Git and full physical source reads. Original F26 six-path pack and all five script bytes remain unchanged. No missing original directory or old object store is modified.'
request['prior_prepare_failure'] = {'job': '1a24159fa88-e37d-9d8d', 'exit_code': 127, 'timed_out': False, 'native_started': False, 'reason': 'Original reference cwd unavailable before Python script launch'}
request['prior_git_probe'] = {'job': '1a2415ef205-e37d-9dba', 'exit_code': 128, 'timed_out': False, 'stderr_bytes': 140, 'reason': 'Existing authored .git references an unavailable F20 shared worktree object store'}
request['prepare_timeout_seconds'] = 180
save('REQUEST.json', encoded(request))
audit = {'schema': 'hepta.f26-original-five-prepare-recovery-source-audit.v1',
         'old_prepare': pin(original), 'new_prepare': pin(prepare), 'complete_inverse_equal': True,
         'all_original_functions_ast_equal': True, 'original_functions': sorted(old_functions),
         'new_functions': sorted(set(new_functions) - set(old_functions)), 'replacements': replacements,
         'driver_full_bytes_unchanged': True, 'driver': pin(driver),
         'original_pack_base64_unchanged': input_value['pack_base64'] == json.loads((BEFORE / 'materialization-input.json').read_bytes())['pack_base64'],
         'canonical_parent_commit_object': api['sha'], 'canonical_parent_raw': pin(parent_commit),
         'input': pin(input_raw), 'request': pin(encoded(request)), 'native_executed': False,
         'materialization_executed': False, 'original_budgets_and_default_tmpdir_unchanged': True}
save('source-audit.json', encoded(audit))
print(json.dumps({'prepare': pin(prepare), 'request': pin(encoded(request)), 'input': pin(input_raw),
                  'driver': pin(driver), 'parent_commit': pin(parent_commit), 'inverse_equal': True}, sort_keys=True))
