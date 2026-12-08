from pathlib import Path
from hashlib import sha256, sha1
from types import SimpleNamespace
import ast, ctypes, json, os, re, signal, stat, subprocess, sys, time, traceback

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


a=SimpleNamespace(head='22e4774671cbf66cf92a9e1abe615e99b08c5a0e',tree='79a1408c3389be862f1c555d6f30fc03b2bece89')
src=Path('/home/qian-qi/hia-audit-96e358051fdd-backend-native05-successor-v1/source')
py=Path('/home/qian-qi/hia-audit-96e358051fdd-backend-F2-native-private-preparation-v1/venv/bin/python')
out=Path('/home/qian-qi/hia-audit-96e358051fdd-backend-native05-source-admission-controls-v1')
out.mkdir(mode=0o700);tmp=out/'tmp';tmp.mkdir(mode=0o700)
env=dict(os.environ,PATH=str(py.parent)+os.pathsep+os.environ['PATH'],TMPDIR=str(tmp),PYTHONDONTWRITEBYTECODE='1',GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0')
for key in tuple(env):
    if key in ('PYTHONPATH','PYTHONHOME','PYTHONOPTIMIZE') or key.startswith(('HEPTA_HIA_','HIA_')):env.pop(key)
selectors=['tests.test_hia_current_source_generation','tests.test_hia_merge_source_history','tests.test_hia_core_source_domains','tests.test_hia_integrated_workflow']
command=[str(py),'-B','tools/run_hia_unittest_gate.py',*selectors]
report={'schema':'hepta.audit.native05-successor-source-admission-controls.v1','private_checkpoint':True,'source_head':a.head,'source_tree':a.tree,'operator_component_cap_seconds':300,'full_original_merged_workflow_qualified':False,'native_pipeline_qualified':False,'selectors':selectors,'command':command,'steps':[],'errors':[]}
started=time.monotonic();deadline=started+300
owner=WorkflowProcessOwner()
try:
    before,report['source_before']=capture('INPUTS-before')
    assert report['source_before']['files']==9324 and report['source_before']['file_bytes']==600285342
    assert report['source_before']['sha256']=='2ef9c5c4e71e4f0a0ffa052f83ffdaeb3ebceb5f1748b5cf93fa062b8dd28d19'
    (out/'COMMIT.raw').write_bytes(git('cat-file','commit',a.head))
    row={'status':'RUNNING','timed_out':False};report['steps'].append(row);save()
    try:
        with (out/'controls.stdout').open('xb') as stdout,(out/'controls.stderr').open('xb') as stderr:
            run_owned_workflow_step(owner,command,cwd=src,env=env,stdout=stdout,stderr=stderr,deadline=deadline,row=row)
        remaining_seconds();row['status']='PASSED'
    except BaseException:
        row['status']='FAILED';report['errors'].append(traceback.format_exc())
    row['stdout']=pin(out/'controls.stdout');row['stderr']=pin(out/'controls.stderr')
finally:
    report['terminal_process_ownership']=owner.finish()
    try:
        after,report['source_after']=capture('INPUTS-after')
        report['all_source_bytes_modes_head_index_tree_unchanged']=before==after
        assert report['all_source_bytes_modes_head_index_tree_unchanged']
        assert git('cat-file','commit',a.head)==(out/'COMMIT.raw').read_bytes()
        remaining_seconds()
    except BaseException:report['errors'].append(traceback.format_exc())
    report['terminal_process_ownership_after_source_seal']=owner.finish()
    report['elapsed_seconds']=time.monotonic()-started
    report['passed']=bool(report['steps'] and report['steps'][0]['status']=='PASSED' and not report['errors'] and all(report[key]['complete'] and report[key]['observed_echild'] and not report[key]['live_children_killed'] for key in ('terminal_process_ownership','terminal_process_ownership_after_source_seal')) and report['elapsed_seconds']<=300)
    save()
print(json.dumps({'passed':report['passed'],'output':str(out),'result':pin(out/'RESULT.json')},sort_keys=True))
raise SystemExit(0 if report['passed'] else 1)
