"""Prepare fixed source bytes for source/data controls; run no project author."""
from hashlib import sha1, sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DRAFT = Path('/tmp/hia-discovery-registration-review-38b4/draft')
EXPECTED = {
    'MANIFEST.in': (247778, 'c5dcd5cb9c75ebcf70095073715fda0cc4592676'),
    'tools/hia_selfhost_contract.py': (443876, '50cb9ad17340b67a3cc357779d5398fd3c30de44'),
}
ADDED = ('tools/hia_build_profiles_source.py',
         'tests/test_hia_build_profile_source_projection.py')


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
            'git_blob': sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


records = {}
for name, expected in EXPECTED.items():
    after = (DRAFT / name).read_bytes()
    if name == 'MANIFEST.in':
        insertion = ''.join('include ' + x + '\n' for x in ADDED).encode()
    else:
        insertion = ''.join('    ' + repr(x) + ',\n' for x in ADDED).encode()
    assert after.count(insertion) == 1
    before = after.replace(insertion, b'', 1)
    assert (len(before), pin(before)['git_blob']) == expected
    for label, raw in (('current-before', before), ('current-draft', after)):
        path = ROOT / 'inputs' / label / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        assert path.read_bytes() == raw
        records[label + '/' + name] = pin(raw)
    assert (DRAFT / name).read_bytes() == after
for name, blob in (
        ('MANIFEST.in', 'd93845576b235235ab628418138a84a9fc9c2082'),
        ('tools/hia_selfhost_contract.py', '6e3f3fa2376662fd892acb09d160fe34e6c5df07')):
    raw = (ROOT / 'inputs' / 'legacy-base' / name).read_bytes()
    assert pin(raw)['git_blob'] == blob
    records['legacy-base/' + name] = pin(raw)
report = {'schema': 'hepta.package-relation.fixed-data-inputs.v1',
          'input_records': records,
          'source_generation_executed': False,
          'native_or_vm_execution': False,
          'scope': 'Fixed registration and named source data only.'}
(ROOT / 'DATA_INPUTS.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
print(json.dumps(report, sort_keys=True))
