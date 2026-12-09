from pathlib import Path
from hashlib import sha256, sha1
from types import SimpleNamespace
import ctypes, json, os, re, signal, stat, subprocess, sys, time, traceback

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


def remaining_seconds():
    value = deadline - time.monotonic()
    if value <= 0:
        raise TimeoutError('original overall workflow budget expired')
    return value


def pin(path):
    b = path.read_bytes()
    return {'bytes': len(b), 'sha256': sha256(b).hexdigest()}


def git(*args):
    return subprocess.check_output(['/usr/bin/git', '--no-replace-objects', '-C', str(src), *args],
                                   env=env, timeout=remaining_seconds())


def capture(label):
    assert git('rev-parse', 'HEAD').decode().strip() == a.head
    assert git('rev-parse', 'HEAD^{tree}').decode().strip() == a.tree
    assert git('write-tree').decode().strip() == a.tree
    assert git('status', '--porcelain=v1') == b'', 'source checkout is not clean'
    rows = []
    for entry in git('ls-tree', '-r', '-z', a.head).split(b'\0'):
        if not entry:
            continue
        meta, name = entry.split(b'\t', 1)
        mode, kind, blob = meta.decode().split()
        name = name.decode('utf-8', 'strict')
        assert mode in ('100644', '100755') and kind == 'blob'
        remaining_seconds()
        q = src / name
        fd = os.open(q, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK)
        with os.fdopen(fd, 'rb') as stream:
            first = os.fstat(stream.fileno())
            assert stat.S_ISREG(first.st_mode) and first.st_nlink == 1
            raw = stream.read()
            last = os.fstat(stream.fileno())
        physical = q.lstat()
        identity = lambda s: (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns)
        assert identity(first) == identity(last) == identity(physical), name
        assert stat.S_IMODE(first.st_mode) == (0o755 if mode == '100755' else 0o644), name
        assert sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest() == blob, name
        rows.append({'path': name, 'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
                     'git_blob': blob, 'git_mode': mode, 'mode': stat.S_IMODE(first.st_mode)})
    rows.sort(key=lambda row: row['path'])
    assert len(rows) == len({row['path'] for row in rows}) and rows
    value = {'head': a.head, 'tree': a.tree, 'files': rows}
    path = out / (label + '.json')
    path.write_text(json.dumps(value, sort_keys=True, indent=2) + '\n')
    return value, dict(pin(path), files=len(rows), file_bytes=sum(x['bytes'] for x in rows))


def bounded():
    if time.monotonic()>DEADLINE:raise TimeoutError('diagnostic observer deadline')


def read(path):
    bounded();p=Path(path);a=p.lstat();assert stat.S_ISREG(a.st_mode)
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        b=os.fstat(fd);assert (a.st_dev,a.st_ino,a.st_mode,a.st_size,a.st_mtime_ns,a.st_ctime_ns)==(b.st_dev,b.st_ino,b.st_mode,b.st_size,b.st_mtime_ns,b.st_ctime_ns)
        pieces=[]
        while True:
            bounded();part=os.read(fd,1024*1024)
            if not part:break
            pieces.append(part)
        raw=b''.join(pieces);c=os.fstat(fd);d=p.lstat()
        ids=lambda x:(x.st_dev,x.st_ino,x.st_mode,x.st_size,x.st_mtime_ns,x.st_ctime_ns)
        assert ids(b)==ids(c)==ids(d) and len(raw)==b.st_size
        return raw,{'bytes':len(raw),'sha256':sha256(raw).hexdigest(),'mode':stat.S_IMODE(b.st_mode),'git_blob':sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
    finally:os.close(fd)


def snapshot_release():
    result={}
    for p in sorted(RELEASE.iterdir()):result[p.name]=read(p)[1]
    return result


def resource_observation():
    return {'observed_at_unix':time.time(),'scope':'At this diagnostic only, not at the original failure',
      'io_pressure':Path('/proc/pressure/io').read_text(),'cpu_pressure':Path('/proc/pressure/cpu').read_text(),
      'memory_pressure':Path('/proc/pressure/memory').read_text()}

SOURCE = Path('/home/qian-qi/hia-audit-96e358051fdd-backend-final-F5-source-controls-v1/source')
BASE = Path('/home/qian-qi/hia-audit-96e358051fdd-backend-F5-native18-v2')
OUT = Path('/home/qian-qi/hia-audit-96e358051fdd-backend-F5-store10-syscall-diagnostic-v1')
PYTHON = Path('/home/qian-qi/hia-audit-96e358051fdd-backend-F2-native-private-preparation-v1/venv/bin/python')
PACKAGE = BASE / 'tmp/agent-store-package'
RELEASE = PACKAGE / 'reinstalled/55cb5a572d7bbe2c1c7e9802e49145a445c4daba8408aaeb3d409d3b28dfe6b6'
EXPECTED = Path('/home/qian-qi/hia-audit-96e358051fdd-backend-F5-native18-v2-originals-v1/DATA-RESULT.json')
HEAD = '18fe607db5f0c0b0b1ff950c7115e5d15e282095'
TREE = 'd7a247203c0a9237d73e170483f6de5a1235ad39'
PARENT = '2586e821a936bb980fb884f3b0cab641f037eb0c'
SOURCE_MAP_SHA = '4c23c067b832854d15d17d33677ac0df11ebf64428c26ff6bfbe527534853caf'
PRODUCT_METHODS = [
    '__main__.NativeStoreArgv.test_direct_migration_batch',
    '__main__.NativeStoreArgv.test_direct_native_cli',
    '__main__.NativeStoreArgv.test_initializer_refuses_existing_names_without_creating_a_stage',
    '__main__.InstalledAgentStore.test_typed_records_never_dispatch_sql_operations',
    '__main__.InstalledAgentStore.test_public_tools_with_no_sqlite_connection',
    '__main__.InstalledAgentStore.test_public_worker_reopens_native_state_with_exact_replay',
    '__main__.InstalledAgentStore.test_public_worker_rejects_ambient_native_selection',
    '__main__.InstalledAgentStore.test_fresh_initialization_is_serialized_and_never_replaces_prior_data',
    '__main__.InstalledAgentStore.test_connection_cannot_move_to_replacement_namespace',
    '__main__.InstalledAgentStore.test_public_worker_accepts_store_via_existing_helper_profile',
]
MANIFESTS = [
    ('core-verified-decoder/manifest.json', 371, '3aa99b824d3e167940cf0d8bf33b1de2a702291b4d9438113399780353469dd9',
     'safe-core-x64-decode.image.bin', 'a1ddb092f21bf50cdd91a1edb21db16f9a3b602d37091f3e96186422119db2a3'),
    ('core-verified-cnf/manifest.json', 337, 'd4d65b6b5387904fff573a2a78193551eb50439984654a19a6d123499b1c808d',
     'cnf.image.bin', 'c08b868f02f1a8d679c06942bb720815328eb7bf12f835c927f081712f7f984a'),
    ('worker-request/worker-request/manifest.json', 359, 'f8215a0935dda7ef66611d1a33b89fcfd524a3c00e92e94be843e0307af78892',
     'worker-request.image.bin', '79cae843c3fa7080805b283be88eacaa9ef3cd735614aaa5cbfc6b31a9ec3997'),
]
OUT.mkdir(mode=0o700, exist_ok=False)
os.umask(0o022)
started = time.monotonic()
deadline = started + 300.0
DEADLINE = deadline
src, out, py = SOURCE, OUT, PYTHON
a = SimpleNamespace(head=HEAD, tree=TREE)
env = dict(os.environ, PATH=str(py.parent) + os.pathsep + os.environ['PATH'],
           TMPDIR=str(BASE / 'tmp'), RUNNER_TEMP=str(BASE / 'tmp'), GITHUB_WORKSPACE=str(src),
           PYTHONDONTWRITEBYTECODE='1', PIP_DISABLE_PIP_VERSION_CHECK='1',
           GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0')
removed_environment_keys = []
for key in tuple(env):
    if key in ('GITHUB_RUN_ID', 'GITHUB_RUN_ATTEMPT', 'GITHUB_ACTIONS', 'PYTHONPATH', 'PYTHONHOME', 'PYTHONOPTIMIZE') or key.startswith(('HEPTA_HIA_', 'HIA_')):
        removed_environment_keys.append(key)
        env.pop(key)
env.update(CLANG='/usr/bin/clang-20', HEPTA_CLANG='/usr/bin/clang-20',
           CARGO_TARGET_DIR=str(src.parent / 'rust-target'))
env.update(HEPTA_HIA_SAFE_CORE_X64_DECODE_MANIFEST=str(BASE / 'tmp/core-verified-decoder/manifest.json'),
           HEPTA_HIA_CNF_MANIFEST=str(BASE / 'tmp/core-verified-cnf/manifest.json'))
(out / 'diagnostic.env').write_bytes(b'')
env['GITHUB_ENV'] = str(out / 'diagnostic.env')
report = {
    'schema': 'hepta.audit.same-release-store10-syscall-diagnostic.v1',
    'passed': False, 'observation_complete': False,
    'scope': 'One instrumented original Store10 command on the exact F5 source and the v2 installed 101 products; no rebuilding, test edits or timeout changes',
    'original_native18_job': '1a2588bfc89-e37d-1f402',
    'original_native18_request_digest': '60bc0d27b9063d9030556d94ce3f57a73fdeecf62ad9b7b230783a82e5daa7d4',
    'original_native18_failure_replaced': False, 'original_native18_qualified': False,
    'new_source_version_created': False, 'root_cause_proven': False,
    'whole_native_stack_qualified': False, 'github_actions_execution': False,
    'source_head': HEAD, 'source_tree': TREE, 'source_parent': PARENT,
    'source': str(src), 'installed_release': str(RELEASE), 'test_root': str(PACKAGE),
    'operator_component_budget_seconds': 300,
    'operator_component_budget_is_original_native_step_budget': False,
    'original_stage05_explicit_step_budget_seconds': None,
    'original_native_job_shared_budget_seconds': 21600,
    'original_per_call_limits_seconds': [3, 3, 90, 15, 15, 15],
    'expected_unique_methods': PRODUCT_METHODS,
    'removed_environment_keys': sorted(removed_environment_keys),
    'inherited_original_stage03_manifest_selectors': {
        k: v for k, v in env.items() if k.startswith('HEPTA_HIA_') and k.endswith('_MANIFEST')},
    'environment_metadata_only_difference': 'A new empty GITHUB_ENV file; original native18 step-05.env is not written',
    'selected_tool_paths': {k: env[k] for k in ('CLANG', 'HEPTA_CLANG', 'CARGO_TARGET_DIR')},
    'source_seal_scope': 'Complete bytes/modes/Git blobs, HEAD/index tree and raw commit; not cross-time inode or raw index byte identity',
    'product_seal_scope': 'Complete 101-file bytes/modes with identity retained during each read; not cross-time inode identity',
    'resource_observation_scope': 'Only this diagnostic start/end PSI; no historical cause inferred',
    'automatic_retries': 0,
    'product_qualification': False,
    'instrumented_execution': True,
    'instrumentation_cost_not_removed_from_original_limits': True,
    'instrumentation_scope': 'One strace -f timing log; file/process/sync/lock/wait and raw read/write syscalls. No read/write buffers or exec argument arrays are decoded.',
    'instrumented_pass_cannot_replace_original_native18_failures': True,
}

def write_new(name, value):
    raw = value if isinstance(value, bytes) else (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()
    with (out / name).open('xb') as stream:
        stream.write(raw)
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}

def strict_owner(value):
    return bool(value and value.get('complete') is True and value.get('observed_echild') is True
                and value.get('errors') == [] and value.get('live_children_killed') == []
                and value.get('remaining_direct_children') == []
                and value.get('external_operator_unit_cleanup_required') is False)

owner = None
before = products_before = None
extra_inputs = {}
row = {'timed_out': False, 'status': 'NOT_EXECUTED'}
report['store10'] = row
try:
    owner = WorkflowProcessOwner()
    assert sys.version_info[:3] == (3, 14, 10)
    assert Path(sys.executable) == py
    report['python_identity'] = {'version': sys.version, 'executable': sys.executable, 'prefix': sys.prefix}
    import importlib.metadata
    report['fixed_dependencies'] = {n: importlib.metadata.version(n) for n in ('jsonschema', 'setuptools', 'wheel', 'z3-solver')}
    assert report['fixed_dependencies'] == {'jsonschema': '4.26.0', 'setuptools': '78.1.1', 'wheel': '0.46.3', 'z3-solver': '4.15.4.0'}
    report['operator_host'] = {'uname': list(os.uname()), 'cpu_affinity': sorted(os.sched_getaffinity(0)), 'umask': '0022'}
    assert os.uname().sysname == 'Linux' and os.uname().machine == 'x86_64'
    before, bp = capture('INPUTS-before')
    assert bp['files'] == 9324 and bp['file_bytes'] == 600353343 and bp['sha256'] == SOURCE_MAP_SHA
    report['source_before'] = bp
    raw_commit = git('cat-file', 'commit', HEAD)
    assert len(raw_commit) == 881 and sha256(raw_commit).hexdigest() == 'fb3e5500db92fe143716eff29b6dc08a82cab995ab4643332f800f5228c9999d'
    assert sha1(b'commit ' + str(len(raw_commit)).encode() + b'\0' + raw_commit).hexdigest() == HEAD
    assert [x[7:].decode() for x in raw_commit.split(b'\n\n', 1)[0].splitlines() if x.startswith(b'parent ')] == [PARENT]
    report['raw_commit'] = write_new('COMMIT.raw', raw_commit)
    raw, data_pin = read(EXPECTED)
    assert data_pin['bytes'] == 34722 and data_pin['sha256'] == '37f35d8d0b3b5a32dc66eb4bb28b6d159bfbc5e9e88e28dfc47875a3b7789ae8'
    extra_inputs[str(EXPECTED)] = data_pin
    data_capture = json.loads(raw)
    assert data_capture['passed_data_capture'] is True and data_capture['product_execution'] is False
    assert data_capture['original_job'] == report['original_native18_job']
    assert data_capture['original_request_digest'] == report['original_native18_request_digest']
    assert data_capture['release']['path'] == str(RELEASE)
    tool_raw, tool_pin = read('/usr/bin/strace')
    assert tool_pin['bytes'] == 2370264 and tool_pin['sha256'] == 'f47342683309e807bca57d6d89b82f94a9b39aa614e9c28c2b67cefbc35eee58'
    extra_inputs['/usr/bin/strace'] = tool_pin
    report['strace_tool'] = tool_pin
    expected = json.loads(raw)['release']['files']
    assert len(expected) == 101 and sum(v['bytes'] for v in expected.values()) == 83983447
    products_before = snapshot_release()
    assert products_before == expected
    report['products_before'] = write_new('PRODUCTS-before.json', products_before)
    for relative, length, digest, image_name, image_sha in MANIFESTS:
        path = BASE / 'tmp' / relative
        raw, entry = read(path)
        assert entry['bytes'] == length and entry['sha256'] == digest
        value = json.loads(raw)
        assert value['image_path'] == image_name and value['image_sha256'] == image_sha
        assert value['compiler_sha256'] == '0cd520f5960a879313d4f93c760b00db5ca73988d41b30b1cc4ee8c66014dad2'
        extra_inputs[str(path)] = entry
        image_path = path.parent / image_name
        _, image_pin = read(image_path)
        assert image_pin['sha256'] == image_sha
        extra_inputs[str(image_path)] = image_pin
    raw, test_pin = read(src / 'tests/test_hia_agent_store_runtime.py')
    assert test_pin['bytes'] == 36291 and test_pin['sha256'] == 'b42e9d16c3f9bad68024451948e8b3bc25a6ad4febbdccfcccb9f58f800dc6d1'
    report['test_source'] = test_pin
    raw, original_pin = read(BASE / 'RESULT.json')
    assert original_pin['bytes'] == 37178 and original_pin['sha256'] == '242af8aa100edb2602c8d14f34a8bae6c8cba21cae28ce3b84c25375792a0cd9'
    assert json.loads(raw)['passed'] is False
    extra_inputs[str(BASE / 'RESULT.json')] = original_pin
    original_script, script_pin = read(BASE / 'step-05.sh')
    assert script_pin['bytes'] == 24234 and script_pin['sha256'] == 'c894cf232627917780cf0806a399907b0d822f70a8523f3bd319e23dc7b35169'
    extra_inputs[str(BASE / 'step-05.sh')] = script_pin
    lines = original_script.decode().splitlines(keepends=True)
    matches = [i for i, line in enumerate(lines) if line.startswith('python -B -m tests.test_hia_agent_store_runtime ') ]
    assert len(matches) == 1
    begin = matches[0]
    end = begin
    while lines[end].rstrip('\n').endswith('\\'):
        end += 1
    block = ''.join(lines[begin:end + 1])
    assert block.count('python -B -m tests.test_hia_agent_store_runtime') == 1 and block.count('--worker-request-manifest') == 1
    report['original_store_block'] = write_new('original-store-command.sh', block.encode())
    shell = 'package=' + str(PACKAGE) + '\ninstalled=' + str(RELEASE) + '\n' + block
    report['diagnostic_shell'] = write_new('store10.sh', shell.encode())
    report['extra_inputs_before'] = write_new('EXTRA-INPUTS-before.json', extra_inputs)
    original_command = ['/bin/bash', '--noprofile', '--norc', '-e', '-o', 'pipefail', str(out / 'store10.sh')]
    trace = out / 'store10.strace'
    assert not trace.exists()
    trace_calls = '%process,%file,fsync,fdatasync,flock,futex,poll,ppoll,select,pselect6,epoll_wait,epoll_pwait,epoll_pwait2,read,readv,pread64,write,writev,pwrite64'
    raw_calls = 'execve,execveat,read,readv,pread64,write,writev,pwrite64'
    command = ['/usr/bin/strace', '-f', '-ttt', '-T', '-s', '256',
        '-e', 'trace=' + trace_calls, '-e', 'raw=' + raw_calls,
        '-o', str(trace), *original_command]
    report['original_command_without_instrumentation'] = original_command
    report['trace_selection'] = {'trace': trace_calls, 'raw': raw_calls, 'path': str(trace)}
    report['command'] = command
    report['command_environment'] = {k: env[k] for k in ('PATH', 'TMPDIR', 'RUNNER_TEMP', 'GITHUB_WORKSPACE', 'GITHUB_ENV', 'CLANG', 'HEPTA_CLANG', 'CARGO_TARGET_DIR', 'HEPTA_HIA_SAFE_CORE_X64_DECODE_MANIFEST', 'HEPTA_HIA_CNF_MANIFEST')}
    write_new('COMMAND.json', {'argv': command, 'cwd': str(src), 'environment': report['command_environment'], 'umask': '0022', 'original_command_bytes': report['original_store_block'], 'new_component_deadline_seconds': 300})
    report['resource_before'] = resource_observation()
    row.update(status='RUNNING', started_after_seconds=time.monotonic() - started, timeout_seconds=remaining_seconds())
    print(json.dumps({'phase': 'original Store10', 'state': 'started', 'original_native18_failure_replaced': False}), flush=True)
    call_started = time.monotonic()
    try:
        with (out / 'store10.stdout').open('xb') as stdout, (out / 'store10.stderr').open('xb') as stderr:
            run_owned_workflow_step(owner, command, cwd=src, env=env, stdout=stdout, stderr=stderr, deadline=deadline, row=row)
        remaining_seconds()
        row['status'] = 'PASSED'
    except BaseException:
        row['status'] = 'FAILED'
        row['error'] = traceback.format_exc()
    finally:
        row['elapsed_seconds'] = time.monotonic() - call_started
        report['resource_after'] = resource_observation()
    stderr = (out / 'store10.stderr').read_text()
    entries = re.findall(r'^test_[^\n ]+ \((__main__\.(?:NativeStoreArgv|InstalledAgentStore)\.[^)]+)\) \.\.\.([^\n]*)$', stderr, re.MULTILINE)
    summaries = re.findall(r'^Ran (\d+) tests in ([0-9.]+)s$', stderr, re.MULTILINE)
    report['method_records'] = [{'id': name, 'terminal_text': status.strip()} for name, status in entries]
    report['original_ten_unique_methods_preserved'] = len(entries) == 10 and [x[0] for x in entries] == PRODUCT_METHODS and len({x[0] for x in entries}) == 10
    report['unittest_summaries'] = summaries
    report['no_skip'] = not re.search(r'\bskipped\b|\bskip=', stderr)
    report['all_ten_methods_ok'] = bool(report['original_ten_unique_methods_preserved'] and all(x[1].strip() == 'ok' for x in entries)
        and len(summaries) == 1 and summaries[0][0] == '10' and '\nOK\n' in stderr and report['no_skip'])
except BaseException:
    report['error'] = traceback.format_exc()
finally:
    report['terminal_process_ownership'] = owner.finish() if owner else {'complete': False, 'observed_echild': False}
    try:
        assert strict_owner(report['terminal_process_ownership']), 'terminal process ownership incomplete before sealing'
        after, ap = capture('INPUTS-after')
        report['source_after'] = ap
        report['all_source_bytes_modes_head_index_tree_unchanged'] = before is not None and before == after
        raw_after = git('cat-file', 'commit', HEAD)
        report['raw_commit_unchanged'] = raw_after == (out / 'COMMIT.raw').read_bytes()
        products_after = snapshot_release()
        report['products_after'] = write_new('PRODUCTS-after.json', products_after)
        report['all_101_product_bytes_modes_unchanged'] = products_before is not None and products_before == products_after
        extra_after = {path: read(path)[1] for path in extra_inputs}
        report['extra_inputs_after'] = write_new('EXTRA-INPUTS-after.json', extra_after)
        report['all_extra_input_bytes_modes_unchanged'] = extra_inputs == extra_after
        assert (out / 'diagnostic.env').read_bytes() == b''
        report['outputs'] = {name: pin(out / name) for name in ('store10.stdout', 'store10.stderr', 'store10.sh', 'original-store-command.sh', 'COMMAND.json', 'diagnostic.env') if (out / name).exists()}
        if (out / 'store10.strace').exists():
            _, trace_pin = read(out / 'store10.strace')
            report['trace_output'] = trace_pin
            report['trace_file_read_after_owned_processes_stopped'] = True
        remaining_seconds()
    except BaseException:
        report['seal_error'] = traceback.format_exc()
    report['terminal_process_ownership_after_seal'] = owner.finish() if owner else {'complete': False, 'observed_echild': False}
    report['elapsed_seconds'] = time.monotonic() - started
    owners = [row.get('process_ownership'), report['terminal_process_ownership'], report['terminal_process_ownership_after_seal']]
    report['all_three_process_owners_complete_without_live_kill'] = all(strict_owner(x) for x in owners)
    report['observation_complete'] = bool(not report.get('error') and not report.get('seal_error') and row['status'] in ('PASSED', 'FAILED')
        and row.get('exit_code') is not None and report['all_three_process_owners_complete_without_live_kill']
        and report.get('original_ten_unique_methods_preserved') and report.get('all_source_bytes_modes_head_index_tree_unchanged')
        and report.get('raw_commit_unchanged') and report.get('all_101_product_bytes_modes_unchanged')
        and report.get('all_extra_input_bytes_modes_unchanged') and report.get('trace_file_read_after_owned_processes_stopped') is True
        and report['elapsed_seconds'] <= 300)
    report['passed'] = bool(report['observation_complete'] and row['status'] == 'PASSED' and not row['timed_out'] and row.get('exit_code') == 0 and report.get('all_ten_methods_ok'))
    result_pin = write_new('RESULT.json', report)
    print(json.dumps({'passed': report['passed'], 'observation_complete': report['observation_complete'],
        'original_native18_failure_replaced': False, 'store10': row, 'elapsed_seconds': report['elapsed_seconds'],
        'source_unchanged': report.get('all_source_bytes_modes_head_index_tree_unchanged'),
        'products_unchanged': report.get('all_101_product_bytes_modes_unchanged'), 'result': result_pin}), flush=True)
    raise SystemExit(0 if report['passed'] else 1)
