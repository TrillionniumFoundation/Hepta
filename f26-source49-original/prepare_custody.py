"""Package only explicitly owned public original evidence and pure data readers."""
from pathlib import Path
import base64
import hashlib
import io
import json
import os
import tarfile
import zstandard

ROOT = Path(__file__).parent
PACK = Path('/tmp/hia-f26-source49-custody-a0c846c577cc-v1')
PACK.mkdir(mode=0o700)
(PACK / 'carriers').mkdir(mode=0o700)


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def save(path, value):
    raw = (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()
    with path.open('xb') as out:
        out.write(raw)
    assert path.read_bytes() == raw
    return pin(raw)


ref = Path('/workspace/scratch/a0c846c577cc/f26-core-static-policy-v1/recovered-original-v2/files/source-after.json')
(ROOT / 'reference').mkdir(mode=0o700)
source_raw = ref.read_bytes()
(ROOT / 'reference/source-after.json').write_bytes(source_raw)
sem = json.loads((ROOT / 'semantic-readback.json').read_bytes())
assert pin(source_raw) == {k: sem['frozen_source_inventory'][k] for k in ('bytes', 'sha256', 'git_blob')}
names = [
    'original.zip', 'original-artifact-api.json', 'original-source-api-observation.json',
    'read_original.py', 'read_semantics.py', 'prepare_custody.py', 'verify_custody.py',
    'full-readback.json', 'semantic-readback.json', 'all-raw-members.json',
    'selected-index.json', 'recovery-event.json', 'reference/source-after.json',
]
names += [str(p.relative_to(ROOT)) for p in sorted((ROOT / 'selected').iterdir()) if p.is_file()]
assert not any('private' in n or 'download' in n for n in names)
entries = []
packet_path = PACK / 'complete-original-zip-and-readers.tar.zst'
with packet_path.open('xb') as raw, zstandard.ZstdCompressor(level=9).stream_writer(raw, closefd=False) as compressed:
    with tarfile.open(fileobj=compressed, mode='w|', format=tarfile.PAX_FORMAT) as archive:
        for name in names:
            b = (ROOT / name).read_bytes()
            row = {'path': name, **pin(b)}
            entries.append(row)
            info = tarfile.TarInfo(name)
            info.size = len(b)
            info.mode = 0o644
            info.uid = info.gid = info.mtime = 0
            archive.addfile(info, io.BytesIO(b))
    compressed.flush(zstandard.FLUSH_FRAME)
    raw.flush()
    os.fsync(raw.fileno())
packet = packet_path.read_bytes()
parts = []
for ordinal, offset in enumerate(range(0, len(packet), 512 << 10)):
    raw = packet[offset:offset + (512 << 10)]
    carrier_name = 'carriers/part-%03d.json' % ordinal
    value = {'schema': 'hepta.data-only.complete-archive-part.v1',
             'ordinal': ordinal, 'offset': offset, **pin(raw),
             'base64': base64.b64encode(raw).decode('ascii')}
    carrier_pin = save(PACK / carrier_name, value)
    parts.append({'path': carrier_name, 'ordinal': ordinal, 'offset': offset,
                  'raw': pin(raw), 'carrier': carrier_pin})
index = {'schema': 'hepta.f26.source49.original-custody-index.v1',
         'original_execution_status': 'FAIL', 'archive_members_executed': False,
         'source_artifact': {'id': 15857211087, 'run': 47348539922, 'job': 145094544439,
                             'head': '3e09c2e943706e049a8bfdc65a85aaa705ce9e6b'},
         'original_zip': pin((ROOT / 'original.zip').read_bytes()),
         'original_members': 164, 'original_raw_bytes': 518933971,
         'all_original_raw_bytes_preserved_in_exact_official_zip': True,
         'packet': pin(packet), 'packet_members': entries,
         'packet_member_count': len(entries), 'packet_raw_bytes': sum(r['bytes'] for r in entries),
         'parts': parts, 'expiring_private_download_url_excluded': True,
         'complete_job_log_not_yet_available_while_job_running': True}
save(ROOT / 'INDEX.json', index)
save(PACK / 'INDEX.json', index)
upload = []
for row in parts:
    upload.append({'path': 'f26-source49-original/' + row['path'],
                   'local_path': str(PACK / row['path']), **row['carrier']})
for name in ['INDEX.json', 'read_original.py', 'read_semantics.py', 'prepare_custody.py',
             'verify_custody.py', 'semantic-readback.json', 'full-readback.json',
             'recovery-event.json', 'original-artifact-api.json', 'original-source-api-observation.json']:
    upload.append({'path': 'f26-source49-original/' + name,
                   'local_path': str(ROOT / name), **pin((ROOT / name).read_bytes())})
save(ROOT / 'upload-manifest.json', upload)
print(json.dumps({'packet': index['packet'], 'parts': len(parts), 'members': len(entries),
                  'raw_bytes': index['packet_raw_bytes'], 'upload_rows': len(upload)}))
