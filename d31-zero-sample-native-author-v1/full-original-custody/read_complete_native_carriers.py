"""Independent full read of all freshly fetched original native-author carriers; data only."""
from pathlib import Path, PurePosixPath
import base64, hashlib, io, json, stat, time, zipfile, zlib

ROOT = Path('/tmp/hia-d31-zero-sample-source-v6')
OUT = ROOT / 'native-full-raw'

def pin(raw):
    return {'bytes': len(raw), 'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest(), 'sha256': hashlib.sha256(raw).hexdigest()}

def identity(row):
    return {k: row[k] for k in ('bytes', 'git_blob', 'sha256')}

def main():
    start = time.monotonic_ns()
    report_raw = (ROOT / 'actual-native-export-report.json').read_bytes()
    assert pin(report_raw)['git_blob'] == '4143c955b3f98bb994ec958a173035d01c9243ee'
    report = json.loads(report_raw)
    index_raw = (ROOT / 'actual-native-evidence-index.json').read_bytes()
    assert pin(index_raw)['git_blob'] == '6ba690dce628689acac4a676869d5ac56be3e93a'
    native_index = json.loads(index_raw)
    assert report['original_raw_members'] == 266 and len(native_index['files']) == 265
    whole = bytearray()
    verified_carriers = []
    for number, row in enumerate(report['carriers']):
        assert row['number'] == number and row['offset'] == len(whole)
        path = OUT / ('carrier-%04d.b64' % number)
        raw = path.read_bytes()
        assert pin(raw) == identity(row['carrier'])
        assert raw.endswith(b'\n') and raw.count(b'\n') == 1
        decoded = base64.b64decode(raw[:-1], validate=True)
        assert pin(decoded) == row['decoded'] and len(decoded) <= 524288
        whole.extend(decoded)
        verified_carriers.append({'number': number, 'offset': row['offset'], 'carrier': pin(raw), 'decoded': pin(decoded)})
    body = bytes(whole)
    assert pin(body) == identity(report['archive'])
    archive = OUT / 'complete-original-native-author.zip'
    if archive.exists(): assert archive.read_bytes() == body
    else: archive.write_bytes(body)
    expected = {r['path']: r for r in report['files']}
    assert len(expected) == 266
    originals = {r['path']: r for r in native_index['files']}
    assert set(expected) == set(originals) | {'evidence-index.json'}
    for name, row in originals.items():
        assert expected[name] == row
    assert identity(expected['evidence-index.json']) == pin(index_raw)
    readback = []
    with zipfile.ZipFile(io.BytesIO(body)) as z:
        assert len(z.infolist()) == len(expected) and {r.filename for r in z.infolist()} == set(expected)
        for item in z.infolist():
            p = PurePosixPath(item.filename)
            assert not p.is_absolute() and '..' not in p.parts and not item.is_dir()
            sha = hashlib.sha256()
            git = hashlib.sha1(b'blob ' + str(item.file_size).encode() + b'\0')
            total, crc = 0, 0
            with z.open(item) as f:
                for chunk in iter(lambda: f.read(1048576), b''):
                    sha.update(chunk); git.update(chunk); crc = zlib.crc32(chunk, crc); total += len(chunk)
            current = {'bytes': total, 'git_blob': git.hexdigest(), 'sha256': sha.hexdigest()}
            assert current == identity(expected[item.filename]) and total == item.file_size and (crc & 0xffffffff) == item.CRC
            mode = stat.S_IMODE(item.external_attr >> 16)
            assert mode == expected[item.filename]['mode']
            readback.append({'path': item.filename, **current, 'mode': mode, 'zip_crc32': item.CRC})
        assert z.read('evidence-index.json') == index_raw
        author_raw = z.read('report.json')
        assert author_raw == (ROOT / 'actual-native-author-report.json').read_bytes()
        author = json.loads(author_raw)
        assert author['passed'] and author['actual_complete_source_tree'] == '4cf68d695c5e35463d2c28fa2bf124c43805f86c'
        owner_rows = []
        for stage in author['stages']:
            name = stage['label'] + '.owner.json'
            owner_raw = z.read(name)
            owner = json.loads(owner_raw)
            expected_owner = stage['result']
            assert pin(owner_raw)['sha256'] == expected_owner['receipt_sha256']
            assert owner['status'] == 'OWNED_PROCESS_COMPLETED' and owner['returncode'] == 0 and not owner['timed_out']
            assert owner['qualification_seconds'] == (60 if stage['label'] == 'cold-fixed-write-source-controls' else 180)
            assert owner['cleanup_seconds'] == 3
            cleanup = owner['cleanup']
            assert cleanup['complete'] and cleanup['leader_reaped'] and cleanup['observed_echild'] and not cleanup['remaining_direct_children']
            assert not cleanup['deadline_exceeded'] and cleanup['elapsed_ns'] < 3000000000
            events = owner['events']
            for child in owner['direct_and_adopted_children']:
                assert any(e.get('kind') == 'owned_child_reaped' and e.get('pid') == child['pid'] and e.get('start_ticks') == child['start_ticks'] for e in events)
            owner_rows.append({'path': name, **pin(owner_raw), 'qualification_seconds': owner['qualification_seconds'], 'cleanup_ns': cleanup['elapsed_ns'], 'reaped_children': len(owner['direct_and_adopted_children'])})
        assert len(owner_rows) == 3
        before = json.loads(z.read('source-before.json'))
        after = json.loads(z.read('source-after.json'))
        assert len(before) == len(after) == 8603
        assert pin(z.read('source-before.json')) == author['source_before']
        assert pin(z.read('source-after.json')) == author['source_after']
        packet_raw = z.read('candidate-source-changes.json')
        packet = json.loads(packet_raw)
        old = {r['path']: r for r in before}; new = {r['path']: r for r in after}
        assert len(packet['changed']) == 5
        assert {p for p in old if old[p] != new[p]} == {r['path'] for r in packet['changed']}
        for row in packet['changed']:
            a = base64.b64decode(row['before_base64'], validate=True)
            b = base64.b64decode(row['after_base64'], validate=True)
            assert pin(a) == identity(old[row['path']]) and pin(b) == identity(new[row['path']])
            assert b == (ROOT / 'freeze-proposal/after' / row['path']).read_bytes()
        native_contract = z.read('preparation/native-contract-producer.stdout')
        assert pin(native_contract) == author['actual_generated_contract']
        assert native_contract == (ROOT / 'freeze-proposal/after/docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes()
    result = {'schema': 'hepta.d31-zero-sample.original-native-author.independent-complete-readback.v1', 'passed': True, 'artifact_execution': False, 'fresh_git_carriers': verified_carriers, 'archive': pin(body), 'original_member_count': len(readback), 'original_raw_bytes': sum(r['bytes'] for r in readback), 'original_members': readback, 'all_raw_member_crc_sha_git_mode_checks': True, 'all_actual_five_before_after_bytes_verified': True, 'all_original_owners': owner_rows, 'source_author_actual_pass': True, 'whole_cold_qualified': False, 'elapsed_ns': time.monotonic_ns() - start}
    raw = (json.dumps(result, sort_keys=True, indent=2) + '\n').encode()
    target = OUT / 'independent-readback.json'
    if target.exists(): assert target.read_bytes() == raw
    else: target.write_bytes(raw)
    print(json.dumps({'passed': True, 'report': pin(raw), 'archive': pin(body), 'members': len(readback), 'original_raw_bytes': result['original_raw_bytes'], 'elapsed_ns': result['elapsed_ns']}, sort_keys=True))

if __name__ == '__main__':
    main()
