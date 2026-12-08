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

def select_original_steps(workflow_raw):
    lines = workflow_raw.decode().splitlines()
    all_steps = []
    for i, line in enumerate(lines):
        if not line.startswith('      - name: '):
            continue
        end = i + 1
        while end < len(lines) and (not lines[end].startswith('      - ')):
            end += 1
        segment = lines[i:end]
        if '        run: |' not in segment:
            continue
        at = segment.index('        run: |')
        body = []
        for one in segment[at + 1:]:
            if not one:
                body.append('')
                continue
            if not one.startswith('          '):
                break
            body.append(one[10:])
        identifier = next((one[12:] for one in segment if one.startswith('        id: ')), None)
        all_steps.append({'name': line[14:], 'id': identifier, 'always': '        if: always()' in segment, 'script': '\n'.join(body) + '\n'})
    start = next((i for i, row in enumerate(all_steps) if row['id'] == 'inputs'))
    last = next((i for i, row in enumerate(all_steps) if row['id'] == 'delivery'))
    steps = all_steps[start:last + 1]
    assert len(steps) == 15 and [row['id'] for row in steps] == ['inputs', 'source_capture', 'tracing', 'preseed', 'direct_edges', 'digest_memo', 'preparation', 'preparation_products', None, None, 'authoring', 'construction', 'bootstrap', 'frontend', 'delivery']
    assert not any(('${{' in row['script'] for row in steps))
    original_delivery = steps[-1]['script']
    schema_before = "'schema': 'hepta.hia.native-source-derivation-delivery.v1'"
    schema_after = "'schema': 'hepta.audit.operator-native-derivation-delivery.v1'"
    fields_before = "'github_run_id': os.environ['GITHUB_RUN_ID'], 'github_run_attempt': os.environ['GITHUB_RUN_ATTEMPT']"
    fields_after = "'github_run_id': None, 'github_run_attempt': None,\n          'operator_execution': operator_execution,\n          'original_github_delivery_block_executed': False"
    metadata = "receipt_path = Path(os.environ['HIA_OPERATOR_EXECUTION_RECEIPT'])\nreceipt_raw = receipt_path.read_bytes()\nexecution_receipt = json.loads(receipt_raw)\nassert execution_receipt['schema'] == 'hepta.audit.operator-execution-binding.v1'\nassert execution_receipt['source'] == {'head': identity['head'], 'tree': identity['tree'], 'path': str(source)}\nlaunch_response = json.loads(execution_receipt['launch_response'])\nassert launch_response['audit_recorded'] is True\noperator_execution = launch_response['job']\nassert operator_execution['host'] == 'ai395'\nassert operator_execution['execution_mode'] == 'operator'\nassert operator_execution['launch_state'] == 'launched'\nassert operator_execution['idempotency_key'] == os.environ['HIA_OPERATOR_KEY']\nassert len(operator_execution['request_digest']) == 64 and all(c in '0123456789abcdef' for c in operator_execution['request_digest'])\nassert operator_execution['id'] and operator_execution['launch_error'] is None\noperator_execution = dict(operator_execution, launch_receipt={\n    'path': str(receipt_path), 'bytes': len(receipt_raw), 'sha256': sha256(receipt_raw).hexdigest()})\n"
    anchor = 'def pin(path):\n'
    assert original_delivery.count(schema_before) == original_delivery.count(fields_before) == original_delivery.count(anchor) == 1
    operator_delivery = original_delivery.replace(schema_before, schema_after, 1).replace(fields_before, fields_after, 1).replace(anchor, metadata + anchor, 1)
    steps[-1] = dict(steps[-1], script=operator_delivery, original_script=original_delivery, operator_delivery_metadata_adapted=True)
    return (steps, original_delivery)


p = argparse.ArgumentParser()
p.add_argument('--source', required=True)
p.add_argument('--expected-head', required=True)
p.add_argument('--expected-tree', required=True)
p.add_argument('--source-files', type=int, required=True)
p.add_argument('--source-bytes', type=int, required=True)
p.add_argument('--output', required=True)
p.add_argument('--observer', required=True)
p.add_argument('--operator-launch-receipt', required=True)
p.add_argument('--operator-key', required=True)
p.add_argument('--python', default='/home/qq/hia-audit-96e358051fdd-backend-native-venv312/bin/python')
a = p.parse_args()
started = time.monotonic()
deadline = started + 1200.0
a.head, a.tree = a.expected_head, a.expected_tree
assert re.fullmatch('[0-9a-f]{40}', a.head) and re.fullmatch('[0-9a-f]{40}', a.tree)
assert a.source_files > 0 and a.source_bytes > 0
src, out, py = Path(a.source), Path(a.observer), Path(a.python)
output, operator_receipt = Path(a.output), Path(a.operator_launch_receipt)
assert all(p.is_absolute() for p in (src,out,py,output,operator_receipt))
assert src.resolve(strict=True) == src and not src.is_symlink()
assert not out.is_relative_to(src) and not output.is_relative_to(src)
assert not output.exists() and not output.is_symlink()
out.mkdir(mode=0o700, exist_ok=False)
tmp = out/'tmp'; tmp.mkdir(mode=0o700)
os.umask(0o022)
env = dict(os.environ, PATH=str(py.parent) + os.pathsep + os.environ['PATH'],
    TMPDIR=str(tmp), RUNNER_TEMP=str(tmp), PYTHONDONTWRITEBYTECODE='1',
    GITHUB_WORKSPACE=str(src), HIA_EXPECTED_HEAD=a.head, HIA_DERIVATION=str(output),
    HIA_OPERATOR_EXECUTION_RECEIPT=str(operator_receipt), HIA_OPERATOR_KEY=a.operator_key,
    GIT_OPTIONAL_LOCKS='0')
for key in tuple(env):
    if key.startswith(('HEPTA_HIA_','HIA_SAFE_CORE_ARTIFACT_')) or key in ('GITHUB_RUN_ID','GITHUB_RUN_ATTEMPT','GITHUB_ACTIONS'):
        env.pop(key)
observer_script = Path(__file__).resolve(strict=True)
observer_raw = observer_script.read_bytes()
report = {
    'schema': 'hepta.audit.exact-source-operator-native-derivation-observer.v4',
    'passed': False, 'source': str(src), 'head': a.head, 'tree': a.tree,
    'output': str(output), 'observer': str(out), 'operator_launch_receipt': str(operator_receipt),
    'original_aggregate_budget_seconds': 1200, 'original_constructor_budget_seconds': [180,3,360],
    'initial_and_final_complete_source_seals_inside_aggregate_deadline': True,
    'operator_unit_terminal_verification_required': True,
    'first_fourteen_original_workflow_run_blocks_unmodified': True,
    'original_github_delivery_block_executed': False,
    'operator_delivery_metadata_only_adapted': True,
    'github_run_id': None, 'github_run_attempt': None,
    'final_delivery_commit_created': False, 'final_head_fresh_cold_qualified': False,
    'whole_worker_qualified': False, 'phases': [],
    'owner_source': {'bytes': 17231, 'sha256': 'd96db5898534a1e67d2fb9ab3e1406d68d1350dbfb96018f84e6f80a65b1be60'},
    'selector_source': {'bytes': 14283, 'sha256': 'd7875f6cb6893ebf8c6ae8638c47ad9e110bf5a52367eb78a14fcc9210d26a8b'},
}
before = None
owner = None
workflow_raw = None
workflow = src/'.github/workflows/hia-native-source-derivation.yml'
try:
    owner = WorkflowProcessOwner()
    report['process_owner'] = {'subreaper_enabled': True, 'completion_requires_kernel_echild': True,
        'cleanup_budget_seconds': 3, 'privileged_namespace_isolation': False}
    before, before_pin = capture('INPUTS-before')
    assert before_pin['files'] == a.source_files and before_pin['file_bytes'] == a.source_bytes
    report['source_before'] = before_pin
    workflow_raw = workflow.read_bytes()
    assert len(workflow_raw) == 32985 and sha256(workflow_raw).hexdigest() == 'd434e41fc4ebe684f95c0e789de732657b3667d125da967d491315ac6ceb3dd0'
    assert re.findall(r'^    timeout-minutes: (\d+)$', workflow_raw.decode(), re.M) == ['20']
    steps, original_delivery = select_original_steps(workflow_raw)
    with (out/'14-delivery-original-github-not-executed.sh').open('x') as stream:
        stream.write(original_delivery)
    identity = subprocess.check_output([str(py), '-I', '-B', '-c',
        "import sys,json,importlib.metadata as m;assert sys.version_info[:3]==(3,12,14);"
        "assert m.version('jsonschema')=='4.26.0';print(json.dumps({'version':sys.version,"
        "'executable':sys.executable,'jsonschema':m.version('jsonschema')}))"],
        env=env,timeout=remaining_seconds())
    report['python'] = json.loads(identity)
    plan = {
        'schema': 'hepta.audit.operator-native-workflow-plan.v4', 'source':str(src),
        'head':a.head,'tree':a.tree,'workflow':str(workflow.relative_to(src)),
        'workflow_sha256':sha256(workflow_raw).hexdigest(),'python':report['python'],
        'aggregate_original_ci_seconds':1200,'constructor_original_work_cleanup_outer_seconds':[180,3,360],
        'first_fourteen_original_run_blocks_unmodified':True,'original_github_delivery_block_executed':False,
        'operator_delivery_metadata_only_adapted':True,'operator_launch_receipt':str(operator_receipt),
        'steps':steps,'source_input_files':before['files'],
        'observer_script':dict(pin(observer_script),path=str(observer_script)),
        'owner':report['owner_source'], 'initial_source_capture_included_in_absolute_deadline':True,
    }
    with (out/'PLAN.json').open('x') as stream:
        json.dump(plan,stream,sort_keys=True,indent=2);stream.write('\n')
    report['plan'] = dict(pin(out/'PLAN.json'),path=str(out/'PLAN.json'))
    failed = False
    for number, step in enumerate(steps):
        label = '%02d-' % number + (step['id'] or ('page_controls' if number == 8 else 'worker_controls'))
        if failed:
            report['phases'].append({'label':label,'name':step['name'],
                'status':'SKIPPED_AFTER_ORIGINAL_FAILURE','executed':False})
            continue
        if time.monotonic() >= deadline:
            report['phases'].append({'label':label,'name':step['name'],
                'status':'AGGREGATE_CI_DEADLINE_EXHAUSTED','executed':False})
            failed = True
            continue
        script = out/(label+'.sh')
        with script.open('x') as stream:
            stream.write(step['script'])
        command = ['/bin/bash','--noprofile','--norc','-e','-o','pipefail',str(script)]
        row = {'label':label,'name':step['name'],'executed':True,'timed_out':False,
            'command':command,'script_sha256':sha256(step['script'].encode()).hexdigest(),
            'source_head':a.head,'source_tree':a.tree,
            'elapsed_before_seconds':time.monotonic()-started}
        with (out/(label+'-start.json')).open('x') as stream:
            json.dump(row,stream,sort_keys=True,indent=2);stream.write('\n')
        print(json.dumps({'phase':label,'state':'STARTED','elapsed_seconds':time.monotonic()-started}),flush=True)
        t = time.monotonic()
        try:
            with (out/(label+'.stdout')).open('xb') as stdout, (out/(label+'.stderr')).open('xb') as stderr:
                run_owned_workflow_step(owner,command,cwd=src,env=env,stdout=stdout,stderr=stderr,
                    deadline=deadline,row=row)
            remaining_seconds()
            row['status'] = 'PASSED'
        except BaseException:
            row['status'] = 'FAILED'
            row['error'] = traceback.format_exc()
            failed = True
        finally:
            row['elapsed_seconds'] = time.monotonic()-t
            row['phase_finished_within_absolute_deadline'] = time.monotonic() <= deadline
            row['logs'] = {s:dict(pin(out/(label+'.'+s)),path=str(out/(label+'.'+s))) for s in ('stdout','stderr')}
            with (out/(label+'-result.json')).open('x') as stream:
                json.dump(row,stream,sort_keys=True,indent=2);stream.write('\n')
            report['phases'].append(row)
            save()
        print(json.dumps({'phase':label,'state':row['status'],'exit_code':row.get('exit_code'),
            'elapsed_seconds':row['elapsed_seconds']}),flush=True)
    report['all_fifteen_operator_run_blocks_passed'] = (not failed and len(report['phases']) == 15
        and all(row['status']=='PASSED' for row in report['phases']))
except BaseException:
    report['error'] = traceback.format_exc()
finally:
    cleanup = owner.finish() if owner is not None else {'complete':False,'observed_echild':False}
    report['terminal_process_ownership_before_source_seal'] = cleanup
    try:
        assert cleanup['complete'], 'descendant custody unconfirmed before full source sealing'
        after, after_pin = capture('INPUTS-after')
        report['source_after'] = after_pin
        assert before is not None and before == after
        assert workflow_raw is not None and workflow.read_bytes() == workflow_raw
        assert observer_script.read_bytes() == observer_raw
        report['source_before_after_equal'] = True
    except BaseException:
        report['source_before_after_equal'] = False
        report['source_error'] = traceback.format_exc()
    terminal = owner.finish() if owner is not None else {'complete':False,'observed_echild':False}
    report['terminal_process_ownership'] = terminal
    report['aggregate_seconds'] = time.monotonic()-started
    report['complete_source_sealing_within_original_deadline'] = report['aggregate_seconds'] <= 1200.0
    report['passed'] = bool(not report.get('error') and report.get('all_fifteen_operator_run_blocks_passed')
        and report.get('source_before_after_equal') and cleanup['complete'] and terminal['complete']
        and not cleanup.get('live_children_killed') and not terminal.get('live_children_killed')
        and not (owner and owner.signals) and report['complete_source_sealing_within_original_deadline'])
    save()
    print(json.dumps({'passed':report['passed'],'head':a.head,'tree':a.tree,
        'elapsed_seconds':report['aggregate_seconds'],'report':dict(pin(out/'RESULT.json'),path=str(out/'RESULT.json'))}),flush=True)
    sys.exit(0 if report['passed'] else 1)
