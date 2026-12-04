"""Retire only exact, already rooted duplicates owned by this subagent."""
from pathlib import Path
from hashlib import sha256, sha1
import json
import os
import time

def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
            'git_blob': sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

base = Path('/tmp/hia-custody-publication-v1')
source = json.loads((base / 'source-published.json').read_bytes())
delivery = json.loads((base / 'd30-published.json').read_bytes())
assert source['head'] == '3e17c9e809827280b86f80d86769162f4cc319e9'
assert delivery['head'] == 'a4598affaf3fd703755002f154d4eb148c267e08'
for document in (source, delivery):
    ref = json.loads(document['api']['fresh']['structuredContent']['content'])
    assert ref['object']['sha'] == document['head']
rows = json.loads(Path('/tmp/d30-complete-custody-v1/CARRIERS.json').read_bytes())
targets = []
for row in rows:
    for parent in (Path('/tmp/d30-complete-custody-v1'), Path('/tmp/d30-complete-custody-v1/fresh-git')):
        path = parent / row['path']
        assert path.is_file() and not path.is_symlink()
        actual = pin(path.read_bytes())
        assert actual == row['encoded']
        targets.append({'path': str(path), 'pin': actual, 'rooted_commit': delivery['head'],
                        'rooted_carrier_blob': actual['git_blob']})
for name in ('delivery', 'evidence'):
    path = Path('/tmp/d30-complete-git-readback-v1') / name / 'original.zip'
    retained = Path('/tmp/d30-original-derivation-v1') / name / 'original.zip'
    assert path.is_file() and not path.is_symlink()
    actual = pin(path.read_bytes())
    assert actual == pin(retained.read_bytes())
    targets.append({'path': str(path), 'pin': actual, 'retained_exact_local': str(retained),
                    'rooted_commit': delivery['head']})
path = Path('/tmp/hia-f30-original393-full-git-readback-v1/source-controls-and-original393.zip')
retained = Path('/tmp/hia-f30-original393-full-git-readback-v2/source-controls-and-original393.zip')
actual = pin(path.read_bytes())
assert actual == pin(retained.read_bytes()) and actual['git_blob'] == 'e3d86d383299249a4be923974e2624651e089ad3'
targets.append({'path': str(path), 'pin': actual, 'retained_exact_local': str(retained),
                'rooted_commit': source['head']})
report = {'schema': 'hepta.local.rooted-duplicate-retirement.v1', 'started_ns': str(time.time_ns()),
          'status': 'VALIDATED_NOT_REMOVED', 'files': targets, 'bytes': sum(x['pin']['bytes'] for x in targets),
          'unique_original_evidence_removed': False, 'other_agent_files_touched': False}
out = base / 'local-duplicate-retirement.json'
assert not out.exists()
out.write_text(json.dumps(report, indent=2) + '\n')
for row in targets:
    Path(row['path']).unlink()
    assert not Path(row['path']).exists()
report['status'] = 'REMOVED_VERIFIED_ROOTED_DUPLICATES_ONLY'
report['finished_ns'] = str(time.time_ns())
report['free_tmp_bytes'] = os.statvfs('/tmp').f_bavail * os.statvfs('/tmp').f_frsize
out.write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps({k:report[k] for k in ('status','bytes','free_tmp_bytes')}, sort_keys=True))
