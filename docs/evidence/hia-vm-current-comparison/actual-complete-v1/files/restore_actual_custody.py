"""Restore the complete pinned evidence as data only; never import artifacts."""
from pathlib import Path, PurePosixPath
import argparse
import base64
import gzip
import hashlib
import json
import time

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def safe(name):
    value = PurePosixPath(name)
    assert value.parts and not value.is_absolute() and '..' not in value.parts
    return value

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('packet', type=Path)
    parser.add_argument('destination', type=Path)
    parser.add_argument('report', type=Path)
    args = parser.parse_args()
    started = time.monotonic_ns()
    index_raw = (args.packet / 'INDEX.json').read_bytes()
    index = json.loads(index_raw)
    assert index['schema'] == 'hepta.vm.current-comparison.complete-actual-custody.v1'
    assert len(index['files']) == index['file_count']
    args.destination.mkdir(mode=0o700, exist_ok=False)
    names, seen, total = set(), [], 0
    for row in index['files']:
        name = str(safe(row['original_path']))
        assert name not in names
        names.add(name)
        encoded = []
        for carrier in row['carriers']:
            path = args.packet / safe(carrier['path'])
            assert not path.is_symlink()
            raw = path.read_bytes()
            assert pin(raw) == {k: carrier[k] for k in ('bytes', 'sha256', 'git_blob')}
            encoded.append(raw)
        if row['encoding'] == 'utf-8':
            assert len(encoded) == 1
            raw = encoded[0]
            raw.decode('utf-8')
        else:
            parts, offset = [], 0
            for carrier, body in zip(row['carriers'], encoded):
                assert body.endswith(b'\n') and b'\n' not in body[:-1]
                part = base64.b64decode(body[:-1], validate=True)
                assert pin(part) == carrier['decoded'] and carrier['offset'] == offset
                parts.append(part)
                offset += len(part)
            transport = b''.join(parts)
            assert pin(transport) == row['transport']
            if row['encoding'] == 'gzip-base64':
                raw = gzip.decompress(transport)
            else:
                assert row['encoding'] == 'base64'
                raw = transport
        assert pin(raw) == row['original']
        target = args.destination / name
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as stream:
            assert stream.write(raw) == len(raw)
        assert target.read_bytes() == raw
        total += len(raw)
        seen.append({'path': name, **pin(raw)})
    assert total == index['original_bytes']
    result = {'schema': 'hepta.vm.actual-custody.restore-readback.v1', 'status': 'PASS_DATA_ONLY_FULL_RESTORE',
              'index': pin(index_raw), 'files': seen, 'file_count': len(seen), 'original_bytes': total,
              'elapsed_ns': time.monotonic_ns() - started, 'artifact_code_executed': False}
    with args.report.open('x') as stream:
        stream.write(json.dumps(result, indent=2, sort_keys=True) + '\n')
    print(json.dumps({'status': result['status'], 'files': len(seen), 'bytes': total,
                      'elapsed_ns': result['elapsed_ns']}, sort_keys=True))

if __name__ == '__main__':
    main()
