from pathlib import Path
import base64, hashlib, importlib.util, json, os, stat, sys, time

BASE=Path('/home/alex/HeptaRuntimeTasks/hia-resolution-kernel-model-a0c846c577cc-v1')
INST=Path('/home/alex/HeptaRuntimeTasks/hia-resolution-kernel-checker-a0c846c577cc-v1')
FIELDS=('st_dev','st_ino','st_mode','st_nlink','st_uid','st_gid','st_size','st_mtime_ns','st_ctime_ns')
def pin(raw):
 return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
def save(path,raw):
 path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
 with path.open('xb')as f:
  assert f.write(raw)==len(raw);f.flush();os.fsync(f.fileno())
 path.chmod(0o600)
def stamp(path,allow_link=False):
 a=path.lstat()
 if stat.S_ISLNK(a.st_mode):
  assert allow_link and path.resolve(strict=True).is_relative_to(INST/'checker')
  raw=os.readlink(path).encode();p=pin(raw)
 else:
  assert stat.S_ISREG(a.st_mode) and a.st_nlink==1
  sha=hashlib.sha256();git=hashlib.sha1(b'blob '+str(a.st_size).encode()+b'\0');size=0
  with path.open('rb')as stream:
   while chunk:=stream.read(1048576):size+=len(chunk);sha.update(chunk);git.update(chunk)
  assert size==a.st_size
  p={'bytes':size,'sha256':sha.hexdigest(),'git_blob':git.hexdigest()}
 b=path.lstat();assert all(getattr(a,k)==getattr(b,k)for k in FIELDS)
 return {'pin':p,'attributes':{k:getattr(b,k)for k in FIELDS},'symlink':stat.S_ISLNK(b.st_mode)}
def checker_snapshot():
 out={}
 for directory,dirs,names in os.walk(INST/'checker',followlinks=False):
  assert not any((Path(directory)/d).is_symlink() for d in dirs)
  for name in names:
   path=Path(directory)/name;out[str(path.relative_to(INST/'checker'))]=stamp(path,True)
 return out
payload=json.loads(sys.stdin.read())
assert payload['schema']=='hepta.root.resolution-kernel.development-input.v1'
files=payload['files'];assert len(files)==3 and {x['path']for x in files}=={'proof-kernel/HiaResolutionKernel.lean','tools/hia_resolution_kernel_reference.py','tests/test_hia_resolution_kernel_reference.py'}
BASE.mkdir(mode=0o700,exist_ok=False);assert BASE.resolve(strict=True)==BASE
for row in files:
 raw=base64.b64decode(row['base64'],validate=True);assert pin(raw)==row['pin'];save(BASE/'source'/row['path'],raw)
OUTPUT=BASE/'evidence';OUTPUT.mkdir(mode=0o700);(BASE/'tmp').mkdir(mode=0o700)
owner_path=INST/'source/process_owner.py';assert pin(owner_path.read_bytes())['sha256']=='36946082b3345f45ee2b28f1f810a22936d182a586cd0404154dfb01b3bd53a2'
lean=INST/'checker/lean-4.19.0-linux/bin/lean';assert stamp(lean)['pin']['sha256']=='92c3d35b5bfaa5e0fea413a775d504cf46cd95e1345df61c2274f76779e7e023'
source_before={r['path']:stamp(BASE/'source'/r['path'])for r in files}
owner_before=stamp(owner_path);checker_before=checker_snapshot()
save(OUTPUT/'source-before.json',(json.dumps(source_before,sort_keys=True,indent=2)+'\n').encode())
save(OUTPUT/'checker-before.json',(json.dumps(checker_before,sort_keys=True,indent=2)+'\n').encode())
spec=importlib.util.spec_from_file_location('resolution_kernel_original_process_owner',owner_path)
owner=importlib.util.module_from_spec(spec);spec.loader.exec_module(owner)
env={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8','LC_ALL':'C.UTF-8','PYTHONDONTWRITEBYTECODE':'1','PYTHONHASHSEED':'0','TMPDIR':str(BASE/'tmp')}
calls=[]
for label,argv in [('lean-model',[str(lean),str(BASE/'source/proof-kernel/HiaResolutionKernel.lean')]),('reference-nine-controls',['/usr/bin/python3','-I','-B',str(BASE/'source/tests/test_hia_resolution_kernel_reference.py')])]:
 started=time.monotonic_ns()
 result=owner.run_owned(argv,cwd=str(BASE/'source'),env=env,stdout_path=OUTPUT/(label+'.stdout'),stderr_path=OUTPUT/(label+'.stderr'),receipt_path=OUTPUT/(label+'.owner.json'),qualification_seconds=60,cleanup_seconds=3)
 calls.append({'label':label,'argv':argv,'owner':result,'elapsed_ns':time.monotonic_ns()-started,'stdout':pin((OUTPUT/(label+'.stdout')).read_bytes()),'stderr':pin((OUTPUT/(label+'.stderr')).read_bytes())})
 c=result['cleanup'];assert c['complete'] and c['leader_reaped'] and c['observed_echild'] and not c['deadline_exceeded'] and not c['remaining_direct_children'] and not c['errors']
source_after={r['path']:stamp(BASE/'source'/r['path'])for r in files};checker_after=checker_snapshot();owner_after=stamp(owner_path)
save(OUTPUT/'source-after.json',(json.dumps(source_after,sort_keys=True,indent=2)+'\n').encode())
save(OUTPUT/'checker-after.json',(json.dumps(checker_after,sort_keys=True,indent=2)+'\n').encode())
passed=all(c['owner']['returncode']==0 and not c['owner']['timed_out'] for c in calls)
report={'schema':'hepta.root.resolution-kernel.development-result.v1','passed':passed,'calls':calls,'source_before_after_equal':source_before==source_after,'owner_before_after_equal':owner_before==owner_after,'checker_before_after_equal':checker_before==checker_after,'checker_file_count':len(checker_before),'checker_bytes':sum(r['pin']['bytes']for r in checker_before.values()),'source_pins':{r['path']:r['pin']for r in files},'kernel_model_checked':calls[0]['owner']['returncode']==0,'parser_hash_native_correspondence_proved':False,'native_product_qualified':False,'existing_seven_model_inventory_changed':False}
assert report['source_before_after_equal'] and report['owner_before_after_equal'] and report['checker_before_after_equal']
save(OUTPUT/'report.json',(json.dumps(report,sort_keys=True,indent=2)+'\n').encode())
print(json.dumps({'report':pin((OUTPUT/'report.json').read_bytes()),'passed':passed,'calls':[{'label':c['label'],'returncode':c['owner']['returncode'],'timed_out':c['owner']['timed_out'],'stdout':c['stdout'],'stderr':c['stderr']}for c in calls],'native_product_qualified':False}),flush=True)
raise SystemExit(0 if passed else 1)
