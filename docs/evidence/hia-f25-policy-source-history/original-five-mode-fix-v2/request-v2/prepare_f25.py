"""Materialize a new exact F25 worktree from verified actual authoring files; no native tests."""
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

BASE = Path('/home/qian-qi/HeptaRuntimeTasks/hia-f25-core-package-a0c846c577cc-v1')
PRIOR = Path('/home/qian-qi/HeptaRuntimeTasks/hia-f23-core-package-a0c846c577cc-v2/frozen-source')
AUTHORED = Path('/home/qian-qi/HeptaRuntimeTasks/hia-f25-cold-policy-history-a0c846c577cc-v1/source')
EVIDENCE = AUTHORED.parent / 'source-authoring-v1/evidence'
ROOT = BASE / 'frozen-source'
HEAD = '524da27dc40a5f88911699710be27be7696259ab'
TREE = '298381dd3d654ec436f9527eabde6d0d75fcec6b'
OLD = '19770161b2589ff80457482f96f8006b3da81693'
OLD_TREE = '2de877afbc69f2f5dd81028499aec3d63f68014c'
REFERENCE_HEAD = '9bc700ad066756e89f02071f6796804fd7fb21d9'
REFERENCE_TREE = '3bec677c931562458f2351f4bb98c9ef02bd0c32'
REFERENCE_INVENTORY = Path('/home/qian-qi/HeptaRuntimeTasks/hia-f24-nominal-publication-a0c846c577cc-v1/source-authoring-v1/evidence/source-before.json')
REFERENCE_INVENTORY_SHA = 'b4bc6eaf17e20b5f256687b25877be60ed570f7c4ad0ca5dc70e14aacf94087e'
BEFORE_INVENTORY_SHA = 'af03b6d4b42564891b6d00947774f0917bc061428744940b129c30e0d760d438'
AFTER_INVENTORY_SHA = 'c41992ac776305887710206c40154f602e015535aac9816d55e461a9bef52e7e'
AUTHOR_REPORT_SHA = 'd6d44668ab01f31cfb6ea7f20dbc60e085338ffa8365b36c33354e9822bc9528'
REFERENCE_MODES = {'100644': 0o600, '100755': 0o700}
STANDARD_MODES = {'100644': 0o644, '100755': 0o755}
STAT_FIELDS = ('st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_gid', 'st_nlink', 'st_size', 'st_mtime_ns', 'st_ctime_ns')
env = {**os.environ, 'GIT_TERMINAL_PROMPT': '0', 'GIT_OPTIONAL_LOCKS': '0', 'GIT_NO_LAZY_FETCH': '1'}
request_raw = sys.stdin.buffer.read()
request = json.loads(request_raw)
assert request['schema'] == 'hepta.f25.original-five.materialization-input.v1'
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


assert not BASE.exists() and not BASE.is_symlink()
assert git(PRIOR, 'rev-parse', 'HEAD').decode().strip() == REFERENCE_HEAD
assert git(PRIOR, 'rev-parse', 'HEAD^{tree}').decode().strip() == REFERENCE_TREE
assert not git(PRIOR, 'status', '--porcelain', '--untracked-files=all').strip()
assert git(AUTHORED, 'rev-parse', 'HEAD').decode().strip() == OLD
before_raw, _ = physical(EVIDENCE / 'source-before.json')
after_raw, _ = physical(EVIDENCE / 'source-after.json')
author_raw, _ = physical(EVIDENCE / 'report.json')
assert hashlib.sha256(before_raw).hexdigest() == BEFORE_INVENTORY_SHA
assert hashlib.sha256(after_raw).hexdigest() == AFTER_INVENTORY_SHA
assert hashlib.sha256(author_raw).hexdigest() == AUTHOR_REPORT_SHA
before, after, author = (json.loads(raw) for raw in (before_raw, after_raw, author_raw))
assert author['passed'] and author['after_files'] == 8600
assert len(before) == len(after) == 8600
assert sum(row['bytes'] for row in before) == 563788399
assert sum(row['bytes'] for row in after) == 563857282
old_map = {row['path']: row for row in before}
new_map = {row['path']: row for row in after}
changes = {name for name, row in new_map.items() if old_map.get(name) != row}
assert changes == {row['path'] for row in request['changes']} and len(changes) == 4
assert set(git(AUTHORED, 'diff', '--name-only').decode().splitlines()) == changes
assert git(AUTHORED, 'ls-files', '--others', '--exclude-standard').decode().splitlines() == []
reference_raw, _ = physical(REFERENCE_INVENTORY)
assert hashlib.sha256(reference_raw).hexdigest() == REFERENCE_INVENTORY_SHA
reference_before = json.loads(reference_raw)
assert len(reference_before) == 8599 and sum(row['bytes'] for row in reference_before) == 563683947
reference_metadata_before = check_files(PRIOR, reference_before, REFERENCE_MODES)
assert git(PRIOR, 'rev-parse', OLD + '^{tree}').decode().strip() == OLD_TREE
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
authored_metadata_before = check_files(AUTHORED, after, STANDARD_MODES)
BASE.mkdir(mode=0o700)
started = time.monotonic_ns()
(BASE / 'materialization-input.json').write_bytes(request_raw)
(BASE / 'source-transfer.pack').write_bytes(pack)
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
assert len(rows) == 8600 and sum(row['bytes'] for row in rows) == 563857282
assert sorted(rows, key=lambda row: row['path']) == after
assert not git(ROOT, 'status', '--porcelain', '--untracked-files=all').strip()
reference_metadata_after = check_files(PRIOR, reference_before, REFERENCE_MODES)
authored_metadata_after = check_files(AUTHORED, after, STANDARD_MODES)
assert reference_metadata_before == reference_metadata_after
assert authored_metadata_before == authored_metadata_after
assert not git(PRIOR, 'status', '--porcelain', '--untracked-files=all').strip()
assert git(PRIOR, 'rev-parse', 'HEAD').decode().strip() == REFERENCE_HEAD
assert git(AUTHORED, 'rev-parse', 'HEAD').decode().strip() == OLD
venv = BASE / 'package-venv-v1'
subprocess.run(['/usr/bin/python3', '-m', 'venv', '--without-pip', str(venv)], env=env, check=True, timeout=60)
python_identity = subprocess.check_output([str(venv / 'bin/python'), '-I', '-c', 'import json,sys;print(json.dumps({"version":sys.version,"executable":sys.executable,"base_executable":sys._base_executable,"prefix":sys.prefix,"base_prefix":sys.base_prefix}))'], env=env, timeout=10)
assert Path('/usr/bin/clang-20').is_file()
(BASE / 'python-environment.json').write_bytes(python_identity)
inventory = (json.dumps(rows, sort_keys=True, indent=2) + '\n').encode()
(BASE / 'source-before.json').write_bytes(inventory)
(BASE / 'run_original_five.py').write_bytes(driver)
metadata_record = {'schema': 'hepta.f25.original-five-materialization-posix-stamps.v1',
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
report = {'schema': 'hepta.hia.f25.original-package-prepare.v1', 'head': HEAD, 'tree': TREE,
          'worktree': str(ROOT), 'source_files': len(rows), 'source_bytes': sum(row['bytes'] for row in rows),
          'all_git_blobs_verified': True, 'prior_f23_head_unchanged_and_all_bytes_clean': True,
          'actual_authoring_source_all_8600_bytes_unchanged': True,
          'exact_f24_parent_git_tree_all_8600_entries_verified': True,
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
