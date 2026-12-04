"""Recover a pinned original delivery member from already preserved data carriers."""
from pathlib import Path
import base64
import hashlib
import io
import json
import tarfile
import zstandard

ROOT = Path('/tmp/hia-d26-clean-delivery-recovery-a0c846c577cc-v1')


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def main():
    expected = json.loads((ROOT / 'expected.json').read_bytes())
    parts = []
    for index, row in enumerate(expected['carriers']):
        raw = (ROOT / ('carrier-%04d.json' % index)).read_bytes()
        assert pin(raw) == {'bytes': row['bytes'], 'sha256': row['sha256'], 'git_blob': row['sha']}
        carrier = json.loads(raw)
        assert carrier['sequence'] == index and carrier['offset'] == index * 524288
        assert carrier['packet_sha256'] == '3a7eaa2052357af35e98fd45043ad1beab3fe5c12ea5fa73219a17629aafb434'
        part = base64.b64decode(carrier['content'], validate=True)
        assert pin(part) == carrier['raw']
        parts.append(part)
    delivery = None
    with zstandard.ZstdDecompressor().stream_reader(io.BytesIO(b''.join(parts))) as stream:
        with tarfile.open(fileobj=stream, mode='r|') as tar:
            for member in tar:
                assert member.isfile()
                if member.name == 'original/delivery/delivery.tar':
                    delivery = tar.extractfile(member).read()
                    break
    assert delivery is not None and pin(delivery) == expected['archive']
    files = {row['path']: row for row in expected['delivery']}
    assert len(files) == 13
    seen = set()
    with tarfile.open(fileobj=io.BytesIO(delivery), mode='r:') as tar:
        for member in tar:
            assert member.isfile() and member.name in files and member.name not in seen
            row = files[member.name]
            raw = tar.extractfile(member).read()
            assert pin(raw) == {key: row[key] for key in ('bytes', 'sha256', 'git_blob')}
            assert member.mode == row['mode']
            target = ROOT / 'delivery' / member.name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
            seen.add(member.name)
    assert seen == set(files)
    (ROOT / 'delivery.tar').write_bytes(delivery)
    result = {'schema': 'hepta.d26.original-delivery-selected-recovery.v1', 'passed': True,
              'source_head': '3e09c2e943706e049a8bfdc65a85aaa705ce9e6b',
              'original_derivation_run': 47348539893, 'original_job': 145094542134,
              'delivery_archive': pin(delivery), 'all_13_complete_original_bytes_and_modes_verified': True,
              'carriers_fresh_read_now': len(parts), 'whole_46_carrier_packet_reread_now': False,
              'prior_whole_packet_custody': '76354535bdb109390a128d0aad1169163092396d',
              'native_executed': False, 'delivery_files': expected['delivery']}
    (ROOT / 'selected-delivery-readback.json').write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
    print(json.dumps({'passed': True, 'files': len(seen), 'raw_bytes': sum(row['bytes'] for row in files.values()),
                      'archive': pin(delivery), 'carriers_fresh_read': len(parts)}))


if __name__ == '__main__':
    main()
