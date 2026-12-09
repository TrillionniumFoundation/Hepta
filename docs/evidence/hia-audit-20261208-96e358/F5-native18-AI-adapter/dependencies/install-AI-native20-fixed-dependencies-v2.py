from pathlib import Path
from hashlib import sha1, sha256
import argparse,ctypes,json,os,re,signal,stat,subprocess,sys,time,traceback

class WorkflowInterrupted(BaseException):
    pass


class WorkflowProcessOwner:
    """Ordinary Linux descendants; no privileged/PID-namespace isolation claim.

    Uses the repository owner's single-threaded subreaper, retained waitid
    identity and final ECHILD mechanism. This is an audit wrapper owner; the
    product's separate 180+3 second owner and its interface remain unchanged.
    """

    def __init__(self):
        self.enabled = False
        self.cleaning = False
        self.hold = False
        self.signals = []
        assert sys.platform == 'linux' and hasattr(os, 'WNOWAIT')
        assert signal.getsignal(signal.SIGCHLD) == signal.SIG_DFL
        assert not self.children(), 'fresh workflow owner already has children'
        try:
            os.waitid(os.P_ALL, 0, os.WEXITED | os.WNOHANG | os.WNOWAIT)
        except ChildProcessError:
            pass
        else:
            raise RuntimeError('fresh workflow owner lacks kernel ECHILD')
        parent = os.getppid()
        libc = ctypes.CDLL(None, use_errno=True)
        libc.prctl.restype = ctypes.c_int
        assert libc.prctl(36, 1, 0, 0, 0) == 0, 'subreaper unavailable'
        observed = ctypes.c_int()
        assert libc.prctl(37, ctypes.byref(observed), 0, 0, 0) == 0 and observed.value == 1
        self.enabled = True
        for number in (signal.SIGTERM, signal.SIGINT):
            signal.signal(number, self.interrupt)
        assert libc.prctl(1, signal.SIGTERM, 0, 0, 0) == 0, 'parent-death notification unavailable'
        assert os.getppid() == parent, 'workflow owner parent changed'

    def interrupt(self, number, _frame):
        self.signals.append(number)
        if not self.cleaning:
            raise WorkflowInterrupted('received signal %d' % number)

    @staticmethod
    def identity(pid):
        raw = Path('/proc/%d/stat' % pid).read_bytes()
        assert len(raw) <= 65536 and raw.startswith((str(pid) + ' (').encode())
        end = raw.rfind(b')')
        fields = raw[end + 2:].split()
        assert end >= 0 and len(fields) >= 20
        return {'pid': pid, 'ppid': int(fields[1]), 'pgid': int(fields[2]),
                'sid': int(fields[3]), 'start_ticks': int(fields[19])}

    @classmethod
    def children(cls):
        tasks = list(Path('/proc/self/task').iterdir())
        assert len(tasks) == 1 and tasks[0].name == str(os.getpid()), 'owner must remain single-threaded'
        entries = [p for p in Path('/proc').iterdir() if p.name.isdigit()]
        assert len(entries) <= 16384, 'process metadata enumeration bound exceeded'
        result = []
        for entry in entries:
            try:
                item = cls.identity(int(entry.name))
            except (FileNotFoundError, ProcessLookupError):
                continue
            if item['ppid'] == os.getpid():
                result.append(item)
        assert len(result) <= 4096, 'owned child bound exceeded'
        return result

    def finish(self, child=None):
        if self.hold:
            return {'complete': False, 'observed_echild': False,
                    'external_operator_unit_cleanup_required': True,
                    'error': 'earlier cleanup could not confirm the owned tree is empty'}
        began = time.monotonic()
        end = began + 3.0
        result = {'mechanism': 'Linux subreaper + waitid(WNOWAIT) + terminal ECHILD',
                  'cleanup_budget_seconds': 3, 'complete': False, 'observed_echild': False,
                  'live_children_killed': [], 'reaped': [], 'errors': []}
        signalled = set()
        self.cleaning = True
        try:
            assert self.enabled, 'subreaper was not enabled'
            while time.monotonic() < end:
                for item in self.children():
                    assert time.monotonic() < end, 'cleanup deadline expired'
                    pid, key = item['pid'], (item['pid'], item['start_ticks'])
                    # No handler/thread reaps here. The unreaped direct-child
                    # identity prevents PID reuse between observation and kill.
                    info = os.waitid(os.P_PID, pid, os.WEXITED | os.WNOHANG | os.WNOWAIT)
                    if info is None and key not in signalled:
                        try:
                            os.kill(pid, signal.SIGKILL)
                        except ProcessLookupError:
                            assert os.waitid(os.P_PID, pid, os.WEXITED | os.WNOHANG | os.WNOWAIT) is not None
                        signalled.add(key)
                        result['live_children_killed'].append(item)
                while time.monotonic() < end:
                    try:
                        info = os.waitid(os.P_ALL, 0, os.WEXITED | os.WNOHANG | os.WNOWAIT)
                    except ChildProcessError:
                        result['observed_echild'] = True
                        break
                    if info is None:
                        break
                    item = self.identity(info.si_pid)
                    assert item['ppid'] == os.getpid()
                    pid, status = os.waitpid(info.si_pid, os.WNOHANG)
                    assert pid == info.si_pid
                    code = os.waitstatus_to_exitcode(status)
                    result['reaped'].append(dict(item, returncode=code))
                    assert len(result['reaped']) <= 16384, 'cleanup event bound exceeded'
                    if child is not None and pid == child.pid:
                        child.returncode = code
                if result['observed_echild']:
                    break
                time.sleep(min(0.01, max(0.0, end - time.monotonic())))
            result['remaining_direct_children'] = self.children()
            result['complete'] = bool(result['observed_echild'] and not result['remaining_direct_children']
                                      and time.monotonic() <= end)
        except BaseException as error:
            result['errors'].append(type(error).__name__ + ': ' + str(error))
        finally:
            result['elapsed_seconds'] = time.monotonic() - began
            result['complete'] = bool(result['complete'] and not result['errors']
                                      and result['elapsed_seconds'] <= 3.0)
            result['interrupted_signals'] = list(self.signals)
            result['external_operator_unit_cleanup_required'] = not result['complete']
            self.hold = not result['complete']
            self.cleaning = False
        return result


def run_owned_workflow_step(owner, command, *, cwd, env, stdout, stderr, deadline, row):
    child = None
    try:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise subprocess.TimeoutExpired(command, 0)
        child = subprocess.Popen(command, cwd=cwd, env=env, stdout=stdout, stderr=stderr,
                                 start_new_session=True)
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise subprocess.TimeoutExpired(command, 0)
        child.wait(timeout=remaining)
        assert time.monotonic() <= deadline, 'phase completed after the original deadline'
    except BaseException as error:
        row['timed_out'] = isinstance(error, subprocess.TimeoutExpired)
        row['process_error'] = type(error).__name__ + ': ' + str(error)
        raise
    finally:
        cleanup = owner.finish(child)
        row['process_ownership'] = cleanup
        row['exit_code'] = None if child is None else child.returncode
        if not cleanup['complete']:
            raise RuntimeError('owned descendant cleanup unconfirmed; operator unit cleanup required')
    assert not cleanup['live_children_killed'], 'phase leader exited with live descendants'
    assert child.returncode == 0, 'phase failed with exit %s' % child.returncode


def read_regular(path, maximum=4 * 1024 * 1024):
    requested = Path(path)
    resolved = requested.resolve(strict=True)
    fd = os.open(resolved, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK)
    with os.fdopen(fd, 'rb') as stream:
        first = os.fstat(stream.fileno())
        assert stat.S_ISREG(first.st_mode) and first.st_size <= maximum
        raw = stream.read(maximum + 1)
        last = os.fstat(stream.fileno())
    identity = lambda value: (value.st_dev, value.st_ino, value.st_mode, value.st_nlink,
                              value.st_uid, value.st_gid, value.st_size,
                              value.st_mtime_ns, value.st_ctime_ns)
    assert len(raw) == first.st_size and identity(first) == identity(last) == identity(resolved.lstat())
    assert requested.resolve(strict=True) == resolved
    return raw, {'requested': str(requested), 'resolved': str(resolved),
                 'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
                 'physical': list(identity(first))}


HEAD = '18fe607db5f0c0b0b1ff950c7115e5d15e282095'
TREE = 'd7a247203c0a9237d73e170483f6de5a1235ad39'
PARENT = '2586e821a936bb980fb884f3b0cab641f037eb0c'
SOURCE = Path('/home/qq/hia-audit-96e358051fdd-backend-final-F5-v1/source')
OUT = Path('/home/qq/hia-audit-96e358051fdd-backend-AI-native20-install-v2')
PLAN = Path('/home/qq/hia-audit-96e358051fdd-backend-AI-native20-tool-plan-v3/RESULT.json')
PLAN_PIN = (130071, '799af5e95bbfa51e15726850ec045e68fa2d120802fc5bf56586adee8cd4bc40')
READINESS = Path('/home/qq/hia-audit-96e358051fdd-backend-F5-native18-AI-readiness-v1/RESULT.json')
READINESS_PIN = (16665, '4ff42785d2298f701992527c52d3af902807cafe12ece002030dbb66b88e7523')
MAP_PIN = (2755863, '4c23c067b832854d15d17d33677ac0df11ebf64428c26ff6bfbe527534853caf')
COMMIT_PIN = (881, 'fb3e5500db92fe143716eff29b6dc08a82cab995ab4643332f800f5228c9999d')
VERSION = '1:20.1.8-2ubuntu8'
NAMES = ('libllvm20', 'libclang-cpp20', 'libclang-common-20-dev', 'llvm-20-linker-tools',
         'libclang1-20', 'clang-20', 'clang-tools-20', 'libclang-rt-20-dev',
         'llvm-20-runtime', 'llvm-20', 'llvm-20-tools', 'llvm-20-dev')
PACKAGES = [name + '=' + VERSION for name in NAMES]
ROOT_RESULT = 'ROOT-INSTALL-RESULT.json'
SYSTEM_PATH = '/usr/sbin:/usr/bin:/sbin:/bin'
RUST_BIN = '/home/qq/.rustup/toolchains/stable-x86_64-unknown-linux-gnu/bin'


def pin_bytes(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def remaining():
    value = deadline - time.monotonic()
    if value <= 0:
        raise TimeoutError('dependency preparation absolute deadline expired')
    return value


def strict_owner(value):
    return (value.get('complete') is True and value.get('observed_echild') is True
            and value.get('errors') == [] and value.get('interrupted_signals') == []
            and value.get('live_children_killed') == []
            and value.get('remaining_direct_children') == []
            and value.get('external_operator_unit_cleanup_required') is False)


def write_new(name, raw):
    assert re.fullmatch(r'[A-Za-z0-9._-]+', name)
    fd = os.open(OUT / name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o644)
    with os.fdopen(fd, 'wb') as stream:
        os.fchmod(stream.fileno(), 0o644)
        stream.write(raw)
    actual, identity = read_regular(OUT / name, 32 * 1024 * 1024)
    assert actual == raw
    return dict(pin_bytes(raw), file=name, uid=identity['physical'][4], mode=stat.S_IMODE(identity['physical'][2]))


def write_json(name, value):
    return write_new(name, (json.dumps(value, sort_keys=True, indent=2) + '\n').encode())


def command(label, argv, *, required=True, stop=None):
    remaining()
    assert re.fullmatch(r'[A-Za-z0-9-]+', label)
    row = {'label': label, 'argv': list(argv), 'timed_out': False, 'executing_uid': os.geteuid()}
    report['commands'].append(row)
    prefix = ('root' if os.geteuid() == 0 else 'user') + '-%03d-' % len(report['commands']) + label
    stdout_path, stderr_path = OUT / (prefix + '.stdout'), OUT / (prefix + '.stderr')
    stdout_fd = os.open(stdout_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o644)
    stderr_fd = os.open(stderr_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o644)
    failure = None
    with os.fdopen(stdout_fd, 'wb') as stdout, os.fdopen(stderr_fd, 'wb') as stderr:
        os.fchmod(stdout.fileno(), 0o644)
        os.fchmod(stderr.fileno(), 0o644)
        try:
            run_owned_workflow_step(owner, argv, cwd=OUT, env=env, stdout=stdout, stderr=stderr,
                                    deadline=min(deadline, stop) if stop is not None else deadline, row=row)
        except BaseException as error:
            failure = error
            row['exception'] = traceback.format_exc()
    streams = []
    for path in (stdout_path, stderr_path):
        raw, identity = read_regular(path, 32 * 1024 * 1024)
        row[path.suffix[1:] + '_file'] = dict(pin_bytes(raw), file=path.name,
                                            uid=identity['physical'][4], mode=stat.S_IMODE(identity['physical'][2]))
        streams.append(raw)
    if failure is not None and (required or owner.hold or owner.signals):
        raise RuntimeError('command failed: ' + label) from failure
    return row, streams[0], streams[1]


def fixed_json(path, expected):
    raw, identity = read_regular(path, 4 * 1024 * 1024)
    assert (len(raw), sha256(raw).hexdigest()) == expected
    return json.loads(raw), identity


def validate_plan(plan):
    assert plan['inspection_complete'] is True and plan['dependency_plan_complete'] is True
    assert plan['installation_simulation_completed'] is True and plan['software_installed'] is False
    assert plan['native18_launched'] is False and plan['apt_index_updated'] is False
    assert len(plan['package_metadata']) == 12
    by_name = {row['package']: row for row in plan['package_metadata']}
    assert set(by_name) == set(NAMES)
    assert sum(row['archive_bytes'] for row in by_name.values()) == 139622378
    for row in by_name.values():
        assert row['version'] == VERSION and row['architecture'] == 'amd64'
        assert row['package_origin'] == 'Ubuntu' and row['previous_version'] is None
        assert row['archive_downloaded'] is False
        assert re.fullmatch(r'[0-9a-f]{64}', row['archive_sha256'])
        assert len(row['exact_version_repository_origins']) == 1
        origin = row['exact_version_repository_origins'][0]
        assert origin['repository_uri'] == 'https://mirrors.ustc.edu.cn/ubuntu'
        assert origin['suite_component'] == 'resolute/universe' and origin['architecture'] == 'amd64'
    assert all(strict_owner(row['process_ownership']) for row in plan['observations'])
    assert strict_owner(plan['terminal_process_ownership'])
    return by_name


def solver_actions(raw):
    result = {'install': [], 'configure': [], 'remove': []}
    for line in raw.decode('utf-8', 'strict').splitlines():
        if line.startswith('Inst '):
            match = re.fullmatch(r'Inst ([A-Za-z0-9][A-Za-z0-9+.-]*(?::[A-Za-z0-9-]+)?) (?:\[([^\]]+)\] )?\((\S+) (.+)\)', line)
            assert match, line
            name, previous, version, origin = match.groups()
            result['install'].append({'package': name, 'previous_version': previous, 'version': version, 'origin': origin})
        elif line.startswith('Conf '):
            match = re.fullmatch(r'Conf ([A-Za-z0-9][A-Za-z0-9+.-]*(?::[A-Za-z0-9-]+)?) \((\S+) (.+)\)', line)
            assert match, line
            name, version, origin = match.groups()
            result['configure'].append({'package': name, 'version': version, 'origin': origin})
        elif line.startswith('Remv '):
            result['remove'].append(line)
    assert len(result['install']) == len(result['configure']) == 12 and not result['remove']
    assert {(row['package'], row['version']) for row in result['install']} == {(name, VERSION) for name in NAMES}
    assert {(row['package'], row['version']) for row in result['configure']} == {(name, VERSION) for name in NAMES}
    assert all(row['previous_version'] is None for row in result['install'])
    return result


def installed_packages(label):
    row, raw, _ = command(label, ['/usr/bin/dpkg-query', '-W', '-f=${Package}\t${Architecture}\t${Version}\t${Status}\n'])
    rows = {}
    for line in raw.decode('utf-8', 'strict').splitlines():
        name, architecture, version, status = line.split('\t')
        key = name + ':' + architecture
        assert key not in rows
        rows[key] = {'package': name, 'architecture': architecture, 'version': version, 'status': status}
    assert rows and len(rows) <= 32768
    report[label] = {'stream': row['stdout_file'], 'packages': rows}
    return rows


def package_difference(before, after):
    return {'new': {name: after[name] for name in sorted(set(after) - set(before))},
            'removed': {name: before[name] for name in sorted(set(before) - set(after))},
            'changed': {name: {'before': before[name], 'after': after[name]} for name in sorted(set(before) & set(after)) if before[name] != after[name]}}


def assert_exact_package_delta(before, after):
    difference = package_difference(before, after)
    assert not difference['removed'] and not difference['changed']
    assert set(difference['new']) == {name + ':amd64' for name in NAMES}
    assert all(row == {'package': name, 'architecture': 'amd64', 'version': VERSION, 'status': 'install ok installed'}
               for name in NAMES for row in [difference['new'][name + ':amd64']])
    return difference


def observe_existing_inputs(plan, readiness):
    expected = {}
    configs = [plan['os_release'], *plan['apt_sources'], plan['ubuntu_archive_keyring'],
               plan['ubuntu_archive_keyring_file'], plan['rustup_settings_default_only']['pin']]
    for item in configs:
        if item.get('exists', True):
            expected[item['requested']] = {'bytes': item['bytes'], 'sha256': item['sha256'], 'resolved': item['resolved']}
    for item in plan['existing_rust_paths'] + plan['existing_clang_paths']:
        if item.get('exists'):
            expected[item['requested']] = {'bytes': item['bytes'], 'sha256': item['sha256'], 'resolved': item['resolved']}
    for item in readiness['tools'].values():
        expected[item['command_path']] = {'bytes': item['bytes'], 'sha256': item['sha256'], 'resolved': item['resolved']}
    expected['/usr/bin/python3.14'] = {'bytes': 7477160, 'sha256': '52e0a13e60a981d8c4b6478be2ba5176f69da07948a056bf49cf6f077e30cb41', 'resolved': '/usr/bin/python3.14'}
    observed = {}
    for name, pin in sorted(expected.items()):
        remaining()
        raw, actual = read_regular(name, 512 * 1024 * 1024)
        assert all(actual[key] == value for key, value in pin.items()), name
        observed[name] = actual
    for name in ('/usr/bin/sudo', '/usr/bin/apt-get', '/usr/bin/apt-cache', '/usr/bin/dpkg-query', '/usr/bin/dpkg-deb', '/usr/bin/git'):
        remaining()
        raw, actual = read_regular(name, 64 * 1024 * 1024)
        assert actual['physical'][4] == 0 and not actual['physical'][2] & 0o022, name
        observed[name] = actual
    return observed


def alternatives():
    root = Path('/etc/alternatives')
    assert root.is_dir() and not root.is_symlink()
    result = {}
    entries = sorted(root.iterdir())
    assert len(entries) <= 4096
    for path in entries:
        value = path.lstat()
        item = {'mode': stat.S_IMODE(value.st_mode), 'uid': value.st_uid, 'gid': value.st_gid}
        if stat.S_ISLNK(value.st_mode):
            item.update(kind='symlink', target=os.readlink(path))
        else:
            assert stat.S_ISREG(value.st_mode)
            raw, _ = read_regular(path)
            item.update(kind='regular', **pin_bytes(raw))
        result[path.name] = item
    return result


def source_snapshot(label):
    prefix = ['/usr/bin/git', '--no-replace-objects', '-C', str(SOURCE)]
    _, head, _ = command(label + '-head', [*prefix, 'rev-parse', 'HEAD'])
    _, tree, _ = command(label + '-tree', [*prefix, 'rev-parse', 'HEAD^{tree}'])
    assert head.decode().strip() == HEAD and tree.decode().strip() == TREE
    _, commit, _ = command(label + '-commit', [*prefix, 'cat-file', 'commit', HEAD])
    assert (len(commit), sha256(commit).hexdigest()) == COMMIT_PIN
    assert sha1(b'commit ' + str(len(commit)).encode() + b'\0' + commit).hexdigest() == HEAD
    header = commit.split(b'\n\n', 1)[0].splitlines()
    assert [line[7:].decode() for line in header if line.startswith(b'parent ')] == [PARENT]
    assert [line[5:].decode() for line in header if line.startswith(b'tree ')] == [TREE]
    _, listing, _ = command(label + '-ls-tree', [*prefix, 'ls-tree', '-r', '-z', HEAD])
    _, staged, _ = command(label + '-stage', [*prefix, 'ls-files', '--stage', '-z'])
    tree_entries, rows = {}, []
    for record in listing.split(b'\0'):
        if not record:
            continue
        meta, name = record.split(b'\t', 1)
        mode, kind, blob = meta.decode().split()
        name = name.decode('utf-8', 'strict')
        assert mode in ('100644', '100755') and kind == 'blob' and name not in tree_entries
        assert not name.startswith('/') and '..' not in Path(name).parts
        tree_entries[name] = (mode, blob)
        remaining()
        path = SOURCE / name
        raw, identity = read_regular(path, 512 * 1024 * 1024)
        assert identity['resolved'] == str(path) and identity['physical'][3] == 1
        actual_mode = stat.S_IMODE(identity['physical'][2])
        assert actual_mode == (0o755 if mode == '100755' else 0o644), name
        assert sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest() == blob, name
        rows.append({'path': name, 'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
                     'git_blob': blob, 'git_mode': mode, 'mode': actual_mode})
    stage_entries = {}
    for record in staged.split(b'\0'):
        if not record:
            continue
        meta, name = record.split(b'\t', 1)
        mode, blob, stage = meta.decode().split()
        name = name.decode('utf-8', 'strict')
        assert stage == '0' and name not in stage_entries
        stage_entries[name] = (mode, blob)
    assert stage_entries == tree_entries
    rows.sort(key=lambda row: row['path'])
    assert len(rows) == 9324 and sum(row['bytes'] for row in rows) == 600353343
    value = {'head': HEAD, 'tree': TREE, 'files': rows}
    raw = (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()
    assert (len(raw), sha256(raw).hexdigest()) == MAP_PIN
    index, index_identity = read_regular(SOURCE / '.git/index', 16 * 1024 * 1024)
    assert index.startswith(b'DIRC') and sha1(index[:-20]).digest() == index[-20:]
    return {'map': write_new(label + '.json', raw), 'commit': write_new(label + '.commit', commit),
            'staged': write_new(label + '.staged', staged), 'index': write_new(label + '.index', index),
            'index_identity': index_identity, 'files': 9324, 'file_bytes': 600353343}


def root_install(plan):
    assert os.getuid() == os.geteuid() == 0
    out_stat = OUT.lstat()
    assert stat.S_ISDIR(out_stat.st_mode) and not OUT.is_symlink()
    assert out_stat.st_uid == 1000 and stat.S_IMODE(out_stat.st_mode) == 0o700
    assert OUT.resolve(strict=True) == OUT
    write_json('ROOT-STARTED.json', {'uid': os.getuid(), 'pid': os.getpid(), 'identity': WorkflowProcessOwner.identity(os.getpid()),
                                   'fixed_script_sha256': args.expected_script_sha256,
                                   'deadline_monotonic': deadline, 'allowed_packages': PACKAGES})
    metadata = validate_plan(plan)
    cache_options = ['-o', 'Dir::Cache::pkgcache=', '-o', 'Dir::Cache::srcpkgcache=']
    before = installed_packages('root-packages-before')
    assert not {name + ':amd64' for name in NAMES}.intersection(before), 'a planned new package appeared before the authorized mutation'
    _, audit_before, _ = command('dpkg-audit-before', ['/usr/bin/dpkg', '--audit'])
    assert audit_before == b''
    _, raw, _ = command('root-simulate', ['/usr/bin/apt-get', '--simulate', '--no-remove', '--no-upgrade',
                                        '-o', 'Debug::NoLocking=1', *cache_options, 'install', *PACKAGES])
    report['solver_actions'] = solver_actions(raw)
    for index, name in enumerate(NAMES):
        expected = metadata[name]
        _, raw, _ = command('root-metadata-%02d' % index,
                            ['/usr/bin/apt-cache', *cache_options, 'show', '--no-all-versions', name + '=' + VERSION])
        assert pin_bytes(raw) == expected['metadata_stream_pin'], name
        _, raw, _ = command('root-policy-%02d' % index, ['/usr/bin/apt-cache', *cache_options, 'policy', name])
        assert pin_bytes(raw) == expected['policy_stream_pin'], name
    report['exact_cache_and_solver_revalidated'] = True
    cache = OUT / 'verified-archives'
    cache.mkdir(mode=0o755, exist_ok=False)
    apt_options = ['-o', 'Dir::Cache::archives=' + str(cache) + '/', '-o', 'DPkg::Lock::Timeout=30',
                   '-o', 'Acquire::Retries=0', '-o', 'Acquire::http::Timeout=30', '-o', 'Acquire::https::Timeout=30',
                   '-o', 'Dir::Cache::pkgcache=', '-o', 'Dir::Cache::srcpkgcache=',
                   '-o', 'APT::Keep-Downloaded-Packages=true', '-o', 'Binary::apt-get::APT::Keep-Downloaded-Packages=true']
    download, _, _ = command('download-fixed-twelve', ['/usr/bin/apt-get', '--download-only', '--assume-yes',
                                                      '--no-remove', '--no-upgrade', *apt_options, 'install', *PACKAGES],
                             stop=deadline - 60)
    report['download_phase'] = download
    archives = sorted(cache.glob('*.deb'))
    assert len(archives) == 12
    verified = {}
    for index, path in enumerate(archives):
        remaining()
        raw, identity = read_regular(path, 256 * 1024 * 1024)
        assert identity['physical'][3] == 1 and identity['resolved'] == str(path)
        row, fields_raw, _ = command('archive-identity-%02d' % index,
                                     ['/usr/bin/dpkg-deb', '--field', str(path), 'Package', 'Version', 'Architecture'])
        fields = {}
        for line in fields_raw.decode('utf-8', 'strict').splitlines():
            key, separator, value = line.partition(':')
            assert separator and key not in fields
            fields[key] = value.strip()
        assert set(fields) == {'Package', 'Version', 'Architecture'}
        name = fields['Package']
        assert name in metadata and name not in verified
        expected = metadata[name]
        assert fields['Version'] == VERSION and fields['Architecture'] == 'amd64'
        assert len(raw) == expected['archive_bytes'] and sha256(raw).hexdigest() == expected['archive_sha256']
        verified[name] = {'archive_path': str(path), **pin_bytes(raw), 'physical': identity,
                          'control': fields, 'control_stream': row['stdout_file']}
    assert set(verified) == set(NAMES)
    report['verified_archives'] = verified
    report['installation_invocation_attempted'] = True
    install, _, _ = command('install-fixed-verified-twelve', ['/usr/bin/apt-get', '--no-download', '--assume-yes',
                                                            '--no-remove', '--no-upgrade', *apt_options, 'install', *PACKAGES],
                            required=False, stop=deadline - 30)
    report['install_phase'] = install
    after = installed_packages('root-packages-after')
    report['package_difference'] = package_difference(before, after)
    assert install['exit_code'] == 0 and strict_owner(install['process_ownership'])
    report['exact_new_package_difference'] = assert_exact_package_delta(before, after)
    _, audit, _ = command('dpkg-audit', ['/usr/bin/dpkg', '--audit'])
    assert audit == b''
    for name, old in verified.items():
        raw, current = read_regular(old['archive_path'], 256 * 1024 * 1024)
        assert pin_bytes(raw) == {'bytes': old['bytes'], 'sha256': old['sha256']}
        assert current == old['physical']
    report['all_verified_archives_retained_unchanged'] = True
    report['root_install_protocol_complete'] = True


def user_outer(plan, readiness):
    assert os.getuid() == os.geteuid() == 1000
    validate_plan(plan)
    report['source_before'] = source_snapshot('SOURCE-before')
    report['existing_inputs_before'] = observe_existing_inputs(plan, readiness)
    report['alternatives_before'] = alternatives()
    before = installed_packages('user-packages-before')
    assert not {name + ':amd64' for name in NAMES}.intersection(before)
    left = remaining()
    assert left > 120
    root_deadline = time.monotonic() + min(720.0, left - 90.0)
    report['privileged_invocation_attempted'] = True
    row, _, _ = command('privileged-fixed-installer', ['/usr/bin/sudo', '-n', '--', '/usr/bin/python3', '-I', '-B',
                                                     str(own_path), '--root-install', '--root-deadline', repr(root_deadline),
                                                     '--expected-script-sha256', args.expected_script_sha256],
                         required=False, stop=deadline - 60)
    report['privileged_invocation'] = row
    root_raw, root_identity = read_regular(OUT / ROOT_RESULT, 16 * 1024 * 1024)
    root_report = json.loads(root_raw)
    report['root_report'] = dict(pin_bytes(root_raw), file=ROOT_RESULT, uid=root_identity['physical'][4])
    assert root_identity['physical'][4] == 0 and stat.S_IMODE(root_identity['physical'][2]) == 0o644
    assert root_report['uid'] == root_report['euid'] == 0
    assert root_report['script_sha256'] == args.expected_script_sha256
    assert root_report['passed'] is True and root_report['root_install_protocol_complete'] is True
    assert root_report['elapsed_seconds'] <= 720 and root_report['all_actual_owners_strict_complete'] is True
    assert row['exit_code'] == 0 and strict_owner(row['process_ownership'])
    report['root_install_accepted'] = True


parser = argparse.ArgumentParser()
parser.add_argument('--expected-script-sha256', required=True)
parser.add_argument('--root-install', action='store_true')
parser.add_argument('--root-deadline', type=float)
args = parser.parse_args()
assert sys.flags.isolated == 1 and sys.flags.optimize == 0 and sys.dont_write_bytecode
os.umask(0o022)
started = time.monotonic()
deadline = (args.root_deadline if args.root_install else started + 900.0)
if args.root_install:
    assert os.getuid() == os.geteuid() == 0 and args.root_deadline is not None
    assert 0 < deadline - started <= 720.0
else:
    assert os.getuid() == os.geteuid() == 1000 and args.root_deadline is None
    OUT.mkdir(mode=0o700, exist_ok=False)
own_path = Path(__file__).resolve(strict=True)
own_raw, own_identity = read_regular(own_path)
assert sha256(own_raw).hexdigest() == args.expected_script_sha256
plan, plan_identity = fixed_json(PLAN, PLAN_PIN)
readiness, readiness_identity = fixed_json(READINESS, READINESS_PIN)
env = {'PATH': SYSTEM_PATH, 'LC_ALL': 'C', 'LANG': 'C', 'DEBIAN_FRONTEND': 'noninteractive',
       'PYTHONDONTWRITEBYTECODE': '1', 'GIT_OPTIONAL_LOCKS': '0', 'GIT_NO_LAZY_FETCH': '1',
       'GIT_TERMINAL_PROMPT': '0', 'GIT_CONFIG_NOSYSTEM': '1', 'GIT_CONFIG_GLOBAL': '/dev/null'}
report = {'schema': 'hepta.audit.AI-native20-fixed-package-install.v1', 'uid': os.getuid(), 'euid': os.geteuid(),
          'role': 'privileged-exact-installer' if args.root_install else 'ordinary-source-sealing-owner',
          'script_sha256': args.expected_script_sha256, 'plan_pin': {'bytes': PLAN_PIN[0], 'sha256': PLAN_PIN[1]},
          'readiness_pin': {'bytes': READINESS_PIN[0], 'sha256': READINESS_PIN[1]}, 'allowed_packages': PACKAGES,
          'new_outer_budget_seconds': 900, 'new_root_budget_seconds': 720, 'original_native18_executed': False,
          'original_native18_budgets_modified': False, 'repositories_changed_by_this_script': False,
          'apt_update_invoked': False, 'manual_alternatives_command_invoked': False,
          'global_rust_path_or_default_changed': False, 'future_task_only_rust_bin': RUST_BIN,
          'ordinary_owner_claims_ability_to_kill_root_children': False,
          'automatic_retry_or_rollback': False, 'commands': [], 'errors': [], 'passed': False,
          'installation_invocation_attempted': False, 'root_install_protocol_complete': False}
owner = None
try:
    owner = WorkflowProcessOwner()
    if args.root_install:
        root_install(plan)
    else:
        user_outer(plan, readiness)
except BaseException:
    report['errors'].append(traceback.format_exc())
finally:
    # These are actual new post-attempt observations; they never backfill a failed earlier attempt.
    if owner is not None and not owner.hold and not owner.signals:
        if args.root_install:
            if 'root-packages-after' not in report:
                try:
                    after = installed_packages('root-packages-post-attempt')
                    if 'root-packages-before' in report:
                        report['partial_failure_package_difference'] = package_difference(report['root-packages-before']['packages'], after)
                except BaseException:
                    report['errors'].append('root post-attempt package observation: ' + traceback.format_exc())
        else:
            for label, operation in [('source_after', lambda: source_snapshot('SOURCE-after')),
                                     ('existing_inputs_after', lambda: observe_existing_inputs(plan, readiness)),
                                     ('alternatives_after', alternatives),
                                     ('user_packages_after', lambda: installed_packages('user-packages-after'))]:
                try:
                    report[label] = operation()
                except BaseException:
                    report['errors'].append(label + ': ' + traceback.format_exc())
            try:
                assert report['source_before']['map']['sha256'] == report['source_after']['map']['sha256'] == MAP_PIN[1]
                for key in ('commit', 'index', 'staged'):
                    assert all(report['source_before'][key][part] == report['source_after'][key][part] for part in ('bytes', 'sha256'))
                assert report['source_before']['index_identity'] == report['source_after']['index_identity']
                assert report['existing_inputs_before'] == report['existing_inputs_after']
                assert report['alternatives_before'] == report['alternatives_after']
                report['exact_package_difference'] = assert_exact_package_delta(report['user-packages-before']['packages'], report['user_packages_after'])
                report['source_and_existing_environment_unchanged'] = True
            except BaseException:
                report['errors'].append('complete post-attempt acceptance: ' + traceback.format_exc())
    else:
        report['post_attempt_observation_unavailable_due_to_owner_or_signal'] = True
    try:
        assert read_regular(own_path) == (own_raw, own_identity)
        assert fixed_json(PLAN, PLAN_PIN)[1] == plan_identity
        assert fixed_json(READINESS, READINESS_PIN)[1] == readiness_identity
        report['fixed_author_inputs_unchanged'] = True
    except BaseException:
        report['errors'].append('fixed author inputs: ' + traceback.format_exc())
    report['terminal_process_ownership'] = owner.finish() if owner else {'complete': False, 'observed_echild': False}
    owners = [row.get('process_ownership', {}) for row in report['commands']] + [report['terminal_process_ownership']]
    report['all_actual_owners_strict_complete'] = bool(owners and all(strict_owner(value) for value in owners))
    report['elapsed_seconds'] = time.monotonic() - started
    permitted = 720 if args.root_install else 900
    report['passed'] = bool(not report['errors'] and report['all_actual_owners_strict_complete']
                            and report['elapsed_seconds'] <= permitted and report.get('fixed_author_inputs_unchanged')
                            and (report['root_install_protocol_complete'] if args.root_install else
                                 report.get('root_install_accepted') and report.get('source_and_existing_environment_unchanged')))
    report['partial_failure_possible'] = bool(report.get('installation_invocation_attempted') and not report['passed']) if args.root_install else bool(not report['passed'] and report.get('privileged_invocation_attempted'))
    final = write_json(ROOT_RESULT if args.root_install else 'RESULT.json', report)
    print(json.dumps({'passed': report['passed'], 'role': report['role'], 'result': final,
                      'output': str(OUT), 'original_native18_executed': False}), flush=True)
raise SystemExit(0 if report['passed'] else 1)
