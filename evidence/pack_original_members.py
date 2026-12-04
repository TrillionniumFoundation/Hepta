"""Losslessly retain every original ZIP member using content deduplication.

This is an explicit member-stream carrier, not a replacement ZIP container.
The official ZIP digest and complete ZIP directory are preserved in INDEX.
"""
from pathlib import Path
import base64
import gzip
import hashlib
import json
import os
import time
import zipfile

ROOT = Path(__file__).resolve().parent
ZIP = Path('/tmp/hia-current-original-failures-a0c846c577cc/f26-service-bootstrap-runtime-source-original.zip')
OUTPUT = Path('/tmp/hia-source72-full-member-packet-a0c846c577cc')
FIELDS = ('st_dev', 'st_ino', 'st_mode', 'st_nlink', 'st_uid', 'st_gid', 'st_size', 'st_mtime_ns', 'st_ctime_ns')


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + bytes([0]) + raw).hexdigest()}


def canonical(obj):
    return (json.dumps(obj, sort_keys=True, separators=(',', ':')) + '\n').encode()


def main():
    started = time.monotonic_ns()
    OUTPUT.mkdir(mode=0o700, exist_ok=False)
    report = json.loads((ROOT/'actual-data-read-v1/read/report.json').read_text())
    inventory = report['inventory']
    unique = {}
    for name, row in inventory.items():
        unique.setdefault(row['git_blob'], (name, row))
    index = {'schema': 'hepta.original-zip-member-stream-custody.v1', 'artifact_id': 15861454929,
        'original_zip': report['original_zip'], 'original_zip_reconstructed_by_this_carrier': False,
        'complete_original_member_bytes_reconstructed': True, 'members': inventory,
        'format': 'magic line, decimal index bytes line, canonical INDEX bytes, ordered concatenated raw blobs',
        'blob_order': [{'git_blob': blob, **row} for blob, (_, row) in sorted(unique.items())],
        'unique_blobs': len(unique), 'unique_raw_bytes': sum(row['bytes'] for _, row in unique.values()),
        'original_member_bytes': sum(row['bytes'] for row in inventory.values()),
        'original_gate_passed': False, 'product_code_executed': False}
    index_raw = canonical(index)
    (OUTPUT/'INDEX.json').write_bytes(index_raw)
    fd = os.open(ZIP, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd, 'rb') as held:
        before = os.fstat(held.fileno())
        digest = hashlib.file_digest(held, 'sha256').hexdigest()
        assert digest == report['original_zip']['sha256'] and before.st_size == report['original_zip']['bytes']
        held.seek(0)
        with zipfile.ZipFile(held) as archive, (OUTPUT/'all-original-members.gz').open('xb') as target:
            with gzip.GzipFile(fileobj=target, mode='wb', compresslevel=6, mtime=0, filename='') as out:
                out.write(b'HIA_ORIGINAL_ZIP_MEMBERS_V1\n')
                out.write(str(len(index_raw)).encode() + b'\n')
                out.write(index_raw)
                for blob, (name, row) in sorted(unique.items()):
                    sha = hashlib.sha256()
                    git = hashlib.sha1(b'blob ' + str(row['bytes']).encode() + bytes([0]))
                    size = 0
                    with archive.open(name) as source:
                        while True:
                            raw = source.read(1 << 20)
                            if not raw:
                                break
                            out.write(raw)
                            sha.update(raw)
                            git.update(raw)
                            size += len(raw)
                    assert size == row['bytes'] and sha.hexdigest() == row['sha256'] and git.hexdigest() == blob
        held.seek(0)
        assert hashlib.file_digest(held, 'sha256').hexdigest() == digest
        after = os.fstat(held.fileno())
        assert all(getattr(before, key) == getattr(after, key) == getattr(ZIP.lstat(), key) for key in FIELDS)
    gz = OUTPUT/'all-original-members.gz'
    carriers = OUTPUT/'carriers'
    carriers.mkdir(mode=0o700)
    rows = []
    whole = hashlib.sha256()
    offset = 0
    with gz.open('rb') as source:
        while True:
            raw = source.read(512 << 10)
            if not raw:
                break
            whole.update(raw)
            encoded = base64.b64encode(raw) + b'\n'
            name = 'members.%04d.b64' % len(rows)
            (carriers/name).write_bytes(encoded)
            rows.append({'path': name, 'offset': offset, 'decoded': pin(raw), 'carrier': pin(encoded)})
            offset += len(raw)
    manifest = {'schema': 'hepta.lossless-gzip-carriers.v1', 'index': pin(index_raw),
        'gzip_bytes': offset, 'gzip_sha256': whole.hexdigest(), 'carriers': rows,
        'members': len(inventory), 'unique_members': len(unique), 'all_original_members_present': True,
        'original_zip_container_retained_in_carriers': False, 'elapsed_ns': time.monotonic_ns()-started,
        'original_zip_before_after_equal': True}
    (OUTPUT/'CARRIERS.json').write_bytes(canonical(manifest))
    print(json.dumps({'gzip_bytes': offset, 'carriers': len(rows), 'unique_blobs': len(unique),
        'all_members': len(inventory), 'elapsed_ns': manifest['elapsed_ns']}))


if __name__ == '__main__':
    main()
