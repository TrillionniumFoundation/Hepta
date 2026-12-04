#!/usr/bin/env python3
"""Build lossless data-only carriers without duplicating the large ZIPs."""
import base64
import gzip
import hashlib
import json
from pathlib import Path

ROOT = Path('/workspace/scratch/a0c846c577cc/d29-original-delivery-custody-v1')
ORIGINAL = Path('/tmp/d29-original-derivation-v1')
REVIEW = Path('/workspace/scratch/a0c846c577cc/d29-independent-delivery-review-v1')
CHUNK = 524288


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def encode(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':')) + '\n').encode()


def carrier(label, offset, chunk):
    return encode({'schema': 'hepta.original-artifact.lossless-carrier.v1', 'payload': label,
                   'offset': offset, 'decoded': pin(chunk), 'data_base64': base64.b64encode(chunk).decode()})


def main():
    files = {}
    for p in sorted(REVIEW.rglob('*')):
        if p.is_file():
            files['independent/' + str(p.relative_to(REVIEW))] = p.read_bytes()
    for name in ('original-artifacts.json', 'original-job.log', 'original-run.json',
                 'root-review.json', 'delivery-files.json', 'current-source-catalog.json',
                 'd29-publication-api.json', 'delivery/full-readback.json', 'evidence/full-readback.json',
                 'delivery/selected/delivery-manifest.json', 'delivery/selected/ci-outcomes.json'):
        files['root-original/' + name] = (ORIGINAL / name).read_bytes()
    # The ephemeral signed download URLs are not durable evidence. Preserve
    # original response digest and artifact metadata, plus one-way URL pins.
    raw = (ORIGINAL / 'download-plan.json').read_bytes()
    plan = json.loads(raw)
    files['root-original/download-plan.sanitized.json'] = encode({
        'original_pin': pin(raw), 'signed_url_text_retained': False,
        'rows': [{k: v for k, v in row.items() if k != 'url'} | {'url_sha256': hashlib.sha256(row['url'].encode()).hexdigest()} for row in plan]})
    metadata = encode({'schema': 'hepta.d29.original-metadata-lossless.v1', 'files': {
        name: {'pin': pin(value), 'data_base64': base64.b64encode(value).decode()} for name, value in files.items()}})
    compressed = gzip.compress(metadata, compresslevel=9, mtime=0)
    (ROOT / 'original/metadata.json.gz').write_bytes(compressed)
    index = {'schema': 'hepta.d29.lossless-original-artifact-packet.v1',
             'source_head': 'ab64d469e4ea90e8196cc8e2c95c499dd3e90dd9',
             'delivery_head': 'e8a5be5ee8da35f89abd7205ca7da2af1e03c105',
             'run_id': 47401314448, 'job_id': 145280169535,
             'chunk_limit': CHUNK, 'payloads': {},
             'metadata_decoded_pin': pin(metadata),
             'metadata_files': {name: pin(value) for name, value in files.items()},
             'semantic_review_result': 'SOURCE_DELIVERY_GO',
             'native_executed_by_packet_tools': False,
             'whole_cold_qualified': False, 'whole_native_delivery_qualified': False,
             'installed_runtime_qualified': False}
    for label, name in [('delivery', 'delivery.zip'), ('evidence', 'evidence.zip'), ('metadata', 'metadata.json.gz')]:
        path = ROOT / 'original' / name
        raw = path.read_bytes()
        rows = []
        for ordinal, offset in enumerate(range(0, len(raw), CHUNK)):
            data = raw[offset:offset + CHUNK]
            encoded = carrier(label, offset, data)
            rows.append({'path': f'carriers/{label}-{ordinal:04d}.json', 'offset': offset,
                         'decoded': pin(data), 'carrier': pin(encoded)})
        index['payloads'][label] = {'path': name, 'original': pin(raw), 'carriers': rows}
    (ROOT / 'INDEX.json').write_text(json.dumps(index, sort_keys=True, indent=2) + '\n')
    (ROOT / 'progress.json').write_text(json.dumps({'complete_transport': False, 'fresh': []}, indent=2) + '\n')
    print(json.dumps({'index': pin((ROOT / 'INDEX.json').read_bytes()), 'metadata_files': len(files),
                      'payloads': {k: {'bytes': v['original']['bytes'], 'carriers': len(v['carriers'])} for k, v in index['payloads'].items()}}))


if __name__ == '__main__':
    main()
