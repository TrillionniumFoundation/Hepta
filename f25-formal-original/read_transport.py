"""Read-only archive contents and canonical Git carriers; never execute members.

The ZIP container is not in this transport. All 2192 original ZIP member bytes
are present alongside 99 data readers/profiles/unadopted source files. Verify
every byte against the independent supplied INDEX, including original CRC32.
"""
import argparse
import base64
from hashlib import sha1, sha256
import json
from pathlib import Path, PurePosixPath
import tarfile
import time
import zlib

import zstandard

HERE = Path(__file__).resolve().parent
PACK = Path('/tmp/hia-f25-formal-original-custody-a0c846c577cc-v1')
OWNED = Path('/tmp/hia-f25-formal-independent-a0c846c577cc-v1')
INDEX_PATH = PACK / 'INDEX.json'
INDEX_SHA = '192aa8b0d0f9031330c6c3e4390dfa3c557be98eef03a7e29e4a2b483186c6e1'
PACKET_SHA = 'd85f200af900f0bc0e959e723db4149cbefad52ca431347766fb5041f3355c94'
PACKET_BYTES = 70302811
CHUNK = 512 * 1024


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
            'git_blob': sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def file_pin(path):
    count, digest = 0, sha256()
    with path.open('rb') as f:
        for raw in iter(lambda: f.read(1 << 20), b''):
            digest.update(raw)
            count += len(raw)
    return {'bytes': count, 'sha256': digest.hexdigest()}


def index():
    raw = INDEX_PATH.read_bytes()
    assert len(raw) == 763966 and sha256(raw).hexdigest() == INDEX_SHA
    data = json.loads(raw)
    assert data['head'] == '524da27dc40a5f88911699710be27be7696259ab'
    assert data['tree'] == '298381dd3d654ec436f9527eabde6d0d75fcec6b'
    assert data['member_count'] == len(data['members']) == 2291
    assert data['raw_bytes'] == 1623376844
    assert data['raw_original_members'] == 2192
    assert data['raw_original_bytes'] == 1566820842
    assert data['all_raw_original_member_bytes_in_packet'] is True
    assert data['original_zip_container_itself_in_packet'] is False
    assert data['unadopted_source_native_executed'] is False
    assert data['unadopted_source_performance_claimed'] is False
    assert data['packet'] == {'bytes': PACKET_BYTES,
                               'filename': 'complete-raw-members-and-readers.tar.zst',
                               'sha256': PACKET_SHA}
    return raw, data


def read_all(packet, output):
    began = time.monotonic_ns()
    index_raw, data = index()
    assert file_pin(packet) == {'bytes': PACKET_BYTES, 'sha256': PACKET_SHA}
    expected = {row['path']: row for row in data['members']}
    assert len(expected) == len(data['members'])
    seen, actual = set(), []
    with packet.open('rb') as raw, zstandard.ZstdDecompressor().stream_reader(raw) as reader:
        with tarfile.open(fileobj=reader, mode='r|') as tar:
            for item in tar:
                name = item.name
                parts = PurePosixPath(name)
                assert item.isfile() and not parts.is_absolute() and '..' not in parts.parts
                assert name not in seen and name in expected, name
                seen.add(name)
                row = expected[name]
                assert item.size == row['bytes'], name
                digest = sha256()
                git = sha1(b'blob ' + str(item.size).encode() + b'\0')
                total = crc = 0
                stream = tar.extractfile(item)
                assert stream is not None
                for block in iter(lambda: stream.read(1 << 20), b''):
                    total += len(block)
                    digest.update(block)
                    git.update(block)
                    crc = zlib.crc32(block, crc)
                assert total == item.size
                result = {'path': name, 'bytes': total, 'sha256': digest.hexdigest(),
                          'git_blob': git.hexdigest()}
                assert all(result[k] == row[k] for k in result), name
                if 'original_zip_crc32' in row:
                    assert crc == row['original_zip_crc32'], name
                    result['original_zip_crc32'] = crc
                actual.append(result)
        # Consume the full compressed frame, including its checksum/trailer.
        trailing = reader.read()
        assert not trailing or not any(trailing), 'nonzero trailing tar bytes'
    assert seen == expected.keys()
    assert actual == data['members'], 'member order or whole inventory differs'
    originals = [r for r in actual if r['path'].startswith('original/')]
    assert len(originals) == 2192 and sum(r['bytes'] for r in originals) == 1566820842
    assert sum(r['bytes'] for r in actual) == 1623376844
    report = {'schema': 'hepta.f25-formal-independent-complete-readback.v1',
              'head': data['head'], 'tree': data['tree'],
              'original_run_id': data['original_run_id'],
              'original_job_id': data['original_job_id'],
              'original_artifact_id': data['original_artifact_id'],
              'index': pin(index_raw), 'packet': file_pin(packet),
              'member_count': len(actual), 'raw_bytes': sum(r['bytes'] for r in actual),
              'raw_original_members': len(originals),
              'raw_original_bytes': sum(r['bytes'] for r in originals),
              'all_members': actual, 'all_member_sha256_git_and_size_equal_index': True,
              'all_original_member_crc32_equal_index': True,
              'original_zip_container_saved': False,
              'original_failure_relabelled': False,
              'executed_artifact_or_native_code': False,
              'performance_claimed': False,
              'elapsed_ns': time.monotonic_ns() - began}
    with output.open('x') as f:
        json.dump(report, f, indent=2, sort_keys=True)
        f.write('\n')
    print(json.dumps({'report': str(output), 'report_pin': file_pin(output),
                      'members': len(actual), 'raw_bytes': report['raw_bytes'],
                      'elapsed_ns': report['elapsed_ns'], 'all_equal': True}), flush=True)


def make_carriers():
    _, data = index()
    packet = PACK / data['packet']['filename']
    folder = OWNED / 'git-carriers'
    folder.mkdir(parents=True, exist_ok=False)
    rows, position = [], 0
    with packet.open('rb') as stream:
        while raw := stream.read(CHUNK):
            encoded = base64.b64encode(raw) + b'\n'
            name = f'part-{len(rows):04d}.b64'
            path = folder / name
            with path.open('xb') as out:
                out.write(encoded)
            rows.append({'path': 'f25-formal-original/carriers/' + name,
                         'local_path': str(path), 'offset': position,
                         'decoded_bytes': len(raw), 'decoded_sha256': sha256(raw).hexdigest(),
                         'bytes': len(encoded), 'sha256': sha256(encoded).hexdigest(),
                         'git_blob': pin(encoded)['git_blob']})
            position += len(raw)
    assert position == PACKET_BYTES and len(rows) == 135
    inventory = {'schema': 'hepta.canonical-base64-whole-packet-carriers.v1',
                 'packet': data['packet'], 'carrier_count': len(rows),
                 'max_decoded_chunk_bytes': CHUNK,
                 'index': pin(INDEX_PATH.read_bytes()), 'carriers': rows,
                 'canonical_encoding': 'strict base64 followed by exactly one LF',
                 'execute_contents': False}
    with (HERE / 'carriers.json').open('x') as out:
        json.dump(inventory, out, indent=2, sort_keys=True)
        out.write('\n')
    print(json.dumps({'carriers': len(rows), 'packet_bytes': position,
                      'encoded_bytes': sum(r['bytes'] for r in rows)}), flush=True)


def restore_fresh():
    inventory = json.loads((HERE / 'carriers.json').read_bytes())
    folder = OWNED / 'git-readback'
    output = OWNED / 'fresh-git-complete-raw-members-and-readers.tar.zst'
    n, digest = 0, sha256()
    verified = []
    with output.open('xb') as target:
        for row in inventory['carriers']:
            encoded = (folder / Path(row['local_path']).name).read_bytes()
            assert pin(encoded) == {k: row[k] for k in ('bytes', 'sha256', 'git_blob')}
            assert encoded.endswith(b'\n') and b'\n' not in encoded[:-1]
            raw = base64.b64decode(encoded[:-1], validate=True)
            assert base64.b64encode(raw) + b'\n' == encoded
            assert n == row['offset'] and len(raw) == row['decoded_bytes'] <= CHUNK
            assert sha256(raw).hexdigest() == row['decoded_sha256']
            target.write(raw)
            digest.update(raw)
            n += len(raw)
            verified.append({'path': row['path'], **pin(encoded)})
    assert n == PACKET_BYTES and digest.hexdigest() == PACKET_SHA
    (HERE / 'fresh-git-carriers-readback.json').write_text(json.dumps({
        'schema': 'hepta.f25-formal-fresh-git-carrier-restoration.v1',
        'carriers': verified, 'all_fresh_readback_files_decoded': True,
        'packet': {'bytes': n, 'sha256': digest.hexdigest()},
        'executed_artifact_or_native_code': False}, indent=2, sort_keys=True) + '\n')
    read_all(output, HERE / 'fresh-git-all-members-readback.json')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('operation', choices=('original', 'carriers', 'fresh'))
    args = parser.parse_args()
    if args.operation == 'original':
        read_all(PACK / 'complete-raw-members-and-readers.tar.zst', HERE / 'original-all-members-readback.json')
    elif args.operation == 'carriers':
        make_carriers()
    else:
        restore_fresh()


if __name__ == '__main__':
    main()
