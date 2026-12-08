from pathlib import Path
from hashlib import sha256, sha1
import argparse, ctypes, json, os, re, signal, stat, subprocess, sys, time, traceback, shutil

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
        assert stat.S_IMODE(first.st_mode) == (0o500 if mode == '100755' else 0o400), name
        assert sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest() == blob, name
        rows.append({'path': name, 'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
                     'git_blob': blob, 'git_mode': mode, 'mode': stat.S_IMODE(first.st_mode)})
    rows.sort(key=lambda row: row['path'])
    assert len(rows) == len({row['path'] for row in rows}) and rows
    value = {'head': a.head, 'tree': a.tree, 'files': rows}
    path = out / (label + '.json')
    path.write_text(json.dumps(value, sort_keys=True, indent=2) + '\n')
    return value, dict(pin(path), files=len(rows), file_bytes=sum(x['bytes'] for x in rows))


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


BASELINE_SHA256 = '54b3f74e5a9d78d0250c5a065364b81834d38664c075579385b5069eb9fe7314'


def physical_pin(path, maximum=2 * 1024 * 1024 * 1024):
    remaining_seconds()
    assert path.is_absolute() and path.resolve(strict=True) == path
    assert path.is_relative_to(out), 'artifact is outside this new workflow output'
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    digest, count = sha256(), 0
    with os.fdopen(fd, 'rb') as stream:
        first = os.fstat(stream.fileno())
        assert stat.S_ISREG(first.st_mode) and first.st_nlink == 1 and 0 <= first.st_size <= maximum
        while True:
            remaining_seconds()
            chunk = stream.read(min(1024 * 1024, first.st_size + 1 - count))
            if not chunk:
                break
            digest.update(chunk)
            count += len(chunk)
            assert count <= first.st_size, 'artifact grew while hashing'
        last = os.fstat(stream.fileno())
    named = path.lstat()
    fields = lambda s: (s.st_dev, s.st_ino, s.st_mode, s.st_nlink, s.st_size, s.st_mtime_ns, s.st_ctime_ns)
    assert fields(first) == fields(last) == fields(named) and count == first.st_size
    remaining_seconds()
    return {'bytes': count, 'sha256': digest.hexdigest()}


def result_document(path):
    assert path.is_relative_to(out), 'result is outside this new workflow output'
    raw = regular_bytes(path)
    evidence[str(path.relative_to(out))] = bytes_pin(raw)
    return document(raw)


def read_workflow_environment():
    raw = regular_bytes(github_env, 16384)
    entries = {}
    for line in raw.decode('utf-8').splitlines():
        key, equal, value = line.partition('=')
        assert equal and key not in entries
        entries[key] = value
    expected = {'TMPDIR': str(tmp / 'hia-native-default-tmp'),
                'HIA_DEFAULT_OUTPUT': str(tmp / 'hia-native-default-install')}
    assert entries == expected, 'original workflow environment is incomplete or extended'
    assert Path(entries['TMPDIR']).is_dir()
    for key, value in entries.items():
        env[key] = value
    return bytes_pin(raw)


def audit_default_results():
    default_root = tmp / 'hia-native-default-install'
    actual = result_document(default_root / 'result.json')
    assert actual['passed'] is True
    assert actual['scope'] == 'ACTUAL_PUBLIC_PEP517_DEFAULT_AND_FALSE_NATIVE_BUILDS'
    assert actual['source_head'] == a.head
    assert actual['public_default_calls'] == actual['actual_native_builds'] == 2
    assert actual['reference_build_called'] is False and actual['terminal_source_unchanged'] is True
    assert [row['name'] for row in actual['cases']] == ['omitted', 'explicit-false']
    assert actual['whole_native_delivery_qualified'] is False and actual['worker_business_qualified'] is False
    native_rows = []
    public_wheels = []
    for index, row in enumerate(actual['cases']):
        case = default_root / row['name']
        assert row['config_settings_supplied'] is bool(index)
        assert row['config_settings'] == ({'hia.reference-wheel': 'false'} if index else None)
        assert row['qualified_first_cold_reused'] is bool(index)
        assert row['observed_reference_calls'] == []
        assert len(row['actual_native_adapter_calls']) == 1
        assert row['actual_native_adapter_calls'][0]['returned'] is True
        gate = result_document(case / 'artifact-gate/result.json')
        assert gate == row['artifact_gate'] and gate['passed'] is True
        assert gate['original_cli_cases'] == 7 and len(gate['cli']) == 7
        assert [entry['name'] for entry in gate['cli']] == [
            'help', 'version', 'capabilities', 'catalog', 'bad-command', 'check-assembly', 'import-assembly']
        assert all(entry['equal'] for entry in gate['cli'])
        assert gate['all_installed_native_members_identical'] is True
        assert gate['no_hosted_runtime_files'] is True and gate['terminal_inputs_unchanged'] is True
        assert gate['whole_native_delivery_qualified'] is False
        construction = case / 'work-0/release'
        adapter = result_document(construction / 'build.json')
        assert evidence[str((construction / 'build.json').relative_to(out))] == row['native_build_report']
        assert adapter['passed'] is True and adapter['source_head'] == a.head
        assert adapter['profile'] == 'complete-native-command-distribution'
        assert adapter['terminal_inputs_unchanged'] is True and adapter['qualification_granted_by_bridge'] is False
        native_path = construction / 'distribution.json'
        native = result_document(native_path)
        assert {key: adapter['native_receipt'][key] for key in ('bytes', 'sha256')} == evidence[str(native_path.relative_to(out))]
        assert Path(adapter['native_receipt']['path']) == native_path
        assert native['schema'] == 'hepta.hia.native-distribution-build.v1'
        assert native['scope'] == 'distribution' and native['passed'] is True
        assert native['native_distribution_qualified'] is True
        assert native['source_and_inputs_unchanged'] is True
        assert native['whole_worker_or_public_qualification_claimed'] is False
        assert native['cold_fresh'] is False  # Both adapter calls consume the first call's fresh physical cold.
        assert native['installed_rebuild_equal'] is True and native['installed_verify_passed'] is True
        assert len(native['stages']) == 8
        for stage, wanted in zip(native['stages'], baseline['native_stages']):
            assert stage['name'] == wanted['name']
            assert stage['wall_limit_seconds'] == wanted['seconds']
            assert stage['cleanup_wall_limit_seconds'] == wanted['cleanup']
            assert stage['executed'] is (stage['name'] != 'cold')
        wheel_report = result_document(construction / 'wheel/build.json')
        assert evidence[str((construction / 'wheel/build.json').relative_to(out))] == row['native_wheel_report']
        assert wheel_report['passed'] is True and wheel_report['zip_readback_verified'] is True
        assert wheel_report['source_and_package_fenced'] is True and wheel_report['published'] is True
        public_wheel = case / 'wheels/hia_core-0.3.0-py3-none-linux_x86_64.whl'
        published = physical_pin(public_wheel)
        assert published == gate['archive']['wheel']
        assert published == physical_pin(construction / 'wheel/hia_core-0.3.0-py3-none-linux_x86_64.whl')
        public_wheels.append(published)
        native_rows.append({'case': row['name'], 'adapter_report': row['native_build_report'],
                            'native_report': evidence[str(native_path.relative_to(out))],
                            'wheel_report': row['native_wheel_report'], 'wheel': published,
                            'same_campaign_first_cold_reused': bool(index), 'native_stages': 8,
                            'executed_native_stages': 7, 'original_cli_cases': 7,
                            'installed_members': gate['installed_members'],
                            'command_members': gate['command_members']})
    assert public_wheels[0] == public_wheels[1]
    assert actual['cases'][0]['actual_cold'] == actual['cases'][1]['actual_cold']
    assert actual['cases'][0]['actual_compiler'] == actual['cases'][1]['actual_compiler']
    work = default_root / 'omitted/work-0'
    cold = result_document(work / 'cold.json')
    assert evidence[str((work / 'cold.json').relative_to(out))] == actual['cases'][0]['actual_cold']
    assert cold['status'] == 'NATIVE_COLD_SELFHOST_REPLAY_PASS'
    assert cold['qualification_wall_limit_seconds'] == 180 and cold['cleanup_wall_limit_seconds'] == 3
    assert len(cold['phases']) == len({phase['id'] for phase in cold['phases']}) == 60
    assert len(cold['qualification_families']) == 19 and len(cold['checks']) == 14 and all(cold['checks'].values())
    assert all(p['returncode'] == 0 and p['cleanup_complete'] and p['sealed'] and
               p['node_count'] == p['nodes_retained'] for p in cold['phases'])
    assert cold['source_manifest'] and all(source_rows[name]['sha256'] == digest for name, digest in cold['source_manifest'].items())
    index = result_document(work / 'cold.generations.json')
    assert index['source_head'] == a.head and index['location_index_only'] is True
    assert index['hosted_qualification_claimed'] is False
    first_owner = result_document(work / 'cold.native-cold/distribution.json')
    assert first_owner['scope'] == 'cold_only' and first_owner['passed'] is True and first_owner['cold_fresh'] is True
    assert first_owner['native_distribution_qualified'] is False
    assert first_owner['source_and_inputs_unchanged'] is True
    assert [entry['name'] for entry in first_owner['stages']] == ['bootstrap', 'cold']
    assert all(entry['executed'] and entry['wall_limit_seconds'] == 360 and entry['cleanup_wall_limit_seconds'] == 3
               for entry in first_owner['stages'])
    return {'public_default_calls': 2, 'actual_native_builds': 2, 'fresh_cold_campaigns': 1,
            'formal_or_earlier_campaign_cold_reused': False, 'explicit_false_readmitted_same_first_cold': True,
            'whole_wheels_identical': True, 'reference_build_called': False,
            'terminal_source_unchanged': True, 'cases': native_rows,
            'first_cold_report': actual['cases'][0]['actual_cold'],
            'first_compiler': actual['cases'][0]['actual_compiler'],
            'first_cold_native_source_files': len(cold['source_manifest']),
            'native_cold_phases': 60, 'native_cold_families': 19,
            'complete_native_distribution_owner_reports': 2,
            'original_cli_cases_per_mode': 7, 'original_cli_comparisons_across_modes': 14,
            'individual_ordinary_and_installed_cli_invocations': 28,
            'whole_worker_business_qualified': False}


p = argparse.ArgumentParser(description='Original native-default workflow on the exact published F4.')
for name in ('source', 'output', 'head', 'tree', 'parent', 'python'):
    p.add_argument('--' + name, required=True)
p.add_argument('--expected-source-files', type=int, required=True)
p.add_argument('--expected-source-bytes', type=int, required=True)
a = p.parse_args()
assert sys.flags.isolated == 1 and sys.flags.optimize == 0 and sys.dont_write_bytecode
assert all(re.fullmatch('[0-9a-f]{40}', value) for value in (a.head, a.tree, a.parent))
src, out, py = Path(a.source), Path(a.output), Path(a.python)
assert src.is_absolute() and out.is_absolute() and py.is_absolute()
assert src.resolve(strict=True) == src and out.parent.resolve(strict=True) == out.parent
assert not out.is_relative_to(src) and not src.is_relative_to(out)
out.mkdir(mode=0o700, exist_ok=False)
tmp = out / 'tmp'
tmp.mkdir(mode=0o700)
os.umask(0o077)
github_env = out / 'workflow-environment.txt'
with github_env.open('xb'):
    pass
env = dict(os.environ)
cleared = []
for key in tuple(env):
    if key.startswith(('HEPTA_HIA_', 'HIA_', 'GITHUB_')) or key in ('PYTHONPATH', 'PYTHONHOME', 'PYTHONOPTIMIZE'):
        cleared.append(key)
        del env[key]
env.update(PATH=str(py.parent) + os.pathsep + os.environ['PATH'], TMPDIR=str(tmp),
           RUNNER_TEMP=str(tmp), GITHUB_WORKSPACE=str(src), GITHUB_ENV=str(github_env),
           PYTHONDONTWRITEBYTECODE='1', PIP_DISABLE_PIP_VERSION_CHECK='1', PIP_NO_INDEX='1',
           GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0', GIT_TERMINAL_PROMPT='0')
report = {'schema': 'hepta.audit.exact-native-default-workflow.v1', 'passed': False,
          'scope': 'Original default PEP517 omitted/false native builds, installations, rebuilds and wheel readback',
          'source_head': a.head, 'source_tree': a.tree, 'source_parent': a.parent,
          'expected_source_files': a.expected_source_files, 'expected_source_bytes': a.expected_source_bytes,
          'workflow': '.github/workflows/hia-native-default-install.yml',
          'workflow_python_requirement': '3.12.14', 'original_job_budget_seconds': 21600,
          'github_actions_execution': False, 'github_run_id': None, 'github_run_attempt': None,
          'steps': [], 'cleared_inherited_keys': sorted(cleared),
          'prerequisites_use_original_pinned_pip_command_offline': True,
          'all_original_run_blocks_unchanged': False,
          'whole_worker_business_qualified': False, 'whole_language_soundness_proved': False,
          'absolute_safety_proved': False, 'general_execution_authority_granted': False,
          'source_permissions_prepared_privately_as_original_workflow_requires': '0400 / 0500 files; 0700 directories',
          'original_prepare_block_still_executed_inside_total_budget': True}
started = time.monotonic()
deadline = started + 21600
before = before_seal = owner = wrapper_raw = baseline_raw = env_pin = None
evidence = {}
try:
    owner = WorkflowProcessOwner()
    report['process_owner'] = {'subreaper_enabled': True, 'completion_requires_kernel_echild': True,
                               'cleanup_budget_seconds': 3, 'privileged_namespace_isolation': False}
    wrapper_path = Path(__file__).absolute()
    wrapper_raw = regular_bytes(wrapper_path)
    report['wrapper'] = bytes_pin(wrapper_raw)
    baseline_path = wrapper_path.with_name('DEFAULT_BASELINE.json')
    baseline_raw = regular_bytes(baseline_path)
    assert sha256(baseline_raw).hexdigest() == BASELINE_SHA256
    baseline = document(baseline_raw)
    report['baseline'] = bytes_pin(baseline_raw)
    assert baseline['source'] == {'head': a.head, 'tree': a.tree, 'parent': a.parent,
                                  'files': a.expected_source_files, 'bytes': a.expected_source_bytes}
    before, bp = capture('INPUTS-before')
    before_seal = full_git_seal('INPUTS-before', before)
    report['source_before'], report['git_before'] = bp, before_seal
    source_rows = {row['path']: row for row in before['files']}
    for name, expected in baseline['critical_source_pins'].items():
        assert {key: source_rows[name][key] for key in expected} == expected, name
    workflow_raw = regular_bytes(src / report['workflow'])
    assert bytes_pin(workflow_raw) == {key: baseline['workflow'][key] for key in ('bytes', 'sha256')}
    report['workflow_pin'] = bytes_pin(workflow_raw)
    workflow_text = workflow_raw.decode('utf-8')
    assert re.findall(r"^          python-version: '([^']+)'$", workflow_text, re.M) == ['3.12.14']
    assert re.findall(r'^    timeout-minutes: (\d+)$', workflow_text, re.M) == ['360']
    scripts = blocks(workflow_text)
    assert len(scripts) == 4
    assert [{'name': name, **bytes_pin(script.encode())} for name, script in scripts] == baseline['run_blocks']
    assert Path(shutil.which('python', path=env['PATH'])).samefile(py)
    identity = subprocess.check_output([str(py), '-I', '-B', '-c',
        "import sys,json,importlib.metadata,jsonschema; assert sys.version_info[:3]==(3,12,14); "
        "names=['setuptools','wheel','jsonschema']; "
        "print(json.dumps({'version':sys.version,'executable':sys.executable,"
        "'dependencies':{n:importlib.metadata.version(n) for n in names}}))"],
        env=env, timeout=remaining_seconds())
    report['python_identity'] = document(identity)
    assert report['python_identity']['dependencies'] == baseline['dependencies']
    commands = {}
    for name in ('git', 'strace', 'as', 'objcopy', 'ld'):
        path = shutil.which(name, path=env['PATH'])
        assert path is not None
        version = subprocess.check_output([path, '--version'], env=env, stderr=subprocess.STDOUT,
                                          timeout=remaining_seconds())
        commands[name] = {'path': path, 'version': version.decode('utf-8', 'strict')}
    report['system_prerequisites'] = commands
    report['operator_host'] = {'uname': list(os.uname()), 'cpu_count': os.cpu_count(),
                               'cpu_affinity': sorted(os.sched_getaffinity(0)), 'umask': '0077'}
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
        print(json.dumps({'phase': name, 'state': 'started', 'fresh_native_default_window': i == 2}), flush=True)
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
        if i == 1:
            env_pin = read_workflow_environment()
            report['workflow_environment'] = env_pin
        remaining_seconds()
        print(json.dumps({'phase': name, 'state': 'passed', 'elapsed_seconds': row['elapsed_seconds']}), flush=True)
    report['all_original_run_blocks_unchanged'] = True
    report['all_original_run_blocks_passed'] = True
    report['default_distribution'] = audit_default_results()
    report['evidence'] = evidence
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
        report['all_source_bytes_modes_head_staged_entries_unchanged'] = before == after and semantic_before == semantic_after
        assert regular_bytes(wrapper_path) == wrapper_raw
        assert regular_bytes(baseline_path) == baseline_raw
        if env_pin is not None:
            assert bytes_pin(regular_bytes(github_env)) == env_pin
        report['wrapper_baseline_and_environment_unchanged'] = True
        remaining_seconds()
    except BaseException:
        report['source_after_error'] = traceback.format_exc()
    terminal_cleanup = owner.finish() if owner is not None else {'complete': False, 'observed_echild': False}
    report['terminal_process_ownership'] = terminal_cleanup
    report['elapsed_seconds'] = time.monotonic() - started
    report['passed'] = bool(not report.get('error') and report.get('all_original_run_blocks_passed') and
                            report.get('default_distribution', {}).get('actual_native_builds') == 2 and
                            terminal_cleanup['complete'] and not terminal_cleanup.get('live_children_killed') and
                            not (owner and owner.signals) and report.get('all_source_bytes_modes_head_staged_entries_unchanged') and
                            report.get('wrapper_baseline_and_environment_unchanged') and
                            not report.get('source_after_error') and report['elapsed_seconds'] <= 21600)
    save()
    print(json.dumps({'passed': report['passed'], 'elapsed_seconds': report['elapsed_seconds'],
                      'source_unchanged': report.get('all_source_bytes_modes_head_staged_entries_unchanged'),
                      'result': pin(out / 'RESULT.json')}), flush=True)
    sys.exit(0 if report['passed'] else 1)
