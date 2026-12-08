from pathlib import Path
from hashlib import sha256, sha1
import argparse, ctypes, json, os, re, signal, stat, subprocess, sys, time, traceback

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



p = argparse.ArgumentParser()
p.add_argument('--source', required=True)
p.add_argument('--output', required=True)
p.add_argument('--head', required=True)
p.add_argument('--tree', required=True)
p.add_argument('--python', required=True)
p.add_argument('--plan', required=True)
p.add_argument('--readiness', required=True)
a = p.parse_args()
assert a.head == '017242f1b0464149237165772a1d83fb01fbe3ca'
assert a.tree == 'd363c81b38d4b4ad4eb09f8cc648956382b67df1'
src, out, py = Path(a.source), Path(a.output), Path(a.python)
out.mkdir(mode=0o700, exist_ok=False)
tmp = out / 'tmp'
tmp.mkdir(mode=0o700)
os.umask(0o022)
env = dict(os.environ, PATH=str(py.parent) + os.pathsep + os.environ['PATH'],
           TMPDIR=str(tmp), RUNNER_TEMP=str(tmp), GITHUB_WORKSPACE=str(src),
           PYTHONDONTWRITEBYTECODE='1', PIP_DISABLE_PIP_VERSION_CHECK='1',
           GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0')
removed_environment_keys = []
for key in tuple(env):
    if key in ('GITHUB_RUN_ID', 'GITHUB_RUN_ATTEMPT', 'GITHUB_ACTIONS', 'PYTHONPATH', 'PYTHONHOME', 'PYTHONOPTIMIZE') or key.startswith(('HEPTA_HIA_', 'HIA_')):
        removed_environment_keys.append(key)
        env.pop(key)
env.update(CLANG='/usr/bin/clang-20', HEPTA_CLANG='/usr/bin/clang-20',
           CARGO_TARGET_DIR=str(src.parent / 'rust-target'))
spec = ('.github/workflows/hia-core.yml', 21600, 18)
report = {
    'schema': 'hepta.audit.exact-F4-selected-native-protocols.v1', 'passed': False,
    'scope': 'Selected complete existing native/bootstrap/caller protocols on exact published F4; not the entire hia-core job',
    'group': 'native-components', 'github_actions_execution': False,
    'github_run_id': None, 'github_run_attempt': None,
    'source_head': a.head, 'source_tree': a.tree,
    'source_parent': '17cd3de53a8da933cbe3425a3e5e11c2469c747e',
    'original_F2_native_failed_result_replaced': False,
    'source_corrections': ['private proof-companion fixture mode0700', 'same-build standalone prover component staging', 'explicit 0755 refusal before child execution', 'original Core matrix projection in its fixture with independent current capture and callback-drift control'],
    'original_hia_core_job': 'native', 'original_job_budget_seconds': 21600,
    'original_job_budget_origin': 'GitHub documented default: no explicit timeout-minutes in this native job',
    'operator_budget_seconds': spec[1],
    'removed_environment_keys': sorted(removed_environment_keys), 'steps': [], 'step_errors': [],
    'full_original_hia_core_job_qualified': False, 'whole_native_stack_qualified': False,
    'whole_worker_qualified': False, 'old611_result_inherited': False,
    'source_components_failed_result_replaced': False,
    'cross_host_cold_reused': False, 'fresh_same_host_source_cold_required': True,
    'global_system_tool_installation_executed': False,
    'tool_preparation_scope': 'Existing independently verified ROG tools; original sudo APT install block is retained as data and is not claimed executed',
}
started = time.monotonic()
deadline = started + spec[1]

def remaining_seconds():
    value = deadline - time.monotonic()
    if value <= 0:
        raise TimeoutError('original overall workflow budget expired')
    return value


def save():
    (out / 'RESULT.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')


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


def blocks(text):
    lines, result, name, i = text.splitlines(), [], None, 0
    while i < len(lines):
        line = lines[i]
        if line.startswith('      - name: '):
            name = line[len('      - name: '):]
        if line.startswith('        run: '):
            value = line[len('        run: '):]
            if value == '|':
                part = []
                i += 1
                while i < len(lines) and (lines[i].startswith('          ') or not lines[i]):
                    part.append(lines[i][10:] if lines[i] else '')
                    i += 1
                result.append((name, '\n'.join(part) + '\n'))
                continue
            assert value and not value.startswith(('>', '|')), 'unsupported YAML run scalar'
            result.append((name, value + '\n'))
        i += 1
    return result



def admit_readiness(value):
    assert value['schema'] == 'hepta.audit.ROG.F2.native-environment-readiness.v1'
    for key in ('completed_environment_read', 'inspection_complete', 'read_only_environment_inspection', 'original_absolute_clang20_exists'):
        assert value[key] is True, key
    assert value['product_protocols_executed'] is False
    assert value['fixed_dependency_mismatches'] == {} and value['missing_required_tool_names'] == []
    expected_dependencies = {'jsonschema':'4.26.0', 'setuptools':'78.1.1', 'wheel':'0.46.3', 'z3-solver':'4.15.4.0'}
    assert value['dependencies'] == value['native_required_dependencies'] == expected_dependencies
    assert value['native_required_python_family'] == '3.14' and value['python'].startswith('3.14.10 ')
    assert value['uname'][0] == 'Linux' and value['uname'][-1] == 'x86_64'
    labels = ['version-gcc', 'version-as', 'version-ld', 'version-objcopy', 'version-readelf',
              'version-strace', 'version-cargo', 'version-rustc', 'version-clang-20',
              'clang20-resource-directory', 'native-debian-packages', 'source-identity']
    observations = value['observations']
    assert len(observations) == 12 and [row['label'] for row in observations] == labels
    for row in observations:
        assert type(row['exit_code']) is int and row['exit_code'] == 0
        assert row['timed_out'] is False and row['stderr'] == ''
    owners = [row['process_ownership'] for row in observations] + [value['terminal_process_ownership']]
    for custody in owners:
        assert custody['complete'] is True and custody['observed_echild'] is True
        assert custody['external_operator_unit_cleanup_required'] is False
        assert custody['errors'] == custody['interrupted_signals'] == custody['live_children_killed'] == custody['remaining_direct_children'] == []
        assert custody['cleanup_budget_seconds'] == 3 and 0 <= custody['elapsed_seconds'] <= 3
    by_label = {row['label']: row for row in observations}
    tools = value['tools']
    assert set(tools) == {'gcc', 'as', 'ld', 'objcopy', 'readelf', 'strace', 'cargo', 'rustc', 'clang-20'}
    for name, identity in tools.items():
        observation = by_label[identity['observation_label']]
        assert identity['observation_label'] == 'version-' + name
        assert observation['argv'] == [identity['command_path'], '--version']
        assert Path(identity['command_path']).is_absolute() and Path(identity['resolved']).is_absolute()
        assert type(identity['bytes']) is int and identity['bytes'] > 0
        assert re.fullmatch('[0-9a-f]{64}', identity['sha256'])
    assert tools['clang-20']['command_path'] == '/usr/bin/clang-20'
    assert re.search(r'clang version 20\.', by_label['version-clang-20']['stdout'])
    assert by_label['clang20-resource-directory']['stdout'].strip() == value['clang20_resource_directory']
    assert value['clang20_resource_directory'] == '/usr/lib/llvm-20/lib/clang/20'
    assert value['clang20_runtime_files'] and all(path.startswith(value['clang20_resource_directory'] + '/') for path in value['clang20_runtime_files'])
    assert value['clang20_resource_directory'] + '/lib/linux/libclang_rt.builtins-x86_64.a' in value['clang20_runtime_files']
    package_rows = [line.split('\t') for line in by_label['native-debian-packages']['stdout'].splitlines()]
    assert len(package_rows) == 5 and {row[0] for row in package_rows} == {'binutils','gcc','clang-20','libclang-rt-20-dev','strace'}
    assert all(len(row) == 3 and row[1] == 'install ok installed' and row[2] for row in package_rows)
    versions = {row[0]:row[2] for row in package_rows}
    assert versions['clang-20'].startswith('1:20.') and versions['libclang-rt-20-dev'].startswith('1:20.')
    assert by_label['source-identity']['stdout'].splitlines() == ['4ef0a2d360187b0ff05ed23257e071ff2ee25305', '094e7bd9a8a12a75df110fc4195bd55a16bc3371']
    assert set(value['cargo_input_pins']) == {'rust/hia-core-shadow/Cargo.toml', 'rust/hia-core-shadow/Cargo.lock'}
    return {'schema': value['schema'], 'all_12_observations_exit_zero': True,
            'all_13_owner_checks_ECHILD_without_live_cleanup': True,
            'fixed_dependencies': expected_dependencies, 'actual_readiness_python': value['python'],
            'actual_readiness_clang': by_label['version-clang-20']['stdout'],
            'actual_readiness_packages': versions,
            'rust_pins_scope': 'Command proxy bytes from readiness; actual versions are observed, compiler implementation bytes are not claimed',
            'actual_readiness_cargo': by_label['version-cargo']['stdout'],
            'actual_readiness_rustc': by_label['version-rustc']['stdout'],
            'original_APT_installation_executed': False, 'same_GitHub_host_image_claimed': False,
            'readiness_source_scope': 'Existing exact-F2 environment observation; current successor source is independently captured'}


def selected_records(plan, workflow_text):
    assert plan['source'] == {'commit': a.head, 'tree': a.tree, 'parent': report['source_parent'], 'files': 9324, 'bytes': 600290683}
    lines = workflow_text.splitlines()
    start = lines.index('  native:')
    end = next((i for i in range(start + 1, len(lines))
                if lines[i].startswith('  ') and not lines[i].startswith('   ') and lines[i].endswith(':')), len(lines))
    job = lines[start:end]
    assert not any(line.startswith('    timeout-minutes:') for line in job)
    assert "          python-version: '3.14'" in job
    assert '      CARGO_TARGET_DIR: ${{ github.workspace }}/../rust-target' in job
    all_prerequisites = plan['native_prerequisites']
    assert len(all_prerequisites) == 7
    omitted = all_prerequisites[0]
    assert omitted['line'] == 1002
    assert omitted['name'] == 'Install qualified Clang 20 native execution prerequisites'
    assert '\n'.join(lines[omitted['line'] - 1:omitted['end_line']]) + '\n' == omitted['original_yaml_block']
    (out / 'original-tool-installation-not-executed.sh').write_text(omitted['run'])
    report['original_tool_installation_block'] = dict(pin(out / 'original-tool-installation-not-executed.sh'),
                                                     path='original-tool-installation-not-executed.sh', executed=False)
    chosen = all_prerequisites[1:] + [row for row in plan['selected_original_steps'] if row['job'] == 'native']
    assert len(chosen) == 18
    assert [row['line'] for row in chosen] == [1013, 1035, 1044, 1049, 1080, 1123,
        2445, 2453, 2471, 2479, 2505, 2513, 2531, 2539, 2557, 2565, 2642, 2676]
    records = []
    for row in chosen:
        block = lines[row['line'] - 1:row['end_line']]
        assert '\n'.join(block) + '\n' == row['original_yaml_block']
        run, condition, step_env, step_cap = None, None, {}, None
        for i, line in enumerate(block):
            if line.startswith('        if: '):
                condition = line[len('        if: '):]
            if line.startswith('        timeout-minutes: '):
                step_cap = int(line[len('        timeout-minutes: '):]) * 60
            if line == '        env:':
                j = i + 1
                while j < len(block) and block[j].startswith('          '):
                    key, value = block[j].strip().split(': ', 1)
                    step_env[key] = value
                    j += 1
            if line.startswith('        run: ') or line.startswith('      - run: '):
                value = line.split('run: ', 1)[1]
                if value == '|':
                    part = []
                    for item in block[i + 1:]:
                        if item.startswith('          '):
                            part.append(item[10:])
                        elif not item:
                            part.append('')
                        else:
                            break
                    run = '\n'.join(part) + '\n'
                else:
                    run = value + '\n'
        assert run == row['run'] and step_env == row['env']
        assert step_cap == row['explicit_step_budget_seconds']
        assert pin_bytes(run.encode()) == {'bytes': row['script']['bytes'], 'sha256': row['script']['sha256']}
        assert condition in (None, 'always()')
        assert step_cap in (None, 1800)
        records.append(dict(row, condition=condition, is_original_yaml_step=True))
    assert sum(row['explicit_step_budget_seconds'] == 1800 for row in records) == 10
    assert [row['condition'] for row in records] == [None] * 6 + [None, 'always()'] * 5 + [None, None]
    return records


def import_step_environment(path):
    initial = path.lstat()
    assert stat.S_ISREG(initial.st_mode) and initial.st_nlink == 1 and initial.st_size <= 65536
    raw = path.read_bytes()
    final = path.lstat()
    assert (initial.st_dev, initial.st_ino, initial.st_size, initial.st_mtime_ns, initial.st_ctime_ns) == (final.st_dev, final.st_ino, final.st_size, final.st_mtime_ns, final.st_ctime_ns)
    values = {}
    for line in raw.decode('utf-8').splitlines():
        assert line and '=' in line and '\x00' not in line and '\r' not in line
        key, value = line.split('=', 1)
        assert key in ('HEPTA_HIA_SAFE_CORE_X64_DECODE_MANIFEST', 'HEPTA_HIA_CNF_MANIFEST')
        assert key not in values and value and Path(value).is_absolute()
        assert Path(value).is_relative_to(tmp) and Path(value).name == 'manifest.json'
        values[key] = value
    env.update(values)
    return {'file': dict(pin_bytes(raw), path=path.name), 'values': values}


def pin_bytes(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}

before = None
owner = None
try:
    owner = WorkflowProcessOwner()
    report['process_owner'] = {'subreaper_enabled': True, 'completion_requires_kernel_echild': True,
                               'cleanup_budget_seconds': 3, 'privileged_namespace_isolation': False}
    before, bp = capture('INPUTS-before')
    assert bp['files'] == 9324 and bp['file_bytes'] == 600290683
    assert bp['sha256'] == '12c930a6aa6b6b246d0db49e246b5c68491218a5565352bcb88af7b57e45ab5d'
    report['source_before'] = bp
    raw_commit = git('cat-file', 'commit', a.head)
    assert sha1(b'commit ' + str(len(raw_commit)).encode() + b'\0' + raw_commit).hexdigest() == a.head
    parents = [line[7:].decode() for line in raw_commit.split(b'\n\n', 1)[0].splitlines() if line.startswith(b'parent ')]
    assert parents == [report['source_parent']]
    (out / 'COMMIT.raw').write_bytes(raw_commit)
    plan_path = Path(a.plan)
    report['plan_pin'] = pin(plan_path)
    assert report['plan_pin'] == {'bytes': 142907, 'sha256': 'df0338d1674e7459763b6a0b88ea064e0f704d4d0a475d4a61c47b737198e948'}
    plan = json.loads(plan_path.read_bytes())
    workflow = src / '.github/workflows/hia-core.yml'
    report['workflow_pin'] = pin(workflow)
    assert report['workflow_pin'] == {'bytes': 258579, 'sha256': '3e92131861880824bc06021e72d0804122b2accbc380715bea3a0038a94034bc'}
    records = selected_records(plan, workflow.read_text())
    assert len(records) == spec[2]
    readiness = Path(a.readiness)
    report['readiness_pin'] = pin(readiness)
    assert report['readiness_pin'] == {'bytes': 23765, 'sha256': 'c106d1f874339689bd5171587399d9b8d5367e248725a4ed6090cf88998283a4'}
    report['environment_admission'] = admit_readiness(json.loads(readiness.read_bytes()))
    identity = subprocess.check_output([str(py), '-I', '-B', '-c',
        "import sys,json,importlib.metadata; assert sys.version_info[:3]==(3,14,10); "
        "names=['jsonschema','setuptools','wheel','z3-solver']; print(json.dumps({'version':sys.version,"
        "'executable':sys.executable,'prefix':sys.prefix,'dependencies':{n:importlib.metadata.version(n) for n in names}}))"],
        env=env, timeout=remaining_seconds())
    report['python_identity'] = json.loads(identity)
    assert report['python_identity']['prefix'] == str(py.parent.parent)
    assert report['python_identity']['dependencies'] == {'jsonschema':'4.26.0','setuptools':'78.1.1','wheel':'0.46.3','z3-solver':'4.15.4.0'}
    report['operator_host'] = {'uname': list(os.uname()), 'cpu_count': os.cpu_count(),
                               'cpu_affinity': sorted(os.sched_getaffinity(0)), 'umask': '0022'}
    assert os.uname().sysname == 'Linux' and os.uname().machine == 'x86_64'
    clang = subprocess.check_output(['/usr/bin/clang-20', '--version'], env=env, timeout=remaining_seconds()).decode()
    assert re.search(r'clang version 20\.', clang)
    report['actual_clang_version'] = clang
    report['selected_tool_paths'] = {'CLANG': env['CLANG'], 'HEPTA_CLANG': env['HEPTA_CLANG'], 'CARGO_TARGET_DIR': env['CARGO_TARGET_DIR']}
    report['rust_version_requirement'] = 'Original workflow records versions and uses the locked crate inputs; no additional compiler version pin is imposed'
    for i, record in enumerate(records):
        remaining_seconds()
        condition = record['condition']
        permitted = condition == 'always()' or not report['step_errors']
        row = {'name': record['name'], 'condition': condition, 'is_original_yaml_step': True,
               'original_step_budget_seconds': record['explicit_step_budget_seconds'], 'timed_out': False}
        report['steps'].append(row)
        if not permitted:
            row.update(status='NOT_EXECUTED_ORIGINAL_CONDITION_FALSE', reason='an earlier selected step did not succeed')
            save()
            continue
        t = time.monotonic()
        phase_deadline = min(deadline, t + record['explicit_step_budget_seconds']) if record['explicit_step_budget_seconds'] else deadline
        stem = 'step-%02d' % i
        path = out / (stem + '.sh')
        path.write_text(record['run'])
        environment_file = out / (stem + '.env')
        with environment_file.open('xb'):
            pass
        phase_env = dict(env, GITHUB_ENV=str(environment_file))
        for key, value in record['env'].items():
            value = value.replace('${{ runner.temp }}', str(tmp))
            assert '${{' not in value
            phase_env[key] = value
        row.update(script=dict(pin(path), path=path.name), environment=dict(record['env']),
                   timeout_seconds=phase_deadline - t, started_after_seconds=t - started, status='RUNNING')
        save()
        print(json.dumps({'phase': row['name'], 'state': 'started'}), flush=True)
        try:
            with (out / (stem + '.stdout')).open('xb') as stdout, (out / (stem + '.stderr')).open('xb') as stderr:
                run_owned_workflow_step(owner,
                    ['/bin/bash', '--noprofile', '--norc', '-e', '-o', 'pipefail', str(path)],
                    cwd=src, env=phase_env, stdout=stdout, stderr=stderr, deadline=phase_deadline, row=row)
            row['github_environment_handoff'] = import_step_environment(environment_file)
            if i == 3:
                assert set(row['github_environment_handoff']['values']) == {'HEPTA_HIA_SAFE_CORE_X64_DECODE_MANIFEST', 'HEPTA_HIA_CNF_MANIFEST'}
            else:
                assert not row['github_environment_handoff']['values']
            remaining_seconds()
            assert time.monotonic() <= phase_deadline, 'step cleanup exceeded its original step deadline'
            row['status'] = 'PASSED'
        except BaseException:
            row['status'] = 'FAILED'
            row['error'] = traceback.format_exc()
            report['step_errors'].append({'step': i, 'name': row['name'], 'error': row['error']})
            if owner.signals or owner.hold:
                raise
        finally:
            row.update(elapsed_seconds=time.monotonic() - t,
                       stdout=pin(out / (stem + '.stdout')), stderr=pin(out / (stem + '.stderr')))
            save()
        print(json.dumps({'phase': row['name'], 'state': row['status'], 'elapsed_seconds': row['elapsed_seconds']}), flush=True)
    report['all_selected_run_blocks_passed'] = len(report['steps']) == spec[2] and all(s['status'] == 'PASSED' for s in report['steps'])
except BaseException:
    report['error'] = traceback.format_exc()
finally:
    terminal_cleanup = owner.finish() if owner is not None else {'complete': False, 'observed_echild': False}
    report['terminal_process_ownership'] = terminal_cleanup
    try:
        assert terminal_cleanup['complete'], 'descendant custody unconfirmed before source sealing'
        after, ap = capture('INPUTS-after')
        report['source_after'] = ap
        report['all_source_bytes_modes_head_index_tree_unchanged'] = before is not None and before == after
        after_commit = git('cat-file', 'commit', a.head)
        assert after_commit == raw_commit
        report['raw_commit_before_after_equal'] = True
    except BaseException:
        report['source_after_error'] = traceback.format_exc()
    after_source_cleanup = owner.finish() if owner is not None else {'complete': False, 'observed_echild': False}
    report['terminal_process_ownership_after_source_seal'] = after_source_cleanup
    report['elapsed_seconds'] = time.monotonic() - started
    report['passed'] = bool(not report.get('error') and not report['step_errors'] and report.get('all_selected_run_blocks_passed') and
                            terminal_cleanup['complete'] and terminal_cleanup['observed_echild'] and
                            not terminal_cleanup.get('live_children_killed') and not terminal_cleanup.get('remaining_direct_children') and
                            after_source_cleanup['complete'] and after_source_cleanup['observed_echild'] and
                            not after_source_cleanup.get('live_children_killed') and not after_source_cleanup.get('remaining_direct_children') and
                            not (owner and owner.signals) and report.get('raw_commit_before_after_equal') and
                            report.get('all_source_bytes_modes_head_index_tree_unchanged') and report['elapsed_seconds'] <= spec[1])
    save()
    print(json.dumps({'passed': report['passed'], 'elapsed_seconds': report['elapsed_seconds'],
                      'source_unchanged': report.get('all_source_bytes_modes_head_index_tree_unchanged'),
                      'result': pin(out / 'RESULT.json')}), flush=True)
    sys.exit(0 if report['passed'] else 1)
