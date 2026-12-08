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
OUT=Path('/home/qian-qi/hia-audit-96e358051fdd-backend-F4-nominal-publication-refusal-v1')
COMPONENT=Path('/home/qian-qi/hia-audit-96e358051fdd-backend-F4-store-worker-component-v1')
SOURCE=COMPONENT/"fixture-source"
NATIVE=Path('/home/qian-qi/hia-audit-96e358051fdd-backend-F4-native18-v1')
PROBE=base64.b64decode('ZnJvbSBwYXRobGliIGltcG9ydCBQYXRoCmZyb20gaGFzaGxpYiBpbXBvcnQgc2hhMjU2CmltcG9ydCBqc29uCmltcG9ydCBvcwppbXBvcnQgc3VicHJvY2VzcwppbXBvcnQgc3lzCmltcG9ydCB0aW1lCgpzb3VyY2UsIHJlbGVhc2UsIG91dHB1dCA9IG1hcChQYXRoLCBzeXMuYXJndlsxOl0pCnN5cy5wYXRoLmluc2VydCgwLCBzdHIoc291cmNlKSkKZnJvbSB0ZXN0cy50ZXN0X2hpYV9wcm9ncmFtX2NvbXBvc2l0ZSBpbXBvcnQgZW51bV9vd25lcl9wcm9ncmFtCgpvdXRwdXQubWtkaXIobW9kZT0wbzcwMCkKZG9jdW1lbnQgPSBlbnVtX293bmVyX3Byb2dyYW0oKQpkb2N1bWVudFsnZnVuY3Rpb25zJ11bMF1bJ2VmZmVjdHMnXSA9IFsndHJhcCddCnJhdyA9IGpzb24uZHVtcHMoZG9jdW1lbnQsIHNlcGFyYXRvcnM9KCcsJywgJzonKSkuZW5jb2RlKCkKYnJva2VuID0gb3V0cHV0IC8gJ3JlamVjdGVkLmhlcHRhJwpicm9rZW4ud3JpdGVfYnl0ZXMocmF3KQp1bnRvdWNoZWQgPSBvdXRwdXQgLyAnbm90LWNyZWF0ZWQnIC8gJ25vcm1hbGl6ZWQuaGVwdGEnCmNvbW1hbmQgPSBbcmVsZWFzZSAvICdoaWEnLCAnbm9ybWFsaXplJywgYnJva2VuLCAnLW8nLCB1bnRvdWNoZWRdCnJlY29yZCA9IHsnc2NoZW1hJzogJ2hlcHRhLmF1ZGl0Lm9yaWdpbmFsLW5vbWluYWwtc2VtYW50aWMtcmVmdXNhbC1vYnNlcnZhdGlvbi52MScsCiAgICAgICAgICAncXVhbGlmaWNhdGlvbl9jbGFpbWVkJzogRmFsc2UsICdpbnB1dF9zaGEyNTYnOiBzaGEyNTYocmF3KS5oZXhkaWdlc3QoKSwKICAgICAgICAgICdpbnB1dF9ieXRlcyc6IGxlbihyYXcpLCAnYXJndic6IGxpc3QobWFwKHN0ciwgY29tbWFuZCkpLCAnZW52JzogeydQQVRIJzogJyd9LAogICAgICAgICAgJ3RpbWVvdXRfc2Vjb25kcyc6IDIwLCAnb3JpZ2luYWxfdGVzdF9saW5lJzogMTA1MSwKICAgICAgICAgICdleHBlY3RlZF9yZXR1cm5jb2RlJzogMiwgJ2V4cGVjdGVkX3N0ZG91dCc6ICcnLCAnZXhwZWN0ZWRfc3RkZXJyJzogJyd9CnN0YXJ0ZWQgPSB0aW1lLm1vbm90b25pYygpCnRyeToKICAgIHJlc3VsdCA9IHN1YnByb2Nlc3MucnVuKGNvbW1hbmQsIGVudj17J1BBVEgnOiAnJ30sIGNhcHR1cmVfb3V0cHV0PVRydWUsIHRpbWVvdXQ9MjAsIGNoZWNrPUZhbHNlKQogICAgcmVjb3JkLnVwZGF0ZShyZXR1cm5jb2RlPXJlc3VsdC5yZXR1cm5jb2RlLCB0aW1lZF9vdXQ9RmFsc2UpCiAgICBmb3IgbGFiZWwsIGRhdGEgaW4gWygnc3Rkb3V0JywgcmVzdWx0LnN0ZG91dCksICgnc3RkZXJyJywgcmVzdWx0LnN0ZGVycildOgogICAgICAgIChvdXRwdXQgLyAobGFiZWwgKyAnLmJpbicpKS53cml0ZV9ieXRlcyhkYXRhKQogICAgICAgIHJlY29yZFtsYWJlbF0gPSB7J2J5dGVzJzogbGVuKGRhdGEpLCAnc2hhMjU2Jzogc2hhMjU2KGRhdGEpLmhleGRpZ2VzdCgpLCAnaGV4JzogZGF0YS5oZXgoKX0KICAgIHJlY29yZFsnb3JpZ2luYWxfdHVwbGVfbWF0Y2hlcyddID0gKHJlc3VsdC5yZXR1cm5jb2RlLCByZXN1bHQuc3Rkb3V0LCByZXN1bHQuc3RkZXJyKSA9PSAoMiwgYicnLCBiJycpCmZpbmFsbHk6CiAgICByZWNvcmRbJ2VsYXBzZWRfc2Vjb25kcyddID0gdGltZS5tb25vdG9uaWMoKSAtIHN0YXJ0ZWQKICAgIHJlY29yZFsnb3V0cHV0X3BhcmVudF9leGlzdHMnXSA9IHVudG91Y2hlZC5wYXJlbnQuZXhpc3RzKCkKICAgIHJlY29yZFsnb3V0cHV0X2V4aXN0cyddID0gdW50b3VjaGVkLmV4aXN0cygpCiAgICByZWNvcmRbJ2lucHV0X3VuY2hhbmdlZCddID0gYnJva2VuLnJlYWRfYnl0ZXMoKSA9PSByYXcKICAgIChvdXRwdXQgLyAnUkVTVUxULmpzb24nKS53cml0ZV9ieXRlcygoanNvbi5kdW1wcyhyZWNvcmQsIGluZGVudD0yLCBzb3J0X2tleXM9VHJ1ZSkgKyAnXG4nKS5lbmNvZGUoKSkKcHJpbnQoanNvbi5kdW1wcyhyZWNvcmQsIHNvcnRfa2V5cz1UcnVlKSkK',validate=True)
START=time.monotonic();DEADLINE=START+120
owner=WorkflowProcessOwner();OUT.mkdir(mode=0o700)
(OUT/"OPERATOR.py").write_bytes(Path(__file__).read_bytes())
(OUT/"PROBE.py").write_bytes(PROBE)
report={"schema":"hepta.audit.nominal-publication-refusal-diagnostic.v1","operator_component_limit_seconds":120,"product_qualification_claimed":False,"diagnostic_complete":False}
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

try:
 report['source_before']=seal_source();report['products_before']=seal_products()
 env={k:v for k,v in os.environ.items() if k not in ('PYTHONPATH','PYTHONHOME','PYTHONOPTIMIZE') and not k.startswith(('HEPTA_HIA_','HIA_'))}
 prior=json.loads(read(NATIVE/'RESULT.json')[0]);env.update(prior['selected_tool_paths']);env.update(prior['steps'][3]['github_environment_handoff']['values'])
 env.update(PATH=str(Path(sys.executable).parent)+os.pathsep+os.environ['PATH'],PYTHONDONTWRITEBYTECODE='1')
 os.umask(0o022)
 installed=NATIVE/'tmp/agent-store-package/reinstalled/6dbcca08757df141a698db175ac783c4d120aa2a65d95e8d401c32fbe3016a07'
 row={'timed_out':False};report['observation_process']=row
 with (OUT/'stdout.log').open('xb') as stdout,(OUT/'stderr.log').open('xb') as stderr:
  run_owned_workflow_step(owner,[sys.executable,'-I','-B','-c',PROBE.decode(),str(SOURCE),str(installed),str(OUT/'case')],cwd=SOURCE,env=env,stdout=stdout,stderr=stderr,deadline=DEADLINE,row=row)
 report['observation']=json.loads(read(OUT/'case/RESULT.json')[0]);report['diagnostic_complete']=True
except BaseException as error:
 report['error']={'type':type(error).__name__,'message':str(error),'traceback':traceback.format_exc()}
finally:
 try:
  report['terminal_owner']=owner.finish(None);assert report['terminal_owner']['complete'] and not report['terminal_owner']['live_children_killed']
  report['source_after']=seal_source();report['products_after']=seal_products();assert report['source_before']==report['source_after'] and report['products_before']==report['products_after']
  report['terminal_owner_after_seal']=owner.finish(None);assert report['terminal_owner_after_seal']['complete'] and not report['terminal_owner_after_seal']['live_children_killed']
  remaining()
 except BaseException as error:
  report['diagnostic_complete']=False;report['seal_error']={'type':type(error).__name__,'message':str(error)}
 report['elapsed_seconds']=time.monotonic()-START
 save('RESULT.json',report);print(json.dumps(report,sort_keys=True))
raise SystemExit(0 if report['diagnostic_complete'] else 1)
