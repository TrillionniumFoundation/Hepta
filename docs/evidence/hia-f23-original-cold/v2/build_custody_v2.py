"""Package retained original failure data; never execute a product image."""
from pathlib import Path
import base64
import gzip
import hashlib
import io
import json
import re
import tarfile
import zipfile

BASE = Path(__file__).resolve().parent
ROOT = BASE.parent / 'f23-root'
OUT = BASE / 'custody'
OUT.mkdir(exist_ok=True)

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

files = {}
excluded = []

def add(name, path):
    assert name not in files and not Path(name).is_absolute() and '..' not in Path(name).parts
    if 'private' in path.name:
        excluded.append({'path': name, 'reason': 'private transfer metadata'})
        return
    raw = path.read_bytes()
    assert not re.search(rb'https://[^\s"\x00]+(?:[?&]sig=|X-Amz-Signature=)', raw), name
    files[name] = raw

for path in sorted(ROOT.rglob('*')):
    if path.is_file():
        add('root/' + path.relative_to(ROOT).as_posix(), path)

for label in ('formal', 'core-native'):
    source = BASE / label
    readback = json.loads((source / 'readback.json').read_bytes())
    assert readback['all_members_read_crc_and_sha256'] and readback['source_matches_count'] == 1897
    add(label + '/readback.json', source / 'readback.json')
    member_map = {row['path']: row for row in readback['members']}
    # Select whole original receipts and streams, in addition to the full traces
    # and manifests selected by the complete ZIP reader.
    with zipfile.ZipFile(source / 'original.zip') as original:
        selected = {row['path'] for row in readback['selected']}
        selected.update(name for name in original.namelist()
                        if re.search(r'\.native-cold/(?:00-bootstrap|01-cold)\.(?:receipt|stdout|stderr)$', name))
        for name in sorted(selected):
            raw = original.read(name)
            assert all(pin(raw)[key] == member_map[name][key] for key in ('bytes', 'sha256', 'git_blob'))
            target = label + '/selected/' + name
            assert target not in files
            files[target] = raw

for name in ('recover_original_artifacts.py', 'generate_hia_cold_replay_owner.original.py',
             'bootstrap_diagnostic_driver_v1.py', 'bootstrap-diagnostic-v1.request.json',
             'reader-v2.py', 'reader-v2-regression.json', 'interrupted-upload-v1.json'):
    add('recovery/' + name, BASE / name)

tar_stream = io.BytesIO()
with tarfile.open(fileobj=tar_stream, mode='w', format=tarfile.PAX_FORMAT) as archive:
    for name, raw in sorted(files.items()):
        entry = tarfile.TarInfo(name)
        entry.size = len(raw)
        entry.mode = 0o644
        entry.uid = entry.gid = entry.mtime = 0
        archive.addfile(entry, io.BytesIO(raw))
bundle = gzip.compress(tar_stream.getvalue(), compresslevel=9, mtime=0)
(OUT / 'selected-originals.tar.gz').write_bytes(bundle)
parts = []
(OUT / 'parts').mkdir(exist_ok=True)
for number, offset in enumerate(range(0, len(bundle), 262144)):
    block = bundle[offset:offset + 262144]
    raw = base64.b64encode(block) + b'\n'
    name = 'parts/part-' + str(number).zfill(4) + '.base64'
    (OUT / name).write_bytes(raw)
    parts.append({'path': name, **pin(raw), 'decoded': pin(block), 'offset': offset})
manifest = {'schema': 'hepta.f23.original-cold-custody.v2',
            'source': {'commit': '9bc700ad066756e89f02071f6796804fd7fb21d9',
                       'tree': '3bec677c931562458f2351f4bb98c9ef02bd0c32'},
            'original_failures_preserved': True, 'whole_native_gate_qualified': False,
            'native_execution_repeated_for_restoration': False,
            'bundle': pin(bundle), 'parts': parts,
            'members': [{'path': name, **pin(raw)} for name, raw in sorted(files.items())],
            'member_count': len(files), 'original_bytes': sum(map(len, files.values())),
            'excluded': excluded,
            'limitations': [
                'Full original Actions ZIP containers are identified and were fully CRC/SHA/source-checked; this bundle preserves selected complete original files, not every ZIP member.',
                'The diagnostic 80228643-byte syscall trace remains on ROG; complete recorded guard/tail excerpts and the original full-trace hash are retained here.',
                'ROG source-before.reconstructed.json is explicitly a byte-identical local reconstruction verified against fresh full remote file metadata, not a completed raw remote download.',
                'The interrupted v1 packet was not fully published before /tmp loss; its 24 completed Git carriers are preserved separately and are explicitly incomplete.',
                'The successful direct bootstrap diagnostic is a different launch context and does not close the original coordinator rc74 failure.',
                'The prior local predicate comparison and extra unuploaded assembly object carriers were lost with /tmp; later analysis must not present those as retained original data.'
            ]}
(OUT / 'INDEX.json').write_text(json.dumps(manifest, indent=2, sort_keys=True) + '\n')
with tarfile.open(fileobj=io.BytesIO(gzip.decompress(bundle)), mode='r:') as archive:
    members = archive.getmembers()
    assert len(members) == len(files)
    for member in members:
        assert member.isfile() and archive.extractfile(member).read() == files[member.name]
upload = [{'path': row['path'], **{key: row[key] for key in ('bytes', 'sha256', 'git_blob')}} for row in parts]
upload += [{'path': 'INDEX.json', **pin((OUT / 'INDEX.json').read_bytes())}]
(OUT / 'upload-manifest.json').write_text(json.dumps(upload, indent=2, sort_keys=True) + '\n')
print(json.dumps({'bundle': pin(bundle), 'member_count': len(files),
                  'original_bytes': manifest['original_bytes'], 'parts': len(parts),
                  'index': pin((OUT / 'INDEX.json').read_bytes()), 'upload_files': len(upload)}, sort_keys=True))
