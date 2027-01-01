import base64
import hashlib
import io
import json
import lzma
import stat
import zipfile
import zlib
from pathlib import Path

ROOT = Path('/tmp/hia-root-recovered-a79e-r23')
packet_bytes = (ROOT / 'helper141-full-archive-packet.json').read_bytes()
assert len(packet_bytes) == 1931635
assert hashlib.sha256(packet_bytes).hexdigest() == '3b95b761391335ba781c68e61d6bf5ea09e89586cbe97d8ef2d4aa1fc9e68477'
packet = json.loads(packet_bytes)

def blob(data):
    return hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()

def check(data, record):
    assert len(data) == record.get('bytes', record.get('size'))
    assert hashlib.sha256(data).hexdigest() == record['sha256']
    if 'git_blob' in record:
        assert blob(data) == record['git_blob']

compressed = base64.b64decode(packet['compressed_archive']['data'], validate=True)
check(compressed, packet['compressed_archive'])
archive = lzma.decompress(compressed)
check(archive, packet['archive_zip'])
offset = 0
for row in packet['remote_read']['ranges']:
    assert row['offset'] == offset
    piece = compressed[offset:row['next_offset']]
    assert hashlib.sha256(piece).hexdigest() == row['chunk_sha256']
    offset = row['next_offset']
assert offset == len(compressed)

metadata = {}
for row in packet['metadata_originals']:
    data = row['text'].encode()
    check(data, row)
    assert row['eof'] is True
    metadata[Path(row['path']).name] = json.loads(data)
manifest = metadata['MANIFEST.json']
report = metadata['REPORT.json']
assert report['status'] == 'PASS' and report['closure'] == [] and report['project_executions'] == 0
assert report['zip_modes_retained'] is True and report['source_modes_retained'] is True

z = zipfile.ZipFile(io.BytesIO(archive))
assert z.testzip() is None
names = z.namelist()
assert len(names) == len(set(names)) == len(manifest) == report['members'] == 46
assert set(names) == {r['path'] for r in manifest}
total = 0
for r in manifest:
    data = z.read(r['path'])
    check(data, r)
    info = z.getinfo(r['path'])
    assert info.CRC == r['crc32'] == (zlib.crc32(data) & 0xffffffff)
    assert (info.external_attr >> 16) == r['zip_mode']
    assert stat.S_IMODE(info.external_attr >> 16) == r['source_mode']
    assert r['source_native9'][6] == len(data)
    assert stat.S_IMODE(r['source_native9'][2]) == r['source_mode']
    assert all(isinstance(x, int) for x in r['source_native9'])
    total += len(data)
assert total == report['uncompressed_bytes'] == 23832103

def obj(path):
    return json.loads(z.read(path))

r1, r2 = obj('r1/REPORT.json'), obj('r2/REPORT.json')
assert r1['status'] == 'FAIL' and r2['status'] == 'REGRESSION_PASS'
domains = []
for prefix, r in [('r1', r1), ('r2', r2)]:
    assert r['closure'] == [] and r['whole_seconds'] == 570 and r['component_seconds'] == 180 and r['cleanup_seconds'] == 3
    for domain in ['SOURCE', 'PREFIX', 'MAPPED', 'TOOLS'] + (['BASELINE_INPUTS'] if prefix == 'r2' else []):
        a, b = z.read(f'{prefix}/{domain}_BEFORE.json'), z.read(f'{prefix}/{domain}_AFTER.json')
        assert a == b
        domains.append({'attempt': prefix, 'domain': domain, 'bytes': len(a), 'sha256': hashlib.sha256(a).hexdigest()})
    for command in r['commands']:
        assert command['limit_seconds'] == 180 and command['cleanup_seconds'] == 3
        assert not command['timed_out'] and command['process_reaped'] and command['waitpid'] == 'ECHILD' and command['group'] == 'absent'
        for stream in ('stdout', 'stderr'):
            p = f"{prefix}/commands/{command['label']}.{stream}"
            check(z.read(p), command[stream])
    for variant in ('before', 'candidate'):
        assert z.read(f'{prefix}/{variant}/tests/hia_native_helper_mcp_integration.py') == (ROOT / 'helper-production.py').read_bytes()
        expected = ROOT / ('helper-before.py' if variant == 'before' else 'helper-after.py')
        assert z.read(f'{prefix}/{variant}/tests/test_hia_native_helper_mcp_integration.py') == expected.read_bytes()
    status = obj('sidecars/' + prefix.upper() + '_STATUS.json')
    assert status['output_complete'] and status['output_durable'] and status['terminal_publication_confirmed']
    assert status['log_truncated'] == {'stderr': False, 'stdout': False}
    assert not status['timed_out'] and not status['automatic_retry'] and not status['cancelled']
    assert status['exit_code'] == (1 if prefix == 'r1' else 0)

d1, d2 = z.read('r1/commands/before-discovery.stdout'), z.read('r2/commands/candidate-discovery.stdout')
assert d1 == d2
ids = json.loads(d1)
assert len(ids) == len(set(ids)) == 141
assert b'Ran 141 tests' in z.read('r1/commands/before-full.stderr')
assert b'FAILED (failures=1)' in z.read('r1/commands/before-full.stderr')
assert b'Ran 141 tests' in z.read('r2/commands/candidate-full.stderr')
assert z.read('r2/commands/candidate-full.stderr').rstrip().endswith(b'OK')
assert r1['commands'][-1]['returncode'] == 1 and r2['commands'][-1]['returncode'] == 0
assert packet['project_or_test_reexecutions'] == 0 and packet['full_archive_transport_complete'] is True
out = {
    'schema': 'hepta.audit.helper-lstat-full-archive-root-review.v1',
    'status': 'PASS_FULL_ORIGINAL_ARCHIVE_CUSTODY',
    'packet_blob': '2c48e3f44eb021ef0e07414921cc4b4ab06e097a',
    'packet_bytes': len(packet_bytes), 'packet_sha256': hashlib.sha256(packet_bytes).hexdigest(),
    'xz': packet['compressed_archive'] | {'data': 'retained in original packet'},
    'zip': packet['archive_zip'], 'members': len(names), 'uncompressed_bytes': total,
    'transport_chunks': len(packet['remote_read']['ranges']), 'all_member_crc_sha256_git_and_modes_verified': True,
    'raw_before_after_domains': domains, 'all_original_native9_values_parsed_with_exact_python_integers': True,
    'unchanged_production_sources': 4, 'original_test_source_pairs': 2,
    'original_discovered_tests': len(ids), 'original_r1_failure_preserved': True, 'original_r2_141_pass_preserved': True,
    'original_budget_seconds': {'component': 180, 'cleanup': 3, 'whole': 570},
    'new_test_or_product_executions': 0, 'worker_or_product_qualification': False,
    'library_already_saved_by_owner': True, 'library_saved_again': False
}
(ROOT / 'helper141-full-archive-root-review.json').write_text(json.dumps(out, indent=2) + '\n')
print(json.dumps({k: out[k] for k in ('status', 'members', 'uncompressed_bytes', 'transport_chunks', 'original_discovered_tests', 'new_test_or_product_executions')}))
