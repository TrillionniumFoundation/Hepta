"""Pure-data source tree, source-observation and original-result custody checks."""
from pathlib import Path
import hashlib, json, stat, difflib, ast
B = Path(__file__).resolve().parent
OLD = B.parent / 'current-budgeted-cfg-001'

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def save(name, value):
    (B / name).write_bytes(json.dumps(value, sort_keys=True, indent=2).encode() + b'\n')

def tree(rows):
    root = {}
    for row in rows:
        node = root
        parts = row['path'].split('/')
        for part in parts[:-1]:
            node = node.setdefault(part, {})
        assert parts[-1] not in node
        node[parts[-1]] = row
    def digest(node):
        entries = []
        for name, value in node.items():
            directory = 'path' not in value
            mode, sha = ('40000', digest(value)) if directory else (value['mode'], value['sha'])
            entries.append(((name + ('/' if directory else '')).encode(),
                            mode.encode() + b' ' + name.encode() + b'\0' + bytes.fromhex(sha)))
        raw = b''.join(value for _, value in sorted(entries))
        return hashlib.sha1(b'tree ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
    return digest(root)

base = json.loads((OLD / 'BASE_TREE.json').read_bytes())
oldrows = [row for row in base['tree'] if row['type'] == 'blob']
assert tree(oldrows) == '11e74c2e27f651d7b3fab2c2b72fa84f4b643378'
oldreview = json.loads((OLD / 'SOURCE_TREE_REVIEW.json').read_bytes())
rows = sorted(oldrows + oldreview['added'], key=lambda row: row['path'])
assert len(rows) == 11372 and sum(row['size'] for row in rows) == 723483606
assert tree(rows) == '4f653dbc0cd7a87a71e23aaa3c71de978972ce3b'
save('BASE_TREE.json', {'sha': tree(rows), 'truncated': False, 'tree': rows})
retained = json.loads((B / 'RETAINED_SOURCE.json').read_bytes())['files']
retained_paths = {row['path'] for row in retained}
new, profile_diff, source_diff = [], '', ''
for path in sorted((B / 'source').rglob('*')):
    if not path.is_file():
        continue
    rel = path.relative_to(B / 'source').as_posix()
    raw = path.read_bytes()
    if rel in retained_paths:
        row = next(item for item in retained if item['path'] == rel)
        assert pin(raw) == {key: row[key] for key in ('bytes', 'sha256', 'git_blob')}
        assert stat.S_IMODE(path.stat().st_mode) == row['mode']
        continue
    mode = stat.S_IMODE(path.stat().st_mode)
    assert mode == 0o644
    new.append({'path': rel, 'mode': mode, **pin(raw)})
    text = raw.decode()
    source_diff += ''.join(difflib.unified_diff([], text.splitlines(True), fromfile='/dev/null', tofile='b/' + rel))
    predecessor = OLD / 'source' / rel.replace('budgeted_loop', 'budgeted_cfg').replace('BUDGETED_LOOP', 'BUDGETED_CFG')
    if path.suffix in ('.py', '.md'):
        assert predecessor.is_file()
        profile_diff += ''.join(difflib.unified_diff(predecessor.read_text().splitlines(True), text.splitlines(True),
            fromfile='cfg/' + predecessor.relative_to(OLD / 'source').as_posix(), tofile='loop/' + rel))
    if path.suffix == '.py':
        ast.parse(text)
assert len(new) == 12
assert not {row['path'] for row in rows}.intersection(row['path'] for row in new)
added = [{'path': row['path'], 'mode': '100644', 'type': 'blob', 'sha': row['git_blob'], 'size': row['bytes']} for row in new]
allrows = sorted(rows + added, key=lambda row: row['path'])
sha = tree(allrows)
save('SOURCE_FILES.json', {'base_commit': '9315ae0627557c22330a0b757353dec43538e4a8', 'base_tree': tree(rows),
    'new_files': new, 'changed_old_files': [], 'retained_complete_closure_files_unchanged': 123, 'native_components_run': 0})
save('SOURCE_TREE_REVIEW.json', {'base_commit': '9315ae0627557c22330a0b757353dec43538e4a8', 'base_tree': tree(rows),
    'base_files': len(rows), 'base_bytes': sum(row['size'] for row in rows), 'tree': sha, 'files': len(allrows),
    'bytes': sum(row['size'] for row in allrows), 'full_base_tree_merkle_verified': True, 'added': added,
    'changed_or_removed_base_files': [], 'native_components_run': 0, 'source_and_original_data_only': True})
save('SOURCE_TREE_EXPECTED.json', {'sha': sha, 'truncated': False, 'tree': allrows})
(B / 'SOURCE.diff').write_text(source_diff)
(B / 'PROFILE_DELTA.diff').write_text(profile_diff)
summary = {'source_tree': sha, 'source_files': len(allrows), 'source_bytes': sum(row['size'] for row in allrows),
    'old_123_files_unchanged': True, 'new_paths': 12, 'global_capacity_changes': False, 'old_profile_changed': False,
    'loop_accepted_blocks_per_function': 8, 'retained_cfg_accepted_blocks_per_function': 5,
    'data_only': True, 'native_components_run': 0, 'target_executed': False, 'attempts': {}}
fields = ('st_dev', 'st_ino', 'st_mode', 'st_nlink', 'st_uid', 'st_gid', 'st_size', 'st_mtime_ns', 'st_ctime_ns')
for label, count in [('author', 132), ('controls', 135)]:
    out = B / (label + '-attempt001')
    result = json.loads((out / 'RESULT.json').read_bytes())
    before = json.loads((out / 'SOURCE_BEFORE.json').read_bytes())
    after = json.loads((out / 'SOURCE_AFTER.json').read_bytes())
    assert len(before['files']) == count and len(after['files']) == 135 and not before['errors'] and not after['errors']
    assert result['success'] and result['returncode'] == 0 and result['root_reaped'] and result['group_absent']
    assert result['echild'] and not result['timeout'] and not result['exception']
    assert json.loads((out / 'FROZEN_BEFORE.json').read_bytes()) == json.loads((out / 'FROZEN_AFTER.json').read_bytes())
    for rel, row in after['files'].items():
        path = B / 'source' / rel
        assert pin(path.read_bytes()) == row['pin']
        assert {key: getattr(path.lstat(), key) for key in fields} == row['physical']
    if label == 'controls':
        assert before == after
    summary['attempts'][label] = {'result': pin((out / 'RESULT.json').read_bytes()), 'elapsed_ns': result['elapsed_ns'],
        'before_files': count, 'after_files': 135, 'all_actual_after_bytes_and_physical_stamps_verified': True}
controls = json.loads((B / 'controls-attempt001' / 'CONTROLS_RESULT.json').read_bytes())
assert controls['tests_run'] == 8 and len(controls['selected']) == len(set(controls['selected'])) == 8
assert controls['success'] and not controls['errors'] and not controls['failures'] and not controls['skipped']
summary['controls'] = {key: controls[key] for key in ('tests_run', 'selected', 'errors', 'failures', 'skipped', 'elapsed_ns')}
summary['author'] = json.loads((B / 'author-attempt001' / 'AUTHOR_RESULT.json').read_bytes())
save('SOURCE_ORIGINAL_READBACK.json', summary)
print(json.dumps({'status': 'SOURCE_AND_ORIGINAL_DATA_READBACK_PASS', 'tree': sha, 'files': len(allrows),
    'bytes': sum(row['size'] for row in allrows), 'new_paths': 12, 'controls': 8, 'native_calls': 0}))
