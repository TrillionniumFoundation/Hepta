"""Qualify the first full cold stage from actual same-source construction.

This external observer restores the complete original artifact with new physical
custody, then calls the unmodified product main with its existing --stop-after-cold.
All 60 phases and original deadlines remain; no later release or installation runs.
No preparation, preseed, construction, or export entry is re-executed.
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
import shutil
import stat
import subprocess
import sys
import time
import traceback
import urllib.error
import urllib.parse
import urllib.request
import zipfile

HEAD = '0e39dbabec4b511d4a8a13148b266f203929b949'
TREE = '7cd49d61b219eb1deb62cf366d4f8b1026594dfb'
COUNT = 11495
SOURCE_BYTES = 728308734
AUTHORITY_SHA256 = '4d7df54ab5947f0a41b29fc1d3198080ee245e3020aad0b48688f5e36be847d3'
RUNNER_BRANCH = 'audit/hia-current-emit64-full-cold-only-38b4-v1'
RUNNER_FILES = ('.github/workflows/hia-current-emit64-full-cold.yml',
 'INPUT_ARTIFACT.json',
 'observe_native_cold_post.py')
ORIGINAL_RUN = 49933541345
ORIGINAL_JOB = 153903067012
ORIGINAL_RUNNER = 'ece19e9b8f262cdaa073c4467d34fa764361b44e'
ARTIFACT_ID = 17063185181
ARTIFACT_PIN = {'bytes': 102202599,
 'git_blob': '218e266064b2b1056352d2c76a0b0160583e7b03',
 'sha256': '9f6c344535b16640c978d0251fd48258deaaa31e925c2e2f453689ec9a816ddf'}
ARCHIVE_MEMBERS = 2051
ARCHIVE_BYTES = 457661426
# The exact original member manifest is a fixed file in this runner.
MANIFEST_PIN = {'bytes': 767365,
 'git_blob': '1ac356ef371e4fe3f5caab76bee7e95f6911e580',
 'sha256': '71fd2c92ba975ed039f5f428dd9ef4f8fd1356ebc1b51bb6f1415934a53d4683'}
ORIGINAL_PINS = {'build/qualification.json': {'bytes': 19579,
                              'sha256': 'ec539f50736a0ccb231707596f0f9d4b685121b58cfeef64c683ddd4636f3a03'},
 'export/qualification.json': {'bytes': 2775,
                               'sha256': '27d58b0b3aa8af74b1a5fe21340d11a82e6040516908a4c215e3c9622e2c1abf'},
 'inputs/preparation/report.json': {'bytes': 40349,
                                    'sha256': '4d5874f19823e5e03fd48f1d733c3207a12ec76a98884302d95274ad0f7ddeb5'},
 'observation/RESULT.json': {'bytes': 1878398,
                             'sha256': '64cf98641f0701ee0ac23dd456ff0569539b2b2cde61641c21c663d5f3a52bd4'}}
CHAIN_PIN = dict(bytes=40341, sha256='fb49df0f0c99de6b39368c4465fd937c7997cd16e18e93dec27d40459e7f11cb',
                 git_blob='2a173b1f21d6c168be659f4da62b59d543ada94e')
CHAIN_MAIN_PIN = dict(bytes=22518, sha256='40c41a342592b8ddfb2092de8635a8b5faf43b500689645e38f6084057afe146')
ORIGINAL_SUPPLIER = Path('/home/runner/work/_temp/hia-current-emit64-construct-export-49933541345-1/evidence')
ORIGINAL_PRODUCT = Path('/home/runner/work/Hepta/Hepta/product')
EXPECTED_PHASES = 60
EXPECTED_NODES = 479890
NATIVE_SOURCE_BYTES = 352558163
AGGREGATE_OBSERVER_SECONDS = 660
STAGES = (('full-cold', 360),)

# No restoration, evidence creation or product execution is possible while unbound.
assert all(value is not None for value in (
    HEAD, TREE, COUNT, SOURCE_BYTES, ORIGINAL_RUN, ORIGINAL_JOB, ORIGINAL_RUNNER,
    ARTIFACT_ID, ARTIFACT_PIN, ARCHIVE_MEMBERS, ARCHIVE_BYTES, MANIFEST_PIN, ORIGINAL_PINS, ORIGINAL_SUPPLIER, EXPECTED_NODES,
    NATIVE_SOURCE_BYTES,
)), 'actual same-source construction/export inputs are UNBOUND'

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--source', type=Path, required=True)
parser.add_argument('--audit-root', type=Path, required=True)
parser.add_argument('--evidence', type=Path, required=True)
args = parser.parse_args()
SOURCE, AUDIT, EVIDENCE = (p.absolute() for p in (args.source, args.audit_root, args.evidence))
assert SOURCE == ORIGINAL_PRODUCT and SOURCE.is_dir() and AUDIT.is_dir() and not EVIDENCE.exists()
assert not any(p.is_symlink() for root in (SOURCE, AUDIT, EVIDENCE.parent) for p in (root, *root.parents))
assert not SOURCE.is_relative_to(AUDIT) and not AUDIT.is_relative_to(SOURCE)
assert not EVIDENCE.is_relative_to(SOURCE) and not EVIDENCE.is_relative_to(AUDIT)
assert EVIDENCE.parent.is_dir()
OUT, INPUTS, CHAIN = EVIDENCE / 'observation', EVIDENCE / 'inputs', EVIDENCE / 'chain'
RESTORED = ORIGINAL_SUPPLIER
PREPARATION, BUILD, EXPORT = RESTORED / 'inputs/preparation', RESTORED / 'build', RESTORED / 'export'
os.umask(0o022)
EVIDENCE.mkdir(mode=0o700)
OUT.mkdir(mode=0o700)
INPUTS.mkdir(mode=0o700)
(OUT / 'tmp').mkdir(mode=0o700)
(OUT / 'DRIVER.py').write_bytes(Path(__file__).read_bytes())
os.chdir(SOURCE)
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
os.environ['TMPDIR'] = str(OUT / 'tmp')
env = dict(os.environ)
env.update(GIT_OPTIONAL_LOCKS='0', GIT_NO_LAZY_FETCH='1', GIT_TERMINAL_PROMPT='0',
           GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL='/dev/null')
for name in ('GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE', 'GIT_OBJECT_DIRECTORY',
             'GIT_ALTERNATE_OBJECT_DIRECTORIES', 'PYTHONPATH', 'PYTHONHOME',
             'GITHUB_TOKEN', 'GH_TOKEN'):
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
    rows, errors, physical = [], [], {}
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
            physical[name] = list(actual['physical_stamp'])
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
    physical_raw = encoded(physical)
    physical_name = label + '_PHYSICAL.json.gz'
    compressed = gzip.compress(physical_raw, mtime=0)
    (OUT / physical_name).write_bytes(compressed)
    summary['physical_source'] = dict(path=physical_name, files=len(physical),
        fields=['dev', 'ino', 'bytes', 'mtime_ns', 'ctime_ns', 'mode', 'uid', 'nlink'],
        compressed=pin(compressed), **pin(physical_raw))
    if label == 'SOURCE_BEFORE':
        report['source_physical_before'] = summary['physical_source']
    elif label == 'SOURCE_AFTER':
        initial = report['source_physical_before']
        report['source_physical_unchanged'] = (not errors and len(physical) == COUNT and
            all(summary['physical_source'][key] == initial[key]
                for key in ('files', 'fields', 'bytes', 'sha256')))
        if not report['source_physical_unchanged']:
            report['source_modified'] = True
        assert report['source_physical_unchanged'], 'complete source physical identities changed'
    else:
        raise AssertionError('Unexpected complete source capture label: ' + label)
    return rows, summary


captured = {}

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


captured = {}
restored_inventory = []
restored_directories = None
restore_complete = False
report = dict(schema='hepta.audit.exact-native-cold-first-stage-actions.v1', status='RUNNING',
    source=str(SOURCE), source_head=HEAD, source_tree=TREE, calls=[],
    preparation_reexecuted=False, preseed_reexecuted=False, construction_reexecuted=False,
    export_reexecuted=False, prior_qualification_transferred=False,
    whole_cold_qualified=False, whole_native_delivery_qualified=False,
    ordinary_native_release_install_verify_rebuild_passed=False,
    scope='Original same-source full 60-phase cold compiler only. Post-bootstrap, release, installation, rebuild, whole Worker and retirement are not executed.',
    limits=dict(original_native_qualification_seconds=180, original_native_cleanup_seconds=3,
        original_stage_observers=[dict(label=n, seconds=t) for n, t in STAGES],
        original_release_timeout_seconds=1800, aggregate_external_observer_seconds=AGGREGATE_OBSERVER_SECONDS,
        aggregate_basis='Unchanged full-cold stage observer 360 seconds plus the retained 300 seconds for ordinary Python readbacks; original native 180+3 unchanged.'))
started = time.monotonic()
before = state_before = runner_before = None

def save():
    (OUT / 'RESULT.json').write_bytes(encoded(report))


def check_bytes(raw, expected):
    assert pin(raw) == {k: expected[k] for k in ('bytes', 'sha256')}
    if 'git_blob' in expected:
        assert git_blob(raw) == expected['git_blob']


def read_json(raw):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            assert key not in result, key
            result[key] = value
        return result
    def invalid_constant(value):
        raise ValueError('Non-JSON numeric token: ' + value)
    return json.loads(raw, object_pairs_hook=unique, parse_constant=invalid_constant)


def retain(path, expected=None, keep=True):
    raw, actual = ordinary(path, keep)
    if expected is not None:
        assert {k: actual[k] for k in ('bytes', 'sha256')} == {k: expected[k] for k in ('bytes', 'sha256')}, path
        if 'git_blob' in expected:
            assert actual['git_blob'] == expected['git_blob'], path
    key = str(path)
    if key in captured:
        assert captured[key] == actual, path
    captured[key] = actual
    return raw


def write_metadata(name, raw):
    path = INPUTS / name
    assert path.parent == INPUTS and not path.exists()
    with path.open('xb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    path.chmod(0o400)
    retain(path)
    return path


def setup_runner():
    assert sys.platform == 'linux' and sys.version_info[:2] == (3, 12)
    assert platform.machine() == 'x86_64'
    assert os.environ.get('GITHUB_ACTIONS') == 'true'
    assert os.environ.get('GITHUB_EVENT_NAME') == 'push'
    assert os.environ.get('GITHUB_REF') == 'refs/heads/' + RUNNER_BRANCH
    assert os.environ.get('GITHUB_REPOSITORY') == 'TrillionniumFoundation/Hepta'
    assert os.environ.get('GITHUB_RUN_ATTEMPT') == '1'
    assert Path(__file__).absolute() == AUDIT / 'observe_native_cold_post.py'
    assert Path(os.environ['RUNNER_TEMP']) == ORIGINAL_SUPPLIER.parent.parent
    available = sorted(os.sched_getaffinity(0))
    assert len(available) >= 2
    selected = set(available[:2])
    os.sched_setaffinity(0, selected)
    assert os.sched_getaffinity(0) == selected
    original_nice = os.getpriority(os.PRIO_PROCESS, 0)
    if original_nice < 10:
        os.nice(10 - original_nice)
    report['environment'] = dict(provider='GitHub Actions', python=sys.version,
        executable=sys.executable, platform=platform.platform(),
        run_id=os.environ.get('GITHUB_RUN_ID'), run_attempt=os.environ.get('GITHUB_RUN_ATTEMPT'),
        runner_os=os.environ.get('RUNNER_OS'), runner_arch=os.environ.get('RUNNER_ARCH'),
        image_os=os.environ.get('ImageOS'), image_version=os.environ.get('ImageVersion'),
        cpu_affinity_before=available, cpu_affinity_actual=sorted(selected),
        nice_before=original_nice, nice_actual=os.getpriority(os.PRIO_PROCESS, 0),
        cpu_quota_changed=False, new_memory_limit=None)
    for name, version in (('jsonschema', '4.26.0'), ('setuptools', '78.1.1'), ('z3-solver', '4.15.4.0')):
        assert importlib.metadata.version(name) == version
    report['environment']['dependencies'] = sorted(
        ({'name': x.metadata['Name'], 'version': x.version} for x in importlib.metadata.distributions()),
        key=lambda x: (x['name'].lower(), x['version']))
    assert Path('/usr/bin/strace').is_file() and os.access('/usr/bin/strace', os.X_OK)
    report['strace'] = pin(Path('/usr/bin/strace').read_bytes())
    free = shutil.disk_usage(EVIDENCE).free
    report['free_before'] = free
    assert free >= 4 * 1024**3 + 256 * 1024**2, ('insufficient-full-chain-storage', free)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def fetch_original_artifact():
    token = os.environ.pop('GITHUB_TOKEN')
    api = 'https://api.github.com/repos/TrillionniumFoundation/Hepta/'
    opener = urllib.request.build_opener(NoRedirect())
    headers = {'Authorization': 'Bearer ' + token, 'Accept': 'application/vnd.github+json',
               'X-GitHub-Api-Version': '2022-11-28'}
    responses = {}
    for key, suffix in (
        ('ORIGINAL_ACTIONS_RUN.json', 'actions/runs/' + str(ORIGINAL_RUN)),
        ('ORIGINAL_ACTIONS_ARTIFACT.json', 'actions/artifacts/' + str(ARTIFACT_ID)),
    ):
        try:
            with opener.open(urllib.request.Request(api + suffix, headers=headers), timeout=30) as response:
                raw = response.read(1048577)
            assert len(raw) <= 1048576
        except BaseException as error:
            raise RuntimeError('Fixed original Actions metadata fetch failed: ' + type(error).__name__) from None
        write_metadata(key, raw)
        responses[key] = read_json(raw)
    run = responses['ORIGINAL_ACTIONS_RUN.json']
    artifact = responses['ORIGINAL_ACTIONS_ARTIFACT.json']
    assert run['id'] == ORIGINAL_RUN and run['head_sha'] == ORIGINAL_RUNNER
    assert run['status'] == 'completed' and run['conclusion'] == 'success' and run['run_attempt'] == 1
    assert artifact['id'] == ARTIFACT_ID and artifact['size_in_bytes'] == ARTIFACT_PIN['bytes']
    assert artifact['expired'] is False and artifact['workflow_run']['id'] == ORIGINAL_RUN
    assert artifact['digest'] == 'sha256:' + ARTIFACT_PIN['sha256']
    request = urllib.request.Request(api + 'actions/artifacts/' + str(ARTIFACT_ID) + '/zip', headers=headers)
    try:
        opener.open(request, timeout=30)
    except urllib.error.HTTPError as error:
        assert error.code in (301, 302, 303, 307, 308)
        location = error.headers['Location']
    else:
        raise AssertionError('Original artifact API did not supply a download redirect')
    del request, headers, token
    url = urllib.parse.urlsplit(location)
    assert url.scheme == 'https' and url.username is None and url.password is None and url.hostname
    assert url.hostname.endswith(('.blob.core.windows.net', '.githubusercontent.com', '.amazonaws.com'))
    try:
        with urllib.request.urlopen(location, timeout=45) as response:
            raw = response.read(ARTIFACT_PIN['bytes'] + 1)
    except BaseException as error:
        raise RuntimeError('Original artifact content download failed: ' + type(error).__name__) from None
    check_bytes(raw, ARTIFACT_PIN)
    report['original_artifact'] = dict(id=ARTIFACT_ID, run_id=ORIGINAL_RUN, job_id=ORIGINAL_JOB,
        **ARTIFACT_PIN, restored_from_complete_original_bytes=True,
        original_reports_rewritten=False, original_production_reexecuted=False)
    return raw


def fetch_member_manifest():
    raw = retain(AUDIT / 'INPUT_ARTIFACT.json', MANIFEST_PIN)
    check_bytes(raw, MANIFEST_PIN)
    value = read_json(raw)
    assert encoded(value) == raw
    assert set(value) == {'schema', 'run_id', 'job_id', 'run_attempt', 'runner_head',
        'source_head', 'source_tree', 'original_supplier_path', 'archive', 'members'}
    assert value['schema'] == 'hepta.audit.construct-export-original-member-inventory.v1'
    assert value['run_id'] == ORIGINAL_RUN and value['job_id'] == ORIGINAL_JOB and value['run_attempt'] == 1
    assert value['runner_head'] == ORIGINAL_RUNNER
    assert value['source_head'] == HEAD and value['source_tree'] == TREE
    assert value['original_supplier_path'] == str(ORIGINAL_SUPPLIER)
    assert value['archive'] == ARTIFACT_PIN
    write_metadata('ORIGINAL_MEMBER_MANIFEST.json', raw)
    rows = value['members']
    assert len(rows) == ARCHIVE_MEMBERS and sum(r['bytes'] for r in rows) == ARCHIVE_BYTES
    assert len({r['path'] for r in rows}) == ARCHIVE_MEMBERS
    return rows


def directory_inventory(root):
    rows = []
    paths = [root, *sorted(p for p in root.rglob('*') if p.is_dir())]
    for path in paths:
        info = path.lstat()
        assert stat.S_ISDIR(info.st_mode) and not path.is_symlink()
        assert info.st_uid == os.geteuid() and stat.S_IMODE(info.st_mode) == 0o700
        rows.append(dict(path=str(path), physical_stamp=stamp(info)))
    return rows


def restore_original(raw, member_rows):
    global restored_directories, restore_complete
    assert not RESTORED.parent.exists() and not RESTORED.exists()
    assert RESTORED.parent.parent.is_dir()
    assert not any(p.is_symlink() for p in (RESTORED, *RESTORED.parents))
    rowmap = {row['path']: row for row in member_rows}
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        infos = archive.infolist()
        assert len(infos) == ARCHIVE_MEMBERS and sum(i.file_size for i in infos) == ARCHIVE_BYTES
        assert len({i.filename for i in infos}) == ARCHIVE_MEMBERS
        assert {i.filename for i in infos} == set(rowmap)
        RESTORED.parent.mkdir(mode=0o700)
        RESTORED.mkdir(mode=0o700)
        for info in infos:
            name = info.filename
            relative = PurePosixPath(name)
            assert str(relative) == name and not relative.is_absolute() and '\\' not in name
            assert all(part not in ('', '.', '..') for part in relative.parts) and not info.is_dir()
            assert relative.parts[0] in ('build', 'export', 'inputs', 'observation')
            row = rowmap[name]
            assert set(row) == {'path', 'bytes', 'sha256', 'git_blob', 'mode',
                                'archive_mode', 'compressed_bytes', 'crc32'}
            assert info.file_size == row['bytes'] and info.compress_size == row['compressed_bytes']
            assert info.CRC == row['crc32'] and info.external_attr >> 16 == row['archive_mode']
            mode = stat.S_IMODE(row['archive_mode'])
            assert mode == row['mode']
            assert stat.S_ISREG(row['archive_mode']) and mode in (0o400, 0o500, 0o644)
            destination = RESTORED.joinpath(*relative.parts)
            parent = RESTORED
            for part in relative.parts[:-1]:
                parent = parent / part
                try:
                    parent.mkdir(mode=0o700)
                except FileExistsError:
                    info_before = parent.lstat()
                    assert stat.S_ISDIR(info_before.st_mode) and not parent.is_symlink()
                    assert info_before.st_uid == os.geteuid() and stat.S_IMODE(info_before.st_mode) == 0o700
            assert not any(p.is_symlink() for p in (destination, *destination.parents))
            sha = hashlib.sha256()
            blob = hashlib.sha1(b'blob ' + str(info.file_size).encode() + b'\0')
            count = 0
            with archive.open(info) as source, destination.open('xb') as target:
                while True:
                    block = source.read(1048576)
                    if not block:
                        break
                    count += len(block)
                    assert count <= info.file_size
                    sha.update(block)
                    blob.update(block)
                    target.write(block)
                target.flush()
                os.fsync(target.fileno())
            assert count == row['bytes'] and sha.hexdigest() == row['sha256'] and blob.hexdigest() == row['git_blob']
            destination.chmod(mode)
            retain(destination, row, keep=False)
            assert captured[str(destination)]['mode'] == mode
            restored_inventory.append(dict(path=name, **captured[str(destination)]))
    actual = {p.relative_to(RESTORED).as_posix() for p in RESTORED.rglob('*') if not p.is_dir()}
    assert actual == set(rowmap)
    restored_directories = directory_inventory(RESTORED)
    restoration = dict(schema='hepta.audit.original-artifact-physical-restoration.v1',
        artifact=ARTIFACT_PIN, original_run_id=ORIGINAL_RUN,
        root=str(RESTORED), files=restored_inventory, directories=restored_directories,
        original_report_bytes_changed=False, original_locations_preserved=True,
        old_physical_identity_reused=False, explicit_new_physical_identity=True,
        modes_basis='Exact regular-file modes from the pinned original ZIP, cross-checked below against the original build publications, bootstrap and export contracts.',
        bytes=ARCHIVE_BYTES, source_reexecuted=False, native_executed=False)
    (OUT / 'RESTORATION.json').write_bytes(encoded(restoration))
    report['restoration'] = dict(path=str(OUT / 'RESTORATION.json'), **pin(encoded(restoration)))
    restore_complete = True


def check_original_source_physical(original, source_rows):
    paths = {row['path']: row for row in source_rows}
    assert len(paths) == COUNT
    snapshots = []
    for key, label in (('source_before', 'SOURCE_BEFORE'), ('source_after', 'SOURCE_AFTER')):
        declaration = original[key]['physical_source']
        assert declaration['path'] == label + '_PHYSICAL.json.gz'
        assert declaration['files'] == COUNT
        assert declaration['fields'] == ['dev', 'ino', 'bytes', 'mtime_ns', 'ctime_ns', 'mode', 'uid', 'nlink']
        compressed = retain(RESTORED / 'observation' / declaration['path'])
        assert pin(compressed) == declaration['compressed']
        raw = gzip.decompress(compressed)
        assert pin(raw) == {k: declaration[k] for k in ('bytes', 'sha256')}
        snapshot = read_json(raw)
        assert encoded(snapshot) == raw and set(snapshot) == set(paths)
        for name, values in snapshot.items():
            assert type(values) is list and len(values) == 8
            assert all(type(value) is int and value >= 0 for value in values)
            expected = paths[name]
            assert values[2] == expected['bytes'] and values[7] == 1
            assert stat.S_ISREG(values[5]) and stat.S_IMODE(values[5]) == expected['actual_mode']
        snapshots.append(snapshot)
    assert snapshots[0] == snapshots[1]
    checked = 0
    for path, captured_row in original['captured_inputs_before'].items():
        current = Path(path)
        if current.is_relative_to(ORIGINAL_PRODUCT):
            name = current.relative_to(ORIGINAL_PRODUCT).as_posix()
            assert name in paths
            expected = paths[name]
            assert captured_row['physical_stamp'] == snapshots[0][name]
            assert all(captured_row[key] == expected[key] for key in ('bytes', 'sha256', 'git_blob'))
            assert captured_row['mode'] == expected['actual_mode']
            checked += 1
    assert checked > 0
    report['original_source_physical_readback'] = dict(files=COUNT, captured_sources=checked,
        before=original['source_before']['physical_source'],
        after=original['source_after']['physical_source'],
        actual_original_full_maps_equal=True, old_physical_identity_transferred=False)


def admit_original_inputs(authority):
    originals = {}
    for name, expected in ORIGINAL_PINS.items():
        raw = retain(RESTORED / name, expected)
        originals[name] = read_json(raw)
        write_metadata('ORIGINAL_' + name.replace('/', '_'), raw)
    original = originals['observation/RESULT.json']
    build = originals['build/qualification.json']
    exported = originals['export/qualification.json']
    preparation = originals['inputs/preparation/report.json']
    assert original['status'] == 'PASS' and original['source_head'] == HEAD and original['source_tree'] == TREE
    assert original['source'] == str(SOURCE) and original['source_unchanged'] and original['source_state_unchanged']
    assert original['source_modified'] is False and original['runner_unchanged']
    assert not original['postflight_errors'] and not original['changed_sources']
    assert original['captured_inputs_before'] == original['captured_inputs_after']
    assert original['all_captured_inputs_attempted']
    for key in ('preparation_reexecuted', 'preseed_reexecuted', 'prior_qualification_transferred',
                'whole_cold_qualified', 'whole_native_delivery_qualified'):
        assert original[key] is False
    assert [r['label'] for r in original['calls']] == ['construct', 'export']
    for row, timeout in zip(original['calls'], (480, 180)):
        assert row['returncode'] == 0 and row['terminal'] and row['leader_terminal'] and row['process_group_terminal']
        assert row['observer_timeout_seconds'] == timeout and not row.get('observer_timeout', False)
        for stream in ('stdout', 'stderr'):
            assert pin(retain(RESTORED / 'observation' / (row['label'] + '.' + stream))) == row[stream]
    source_maps = []
    for label in ('SOURCE_BEFORE', 'SOURCE_AFTER'):
        raw = gzip.decompress(retain(RESTORED / 'observation' / (label + '.json.gz')))
        assert pin(raw) == {k: original['source_before' if label == 'SOURCE_BEFORE' else 'source_after'][k]
                            for k in ('bytes', 'sha256')}
        source_maps.append(read_json(raw))
    assert source_maps[0] == source_maps[1] == before
    check_original_source_physical(original, source_maps[0])
    assert build['passed'] and exported['passed'] and preparation['passed']
    assert preparation['base_commit'] == HEAD and preparation['source'] == str(SOURCE)
    assert preparation['changed_sources'] == preparation['changed_development_artifacts'] == []
    assert preparation['core_component_profile'] == 'current-budgeted-core-components-v1'
    assert preparation['core_pipeline_profile'] == 'current-core-native-pipeline-v1'
    assert preparation['private_header_profile'] == 'private-header-core-native-pipeline-v1'
    assert preparation['native_budgeted_profile'] == 'native-budgeted-core-native-pipeline-v1'
    assert preparation['optimized_source_profile'] == 'native-budgeted-core-emit64-raw32-v1'
    assert preparation['ndu_construction_profile'] == 'current-emit64-ndu-v1'
    assert preparation['source_phase_recipe_profile'] == 'current-source-length-frame-v1'
    assert preparation['qualification_factory_profile'] == 'current-word-factory-v1'
    assert preparation['reference_vm_profile'] == 'current-guarded-word-v1'
    assert build['source_head'] == exported['source_head'] == HEAD
    assert build['source'] == exported['source'] == str(SOURCE)
    assert build['source_count'] == exported['current_source_count'] == 1920
    assert build['target_or_successor_compiler_used'] is False
    assert build['terminal'] and build['current_source_hashes_preserved'] and build['no_python_or_host_compiler_descendant']
    assert (build['native_qualification_limit_seconds'], build['native_cleanup_limit_seconds'],
            build['outer_observer_limit_seconds']) == (180, 3, 360)
    assert build['preparation']['path'] == str(PREPARATION / 'report.json')
    assert {k: build['preparation'][k] for k in ('bytes', 'sha256')} == ORIGINAL_PINS['inputs/preparation/report.json']
    assert exported['build']['path'] == str(BUILD / 'qualification.json')
    assert {k: exported['build'][k] for k in ('bytes', 'sha256')} == ORIGINAL_PINS['build/qualification.json']
    assert exported['native_only_copy'] == str(EXPORT / 'run/source')
    assert exported['source_manifest_path'] == str(BUILD / 'toolchain/source.manifest.hiasxm')
    assert [r['mode'] for r in exported['cases']] == [0, 1]
    assert all(r['passed'] and r['returncode'] == 0 for r in exported['cases'])
    for key in ('all_exported_files_exact', 'no_legacy_language_files', 'no_compiled_images',
                'construction_input_sources_unchanged'):
        assert exported[key]
    for old in (build, exported, preparation):
        assert not old['whole_cold_qualified'] and not old['whole_native_delivery_qualified']
    sources = read_json(retain(PREPARATION / 'source-manifest.json'))
    assert len(sources) == 1920 and set(sources) == set(authority['paths'])
    source_pins = read_json(retain(PREPARATION / 'after-source-pins.json'))
    development = {'examples/hia_bootstrap/cold_build_plans/build-plan.json',
                   'examples/hia_bootstrap/cold_source_bootstrap_plans/build-plan.json'}
    assert len(source_pins) == 1922 and set(source_pins) == set(authority['paths']) | development
    for name, expected in source_pins.items():
        retain(SOURCE / name, expected, keep=False)
    contract = read_json(retain(SOURCE / 'docs/HIA_SELFHOST_CORE_SUPPORT.json', preparation['native_contract']))
    assert contract['source_identity']['files'] == {n: h for n, h in sources.items() if n != 'docs/HIA_SELFHOST_CORE_SUPPORT.json'}
    native = contract['native_cold_qualification']
    assert native['schema'] == 'hepta.hia.selfhost-cold-replay.v2'
    assert native['qualification_wall_limit_seconds'] == 180 and native['cleanup_wall_limit_seconds'] == 3
    assert len(native['phase_plan_catalog']) == EXPECTED_PHASES
    assert sum(r['node_count'] for r in native['phase_plan_catalog']) == EXPECTED_NODES
    assert native['scheduler'] == dict(phase_workers=2, archive_workers=1, max_pending_archives=2, max_unsealed_phases=4)
    source_manifest = retain(PREPARATION / 'source-manifest.hiasxm', build['source_manifest'])
    assert retain(BUILD / 'toolchain/source.manifest.hiasxm') == source_manifest
    assert retain(BUILD / 'toolchain/toolchain.manifest.hiasxm', build['tool_manifest'])
    plan = read_json(retain(SOURCE / 'examples/hia_bootstrap/cold_build_plans/build-plan.json'))
    publications = {r['path']: r for r in plan['publications'] if r['flags'] == 1}
    assert len(publications) == len(build['installed']) == build['installed_count'] == 53
    assert set(publications) == set(build['installed'])
    for name, expected in build['installed'].items():
        path = BUILD / 'toolchain' / name
        retain(path, expected, keep=False)
        assert captured[str(path)]['mode'] == publications[name]['mode']
    assert len(plan['stages']) == len(build['stages']) == 7 and build['total_nodes'] == 5049
    for declared, actual in zip(plan['stages'], build['stages']):
        assert all(actual[k] == declared[k] for k in ('id', 'name', 'nodes', 'plan_sha256'))
        folder = BUILD / 'toolchain/build-evidence' / ('s' + str(actual['id']))
        retain(folder / 'driver.receipt', actual['receipt'], keep=False)
        retain(folder / 'evidence.hiaqj', actual['journal'], keep=False)
    assert len(build['bootstrap']) == 7
    for root in build['bootstrap']:
        path = BUILD / 'bootstrap' / root['name']
        assert root['path'] == str(path)
        retain(path, root, keep=False)
        assert captured[str(path)]['mode'] == 0o500
    exported_paths = {p.relative_to(EXPORT / 'run/source').as_posix()
                      for p in (EXPORT / 'run/source').rglob('*') if not p.is_dir()}
    assert exported_paths == set(sources)
    exported_bytes = 0
    for name, digest in sources.items():
        path = EXPORT / 'run/source' / name
        raw = retain(path)
        actual = captured[str(path)]
        assert actual['sha256'] == digest and actual['mode'] == 0o400
        assert raw[:4] != b'\x7fELF' and path.suffix.lower() not in ('.py', '.pyc', '.rs', '.flat', '.so', '.o', '.elf', '.whl')
        exported_bytes += actual['bytes']
    assert exported_bytes == exported['source_bytes'] == NATIVE_SOURCE_BYTES
    post_plan = read_json(retain(SOURCE / 'examples/hia_bootstrap/cold_source_bootstrap_plans/build-plan.json'))
    assert post_plan['release_format'] == 'collection' and len(post_plan['stages']) == 1
    assert len([r for r in post_plan['publications'] if r['flags'] == 1]) == 9
    report['admitted_originals'] = dict(
        preparation=dict(path=str(PREPARATION / 'report.json'), **ORIGINAL_PINS['inputs/preparation/report.json']),
        construct=dict(path=str(BUILD / 'qualification.json'), **ORIGINAL_PINS['build/qualification.json']),
        export=dict(path=str(EXPORT / 'qualification.json'), **ORIGINAL_PINS['export/qualification.json']),
        original_source_map_matches_new_checkout=True, native_paths=1920, native_bytes=exported_bytes,
        bootstrap_roots=7, installed_images=53, construction_stages=7,
        planned_cold_phases=EXPECTED_PHASES, planned_cold_nodes=EXPECTED_NODES,
        release_format='collection', original_modes_restored_and_cross_checked=True,
        old_physical_identity_or_qualification_transferred=False)
    return contract


try:
    setup_runner()
    runner_before = runner_snapshot()
    report['runner_before'] = runner_before
    retain(AUDIT / 'observe_native_cold_post.py')
    report['driver'] = pin(Path(__file__).read_bytes())
    state_before = state()
    report['state_before'] = state_before
    assert state_before['head'] == HEAD and state_before['tree'] == TREE and state_before['status'] == ''
    before, report['source_before'] = capture('SOURCE_BEFORE')
    assert not report['source_before']['errors'] and not report['source_before']['unknown']
    assert report['source_before']['source_bytes'] == SOURCE_BYTES and all(r['matches_git'] for r in before)
    authority_raw = retain(SOURCE / 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json')
    assert len(authority_raw) == 115470 and hashlib.sha256(authority_raw).hexdigest() == AUTHORITY_SHA256
    authority = read_json(authority_raw)
    assert set(authority) == {'paths', 'schema'}
    assert len(authority['paths']) == 1920 and authority['paths'] == sorted(set(authority['paths']))
    chain_source = retain(SOURCE / 'tools/hia_native_cold_chain.py', CHAIN_PIN)
    main_start = chain_source.index(b'\ndef main():') + 1
    main_end = chain_source.index(b'\n\nif __name__')
    assert pin(chain_source[main_start:main_end]) == CHAIN_MAIN_PIN
    report['unchanged_original_chain'] = dict(path='tools/hia_native_cold_chain.py', **CHAIN_PIN,
                                              original_complete_main=CHAIN_MAIN_PIN)
    member_rows = fetch_member_manifest()
    original_archive = fetch_original_artifact()
    restore_original(original_archive, member_rows)
    del original_archive
    contract = admit_original_inputs(authority)
    save()
    sys.path.insert(0, str(SOURCE))
    from tools import hia_native_cold_chain as original_chain
    assert Path(original_chain.__file__).resolve() == SOURCE / 'tools/hia_native_cold_chain.py'
    assert Path(original_chain.main.__code__.co_filename).resolve() == SOURCE / 'tools/hia_native_cold_chain.py'
    argv = [sys.executable, '-B', '-m', 'tools.hia_native_cold_chain',
            '--source', str(SOURCE), '--head', HEAD, '--preparation', str(PREPARATION),
            '--build', str(BUILD), '--export', str(EXPORT), '--output', str(CHAIN),
            '--release-format', 'auto', '--stop-after-cold']
    row = dict(label='original-full-cold-only-chain', argv=argv)
    report['calls'].append(row)
    save()
    try:
        child = original_chain.capture_chain_command(argv, OUT, CHAIN,
            'original-full-cold-only-chain', row, save, timeout=AGGREGATE_OBSERVER_SECONDS)
    finally:
        original_report = CHAIN / 'qualification.json'
        if row.get('terminal') and original_report.is_file():
            raw = retain(original_report)
            report['original_chain_report'] = dict(path=str(original_report), **pin(raw))
            original = read_json(raw)
            report['original_chain_observation'] = dict(
                passed=original['passed'], whole_cold_qualified=original['whole_cold_qualified'],
                whole_native_delivery_qualified=original['whole_native_delivery_qualified'],
                commands=[{k: r.get(k) for k in ('label', 'returncode', 'terminal', 'observer_timeout_seconds',
                    'observer_timeout', 'native_descendants_only')} for r in original['commands']],
                original_error=original.get('error'))
            save()
    assert child.returncode == 0 and row['terminal'] and not row.get('observer_timeout', False)
    inner = read_json(retain(CHAIN / 'qualification.json'))
    assert inner['schema'] == 'hepta.hia.current-native-production-chain.v1'
    assert inner['passed'] and inner['source_head'] == HEAD and inner['source'] == str(SOURCE)
    assert inner['native_source'] == str(EXPORT / 'run/source')
    assert inner['driver']['sha256'] == CHAIN_PIN['sha256'] and inner['driver']['bytes'] == CHAIN_PIN['bytes']
    assert inner['whole_cold_qualified'] and not inner['whole_native_delivery_qualified']
    assert inner['qualification_wall_limit_seconds'] == 180 and inner['cleanup_wall_limit_seconds'] == 3
    assert inner['ordinary_release_timeout_seconds'] == 1800 and inner['release_format'] == 'collection'
    assert [(r['label'], r['observer_timeout_seconds']) for r in inner['commands']] == list(STAGES)
    assert all(r['returncode'] == 0 and r['terminal'] and r['process_group_terminal']
        and r['native_descendants_only'] and not r.get('observer_timeout', False) for r in inner['commands'])
    assert inner['source_count'] == 1920 and len(inner['phases']) == EXPECTED_PHASES
    assert inner['qualification_nodes'] == EXPECTED_NODES
    assert len(inner['cold_checks']) == 14 and all(v is True for v in inner['cold_checks'].values())
    assert 'source_pins_preserved' not in inner
    assert inner['qualification_scope'] == 'NATIVE_COLD_COMPILER_ONLY'
    assert inner['native_product_construction_installation_and_rebuild'] is False
    assert inner['installed_whole_source_rebuild_passed'] is False
    assert inner['production_activated'] is False and inner['whole_stack_rewritten_in_hia'] is False
    assert not any(name in inner for name in ('ordinary_release', 'installation', 'installed_rebuild', 'post_bootstrap'))
    scheduler_limits = dict(phase_workers=2, archive_workers=1,
        max_pending_archives=2, max_unsealed_phases=4)
    assert {key: inner['scheduler'][key] for key in scheduler_limits} == scheduler_limits
    assert 1 <= inner['scheduler']['peak_phase_workers'] <= 2
    assert inner['scheduler']['peak_archive_workers'] == 1
    assert 0 <= inner['scheduler']['peak_pending_archives'] <= 2
    assert 1 <= inner['scheduler']['peak_unsealed_phases'] <= 4
    report['whole_cold_qualified'] = True
    report['ordinary_native_release_install_verify_rebuild_passed'] = False
    report['native_chain_summary'] = dict(phases=EXPECTED_PHASES, nodes=EXPECTED_NODES,
        cold=inner['cold'], generations=inner['generations'], source_count=inner['source_count'],
        scheduler=inner['scheduler'], qualification_scope=inner['qualification_scope'])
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
    if restore_complete:
        try:
            report['restored_directories_after'] = directory_inventory(RESTORED)
            assert report['restored_directories_after'] == restored_directories
            actual = {p.relative_to(RESTORED).as_posix() for p in RESTORED.rglob('*') if not p.is_dir()}
            assert actual == {r['path'] for r in restored_inventory}
            report['restored_all_members_and_directories_unchanged'] = True
        except BaseException:
            errors.append(dict(phase='restored-input-inventory-after', error=traceback.format_exc()))
    report['restoration_complete'] = restore_complete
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
        report['whole_cold_qualified'] = False
        report['ordinary_native_release_install_verify_rebuild_passed'] = False
    report['wall_seconds'] = time.monotonic() - started
    report['free_after'] = shutil.disk_usage(EVIDENCE).free
    save()
    print(json.dumps({key: report.get(key) for key in ('status', 'source_head', 'source_tree',
        'source_unchanged', 'source_modified', 'wall_seconds', 'whole_cold_qualified',
        'ordinary_native_release_install_verify_rebuild_passed')}, sort_keys=True), flush=True)
raise SystemExit(0 if report['status'] == 'PASS' else 1)
