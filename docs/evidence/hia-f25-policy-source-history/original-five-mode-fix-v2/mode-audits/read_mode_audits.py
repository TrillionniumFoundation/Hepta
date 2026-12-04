"""Complete data-only reading of the two observed POSIX profiles."""
import base64
import collections
import gzip
import hashlib
import json
from pathlib import Path
import stat

ROOT = Path('/workspace/scratch/a0c846c577cc')
DATA = Path('/tmp/hia-f25-mode-readback-a0c846c577cc-v1')
FIELDS = {'st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_gid', 'st_nlink', 'st_size', 'st_mtime_ns', 'st_ctime_ns'}
CASES = {
    'reference': {'gzip_sha': '73d170e923965f5e62767cabcfa1299e55bf34cda625780071f425904c6a4149',
        'raw_sha': '5f4adb8255e28d8430c9832ed196c011cc7b957ba340c26b2f1a654da94615dd', 'raw_bytes': 10362757,
        'files': 8599, 'bytes': 563683947, 'modes': {'100644': 0o600, '100755': 0o700},
        'inventory': ROOT / 'nominal-publication-f24-authoring-v1/complete-artifact/files/source-before.json',
        'inventory_sha': 'b4bc6eaf17e20b5f256687b25877be60ed570f7c4ad0ca5dc70e14aacf94087e',
        'carriers': ['39b143b8c93f949ec6f42132e9118699c9e4ae08', '27bff3d4f8973359bac47fe83f699fc2c67dc52e', 'a44ad02fc4aa248c7d8d26daffddc334faa7bacf']},
    'authored': {'gzip_sha': '64424b818eba407fd79a3e237451142751d9566aa79bba7cb4943b8c7c738bfd',
        'raw_sha': '3b25a4bd4fadd1caa7aa6d166335f7c7a931f056f0e8621cd2b1f41771ae191e', 'raw_bytes': 10364348,
        'files': 8600, 'bytes': 563857282, 'modes': {'100644': 0o644, '100755': 0o755},
        'inventory': ROOT / 'f25-cold-policy-history-v1/complete-artifact/files/source-after.json',
        'inventory_sha': 'c41992ac776305887710206c40154f602e015535aac9816d55e461a9bef52e7e',
        'carriers': ['b0598cee13fade2403c7a37dc3ee230ecf382626', 'e07cea9adb20c2b241e36b9835974e220f72e3e4', '4e26c1096cc8a379682aaed2f46d5b3f67b5d82e']},
}


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def pairs(items):
    result = {}
    for k, v in items:
        assert k not in result
        result[k] = v
    return result


def parse(raw):
    return json.loads(raw, object_pairs_hook=pairs)


def main():
    results = []
    for role, case in CASES.items():
        packed, info, reads = bytearray(), None, []
        for group in range(3):
            framed = (DATA / 'carriers' / (role + '-' + str(group) + '.json')).read_bytes()
            assert framed.endswith(b'\n')
            carrier_raw = framed[:-1]
            assert pin(carrier_raw)['git_blob'] == case['carriers'][group]
            carrier = parse(carrier_raw)
            assert carrier['role'] == role and carrier['group'] == group
            current = parse(carrier['info_raw'])
            if info is None: info = current
            assert info == current
            for entry in carrier['responses']:
                response_raw = entry['raw_response'].encode()
                response = parse(response_raw)
                body = base64.b64decode(response['data_base64'], validate=True)
                assert response['offset'] == entry['offset'] == len(packed)
                assert response['next_offset'] == len(packed) + len(body)
                assert response['path'] == info['path'] and response['version'] == info['version']
                assert response['size'] == info['size']
                assert pin(body)['sha256'] == response['chunk_sha256']
                assert response['eof'] == (response['next_offset'] == info['size'])
                packed.extend(body)
                reads.append({'offset': entry['offset'], 'raw_response': pin(response_raw), 'body': pin(body)})
        assert len(reads) == 24 and len(packed) == info['size']
        assert pin(packed)['sha256'] == info['sha256'] == case['gzip_sha']
        raw = gzip.decompress(packed)
        assert len(raw) == case['raw_bytes'] and pin(raw)['sha256'] == case['raw_sha']
        report = parse(raw)
        inventory_raw = case['inventory'].read_bytes()
        assert pin(inventory_raw)['sha256'] == case['inventory_sha']
        assert report['inventory'] == pin(inventory_raw)
        inventory = parse(inventory_raw)
        assert report['source_files'] == len(inventory) == case['files']
        assert report['source_bytes'] == sum(x['bytes'] for x in inventory) == case['bytes']
        assert report['passed'] and not report['native_executed'] and not report['source_modified']
        assert report['new_prepare_target_absent'] and report['probe_process_umask'] == '0077'
        assert report['all_bytes_full_read_twice'] and report['all_recorded_metadata_fields_equal_across_both_full_passes']
        assert report['before_identity'] == report['after_identity']
        left, right = report['snapshots']
        assert left == right and len(left) == len(inventory)
        modes = collections.Counter()
        for observed, expected in zip(left, inventory, strict=True):
            assert observed['path'] == expected['path'] and observed['git_mode'] == expected['mode']
            assert {k: observed[k] for k in ('bytes', 'sha256', 'git_blob')} == {k: expected[k] for k in ('bytes', 'sha256', 'git_blob')}
            metadata = observed['metadata']
            assert set(metadata) == FIELDS and all(type(x) is int for x in metadata.values())
            mode = metadata['st_mode']
            assert stat.S_ISREG(mode) and metadata['st_nlink'] == 1
            assert metadata['st_uid'] == metadata['st_gid'] == 1000
            assert metadata['st_size'] == expected['bytes']
            assert stat.S_IMODE(mode) == case['modes'][expected['mode']]
            assert bool(mode & stat.S_IXUSR) == (expected['mode'] == '100755')
            modes[expected['mode'], oct(stat.S_IMODE(mode))] += 1
        distribution = [{'git_mode': k[0], 'posix_mode': k[1], 'files': v} for k, v in sorted(modes.items())]
        assert distribution == report['mode_distribution']
        for suffix, body in [('json.gz', packed), ('json', raw)]:
            with (DATA / (role + '-report.' + suffix)).open('xb') as stream: stream.write(body)
        results.append({'role': role, 'full_report': pin(raw), 'gzip': pin(packed), 'source_inventory': pin(inventory_raw),
            'source_files': len(inventory), 'source_bytes': case['bytes'], 'identities': report['before_identity'],
            'mode_distribution': distribution, 'all_exact_metadata_fields_before_after_equal': True,
            'all_recorded_source_pins_equal_frozen_inventory': True, 'raw_transport': reads,
            'native_executed': False})
    result = {'schema': 'hepta.f25-complete-posix-profile-independent-readback.v1', 'passed': True,
        'native_executed': False, 'artifact_executed': False, 'original_product_or_gate_changed': False, 'roles': results}
    raw = (json.dumps(result, sort_keys=True, indent=2) + '\n').encode()
    with (DATA / 'independent-result.json').open('xb') as stream: stream.write(raw)
    print(json.dumps({'passed': True, 'result': pin(raw), 'native_executed': False}, sort_keys=True))


if __name__ == '__main__': main()
