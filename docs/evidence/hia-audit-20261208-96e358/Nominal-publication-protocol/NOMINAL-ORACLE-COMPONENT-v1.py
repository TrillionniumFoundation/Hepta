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

import base64
OUT=Path('/home/qian-qi/hia-audit-96e358051fdd-backend-F4-nominal-oracle-component-v1')
COMPONENT=Path('/home/qian-qi/hia-audit-96e358051fdd-backend-F4-store-worker-component-v1')
SOURCE=COMPONENT/'fixture-source'
NATIVE=Path('/home/qian-qi/hia-audit-96e358051fdd-backend-F4-native18-v1')
PREP=base64.b64decode('IiIiUmVjcmVhdGUgb25seSB0aGUgdGhyZWUgb3JpZ2luYWwgcmVmZXJlbmNlIGltYWdlcywgYm91bmQgdG8gdGhlIG9yaWdpbmFsIENvcmUgYnVpbGQgcmVjZWlwdHMuIiIiCmZyb20gcGF0aGxpYiBpbXBvcnQgUGF0aApmcm9tIGhhc2hsaWIgaW1wb3J0IHNoYTI1NgppbXBvcnQganNvbgppbXBvcnQgb3MKaW1wb3J0IHN0YXQKaW1wb3J0IHN5cwoKZnJvbSB0b29scy5oaWFfY29sZF9jb21waWxlciBpbXBvcnQgcmVhZF9jb2xkX2J1aWxkX2lucHV0cwpmcm9tIHRvb2xzLmJ1aWxkX2hpYV9ub21pbmFsX2NvbnN0cnVjdG9yIGltcG9ydCBDT01QT05FTlRTCmZyb20gdG9vbHMuYnVpbGRfaGlhX25vbWluYWxfanNvbiBpbXBvcnQgYWRtaXRfY29tcGlsZV9yZWNlaXB0CmZyb20gdG9vbHMucXVhbGlmeV9oaWFfc2VsZmhvc3QgaW1wb3J0IGNvbXBpbGVfc3RhZ2UKCm5hdGl2ZSwgb3V0cHV0ID0gKFBhdGgodmFsdWUpLnJlc29sdmUoKSBmb3IgdmFsdWUgaW4gc3lzLmFyZ3ZbMTpdKQpyb290ID0gUGF0aC5jd2QoKS5yZXNvbHZlKCkKYXNzZXJ0IHJvb3QgPT0gUGF0aCgnL2hvbWUvcWlhbi1xaS9oaWEtYXVkaXQtOTZlMzU4MDUxZmRkLWJhY2tlbmQtRjQtc3RvcmUtd29ya2VyLWNvbXBvbmVudC12MS9maXh0dXJlLXNvdXJjZScpCmNvcmVfcGF0aCA9IG5hdGl2ZSAvICd0bXAvY29yZS1lZGl0L2J1aWxkLmpzb24nCmNvcmVfcmF3ID0gY29yZV9wYXRoLnJlYWRfYnl0ZXMoKQphc3NlcnQgbGVuKGNvcmVfcmF3KSA9PSA5ODQxOSBhbmQgc2hhMjU2KGNvcmVfcmF3KS5oZXhkaWdlc3QoKSA9PSAnYTUwZGY2M2UyMDUyNWM4ZjdhM2E4M2YyNzdhOGNkNmUxOTJlN2RkNWM3M2U3MWVhYWU5OWQ3Yjk3MWNlMjUwNycKY29yZSA9IGpzb24ubG9hZHMoY29yZV9yYXcpCmNvbGQgPSByZWFkX2NvbGRfYnVpbGRfaW5wdXRzKG5hdGl2ZSAvICd0bXAvaGlhLWNvbGQuanNvbicpCmFzc2VydCBjb2xkLnNvdXJjZV9oZWFkID09ICcwMTcyNDJmMWIwNDY0MTQ5MjM3MTY1NzcyYTFkODNmYjAxZmJlM2NhJwphc3NlcnQgc2hhMjU2KGNvbGQuY29tcGlsZXJfYnl0ZXMpLmhleGRpZ2VzdCgpID09IGNvcmVbJ2NvbXBpbGVyX3NoYTI1NiddID09ICcwY2Q1MjBmNTk2MGE4NzkzMTNkNGY5M2M3NjBiMDBkYjVjYTczOTg4ZDQxYjMwYjFjYzRlZThjNjYwMTRkYWQyJwphc3NlcnQgc2hhMjU2KGNvbGQucmVwb3J0X2J5dGVzKS5oZXhkaWdlc3QoKSA9PSBjb3JlWydjb2xkX3JlcG9ydF9zaGEyNTYnXSA9PSAnOTQwMjE2NTg4MmI3ZmU2YzBiMzAxOGVmOTBiODEyZmY1NDJhNDAxODIyNzEyZDQwZGUxZWZiMjI2MGYyMTcxZCcKcm9sZXMgPSB7cm9sZTogQ09NUE9ORU5UU1tyb2xlXSBmb3Igcm9sZSBpbiAoJ293bmVyJywgJ3JlbmRlcicsICd0eXBlcycpfQpzb3VyY2VzID0ge3NvdXJjZTogKHJvb3QgLyBzb3VyY2UpLnJlYWRfYnl0ZXMoKSBmb3Igc291cmNlIGluIHJvbGVzLnZhbHVlcygpfQpleHBlY3RlZCA9IHtzb3VyY2U6IGNvcmVbJ2NvbXBpbGVfcmVjZWlwdHMnXVtzb3VyY2VdIGZvciBzb3VyY2UgaW4gcm9sZXMudmFsdWVzKCl9CmZvciBzb3VyY2UsIGJvZHkgaW4gc291cmNlcy5pdGVtcygpOgogICAgYXNzZXJ0IHNoYTI1Nihib2R5KS5oZXhkaWdlc3QoKSA9PSBleHBlY3RlZFtzb3VyY2VdWydzb3VyY2Vfc2hhMjU2J10gPT0gY29sZC5zb3VyY2VzW3NvdXJjZV0KICAgIGFzc2VydCBleHBlY3RlZFtzb3VyY2VdWydjb21waWxlcl9zaGEyNTYnXSA9PSBjb3JlWydjb21waWxlcl9zaGEyNTYnXQpvdXRwdXQubWtkaXIobW9kZT0wbzcwMCkKaW5wdXRzID0gWypjb2xkLmZpbGVzLCAoY29yZV9wYXRoLCBjb3JlX3JhdyksICooKHJvb3QgLyBuYW1lLCByYXcpIGZvciBuYW1lLCByYXcgaW4gc291cmNlcy5pdGVtcygpKV0KaW5wdXRfcm93cyA9IFt7J3BhdGgnOiBzdHIocGF0aCksICdieXRlcyc6IGxlbihyYXcpLCAnc2hhMjU2Jzogc2hhMjU2KHJhdykuaGV4ZGlnZXN0KCksCiAgICAgICAgICAgICAgICdtb2RlJzogc3RhdC5TX0lNT0RFKHBhdGgubHN0YXQoKS5zdF9tb2RlKX0gZm9yIHBhdGgsIHJhdyBpbiBpbnB1dHNdCihvdXRwdXQgLyAnSU5QVVRTLmpzb24nKS53cml0ZV9ieXRlcygoanNvbi5kdW1wcyhpbnB1dF9yb3dzLCBpbmRlbnQ9Miwgc29ydF9rZXlzPVRydWUpICsgJ1xuJykuZW5jb2RlKCkpCnByb2R1Y2VkID0ge30KZm9yIHJvbGUsIHNvdXJjZSBpbiByb2xlcy5pdGVtcygpOgogICAgcGF0aCwgcmVjZWlwdCA9IGNvbXBpbGVfc3RhZ2Uob3V0cHV0LCByb2xlLCBjb2xkLmNvbXBpbGVyLCBzb3VyY2VzW3NvdXJjZV0pCiAgICBib2R5ID0gcGF0aC5yZWFkX2J5dGVzKCkKICAgIGFkbWl0X2NvbXBpbGVfcmVjZWlwdChyZWNlaXB0LCBjb21waWxlcl9ieXRlcz1jb2xkLmNvbXBpbGVyX2J5dGVzLAogICAgICAgICAgICAgICAgICAgICAgICAgIHNvdXJjZV9ieXRlcz1zb3VyY2VzW3NvdXJjZV0sIGltYWdlX2J5dGVzPWJvZHkpCiAgICBhY3R1YWwgPSB7J2NvbXBpbGVyX3NoYTI1Nic6IHNoYTI1Nihjb2xkLmNvbXBpbGVyX2J5dGVzKS5oZXhkaWdlc3QoKSwKICAgICAgICAgICAgICAnc291cmNlX3NoYTI1Nic6IHNoYTI1Nihzb3VyY2VzW3NvdXJjZV0pLmhleGRpZ2VzdCgpLAogICAgICAgICAgICAgICdwcm9kdWNlZF9ieXRlcyc6IGxlbihib2R5KSwgJ3Byb2R1Y2VkX3NoYTI1Nic6IHNoYTI1Nihib2R5KS5oZXhkaWdlc3QoKX0KICAgIGFzc2VydCBhY3R1YWwgPT0gZXhwZWN0ZWRbc291cmNlXSwgKHNvdXJjZSwgYWN0dWFsLCBleHBlY3RlZFtzb3VyY2VdKQogICAgcGF0aC5jaG1vZCgwbzQwMCkKICAgIGFzc2VydCBzdGF0LlNfSU1PREUocGF0aC5sc3RhdCgpLnN0X21vZGUpID09IDBvNDAwIGFuZCBwYXRoLnJlYWRfYnl0ZXMoKSA9PSBib2R5CiAgICBwcm9kdWNlZFtyb2xlXSA9IGRpY3QoYWN0dWFsLCBwYXRoPXN0cihwYXRoKSwgc291cmNlPXNvdXJjZSkKYXNzZXJ0IHNldChwcm9kdWNlZCkgPT0geydvd25lcicsICdyZW5kZXInLCAndHlwZXMnfQpjb2xkLnVuY2hhbmdlZCgpCmFzc2VydCBjb3JlX3BhdGgucmVhZF9ieXRlcygpID09IGNvcmVfcmF3CmFzc2VydCBhbGwoKHJvb3QgLyBzb3VyY2UpLnJlYWRfYnl0ZXMoKSA9PSBib2R5IGZvciBzb3VyY2UsIGJvZHkgaW4gc291cmNlcy5pdGVtcygpKQpmb3IgcGF0aCwgcmF3IGluIGlucHV0czoKICAgIGFzc2VydCBwYXRoLnJlYWRfYnl0ZXMoKSA9PSByYXcKcmVwb3J0ID0geydzY2hlbWEnOiAnaGVwdGEuYXVkaXQubm9taW5hbC1yZWZlcmVuY2UtaW1hZ2UtcmVzdG9yYXRpb24udjEnLAogICAgICAgICAgJ3Njb3BlJzogJ3RocmVlIG5ld2x5IGNvbXBpbGVkIGRpYWdub3N0aWMgcmVmZXJlbmNlIGltYWdlczsgZWFjaCBjb21wbGV0ZSBpbWFnZSBlcXVhbHMgdGhlIG9yaWdpbmFsIHNhbWUtY29sZCBDb3JlIGJ1aWxkIHJlY2VpcHQnLAogICAgICAgICAgJ3Bhc3NlZCc6IFRydWUsICduZXdfY29sZF9xdWFsaWZpY2F0aW9uX2NsYWltZWQnOiBGYWxzZSwKICAgICAgICAgICduZXdfcHJvZHVjdF9idWlsZF9jbGFpbWVkJzogRmFsc2UsICdzb3VyY2VfaGVhZCc6IGNvbGQuc291cmNlX2hlYWQsCiAgICAgICAgICAnb3JpZ2luYWxfY29yZV9idWlsZF9zaGEyNTYnOiBzaGEyNTYoY29yZV9yYXcpLmhleGRpZ2VzdCgpLAogICAgICAgICAgJ29yaWdpbmFsX2NvbGRfcmVwb3J0X3NoYTI1Nic6IHNoYTI1Nihjb2xkLnJlcG9ydF9ieXRlcykuaGV4ZGlnZXN0KCksCiAgICAgICAgICAnY29tcGlsZXInOiBzdHIoY29sZC5jb21waWxlciksICdpbWFnZXMnOiBwcm9kdWNlZCwKICAgICAgICAgICdpbmRlcGVuZGVudF9yZWZlcmVuY2Vfcm91dGUnOiAnb3JpZ2luYWwgTmF0aXZlQ29uc3RydWN0b3JJbnZvY2F0aW9uIGFuZCBOYXRpdmVDb21wb3NpdGVUeXBlczsgc2hhcmVkIEhJQSBvd25lciBpbXBsZW1lbnRhdGlvbid9CihvdXRwdXQgLyAnUkVTVE9SQVRJT04uanNvbicpLndyaXRlX2J5dGVzKChqc29uLmR1bXBzKHJlcG9ydCwgaW5kZW50PTIsIHNvcnRfa2V5cz1UcnVlKSArICdcbicpLmVuY29kZSgpKQpwcmludChqc29uLmR1bXBzKHJlcG9ydCwgc29ydF9rZXlzPVRydWUpKQo=',validate=True)
ORIGINAL=base64.b64decode('c2V0IC1ldW8gcGlwZWZhaWwKcHl0aG9uIC1CIC1tIHRlc3RzLnRlc3RfaGlhX25vbWluYWxfY29uc3RydWN0b3JfcnVudGltZSAiJGluc3RhbGxlZC9oaWEtbm9taW5hbC1jb25zdHJ1Y3RvciIgXAogIC0tb3JhY2xlLWltYWdlcyAiJFJVTk5FUl9URU1QL2NvcmUtZWRpdC9ub21pbmFsLWNvbnN0cnVjdG9yIiAtLW9yZGluYXJ5ICIkaW5zdGFsbGVkL2hpYSIK',validate=True)
START=time.monotonic();DEADLINE=START+900
owner=WorkflowProcessOwner();OUT.mkdir(mode=0o700)
(OUT/'OPERATOR.py').write_bytes(Path(__file__).read_bytes())
(OUT/'PREPARE-THREE-ORACLES.py').write_bytes(PREP)
(OUT/'ORIGINAL-NOMINAL-COMMAND.sh').write_bytes(ORIGINAL)
report={'schema':'hepta.audit.original-nominal-constructor-reference-fixture.v1',
 'scope':'same F4 native products and unchanged original constructor test, with three diagnostic oracle images exactly equal to original Core compilation receipts; not full native18 or a new source qualification',
 'original_job_budget_seconds':21600,'original_stage05_budget_seconds':None,
 'operator_component_limit_seconds':900,'new_component_budget_is_original_workflow_budget':False,
 'original_test_per_subprocess_limit_seconds':20,'passed':False,'steps':[]}
def remaining():
 value=DEADLINE-time.monotonic()
 if value<=0:raise TimeoutError('tail component observer deadline expired')
 return value


def save(name,value):
 raw=(json.dumps(value,sort_keys=True,indent=2)+'\n').encode();(OUT/name).write_bytes(raw)
 return {'path':name,'bytes':len(raw),'sha256':sha256(raw).hexdigest()}


def read(path):
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 with os.fdopen(fd,'rb') as f:
  first=os.fstat(f.fileno());assert stat.S_ISREG(first.st_mode) and first.st_nlink==1,str(path)
  raw=f.read();last=os.fstat(f.fileno())
 identity=lambda s:(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_mode)
 assert identity(first)==identity(last)==identity(path.lstat()),str(path)
 return raw,stat.S_IMODE(first.st_mode)


def seal_source():
 raw=(COMPONENT/'FIXTURE-BEFORE.json').read_bytes()
 assert sha256(raw).hexdigest()=='82633f26fbfeb1de908cbe9853e286180859a577c14daa1f17e7595c87447f9a'
 rows=json.loads(raw)['source_files']
 for row in rows:
  remaining();data,mode=read(SOURCE/row['path'])
  assert len(data)==row['bytes'] and sha256(data).hexdigest()==row['sha256'] and mode==row['mode'],row['path']
 env={**os.environ,'GIT_OPTIONAL_LOCKS':'0','GIT_NO_LAZY_FETCH':'1'}
 get=lambda *args:subprocess.check_output(['git','--no-replace-objects','-C',str(SOURCE),*args],env=env,timeout=remaining(),stderr=subprocess.PIPE)
 assert get('rev-parse','HEAD').strip()==b'017242f1b0464149237165772a1d83fb01fbe3ca'
 assert get('write-tree').strip()==b'd363c81b38d4b4ad4eb09f8cc648956382b67df1'
 commit=get('cat-file','commit','HEAD')
 assert sha256(commit).hexdigest()=='29232598c318ad98f93c4f93f5ca1c5655bcc36877a185b5ca03c43a211d8c8a'
 return {'files':len(rows),'bytes':sum(r['bytes'] for r in rows),'manifest_sha256':sha256(raw).hexdigest(),'base_commit_sha256':sha256(commit).hexdigest(),'fixture_delta':'only tests/test_hia_agent_store_runtime.py; uncommitted component fixture, not exact F4'}


def seal_products():
 raw=(COMPONENT/'PRODUCTS-BEFORE.json').read_bytes()
 assert sha256(raw).hexdigest()=='eb11bb6f02978082a70c3e4fad3372024b59af8f04483baacc2d60c4dffc82a5'
 rows=json.loads(raw)
 for row in rows:
  remaining();data,mode=read(Path(row['path']))
  assert len(data)==row['bytes'] and sha256(data).hexdigest()==row['sha256'] and mode==row['mode'],row['path']
 return {'files':len(rows),'bytes':sum(r['bytes'] for r in rows),'manifest_sha256':sha256(raw).hexdigest()}

def oracle_snapshot(root):
 rows=[]
 for path in sorted(root.rglob('*')):
  if path.is_dir():assert not path.is_symlink();continue
  remaining();raw,mode=read(path);rows.append({'path':str(path),'bytes':len(raw),'sha256':sha256(raw).hexdigest(),'mode':mode})
 return rows

def original_inputs():
 rows=json.loads(read(NATIVE.parent/'hia-audit-96e358051fdd-backend-F4-stage05-tail-components-v1/ORACLE-BEFORE.json')[0])
 for row in rows:
  raw,mode=read(Path(row['path']));assert len(raw)==row['bytes'] and sha256(raw).hexdigest()==row['sha256'] and mode==row['mode']
 raw,mode=read(NATIVE/'tmp/core-edit/build.json')
 assert len(raw)==98419 and sha256(raw).hexdigest()=='a50df63e20525c8f7a3a83f277a8cd6e192e7dd5c73e71eaae99d7b971ce2507'
 return {'original_constructor_files':rows,'original_core_build':{'bytes':len(raw),'sha256':sha256(raw).hexdigest(),'mode':mode}}

try:
 assert sys.version_info[:3]==(3,14,10)
 report['python']={'executable':sys.executable,'version':sys.version}
 assert sha256(ORIGINAL).hexdigest()=='e4d47a7913f83f641a9969791b54f5b65a490909df43c333d0c32814e34ad357'
 report['source_before']=seal_source();report['products_before']=seal_products();report['original_inputs_before']=original_inputs()
 native_report=json.loads(read(NATIVE/'RESULT.json')[0])
 env={k:v for k,v in os.environ.items() if not k.startswith(('HEPTA_HIA_','HIA_')) and k not in ('PYTHONPATH','PYTHONHOME','PYTHONOPTIMIZE')}
 env.update(native_report['selected_tool_paths']);env.update(native_report['steps'][3]['github_environment_handoff']['values'])
 tmp=OUT/'tmp';tmp.mkdir(mode=0o700);(tmp/'core-edit').mkdir(mode=0o700)
 oracle=tmp/'core-edit/nominal-constructor'
 installed=NATIVE/'tmp/agent-store-package/reinstalled/6dbcca08757df141a698db175ac783c4d120aa2a65d95e8d401c32fbe3016a07'
 env.update(PATH=str(Path(sys.executable).parent)+os.pathsep+os.environ['PATH'],TMPDIR=str(tmp),RUNNER_TEMP=str(tmp),GITHUB_WORKSPACE=str(SOURCE),
  PYTHONDONTWRITEBYTECODE='1',PIP_DISABLE_PIP_VERSION_CHECK='1',GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',installed=str(installed))
 os.umask(0o022)
 report['environment_allowlist']={k:v for k,v in env.items() if k in ('PATH','TMPDIR','RUNNER_TEMP','GITHUB_WORKSPACE','CLANG','HEPTA_CLANG','CARGO_TARGET_DIR','installed') or k.startswith('HEPTA_HIA_')}
 commands=[[sys.executable,'-B','-c',PREP.decode(),str(NATIVE),str(oracle)],['/bin/bash','--noprofile','--norc','-e','-o','pipefail',str(OUT/'ORIGINAL-NOMINAL-COMMAND.sh')]]
 report['steps']=[{'name':'restore exactly three source-bound reference images','status':'NOT_EXECUTED','timed_out':False,'script_sha256':sha256(PREP).hexdigest()},
                  {'name':'complete original nominal constructor command','status':'NOT_EXECUTED','timed_out':False,'script_sha256':sha256(ORIGINAL).hexdigest()}]
 save('RESULT.json',report)
 for i,cmd in enumerate(commands):
  row=report['steps'][i];row['status']='RUNNING';began=time.monotonic();save('RESULT.json',report)
  try:
   with (OUT/('step-%02d.stdout'%i)).open('xb') as stdout,(OUT/('step-%02d.stderr'%i)).open('xb') as stderr:
    run_owned_workflow_step(owner,cmd,cwd=SOURCE,env=env,stdout=stdout,stderr=stderr,deadline=DEADLINE,row=row)
   remaining();row['status']='PASSED'
   if i==0:
    restoration=json.loads(read(oracle/'RESTORATION.json')[0]);assert restoration['passed'] is True
    report['oracle_restoration']=restoration
    generated_before=oracle_snapshot(oracle);report['generated_oracle_before']=save('GENERATED-ORACLE-BEFORE.json',generated_before)
  except BaseException:
   row['status']='FAILED';raise
  finally:
   row['elapsed_seconds']=time.monotonic()-began
   for label in ('stdout','stderr'):
    p=OUT/('step-%02d.%s'%(i,label))
    if p.exists():raw=p.read_bytes();row[label]={'path':p.name,'bytes':len(raw),'sha256':sha256(raw).hexdigest()}
   save('RESULT.json',report)
 report['passed']=True
except BaseException as error:
 report['error']={'type':type(error).__name__,'message':str(error),'traceback':traceback.format_exc()}
finally:
 try:
  report['terminal_owner']=owner.finish(None)
  assert report['terminal_owner']['complete'] and not report['terminal_owner']['live_children_killed']
  report['source_after']=seal_source();report['products_after']=seal_products();report['original_inputs_after']=original_inputs()
  assert report['source_before']==report['source_after'] and report['products_before']==report['products_after'] and report['original_inputs_before']==report['original_inputs_after']
  if 'generated_before' in globals():
   generated_after=oracle_snapshot(oracle);assert generated_before==generated_after;report['generated_oracle_after']=save('GENERATED-ORACLE-AFTER.json',generated_after)
  if 'oracle' in globals() and (oracle/'INPUTS.json').exists():
   inputs=json.loads(read(oracle/'INPUTS.json')[0])
   for row in inputs:
    raw,mode=read(Path(row['path']));assert len(raw)==row['bytes'] and sha256(raw).hexdigest()==row['sha256'] and mode==row['mode']
   report['cold_and_reference_inputs_after']=inputs
  report['terminal_owner_after_seal']=owner.finish(None)
  assert report['terminal_owner_after_seal']['complete'] and not report['terminal_owner_after_seal']['live_children_killed']
  remaining()
 except BaseException as error:
  report['passed']=False;report['seal_error']={'type':type(error).__name__,'message':str(error),'traceback':traceback.format_exc()}
 report['elapsed_seconds']=time.monotonic()-START
 if report['elapsed_seconds']>900:report['passed']=False
 save('RESULT.json',report);print(json.dumps(report,sort_keys=True))
raise SystemExit(0 if report['passed'] else 1)
