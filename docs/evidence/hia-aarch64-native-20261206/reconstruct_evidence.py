"""Reconstruct hash-pinned evidence in a new output directory; execute nothing."""
from pathlib import Path, PurePosixPath
from hashlib import sha256
import argparse
import io
import json
import tarfile
import zipfile

ROOT = Path(__file__).resolve().parent

def safe_name(name):
    path = PurePosixPath(name)
    if path.is_absolute() or '..' in path.parts or not path.parts:
        raise ValueError('unsafe archive path')
    return path

def unpack_tar(raw, output):
    with tarfile.open(fileobj=io.BytesIO(raw), mode='r:*') as archive:
        for member in archive.getmembers():
            path = safe_name(member.name)
            if not (member.isdir() or member.isfile()):
                raise ValueError('archive contains a link or special file')
            target = output.joinpath(*path.parts)
            if member.isdir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                if member.size > 128 << 20:
                    raise ValueError('oversized archive member')
                data = archive.extractfile(member).read()
                if len(data) != member.size:
                    raise ValueError('short archive member')
                target.parent.mkdir(parents=True, exist_ok=True)
                with target.open('xb') as stream:
                    stream.write(data)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--development', action='store_true')
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(mode=0o700)
    manifest = json.loads((ROOT / 'EVIDENCE.json').read_bytes())
    archives = {}
    for name, record in manifest['archives'].items():
        raw = bytearray()
        for part in record['parts']:
            path = safe_name(part['path'])
            value = ROOT.joinpath(*path.parts).read_bytes()
            if (part['offset'] != len(raw) or len(value) != part['bytes']
                    or sha256(value).hexdigest() != part['sha256']):
                raise ValueError('archive part differs')
            raw.extend(value)
        if len(raw) != record['bytes'] or sha256(raw).hexdigest() != record['sha256']:
            raise ValueError('whole archive differs')
        archives[name] = bytes(raw)
        (output / name).write_bytes(raw)
    native = output / 'original-native-linux'
    native.mkdir()
    (native / 'artifact.zip').write_bytes(archives['original-native-linux-artifact.zip'])
    with zipfile.ZipFile(io.BytesIO(archives['original-native-linux-artifact.zip'])) as archive:
        if archive.namelist() != ['hia-direct-aarch64-native.tar.gz']:
            raise ValueError('unexpected Actions ZIP members')
        raw = archive.read(archive.namelist()[0])
    if len(raw) != 1323976 or sha256(raw).hexdigest() != 'f013140661f64d261bfc608a92e4aed9aa0e0f868ba357789dff9e00a23603c4':
        raise ValueError('Actions tarball differs')
    (native / 'hia-direct-aarch64-native.tar.gz').write_bytes(raw)
    unpack_tar(raw, native / 'extracted')
    for name in ('native-job.log', 'independent_readback.py', 'INDEPENDENT-READBACK.json'):
        path = 'original-native-linux/' + name
        record = next(row for row in manifest['files'] if row['path'] == path)
        value = (ROOT / path).read_bytes()
        if len(value) != record['bytes'] or sha256(value).hexdigest() != record['sha256']:
            raise ValueError('reader input differs')
        (native / name).write_bytes(value)
    if args.development:
        unpack_tar(archives['development-evidence.tar.xz'], output / 'development')
    print(json.dumps({'archives_verified': list(archives), 'output': str(output),
                      'original_execution_repeated': False}))

if __name__ == '__main__':
    main()
