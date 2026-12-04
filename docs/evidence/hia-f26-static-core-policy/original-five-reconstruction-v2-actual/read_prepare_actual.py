"""Independent read-only verifier for the retained F26 materialization receipts."""
import base64
import gzip
import hashlib
import json
from pathlib import Path
import stat
import time

BASE = Path(__file__).resolve().parent
LIVE = BASE / 'live'
HEAD = '3e09c2e943706e049a8bfdc65a85aaa705ce9e6b'
TREE = 'a1e9a0546f6a5a4c5932a4d1535f991f50087266'
JOB = '1a2416aabac-e37d-9e4a'
REMOTE = '/home/qian-qi/HeptaRuntimeTasks/hia-f26-core-package-a0c846c577cc-v1'
VERSION = '66306:45380194:635162:1796393855847086337:1796393855847086337'
FIELDS = {'st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_gid', 'st_nlink', 'st_size', 'st_mtime_ns', 'st_ctime_ns'}

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def response(path):
    raw = path.read_bytes()
    data = json.loads(raw)
    assert not data.get('isError'), str(path)
    assert len(data['content']) == 1 and data['content'][0]['type'] == 'text'
    return json.loads(data['content'][0]['text'])

started = time.monotonic_ns()
parts = []
chunk_rows = []
for offset in range(0, 635162, 65536):
    matches = []
    for path in sorted(LIVE.glob(f'stamps-{offset}-*.json')):
        if json.loads(path.read_text()).get('isError'):
            continue
        data = response(path)
        raw = base64.b64decode(data['data_base64'], validate=True)
        assert data['offset'] == offset and data['next_offset'] == offset + len(raw)
        assert data['size'] == 635162 and data['version'] == VERSION
        assert data['path'] == REMOTE + '/source-posix-stamps.json.gz'
        assert len(raw) == min(65536, 635162-offset)
        assert data['eof'] is (offset+len(raw) == 635162)
        assert pin(raw)['sha256'] == data['chunk_sha256']
        matches.append(raw)
        chunk_rows.append({'path': path.name, 'response': pin(path.read_bytes()), 'offset': offset, **pin(raw)})
    assert matches and all(raw == matches[0] for raw in matches)
    parts.append(matches[0])
compressed = b''.join(parts)
assert pin(compressed) == {'bytes': 635162, 'sha256': '82059a7e46f1f531dcd7e9e1c5841e9f3a237a47fe16af6d37e5e66aac0c72a3', 'git_blob': '71e20fec0d60e8b06d33aaf73b64cae5996196ff'}
expanded = gzip.decompress(compressed)
assert pin(expanded) == {'bytes': 13721569, 'sha256': '7a4ad57da04d278506e284c9f477f4028802eed659ae75ad847d0d56f861a877', 'git_blob': 'ef3b920bd4e61fb4f20ce9ea26d74409dc776303'}
stamps = json.loads(expanded)
assert stamps['reference_before'] == stamps['reference_after']
assert stamps['authored_before'] == stamps['authored_after']
assert stamps['both_roots_all_recorded_stamps_unchanged'] is True
assert stamps['parent_process_umask_modified'] is False
assert stamps['git_checkout_child_umask'] == '0022'
counts = {}
for name, count in [('reference_before', 8600), ('reference_after', 8600), ('authored_before', 8602), ('authored_after', 8602)]:
    rows = stamps[name]
    assert len(rows) == count and len({row['path'] for row in rows}) == count
    for row in rows:
        m = row['metadata']
        assert set(m) == FIELDS and all(type(v) is int for v in m.values())
        assert m['st_nlink'] == 1 and stat.S_ISREG(m['st_mode'])
        assert stat.S_IMODE(m['st_mode']) == {'100644': 0o644, '100755': 0o755}[row['git_mode']]
    counts[name] = count
small = response(LIVE / 'actual-small-files-read.json')
assert small['truncated'] is False and small['atomic_snapshot'] is False
files = {}
for row in small['files']:
    raw = row['text'].encode()
    assert row['eof'] is True and len(raw) == row['size'] and pin(raw)['sha256'] == row['sha256']
    name = Path(row['path']).name
    assert row['path'] == REMOTE + '/' + name and name not in files
    files[name] = raw
assert set(files) == {'prepare-result.json', 'python-environment.json', 'git-fsck.stdout', 'git-fsck.stderr'}
assert files['git-fsck.stdout'] == files['git-fsck.stderr'] == b''
report = json.loads(files['prepare-result.json'])
identity = json.loads(files['python-environment.json'])
assert report['head'] == HEAD and report['tree'] == TREE
assert report['source_files'] == 8602 and report['source_bytes'] == 563875787
assert report['git_fsck_exit_code'] == 0
for name in ('all_git_blobs_verified', 'fresh_reconstructed_f25_reference_all_bytes_clean', 'actual_authoring_source_all_8602_bytes_unchanged', 'exact_f25_parent_git_tree_all_8600_entries_verified', 'reference_and_authored_stamps_unchanged', 'original_commit_byte_identity'):
    assert report[name] is True
for name in ('missing_original_reference_reused', 'original_shared_object_store_repaired', 'native_commands_started', 'original_five_steps_started', 'tmpdir_changed', 'parent_process_umask_changed', 'full_history_claimed'):
    assert report[name] is False
assert report['inherited_tmpdir_value'] is None and report['host_default_tempdir_observation'] == '/tmp'
assert report['posix_stamp_evidence'] == {'gzip': pin(compressed), 'raw': pin(expanded)}
assert identity['executable'] == REMOTE + '/package-venv-v1/bin/python'
assert identity['base_executable'] == '/usr/bin/python3.14' and identity['version'].startswith('3.14.4 ')
status = response(LIVE / 'prepare-status-readonly-retry1.json')
assert status['job_id'] == JOB and status['state'] == 'succeeded' and status['exit_code'] == 0
assert status['timed_out'] is False and status['output_complete'] is True and status['output_durable'] is True
stream = response(LIVE / 'prepare-read-1.json')
assert stream['job_id'] == JOB
for name, count in [('stdout', 4793), ('stderr', 1865)]:
    item = stream[name]
    raw = bytes.fromhex(item['bytes_hex'])
    assert item['offset'] == 0 and item['next_offset'] == item['size'] == len(raw) == count and item['eof'] is True
    assert item['text'].encode() == raw
    assert status['log_bytes'][name] == {'seen': count, 'stored': count}
    assert status['log_synced'][name] is True and status['log_truncated'][name] is False
    files['prepare.' + name] = raw
assert json.loads(files['prepare.stdout']) == report
for name, raw in files.items():
    target = LIVE / name
    if target.exists():
        assert target.read_bytes() == raw
    else:
        target.write_bytes(raw)
(LIVE / 'source-posix-stamps.json.gz').write_bytes(compressed)
result = {'schema': 'hepta.f26-prepare-v2-actual-full-readback.v1', 'status': 'PASS_MATERIALIZATION_SCOPE',
          'job_id': JOB, 'head': HEAD, 'tree': TREE, 'source_files': 8602, 'source_bytes': 563875787,
          'reference_files': 8600, 'metadata_rows': sum(counts.values()), 'counts': counts,
          'stamp_evidence': {'gzip': pin(compressed), 'decoded': pin(expanded)}, 'chunks': chunk_rows,
          'small_files': {name: pin(raw) for name, raw in files.items()}, 'actual_report': report,
          'python_identity': identity, 'status_response': status, 'native_or_installed_qualification': False,
          'elapsed_ns': time.monotonic_ns() - started}
(LIVE / 'prepare-actual-readback.json').write_text(json.dumps(result, sort_keys=True, indent=2) + '\n')
print(json.dumps({'status': result['status'], 'elapsed_ns': result['elapsed_ns'], 'source_files': 8602,
                  'metadata_rows': result['metadata_rows'], 'report': pin((LIVE/'prepare-actual-readback.json').read_bytes())}))
