"""Materialize a new exact F26 worktree from verified actual authoring files; no native tests."""
import base64
import gzip
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import time
import zlib

BASE = Path('/home/qian-qi/HeptaRuntimeTasks/hia-f26-core-package-a0c846c577cc-v1')
PRIOR = BASE / 'reference-f25'
OBJECTS = BASE / 'source-objects.git'
MISSING_REFERENCE = Path('/home/qian-qi/HeptaRuntimeTasks/hia-f25-core-package-a0c846c577cc-v1/frozen-source')
AUTHORED = Path('/home/qian-qi/HeptaRuntimeTasks/hia-f26-static-core-policy-a0c846c577cc-v1/source')
EVIDENCE = AUTHORED.parent / 'source-authoring-v1/evidence'
ROOT = BASE / 'frozen-source'
HEAD = '3e09c2e943706e049a8bfdc65a85aaa705ce9e6b'
TREE = 'a1e9a0546f6a5a4c5932a4d1535f991f50087266'
OLD = '524da27dc40a5f88911699710be27be7696259ab'
OLD_TREE = '298381dd3d654ec436f9527eabde6d0d75fcec6b'
REFERENCE_HEAD = '524da27dc40a5f88911699710be27be7696259ab'
REFERENCE_TREE = '298381dd3d654ec436f9527eabde6d0d75fcec6b'
REFERENCE_INVENTORY = EVIDENCE / 'source-before.json'
REFERENCE_INVENTORY_SHA = 'c41992ac776305887710206c40154f602e015535aac9816d55e461a9bef52e7e'
BEFORE_INVENTORY_SHA = 'c41992ac776305887710206c40154f602e015535aac9816d55e461a9bef52e7e'
AFTER_INVENTORY_SHA = '5a7cd5c6b32d16e7bd9c8114747d155d4f1da852969754dba1631d475f8121cd'
AUTHOR_REPORT_SHA = '71514bf48f91768d630fb1322ef86618e69380a43875176e1fc81b28076e56cf'
REFERENCE_MODES = {'100644': 0o644, '100755': 0o755}
STANDARD_MODES = {'100644': 0o644, '100755': 0o755}
STAT_FIELDS = ('st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_gid', 'st_nlink', 'st_size', 'st_mtime_ns', 'st_ctime_ns')
env = {**os.environ, 'GIT_TERMINAL_PROMPT': '0', 'GIT_OPTIONAL_LOCKS': '0', 'GIT_NO_LAZY_FETCH': '1'}
request_raw = sys.stdin.buffer.read()
request = json.loads(request_raw)
assert request['schema'] == 'hepta.f26.original-five.materialization-input.v2'
assert request['head'] == HEAD and request['tree'] == TREE and request['parent'] == OLD
pack = base64.b64decode(request['pack_base64'], validate=True)
driver = request['driver'].encode()
assert hashlib.sha256(pack).hexdigest() == request['pack_sha256']
assert hashlib.sha256(driver).hexdigest() == request['driver_sha256']
assert pack.startswith(b'PACK') and hashlib.sha1(pack[:-20]).digest() == pack[-20:]


def git(root, *args, data=None, timeout=60):
    return subprocess.check_output(['/usr/bin/git', '-C', str(root), *args], env=env, input=data, timeout=timeout)


def full_pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def physical(path):
    before = path.lstat()
    assert stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and not path.is_symlink(), str(path)
    raw = path.read_bytes()
    after = path.lstat()
    fields = lambda s: tuple(getattr(s, name) for name in STAT_FIELDS)
    assert fields(before) == fields(after) and len(raw) == before.st_size, str(path)
    return raw, before


def check_files(root, rows, profile):
    stamps = []
    for row in rows:
        raw, info = physical(root / row['path'])
        assert full_pin(raw) == {key: row[key] for key in ('bytes', 'sha256', 'git_blob')}, row['path']
        assert stat.S_IMODE(info.st_mode) == profile[row['mode']], row['path']
        assert bool(info.st_mode & stat.S_IXUSR) == (row['mode'] == '100755'), row['path']
        stamps.append({'path': row['path'], 'git_mode': row['mode'],
                       'metadata': {name: getattr(info, name) for name in STAT_FIELDS}})
    return stamps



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


assert not BASE.exists() and not BASE.is_symlink()
assert not MISSING_REFERENCE.exists() and not MISSING_REFERENCE.is_symlink()
authored_git_before, authored_git_info = physical(AUTHORED / '.git')
assert hashlib.sha256(authored_git_before).hexdigest() == '066a89cd3bd5ee712a9e8dfc2925b2485c62a6808d8c16879b296f80f91509ad'
authored_git_stamp = tuple(getattr(authored_git_info, field) for field in STAT_FIELDS)
parent_commit = base64.b64decode(request['parent_commit_base64'], validate=True)
assert object_id('commit', parent_commit) == OLD
assert hashlib.sha256(parent_commit).hexdigest() == request['parent_commit_sha256']
assert parent_commit.startswith(('tree ' + OLD_TREE + '\n').encode())
before_raw, _ = physical(EVIDENCE / 'source-before.json')
after_raw, _ = physical(EVIDENCE / 'source-after.json')
author_raw, _ = physical(EVIDENCE / 'report.json')
assert hashlib.sha256(before_raw).hexdigest() == BEFORE_INVENTORY_SHA
assert hashlib.sha256(after_raw).hexdigest() == AFTER_INVENTORY_SHA
assert hashlib.sha256(author_raw).hexdigest() == AUTHOR_REPORT_SHA
before, after, author = (json.loads(raw) for raw in (before_raw, after_raw, author_raw))
assert author['passed'] and author['after_files'] == 8602
assert len(before) == 8600 and len(after) == 8602
assert sum(row['bytes'] for row in before) == 563857282
assert sum(row['bytes'] for row in after) == 563875787
old_map = {row['path']: row for row in before}
new_map = {row['path']: row for row in after}
changes = {name for name, row in new_map.items() if old_map.get(name) != row}
assert changes == {row['path'] for row in request['changes']} and len(changes) == 6
assert set(old_map) <= set(new_map)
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
reference_raw, _ = physical(REFERENCE_INVENTORY)
assert hashlib.sha256(reference_raw).hexdigest() == REFERENCE_INVENTORY_SHA
reference_before = json.loads(reference_raw)
assert len(reference_before) == 8600 and sum(row['bytes'] for row in reference_before) == 563857282
assert reference_before == before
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
    stream.write((OLD + '\n').encode())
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
for entry in git(PRIOR, 'ls-tree', '-rlz', '--full-tree', OLD).split(b'\0'):
    if not entry:
        continue
    meta, name = entry.split(b'\t', 1)
    mode, kind, oid, size = meta.decode().split()
    assert kind == 'blob'
    name = name.decode()
    assert name not in base_rows
    base_rows[name] = (mode, oid, int(size))
assert set(base_rows) == set(old_map)
for name, row in old_map.items():
    assert base_rows[name] == (row['mode'], row['git_blob'], row['bytes'])
written = []
for row in request['changes']:
    name = row['path']
    assert row['mode'] == new_map[name]['mode']
    raw, _ = physical(AUTHORED / name)
    assert full_pin(raw) == {key: new_map[name][key] for key in ('bytes', 'sha256', 'git_blob')}
    assert full_pin(raw)['git_blob'] == row['sha']
    actual = git(PRIOR, 'hash-object', '-w', '--stdin', data=raw).decode().strip()
    assert actual == row['sha']
    written.append({'path': name, **full_pin(raw), 'source': str(AUTHORED / name)})
pack_result = git(PRIOR, 'index-pack', '--strict', '--stdin', data=pack, timeout=60).decode().strip()
assert git(PRIOR, 'cat-file', '-t', HEAD).strip() == b'commit'
assert git(PRIOR, 'rev-parse', HEAD + '^{tree}').decode().strip() == TREE
assert git(PRIOR, 'rev-parse', HEAD + '^').decode().strip() == OLD
commit_raw = git(PRIOR, 'cat-file', 'commit', HEAD)
assert hashlib.sha1(b'commit ' + str(len(commit_raw)).encode() + b'\0' + commit_raw).hexdigest() == HEAD
assert hashlib.sha256(commit_raw).hexdigest() == request['commit_raw_sha256']
subprocess.check_output(['/usr/bin/git', '-C', str(PRIOR), 'worktree', 'add', '--detach', str(ROOT), HEAD],
                        env=env, timeout=120, umask=0o022)
assert git(ROOT, 'rev-parse', 'HEAD').decode().strip() == HEAD
assert git(ROOT, 'rev-parse', 'HEAD^{tree}').decode().strip() == TREE
rows = []
for entry in git(ROOT, 'ls-tree', '-rz', '--full-tree', 'HEAD').split(b'\0'):
    if not entry:
        continue
    meta, name = entry.split(b'\t', 1)
    mode, kind, sha = meta.decode().split()
    assert kind == 'blob'
    path = name.decode()
    raw, info = physical(ROOT / path)
    assert stat.S_IMODE(info.st_mode) == (0o755 if mode == '100755' else 0o644), path
    assert full_pin(raw)['git_blob'] == sha, path
    item = {'path': path, 'mode': mode, **full_pin(raw)}
    assert item == new_map[path], path
    rows.append(item)
assert len(rows) == 8602 and sum(row['bytes'] for row in rows) == 563875787
assert sorted(rows, key=lambda row: row['path']) == after
assert not git(ROOT, 'status', '--porcelain', '--untracked-files=all').strip()
reference_metadata_after = check_files(PRIOR, reference_before, REFERENCE_MODES)
authored_metadata_after = check_files(AUTHORED, after, STANDARD_MODES)
assert reference_metadata_before == reference_metadata_after
assert authored_metadata_before == authored_metadata_after
assert not git(PRIOR, 'status', '--porcelain', '--untracked-files=all').strip()
assert git(PRIOR, 'rev-parse', 'HEAD').decode().strip() == REFERENCE_HEAD
authored_git_after, authored_git_after_info = physical(AUTHORED / '.git')
assert authored_git_after == authored_git_before
assert tuple(getattr(authored_git_after_info, field) for field in STAT_FIELDS) == authored_git_stamp
assert not MISSING_REFERENCE.exists() and not MISSING_REFERENCE.is_symlink()
assert (OBJECTS / 'shallow').read_bytes() == (OLD + '\n').encode()
fsck = subprocess.run(['/usr/bin/git', '--git-dir=' + str(OBJECTS), 'fsck', '--full', '--strict', '--no-reflogs'],
                      env=env, capture_output=True, timeout=60)
(BASE / 'git-fsck.stdout').write_bytes(fsck.stdout)
(BASE / 'git-fsck.stderr').write_bytes(fsck.stderr)
assert fsck.returncode == 0
venv = BASE / 'package-venv-v1'
subprocess.run(['/usr/bin/python3', '-m', 'venv', '--without-pip', str(venv)], env=env, check=True, timeout=60)
python_identity = subprocess.check_output([str(venv / 'bin/python'), '-I', '-c', 'import json,sys;print(json.dumps({"version":sys.version,"executable":sys.executable,"base_executable":sys._base_executable,"prefix":sys.prefix,"base_prefix":sys.base_prefix}))'], env=env, timeout=10)
assert Path('/usr/bin/clang-20').is_file()
(BASE / 'python-environment.json').write_bytes(python_identity)
inventory = (json.dumps(rows, sort_keys=True, indent=2) + '\n').encode()
(BASE / 'source-before.json').write_bytes(inventory)
(BASE / 'run_original_five.py').write_bytes(driver)
metadata_record = {'schema': 'hepta.f26.original-five-materialization-posix-stamps.v2',
                   'reference_profile': REFERENCE_MODES, 'authored_profile': STANDARD_MODES,
                   'reference_before': reference_metadata_before, 'reference_after': reference_metadata_after,
                   'authored_before': authored_metadata_before, 'authored_after': authored_metadata_after,
                   'both_roots_all_recorded_stamps_unchanged': True,
                   'git_checkout_child_umask': '0022', 'parent_process_umask_modified': False}
metadata_raw = (json.dumps(metadata_record, sort_keys=True, indent=2) + '\n').encode()
with (BASE / 'source-posix-stamps.json').open('xb') as stream:
    stream.write(metadata_raw)
metadata_gzip = gzip.compress(metadata_raw, mtime=0)
with (BASE / 'source-posix-stamps.json.gz').open('xb') as stream:
    stream.write(metadata_gzip)
tmp = Path(tempfile.gettempdir())
volume = os.statvfs(tmp)
report = {'schema': 'hepta.hia.f26.original-package-prepare.v2', 'head': HEAD, 'tree': TREE,
          'worktree': str(ROOT), 'source_files': len(rows), 'source_bytes': sum(row['bytes'] for row in rows),
          'all_git_blobs_verified': True, 'fresh_reconstructed_f25_reference_all_bytes_clean': True,
          'missing_original_reference_reused': False, 'original_shared_object_store_repaired': False,
          'private_object_store': str(OBJECTS), 'explicit_shallow_boundary': OLD,
          'canonical_parent_commit': full_pin(parent_commit), 'full_history_claimed': False,
          'git_fsck_exit_code': fsck.returncode, 'exact_four_recorded_before_sources_used': sorted(historical_bytes),
          'actual_authoring_source_all_8602_bytes_unchanged': True,
          'exact_f25_parent_git_tree_all_8600_entries_verified': True,
          'reference_inventory_sha256': REFERENCE_INVENTORY_SHA,
          'source_inventory_bytes': len(inventory), 'source_inventory_sha256': hashlib.sha256(inventory).hexdigest(),
          'driver_sha256': request['driver_sha256'], 'pack_sha256': request['pack_sha256'],
          'pack_bytes': len(pack), 'strict_git_pack_result': pack_result, 'original_commit_byte_identity': True,
          'actual_authoring_blob_objects': written, 'elapsed_ns': time.monotonic_ns() - started,
          'native_commands_started': False, 'original_five_steps_started': False,
          'tmpdir_changed': False, 'inherited_tmpdir_value': os.environ.get('TMPDIR'),
          'host_default_tempdir_observation': str(tmp), 'default_tempdir_available_bytes': volume.f_bavail * volume.f_frsize,
          'free_space_is_not_quota_guarantee': True, 'temporary_files_removed': [],
          'posix_stamp_evidence': {'raw': full_pin(metadata_raw), 'gzip': full_pin(metadata_gzip)},
          'reference_posix_profile': REFERENCE_MODES, 'authored_and_new_posix_profile': STANDARD_MODES,
          'reference_and_authored_stamps_unchanged': True,
          'new_git_worktree_child_umask': '0022', 'parent_process_umask_changed': False,
          'historical_failures_relabelled': False}
(BASE / 'prepare-result.json').write_text(json.dumps(report, sort_keys=True, indent=2) + '\n')
print(json.dumps(report, sort_keys=True), flush=True)
