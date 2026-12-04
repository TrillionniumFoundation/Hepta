"""Exact 2a normal native preparation; no cold or delivery qualification is granted."""
from pathlib import Path
from hashlib import sha1, sha256
import json
import os
import stat
import subprocess
import sys
import time
import traceback

TASK = Path('/home/qq/HeptaRuntimeTasks/hia-worker-sha-final-2a-20261204-b1359-v1')
SOURCE = TASK / 'hepta'
BASE = '2a03549ad6e9a6bf616a182b3888d10bdb2e134b'
TREE = 'b18e30cf14f211b24b94ae4122ca40c3ac5132d8'
CACHE = Path('/home/qq/HeptaRuntimeTasks/hia-worker-sha-c2-original-cold-20261204-b1359-v1/source')
ROOTS = Path('/home/qq/HeptaRuntimeTasks/hia-d10c-derivation-readback-20261203-b1359-v1/original-roots')
RECEIPT_SHA = 'ff061440a30eaf539c2879bece1bcfb1d7662c01f80be29679e7e6ac90b28dbe'
CUSTODY_SHA = 'd30595dd669d5d576513879501afc27f45fcad2c6eb8fb3b01e27942796e6882'
NAMES = ('hia-seed-assembly', 'hia-seed-projector', 'hia-seed-backend',
         'hia-seed-filter-pack', 'hia-cold-qualification-driver',
         'hia-independent-subprocess', 'hia-cold-process-owner')
CONTRACT = 'docs/HIA_SELFHOST_CORE_SUPPORT.json'
AUTHORITY = 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json'
METADATA = 'docs/HIA_NATIVE_SELFHOST_METADATA.json'
CATALOG = 'docs/HIA_COLD_PLAN_CATALOG.json'
AUTHORING_SECONDS = 1200  # original source-authoring workflow has twenty minutes
ENV = {'PATH': '/usr/bin:/bin', 'LANG': 'C.UTF-8', 'LC_ALL': 'C.UTF-8',
       'PYTHONDONTWRITEBYTECODE': '1', 'GIT_OPTIONAL_LOCKS': '0', 'GIT_TERMINAL_PROMPT': '0',
       'TMPDIR': str(TASK / 'tmp')}


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def stamp(s):
    return [s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_gid, s.st_nlink,
            s.st_size, s.st_mtime_ns, s.st_ctime_ns]


def read(path, mode=None):
    path = Path(path)
    parents = [(p, stamp(p.lstat())) for p in [*reversed(path.parents)]]
    for p, value in parents:
        assert stat.S_ISDIR(value[2]) and not stat.S_ISLNK(value[2]), str(p)
    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
    try:
        before = os.fstat(fd)
        assert stat.S_ISREG(before.st_mode) and before.st_nlink == 1, str(path)
        assert before.st_uid == os.geteuid(), str(path)
        if mode is not None:
            assert stat.S_IMODE(before.st_mode) == mode, (str(path), oct(before.st_mode))
        chunks = []
        while True:
            part = os.read(fd, 1048576)
            if not part:
                break
            chunks.append(part)
        raw = b''.join(chunks)
        assert len(raw) == before.st_size
        assert stamp(os.fstat(fd)) == stamp(before) == stamp(path.lstat()), str(path)
    finally:
        os.close(fd)
    for p, value in parents:
        now = stamp(p.lstat())
        # Shared ancestors can acquire unrelated entries. Their identity/type/
        # uid/mode must remain; each owned source directory is inventoried below.
        assert now[:5] == value[:5], str(p)
    return raw, {**pin(raw), 'physical': stamp(before)}


def put(path, raw, mode=0o400):
    path = Path(path)
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with path.open('xb') as stream:
        stream.write(raw)
    path.chmod(mode)
    actual, identity = read(path, mode)
    assert actual == raw
    return identity


def write_json(path, value):
    return put(path, (json.dumps(value, indent=2, sort_keys=True) + '\n').encode())


def run(label, argv, *, cwd=TASK, timeout=None):
    remaining = (DEADLINE - time.monotonic_ns()) / 1e9
    assert remaining > 0, 'source-authoring twenty-minute deadline exhausted'
    limit = remaining if timeout is None else min(timeout, remaining)
    prefix = TASK / 'commands' / label
    command = {'argv': list(map(str, argv)), 'cwd': str(cwd), 'env': ENV,
               'timeout_seconds': limit, 'started_ns': time.monotonic_ns()}
    write_json(prefix.with_suffix('.command.json'), command)
    with prefix.with_suffix('.stdout').open('xb') as out, prefix.with_suffix('.stderr').open('xb') as err:
        process = subprocess.run(list(map(str, argv)), cwd=cwd, env=ENV,
                                 stdout=out, stderr=err, timeout=limit, check=False)
    stdout, out_pin = read(prefix.with_suffix('.stdout'))
    stderr, err_pin = read(prefix.with_suffix('.stderr'))
    row = {**command, 'returncode': process.returncode,
           'elapsed_ns': time.monotonic_ns() - command['started_ns'],
           'stdout': out_pin, 'stderr': err_pin}
    REPORT['commands'].append(row)
    write_json(prefix.with_suffix('.result.json'), row)
    print(json.dumps({'step': label, 'returncode': process.returncode,
                      'elapsed_ns': row['elapsed_ns'], 'stdout': pin(stdout), 'stderr': pin(stderr)}, sort_keys=True), flush=True)
    assert process.returncode == 0, (label, process.returncode, stderr[-4096:].decode(errors='replace'))
    return stdout


def git(*args):
    return subprocess.check_output(['/usr/bin/git', '--no-replace-objects', *args],
                                   cwd=SOURCE, env=ENV, timeout=30)


def inventory(expected=None):
    entries = {}
    for record in git('ls-tree', '-r', '-z', BASE).split(b'\0'):
        if not record:
            continue
        head, encoded_name = record.split(b'\t', 1)
        mode, kind, blob = head.decode().split()
        name = encoded_name.decode('utf-8')
        assert kind == 'blob' and mode in ('100644', '100755'), name
        assert not name.startswith('/') and '..' not in Path(name).parts
        entries[name] = (mode, blob)
    files, directories = {}, {}
    for root, dirs, names in os.walk(SOURCE, followlinks=False):
        root = Path(root)
        if root == SOURCE:
            dirs[:] = [d for d in dirs if d != '.git']
        before = root.lstat()
        assert stat.S_ISDIR(before.st_mode) and not stat.S_ISLNK(before.st_mode)
        assert '__pycache__' not in dirs
        for d in dirs:
            assert stat.S_ISDIR((root / d).lstat().st_mode) and not (root / d).is_symlink()
        name_list = sorted([*dirs, *names])
        for n in names:
            name = str((root / n).relative_to(SOURCE))
            assert not name.endswith(('.pyc', '.pyo')), name
            raw, physical = read(root / n)
            gmode = '100755' if physical['physical'][2] & 0o111 else '100644'
            assert stat.S_IMODE(physical['physical'][2]) == (0o755 if gmode == '100755' else 0o644), name
            blob = sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
            files[name] = {**physical, 'git_blob': blob, 'git_mode': gmode, 'tracked': name in entries}
            if expected is None:
                assert name in entries and entries[name] == (gmode, blob), name
        assert stamp(root.lstat()) == stamp(before), str(root)
        directories[str(root.relative_to(SOURCE))] = {'physical': stamp(before), 'names': name_list}
    assert set(entries) <= set(files)
    if expected is None:
        assert set(entries) == set(files)
    return {'files': files, 'directories': directories, 'tracked_count': len(entries),
            'total_bytes': sum(v['bytes'] for v in files.values())}


def main():
    global DEADLINE, REPORT
    os.umask(0o022)
    TASK.mkdir(mode=0o700, exist_ok=False)
    (TASK / 'tmp').mkdir(mode=0o700)
    (TASK / 'commands').mkdir(mode=0o700)
    start = time.monotonic_ns()
    DEADLINE = start + AUTHORING_SECONDS * 1000000000
    self_raw, self_pin = read(__file__)
    REPORT = {'schema': 'hepta.hia.2a-normal-native-preparation-observer.v1',
              'passed': False, 'base': BASE, 'tree': TREE, 'driver': self_pin,
              'started_ns': start, 'deadline_ns': DEADLINE, 'authoring_seconds': AUTHORING_SECONDS,
              'commands': [], 'whole_cold_qualified': False, 'whole_native_delivery_qualified': False,
              'historical_qualification_reused': False}
    inputs = {}
    try:
        run('clone-private', ['/usr/bin/git', 'clone', '--no-hardlinks', '--no-checkout', str(CACHE), str(SOURCE)], timeout=240)
        run('fetch-exact-2a', ['/usr/bin/git', '-C', str(SOURCE), 'fetch', '--no-tags',
                              'https://github.com/TrillionniumFoundation/Hepta.git', BASE], timeout=240)
        run('checkout-exact-2a', ['/usr/bin/git', '-C', str(SOURCE), 'checkout', '--detach', BASE], timeout=120)
        assert git('rev-parse', 'HEAD').decode().strip() == BASE
        assert git('rev-parse', 'HEAD^{tree}').decode().strip() == TREE
        assert not git('status', '--porcelain=v1', '--untracked-files=all')
        initial = inventory()
        REPORT['initial_source_inventory'] = write_json(TASK / 'SOURCE-BEFORE.json', initial)
        print(json.dumps({'source_verified': True, 'head': BASE, 'tree': TREE,
                          'files': initial['tracked_count'], 'bytes': initial['total_bytes']}), flush=True)
        root_raw, root_pin = read(ROOTS / 'original-roots.json', 0o400)
        custody_raw, custody_pin = read(ROOTS / 'custody.json', 0o400)
        assert pin(root_raw) == {'bytes': 1982, 'sha256': RECEIPT_SHA}
        assert pin(custody_raw) == {'bytes': 2539, 'sha256': CUSTODY_SHA}
        roots, custody = json.loads(root_raw), json.loads(custody_raw)
        assert roots['schema'] == 'hepta.hia.native-cold-bootstrap-inputs.v1'
        assert roots['historical_qualification_reused'] is False
        assert [r['name'] for r in roots['bootstrap']] == list(NAMES)
        assert [r['name'] for r in custody['files']] == list(NAMES)
        assert custody['carrier_commit'] == '10d5d035788cf61cad9db5cb83063d4d0e777fa7'
        assert custody['actual_parent'] == '5622dafbcfa10ad0c6f99214994ee7dcf71523e0'
        put(TASK / 'original-roots-receipt.json', root_raw)
        put(TASK / 'original-roots-custody.json', custody_raw)
        inputs[str(ROOTS / 'original-roots.json')] = root_pin
        inputs[str(ROOTS / 'custody.json')] = custody_pin
        mapped = json.loads(root_raw)
        transport = []
        for original, row, authority in zip(roots['bootstrap'], mapped['bootstrap'], custody['files']):
            raw, physical = read(ROOTS / row['name'], 0o500)
            expected_pin = {k: row[k] for k in ('bytes', 'sha256')}
            assert pin(raw) == expected_pin == {k: authority[k] for k in expected_pin}
            assert sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest() == authority['git_blob']
            inputs[str(ROOTS / row['name'])] = physical
            target = TASK / 'roots' / row['name']
            target_pin = put(target, raw, 0o500)
            row['path'] = str(target)
            transport.append({'name': row['name'], 'original_path': original['path'],
                              'actual_source_path': str(ROOTS / row['name']), 'source': physical,
                              'destination': str(target), 'destination_identity': target_pin,
                              'git_blob': authority['git_blob']})
        proof = json.loads(json.dumps(mapped))
        for old, new in zip(roots['bootstrap'], proof['bootstrap']):
            new['path'] = old['path']
        assert proof == roots
        write_json(TASK / 'root-path-transport.json', {'receipt': root_pin, 'custody': custody_pin,
                    'only_changed_field': 'bootstrap[].path', 'historical_qualification_reused': False,
                    'roots': transport})
        write_json(TASK / 'roots' / 'original-roots.json', mapped)
        run('trace-preflight', ['/usr/bin/strace', '-D', '-f', '--seccomp-bpf', '-qq',
                               '-e', 'trace=execve,execveat', '-o', str(TASK / 'trace-preflight.trace'),
                               '/usr/bin/true'], timeout=20)
        assert not (TASK / 'commands/trace-preflight.stderr').read_bytes()
        assert b'execve("/usr/bin/true"' in (TASK / 'trace-preflight.trace').read_bytes()
        run('native-preseed', [sys.executable, '-I', '-B', SOURCE / 'tools/hia_native_cold_preseed.py',
                              '--source', SOURCE, '--output', TASK / 'preseed',
                              '--root-receipt', TASK / 'roots/original-roots.json'], cwd=SOURCE)
        run('native-preparation', [sys.executable, '-I', '-B', SOURCE / 'tools/hia_native_cold_prepare.py',
                                  '--source', SOURCE, '--base', BASE, '--preseed', TASK / 'preseed',
                                  '--output', TASK / 'preparation'], cwd=SOURCE)
        seeds = json.loads((TASK / 'preseed/report.json').read_bytes())
        prep = json.loads((TASK / 'preparation/report.json').read_bytes())
        assert seeds['passed'] and prep['passed']
        assert prep['source_count'] == 1898 and prep['phase_count'] == 60 and prep['qualification_nodes'] == 479882
        assert prep['plan_regeneration_twice_exact'] and prep['development_authoring']
        assert prep['whole_cold_qualified'] is False and prep['whole_native_delivery_qualified'] is False
        before_contract = json.loads(git('show', BASE + ':' + CONTRACT))
        native_raw = (TASK / 'preparation/native-contract-producer.stdout').read_bytes()
        assert native_raw == (SOURCE / CONTRACT).read_bytes() and pin(native_raw) == prep['native_contract']
        native = json.loads(native_raw)
        projected = json.loads(json.dumps(native))
        projected['source_identity']['files'] = before_contract['source_identity']['files']
        assert projected == before_contract, 'original native metadata or acceptance changed'
        assert set(native['source_identity']['files']) == set(before_contract['source_identity']['files'])
        assert len(native['source_identity']['files']) == 1897
        for name, digest in native['source_identity']['files'].items():
            assert sha256((SOURCE / name).read_bytes()).hexdigest() == digest, name
        for name in (AUTHORITY, METADATA, CATALOG):
            assert (SOURCE / name).read_bytes() == git('show', BASE + ':' + name), name
        actual = inventory(initial)
        changed = {name for name, row in initial['files'].items()
                   if (row['git_blob'], row['git_mode']) != (actual['files'][name]['git_blob'], actual['files'][name]['git_mode'])}
        companions = {'docs/HIA_WORKER_MANIFEST_CURRENT_RECORDS.json',
                      'examples/hia_bootstrap/cold_report_admit.hepta'}
        assert changed == set(prep['changed_sources']) | (changed & companions)
        assert not changed, ('normal current preparation changed frozen tracked sources', sorted(changed))
        extras = set(actual['files']) - set(initial['files'])
        assert extras == set(prep['changed_development_artifacts'])
        assert not extras, ('normal current preparation added files outside frozen source', sorted(extras))
        assert not git('diff', '--name-only', '--diff-filter=D', BASE)
        authored = {}
        for name in sorted(changed):
            raw, identity = read(SOURCE / name)
            row = actual['files'][name]
            assert {k: identity[k] for k in ('bytes', 'sha256')} == {k: row[k] for k in ('bytes', 'sha256')}
            put(TASK / 'authored' / name, raw, 0o755 if row['git_mode'] == '100755' else 0o644)
            authored[name] = {**row, 'before': initial['files'][name]}
        REPORT.update(passed=True, source_physical_before_equals_after=(actual == initial),
                      frozen_source_unchanged=True, preseed_sources=len(seeds['sources']), preseed_invocations=len(seeds['invocations']),
                      source_count=prep['source_count'], phase_count=prep['phase_count'],
                      qualification_nodes=prep['qualification_nodes'], authored_files=authored,
                      changed_development_artifacts=sorted(extras),
                      native_contract=pin(native_raw), elapsed_ns=time.monotonic_ns() - start)
        REPORT['terminal_source_inventory'] = write_json(TASK / 'SOURCE-AFTER.json', actual)
        for name, expected in inputs.items():
            assert read(name)[1] == expected, ('changed original input', name)
        for name, row in actual['files'].items():
            assert read(SOURCE / name)[1] == {k: row[k] for k in ('bytes', 'sha256', 'physical')}, name
        assert inventory(initial) == actual, 'terminal directory inventory changed'
        assert read(__file__)[0] == self_raw
        REPORT['terminal_original_inputs_unchanged'] = True
        REPORT['terminal_source_and_names_unchanged'] = True
        REPORT['reports'] = {name: pin((TASK / name).read_bytes()) for name in
                             ('preseed/report.json', 'preparation/report.json', 'root-path-transport.json')}
    except BaseException:
        REPORT['error'] = traceback.format_exc()
        REPORT['elapsed_ns'] = time.monotonic_ns() - start
        raise
    finally:
        write_json(TASK / 'REPORT.json', REPORT)
        print(json.dumps({'passed': REPORT['passed'], 'report': str(TASK / 'REPORT.json'),
                          'elapsed_ns': REPORT['elapsed_ns'],
                          'whole_cold_qualified': False, 'whole_native_delivery_qualified': False,
                          'error': REPORT.get('error')}, sort_keys=True), flush=True)


if __name__ == '__main__':
    main()
