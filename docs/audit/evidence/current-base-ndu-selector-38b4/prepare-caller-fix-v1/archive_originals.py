"""Pure-data custody of the one completed preparation-caller source gate."""
import base64
import hashlib
import json
import stat
import zipfile
from pathlib import Path

TASK = Path('/tmp/runtime-current-base-prepare-fix-001')
OUT = TASK / 'custody'
OUT.mkdir(exist_ok=False)

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def write(name, value):
    raw = (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()
    (OUT / name).write_bytes(raw)
    return pin(raw)

def tree_id(rows):
    root = {}
    for name, row in rows.items():
        at = root
        parts = name.split('/')
        for part in parts[:-1]:
            at = at.setdefault(part, {})
        at[parts[-1]] = ('100755' if row['mode'] & 0o111 else '100644', row['git_blob'])
    def encode(node):
        rows = []
        for name, value in node.items():
            if type(value) is dict:
                mode, sha, order = '40000', encode(value), name.encode() + b'/'
            else:
                mode, sha = value
                order = name.encode()
            rows.append((order, mode.encode() + b' ' + name.encode() + b'\0' + bytes.fromhex(sha)))
        raw = b''.join(row[1] for row in sorted(rows))
        return hashlib.sha1(b'tree ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
    return encode(root)

before = json.loads((TASK / 'source-controls-001/SOURCE_BEFORE.json').read_bytes())
after = json.loads((TASK / 'source-controls-001/SOURCE_AFTER.json').read_bytes())
expected = json.loads((TASK / 'EXPECTED_FILES.json').read_bytes())
result = json.loads((TASK / 'source-controls-001/RESULT.json').read_bytes())
assert before == after and before['errors'] == {}
rows = after['files']
assert len(rows) == len(expected) == 11353
assert sum(row['bytes'] for row in rows.values()) == 722507316
assert {name: {k: row[k] for k in ('bytes', 'git_blob', 'mode')} for name, row in rows.items()} == expected
assert tree_id(rows) == '360c2b139b4aee811c7c70a15998734065d72410'
assert result['status'] == 'PASS' and result['tests']['run'] == 8 and result['tests']['skip'] == 0
assert result['call']['successful'] and result['call']['returncode'] == 0 and not result['call']['timed_out']
assert result['call']['timeout_seconds'] == 180 and result['call']['cleanup_grace_seconds'] == [3, 3]
for stream in ('stdout', 'stderr'):
    assert pin((TASK / 'source-controls-001/controls' / stream).read_bytes()) == result['call'][stream]
assert json.loads((TASK / 'source-controls-001/controls/RESULT.json').read_bytes()) == result['call']

names = []
for child in sorted(TASK.iterdir()):
    if child.name in ('checkout', 'custody'):
        continue
    if child.is_file():
        names.append(child.relative_to(TASK).as_posix())
    elif child.is_dir():
        names.extend(p.relative_to(TASK).as_posix() for p in sorted(child.rglob('*')) if p.is_file())
assert len(names) == len(set(names))
members = []
archive = OUT / 'SOURCE_CONTROL_ORIGINALS.zip'
with zipfile.ZipFile(archive, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for name in sorted(names):
        path = TASK / name
        info = path.lstat()
        assert stat.S_ISREG(info.st_mode) and not path.is_symlink()
        raw = path.read_bytes()
        z.write(path, name)
        members.append({'name': name, 'mode': stat.S_IMODE(info.st_mode), **pin(raw)})
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    assert z.namelist() == [r['name'] for r in members]
    for row in members:
        assert pin(z.read(row['name'])) == {k: row[k] for k in ('bytes', 'sha256', 'git_blob')}
raw = archive.read_bytes()
(OUT / 'SOURCE_CONTROL_ORIGINALS.zip.b64').write_bytes(base64.b64encode(raw))
write('MEMBERS.json', members)
summary = {
    'schema': 'hepta.prepare-caller-source-control-custody.v1',
    'status': 'FULL_ORIGINAL_BYTES_READBACK_PASS',
    'archive_kind': 'derived lossless ZIP of local originals; not an Actions artifact',
    'archive': pin(raw), 'members': len(members),
    'expanded_bytes': sum(r['bytes'] for r in members),
    'source_head': result['source_head'], 'source_tree': tree_id(rows),
    'source_files': len(rows), 'source_bytes': sum(r['bytes'] for r in rows.values()),
    'full_physical_source_maps_equal': True, 'tests': result['tests'],
    'call_wall_ns': result['call']['wall_ns'], 'outer_wall_ns': result['wall_ns'],
    'timeout_seconds': 180, 'cleanup_grace_seconds': [3, 3],
    'historical_descendant_inventory_complete': False,
    'native_executed': False, 'normal_preparation_executed': False,
    'prior_materialization_verifier_failure_preserved': json.loads((TASK / 'MATERIALIZATION.json').read_bytes())['earlier_verification'],
}
write('READBACK.json', summary)
selected = {}
for name in names:
    raw = (TASK / name).read_bytes()
    if len(raw) < 30000:
        selected[name] = {'content': raw.decode(), **pin(raw)}
for name in ('MEMBERS.json', 'READBACK.json'):
    raw = (OUT / name).read_bytes()
    selected['custody/' + name] = {'content': raw.decode(), **pin(raw)}
(OUT / 'SELECTED_TEXTS.json').write_text(json.dumps(selected, sort_keys=True))
print(json.dumps(summary, sort_keys=True))
