"""Read every official ZIP byte as data; retain small originals verbatim."""
from pathlib import Path
import hashlib
import json
import time
import zipfile
import zlib

ROOT = Path('/workspace/scratch/a0c846c577cc/f24-source72-original-v1')
TEMP = Path('/tmp/f24-source72-original-a0c846c577cc-v1')
ZIP = TEMP / 'official.zip'
EXPECTED = {'bytes': 193340487, 'sha256': '1f0241239a4f580688609cf9561930bd6165f2c88aeb4f822d44f7f97929c8f9'}

def pin(path):
    h = hashlib.sha256()
    n = 0
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1 << 20), b''):
            h.update(block)
            n += len(block)
    return {'bytes': n, 'sha256': h.hexdigest()}

def main():
    started = time.monotonic()
    assert pin(ZIP) == EXPECTED
    selected = TEMP / 'selected'
    selected.mkdir(exist_ok=True)
    rows = []
    with zipfile.ZipFile(ZIP) as archive:
        names = archive.namelist()
        assert len(names) == len(set(names)) == 153
        for info in archive.infolist():
            assert not info.is_dir()
            rel = Path(info.filename)
            assert not rel.is_absolute() and '..' not in rel.parts
            sha = hashlib.sha256()
            git = hashlib.sha1(b'blob ' + str(info.file_size).encode() + b'\0')
            crc = size = 0
            retained = bytearray() if info.file_size <= 2300000 else None
            with archive.open(info) as stream:
                for block in iter(lambda: stream.read(1 << 20), b''):
                    sha.update(block)
                    git.update(block)
                    crc = zlib.crc32(block, crc)
                    size += len(block)
                    if retained is not None:
                        retained.extend(block)
            assert size == info.file_size and crc == info.CRC
            row = {'path': info.filename, 'bytes': size, 'compressed_bytes': info.compress_size,
                   'sha256': sha.hexdigest(), 'git_blob': git.hexdigest(), 'crc32': crc}
            rows.append(row)
            if retained is not None:
                target = selected / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                with target.open('xb') as stream:
                    stream.write(retained)
                assert pin(target) == {k: row[k] for k in ('bytes', 'sha256')}
    assert sum(r['bytes'] for r in rows) == 3253557844
    report = {'schema': 'hepta.f24.source72-original-all-members-read.v1',
              'artifact_id': 15840066836, 'run': 47316838631, 'job': 144985946369,
              'source_commit': '19770161b2589ff80457482f96f8006b3da81693',
              'archive': EXPECTED, 'members': rows, 'member_count': len(rows),
              'decoded_bytes': sum(r['bytes'] for r in rows),
              'all_crc_verified': True, 'executed_members': False,
              'elapsed_seconds': time.monotonic() - started}
    target = ROOT / 'all-members-readback.json'
    with target.open('x') as stream:
        json.dump(report, stream, indent=2, sort_keys=True)
        stream.write('\n')
    print(json.dumps({'report': str(target), **pin(target),
                      'members': len(rows), 'decoded_bytes': report['decoded_bytes'],
                      'elapsed_seconds': report['elapsed_seconds']}), flush=True)

if __name__ == '__main__':
    main()
