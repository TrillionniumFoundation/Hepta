"""Data-only transport of every original ZIP member; execute no member."""
from pathlib import Path
import hashlib
import io
import json
import os
import tarfile
import time
import zipfile
import zlib
import zstandard

ROOT = Path('/workspace/scratch/a0c846c577cc/f24-source72-original-v1')
ZIP = Path('/tmp/f24-source72-original-a0c846c577cc-v1/official.zip')
OUT = Path('/tmp/f24-source72-original-a0c846c577cc-v1/all-original-members.tar.zst')

def pin(path):
    h = hashlib.sha256()
    n = 0
    with path.open('rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
            n += len(b)
    return {'bytes': n, 'sha256': h.hexdigest()}

class VerifyStream:
    def __init__(self, stream, expected):
        self.stream, self.expected = stream, expected
        self.digest = hashlib.sha256()
        self.git = hashlib.sha1(b'blob ' + str(expected['bytes']).encode() + b'\0')
        self.count = self.crc = 0
    def read(self, size=-1):
        data = self.stream.read(size)
        self.digest.update(data)
        self.git.update(data)
        self.count += len(data)
        self.crc = zlib.crc32(data, self.crc)
        return data
    def finish(self):
        assert self.read(1) == b''
        actual = {'path': self.expected['path'], 'bytes': self.count,
                  'sha256': self.digest.hexdigest(), 'git_blob': self.git.hexdigest(),
                  'crc32': self.crc}
        assert all(actual[k] == self.expected[k] for k in actual), (actual, self.expected)
        return actual

def main():
    os.nice(10)
    started = time.monotonic()
    inventory = json.loads((ROOT / 'all-members-readback.json').read_bytes())
    assert pin(ZIP) == inventory['archive']
    rows = inventory['members']
    expected = {x['path']: x for x in rows}
    assert len(expected) == len(rows) == 153
    written = []
    with zipfile.ZipFile(ZIP) as z, OUT.open('xb') as raw:
        assert set(z.namelist()) == set(expected)
        with zstandard.ZstdCompressor(level=12, threads=0, write_checksum=True).stream_writer(raw, closefd=False) as enc:
            with tarfile.open(fileobj=enc, mode='w|', format=tarfile.PAX_FORMAT) as tar:
                for row in rows:
                    name = row['path']
                    assert not Path(name).is_absolute() and '..' not in Path(name).parts
                    item = tarfile.TarInfo(name)
                    item.size = row['bytes']
                    item.mode = 0o600
                    item.mtime = 0
                    with z.open(name) as member:
                        source = VerifyStream(member, row)
                        tar.addfile(item, source)
                        written.append(source.finish())
                    print(json.dumps({'completed_members': len(written), 'path': name}), flush=True)
    restored = []
    with OUT.open('rb') as raw, zstandard.ZstdDecompressor().stream_reader(raw) as dec:
        with tarfile.open(fileobj=dec, mode='r|') as tar:
            for item in tar:
                assert item.isfile() and item.name in expected
                source = VerifyStream(tar.extractfile(item), expected[item.name])
                while source.read(1 << 20):
                    pass
                restored.append(source.finish())
    assert restored == written and sum(x['bytes'] for x in written) == inventory['decoded_bytes']
    report = {'schema': 'hepta.source72-original-full-transport.v1',
              'original_artifact_id': 15840066836, 'original_zip': inventory['archive'],
              'transport': {'format': 'tar.zst', 'path': str(OUT), **pin(OUT)},
              'members': written, 'member_count': len(written),
              'decoded_bytes': inventory['decoded_bytes'], 'full_zip_crc_read': True,
              'full_transport_sha_crc_git_readback': True,
              'executed_artifact_members': False, 'elapsed_seconds': time.monotonic()-started}
    target = ROOT / 'full-transport-readback.json'
    with target.open('x') as f:
        json.dump(report, f, indent=2, sort_keys=True)
        f.write('\n')
    print(json.dumps({'report': str(target), 'report_pin': pin(target),
                      'transport': report['transport'], 'members': len(written),
                      'elapsed_seconds': report['elapsed_seconds']}), flush=True)

if __name__ == '__main__':
    main()
