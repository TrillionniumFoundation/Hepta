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
p.add_argument('--workflow', choices=['original393', 'current-callers', 'merged-source'], required=True)
p.add_argument('--workflow-sha256', required=True)
a = p.parse_args()
assert re.fullmatch('[0-9a-f]{40}', a.head) and re.fullmatch('[0-9a-f]{40}', a.tree)
assert re.fullmatch('[0-9a-f]{64}', a.workflow_sha256)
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
spec = {
    'original393': ('.github/workflows/hia-original393-current-test-custody.yml', 1200, 4),
    'current-callers': ('.github/workflows/hia-current-caller-sources.yml', 600, 2),
    'merged-source': ('.github/workflows/hia-merged-source-controls.yml', 900, 8),
}[a.workflow]
report = {
    'schema': 'hepta.audit.exact-F4-source-workflow-blocks.v1', 'passed': False,
    'scope': 'Original source-control run blocks on a complete exact published checkout',
    'github_actions_execution': False, 'github_run_id': None, 'github_run_attempt': None,
    'source_head': a.head, 'source_tree': a.tree, 'workflow': spec[0],
    'source_parent': '17cd3de53a8da933cbe3425a3e5e11c2469c747e',
    'source_index_identity_scope': 'Index tree only; raw index byte equality is not claimed',
    'removed_environment_keys': sorted(removed_environment_keys),
    'original_job_budget_seconds': spec[1], 'steps': [],
    'current_product_execution_qualified': False, 'whole_native_stack_qualified': False,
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
    report['raw_commit_pin'] = pin(out / 'COMMIT.raw')
    workflow = src / spec[0]
    report['workflow_pin'] = pin(workflow)
    assert report['workflow_pin']['sha256'] == a.workflow_sha256
    workflow_text = workflow.read_text()
    assert re.findall(r'^    timeout-minutes: (\d+)$', workflow_text, re.M) == [str(spec[1] // 60)]
    scripts = blocks(workflow_text)
    assert len(scripts) == spec[2] and all(name for name, _ in scripts)
    identity = subprocess.check_output([str(py), '-I', '-B', '-c',
        "import sys,json,importlib.metadata; assert sys.version_info[:3]==(3,14,10); "
        "names=['jsonschema','setuptools','z3-solver']; print(json.dumps({'version':sys.version,"
        "'executable':sys.executable,'dependencies':{n:importlib.metadata.version(n) for n in names}}))"],
        env=env, timeout=remaining_seconds())
    report['python_identity'] = json.loads(identity)
    assert report['python_identity']['dependencies'] == {'jsonschema':'4.26.0','setuptools':'78.1.1','z3-solver':'4.15.4.0'}
    report['operator_host'] = {'uname': list(os.uname()), 'cpu_count': os.cpu_count(),
                               'cpu_affinity': sorted(os.sched_getaffinity(0)), 'umask': '0022'}
    for i, (name, script) in enumerate(scripts):
        remaining = remaining_seconds()
        stem = 'step-%02d' % i
        path = out / (stem + '.sh')
        path.write_text(script)
        row = {'name': name, 'timed_out': False, 'script': dict(pin(path), path=path.name),
               'timeout_seconds': remaining, 'started_after_seconds': time.monotonic() - started}
        report['steps'].append(row)
        save()
        print(json.dumps({'phase': name, 'state': 'started'}), flush=True)
        t = time.monotonic()
        try:
            with (out / (stem + '.stdout')).open('xb') as stdout, (out / (stem + '.stderr')).open('xb') as stderr:
                run_owned_workflow_step(owner,
                    ['/bin/bash', '--noprofile', '--norc', '-e', '-o', 'pipefail', str(path)],
                    cwd=src, env=env, stdout=stdout, stderr=stderr, deadline=deadline, row=row)
            remaining_seconds()
        finally:
            row.update(elapsed_seconds=time.monotonic() - t,
                       stdout=pin(out / (stem + '.stdout')), stderr=pin(out / (stem + '.stderr')))
            save()
        print(json.dumps({'phase': name, 'state': 'passed', 'elapsed_seconds': row['elapsed_seconds']}), flush=True)
    report['all_original_run_blocks_passed'] = True
except BaseException:
    report['error'] = traceback.format_exc()
finally:
    terminal_cleanup = owner.finish() if owner is not None else {'complete': False, 'observed_echild': False}
    report['terminal_process_ownership'] = terminal_cleanup
    try:
        assert terminal_cleanup['complete'], 'descendant custody unconfirmed before source sealing'
        after, ap = capture('INPUTS-after')
        report['source_after'] = ap
        report['all_source_bytes_modes_head_index_unchanged'] = before is not None and before == after
        assert git('cat-file', 'commit', a.head) == raw_commit
        report['raw_commit_before_after_equal'] = True
    except BaseException:
        report['source_after_error'] = traceback.format_exc()
    after_source_cleanup = owner.finish() if owner is not None else {'complete': False, 'observed_echild': False}
    report['terminal_process_ownership_after_source_seal'] = after_source_cleanup
    report['elapsed_seconds'] = time.monotonic() - started
    report['passed'] = bool(not report.get('error') and report.get('all_original_run_blocks_passed') and
                            terminal_cleanup['complete'] and terminal_cleanup['observed_echild'] and
                            not terminal_cleanup.get('live_children_killed') and not terminal_cleanup.get('remaining_direct_children') and
                            after_source_cleanup['complete'] and after_source_cleanup['observed_echild'] and
                            not after_source_cleanup.get('live_children_killed') and not after_source_cleanup.get('remaining_direct_children') and
                            not (owner and owner.signals) and report.get('raw_commit_before_after_equal') and
                            report.get('all_source_bytes_modes_head_index_unchanged') and
                            report['elapsed_seconds'] <= spec[1])
    save()
    print(json.dumps({'passed': report['passed'], 'elapsed_seconds': report['elapsed_seconds'],
                      'source_unchanged': report.get('all_source_bytes_modes_head_index_unchanged'),
                      'result': pin(out / 'RESULT.json')}), flush=True)
    sys.exit(0 if report['passed'] else 1)
