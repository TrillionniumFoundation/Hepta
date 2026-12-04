"""Reconstruct every whole original member from the explicit lossless carriers."""
import argparse
import base64
import gzip
import hashlib
import json
from pathlib import Path
import time


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + bytes([0]) + raw).hexdigest()}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('root', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    started = time.monotonic_ns()
    manifest_raw = (args.root/'CARRIERS.json').read_bytes()
    manifest = json.loads(manifest_raw)
    index_raw = (args.root/'INDEX.json').read_bytes()
    assert pin(index_raw) == manifest['index']
    index = json.loads(index_raw)
    destination = args.output.with_suffix('.reconstructed.gz')
    whole = hashlib.sha256()
    size = 0
    with destination.open('xb') as out:
        for ordinal, row in enumerate(manifest['carriers']):
            assert row['path'] == 'members.%04d.b64' % ordinal and row['offset'] == size
            encoded = (args.root/'carriers'/row['path']).read_bytes()
            assert pin(encoded) == row['carrier'] and encoded.endswith(b'\n') and b'\n' not in encoded[:-1]
            raw = base64.b64decode(encoded[:-1], validate=True)
            assert pin(raw) == row['decoded']
            out.write(raw)
            whole.update(raw)
            size += len(raw)
    assert size == manifest['gzip_bytes'] and whole.hexdigest() == manifest['gzip_sha256']
    blobs = {}
    with gzip.open(destination, 'rb') as stream:
        assert stream.readline() == b'HIA_ORIGINAL_ZIP_MEMBERS_V1\n'
        declared_index_size = int(stream.readline())
        assert declared_index_size == len(index_raw) and stream.read(declared_index_size) == index_raw
        for row in index['blob_order']:
            assert row['git_blob'] not in blobs
            remaining = row['bytes']
            sha = hashlib.sha256()
            git = hashlib.sha1(b'blob ' + str(remaining).encode() + bytes([0]))
            while remaining:
                raw = stream.read(min(remaining, 1 << 20))
                assert raw
                remaining -= len(raw)
                sha.update(raw)
                git.update(raw)
            assert sha.hexdigest() == row['sha256'] and git.hexdigest() == row['git_blob']
            blobs[row['git_blob']] = {key: row[key] for key in ('bytes', 'sha256', 'git_blob')}
        assert stream.read(1) == b''
    assert len(blobs) == index['unique_blobs'] == manifest['unique_members'] == 54
    total = 0
    for name, row in index['members'].items():
        assert blobs[row['git_blob']] == {key: row[key] for key in ('bytes', 'sha256', 'git_blob')}
        total += row['bytes']
    assert len(index['members']) == manifest['members'] == 103 and total == 2185608671
    result = {'schema': 'hepta.original-zip-member-carrier-read.v1',
        'status': 'PASS_COMPLETE_ORIGINAL_MEMBER_RECONSTRUCTION_DATA_ONLY',
        'artifact_id': index['artifact_id'], 'original_zip': index['original_zip'],
        'original_zip_container_reconstructed': False, 'all_original_member_bytes_reconstructed': True,
        'members': len(index['members']), 'decoded_member_bytes': total,
        'unique_members': len(blobs), 'carriers': len(manifest['carriers']),
        'gzip_bytes': size, 'gzip_sha256': whole.hexdigest(),
        'manifest': pin(manifest_raw), 'index': pin(index_raw), 'elapsed_ns': time.monotonic_ns()-started,
        'original_gate_passed': False, 'product_code_executed': False}
    with args.output.open('x') as out:
        out.write(json.dumps(result, sort_keys=True, indent=2) + '\n')
    print(json.dumps(result, sort_keys=True))


if __name__ == '__main__':
    main()
