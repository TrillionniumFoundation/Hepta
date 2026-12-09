from pathlib import Path
import ctypes,hashlib,json,os,signal,stat,subprocess,sys,time,traceback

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


ROOT=Path('/home/qq/hia-audit-96e358051fdd-root-F5-default-native-v1')
SRC=ROOT/'source'
OUT=ROOT/'source-permissions-preparation-v1'
HEAD='18fe607db5f0c0b0b1ff950c7115e5d15e282095'
TREE='d7a247203c0a9237d73e170483f6de5a1235ad39'
MAPSHA='4c23c067b832854d15d17d33677ac0df11ebf64428c26ff6bfbe527534853caf'
assert sys.flags.isolated and not sys.flags.optimize and sys.dont_write_bytecode
os.umask(0o077);began=time.monotonic();deadline=began+300;OUT.mkdir(mode=0o700)
def left():
 assert time.monotonic()<deadline,'preparation budget expired'
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def identity(s):return [s.st_dev,s.st_ino,s.st_size,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_mtime_ns,s.st_ctime_ns]
def file(p,limit):
 left();assert p.is_absolute() and p.resolve(strict=True)==p
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 with os.fdopen(fd,'rb') as f:
  first=os.fstat(f.fileno());assert stat.S_ISREG(first.st_mode) and first.st_nlink==1 and first.st_uid==os.getuid() and first.st_size<=limit
  raw=f.read(first.st_size+1);last=os.fstat(f.fileno())
 assert len(raw)==first.st_size and identity(first)==identity(last)==identity(p.lstat())
 return raw,identity(first)
def write(name,b):
 if not isinstance(b,bytes):b=(json.dumps(b,sort_keys=True,indent=2)+'\n').encode()
 with (OUT/name).open('xb') as f:f.write(b)
 return pin(b)
def strict_owner(x):return x.get('complete') is True and x.get('observed_echild') is True and x.get('external_operator_unit_cleanup_required') is False and all(x.get(k)==[] for k in ('errors','live_children_killed','remaining_direct_children','interrupted_signals'))
report={'schema':'hepta.audit.F5-default-private-source-permissions-preparation.v1','passed':False,'product_executed':False,'source':str(SRC),'source_head':HEAD,'source_tree':TREE,'budget_seconds':300,'old_failed_launch_preserved':True,'old_failed_job':'1a25896fbdc-e37d-1f535','old_product_blocks_executed':0,'source_bytes_or_git_logical_identity_changed':False,'required_source_file_modes':{'100644':'0400','100755':'0500'},'required_non_git_directory_mode':'0700','source_physical_ctime_change_is_expected':True,'git_metadata_file_modes_not_modified':True,'changes':[],'commands':[],'errors':[]}
env={k:v for k,v in os.environ.items() if not k.startswith(('GIT_','HIA_','HEPTA_HIA_')) and k not in ('PYTHONPATH','PYTHONHOME','PYTHONOPTIMIZE')};env.update(GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',GIT_TERMINAL_PROMPT='0',PYTHONDONTWRITEBYTECODE='1')
owner=None

def git(*args):
 i=len(report['commands']);row={'args':list(args)};report['commands'].append(row)
 a=OUT/('git-%02d.stdout'%i);b=OUT/('git-%02d.stderr'%i)
 with a.open('xb') as x,b.open('xb') as y:
  run_owned_workflow_step(owner,['/usr/bin/git','--no-replace-objects','-C',str(SRC),*args],cwd=SRC,env=env,stdout=x,stderr=y,deadline=deadline,row=row)
 assert strict_owner(row['process_ownership'])
 out=file(a,16<<20)[0];err=file(b,1<<20)[0];row['stdout']=pin(out);row['stderr']=pin(err);assert err==b''
 return out

def inventory(rows):
 allnames=[];dirs={}
 for current,folders,names in os.walk(SRC,followlinks=False):
  left();current=Path(current)
  if current==SRC:folders[:]=[x for x in folders if x!='.git']
  st=current.lstat();assert stat.S_ISDIR(st.st_mode) and not stat.S_ISLNK(st.st_mode) and st.st_uid==os.getuid()
  dirs[current.relative_to(SRC).as_posix()]={'mode':stat.S_IMODE(st.st_mode),'physical':identity(st)}
  for folder in folders:assert stat.S_ISDIR((current/folder).lstat().st_mode) and not (current/folder).is_symlink()
  for name in names:allnames.append((current/name).relative_to(SRC).as_posix())
 assert sorted(allnames)==sorted(rows)
 result={}
 for name,row in sorted(rows.items()):
  raw,physical=file(SRC/name,row['bytes']);assert pin(raw)=={k:row[k] for k in ('bytes','sha256')}
  assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==row['git_blob']
  result[name]={**pin(raw),'git_blob':row['git_blob'],'git_mode':row['git_mode'],'mode':stat.S_IMODE(physical[3]),'physical':physical}
 return {'files':result,'directories':dirs}

try:
 owner=WorkflowProcessOwner()
 assert SRC.resolve(strict=True)==SRC
 mapraw,mapid=file(ROOT/'INPUTS.json',4<<20);assert pin(mapraw)=={'bytes':2755863,'sha256':MAPSHA}
 original=json.loads(mapraw);rows={x['path']:x for x in original['files']}
 assert original['head']==HEAD and original['tree']==TREE and len(rows)==9324 and sum(x['bytes'] for x in rows.values())==600353343
 failed,fid=file(ROOT/'campaign/RESULT.json',65536);assert pin(failed)=={'bytes':3739,'sha256':'77215d44eb5cd35bb72dd8447818bca6127c9e5f48344a66e1652cfdf56afd21'}
 old=json.loads(failed);assert old['passed'] is False and old['steps']==[] and 'AssertionError: .gitattributes' in old['error']
 report['old_failed_result']=pin(failed)
 assert git('rev-parse','HEAD').decode().strip()==HEAD and git('rev-parse','HEAD^{tree}').decode().strip()==TREE
 assert git('write-tree').decode().strip()==TREE and git('status','--porcelain=v1')==b''
 commit=git('cat-file','commit',HEAD);assert pin(commit)=={'bytes':881,'sha256':'fb3e5500db92fe143716eff29b6dc08a82cab995ab4643332f800f5228c9999d'}
 before=inventory(rows);report['complete_before']=write('BEFORE.json',before)
 assert all(x['mode']==rows[n]['mode'] for n,x in before['files'].items())
 for name,row in before['files'].items():
  left();p=SRC/name;wanted=0o500 if row['git_mode']=='100755' else 0o400
  fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
  try:
   assert identity(os.fstat(fd))==row['physical']
   os.fchmod(fd,wanted)
   now=os.fstat(fd);assert stat.S_IMODE(now.st_mode)==wanted and now.st_nlink==1
  finally:os.close(fd)
  report['changes'].append({'path':name,'kind':'file','before':row['mode'],'after':wanted})
 for name,row in before['directories'].items():
  left();p=SRC if name=='.' else SRC/name
  fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
  try:
   assert identity(os.fstat(fd))==row['physical']
   if row['mode']!=0o700:os.fchmod(fd,0o700);report['changes'].append({'path':name,'kind':'directory','before':row['mode'],'after':0o700})
  finally:os.close(fd)
 after=inventory(rows);report['complete_after']=write('AFTER.json',after)
 for name,x in before['files'].items():
  y=after['files'][name];assert all(x[k]==y[k] for k in ('bytes','sha256','git_blob','git_mode'))
  assert y['mode']==(0o500 if x['git_mode']=='100755' else 0o400)
  assert all(x['physical'][i]==y['physical'][i] for i in (0,1,2,4,5,6,7))
 assert before['directories'].keys()==after['directories'].keys() and all(x['mode']==0o700 for x in after['directories'].values())
 for name,x in before['directories'].items():assert all(x['physical'][i]==after['directories'][name]['physical'][i] for i in (0,1,2,4,5,6,7))
 assert git('rev-parse','HEAD').decode().strip()==HEAD and git('write-tree').decode().strip()==TREE and git('status','--porcelain=v1')==b''
 assert git('cat-file','commit',HEAD)==commit
 assert file(ROOT/'INPUTS.json',4<<20)==(mapraw,mapid) and file(ROOT/'campaign/RESULT.json',65536)==(failed,fid)
 report.update(source_files=9324,source_bytes=600353343,complete_source_bytes_and_logical_git_tree_preserved=True,source_non_git_directories=len(after['directories']),original_raw_commit=pin(commit),old_failed_result_unchanged=True,original_reference_map_unchanged=True,passed=True)
except BaseException:report['errors'].append(traceback.format_exc())
finally:
 report['terminal_process_ownership']=owner.finish() if owner else {'complete':False}
 report['elapsed_seconds']=time.monotonic()-began
 if not strict_owner(report['terminal_process_ownership']) or report['elapsed_seconds']>300:report['passed']=False
 changed=report.pop('changes');report['changes_record']=write('CHANGES.json',changed);report['changes_count']=len(changed)
 write('RESULT.json',report)
 print(json.dumps({'passed':report['passed'],'elapsed_seconds':report['elapsed_seconds'],'changes':len(changed),'errors':report['errors']}),flush=True)
sys.exit(0 if report['passed'] else 1)
