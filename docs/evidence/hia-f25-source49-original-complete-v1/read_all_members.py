"""Read every byte of the unchanged original F25 Source49 artifact as data."""
import hashlib
import json
from pathlib import Path
import time
import zipfile
import zlib

HERE = Path(__file__).resolve().parent
ARCHIVE = Path('/tmp/hia-f25-source49-original-a0c846c577cc.zip')
started = time.monotonic_ns()
raw = ARCHIVE.read_bytes()
assert len(raw) == 11022236
assert hashlib.sha256(raw).hexdigest() == '519a1c99f862cc04324a4e5932d333532ef1c90d1592ecd4bec8a51bfe911cec'
rows = []
with zipfile.ZipFile(ARCHIVE) as archive:
    infos = archive.infolist()
    assert len(infos) == 178 and len({info.filename for info in infos}) == 178
    for info in infos:
        assert not info.is_dir() and not info.filename.startswith('/') and '..' not in Path(info.filename).parts
        digest = hashlib.sha256()
        git = hashlib.sha1(b'blob ' + str(info.file_size).encode() + b'\0')
        size, crc = 0, 0
        with archive.open(info) as stream:
            while block := stream.read(1 << 20):
                size += len(block)
                digest.update(block)
                git.update(block)
                crc = zlib.crc32(block, crc)
        assert size == info.file_size and crc == info.CRC
        rows.append({'path': info.filename, 'bytes': size, 'sha256': digest.hexdigest(),
                     'git_blob': git.hexdigest(), 'crc32': crc})
    original_log = archive.read('hia-slot-operations-source.log').decode()
value = {'schema': 'hepta.f25.source49-complete-original-members.v1',
         'head': '524da27dc40a5f88911699710be27be7696259ab',
         'run': 47326978365, 'job': 145020535745, 'artifact_id': 15842029085,
         'archive': {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()},
         'members': rows, 'decoded_bytes': sum(row['bytes'] for row in rows),
         'member_count': len(rows), 'all_crc_sha_git_checked': True,
         'product_or_artifact_code_executed': False,
         'elapsed_ns': time.monotonic_ns() - started, 'original_test_log': original_log}
(HERE / 'all-members-readback.json').write_text(json.dumps(value, indent=2, sort_keys=True) + '\n')
print(json.dumps({key: value[key] for key in ('member_count', 'decoded_bytes', 'archive', 'elapsed_ns', 'original_test_log')}))
