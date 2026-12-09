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
p.add_argument('--group', choices=['source-components', 'bare-six'], required=True)
a = p.parse_args()
assert a.head == '18fe607db5f0c0b0b1ff950c7115e5d15e282095'
assert a.tree == 'd7a247203c0a9237d73e170483f6de5a1235ad39'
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
spec = ('.github/workflows/hia-core.yml', 21600, 12) if a.group == 'source-components' else (None, 1800, 1)
report = {
    'schema': 'hepta.audit.exact-published-successor-source12.v1', 'passed': False,
    'scope': 'Selected complete original Source12 protocols on the exact published successor; not the entire hia-core job',
    'group': a.group, 'github_actions_execution': False, 'github_run_id': None, 'github_run_attempt': None,
    'source_head': a.head, 'source_tree': a.tree,
    'source_parent': '2586e821a936bb980fb884f3b0cab641f037eb0c',
    'original_hia_core_job': 'source' if a.group == 'source-components' else None,
    'original_job_budget_seconds': 21600 if a.group == 'source-components' else None,
    'original_job_budget_origin': 'GitHub documented default: no explicit timeout-minutes in this source job' if a.group == 'source-components' else None,
    'operator_budget_seconds': spec[1],
    'bare_six_old_subprocess_timeout': None, 'bare_six_old_aggregate_timeout': None,
    'bare_six_cap_is_new_stricter_operator_limit': a.group == 'bare-six',
    'bare_six_repeats_same_six_as_two_public_protocols': a.group == 'bare-six',
    'removed_environment_keys': sorted(removed_environment_keys), 'steps': [], 'step_errors': [],
    'full_original_hia_core_job_qualified': False, 'whole_native_stack_qualified': False,
    'whole_worker_qualified': False, 'old611_result_inherited': False,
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



def selected_records(plan, workflow_text):
    source = plan['source']
    assert source == {'commit': a.head, 'tree': a.tree, 'parent': report['source_parent'], 'files': 9324, 'bytes': 600353343}
    if a.group == 'bare-six':
        argv = plan['bare_original_six']['argv']
        assert argv == ['${PYTHON}', '-B', 'tools/run_hia_unittest_gate.py',
            'tests.test_hia_service_verification_imports.ServiceVerificationImportSourceTests',
            'tests.test_hia_service_verification_native.ServiceVerificationSourceTests']
        assert plan['bare_original_six']['old_operator_runner']['subprocess_timeout'] is None
        assert plan['bare_original_six']['old_operator_runner']['aggregate_timeout_in_runner'] is None
        return [{'name': 'Original bare six methods, with a new stricter operator cap',
                 'run': 'python ' + ' '.join(argv[1:]) + '\n', 'env': {},
                 'condition': None, 'explicit_step_budget_seconds': None,
                 'is_original_yaml_step': False, 'expected_unique_methods': 6}]
    all_lines = workflow_text.splitlines()
    source_start = all_lines.index('  source:')
    source_end = next(i for i in range(source_start + 1, len(all_lines))
                      if all_lines[i].startswith('  ') and not all_lines[i].startswith('   ') and all_lines[i].endswith(':'))
    source_job = all_lines[source_start:source_end]
    assert not any(line.startswith('    timeout-minutes:') for line in source_job)
    assert "          python-version: '3.14'" in source_job
    chosen = plan['source_prerequisites'] + [row for row in plan['selected_original_steps'] if row['job'] == 'source']
    assert len(plan['source_prerequisites']) == 6 and len(chosen) == 12
    assert [row['line'] for row in chosen] == [11, 13, 20, 21, 22, 23, 825, 845, 863, 882, 896, 903]
    result = []
    for number, row in enumerate(chosen):
        block = all_lines[row['line'] - 1:row['end_line']]
        assert '\n'.join(block) + '\n' == row['original_yaml_block']
        run, condition, step_env, step_cap = None, None, {}, None
        for i, line in enumerate(block):
            if line.startswith('        if: '):
                condition = line[len('        if: '):]
            if line.startswith('        timeout-minutes: '):
                step_cap = int(line[len('        timeout-minutes: '):]) * 60
            if line.startswith('        env:'):
                for item in block[i + 1:]:
                    if not item.startswith('          '):
                        break
                    key, value = item[10:].split(':', 1)
                    step_env[key] = value.strip()
            if line.startswith('        run:') or (i == 0 and line.startswith('      - run:')):
                value = line.split('run:', 1)[1].strip()
                if value == '|':
                    body = []
                    for item in block[i + 1:]:
                        if item and not item.startswith('          '):
                            break
                        body.append(item[10:] if item else '')
                    run = '\n'.join(body) + '\n'
                else:
                    assert value and not value.startswith(('>', '|'))
                    run = value + '\n'
        assert run == row['run'] and step_env == row['env'] and step_cap == row['explicit_step_budget_seconds']
        assert pin_bytes(run.encode()) == {'bytes': row['script']['bytes'], 'sha256': row['script']['sha256']}
        if number < 6:
            assert condition is None and step_cap is None
        else:
            assert step_cap == 1800 and condition in ('always()', "${{ !cancelled() && steps.source_prerequisites.outcome == 'success' }}")
        result.append(dict(row, condition=condition, is_original_yaml_step=True))
    return result

def pin_bytes(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}

before = None
owner = None
try:
    owner = WorkflowProcessOwner()
    report['process_owner'] = {'subreaper_enabled': True, 'completion_requires_kernel_echild': True,
                               'cleanup_budget_seconds': 3, 'privileged_namespace_isolation': False}
    before, bp = capture('INPUTS-before')
    assert bp['files'] == 9324 and bp['file_bytes'] == 600353343
    assert bp['sha256'] == '4c23c067b832854d15d17d33677ac0df11ebf64428c26ff6bfbe527534853caf'
    report['source_before'] = bp
    raw_commit = git('cat-file', 'commit', a.head)
    assert sha1(b'commit ' + str(len(raw_commit)).encode() + b'\0' + raw_commit).hexdigest() == a.head
    parents = [line[7:].decode() for line in raw_commit.split(b'\n\n', 1)[0].splitlines() if line.startswith(b'parent ')]
    assert parents == [report['source_parent']]
    (out / 'COMMIT.raw').write_bytes(raw_commit)
    plan_path = Path(a.plan)
    report['plan_pin'] = pin(plan_path)
    assert report['plan_pin'] == {'bytes': 20151, 'sha256': '2360b3bc94a26cea33b52bd4216147d13f291b8d2b9ef74a0e6d269487115c19'}
    plan = json.loads(plan_path.read_bytes())
    workflow = src / '.github/workflows/hia-core.yml'
    report['workflow_pin'] = pin(workflow)
    assert report['workflow_pin'] == {'bytes': 260885, 'sha256': 'c1eea8fd07df97c0f9088714b0481dd589bc8e253ddb1eead3d7f9bb08c87f65'}
    records = selected_records(plan, workflow.read_text())
    assert len(records) == spec[2]
    identity = subprocess.check_output([str(py), '-I', '-B', '-c',
        "import sys,json,importlib.metadata; assert sys.version_info[:3]==(3,14,4); "
        "names=['jsonschema','setuptools','z3-solver']; print(json.dumps({'version':sys.version,"
        "'executable':sys.executable,'prefix':sys.prefix,'dependencies':{n:importlib.metadata.version(n) for n in names}}))"],
        env=env, timeout=remaining_seconds())
    report['python_identity'] = json.loads(identity)
    assert report['python_identity']['prefix'] == str(py.parent.parent)
    assert report['python_identity']['dependencies'] == {'jsonschema':'4.26.0','setuptools':'78.1.1','z3-solver':'4.15.4.0'}
    report['operator_host'] = {'uname': list(os.uname()), 'cpu_count': os.cpu_count(),
                               'cpu_affinity': sorted(os.sched_getaffinity(0)), 'umask': '0022'}
    prerequisite_success = False
    for i, record in enumerate(records):
        remaining_seconds()
        condition = record['condition']
        if a.group == 'bare-six':
            permitted = True
        elif i < 6:
            permitted = not report['step_errors']
        elif condition == 'always()':
            permitted = True
        else:
            permitted = prerequisite_success
        row = {'name': record['name'], 'condition': condition, 'is_original_yaml_step': record['is_original_yaml_step'],
               'original_step_budget_seconds': record['explicit_step_budget_seconds'], 'timed_out': False}
        report['steps'].append(row)
        if not permitted:
            row.update(status='NOT_EXECUTED_ORIGINAL_CONDITION_FALSE', reason='source prerequisites did not succeed')
            save()
            continue
        t = time.monotonic()
        phase_deadline = min(deadline, t + record['explicit_step_budget_seconds']) if record['explicit_step_budget_seconds'] else deadline
        stem = 'step-%02d' % i
        path = out / (stem + '.sh')
        path.write_text(record['run'])
        phase_env = dict(env)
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
        if i == 5 and a.group == 'source-components':
            prerequisite_success = all(s['status'] == 'PASSED' for s in report['steps'])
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
                            not (owner and owner.signals) and
                            report.get('all_source_bytes_modes_head_index_tree_unchanged') and report['elapsed_seconds'] <= spec[1])
    save()
    print(json.dumps({'passed': report['passed'], 'elapsed_seconds': report['elapsed_seconds'],
                      'source_unchanged': report.get('all_source_bytes_modes_head_index_tree_unchanged'),
                      'result': pin(out / 'RESULT.json')}), flush=True)
    sys.exit(0 if report['passed'] else 1)
