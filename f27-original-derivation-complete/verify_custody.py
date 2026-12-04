"""Read every byte in the preserved D27 packet; optionally reconstruct from Git carriers."""
from pathlib import Path
import argparse
import base64
import hashlib
import io
import json
import tarfile
import time
import zlib
import zstandard

ROOT = Path(__file__).resolve().parent


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--fresh-carriers', type=Path)
    args = p.parse_args()
    started = time.monotonic_ns()
    index = json.loads((ROOT / 'INDEX.json').read_bytes())
    if args.fresh_carriers:
        rows = json.loads((ROOT / 'carrier-index.json').read_bytes())
        parts = []
        for i, row in enumerate(rows):
            raw = (args.fresh_carriers / ('%04d.json' % i)).read_bytes()
            assert pin(raw) == {key: row[key] for key in ('bytes', 'sha256', 'git_blob')}
            carrier = json.loads(raw)
            assert carrier['sequence'] == i and carrier['offset'] == sum(map(len, parts))
            assert carrier['encoding'] == 'base64' and carrier['packet_sha256'] == index['packet']['sha256']
            part = base64.b64decode(carrier['content'], validate=True)
            assert pin(part) == carrier['raw'] and len(part) <= 524288
            parts.append(part)
        packet = b''.join(parts)
        carrier_count = len(parts)
    else:
        packet = Path('/tmp/hia-d27-original-custody-a0c846c577cc-v1/complete-original-members-and-readers.tar.zst').read_bytes()
        carrier_count = 0
    assert pin(packet) == index['packet']
    expected = {row['path']: row for row in index['members']}
    assert len(expected) == index['member_count'] == 1051
    seen = set()
    count = total = 0
    with zstandard.ZstdDecompressor().stream_reader(io.BytesIO(packet)) as stream:
        with tarfile.open(fileobj=stream, mode='r|') as tar:
            for member in tar:
                assert member.isfile() and member.name in expected and member.name not in seen
                raw = tar.extractfile(member).read()
                row = expected[member.name]
                assert pin(raw) == {key: row[key] for key in ('bytes', 'sha256', 'git_blob')}
                if member.name.startswith('original/'):
                    assert zlib.crc32(raw) & 0xffffffff == row['original_zip_crc32']
                    count += 1
                    total += len(raw)
                seen.add(member.name)
        while stream.read(1048576):
            pass
    assert seen == set(expected) and count == 1020 and total == 229847245
    report = {'schema': 'hepta.f27.original-derivation-custody-full-readback.v1', 'passed': True,
              'packet': pin(packet), 'members': len(seen), 'raw_bytes': index['raw_bytes'],
              'original_members': count, 'original_raw_bytes': total,
              'all_complete_sha_git_blobs_and_original_crc_verified': True,
              'from_fresh_git_carriers': args.fresh_carriers is not None, 'carriers': carrier_count,
              'native_executed': False, 'elapsed_ns': time.monotonic_ns() - started}
    name = 'fresh-git-complete-readback.json' if args.fresh_carriers else 'local-packet-readback.json'
    (ROOT / name).write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
    print(json.dumps(report))


if __name__ == '__main__':
    main()
