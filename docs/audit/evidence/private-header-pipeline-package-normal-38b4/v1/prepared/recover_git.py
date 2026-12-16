"""Recover only the fixed source and retained baseline; no project execution."""
from pathlib import Path
import hashlib,json,os,shutil,signal,subprocess,time,traceback
ROOT=Path(__file__).resolve().parent
SOURCE=ROOT/'source'
OUT=ROOT/'input-recovery-001'
HEAD='33ef0d377ebc55139013836de906d718ae2c94f9'
TREE='2f6bc4dfebfdb50f9b3bc49fe64f85a000786f9a'
BASE='d869ec9e0b24d858e50cf1d133604bcb1210e50b'

def pin(b):
 return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),git_blob=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest())
def save(p,v): p.write_text(json.dumps(v,sort_keys=True,indent=2)+'\n')
def run(label,argv,seconds):
 assert not (OUT/(label+'.started.json')).exists()
 save(OUT/(label+'.started.json'),dict(argv=argv,timeout_seconds=seconds,status='STARTING'))
 start=time.monotonic_ns();p=None;timeout=False;error=None;cleanup=[]
 def exists():
  if p is None:return None
  try:os.killpg(p.pid,0);return True
  except ProcessLookupError:return False
 def stop(sig):
  cleanup.append(sig)
  try:os.killpg(p.pid,sig)
  except ProcessLookupError:pass
  end=time.monotonic()+3
  while time.monotonic()<end:
   p.poll()
   if p.returncode is not None and exists() is False:return
   time.sleep(.02)
 with (OUT/(label+'.stdout')).open('wb') as stdout,(OUT/(label+'.stderr')).open('wb') as stderr:
  try:
   p=subprocess.Popen(argv,cwd=ROOT,env=dict(os.environ,GIT_TERMINAL_PROMPT='0'),stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr,start_new_session=True)
   try:p.wait(timeout=seconds)
   except subprocess.TimeoutExpired:timeout=True
   residual=exists()
  except BaseException:error=traceback.format_exc();residual=None
  finally:
   if p is not None:
    if p.poll() is None or exists() is not False:stop(signal.SIGTERM)
    if p.poll() is None or exists() is not False:stop(signal.SIGKILL)
    p.poll()
 row=dict(label=label,argv=argv,timeout_seconds=seconds,pid=p.pid if p else None,
          returncode=p.returncode if p else None,timed_out=timeout,exception=error,
          root_reaped=p is not None and p.returncode is not None,
          group_present_after_wait=residual,group_absent=exists() is False,cleanup=cleanup,
          elapsed_ns=time.monotonic_ns()-start,stdout=pin((OUT/(label+'.stdout')).read_bytes()),stderr=pin((OUT/(label+'.stderr')).read_bytes()))
 row['success']=row['returncode']==0 and not timeout and error is None and row['root_reaped'] and residual is False and row['group_absent']
 save(OUT/(label+'.json'),row)
 if not row['success']:raise RuntimeError('data recovery failed: '+label)
 return (OUT/(label+'.stdout')).read_bytes()

def main():
 OUT.mkdir(exist_ok=False)
 report=dict(schema='hepta.private-header-package-fixed-git-recovery.v1',product_calls=0,project_imports=0,
             status='STARTED',source_head=HEAD,source_tree=TREE,retained_head=BASE,
             recovery_physical_observation_is_new=True,free_bytes_before=shutil.disk_usage(ROOT).free)
 try:
  assert not SOURCE.exists() and report['free_bytes_before']>=1200*1024*1024
  run('init',['/usr/bin/git','init',str(SOURCE)],20)
  run('fetch',['/usr/bin/git','-c','http.sslVerify=true','-c','http.sslCAInfo=/opt/codex/browser-runtime/acs-proxy-ca-bundle.pem',
               '-C',str(SOURCE),'fetch','--no-tags','--depth=1','https://github.com/TrillionniumFoundation/Hepta.git',HEAD,BASE],300)
  objects=run('fixed-commits',['/usr/bin/git','-C',str(SOURCE),'rev-parse',HEAD,HEAD+'^{tree}',BASE,BASE+'^{tree}'],20).decode().splitlines()
  assert objects==[HEAD,TREE,BASE,'5cfd3f02d3c156686bb3c5ccee9283a1eaa1cefc'],objects
  run('checkout',['/usr/bin/git','-C',str(SOURCE),'checkout','--detach',HEAD],60)
  assert run('actual-head',['/usr/bin/git','-C',str(SOURCE),'rev-parse','HEAD','HEAD^{tree}'],20).decode().splitlines()==[HEAD,TREE]
  assert run('status',['/usr/bin/git','-C',str(SOURCE),'status','--porcelain'],20)==b''
  report.update(status='FIXED_SOURCE_GIT_RECOVERED',retained_tree=objects[3],free_bytes_after=shutil.disk_usage(ROOT).free)
  assert report['free_bytes_after']>=256*1024*1024
 except BaseException:report.update(status='FAIL',exception=traceback.format_exc())
 finally:save(OUT/'RECOVERY.json',report);print(json.dumps(report,sort_keys=True))
 return 0 if report['status']=='FIXED_SOURCE_GIT_RECOVERED' else 1
if __name__=='__main__':raise SystemExit(main())
