from pathlib import Path
import argparse, hashlib, json, os, stat, subprocess, tarfile

parser = argparse.ArgumentParser()
parser.add_argument('--source', type=Path, required=True)
parser.add_argument('--derivation', type=Path, required=True)
parser.add_argument('--observer', type=Path, required=True)
parser.add_argument('--operator-terminal', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
a = parser.parse_args()
source = a.source.resolve(strict=True)
derivation = a.derivation.resolve(strict=True)
observer = a.observer.resolve(strict=True)
parent = '17cd3de53a8da933cbe3425a3e5e11c2469c747e'
parent_tree = 'af2d4aac2771c2867d3b4ab1657e191ef795f538'
expected_job = '1a25763eca3-e37d-1e1c2'
expected_digest = '74ea7d1058961f67eb5c6d2a2fcd8559dc2a82fdc6e67894bc4949d605c56c97'

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}

def read_regular(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    with os.fdopen(fd, 'rb') as stream:
        first = os.fstat(stream.fileno())
        assert stat.S_ISREG(first.st_mode) and first.st_nlink == 1, str(path)
        raw = stream.read()
        last = os.fstat(stream.fileno())
    ident = lambda s: (s.st_dev, s.st_ino, s.st_mode, s.st_size, s.st_mtime_ns, s.st_ctime_ns)
    assert ident(first) == ident(last) == ident(path.lstat()), str(path)
    return raw, first

def git(*args, raw=None, index=None):
    env = dict(os.environ, GIT_OPTIONAL_LOCKS='0', GIT_NO_LAZY_FETCH='1', GIT_TERMINAL_PROMPT='0')
    if index is not None:
        env['GIT_INDEX_FILE'] = str(index)
    return subprocess.check_output(['/usr/bin/git', '--no-replace-objects', '-C', str(source), *args], input=raw, env=env, timeout=60)

terminal_raw, _ = read_regular(a.operator_terminal)
terminal = json.loads(terminal_raw)
assert terminal['job_id'] == expected_job and terminal['state'] == 'succeeded' and terminal['exit_code'] == 0
assert terminal['output_complete'] is True and terminal['output_durable'] is True and terminal['terminal_publication_confirmed'] is True
assert terminal['timed_out'] is False and terminal['cancelled'] is False
report_raw, _ = read_regular(observer / 'RESULT.json')
report = json.loads(report_raw)
assert report['passed'] is True and report['head'] == parent and report['tree'] == parent_tree
assert report['source'] == str(source) and report['output'] == str(derivation) and report['observer'] == str(observer)
assert report['source_before_after_equal'] is True and report['aggregate_seconds'] <= 1200
assert report['original_aggregate_budget_seconds'] == 1200 and report['original_constructor_budget_seconds'] == [180, 3, 360]
assert report['all_fifteen_operator_run_blocks_passed'] is True and len(report['phases']) == 15
assert all(row['status'] == 'PASSED' and row['exit_code'] == 0 and row['timed_out'] is False for row in report['phases'])
for row in report['phases']:
    assert row['executed'] is True and row['phase_finished_within_absolute_deadline'] is True
    owner = row['process_ownership']
    assert owner['complete'] is True and owner['observed_echild'] is True
    assert not owner['live_children_killed'] and not owner['remaining_direct_children'] and not owner['errors'] and not owner['interrupted_signals']
for field in ('terminal_process_ownership_before_source_seal', 'terminal_process_ownership'):
    assert report[field]['complete'] is True and report[field]['observed_echild'] is True and not report[field]['live_children_killed']
    assert not report[field]['remaining_direct_children'] and not report[field]['errors'] and not report[field]['interrupted_signals']
delivery_raw, _ = read_regular(derivation / 'delivery-manifest.json')
delivery = json.loads(delivery_raw)
assert delivery['schema'] == 'hepta.audit.operator-native-derivation-delivery.v1' and delivery['passed'] is True
assert delivery['source']['head'] == parent and delivery['source']['tree'] == parent_tree
assert delivery['github_run_id'] is None and delivery['github_run_attempt'] is None
assert delivery['original_github_delivery_block_executed'] is False and delivery['source_derivation_only'] is True
assert delivery['whole_cold_qualified'] is False and delivery['whole_native_delivery_qualified'] is False
operator = delivery['operator_execution']
assert operator['id'] == expected_job and operator['request_digest'] == expected_digest
files = delivery['files']
expected_delivery_paths = {
    'native/bootstrap/linux-x86_64/bin/hia-cold-build',
    'native/bootstrap/linux-x86_64/bin/hia-cold-process-owner',
    'native/bootstrap/linux-x86_64/bin/hia-cold-qualification-driver',
    'native/bootstrap/linux-x86_64/bin/hia-independent-subprocess',
    'native/bootstrap/linux-x86_64/bin/hia-seed-assembly',
    'native/bootstrap/linux-x86_64/bin/hia-seed-backend',
    'native/bootstrap/linux-x86_64/bin/hia-seed-filter-pack',
    'native/bootstrap/linux-x86_64/bin/hia-seed-projector',
    'native/bootstrap/linux-x86_64/manifest.json',
    'native/frontend/linux-x86_64/bin/hia-native-distribution',
    'native/frontend/linux-x86_64/bin/hia-subprocess-wheel',
    'native/frontend/linux-x86_64/manifest.json',
    'native/frontend/linux-x86_64/sources.hiasxm',
}
assert len(files) == 13 and set(files) == expected_delivery_paths
before_raw, _ = read_regular(observer / 'INPUTS-before.json')
after_raw, _ = read_regular(observer / 'INPUTS-after.json')
assert before_raw == after_raw
source_inputs = json.loads(before_raw)
assert source_inputs['head'] == parent and source_inputs['tree'] == parent_tree
assert type(source_inputs['files']) is list and len(source_inputs['files']) == 9324
prior_rows = {row['path']: row for row in source_inputs['files']}
assert len(prior_rows) == 9324 and sum(row['bytes'] for row in prior_rows.values()) == 600290683
prior_git = {}
for entry in git('ls-tree', '-r', '-z', parent).split(b'\0'):
    if not entry:
        continue
    meta, name = entry.split(b'\t', 1)
    mode, kind, blob = meta.decode().split()
    assert kind == 'blob'
    prior_git[name.decode()] = (mode, blob)
assert prior_git == {name: (row['git_mode'], row['git_blob']) for name, row in prior_rows.items()}
assert git('rev-parse', 'HEAD').decode().strip() == parent and git('write-tree').decode().strip() == parent_tree
assert git('status', '--porcelain=v1', '-z') == b''
active_index_before = pin((source / '.git/index').read_bytes())
out = a.output.resolve(strict=False)
out.mkdir(mode=0o700, parents=False, exist_ok=False)
index = out / 'INDEX.private'
git('read-tree', parent, index=index)
rows = dict(prior_rows)
changed = {}
updates = []
for name, expected in sorted(files.items()):
    assert Path(name).is_relative_to('native') and '..' not in Path(name).parts and name in prior_rows
    raw, info = read_regular(derivation / 'delivery' / name)
    assert pin(raw) == {key: expected[key] for key in ('bytes', 'sha256')} and stat.S_IMODE(info.st_mode) == expected['mode']
    blob = hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
    assert blob == expected['git_blob'] and expected['git_mode'] in ('100644', '100755')
    assert git('hash-object', '-w', '--stdin', raw=raw).decode().strip() == blob
    updates.append((expected['git_mode'] + ' ' + blob + '\t' + name + '\0').encode())
    current = {'path': name, **pin(raw), 'git_blob': blob, 'git_mode': expected['git_mode'], 'mode': 0o755 if expected['git_mode'] == '100755' else 0o644}
    rows[name] = current
    if current != prior_rows[name]:
        changed[name] = current
        target = out / 'changed' / name
        target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with target.open('xb') as stream:
            stream.write(raw)
        target.chmod(current['mode'])
git('update-index', '-z', '--index-info', raw=b''.join(updates), index=index)
tree = git('write-tree', index=index).decode().strip()
actual = {}
for entry in git('ls-tree', '-r', '-z', tree).split(b'\0'):
    if not entry:
        continue
    meta, name = entry.split(b'\t', 1)
    mode, kind, blob = meta.decode().split()
    assert kind == 'blob'
    actual[name.decode()] = (mode, blob)
assert actual == {name: (row['git_mode'], row['git_blob']) for name, row in rows.items()}
assert pin((source / '.git/index').read_bytes()) == active_index_before
assert git('rev-parse', 'HEAD').decode().strip() == parent and git('write-tree').decode().strip() == parent_tree
assert git('status', '--porcelain=v1', '-z') == b''
archive = out / 'changed.tar.xz'
with tarfile.open(archive, 'x:xz', format=tarfile.USTAR_FORMAT) as tar:
    for name in sorted(changed):
        tar.add(out / 'changed' / name, arcname=name, recursive=False)
with tarfile.open(archive, 'r:xz') as tar:
    assert set(tar.getnames()) == set(changed)
    for member in tar.getmembers():
        raw = tar.extractfile(member).read()
        assert member.isfile() and pin(raw) == {key: changed[member.name][key] for key in ('bytes', 'sha256')}
        assert member.mode == changed[member.name]['mode']
full = (json.dumps({'base': parent, 'tree': tree, 'files': [rows[name] for name in sorted(rows)]}, sort_keys=True, indent=2) + '\n').encode()
with (out / 'FULL-FILES.json').open('xb') as stream:
    stream.write(full)
result = {'schema': 'hepta.audit.native-derived-child-publication.v1', 'source_parent': parent, 'source_parent_tree': parent_tree, 'parents': [parent], 'tree': tree,
          'native_source_derivation_passed': True, 'final_commit_created': False, 'final_head_fresh_cold_qualified': False, 'whole_worker_qualified': False,
          'files': changed, 'changed_paths': len(changed), 'delivery_members': 13, 'complete_source_files': len(rows), 'complete_source_bytes': sum(row['bytes'] for row in rows.values()),
          'operator_terminal': pin(terminal_raw), 'native_observer': pin(report_raw), 'delivery_manifest': pin(delivery_raw), 'full_file_manifest': pin(full), 'archive': pin(archive.read_bytes()),
          'actual_source_head_and_active_index_unchanged': True, 'operator_job_id': expected_job, 'operator_request_digest': expected_digest}
raw = (json.dumps(result, sort_keys=True, indent=2) + '\n').encode()
with (out / 'PUBLICATION.json').open('xb') as stream:
    stream.write(raw)
print(json.dumps({'output': str(out), 'publication': pin(raw), 'tree': tree, 'changed_paths': len(changed), 'complete_source_files': len(rows), 'complete_source_bytes': result['complete_source_bytes']}))
