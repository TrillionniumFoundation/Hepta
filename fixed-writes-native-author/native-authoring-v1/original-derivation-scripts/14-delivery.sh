set -euo pipefail
python -I -B - <<'PY'
from pathlib import Path
from hashlib import sha1, sha256
import json, os, stat, subprocess, tarfile
root = Path(os.environ['HIA_DERIVATION'])
source = Path(os.environ['GITHUB_WORKSPACE'])
identity = json.loads((root / 'source-identity.json').read_bytes())
def pin(path):
    raw = path.read_bytes()
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}
reports = ('preseed/report.json', 'preparation/report.json', 'authoring/report.json',
           'build/qualification.json', 'bootstrap.export.json', 'frontend/qualification.json')
for name in reports:
    assert json.loads((root / name).read_bytes())['passed'] is True, name
frontend = json.loads((root / 'frontend/qualification.json').read_bytes())
assert frontend['source_before'] == frontend['source_after'] == identity
assert frontend['independent_rebuilds'] == 2 and frontend['complete_product_bytes_equal']
delivery = root / 'delivery'
delivery.mkdir(mode=0o700)
files = {}
for original, relative in ((root / 'bootstrap', 'native/bootstrap/linux-x86_64'),
                           (root / 'frontend/frontend', 'native/frontend/linux-x86_64')):
    for path in sorted(original.rglob('*')):
        if path.is_dir():
            continue
        info = path.lstat()
        assert stat.S_ISREG(info.st_mode) and info.st_nlink == 1
        name = relative + '/' + path.relative_to(original).as_posix()
        raw = path.read_bytes()
        target = delivery / name
        target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with target.open('xb') as stream:
            stream.write(raw)
        target.chmod(stat.S_IMODE(info.st_mode))
        assert target.read_bytes() == raw
        files[name] = {**pin(target), 'mode': stat.S_IMODE(info.st_mode),
                       'git_mode': '100755' if info.st_mode & 0o100 else '100644',
                       'git_blob': sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}
assert len(files) == 13
assert sum('/bootstrap/' in name for name in files) == 9
assert sum('/frontend/' in name for name in files) == 4
actual = subprocess.check_output(['/usr/bin/git', 'rev-parse', 'HEAD'], cwd=source, text=True).strip()
assert actual == identity['head'] == os.environ['HIA_EXPECTED_HEAD']
assert not subprocess.check_output(['/usr/bin/git', 'status', '--porcelain=v1', '--untracked-files=no'], cwd=source)
archive = root / 'delivery.tar'
with tarfile.open(archive, 'w', format=tarfile.USTAR_FORMAT) as tar:
    for name in sorted(files):
        tar.add(delivery / name, arcname=name, recursive=False)
with tarfile.open(archive, 'r:') as tar:
    assert set(tar.getnames()) == set(files) and len(tar.getmembers()) == 13
    for member in tar.getmembers():
        raw = tar.extractfile(member).read()
        assert member.isfile() and {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()} == {key: files[member.name][key] for key in ('bytes', 'sha256')}
        assert member.mode == files[member.name]['mode']
result = {'schema': 'hepta.hia.native-source-derivation-delivery.v1', 'passed': True,
          'source': identity, 'source_derivation_only': True, 'whole_cold_qualified': False,
          'whole_native_delivery_qualified': False, 'historical_qualification_reused': False,
          'production_authority_changed': False, 'files': files, 'archive': pin(archive),
          'reports': {name: pin(root / name) for name in reports},
          'github_run_id': os.environ['GITHUB_RUN_ID'], 'github_run_attempt': os.environ['GITHUB_RUN_ATTEMPT']}
(root / 'delivery-manifest.json').write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
print(json.dumps(result, sort_keys=True))
PY
