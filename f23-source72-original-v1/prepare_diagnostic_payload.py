"""Select exact data from the original artifact for a bounded source diagnosis."""
import hashlib
import io
import json
from pathlib import Path
import tarfile
import zipfile

ROOT = Path('/workspace/scratch/a0c846c577cc/f23-source72-original-v1')
OUT = Path('/tmp/f23-source72-original-a0c846c577cc-v1/diagnostic-data.tar.xz')
PREFIX = 'component/source-10866-1796380891463341341/'
ORDINALS = tuple(range(232)) + tuple(range(11938, 11946))

def pin(data):
    return {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}

with zipfile.ZipFile('/tmp/f23-source72-original-a0c846c577cc-v1/official.zip') as z:
    original_inputs = z.read(PREFIX + 'originals/complete-inputs.json')
    inputs = json.loads(original_inputs)['cases']
    assert len(inputs) == 15830
    files = {'complete-inputs.json': original_inputs,
             'source-before.json': z.read(PREFIX + 'complete-vm/candidate/source-before.json')}
    selected = set(ORDINALS)
    for channel in ('observations.jsonl', 'case-terminals.jsonl', 'raw-tracebacks.jsonl'):
        rows = []
        with z.open(PREFIX + 'originals/complete-first/' + channel) as f:
            for ordinal, raw in enumerate(f):
                if ordinal in selected:
                    assert raw.endswith(b'\n') and json.loads(raw)['id'] == inputs[ordinal]['id']
                    rows.append(raw)
        assert len(rows) == len(ORDINALS)
        files['expected-' + channel] = b''.join(rows)
    source = json.loads(files['source-before.json'])
    inventory = {x['path']: x for x in json.loads((ROOT.parent/'f23-root/source-after.json').read_bytes())}
    assert len(source) == 586
    for name, expected in source.items():
        assert {k: inventory[name][k] for k in ('bytes', 'sha256')} == expected, name
    manifest = {'schema': 'hepta.source72-bounded-diagnostic-input.v1',
                'source_commit': '9bc700ad066756e89f02071f6796804fd7fb21d9',
                'source_tree': '3bec677c931562458f2351f4bb98c9ef02bd0c32',
                'official_artifact': 15835071174,
                'official_zip_sha256': 'd4dd89b5837f56698a565673d969d5b1832998f34bc5202b0384f6314e76500b',
                'full_domain_count': len(inputs), 'selected_count': len(ORDINALS),
                'ordinals': list(ORDINALS), 'ordered_ids': [inputs[n]['id'] for n in ORDINALS],
                'pending_ordinal': 11941,
                'pending_id': 'generator_protocol.send-none.outer0.fault.43.KeyError',
                'files': {name: pin(raw) for name, raw in files.items()},
                'source_pin_count': len(source),
                'purpose': 'diagnosis only; this is not the full 15830-case qualification'}
    files['input-manifest.json'] = (json.dumps(manifest, sort_keys=True, indent=2) + '\n').encode()
with tarfile.open(OUT, mode='x:xz', preset=6, format=tarfile.PAX_FORMAT) as tar:
    for name, data in sorted(files.items()):
        info = tarfile.TarInfo(name)
        info.size, info.mode, info.mtime = len(data), 0o600, 0
        tar.addfile(info, io.BytesIO(data))
with tarfile.open(OUT, mode='r:xz') as tar:
    assert set(tar.getnames()) == set(files)
    for item in tar:
        assert tar.extractfile(item).read() == files[item.name]
report = {'archive': {'path': str(OUT), **pin(OUT.read_bytes())},
          'files': {name: pin(raw) for name, raw in files.items()},
          'source_pin_count': 586, 'selected_count': 240,
          'complete_immutable_data_readback': True,
          'source_commit': manifest['source_commit'], 'original_domain_count': 15830}
(ROOT/'diagnostic-input-readback.json').write_text(json.dumps(report, indent=2, sort_keys=True)+'\n')
(ROOT/'diagnostic-input-manifest.json').write_bytes(files['input-manifest.json'])
print(json.dumps(report))
