"""Copy a complete pinned F27 source into one private comparison-control tree."""
import base64
import gzip
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
import time

BASE = Path('/home/qian-qi/HeptaRuntimeTasks/hia-f27-vm-comparison-controls-a0c846c577cc-v1')
REFERENCE = Path('/home/qian-qi/HeptaRuntimeTasks/hia-f26-cold-fixed-writes-a0c846c577cc-v2/source')
MANIFEST = REFERENCE.parent / 'source-authoring-v2/evidence/source-after.json'
MANIFEST_SHA = '4d58cbaf417334a4aea4e1ce07329992025f3bc352ae183e827d3a2d58e5fb99'
HEAD = '1d17ce8134866bf737cbdb595f7779a735153e21'
TREE = '54b331580154dbe37902e4cba9ac246a026d9b46'
FIELDS = ('st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_gid', 'st_nlink', 'st_size', 'st_mtime_ns', 'st_ctime_ns')


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def capture(path):
    before = path.lstat()
    assert stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and not path.is_symlink(), str(path)
    raw = path.read_bytes()
    after = path.lstat()
    a = {name: getattr(before, name) for name in FIELDS}
    b = {name: getattr(after, name) for name in FIELDS}
    assert a == b and len(raw) == before.st_size, str(path)
    return raw, b


def create(path, raw, mode=0o600):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, mode)
    with os.fdopen(fd, 'wb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
        os.fchmod(stream.fileno(), mode)


def save(path, obj):
    raw = (json.dumps(obj, sort_keys=True, indent=2) + '\n').encode()
    create(path, raw)
    return pin(raw)


def tree_id(rows):
    root = {}
    for row in rows:
        parts = row['path'].split('/')
        assert all(p not in ('', '.', '..') for p in parts)
        node = root
        for part in parts[:-1]:
            node = node.setdefault(part, {})
        assert parts[-1] not in node and row['mode'] in ('100644', '100755')
        node[parts[-1]] = (row['mode'], row['git_blob'])
    def encode(node):
        entries = []
        for name, value in node.items():
            mode, oid = ('40000', encode(value)) if type(value) is dict else value
            sort = name.encode() + (b'/' if mode == '40000' else b'')
            entries.append((sort, mode.encode() + b' ' + name.encode() + b'\0' + bytes.fromhex(oid)))
        raw = b''.join(value for _, value in sorted(entries))
        return hashlib.sha1(b'tree ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
    return encode(root)


def main():
    started = time.monotonic_ns()
    payload_raw = sys.stdin.buffer.read(1024 * 1024 + 1)
    assert len(payload_raw) <= 1024 * 1024
    payload = json.loads(payload_raw)
    assert payload['schema'] == 'hepta.vm.current-comparison.source-controls-input.v1'
    assert payload['head'] == HEAD and payload['tree'] == TREE
    assert not BASE.exists() and not BASE.is_symlink()
    manifest_raw, manifest_stamp = capture(MANIFEST)
    assert hashlib.sha256(manifest_raw).hexdigest() == MANIFEST_SHA
    rows = json.loads(manifest_raw)
    assert len(rows) == 8603 and tree_id(rows) == TREE
    by_name = {row['path']: row for row in rows}
    assert len(by_name) == len(rows)
    for row in payload['original_sources']:
        assert by_name[row['path']]['git_blob'] == row['git_blob'], row['path']
    assert by_name['tools/hia_selfhost_process_owner.py']['git_blob'] == '6f600ab75894859b9840c0311cc8891a67b6c53a'
    BASE.mkdir(mode=0o700)
    output = BASE / 'materialization'
    output.mkdir(mode=0o700)
    create(output / 'input.json', payload_raw)
    create(output / 'original-source-manifest.json', manifest_raw)
    reference_before = []
    copied = []
    for row in rows:
        name = row['path']
        raw, stamp = capture(REFERENCE / name)
        assert pin(raw) == {k: row[k] for k in ('bytes', 'sha256', 'git_blob')}, name
        assert bool(stamp['st_mode'] & stat.S_IXUSR) == (row['mode'] == '100755'), name
        reference_before.append({'path': name, 'pin': pin(raw), 'stamp': stamp})
        destination = BASE / 'source' / name
        create(destination, raw, 0o755 if row['mode'] == '100755' else 0o644)
        copied_raw, copied_stamp = capture(destination)
        assert copied_raw == raw
        assert (copied_stamp['st_ino'], copied_stamp['st_dev']) != (stamp['st_ino'], stamp['st_dev'])
        copied.append({'path': name, 'mode': row['mode'], **pin(copied_raw)})
    assert copied == rows and tree_id(copied) == TREE
    overlays = payload['overlays']
    assert len(overlays) == 4 and {row['path'] for row in overlays} == {
        'hepta/hia_program_runtime.py', 'hepta/hia_program_runtime_dispatch.py',
        'hepta/hia_reference_runtime_sources.py', 'tests/test_hia_program_runtime_opcode_membership.py'}
    changes = []
    for row in overlays:
        target = BASE / 'source' / row['path']
        old, old_stamp = capture(target)
        assert pin(old) == row['before']
        new = base64.b64decode(row['content_base64'], validate=True)
        assert pin(new) == row['after']
        with target.open('wb') as stream:
            stream.write(new)
            stream.flush()
            os.fsync(stream.fileno())
        assert capture(target)[0] == new
        changes.append({'path': row['path'], 'before': row['before'], 'after': row['after'],
                        'before_base64': base64.b64encode(old).decode(), 'after_base64': row['content_base64']})
        by_name[row['path']] = {'path': row['path'], 'mode': by_name[row['path']]['mode'], **pin(new)}
    candidate = sorted(by_name.values(), key=lambda row: row['path'])
    assert len(candidate) == 8603
    controls = BASE / 'controls'
    controls.mkdir(mode=0o700)
    for row in payload['observer_files']:
        assert row['name'] in ('test_current_comparison.py', 'run_tests.py', 'run_owned_controls.py', 'plan.json')
        raw = base64.b64decode(row['content_base64'], validate=True)
        assert pin(raw) == row['pin']
        create(controls / row['name'], raw)
    assert len(payload['observer_files']) == 4
    reference_after = []
    for row in rows:
        raw, stamp = capture(REFERENCE / row['path'])
        reference_after.append({'path': row['path'], 'pin': pin(raw), 'stamp': stamp})
    assert reference_before == reference_after
    assert capture(MANIFEST) == (manifest_raw, manifest_stamp)
    metadata = {'fields': FIELDS, 'reference_before': reference_before, 'reference_after': reference_after,
                'all_reference_bytes_and_stamps_equal': True}
    raw_metadata = (json.dumps(metadata, sort_keys=True, indent=2) + '\n').encode()
    create(output / 'reference-stamps.json.gz', gzip.compress(raw_metadata, mtime=0))
    save(output / 'candidate-source-index.json', candidate)
    save(output / 'changes.json', changes)
    report = {'schema': 'hepta.vm.current-comparison.materialization.v1', 'status': 'PASS_SOURCE_MATERIALIZATION',
              'head': HEAD, 'source_tree': TREE, 'candidate_tree': tree_id(candidate), 'source_files': len(rows),
              'source_bytes': sum(row['bytes'] for row in rows), 'candidate_bytes': sum(row['bytes'] for row in candidate),
              'source_role': 'complete physical copy of exact F27 tracked content; no Git checkout claim',
              'reference_role': 'actual F27 author worktree; its HEAD remains F26 and is not represented as clean F27',
              'all_source_blobs_verified': True, 'reference_all_bytes_and_nine_stamps_equal': True,
              'reference_stamps_raw': pin(raw_metadata), 'reference_stamps_gzip': pin((output / 'reference-stamps.json.gz').read_bytes()),
              'candidate_source_index': pin((output / 'candidate-source-index.json').read_bytes()),
              'changes': pin((output / 'changes.json').read_bytes()), 'input': pin(payload_raw),
              'tests_executed': False, 'native_executed': False, 'elapsed_ns': time.monotonic_ns() - started,
              'python': {'version': sys.version, 'executable': sys.executable, 'base_prefix': sys.base_prefix},
              'tmpdir_changed': False}
    save(output / 'report.json', report)
    print(json.dumps(report, sort_keys=True), flush=True)


if __name__ == '__main__':
    main()
