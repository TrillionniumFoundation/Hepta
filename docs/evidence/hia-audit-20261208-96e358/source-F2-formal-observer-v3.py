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

import shutil

BASELINE_SHA256 = 'ad122b1ed4b2d3385ab54f7d383a5e8a33821ec2c4695951c7c96adafb3fb9e7'


def pairs_unique(items):
    value = {}
    for key, item in items:
        assert key not in value, 'duplicate JSON key: ' + key
        value[key] = item
    return value


def document(raw):
    def reject_constant(value):
        raise ValueError('nonfinite JSON value: ' + value)
    return json.loads(raw, object_pairs_hook=pairs_unique, parse_constant=reject_constant)


def regular_bytes(path, maximum=64 * 1024 * 1024):
    remaining_seconds()
    assert path.is_absolute() and path.resolve(strict=True) == path
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    with os.fdopen(fd, 'rb') as stream:
        before = os.fstat(stream.fileno())
        assert stat.S_ISREG(before.st_mode) and before.st_nlink == 1
        assert 0 <= before.st_size <= maximum
        raw = stream.read(before.st_size + 1)
        after = os.fstat(stream.fileno())
    physical = path.lstat()
    fields = lambda s: (s.st_dev, s.st_ino, s.st_mode, s.st_nlink, s.st_size,
                        s.st_mtime_ns, s.st_ctime_ns)
    assert fields(before) == fields(after) == fields(physical)
    assert len(raw) == before.st_size
    remaining_seconds()
    return raw


def bytes_pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def full_git_seal(label, captured):
    assert src.is_absolute() and src.resolve(strict=True) == src
    assert (src / '.git').is_dir() and not (src / '.git').is_symlink()
    assert git('rev-parse', '--git-dir').decode().strip() == '.git'
    commit_raw = git('cat-file', 'commit', a.head)
    assert sha1(b'commit ' + str(len(commit_raw)).encode('ascii') + b'\0' + commit_raw).hexdigest() == a.head
    assert b'\n\n' in commit_raw
    commit_header = commit_raw.split(b'\n\n', 1)[0].splitlines()
    assert [line for line in commit_header if line.startswith(b'tree ')] == [b'tree ' + a.tree.encode('ascii')]
    assert [line for line in commit_header if line.startswith(b'parent ')] == [b'parent ' + a.parent.encode('ascii')]
    with (out / (label + '.commit')).open('xb') as stream:
        stream.write(commit_raw)
    actual = set()
    for current, folders, files in os.walk(src, followlinks=False):
        remaining_seconds()
        current = Path(current)
        if current == src:
            folders[:] = [name for name in folders if name != '.git']
        for name in folders:
            entry = current / name
            assert stat.S_ISDIR(entry.lstat().st_mode) and not entry.is_symlink()
        for name in files:
            entry = current / name
            assert stat.S_ISREG(entry.lstat().st_mode) and not entry.is_symlink()
            actual.add(entry.relative_to(src).as_posix())
    assert actual == {row['path'] for row in captured['files']}, 'unexpected physical source member'
    assert len(actual) == a.expected_source_files
    assert sum(row['bytes'] for row in captured['files']) == a.expected_source_bytes
    staged_raw = git('ls-files', '--stage', '-z')
    staged = []
    for entry in staged_raw.split(b'\0'):
        if not entry:
            continue
        meta, name = entry.split(b'\t', 1)
        mode, blob, stage = meta.decode().split()
        assert stage == '0'
        staged.append((name.decode('utf-8', 'strict'), mode, blob))
    expected_staged = [(row['path'], row['git_mode'], row['git_blob']) for row in captured['files']]
    assert sorted(staged) == sorted(expected_staged), 'staged source entries differ from the exact tree'
    with (out / (label + '.staged')).open('xb') as stream:
        stream.write(staged_raw)
    index = regular_bytes(src / '.git/index')
    with (out / (label + '.index')).open('xb') as stream:
        stream.write(index)
    return {'head': a.head, 'tree': a.tree, 'parents': [a.parent],
            'commit': bytes_pin(commit_raw),
            'index': bytes_pin(index), 'physical_files': len(actual),
            'staged_entries': bytes_pin(staged_raw), 'staged_files': len(staged),
            'physical_paths_sha256': sha256(('\n'.join(sorted(actual)) + '\n').encode()).hexdigest()}


def blocks(text):
    """Read only the reviewed workflow's literal and simple folded run scalars."""
    lines, result, name, i = text.splitlines(), [], None, 0
    while i < len(lines):
        line = lines[i]
        if line.startswith('      - name: '):
            name = line[len('      - name: '):]
        if line.startswith('        run: '):
            value = line[len('        run: '):]
            if value in ('|', '>-'):
                part = []
                i += 1
                while i < len(lines) and (lines[i].startswith('          ') or not lines[i]):
                    part.append(lines[i][10:] if lines[i] else '')
                    i += 1
                if value == '>-':
                    assert all(item and not item[0].isspace() for item in part), 'unsupported folded YAML'
                    result.append((name, ' '.join(part) + '\n'))
                else:
                    result.append((name, '\n'.join(part) + '\n'))
                continue
            assert value and not value.startswith(('>', '|')), 'unsupported YAML run scalar'
            result.append((name, value + '\n'))
        i += 1
    return result


def directory_pins(root):
    assert root.is_absolute() and root.resolve(strict=True) == root
    assert root.is_relative_to(tmp) and root.is_dir()
    rows = {}
    for current, folders, files in os.walk(root, followlinks=False):
        remaining_seconds()
        for name in folders:
            child = Path(current) / name
            assert child.is_dir() and not child.is_symlink()
        for name in files:
            child = Path(current) / name
            rows[child.relative_to(root).as_posix()] = bytes_pin(regular_bytes(child))
    assert rows
    return rows


def bind_reference(row):
    path = Path(row['path'])
    assert path.is_relative_to(tmp), 'receipt references an earlier campaign'
    actual = bytes_pin(regular_bytes(path))
    assert actual == {key: row[key] for key in ('bytes', 'sha256')}
    return dict(path=str(path), **actual)


def native_helpers_from_current_environment():
    raw = regular_bytes(github_env, 16384)
    values = {}
    for line in raw.decode('utf-8').splitlines():
        key, sep, value = line.partition('=')
        assert sep and key not in values
        values[key] = value
    expected = {
        'HEPTA_HIA_SAFE_CORE_X64_DECODE_MANIFEST': tmp / 'formal-native-decoder/manifest.json',
        'HEPTA_HIA_CNF_MANIFEST': tmp / 'formal-native-cnf/manifest.json',
    }
    assert set(values) == set(expected), 'fresh helper environment is incomplete or extended'
    result = {}
    for key, path in expected.items():
        assert Path(values[key]) == path
        result[key] = {'path': str(path), **bytes_pin(regular_bytes(path)),
                       'files': directory_pins(path.parent)}
        env[key] = str(path)
    report['helper_environment_pin'] = bytes_pin(raw)
    return result


def method_evidence(path, expected):
    raw = regular_bytes(path)
    text = raw.decode('utf-8', 'strict')
    rows = re.findall(r'^(test_[^\s]+) \(([^()\n]+)\) \.\.\. (.*)$', text, re.M)
    assert rows and all(status == 'ok' for _, _, status in rows), 'nonpassing test method'
    ids = [identity for _, identity, _ in rows]
    assert ids == expected and len(ids) == len(set(ids)), 'test domain or order changed'
    assert re.findall(r'^Ran (\d+) tests? in [0-9.]+s$', text, re.M) == [str(len(ids))]
    assert text.rstrip().endswith('\nOK')
    assert not re.search(r'^(?:ERROR|FAIL|FAILED|OK \(|UNEXPECTED|expected failure)', text, re.M)
    return {'path': str(path), **bytes_pin(raw), 'methods': ids,
            'actual_methods': len(ids), 'unique_methods': len(set(ids)),
            'skips': 0, 'expected_failures': 0, 'unexpected_successes': 0}


def result_domains():
    scalar = method_evidence(out / 'step-03.stderr', baseline['method_gates'][0]['methods'])
    machine = method_evidence(out / 'step-05.stderr', baseline['method_gates'][1]['methods'])
    assert len(set(scalar['methods'] + machine['methods'])) == 100
    inventory_path = tmp / 'hia-formal-inventory/report.json'
    inventory_raw = regular_bytes(inventory_path)
    inventory = document(inventory_raw)
    assert inventory['ok'] is True and inventory['status'] == 'kernel_checked_abstract_models'
    assert inventory['expected_head'] == a.head
    assert inventory['models'] == baseline['models'] and len(inventory['models']) == 7
    assert inventory['theorem_count'] == 114 and sorted(inventory['theorems']) == baseline['theorems']
    assert all('sorryAx' not in axioms for axioms in inventory['theorems'].values())
    assert inventory['positive']['returncode'] == 0
    assert len(inventory['negative_mutations']) == 1
    assert inventory['negative_mutations'][0]['returncode'] != 0
    owners = {}
    for name, relative in baseline['owner_reports'].items():
        path = tmp / relative
        raw = regular_bytes(path)
        value = document(raw)
        expected_status = 'kernel_checked_abstract_models' if name == 'inventory' else 'passed'
        assert value.get('status') == expected_status, 'formal owner status differs: ' + name
        assert ('ok' not in value if name == 'initialization' else value.get('ok') is True), \
            'formal owner success flag differs: ' + name
        owners[name] = {'path': str(path), **bytes_pin(raw),
                        'status': value.get('status'), 'ok': value.get('ok')}
    cold_path = tmp / 'hia-formal-cold.json'
    cold_raw = regular_bytes(cold_path)
    cold = document(cold_raw)
    assert cold['status'] == 'NATIVE_COLD_SELFHOST_REPLAY_PASS'
    assert cold['qualification_wall_limit_seconds'] == 180 and cold['cleanup_wall_limit_seconds'] == 3
    assert len(cold['checks']) == 14 and all(value is True for value in cold['checks'].values())
    assert len(cold['phases']) == 60 and len(cold['qualification_families']) == 19
    assert all(value == {'original': True, 'modified': True} for value in cold['qualification_families'].values())
    index_path = tmp / 'hia-formal-cold.generations.json'
    index_raw = regular_bytes(index_path)
    index = document(index_raw)
    assert index['source_head'] == a.head and index['location_index_only'] is True
    assert index['hosted_qualification_claimed'] is False
    assert bind_reference(index['native_report']) == {'path': str(cold_path), **bytes_pin(cold_raw)}
    assert [row['name'] for row in index['generations']] == ['B1', 'B2', 'B3']
    generations = []
    for row in index['generations']:
        path = Path(row['produced_image'])
        assert path == tmp / 'hia-formal-cold.native-cold/cold/qualification/base' / (row['name'] + '.flat')
        generations.append({'name': row['name'], **bind_reference({
            'path': str(path), 'bytes': row['produced_bytes'], 'sha256': row['produced_sha256']})})
    native_path = tmp / 'hia-formal-cold.native-cold/distribution.json'
    native_raw = regular_bytes(native_path)
    native = document(native_raw)
    assert native['passed'] is True and native['scope'] == 'cold_only' and native['cold_fresh'] is True
    assert native['source'] == str(src) and native['source_and_inputs_unchanged'] is True
    assert native['native_distribution_qualified'] is False
    assert native['whole_worker_or_public_qualification_claimed'] is False
    cold_stages = [row for row in native['stages'] if row['name'] == 'cold']
    assert len(cold_stages) == 1 and cold_stages[0]['executed'] is True
    assert cold_stages[0]['wall_limit_seconds'] == 180 and cold_stages[0]['cleanup_wall_limit_seconds'] == 3
    fresh = {'report': {'path': str(cold_path), **bytes_pin(cold_raw)},
             'index': {'path': str(index_path), **bytes_pin(index_raw)},
             'native_owner': {'path': str(native_path), **bytes_pin(native_raw)},
             'native_source_manifest': bind_reference(native['source_manifest']),
             'source_count': native['source_count'], 'generations': generations,
             'qualification_seconds': 180, 'cleanup_seconds': 3,
             'phase_count': 60, 'family_count': 19, 'earlier_cold_reused': False}
    return {'scalar_gate': scalar, 'machine_gate': machine, 'unique_methods': 100,
            'models': inventory['models'], 'theorem_count': 114,
            'owner_reports': owners, 'fresh_cold': fresh}


p = argparse.ArgumentParser(description='Original formal workflow; exact future identity is required.')
for name in ('source', 'output', 'head', 'tree', 'parent', 'python', 'lean-archive'):
    p.add_argument('--' + name, required=True)
p.add_argument('--expected-source-files', type=int, required=True)
p.add_argument('--expected-source-bytes', type=int, required=True)
a = p.parse_args()
assert sys.flags.isolated == 1 and sys.flags.optimize == 0 and sys.dont_write_bytecode
assert all(re.fullmatch('[0-9a-f]{40}', value) for value in (a.head, a.tree, a.parent))
assert a.expected_source_files > 0 and a.expected_source_bytes > 0
src, out, py = Path(a.source), Path(a.output), Path(a.python)
archive = Path(a.lean_archive)
assert src.is_absolute() and out.is_absolute() and py.is_absolute() and archive.is_absolute()
assert src.resolve(strict=True) == src and out.parent.resolve(strict=True) == out.parent
assert not out.is_relative_to(src) and not src.is_relative_to(out)
out.mkdir(mode=0o700, exist_ok=False)
tmp = out / 'tmp'
tmp.mkdir(mode=0o700)
os.umask(0o022)
github_env = out / 'fresh-helper-environment.txt'
with github_env.open('xb'):
    pass
env = dict(os.environ, PATH=str(py.parent) + os.pathsep + os.environ['PATH'],
           TMPDIR=str(tmp), RUNNER_TEMP=str(tmp), GITHUB_WORKSPACE=str(src),
           GITHUB_ENV=str(github_env), HIA_EXPECTED_HEAD=a.head,
           HIA_LEAN_ARCHIVE=str(archive), PYTHONDONTWRITEBYTECODE='1',
           PIP_DISABLE_PIP_VERSION_CHECK='1', PIP_NO_INDEX='1',
           GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0', GIT_TERMINAL_PROMPT='0')
cleared = []
for key in tuple(env):
    if key in ('GITHUB_RUN_ID', 'GITHUB_RUN_ATTEMPT', 'GITHUB_ACTIONS') or key.startswith(('HEPTA_HIA_', 'HIA_SAFE_CORE_ARTIFACT_')):
        cleared.append(key)
        del env[key]
spec = ('.github/workflows/hia-formal.yml', 900, 7)
report = {'schema': 'hepta.audit.future-exact-formal-workflow.v1', 'passed': False,
          'scope': 'Original formal owners and controls on the explicitly supplied exact commit',
          'github_actions_execution': False, 'github_run_id': None, 'github_run_attempt': None,
          'remote_publication_asserted_by_this_wrapper': False,
          'source_head': a.head, 'source_tree': a.tree, 'source_parent': a.parent,
          'workflow': spec[0], 'workflow_python_requirement': '3.14',
          'operator_python_requirement': '3.14.4', 'original_job_budget_seconds': 900,
          'expected_source_files': a.expected_source_files,
          'expected_source_bytes': a.expected_source_bytes, 'steps': [],
          'cleared_inherited_selection_or_github_keys': cleared,
          'current_product_execution_qualified': False, 'whole_native_stack_qualified': False,
          'whole_language_soundness_proved': False, 'absolute_safety_proved': False,
          'execution_authorized_by_formal_receipt': False}
started = time.monotonic()
deadline = started + 900
before = before_seal = owner = wrapper_raw = archive_pin = baseline_raw = None
helper_snapshot = None
try:
    owner = WorkflowProcessOwner()
    report['process_owner'] = {'subreaper_enabled': True, 'completion_requires_kernel_echild': True,
                               'cleanup_budget_seconds': 3, 'privileged_namespace_isolation': False}
    wrapper_path = Path(__file__).absolute()
    wrapper_raw = regular_bytes(wrapper_path)
    report['wrapper'] = bytes_pin(wrapper_raw)
    baseline_path = wrapper_path.with_name('FORMAL_BASELINE.json')
    baseline_raw = regular_bytes(baseline_path)
    assert sha256(baseline_raw).hexdigest() == BASELINE_SHA256
    baseline = document(baseline_raw)
    report['baseline'] = bytes_pin(baseline_raw)
    before, bp = capture('INPUTS-before')
    before_seal = full_git_seal('INPUTS-before', before)
    report['source_before'], report['git_before'] = bp, before_seal
    source_rows = {row['path']: row for row in before['files']}
    for name, expected in baseline['critical_source_pins'].items():
        assert {key: source_rows[name][key] for key in ('bytes', 'sha256')} == expected, name
    workflow_raw = regular_bytes(src / spec[0])
    assert bytes_pin(workflow_raw) == baseline['workflow']
    report['workflow_pin'] = bytes_pin(workflow_raw)
    workflow_text = workflow_raw.decode('utf-8')
    assert re.findall(r"^          python-version: '([^']+)'$", workflow_text, re.M) == ['3.14']
    assert re.findall(r'^    timeout-minutes: (\d+)$', workflow_text, re.M) == ['15']
    scripts = blocks(workflow_text)
    assert len(scripts) == 7
    assert [{'name': name, **bytes_pin(script.encode())} for name, script in scripts] == baseline['run_blocks']
    for i, (name, script) in enumerate(scripts):
        with (out / ('original-step-%02d.sh' % i)).open('x') as stream:
            stream.write(script)
    install = scripts[0][1]
    original_install = install
    for line in ('sudo apt-get update\n', 'sudo apt-get install -y binutils zstd strace\n'):
        assert install.count(line) == 1
        install = install.replace(line, '')
    old_installer = 'python -B tools/install_hia_proof_checker.py --destination "$RUNNER_TEMP/hia-proof-checker"\n'
    assert install.count(old_installer) == 1
    install = install.replace(old_installer, old_installer.rstrip('\n') + ' --archive "$HIA_LEAN_ARCHIVE"\n')
    scripts[0] = (scripts[0][0], install)
    report['prerequisite_adaptation'] = {
        'apt_commands_executed': False, 'original_github_install_block_executed': False,
        'original_script': bytes_pin(original_install.encode()),
        'adapted_script': bytes_pin(install.encode()),
        'original_pinned_pip_command_preserved': True, 'pip_offline_existing_environment': True,
        'installer_supported_archive_option_used': True,
        'verification_blocks_1_through_6_unchanged': True}
    assert Path(shutil.which('python', path=env['PATH'])).samefile(py)
    identity = subprocess.check_output([str(py), '-I', '-B', '-c',
        "import sys,json,importlib.metadata,z3,jsonschema; assert sys.version_info[:3]==(3,14,4); "
        "names=['setuptools','wheel','z3-solver','jsonschema']; "
        "print(json.dumps({'version':sys.version,'executable':sys.executable,"
        "'z3_runtime_version':z3.get_version_string(),"
        "'dependencies':{n:importlib.metadata.version(n) for n in names}}))"],
        env=env, timeout=remaining_seconds())
    report['python_identity'] = document(identity)
    assert report['python_identity']['dependencies'] == baseline['dependencies']
    commands = {}
    for name in ('git', 'tar', 'zstd', 'ld', 'strace'):
        path = shutil.which(name, path=env['PATH'])
        assert path is not None
        version = subprocess.check_output([path, '--version'], env=env, stderr=subprocess.STDOUT,
                                          timeout=remaining_seconds())
        commands[name] = {'path': path, 'version': version.decode('utf-8', 'strict')}
    report['system_prerequisites'] = commands
    report['prerequisite_adaptation']['existing_system_tools_prevalidated'] = True
    archive_pin = bytes_pin(regular_bytes(archive, 512 * 1024 * 1024))
    assert archive_pin == baseline['lean_archive']
    report['lean_archive'] = {'path': str(archive), **archive_pin}
    report['operator_host'] = {'uname': list(os.uname()), 'cpu_count': os.cpu_count(),
                               'cpu_affinity': sorted(os.sched_getaffinity(0)), 'umask': '0022'}
    for i, (name, script) in enumerate(scripts):
        remaining = remaining_seconds()
        stem = 'step-%02d' % i
        path = out / (stem + '.sh')
        with path.open('x') as stream:
            stream.write(script)
        row = {'name': name, 'script': dict(pin(path), path=path.name),
               'timeout_seconds': remaining, 'started_after_seconds': time.monotonic() - started}
        report['steps'].append(row)
        save()
        print(json.dumps({'phase': name, 'state': 'started', 'fresh_cold_window': i == 4}), flush=True)
        t = time.monotonic()
        try:
            with (out / (stem + '.stdout')).open('xb') as stdout, (out / (stem + '.stderr')).open('xb') as stderr:
                run_owned_workflow_step(owner,
                    ['/bin/bash', '--noprofile', '--norc', '-e', '-o', 'pipefail', str(path)],
                    cwd=src, env=env, stdout=stdout, stderr=stderr, deadline=deadline, row=row)
        finally:
            row.update(elapsed_seconds=time.monotonic() - t,
                       stdout=pin(out / (stem + '.stdout')), stderr=pin(out / (stem + '.stderr')))
            save()
        remaining_seconds()
        if i == 4:
            helper_snapshot = native_helpers_from_current_environment()
            report['native_helper_manifests'] = helper_snapshot
        remaining_seconds()
        print(json.dumps({'phase': name, 'state': 'passed',
                          'fresh_cold_window': i == 4, 'elapsed_seconds': row['elapsed_seconds']}), flush=True)
    report['all_original_verification_blocks_passed'] = True
    report['formal_domains'] = result_domains()
    assert native_helpers_from_current_environment() == helper_snapshot
    report['fresh_native_helpers_unchanged'] = True
    report['installation'] = bytes_pin(regular_bytes(tmp / 'hia-proof-checker/installation.json'))
except BaseException:
    report['error'] = traceback.format_exc()
finally:
    prior_cleanup = owner.finish() if owner is not None else {'complete': False, 'observed_echild': False}
    report['process_cleanup_before_source_reread'] = prior_cleanup
    try:
        assert prior_cleanup['complete'] and not prior_cleanup.get('live_children_killed')
        remaining_seconds()
        after, ap = capture('INPUTS-after')
        after_seal = full_git_seal('INPUTS-after', after)
        report['source_after'], report['git_after'] = ap, after_seal
        semantic_before = {key: value for key, value in before_seal.items() if key != 'index'}
        semantic_after = {key: value for key, value in after_seal.items() if key != 'index'}
        report['raw_git_index_bytes_equal_observation'] = before_seal['index'] == after_seal['index']
        report['raw_index_stat_cache_differences_alone_do_not_fail_source_custody'] = True
        report['all_source_bytes_modes_head_staged_index_unchanged'] = before == after and semantic_before == semantic_after
        assert regular_bytes(wrapper_path) == wrapper_raw
        assert regular_bytes(baseline_path) == baseline_raw
        assert bytes_pin(regular_bytes(archive, 512 * 1024 * 1024)) == archive_pin
        report['wrapper_baseline_and_archive_unchanged'] = True
    except BaseException:
        report['source_after_error'] = traceback.format_exc()
    terminal_cleanup = owner.finish() if owner is not None else {'complete': False, 'observed_echild': False}
    report['terminal_process_ownership'] = terminal_cleanup
    report['elapsed_seconds'] = time.monotonic() - started
    report['passed'] = bool(not report.get('error') and report.get('all_original_verification_blocks_passed') and
                            report.get('formal_domains', {}).get('unique_methods') == 100 and
                            terminal_cleanup['complete'] and not terminal_cleanup.get('live_children_killed') and
                            not (owner and owner.signals) and report.get('fresh_native_helpers_unchanged') and
                            report.get('all_source_bytes_modes_head_staged_index_unchanged') and
                            report.get('wrapper_baseline_and_archive_unchanged') and
                            not report.get('source_after_error') and report['elapsed_seconds'] <= 900)
    save()
    print(json.dumps({'passed': report['passed'], 'elapsed_seconds': report['elapsed_seconds'],
                      'source_unchanged': report.get('all_source_bytes_modes_head_staged_index_unchanged'),
                      'result': pin(out / 'RESULT.json')}), flush=True)
    sys.exit(0 if report['passed'] else 1)
