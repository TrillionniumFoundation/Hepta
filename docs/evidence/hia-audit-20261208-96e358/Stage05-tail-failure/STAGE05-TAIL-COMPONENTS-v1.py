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
OUT=Path('/home/qian-qi/hia-audit-96e358051fdd-backend-F4-stage05-tail-components-v1')
COMPONENT=Path('/home/qian-qi/hia-audit-96e358051fdd-backend-F4-store-worker-component-v1')
SUCCESS=Path('/home/qian-qi/hia-audit-96e358051fdd-backend-F4-store-worker-component-v2')
SOURCE=COMPONENT/'fixture-source'
NATIVE=Path('/home/qian-qi/hia-audit-96e358051fdd-backend-F4-native18-v1')
TAIL=base64.b64decode('cHl0aG9uIC1CIC1tIHRlc3RzLnRlc3RfaGlhX3NxbGl0ZV9wYWdlcl9ydW50aW1lIFwKICAtLWV4ZWN1dGFibGUgIiRpbnN0YWxsZWQvaGlhLXNxbGl0ZS1wYWdlciIgXAogIC0tY29tcG9uZW50LXJvb3QgIiRpbnN0YWxsZWQiIC0tdGVzdC1yb290ICIkcGFja2FnZSIgLS1taWdyYXRpb24tcHVibGlzaGVyCnB5dGhvbiAtQiAtbSB0ZXN0cy50ZXN0X2hpYV9ub21pbmFsX3BhY2tldF9ydW50aW1lICIkaW5zdGFsbGVkL2hpYS1ub21pbmFsLXBhY2tldCIKSEVQVEFfSElBX1ZFUklGSUVEX0xJTktFUl9FWEVDVVRBQkxFPSIkaW5zdGFsbGVkL2hpYS1lbGYtbGluay1zaGFyZWQiIFwKICBweXRob24gLUIgLW0gdW5pdHRlc3QgLXYgdGVzdHMudGVzdF9oaWFfZWxmX3ZlcmlmaWVkX2xpbmtlcl9uYXRpdmUuU3RhbmRhbG9uZVZlcmlmaWVkTGlua2VyVGVzdHMKSEVQVEFfSElBX0RJUkVDVF9TSEFSRURfTElOS0VSX0VYRUNVVEFCTEU9IiRpbnN0YWxsZWQvaGlhLWVsZi1saW5rLWRpcmVjdC1zaGFyZWQiIFwKSEVQVEFfSElBX0RJUkVDVF9TSEFSRURfQ09SRV9DTEk9IiRpbnN0YWxsZWQvaGlhIiBcCiAgcHl0aG9uIC1CIC1tIHRvb2xzLnJ1bl9oaWFfdW5pdHRlc3RfZ2F0ZSB0ZXN0cy50ZXN0X2hpYV9lbGZfbGlua2VyLlN0YW5kYWxvbmVEaXJlY3RTaGFyZWRMaW5rZXJUZXN0cwpweXRob24gLUIgLW0gdGVzdHMudGVzdF9oaWFfbm9taW5hbF9jb25zdHJ1Y3Rvcl9ydW50aW1lICIkaW5zdGFsbGVkL2hpYS1ub21pbmFsLWNvbnN0cnVjdG9yIiBcCiAgLS1vcmFjbGUtaW1hZ2VzICIkUlVOTkVSX1RFTVAvY29yZS1lZGl0L25vbWluYWwtY29uc3RydWN0b3IiIC0tb3JkaW5hcnkgIiRpbnN0YWxsZWQvaGlhIgo=',validate=True)
assert len(TAIL)==854 and sha256(TAIL).hexdigest()=='73bd89ead5c436c9be5923202e1b558969da8860b2ad86a9a75487bda6eff83c'
START=time.monotonic();DEADLINE=START+900
owner=WorkflowProcessOwner();OUT.mkdir(mode=0o700)
(OUT/'OPERATOR.py').write_bytes(Path(__file__).read_bytes())
(OUT/'ORIGINAL-TAIL.sh').write_bytes(TAIL)
report={'schema':'hepta.audit.original-stage05-unexecuted-tail-components.v1','scope':'five complete original stage05 tail commands; same original F4 native products and frozen one-test fixture; no full native18 qualification','operator_component_limit_seconds':900,'original_job_budget_seconds':21600,'original_stage05_budget_seconds':None,'original_per_call_limits_unchanged':True,'new_component_budget_is_original_workflow_budget':False,'passed':False,'steps':[]}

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

def oracle_snapshot():
 root=NATIVE/'tmp/core-edit/nominal-constructor';assert root.is_dir() and not root.is_symlink()
 rows=[]
 for path in sorted(root.rglob('*')):
  if path.is_dir():assert not path.is_symlink();continue
  remaining();raw,mode=read(path);rows.append({'path':str(path),'bytes':len(raw),'sha256':sha256(raw).hexdigest(),'mode':mode})
 assert rows
 return rows

try:
 prior=read(SUCCESS/'RESULT.json')[0]
 assert len(prior)==8789 and sha256(prior).hexdigest()=='5a0bed2c91b72c8f46ef6edf647cd84f6b0fb26c0a1a184516333e11dabd8ea0'
 assert json.loads(prior)['passed'] is True
 report['prior_component_result_sha256']=sha256(prior).hexdigest()
 original=read(NATIVE/'step-05.sh')[0]
 assert len(original)==22398 and sha256(original).hexdigest()=='95dc4a30914f9849574ed966b31d8031ca132853fb5969fea924d970b7b818c9'
 assert original.endswith(TAIL) and original.count(TAIL)==1
 report['original_stage05_script']={'bytes':len(original),'sha256':sha256(original).hexdigest()}
 report['source_before']=seal_source();report['products_before']=seal_products()
 oracle_before=oracle_snapshot();report['oracle_before']=save('ORACLE-BEFORE.json',oracle_before)
 original_report=json.loads(read(NATIVE/'RESULT.json')[0])
 installed=NATIVE/'tmp/agent-store-package/reinstalled/6dbcca08757df141a698db175ac783c4d120aa2a65d95e8d401c32fbe3016a07'
 package=OUT/'state';package.mkdir(mode=0o700)
 tmp=OUT/'tmp';tmp.mkdir(mode=0o700)
 env={k:v for k,v in os.environ.items() if not k.startswith(('HEPTA_HIA_','HIA_')) and k not in ('PYTHONPATH','PYTHONHOME','PYTHONOPTIMIZE')}
 env.update(original_report['selected_tool_paths'])
 env.update(original_report['steps'][3]['github_environment_handoff']['values'])
 env.update(PATH=str(Path(sys.executable).parent)+os.pathsep+os.environ['PATH'],TMPDIR=str(tmp),RUNNER_TEMP=str(NATIVE/'tmp'),
            GITHUB_WORKSPACE=str(SOURCE),PYTHONDONTWRITEBYTECODE='1',PIP_DISABLE_PIP_VERSION_CHECK='1',GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',
            installed=str(installed),package=str(package))
 os.umask(0o022)
 report['environment_allowlist']={k:v for k,v in env.items() if k in ('PATH','TMPDIR','RUNNER_TEMP','GITHUB_WORKSPACE','CLANG','HEPTA_CLANG','CARGO_TARGET_DIR','installed','package') or k.startswith('HEPTA_HIA_')}
 markers=[b'python -B -m tests.test_hia_sqlite_pager_runtime ',b'python -B -m tests.test_hia_nominal_packet_runtime ',b'HEPTA_HIA_VERIFIED_LINKER_EXECUTABLE=',b'HEPTA_HIA_DIRECT_SHARED_LINKER_EXECUTABLE=',b'python -B -m tests.test_hia_nominal_constructor_runtime ']
 positions=[TAIL.index(mark) for mark in markers]+[len(TAIL)]
 assert positions==sorted(positions) and len(set(positions))==6
 blocks=[TAIL[positions[i]:positions[i+1]] for i in range(5)]
 assert b''.join(blocks)==TAIL
 names=['native SQLite pager and migration publisher','nominal packet','verified shared linker','direct shared linker','nominal constructor']
 for i,(name,block) in enumerate(zip(names,blocks,strict=True)):
  report['steps'].append({'name':name,'status':'NOT_EXECUTED','timed_out':False,'original_command_bytes':len(block),'original_command_sha256':sha256(block).hexdigest()})
 save('RESULT.json',report)
 for i,block in enumerate(blocks):
  row=report['steps'][i];row['status']='RUNNING';row['started_after_seconds']=time.monotonic()-START
  script=OUT/('step-%02d.sh'%i);script.write_bytes(b'set -euo pipefail\n'+block)
  row['script']={'path':script.name,'bytes':script.stat().st_size,'sha256':sha256(script.read_bytes()).hexdigest()}
  save('RESULT.json',report);begin=time.monotonic()
  try:
   with (OUT/('step-%02d.stdout'%i)).open('xb') as stdout,(OUT/('step-%02d.stderr'%i)).open('xb') as stderr:
    run_owned_workflow_step(owner,['/bin/bash','--noprofile','--norc','-e','-o','pipefail',str(script)],cwd=SOURCE,env=env,stdout=stdout,stderr=stderr,deadline=DEADLINE,row=row)
   remaining();row['status']='PASSED'
  except BaseException:
   row['status']='FAILED';raise
  finally:
   row['elapsed_seconds']=time.monotonic()-begin
   for suffix in ('stdout','stderr'):
    path=OUT/('step-%02d.%s'%(i,suffix))
    if path.exists():data=path.read_bytes();row[suffix]={'path':path.name,'bytes':len(data),'sha256':sha256(data).hexdigest()}
   save('RESULT.json',report)
 report['passed']=True
except BaseException as error:
 report['error']={'type':type(error).__name__,'message':str(error),'traceback':traceback.format_exc()}
finally:
 try:
  report['terminal_owner']=owner.finish(None)
  assert report['terminal_owner']['complete'] and not report['terminal_owner']['live_children_killed']
  report['source_after']=seal_source();report['products_after']=seal_products()
  assert report['source_before']==report['source_after'] and report['products_before']==report['products_after']
  if 'oracle_before' in globals():
   oracle_after=oracle_snapshot();assert oracle_before==oracle_after;report['oracle_after']=save('ORACLE-AFTER.json',oracle_after)
  report['terminal_owner_after_seal']=owner.finish(None)
  assert report['terminal_owner_after_seal']['complete'] and not report['terminal_owner_after_seal']['live_children_killed']
  remaining()
 except BaseException as error:
  report['passed']=False;report['seal_error']={'type':type(error).__name__,'message':str(error),'traceback':traceback.format_exc()}
 report['elapsed_seconds']=time.monotonic()-START
 if report['elapsed_seconds']>900:report['passed']=False
 save('RESULT.json',report);print(json.dumps(report,sort_keys=True))
raise SystemExit(0 if report['passed'] else 1)
