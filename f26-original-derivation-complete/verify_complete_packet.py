"""Full-stream data-only verification; accepts local or freshly fetched carriers."""
from pathlib import Path
import argparse
import base64
import hashlib
import json
import tarfile
import time
import zstandard


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument('--carriers', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(); start = time.monotonic_ns()
    root = args.root
    index = json.loads((root/'INDEX.json').read_bytes())
    upload = json.loads((root/'upload-manifest.json').read_bytes())
    carrier_rows = [row for row in upload if 'sequence' in row]
    carrier_dir = args.carriers or root/'carriers'
    packet = root/('fresh-restored.tar.zst' if args.carriers else 'local-restored.tar.zst')
    with packet.open('xb') as output:
        for number, row in enumerate(carrier_rows):
            raw = (carrier_dir/Path(row['path']).name).read_bytes()
            assert pin(raw) == {key: row[key] for key in ('bytes', 'sha256', 'git_blob')}
            obj = json.loads(raw)
            assert obj['sequence'] == row['sequence'] == number
            assert obj['offset'] == row['raw_offset'] == output.tell()
            assert obj['packet_sha256'] == index['packet']['sha256']
            part = base64.b64decode(obj['content'], validate=True)
            assert pin(part) == obj['raw'] == row['raw_pin']
            assert len(part) <= 524288
            output.write(part)
    actual = pin(packet.read_bytes())
    assert actual == {k: index['packet'][k] for k in actual}
    expected = {row['path']: row for row in index['members']}
    seen, raw_bytes = [], 0
    with packet.open('rb') as inp:
        with zstandard.ZstdDecompressor().stream_reader(inp) as stream:
            with tarfile.open(fileobj=stream, mode='r|') as archive:
                for member in archive:
                    assert member.isfile() and member.name in expected and member.name not in seen
                    row = expected[member.name]
                    assert member.size == row['bytes']
                    sha = hashlib.sha256(); git = hashlib.sha1(b'blob '+str(member.size).encode()+b'\0')
                    count = 0; handle = archive.extractfile(member)
                    while True:
                        raw = handle.read(1048576)
                        if not raw: break
                        sha.update(raw); git.update(raw); count += len(raw)
                    assert count == row['bytes'] and sha.hexdigest() == row['sha256'] and git.hexdigest() == row['git_blob']
                    seen.append(member.name); raw_bytes += count
    assert set(seen) == set(expected) and len(seen) == index['member_count'] and raw_bytes == index['raw_bytes']
    result = {'schema': 'hepta.f26.derivation-custody-full-stream-readback.v1',
              'passed': True, 'from_fresh_git_carrier_directory': args.carriers is not None,
              'packet': actual, 'carriers': len(carrier_rows), 'members': len(seen),
              'raw_bytes': raw_bytes, 'original_members': index['original_member_count'],
              'original_raw_bytes': index['original_raw_bytes'],
              'all_member_sha_and_git_blobs_verified': True,
              'native_executed': False, 'elapsed_ns': time.monotonic_ns()-start}
    args.output.write_text(json.dumps(result, sort_keys=True, indent=2)+'\n')
    print(json.dumps(result, sort_keys=True))


if __name__ == '__main__':
    main()
