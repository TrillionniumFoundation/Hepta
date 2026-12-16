"""Retain exact existing data; no project module or product is invoked."""
from pathlib import Path
import base64, difflib, gzip, hashlib, io, json, os, stat, tarfile

SOURCE = Path('/tmp/hia-current-core-package-binder-normal-001')
ORIGINAL = SOURCE / 'normal-author-001'
DEST = Path('/workspace/scratch/38b49c2e4241/platform-38b4/current-core-package-binder-normal-001')
OLD = Path('/workspace/scratch/38b49c2e4241/platform-38b4/current-core-package-normal-001/publication-runner')
HEAD = 'd241027c698f06225dbbc3f788a2546f2bdd2073'
HISTORY = 'outputs/tests/fixtures/hia_build_profile_current_package_history_v1.json.gz'
EXPECTED = {'bytes': 13538321, 'sha256': 'af48929a5a8a52826a255805844fae171095f820313f56c89244786dc713e983', 'git_blob': '13eb3818a5a89d537403db2b39cdc4c032af850f'}

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(), 'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def stamp(s):
    return [s.st_dev, s.st_ino, s.st_mode, s.st_nlink, s.st_uid, s.st_gid, s.st_size, s.st_mtime_ns, s.st_ctime_ns]

def take(path):
    before = path.lstat()
    assert stat.S_ISREG(before.st_mode) and before.st_nlink == 1
    raw = path.read_bytes()
    assert stamp(before) == stamp(path.lstat()) and len(raw) == before.st_size
    return raw, stamp(before)

def write(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as handle:
        handle.write(raw); handle.flush(); os.fsync(handle.fileno())
    assert path.read_bytes() == raw

def save(path, value):
    write(path, (json.dumps(value, indent=2, sort_keys=True) + '\n').encode())

assert os.statvfs('/workspace').f_bavail * os.statvfs('/workspace').f_frsize > (256 << 20) + (48 << 20)
DEST.mkdir(exist_ok=False)
names = sorted(p.relative_to(ORIGINAL).as_posix() for p in ORIGINAL.rglob('*') if p.is_file())
assert len(names) == 20 and HISTORY in names
raws = {}; states = {}; members = []
for name in names:
    raw, physical = take(ORIGINAL / name)
    raws[name] = raw; states[name] = physical
    members.append({'path': name, **pin(raw), 'mode': stat.S_IMODE((ORIGINAL / name).lstat().st_mode), 'physical': physical})
assert pin(raws[HISTORY]) == EXPECTED
write(DEST / 'history-original.json.gz', raws[HISTORY])
manifest = {'schema': 'hepta.current-core-package-original-files.v1', 'source_input': HEAD, 'files': 20, 'bytes': sum(row['bytes'] for row in members), 'members': members, 'history_separately_retained': HISTORY}
save(DEST / 'ORIGINAL_FILES.json', manifest)
unique = {pin(raw)['git_blob']: raw for name, raw in raws.items() if name != HISTORY}
cas_index = {'schema': 'hepta.lossless-original-content-addressed-archive.v1', 'files': [row for row in members if row['path'] != HISTORY], 'contents': [{'path': 'blobs/' + sha, **pin(raw)} for sha, raw in sorted(unique.items())]}
archive = DEST / 'NORMAL_ORIGINALS_EXCEPT_HISTORY.cas.tar.gz'
with archive.open('xb') as target:
    with gzip.GzipFile(fileobj=target, mode='wb', filename='', mtime=0, compresslevel=9) as gz:
        with tarfile.open(fileobj=gz, mode='w|', format=tarfile.USTAR_FORMAT) as tar:
            contents = {'INDEX.json': (json.dumps(cas_index, indent=2, sort_keys=True) + '\n').encode(), **{'blobs/' + sha: raw for sha, raw in unique.items()}}
            for name, raw in sorted(contents.items()):
                entry = tarfile.TarInfo(name); entry.size = len(raw); entry.mode = 0o644; entry.uid = entry.gid = entry.mtime = 0; entry.uname = entry.gname = ''
                tar.addfile(entry, io.BytesIO(raw))
    target.flush(); os.fsync(target.fileno())
with tarfile.open(archive, 'r:gz') as tar:
    assert {row.name for row in tar.getmembers()} == set(contents)
    for row in tar.getmembers():
        assert row.isfile() and tar.extractfile(row).read() == contents[row.name]
    for name in names:
        if name != HISTORY:
            assert tar.extractfile('blobs/' + pin(raws[name])['git_blob']).read() == raws[name]
publication = DEST / 'publication-data'; publication.mkdir()
text = base64.b64encode(raws[HISTORY]); parts = []
for number, offset in enumerate(range(0, len(text), 1 << 20)):
    raw = text[offset:offset + (1 << 20)]; path = f'fragment-{number:03}.b64'
    write(publication / path, raw); parts.append({'path': path, **pin(raw)})
assert len(parts) == 18
assert b''.join((publication / row['path']).read_bytes() for row in parts) == text
transport = {'schema': 'hepta.normal-package-history.transport.v1', 'source_input': HEAD, 'data_path': HISTORY.removeprefix('outputs/'), **EXPECTED, 'parts': parts, 'scope': 'Exact original data publication only; no source or native execution.'}
save(publication / 'manifest.json', transport)
runner = DEST / 'publication-runner'; runner.mkdir()
old_script = (OLD / 'publish_hia_package_data.py').read_text()
replacements = [
    ('d2eadc1e5007f3b3929e5e555892c97b48c480f2', EXPECTED['git_blob']),
    ('d61d0c90abfb30dcfabd651b5724cde5dff245a645d257ebd4c13c064f521fbd', EXPECTED['sha256']),
    ('EXPECTED_BYTES = 13538265', 'EXPECTED_BYTES = 13538321'),
    ('e9ea19974eaf98f2837f21970270e56ac69a416f', HEAD),
]
new_script = old_script
for old, new in replacements:
    assert new_script.count(old) == 1; new_script = new_script.replace(old, new)
inverse = new_script
for old, new in reversed(replacements):
    assert inverse.count(new) == 1; inverse = inverse.replace(new, old)
assert inverse == old_script
old_workflow = (OLD / 'publish-hia-package-data.yml').read_text()
old_branch = 'audit/hia-current-core-package-data-publish-38b4-v1'
new_branch = 'audit/hia-current-core-package-binder-data-publish-38b4-v1'
assert old_workflow.count(old_branch) == 1
new_workflow = old_workflow.replace(old_branch, new_branch)
for name, raw in [('publish_hia_package_data.py', new_script.encode()), ('publish-hia-package-data.yml', new_workflow.encode()), ('manifest.json', (publication / 'manifest.json').read_bytes())]:
    write(runner / name, raw)
write(runner / 'SOURCE.diff', ''.join(difflib.unified_diff(old_script.splitlines(True), new_script.splitlines(True), fromfile='old/publish_hia_package_data.py', tofile='new/publish_hia_package_data.py')).encode())
write(runner / 'WORKFLOW.diff', ''.join(difflib.unified_diff(old_workflow.splitlines(True), new_workflow.splitlines(True), fromfile='old/workflow.yml', tofile='new/workflow.yml')).encode())
save(runner / 'STATIC_REVIEW.json', {'scope': 'Data transport only; no runner/ref created or product execution', 'source_input': HEAD, 'full_inverse_equal': True, 'publisher_changes': replacements, 'workflow_only_change': [old_branch, new_branch], 'original_publisher': pin(old_script.encode()), 'new_publisher': pin(new_script.encode()), 'original_workflow': pin(old_workflow.encode()), 'new_workflow': pin(new_workflow.encode()), 'parts': 18, 'data': EXPECTED})
for sub in ['observer', 'readback-001', 'input-recovery-001', 'source-transition-001']:
    for path in sorted((SOURCE / sub).glob('*')):
        if not path.is_file() or path.stat().st_size > 70000: continue
        write(DEST / sub / path.name, take(path)[0])
write(DEST / 'normal-RESULT.json', raws['RESULT.json'])
for name in names:
    raw, physical = take(ORIGINAL / name)
    assert raw == raws[name] and physical == states[name]
record = {'schema': 'hepta.normal-package-data-custody.v1', 'status': 'PASS', 'source_input': HEAD, 'original_files': 20, 'original_bytes': manifest['bytes'], 'archive': pin(archive.read_bytes()), 'archive_index': pin(contents['INDEX.json']), 'archive_content_count': len(unique), 'archive_logical_files': 19, 'history': EXPECTED, 'parts': parts, 'full_before_after_equal': True, 'all_19_archive_files_reconstructed': True, 'normal_author_or_control_reexecuted': False, 'reader_session_21795': {'recovery': 'Original final RESULT exists and is complete PASS; the completed session is no longer registered. No reader replay.', 'poll_error': 'Unknown process id 21795'}}
save(DEST / 'CUSTODY_READBACK.json', record)
print(json.dumps({'destination': str(DEST), 'original_files': 20, 'archive': record['archive'], 'history': EXPECTED, 'publisher': pin(new_script.encode()), 'workflow': pin(new_workflow.encode()), 'parts': len(parts), 'workspace_free': os.statvfs('/workspace').f_bavail * os.statvfs('/workspace').f_frsize}))
