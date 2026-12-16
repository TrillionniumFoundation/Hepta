"""Recover two fixed public Git inputs; no project import or product execution."""
from pathlib import Path
import hashlib,json,os,shutil,signal,subprocess,time,traceback
ROOT=Path('/tmp/hia-current-core-pipeline-package-normal-001')
SOURCE=ROOT/'source'
OUT=ROOT/'input-recovery-001'
HEAD='5851ea5204d12190c0ca5df701148313b8c89951'
TREE='d49631cbd321252e44278184564a51c81e5e48e6'
RETAINED='d869ec9e0b24d858e50cf1d133604bcb1210e50b'
RETAINED_TREE='5cfd3f02d3c156686bb3c5ccee9283a1eaa1cefc'
REPO='https://github.com/TrillionniumFoundation/Hepta.git'
CA='/opt/codex/browser-runtime/acs-proxy-ca-bundle.pem'
def save(name,value):
 (OUT/name).write_text(json.dumps(value,indent=2,sort_keys=True)+'\n')
def run(label,argv,timeout):
 row={'label':label,'argv':argv,'timeout_seconds':timeout,'success':False}
 started=time.monotonic_ns();p=None;env=os.environ.copy()
 env.update(GIT_TERMINAL_PROMPT='0',GIT_OPTIONAL_LOCKS='0')
 try:
  with (OUT/(label+'.stdout')).open('xb') as out,(OUT/(label+'.stderr')).open('xb') as err:
   p=subprocess.Popen(argv,cwd=ROOT,env=env,stdin=subprocess.DEVNULL,stdout=out,stderr=err,start_new_session=True)
   row['pid']=p.pid;save(label+'.started.json',row)
   try:row['returncode']=p.wait(timeout=timeout);row['timed_out']=False
   except subprocess.TimeoutExpired:row['timed_out']=True
 except BaseException:row['exception']=traceback.format_exc()
 finally:
  if p is not None:
   def present():
    try:os.killpg(p.pid,0);return True
    except ProcessLookupError:return False
   row['group_present_after_wait']=present()
   for sig in [signal.SIGTERM,signal.SIGKILL]:
    if present():
     try:os.killpg(p.pid,sig)
     except ProcessLookupError:pass
     deadline=time.monotonic()+3
     while present() and time.monotonic()<deadline:p.poll();time.sleep(0.01)
   row['returncode']=p.poll();row['root_reaped']=p.returncode is not None;row['group_absent']=not present()
  row['elapsed_ns']=time.monotonic_ns()-started
  for suffix in ['stdout','stderr']:
   path=OUT/(label+'.'+suffix)
   if path.exists():
    raw=path.read_bytes();row[suffix]={'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
  row['success']=(row.get('returncode')==0 and row.get('timed_out') is False and not row.get('exception') and row.get('root_reaped') is True and row.get('group_absent') is True and row.get('group_present_after_wait') is False)
  save(label+'.json',row)
 print(json.dumps(row,sort_keys=True),flush=True)
 if not row['success']:raise RuntimeError('original Git transport failed: '+label)
 return (OUT/(label+'.stdout')).read_text()
def main():
 ROOT.mkdir(exist_ok=False);OUT.mkdir()
 result={'schema':'hepta.audit.pipeline-package-fixed-git-recovery.v1','status':'FAIL','source_head':HEAD,'source_tree':TREE,'retained_head':RETAINED,'retained_tree':RETAINED_TREE,'project_imports':0,'product_calls':0,'recovery_physical_observation_is_new':True}
 try:
  assert Path(CA).is_file() and shutil.disk_usage(ROOT).free>713342496+(256<<20)
  run('init',['/usr/bin/git','init',str(SOURCE)],20)
  run('fetch',['/usr/bin/git','-c','http.sslVerify=true','-c','http.sslCAInfo='+CA,'-C',str(SOURCE),'fetch','--no-tags','--depth=1',REPO,HEAD,RETAINED],300)
  actual=run('fixed-commits',['/usr/bin/git','-C',str(SOURCE),'rev-parse',HEAD,HEAD+'^{tree}',RETAINED,RETAINED+'^{tree}'],20).splitlines()
  assert actual==[HEAD,TREE,RETAINED,RETAINED_TREE],actual
  assert shutil.disk_usage(ROOT).free>713342496+(256<<20)
  run('checkout',['/usr/bin/git','-C',str(SOURCE),'checkout','--detach',HEAD],60)
  assert run('actual-head',['/usr/bin/git','-C',str(SOURCE),'rev-parse','HEAD','HEAD^{tree}'],20).splitlines()==[HEAD,TREE]
  assert run('status',['/usr/bin/git','-C',str(SOURCE),'status','--porcelain=v1','--untracked-files=all'],30)==''
  result['status']='FIXED_SOURCE_GIT_RECOVERED';result['free_bytes_after']=shutil.disk_usage(ROOT).free
 except BaseException:result['exception']=traceback.format_exc()
 finally:save('RECOVERY.json',result)
 print(json.dumps(result,sort_keys=True),flush=True)
 return 0 if result['status']=='FIXED_SOURCE_GIT_RECOVERED' else 1
if __name__=='__main__':raise SystemExit(main())
