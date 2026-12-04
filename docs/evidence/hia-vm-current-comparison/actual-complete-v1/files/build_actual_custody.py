"""Package existing reviewed source-control and CI evidence without executing it."""
from pathlib import Path
import base64
import gzip
import hashlib
import json
import os

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'actual-custody-v2'
PREVIOUS = ROOT / 'actual-custody-v1'

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def emit(name, raw):
    target = OUT / name
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        assert not target.is_symlink() and target.read_bytes() == raw
    else:
        previous = PREVIOUS / name
        if previous.is_file() and not previous.is_symlink() and previous.read_bytes() == raw:
            os.link(previous, target)
        else:
            with target.open('xb') as stream:
                assert stream.write(raw) == len(raw)
    assert target.read_bytes() == raw
    return {'path': name, **pin(raw)}

OUT.mkdir(mode=0o700, exist_ok=True)
paths = []
for directory in ('f28-original-ci', 'f28-derivation-static-v1', 'f28-verified-original-v1'):
    paths.extend(p for p in (ROOT / directory).rglob('*') if p.is_file())
paths.extend(p for p in (ROOT / 'packager-first-attempt').rglob('*') if p.is_file())
for name in ('actual-original.zip', 'read_actual.py', 'independent-actual-readback.json'):
    paths.append(ROOT / 'execution-v1' / name)
for directory in ('small-actual', 'api'):
    paths.extend(p for p in (ROOT / 'execution-v1' / directory).rglob('*') if p.is_file())
paths.append(Path(__file__).resolve())
paths.append(ROOT / 'restore_actual_custody.py')
assert len(paths) == len(set(paths))
rows = []
for path in sorted(paths):
    assert not path.is_symlink()
    relative = path.relative_to(ROOT).as_posix()
    assert '__pycache__' not in relative and not relative.endswith(('.pyc', '.pyo'))
    raw = path.read_bytes()
    identity = pin(raw)
    if relative == 'execution-v1/actual-original.zip':
        assert identity == {'bytes': 5687620, 'sha256': '177e4ac8b8ceab38db4d4e35ce0f574a4a5a543ad720b555dd4414c9017b0f45',
                            'git_blob': 'ebd03ea8bf5f7b77c6a3ae72e4fb65200ee4fee2'}
    try:
        raw.decode('utf-8')
        text = b'\0' not in raw
    except UnicodeDecodeError:
        text = False
    if text and len(raw) <= 700000:
        carrier = emit('files/' + relative, raw)
        row = {'original_path': relative, 'original': identity, 'encoding': 'utf-8', 'carriers': [carrier]}
    else:
        # Keep the original ZIP itself exact. Large text is compressed only as
        # a reversible transport; the original identity is separately retained.
        decoded = gzip.compress(raw, compresslevel=6, mtime=0) if text else raw
        row = {'original_path': relative, 'original': identity,
               'encoding': 'gzip-base64' if text else 'base64',
               'transport': pin(decoded), 'carriers': []}
        for ordinal, offset in enumerate(range(0, len(decoded), 512 * 1024)):
            part = decoded[offset:offset + 512 * 1024]
            encoded = base64.b64encode(part) + b'\n'
            carrier = emit(f'carriers/{identity["git_blob"]}.{ordinal:04d}.b64', encoded)
            carrier.update({'offset': offset, 'decoded': pin(part)})
            row['carriers'].append(carrier)
    rows.append(row)
manifest = {'schema': 'hepta.vm.current-comparison.complete-actual-custody.v1',
            'source_control_candidate_head': '62c3687756d2004199f7f3bebb5d5171823671bd',
            'source_control_candidate_tree': '6e8a5dd432ef99321f3c060ee3fe98c6a6ee73b0',
            'f28_published_head': '0054e4851ddaffe4cb8caa10de25a886d4f8bcb7',
            'f28_published_tree': '1dfd5d3dd4fab01b1c6a47dff0f50b6d30c5b065',
            'files': rows, 'file_count': len(rows),
            'original_bytes': sum(r['original']['bytes'] for r in rows),
            'source_controls_complete': True, 'f28_verified_original_failure_preserved': True,
            'f28_source49_pass_claimed': False, 'f28_source72_pass_claimed': False,
            'native_execution_performed_by_packager': False}
data = (json.dumps(manifest, sort_keys=True, indent=2) + '\n').encode()
index = emit('INDEX.json', data)
print(json.dumps({'index': index, 'files': len(rows), 'original_bytes': manifest['original_bytes'],
                  'carrier_files': sum(len(r['carriers']) for r in rows)}, sort_keys=True))
