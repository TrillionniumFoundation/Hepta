set -euo pipefail
command -v strace
command -v as
command -v objcopy
git fetch --no-tags --depth=2 origin 10d5d035788cf61cad9db5cb83063d4d0e777fa7
python -I -B - <<'PY'
from pathlib import Path
from hashlib import sha1, sha256
import json, os, re, subprocess
source = Path(os.environ['GITHUB_WORKSPACE'])
output = Path(os.environ['HIA_DERIVATION'])
output.mkdir(mode=0o700, exist_ok=False)
def git(*args):
    return subprocess.check_output(['/usr/bin/git', '--no-replace-objects', *args], cwd=source)
def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}
expected = os.environ['HIA_EXPECTED_HEAD']
assert re.fullmatch('[0-9a-f]{40}', expected)
identity = {'head': git('rev-parse', 'HEAD').decode().strip(),
            'tree': git('rev-parse', 'HEAD^{tree}').decode().strip(),
            'tracked_status': git('status', '--porcelain=v1', '--untracked-files=no').decode()}
assert identity['head'] == expected and not identity['tracked_status']
assert not list(source.rglob('*.pyc')) and not list(source.rglob('*.pyo'))
(output / 'source-identity.json').write_text(json.dumps(identity, indent=2) + '\n')
carrier = '10d5d035788cf61cad9db5cb83063d4d0e777fa7'
parent = '5622dafbcfa10ad0c6f99214994ee7dcf71523e0'
commit = git('cat-file', 'commit', carrier)
assert sha1(b'commit ' + str(len(commit)).encode() + b'\0' + commit).hexdigest() == carrier
assert [line.split()[1] for line in commit.decode().splitlines() if line.startswith('parent ')] == [parent]
assert git('rev-parse', parent + '^{tree}').decode().strip() == '3987d656b5baf0138abe2ad8500f798a72bd45f5'
roots = (
    ('hia-seed-assembly', 2253647, '671a968198e651e79e87a17a1ca3cf2fddcfaaf37572666479b9057ff670968c'),
    ('hia-seed-projector', 418284, 'bded06c364aa15811da6f3d005b31e06342df6261705db636692d73f41e37369'),
    ('hia-seed-backend', 150975, 'd7d02d3dcd889c18e95645857df2b36871319ed11734df2ab4d9a8f42a1b66fb'),
    ('hia-seed-filter-pack', 14373, 'bd9f7c5d09a044737c549f860a581bb44e9d5e007fd9dd1ce15524cafff918f0'),
    ('hia-cold-qualification-driver', 515477, 'a741e4a0bc27f7f5bd4820080913f80a999957e4fa51b49df1655c26977693de'),
    ('hia-independent-subprocess', 155730, '85d1e1a6b05351a4bc35ec210b69fa86d32ea7f63dfb629c477d93af606ee99b'),
    ('hia-cold-process-owner', 169691, 'c1afe45376530e8a59b40164b85ee54a129d158fccf33fc45d0f7f91818d49c6'),
)
directory = output / 'original-roots'
directory.mkdir(mode=0o700)
rows, custody = [], []
for name, size, digest in roots:
    member = 'native/bootstrap/linux-x86_64/bin/' + name
    blob = git('rev-parse', carrier + ':' + member).decode().strip()
    raw = git('cat-file', 'blob', blob)
    assert sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest() == blob
    assert pin(raw) == {'bytes': size, 'sha256': digest}
    path = directory / name
    with path.open('xb') as stream:
        stream.write(raw)
    path.chmod(0o500)
    assert path.read_bytes() == raw and path.stat().st_nlink == 1
    rows.append({'name': name, 'path': str(path), **pin(raw)})
    custody.append({'name': name, 'member': member, 'git_blob': blob, **pin(raw)})
receipt = {'schema': 'hepta.hia.native-cold-bootstrap-inputs.v1',
           'historical_qualification_reused': False, 'bootstrap': rows}
(directory / 'original-roots.json').write_text(json.dumps(receipt, indent=2) + '\n')
(directory / 'custody.json').write_text(json.dumps({
    'carrier_commit': carrier, 'actual_parent': parent, 'commit_object': pin(commit),
    'source': identity, 'historical_qualification_reused': False, 'files': custody,
}, indent=2) + '\n')
print(json.dumps({'source': identity, 'original_root_count': len(rows)}))
PY
