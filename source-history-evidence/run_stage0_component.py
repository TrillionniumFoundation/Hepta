from pathlib import Path
import ctypes, fcntl, hashlib, json, os, signal, stat, struct, subprocess, time, traceback

BASE=Path('/tmp/u15-source-failures-readback-a0c846c577cc/source-review/component')
ROOT=BASE/'source'
PREP=json.loads((BASE/'preparation.json').read_bytes())
OUTPUT=BASE/'native-stage0'
OUTPUT.mkdir(mode=0o700)
FIELDS=('st_dev','st_ino','st_size','st_mode','st_nlink','st_uid','st_mtime_ns','st_ctime_ns')
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def identity(s):return [getattr(s,k) for k in FIELDS]
watched={};fds=[];report={'schema':'hepta.current-frontend-history.actual-stage0-component.v1','passed':False,'whole_cold_qualified':False,'whole_native_delivery_qualified':False,'source_head':PREP['source_head'],'native_budget_seconds':180,'outer_observer_seconds':183,'cleanup_budget_seconds':3,'original_stage0_comparison_scope':'all original stage0 comparisons and publications, with both current/historical input lanes','files_before':{},'files_after':{}}
def save():
 (OUTPUT/'report.json').write_text(json.dumps(report,indent=2)+'\n')
def capture(path,expected=None):
 p=Path(path);fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW);fds.append(fd);before=os.fstat(fd);assert stat.S_ISREG(before.st_mode) and before.st_nlink==1
 raw=b''
 while True:
  b=os.read(fd,1048576)
  if not b:break
  raw+=b
 after=os.fstat(fd);assert identity(before)==identity(after) and len(raw)==before.st_size
 if expected is not None:assert pin(raw)==expected,(str(p),pin(raw),expected)
 watched[str(p)]=(fd,raw,identity(before));report['files_before'][str(p)]={**pin(raw),'identity':identity(before)}
 return raw
def sealed(name,raw):
 fd=os.memfd_create(name,os.MFD_ALLOW_SEALING|os.MFD_CLOEXEC);fds.append(fd);at=0
 while at<len(raw):at+=os.write(fd,raw[at:])
 os.lseek(fd,0,0);fcntl.fcntl(fd,1033,15);assert fcntl.fcntl(fd,1034)==15;return fd
began=time.monotonic_ns();child=None
try:
 assert ctypes.CDLL(None).prctl(36,1,0,0,0)==0
 for item in PREP['files']:
  path=BASE/item['path'] if item['path'].startswith('bootstrap/') else ROOT/item['path']
  capture(path,{k:item[k] for k in ('bytes','sha256')})
 plan=capture(BASE/'stage0.hiacases',{k:PREP['stage0'][k] for k in ('bytes','sha256')})
 directory=os.open(OUTPUT,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW);fds.append(directory)
 imports=[]
 for row in PREP['bindings']:
  if row['kind']==0:path=BASE/'bootstrap'/('hia-independent-subprocess' if row['alias']=='fast' else 'hia-cold-process-owner' if row['alias']=='cold' else ('hia-seed-assembly','hia-seed-projector','hia-seed-backend','hia-seed-filter-pack','hia-cold-qualification-driver','hia-independent-subprocess','hia-cold-process-owner')[row['index']])
  else:assert row['kind']==1;path=ROOT/row['source']
  raw=watched[str(path)][1];imports.append((row['alias'],sealed(row['alias'],raw),raw))
 plan_fd=sealed('stage0-plan',plan);journal_path=OUTPUT/'evidence.hiaqj';journal_fd=os.open(journal_path,os.O_CREAT|os.O_EXCL|os.O_RDWR,0o600);fds.append(journal_fd)
 words=[int.from_bytes(b'HIAQDR01','little'),os.getpid(),time.monotonic_ns()+180_000_000_000,directory,imports[0][1],imports[1][1],plan_fd,journal_fd,len(imports),len(plan),PREP['candidate_stage0_nodes']]
 request=struct.pack('<11Q',*words)+hashlib.sha256(plan).digest()+bytes(8)
 for alias,fd,raw in imports:request+=struct.pack('<4Q',fd,len(raw),len(alias),0)+hashlib.sha256(raw).digest()+alias.encode().ljust(128,b'\0')
 request_fd=sealed('stage0-request',request);(OUTPUT/'request.bin').write_bytes(request)
 executable=BASE/'bootstrap/hia-cold-qualification-driver'
 report.update(plan=pin(plan),request=pin(request),executable=pin(watched[str(executable)][1]),actual_stage0_nodes=PREP['candidate_stage0_nodes'],imports=[{'name':a,**pin(b)} for a,_,b in imports]);save()
 start=time.monotonic_ns()
 child=subprocess.Popen([str(executable)],stdin=request_fd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,pass_fds=fds,env={'PATH':'','LANG':'C','LC_ALL':'C'},start_new_session=True)
 report['pid']=child.pid;save();print(json.dumps({'started':child.pid,'native_budget':180,'outer_budget':183,'nodes':PREP['candidate_stage0_nodes']}),flush=True)
 try:stdout,stderr=child.communicate(timeout=183)
 except subprocess.TimeoutExpired:
  report['outer_timeout']=True
  try:os.killpg(child.pid,signal.SIGTERM)
  except ProcessLookupError:pass
  try:stdout,stderr=child.communicate(timeout=3)
  except subprocess.TimeoutExpired:
   try:os.killpg(child.pid,signal.SIGKILL)
   except ProcessLookupError:pass
   stdout,stderr=child.communicate(timeout=3)
  raise
 finally:
  report['native_outer_elapsed_ns']=time.monotonic_ns()-start;report['returncode']=child.returncode;save()
 (OUTPUT/'stdout.bin').write_bytes(stdout);(OUTPUT/'stderr.bin').write_bytes(stderr)
 journal=journal_path.read_bytes();report.update(stdout=pin(stdout),stderr=pin(stderr),journal=pin(journal));save()
 cleanup=time.monotonic_ns();reaped=[]
 while True:
  try:
   pid,status=os.waitpid(-1,os.WNOHANG)
   if pid:reaped.append([pid,status])
   else:
    assert time.monotonic_ns()-cleanup<3_000_000_000,'remaining descendants';time.sleep(.005)
  except ChildProcessError:break
 report.update(cleanup_ns=time.monotonic_ns()-cleanup,reaped_descendants=reaped,cleanup_terminal='ECHILD')
 assert child.returncode==0 and not stderr and len(stdout)==64
 header=struct.unpack_from('<4Q',stdout);assert header==(int.from_bytes(b'HIAQOK01','little'),PREP['candidate_stage0_nodes'],len(plan),len(journal)) and stdout[32:]==hashlib.sha256(journal).digest()
 publication=[]
 for row in PREP['publications']:
  p=OUTPUT/row['name'];b=p.read_bytes();s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_nlink==1;publication.append({'name':row['name'],**pin(b),'identity':identity(s)})
 assert len(publication)==19
 for name in ('hia-seed-assembly','hia-seed-projector','hia-seed-backend','hia-seed-filter-pack'):
  assert (OUTPUT/name).read_bytes()==watched[str(BASE/'bootstrap'/name)][1],name
 for path,(fd,raw,expected_id) in watched.items():
  before=os.fstat(fd);actual=os.pread(fd,len(raw)+1,0);after=os.fstat(fd);assert actual==raw and identity(before)==identity(after)==expected_id and identity(os.stat(path,follow_symlinks=False))==expected_id
  report['files_after'][path]={**pin(actual),'identity':identity(after)}
 report.update(passed=True,publications=publication,all_inputs_complete_bytes_and_8_stat_unchanged=True,original_four_stage0_images_byte_equal=True)
except BaseException:
 report['error']=traceback.format_exc();raise
finally:
 report['total_elapsed_ns']=time.monotonic_ns()-began;save()
 for fd in reversed(fds):os.close(fd)
 print(json.dumps({k:v for k,v in report.items() if k not in ('files_before','files_after','publications','imports')}),flush=True)
