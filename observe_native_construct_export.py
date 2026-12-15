"""Observe unchanged public construction/export on the exact prepared source.

All native budgets and the original capture_chain_command call block remain.
Preparation and preseed are retained inputs, not re-executed qualifications.
"""
from pathlib import Path, PurePosixPath
import argparse
import gzip
import hashlib
import importlib.metadata
import io
import json
import os
import platform
import stat
import subprocess
import sys
import time
import traceback
import urllib.request
import zipfile

HEAD = 'aa91273099b1b7e4b358d7e4e19bb2b3263753d3'
TREE = '4631ffb3b1c0f1459361e0c22c1bf33d5c4dc94b'
PREPARED_FROM = 'df7efdb10f957ae8ecd411ad0f353abf8e6919ea'
COUNT = 11239
SOURCE_BYTES = 704286500
AUTHORITY_SHA256 = '0e59205db3c29c552a864f2bc171876eb2fe572facb01a803c74d2f594732924'
PREPARATION_PIN = dict(bytes=40458, sha256='2a917654a41fb84ede9d7c8621d1b93e481bf80811aee9c4c471c736f5436fdb')
PRESEED_PIN = dict(bytes=67621, sha256='5f5fd895c51e4497f5ac167ddeaece3ec8a0089ff8b8361446703df657884d13')
ORIGINAL_EXECUTION_PIN = dict(bytes=2353, sha256='6275d5fdf86459d264e846be2afa284f1ac91e82406f804a4a47826258a8e35d')
RUNNER_BRANCH = 'audit/hia-aa912-construct-export-actions-38b4-v1'
RUNNER_FILES = ('.github/workflows/hia-construct-export-aa912.yml', 'observe_native_construct_export.py')
DRIVERS = {
    'tools/hia_native_cold_construct.py': '2410a14a72c62671b70ace62845b23f541eb616b',
    'tools/hia_native_cold_export.py': '416f9d96ce0ee587a76d6f78605c4a115bb04919',
    'tools/hia_native_cold_chain.py': '2a173b1f21d6c168be659f4da62b59d543ada94e',
}
EXPECTED_CALL_LABELS = (
    'release-source-dependencies', 'release-stage-recipes', 'worker-native-authority',
    'source-qualification-phases', 'native-contract-producer', 'worker-native-authority-check',
    'source_release_cold_admit-check', 'cold_report_admit-check', 'release-stage-recipes-check',
    'source-qualification-phases-check', 'release-contract-check',
)

PUBLIC_INPUTS = {
  "normal/actions-original.zip": {
    "commit": "89e53c08b0a8d448737a577cafcaa64cec15943d",
    "path": "docs/audit/evidence/native-df7-normal-prepare-actions-38b4/archive/original-normal-prepare.zip",
    "bytes": 5955340,
    "sha256": "56e1c752dc13527553c60886380cbdff9622ffde00a58d001d696a2e80759037",
    "git_blob": "c84339bde03619098606fa6ef19641513640d810"
  },
  "normal/ARTIFACT_MANIFEST.json": {
    "commit": "89e53c08b0a8d448737a577cafcaa64cec15943d",
    "path": "docs/audit/evidence/native-df7-normal-prepare-actions-38b4/ARTIFACT_MANIFEST.json",
    "bytes": 41694,
    "sha256": "4c8bb15b29c1ccc47f44f301c6ff2eb37168d44f15b05de183b564813f3531bd",
    "git_blob": "1b670f37aab6a1e77e8b70e0820abbcd18fac489"
  },
  "roots/current-bootstrap-originals.zip": {
    "commit": "806fd6b2940824c5896ef273d76c77ced977edd0",
    "path": "docs/audit/evidence/current-source-frame-060-normal-preparation-actions-38b4/bootstrap/current-bootstrap-originals.zip",
    "bytes": 358303,
    "sha256": "bc530b57dd9ed9a9dc7e42c59381af570a1e8c79bcd5796f1390222d1cc6c95c",
    "git_blob": "15abbf57d385c047cb201d5e539f328f370841c1"
  },
  "roots/CUSTODY.json": {
    "commit": "806fd6b2940824c5896ef273d76c77ced977edd0",
    "path": "docs/audit/evidence/current-source-frame-060-normal-preparation-actions-38b4/bootstrap/CUSTODY.json",
    "bytes": 7853,
    "sha256": "510122d24fd42c77a53f84e7b54f0f59b8eb75d7e935754ca4e2d61a8f50daf2",
    "git_blob": "7e4cc66af84016ef5c8af6b8c178ace9e030088b"
  },
  "preseed-original-report.json": {
    "commit": "9dd7c6befa3f82e305783497b6093e68259e0da9",
    "path": "docs/audit/evidence/native-060-actions-preseed-inputs-38b4/preseed-original-report.json",
    "bytes": 67621,
    "sha256": "5f5fd895c51e4497f5ac167ddeaece3ec8a0089ff8b8361446703df657884d13",
    "git_blob": "0368f01e716bc52143d41fd834cd7324ca268125"
  },
  "preseed-original-observation.json": {
    "commit": "9dd7c6befa3f82e305783497b6093e68259e0da9",
    "path": "docs/audit/evidence/native-060-actions-preseed-inputs-38b4/preseed-original-observation.json",
    "bytes": 14196,
    "sha256": "261247e0a63dcfda0b4e2544beeb3b3138f1330178f96cae2085ab0d862a5104",
    "git_blob": "604f4a94e033cf8e7848662fb912a9c4e6e3565b"
  },
  "products/hia-source-contract": {
    "commit": "9dd7c6befa3f82e305783497b6093e68259e0da9",
    "path": "docs/audit/evidence/native-060-actions-preseed-inputs-38b4/products/hia-source-contract",
    "bytes": 59728,
    "sha256": "8d695b0ce40adde9ead0c35c7e4e2fc989d6e0c651899a107080ef8c695ed81f",
    "git_blob": "f35963df6fc356368deff19d3e566325f8e8f67e"
  },
  "products/tmp-build-entry-packer": {
    "commit": "9dd7c6befa3f82e305783497b6093e68259e0da9",
    "path": "docs/audit/evidence/native-060-actions-preseed-inputs-38b4/products/tmp-build-entry-packer",
    "bytes": 27828,
    "sha256": "7052ce4a8a44cf84ac2b5b722b12a34600771d47fe893e193866d9ddd428882e",
    "git_blob": "689d904b499d30e1099ca12b77a2c4fc46a20c2d"
  },
  "products/tmp-build-entry-policy": {
    "commit": "9dd7c6befa3f82e305783497b6093e68259e0da9",
    "path": "docs/audit/evidence/native-060-actions-preseed-inputs-38b4/products/tmp-build-entry-policy",
    "bytes": 289224,
    "sha256": "366ae951604b03cbf7ac27b96326e46607c69c664f2bdbd818c7f4760d3a64d1",
    "git_blob": "fce56788eea167714cb262eb5802f4072d8030bb"
  },
  "products/tmp-cold-sha256-flat": {
    "commit": "9dd7c6befa3f82e305783497b6093e68259e0da9",
    "path": "docs/audit/evidence/native-060-actions-preseed-inputs-38b4/products/tmp-cold-sha256-flat",
    "bytes": 97423,
    "sha256": "78fbaa063ef5b054e2888332242cb2538a93d4af6daa43b080bbe6ada1b3cc80",
    "git_blob": "ec50cb1ccd42a653e638453fe2d9c0b227e26351"
  },
  "products/tmp-source-bootstrap-entry-packer": {
    "commit": "9dd7c6befa3f82e305783497b6093e68259e0da9",
    "path": "docs/audit/evidence/native-060-actions-preseed-inputs-38b4/products/tmp-source-bootstrap-entry-packer",
    "bytes": 27828,
    "sha256": "87c88553a5c93b67504d4005911dcd3b28d49b5d4265fedaa2528f211af8db62",
    "git_blob": "75ac3e5bd25efe7712df7be797c1e648348ca1ef"
  },
  "products/tmp-source-bootstrap-entry-policy": {
    "commit": "9dd7c6befa3f82e305783497b6093e68259e0da9",
    "path": "docs/audit/evidence/native-060-actions-preseed-inputs-38b4/products/tmp-source-bootstrap-entry-policy",
    "bytes": 294473,
    "sha256": "885901388a9f636691e20989061cc30ffaf4cba2ca4f06820a17b6f349cca2cb",
    "git_blob": "b8aca7800fcf38280eabce316bf6fe3782782715"
  }
}
ROOTS = [
  {
    "name": "hia-seed-assembly",
    "bytes": 2253647,
    "sha256": "671a968198e651e79e87a17a1ca3cf2fddcfaaf37572666479b9057ff670968c",
    "git_blob": "d158dc426261df61635677f0a862cd93c7cf0fc6",
    "original_path": "/home/qq/hia-audit-38b4-20261213/hepta-full-composition-38b4-v1/native-keyword-current-616618-preseed-v2/current-bootstrap/hia-seed-assembly"
  },
  {
    "name": "hia-seed-projector",
    "bytes": 418284,
    "sha256": "bded06c364aa15811da6f3d005b31e06342df6261705db636692d73f41e37369",
    "git_blob": "bb7477ab9733433b89bcb825346544abdb82e0a0",
    "original_path": "/home/qq/hia-audit-38b4-20261213/hepta-full-composition-38b4-v1/native-keyword-current-616618-preseed-v2/current-bootstrap/hia-seed-projector"
  },
  {
    "name": "hia-seed-backend",
    "bytes": 150975,
    "sha256": "d7d02d3dcd889c18e95645857df2b36871319ed11734df2ab4d9a8f42a1b66fb",
    "git_blob": "c48a3608c635c4e4054f6495df3e954cc4024844",
    "original_path": "/home/qq/hia-audit-38b4-20261213/hepta-full-composition-38b4-v1/native-keyword-current-616618-preseed-v2/current-bootstrap/hia-seed-backend"
  },
  {
    "name": "hia-seed-filter-pack",
    "bytes": 14373,
    "sha256": "bd9f7c5d09a044737c549f860a581bb44e9d5e007fd9dd1ce15524cafff918f0",
    "git_blob": "f6a53305dc9ff5e92cd183f23d06155104973ee8",
    "original_path": "/home/qq/hia-audit-38b4-20261213/hepta-full-composition-38b4-v1/native-keyword-current-616618-preseed-v2/current-bootstrap/hia-seed-filter-pack"
  },
  {
    "name": "hia-cold-qualification-driver",
    "bytes": 334723,
    "sha256": "fdc5fc15f0f46e91553973fa5c55fc72e2f35630639a7674d894b404996b3b97",
    "git_blob": "4aa142ff27ad22c205aa3be6420543fe767972cd",
    "original_path": "/home/qq/hia-audit-38b4-20261213/hepta-full-composition-38b4-v1/native-keyword-current-616618-preseed-v2/current-bootstrap/hia-cold-qualification-driver"
  },
  {
    "name": "hia-independent-subprocess",
    "bytes": 155730,
    "sha256": "85d1e1a6b05351a4bc35ec210b69fa86d32ea7f63dfb629c477d93af606ee99b",
    "git_blob": "c6628c3cb45c245c02cfe3d529142cfed7f2c71b",
    "original_path": "/home/qq/hia-audit-38b4-20261213/hepta-full-composition-38b4-v1/native-keyword-current-616618-preseed-v2/current-bootstrap/hia-independent-subprocess"
  },
  {
    "name": "hia-cold-process-owner",
    "bytes": 171178,
    "sha256": "73760d10a5084b3cf4b87385ef3f9432c9f15fa96caab699134b484ca710bcb3",
    "git_blob": "07d5c2961e0a632056555a67c871adb161a9bb9f",
    "original_path": "/home/qq/hia-audit-38b4-20261213/hepta-full-composition-38b4-v1/native-keyword-current-616618-preseed-v2/current-bootstrap/hia-cold-process-owner"
  }
]

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--source', type=Path, required=True)
parser.add_argument('--audit-root', type=Path, required=True)
parser.add_argument('--evidence', type=Path, required=True)
args = parser.parse_args()
SOURCE, AUDIT, EVIDENCE = (p.absolute() for p in (args.source, args.audit_root, args.evidence))
assert SOURCE.is_dir() and AUDIT.is_dir() and not EVIDENCE.exists()
assert not any(p.is_symlink() for root in (SOURCE, AUDIT, EVIDENCE.parent) for p in (root, *root.parents))
assert not SOURCE.is_relative_to(AUDIT) and not AUDIT.is_relative_to(SOURCE)
assert not EVIDENCE.is_relative_to(SOURCE) and not EVIDENCE.is_relative_to(AUDIT)
OUT, BUILD, EXPORT = EVIDENCE / 'observation', EVIDENCE / 'build', EVIDENCE / 'export'
INPUTS, SUPPLIER = EVIDENCE / 'inputs', EVIDENCE / 'inputs' / 'public'
PREPARATION, PRESEED = INPUTS / 'preparation', INPUTS / 'preseed-locator'
BOOTSTRAP = INPUTS / 'bootstrap'
os.umask(0o022)
EVIDENCE.mkdir(mode=0o700)
OUT.mkdir(mode=0o700)
(OUT / 'tmp').mkdir(mode=0o700)
INPUTS.mkdir(mode=0o700)
SUPPLIER.mkdir(mode=0o700)
PREPARATION.mkdir(mode=0o700)
PRESEED.mkdir(mode=0o700)
BOOTSTRAP.mkdir(mode=0o700)
(OUT / 'DRIVER.py').write_bytes(Path(__file__).read_bytes())
os.chdir(SOURCE)
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
os.environ['TMPDIR'] = str(OUT / 'tmp')
env = dict(os.environ)
env.update(GIT_OPTIONAL_LOCKS='0', GIT_NO_LAZY_FETCH='1', GIT_TERMINAL_PROMPT='0',
           GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL='/dev/null')
for name in ('GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE', 'GIT_OBJECT_DIRECTORY',
             'GIT_ALTERNATE_OBJECT_DIRECTORIES', 'PYTHONPATH', 'PYTHONHOME'):
    env.pop(name, None)

def pin(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()


def git_blob(raw):
    return hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()


def stamp(info):
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns,
            info.st_ctime_ns, info.st_mode, info.st_uid, info.st_nlink)


def ordinary(path, keep=True):
    path = Path(path)
    assert path.is_absolute() and not any(p.is_symlink() for p in (path, *path.parents)), path
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK)
    try:
        before = os.fstat(fd)
        assert stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and before.st_uid == os.geteuid(), path
        sha = hashlib.sha256()
        blob = hashlib.sha1(b'blob ' + str(before.st_size).encode() + b'\0')
        count, parts = 0, []
        while True:
            raw = os.read(fd, 1048576)
            if not raw:
                break
            count += len(raw)
            assert count <= before.st_size, path
            sha.update(raw)
            blob.update(raw)
            if keep:
                parts.append(raw)
        after = os.fstat(fd)
        assert count == before.st_size and stamp(before) == stamp(after) == stamp(path.lstat()), path
        return b''.join(parts), dict(bytes=count, sha256=sha.hexdigest(),
            git_blob=blob.hexdigest(), mode=stat.S_IMODE(after.st_mode), physical_stamp=stamp(after))
    finally:
        os.close(fd)


def git(*arguments):
    result = subprocess.run(['/usr/bin/git', '--no-replace-objects', '-C', str(SOURCE), *arguments],
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, timeout=30)
    assert result.returncode == 0, (arguments, result.stderr.decode(errors='replace'))
    return result.stdout


def state():
    return dict(head=git('rev-parse', 'HEAD').decode().strip(),
        tree=git('rev-parse', 'HEAD^{tree}').decode().strip(),
        index=pin(git('ls-files', '--stage', '-z')),
        status=git('status', '--porcelain=v1', '--untracked-files=all').decode())


def capture(label):
    rows, errors = [], []
    for entry in git('ls-tree', '-r', '-z', '--full-tree', HEAD).split(b'\0'):
        if not entry:
            continue
        meta, raw_name = entry.split(b'\t', 1)
        mode, kind, expected = meta.decode().split()
        name = raw_name.decode('utf-8')
        assert kind == 'blob' and mode in ('100644', '100755')
        relative = Path(name)
        assert not relative.is_absolute() and '..' not in relative.parts
        row = dict(path=name, mode=mode, expected_git_blob=expected)
        try:
            _, actual = ordinary(SOURCE / relative, False)
            row.update({key: actual[key] for key in ('bytes', 'sha256', 'git_blob')})
            row['actual_mode'] = actual['mode']
            row['matches_git'] = (actual['git_blob'] == expected and
                actual['mode'] == (0o755 if mode == '100755' else 0o644))
        except BaseException:
            row['error'] = traceback.format_exc()
            errors.append(dict(path=name, error=row['error']))
        rows.append(row)
    rows.sort(key=lambda row: row['path'])
    assert len(rows) == COUNT
    unknown = [p.decode() for p in git('ls-files', '--others', '-z').split(b'\0') if p]
    raw = encoded(rows)
    (OUT / (label + '.json.gz')).write_bytes(gzip.compress(raw, mtime=0))
    summary = dict(path=label + '.json.gz', files=len(rows), errors=errors, unknown=unknown,
        source_bytes=sum(row.get('bytes', 0) for row in rows), **pin(raw))
    return rows, summary


captured = {}


def retain(path, expected=None):
    raw, actual = ordinary(path)
    if expected is not None:
        assert pin(raw) == {key: expected[key] for key in ('bytes', 'sha256')}, path
    if str(path) in captured:
        assert actual == captured[str(path)], path
    captured[str(path)] = actual
    return raw



report = dict(schema='hepta.audit.prepared-native-construct-export-actions.v1', status='RUNNING',
    source=str(SOURCE), source_head=HEAD, source_tree=TREE, calls=[],
    preparation_reexecuted=False, preseed_reexecuted=False, prior_qualification_transferred=False,
    whole_cold_qualified=False, whole_native_delivery_qualified=False,
    scope='Actual unchanged public construction and native source export; full cold and post remain separate.',
    limits=dict(original_construction_packers_seconds=30, original_construction_native_seconds=180,
        original_native_cleanup_seconds=3, original_construction_observer_seconds=360,
        original_export_each_mode_seconds=60, outer_construct_call_seconds=480, outer_export_call_seconds=180))
started = time.monotonic()
before = None
state_before = None
runner_before = None

def save():
    (OUT / 'RESULT.json').write_bytes(encoded(report))


def check_bytes(raw, expected):
    assert pin(raw) == {k: expected[k] for k in ('bytes', 'sha256')}
    if 'git_blob' in expected:
        assert git_blob(raw) == expected['git_blob']

def write_input(path, raw, expected, mode=0o400):
    check_bytes(raw, expected)
    assert path.is_relative_to(INPUTS) and not path.exists()
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with path.open('xb') as stream:
        stream.write(raw)
    os.chmod(path, mode)
    retain(path, expected)

def audit_git(*arguments):
    result = subprocess.run(['/usr/bin/git', '--no-replace-objects', '-C', str(AUDIT), *arguments],
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, timeout=30)
    assert result.returncode == 0, (arguments, result.stderr.decode(errors='replace'))
    return result.stdout

def runner_snapshot():
    head = audit_git('rev-parse', 'HEAD').decode().strip()
    assert head == os.environ['GITHUB_SHA']
    commit = audit_git('cat-file', 'commit', head)
    assert hashlib.sha1(b'commit ' + str(len(commit)).encode() + b'\0' + commit).hexdigest() == head
    rows = []
    for item in audit_git('ls-tree', '-r', '-z', '--full-tree', 'HEAD').split(b'\0'):
        if not item:
            continue
        meta, name = item.split(b'\t', 1)
        mode, kind, blob = meta.decode().split()
        name = name.decode()
        assert kind == 'blob' and mode == '100644' and name in RUNNER_FILES
        raw, actual = ordinary(AUDIT / name)
        assert actual['mode'] == 0o644 and actual['git_blob'] == blob
        rows.append(dict(path=name, **actual))
    assert sorted(row['path'] for row in rows) == list(RUNNER_FILES)
    assert audit_git('status', '--porcelain=v1', '--untracked-files=all') == b''
    return dict(head=head, tree=audit_git('rev-parse', 'HEAD^{tree}').decode().strip(),
        index=pin(audit_git('ls-files', '--stage', '-z')), commit=pin(commit), files=rows)

def setup_runner():
    assert sys.platform == 'linux' and sys.version_info[:2] == (3, 12)
    assert platform.machine() == 'x86_64'
    assert os.environ.get('GITHUB_ACTIONS') == 'true'
    assert os.environ.get('GITHUB_EVENT_NAME') == 'push'
    assert os.environ.get('GITHUB_REF') == 'refs/heads/' + RUNNER_BRANCH
    assert os.environ.get('GITHUB_RUN_ATTEMPT') == '1'
    assert Path(__file__).absolute() == AUDIT / 'observe_native_construct_export.py'
    available = sorted(os.sched_getaffinity(0))
    assert available
    os.sched_setaffinity(0, {available[0]})
    assert os.sched_getaffinity(0) == {available[0]}
    original_nice = os.getpriority(os.PRIO_PROCESS, 0)
    if original_nice < 10:
        os.nice(10 - original_nice)
    report['affinity'] = sorted(os.sched_getaffinity(0))
    report['environment'] = dict(provider='GitHub Actions', python=sys.version,
        executable=sys.executable, platform=platform.platform(),
        run_id=os.environ.get('GITHUB_RUN_ID'), run_attempt=os.environ.get('GITHUB_RUN_ATTEMPT'),
        runner_os=os.environ.get('RUNNER_OS'), runner_arch=os.environ.get('RUNNER_ARCH'),
        image_os=os.environ.get('ImageOS'), image_version=os.environ.get('ImageVersion'),
        cpu_affinity_before=available, cpu_affinity_actual=report['affinity'],
        nice_before=original_nice, nice_actual=os.getpriority(os.PRIO_PROCESS, 0),
        cpu_quota_changed=False, new_memory_limit=None)
    for name, version in (('jsonschema', '4.26.0'), ('setuptools', '78.1.1'), ('z3-solver', '4.15.4.0')):
        assert importlib.metadata.version(name) == version
    report['environment']['dependencies'] = sorted(
        ({'name': x.metadata['Name'], 'version': x.version} for x in importlib.metadata.distributions()),
        key=lambda x: (x['name'].lower(), x['version']))
    assert Path('/usr/bin/strace').is_file() and os.access('/usr/bin/strace', os.X_OK)
    report['strace'] = pin(Path('/usr/bin/strace').read_bytes())

def download_inputs():
    report['public_input_downloads'] = []
    for name, expected in PUBLIC_INPUTS.items():
        target = SUPPLIER / name
        url = 'https://raw.githubusercontent.com/TrillionniumFoundation/Hepta/' + expected['commit'] + '/' + expected['path']
        row = dict(name=name, commit=expected['commit'], repository_path=expected['path'], complete=False)
        report['public_input_downloads'].append(row)
        save()
        with urllib.request.urlopen(url, timeout=30) as response:
            raw = response.read(expected['bytes'] + 1)
        write_input(target, raw, expected)
        row.update(complete=True, **pin(raw), git_blob=git_blob(raw))
        save()

def read_original_archives():
    raw = retain(SUPPLIER / 'normal/actions-original.zip', PUBLIC_INPUTS['normal/actions-original.zip'])
    inventory = json.loads(retain(SUPPLIER / 'normal/ARTIFACT_MANIFEST.json'))
    check_bytes(raw, inventory['artifact'])
    expected = {x['path']: x for x in inventory['members']}
    assert len(expected) == len(inventory['members']) == 127
    members = {}
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        infos = archive.infolist()
        assert len(infos) == 127 and len({x.filename for x in infos}) == 127
        assert set(x.filename for x in infos) == set(expected)
        assert sum(x.file_size for x in infos) == 15013745
        for info in infos:
            name = info.filename
            path = PurePosixPath(name)
            assert not path.is_absolute() and '..' not in path.parts and '\\' not in name
            assert not info.is_dir() and not stat.S_ISLNK(info.external_attr >> 16)
            body = archive.read(info)
            check_bytes(body, expected[name])
            assert info.CRC == expected[name]['crc32'] and len(body) == info.file_size
            members[name] = body
        assert archive.testzip() is None
    check_bytes(members['RESULT.json'], dict(bytes=76034, sha256='11e5b70cc23b4fbdc3fb46523168acdd6a4c0afe7679e556c4c793438f05f91c'))
    check_bytes(members['preparation/report.json'], PREPARATION_PIN)
    original = json.loads(members['RESULT.json'])
    assert original['status'] == 'PASS' and original['source_head'] == PREPARED_FROM
    assert original['prepared_tree'] == TREE and original['before_source_tree'] == '76f94c3ed8b6b706c780cd29398f90732cc1992d'
    assert original['native_source_count'] == 1913 and original['normal_preparation_calls'] == 11
    assert original['qualification_factory_profile'] == 'current-word-factory-v1'
    assert original['head_index_unchanged'] and original['authority_unchanged'] and original['runner_unchanged']
    assert original['preseed_unchanged'] and not original['postflight_errors']
    assert original['all_changes_within_original_native_prepare_outputs']
    assert original['limits'] == dict(original_module_seconds=120, original_contract_producer_seconds=30,
        outer_preparation_seconds=600, term_wait_seconds=3, kill_wait_seconds=3)
    for key in ('whole_cold_qualified', 'whole_native_delivery_qualified', 'prior_qualification_transferred',
                'source_control_tests_reexecuted', 'preseed_reexecuted'):
        assert original[key] is False
    assert len(original['calls']) == 1
    call = original['calls'][0]
    assert call['returncode'] == 0 and not call['timed_out']
    assert call['leader_reaped'] and call['process_group_absent'] and call['echild']
    for name in ('stdout', 'stderr'):
        check_bytes(members[name], call[name])
    after_raw = gzip.decompress(members['SOURCE_AFTER.json.gz'])
    check_bytes(after_raw, original['source_after'])
    after = json.loads(after_raw)
    current = [{key: row[key] for key in ('path', 'mode', 'bytes', 'sha256', 'git_blob')} for row in before]
    assert current == after and len(after) == COUNT
    assert sum(row['bytes'] for row in after) == SOURCE_BYTES
    assert set(x['path'] for x in original['changed_sources']) == {
        "docs/HIA_COLD_PLAN_CATALOG.json",
        "docs/HIA_NATIVE_SELFHOST_METADATA.json",
        "docs/HIA_SELFHOST_CORE_SUPPORT.json",
        "examples/hia_bootstrap/cold_build_plans/00-semantic-roots.hiacases",
        "examples/hia_bootstrap/cold_build_plans/build-plan.json",
        "examples/hia_bootstrap/cold_build_recipe.hiadat",
        "examples/hia_bootstrap/cold_bundle_recipe.hiadat",
        "examples/hia_bootstrap/cold_plans/modified-exports.hiacases",
        "examples/hia_bootstrap/cold_plans/modified-exports.json",
        "examples/hia_bootstrap/cold_plans/original-exports.hiacases",
        "examples/hia_bootstrap/cold_plans/original-exports.json",
        "examples/hia_bootstrap/cold_plans/reference-exports.hiacases",
        "examples/hia_bootstrap/cold_plans/reference-exports.json",
        "examples/hia_bootstrap/cold_report_admit.hepta",
        "examples/hia_bootstrap/source_release_cold_admit.hepta",
    }
    for row in original['changed_sources']:
        raw = members['generated/' + row['path']]
        check_bytes(raw, row['after'])
        assert retain(SOURCE / row['path'], row['after']) == raw
    for name in ('report.json', 'source-manifest.json', 'source-manifest.hiasxm', 'after-source-pins.json'):
        member = 'preparation/' + name
        write_input(PREPARATION / name, members[member], expected[member])
    report['original_normal_preparation'] = dict(run_id=49470703658, job_id=152290028619,
        outer=pin(members['RESULT.json']), inner=pin(members['preparation/report.json']),
        actual_source_tree=TREE, full_current_source_map_matches=True, original_outer_status='PASS',
        source_paths_are_original_provenance=True, rerun=False)
    roots_raw = retain(SUPPLIER / 'roots/current-bootstrap-originals.zip')
    custody = json.loads(retain(SUPPLIER / 'roots/CUSTODY.json'))
    assert custody['status'] == 'PASS' and custody['total_original_bytes'] == 3498910
    assert custody['all_original_bytes_and_physical_stamps_unchanged'] and custody['all_zip_members_complete']
    assert not custody['native_executed'] and not custody['source_or_product_modified'] and not custody['whole_cold_qualified']
    check_bytes(roots_raw, custody['archive'])
    records = {r['path']: r for r in custody['members']}
    assert len(records) == len(custody['members']) == 7
    with zipfile.ZipFile(io.BytesIO(roots_raw)) as archive:
        infos = archive.infolist()
        assert len(infos) == 7 and [x.filename for x in infos] == [r['name'] for r in ROOTS]
        assert sum(x.file_size for x in infos) == 3498910
        for expected_root, info in zip(ROOTS, infos):
            assert not info.is_dir() and not stat.S_ISLNK(info.external_attr >> 16)
            row = records[info.filename]
            assert row['original_path'] == expected_root['original_path']
            assert {k: row[k] for k in ('bytes', 'sha256', 'git_blob')} == {k: expected_root[k] for k in ('bytes', 'sha256', 'git_blob')}
            write_input(BOOTSTRAP / info.filename, archive.read(info), expected_root, mode=0o500)
        assert archive.testzip() is None
    report['bootstrap_original_custody'] = dict(archive=pin(roots_raw), roots=7, bytes=3498910,
        current_original_bytes_reused=True, roots_rebuilt=False, new_physical_locations=True)

def project_construction_preseed(raw):
    original = json.loads(raw)
    assert encoded(original) == raw
    selected = json.loads(raw)
    changes = []
    used_products = tuple(name for name in sorted(selected['products']) if name != 'hia-source-contract')
    assert used_products == ('tmp-build-entry-packer', 'tmp-build-entry-policy', 'tmp-cold-sha256-flat',
        'tmp-source-bootstrap-entry-packer', 'tmp-source-bootstrap-entry-policy')
    for name in used_products:
        before_path = selected['products'][name]['path']
        after_path = str(SUPPLIER / 'products' / name)
        selected['products'][name]['path'] = after_path
        changes.append(dict(field=['products', name, 'path'], before=before_path, after=after_path))
    assert len(selected['initial_roots']) == len(ROOTS) == 7
    for index, (row, root) in enumerate(zip(selected['initial_roots'], ROOTS)):
        assert row['name'] == root['name'] and row['path'] == root['original_path']
        assert {k: row[k] for k in ('bytes', 'sha256')} == {k: root[k] for k in ('bytes', 'sha256')}
        before_path = row['path']
        row['path'] = str(BOOTSTRAP / row['name'])
        changes.append(dict(field=['initial_roots', index, 'path'], before=before_path, after=row['path']))
    restored = json.loads(encoded(selected))
    for row in changes:
        target = restored
        for key in row['field'][:-1]:
            target = target[key]
        assert target[row['field'][-1]] == row['after']
        target[row['field'][-1]] = row['before']
    assert len(changes) == 12 and restored == original and encoded(restored) == raw
    assert selected['products']['hia-source-contract'] == original['products']['hia-source-contract']
    projected = encoded(selected)
    path = PRESEED / 'report.json'
    write_input(path, projected, pin(projected))
    report['preseed_locator_projection'] = dict(
        classification='INPUT_LOCATIONS_ONLY_NOT_A_NEW_PRESEED_RESULT',
        original=pin(raw), derived=pin(projected), changes=changes,
        full_raw_inverse_exact=True, all_non_path_values_unchanged=True,
        hia_source_contract_not_consumed_by_construction=True,
        original_hia_source_contract_locator_preserved=True)
    return selected


try:
    setup_runner()
    runner_before = runner_snapshot()
    report['runner_before'] = runner_before
    own_raw = retain(AUDIT / 'observe_native_construct_export.py')
    start = own_raw.index(b'    sys.path.insert(0, str(SOURCE))\n')
    end = own_raw.index(b'\nexcept BaseException:\n    report', start)
    assert pin(own_raw[start:end]) == ORIGINAL_EXECUTION_PIN
    report['original_execution_block'] = ORIGINAL_EXECUTION_PIN
    report['driver'] = pin(Path(__file__).read_bytes())
    state_before = state()
    report['state_before'] = state_before
    assert state_before['head'] == HEAD and state_before['tree'] == TREE and state_before['status'] == ''
    before, report['source_before'] = capture('SOURCE_BEFORE')
    assert not report['source_before']['errors'] and not report['source_before']['unknown']
    assert report['source_before']['source_bytes'] == SOURCE_BYTES and all(r['matches_git'] for r in before)
    report['fresh_checkout_all_blobs_modes_and_bytes_match'] = True
    authority_raw = retain(SOURCE / 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json')
    assert len(authority_raw) == 114992 and hashlib.sha256(authority_raw).hexdigest() == AUTHORITY_SHA256
    authority = json.loads(authority_raw)
    assert set(authority) == {'paths', 'schema'}
    assert len(authority['paths']) == 1913 and authority['paths'] == sorted(set(authority['paths']))
    download_inputs()
    read_original_archives()
    preparation_raw = retain(PREPARATION / 'report.json', PREPARATION_PIN)
    prep = json.loads(preparation_raw)
    assert prep['passed'] and prep['base_commit'] == PREPARED_FROM
    assert prep['ndu_construction_profile'] == 'current-composition-ndu-v1'
    assert prep['source_phase_recipe_profile'] == 'current-source-length-frame-v1'
    assert prep['qualification_factory_profile'] == 'current-word-factory-v1'
    assert prep['source_count'] == 1913 and prep['phase_count'] == 60
    assert tuple(row['label'] for row in prep['calls']) == EXPECTED_CALL_LABELS
    assert all(row['returncode'] == 0 and row['process_ownership']['preparation_completed']
        and not row['process_ownership']['timed_out']
        and row['process_ownership']['cleanup']['complete']
        and row['process_ownership']['cleanup']['observed_echild']
        and row['process_ownership']['qualification_seconds'] == (30 if row['label'] == 'native-contract-producer' else 120)
        for row in prep['calls'])
    assert prep['plan_regeneration_twice_exact'] and not prep['whole_cold_qualified']
    assert not prep['whole_native_delivery_qualified'] and not prep['target_or_successor_compiler_used']
    retain(SOURCE / 'docs/HIA_SELFHOST_CORE_SUPPORT.json', prep['native_contract'])
    sources_raw = retain(PREPARATION / 'source-manifest.json')
    sources = json.loads(sources_raw)
    assert len(sources) == 1913 and set(sources) == set(authority['paths'])
    retain(PREPARATION / 'source-manifest.hiasxm', prep['source_manifest'])
    source_pins = json.loads(retain(PREPARATION / 'after-source-pins.json'))
    development_plans = {'examples/hia_bootstrap/cold_build_plans/build-plan.json',
        'examples/hia_bootstrap/cold_source_bootstrap_plans/build-plan.json'}
    assert not set(authority['paths']).intersection(development_plans)
    assert len(source_pins) == 1915 and set(source_pins) == set(authority['paths']) | development_plans
    for name, expected in source_pins.items():
        retain(SOURCE / name, expected)
    original_seed_raw = retain(SUPPLIER / 'preseed-original-report.json', PRESEED_PIN)
    original_seed = json.loads(original_seed_raw)
    observation_raw = retain(SUPPLIER / 'preseed-original-observation.json')
    observation = json.loads(observation_raw)
    assert observation['status'] == 'PASS' and observation['actual_source_tree'] == '547eaafc43bc24a1d99281d97731f046a213bfee'
    assert observation['source_head'] == '61661862e03f15134015ff290151863175bccc62'
    assert observation['source_bytes_unchanged'] and observation['source_state_unchanged'] and observation['invocations'] == 61
    assert not observation['whole_cold_qualified'] and not observation['whole_native_delivery_qualified']
    assert pin(original_seed_raw) == {k: observation['preseed_report'][k] for k in ('bytes', 'sha256')}
    assert original_seed['passed'] and not original_seed['target_or_successor_compiler_used']
    assert not original_seed['historical_qualification_reused']
    assert not original_seed['whole_cold_qualified'] and not original_seed['whole_native_delivery_qualified']
    assert len(original_seed['products']) == 6 and len(original_seed['initial_roots']) == 7 and len(original_seed['sources']) == 16
    assert len(original_seed['invocations']) == 61 and all(row['returncode'] == 0 for row in original_seed['invocations'])
    for name, expected in original_seed['products'].items():
        retain(SUPPLIER / 'products' / name, expected)
    for name, expected in original_seed['sources'].items():
        retain(SOURCE / name, expected)
    assert pin(retain(SOURCE / 'tools/hia_native_cold_preseed.py')) == {
        k: original_seed['driver'][k] for k in ('bytes', 'sha256')}
    root_authors = original_seed['current_root_derivations']['hia-cold-process-owner']['authoring_inputs']
    for name, expected in root_authors.items():
        retain(SOURCE / name, expected)
    qualification_author = original_seed['current_root_derivations']['hia-cold-qualification-driver']['independent_reference_author']
    relative_author = Path(qualification_author['path']).relative_to(Path(original_seed['source']))
    retain(SOURCE / relative_author, qualification_author)
    seed = project_construction_preseed(original_seed_raw)
    for name in ('tmp-build-entry-packer', 'tmp-build-entry-policy', 'tmp-cold-sha256-flat',
                 'tmp-source-bootstrap-entry-packer', 'tmp-source-bootstrap-entry-policy'):
        retain(Path(seed['products'][name]['path']), seed['products'][name])
    for row in seed['initial_roots']:
        retain(Path(row['path']), row)
    for name, expected in DRIVERS.items():
        assert git_blob(retain(SOURCE / name)) == expected
    report['original_preparation'] = dict(path=str(PREPARATION / 'report.json'), **PREPARATION_PIN,
        original_outer_status='PASS', inner_passed=True, inner_calls=11, rerun=False)
    report['original_preseed'] = dict(path=str(SUPPLIER / 'preseed-original-report.json'), **PRESEED_PIN, rerun=False)
    report['construction_preseed'] = dict(path=str(PRESEED / 'report.json'), **pin(retain(PRESEED / 'report.json')),
        explicit_locator_changes=12, prior_qualification_transferred=False)
    sys.path.insert(0, str(SOURCE))
    from tools.hia_native_cold_chain import capture_chain_command
    commands = [
        ('construct', 480, [sys.executable, '-B', '-m', 'tools.hia_native_cold_construct',
            '--source', str(SOURCE), '--head', HEAD, '--preparation', str(PREPARATION),
            '--preseed', str(PRESEED), '--output', str(BUILD)]),
        ('export', 180, [sys.executable, '-B', '-m', 'tools.hia_native_cold_export',
            '--source', str(SOURCE), '--build', str(BUILD), '--preparation', str(PREPARATION),
            '--output', str(EXPORT)]),
    ]
    for label, limit, argv in commands:
        row = dict(label=label, argv=argv)
        report['calls'].append(row)
        save()
        process = capture_chain_command(argv, OUT, BUILD if label == 'construct' else EXPORT,
            label, row, save, timeout=limit)
        assert process.returncode == 0 and row['terminal'] and not row.get('observer_timeout', False)
        inner_path = (BUILD if label == 'construct' else EXPORT) / 'qualification.json'
        inner_raw = retain(inner_path)
        inner = json.loads(inner_raw)
        row['original_qualification'] = dict(path=str(inner_path), **pin(inner_raw))
        assert inner['passed'] and inner['source_head'] == HEAD and inner['source'] == str(SOURCE)
        assert not inner['whole_cold_qualified'] and not inner['whole_native_delivery_qualified']
        if label == 'construct':
            assert inner['source_count'] == 1913 and len(inner['stages']) == 7
            assert inner['native_qualification_limit_seconds'] == 180
            assert inner['native_cleanup_limit_seconds'] == 3 and inner['outer_observer_limit_seconds'] == 360
            assert inner['terminal'] and inner['current_source_hashes_preserved']
        else:
            assert inner['current_source_count'] == 1913 and len(inner['cases']) == 2
            assert [r['mode'] for r in inner['cases']] == [0, 1]
            assert all(r['passed'] and r['returncode'] == 0 for r in inner['cases'])
            assert inner['all_exported_files_exact'] and inner['no_legacy_language_files']
            assert inner['no_compiled_images'] and inner['construction_input_sources_unchanged']
        save()
        print('ORIGINAL_PUBLIC_ENTRY_COMPLETE', label, row['returncode'], flush=True)
    report['status'] = 'PASS'
except BaseException:
    report['status'] = 'FAIL'
    report['error'] = traceback.format_exc()
    traceback.print_exc()
finally:
    errors = []
    report['source_modified'] = None
    if before is not None:
        try:
            after, report['source_after'] = capture('SOURCE_AFTER')
            changed = [a['path'] for b, a in zip(before, after)
                if 'error' not in a and (b != a or not a.get('matches_git', False))]
            report['changed_sources'] = changed
            complete = not report['source_after']['errors']
            unknown = report['source_after']['unknown']
            if changed or unknown:
                report['source_modified'] = True
            report['state_after'] = state()
            report['source_state_unchanged'] = report['state_after'] == state_before
            report['source_modified'] = (True if changed or unknown or not report['source_state_unchanged']
                else False if complete else None)
            report['source_unchanged'] = complete and before == after and not unknown and report['source_state_unchanged']
            assert report['source_unchanged']
        except BaseException:
            errors.append(dict(phase='complete-source-after', error=traceback.format_exc()))
    captured_after = {}
    for path, expected in captured.items():
        try:
            _, actual = ordinary(Path(path), False)
            captured_after[path] = actual
            assert actual == expected, path
        except BaseException:
            errors.append(dict(phase='captured-input-after', path=path, error=traceback.format_exc()))
    report['captured_inputs_before'] = captured
    report['captured_inputs_after'] = captured_after
    report['all_captured_inputs_attempted'] = True
    if runner_before is not None:
        try:
            report['runner_after'] = runner_snapshot()
            report['runner_unchanged'] = report['runner_after'] == runner_before
            assert report['runner_unchanged']
        except BaseException:
            errors.append(dict(phase='runner-after', error=traceback.format_exc()))
    report['postflight_errors'] = errors
    if errors:
        report['status'] = 'FAIL'
    report['wall_seconds'] = time.monotonic() - started
    save()
    print(json.dumps({key: report.get(key) for key in ('status', 'source_head', 'source_tree',
        'source_unchanged', 'source_modified', 'wall_seconds', 'whole_cold_qualified')}, sort_keys=True), flush=True)
raise SystemExit(0 if report['status'] == 'PASS' else 1)
