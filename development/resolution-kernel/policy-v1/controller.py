from pathlib import Path
import hashlib, importlib.util, json, os, stat, sys, time

BASE=Path('/home/alex/HeptaRuntimeTasks/hia-resolution-kernel-policy-a0c846c577cc-v1')
OWNER=Path('/home/alex/HeptaRuntimeTasks/hia-resolution-kernel-checker-a0c846c577cc-v1/source/process_owner.py')
FIELDS=('st_dev','st_ino','st_mode','st_nlink','st_uid','st_gid','st_size','st_mtime_ns','st_ctime_ns')
def pin(raw):
 return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
def save(path,raw):
 path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
 with path.open('xb')as f:
  assert f.write(raw)==len(raw);f.flush();os.fsync(f.fileno())
 path.chmod(0o600)
def stamp(path):
 a=path.lstat();assert stat.S_ISREG(a.st_mode) and a.st_nlink==1
 raw=path.read_bytes();b=path.lstat()
 assert all(getattr(a,k)==getattr(b,k) for k in FIELDS)
 return {'pin':pin(raw),'attributes':{k:getattr(b,k) for k in FIELDS}}
payload=json.loads(sys.stdin.read())
assert payload['schema']=='hepta.root.resolution-kernel.source-policy-input.v1'
files=payload['files']
assert len(files)==4 and {r['path']for r in files}=={'tools/generate_hia_resolution_kernel.py','tools/hia_general_cnf_sha_sources.py','tools/hia_resolution_kernel_reference.py','tests/test_hia_resolution_kernel_policy.py'}
BASE.mkdir(mode=0o700,exist_ok=False);assert BASE.resolve(strict=True)==BASE
for row in files:
 raw=row['content'].encode();assert pin(raw)==row['pin']
 save(BASE/'source'/row['path'],raw)
OUTPUT=BASE/'evidence';OUTPUT.mkdir(mode=0o700);(BASE/'tmp').mkdir(mode=0o700)
owner_before=stamp(OWNER)
assert owner_before['pin']['sha256']=='36946082b3345f45ee2b28f1f810a22936d182a586cd0404154dfb01b3bd53a2'
before={r['path']:stamp(BASE/'source'/r['path'])for r in files}
save(OUTPUT/'source-before.json',(json.dumps(before,sort_keys=True,indent=2)+'\n').encode())
spec=importlib.util.spec_from_file_location('original_resolution_policy_owner',OWNER)
owner=importlib.util.module_from_spec(spec);spec.loader.exec_module(owner)
env={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8','LC_ALL':'C.UTF-8','PYTHONDONTWRITEBYTECODE':'1','PYTHONHASHSEED':'0','TMPDIR':str(BASE/'tmp'),'HIA_RESOLUTION_CONTROL_CASES':str(OUTPUT/'cases.json')}
argv=[sys.executable,'-I','-B',str(BASE/'source/tests/test_hia_resolution_kernel_policy.py')]
started=time.monotonic_ns()
result=owner.run_owned(argv,cwd=str(BASE/'source'),env=env,stdout_path=OUTPUT/'controls.stdout',stderr_path=OUTPUT/'controls.stderr',receipt_path=OUTPUT/'controls.owner.json',qualification_seconds=60,cleanup_seconds=3)
elapsed=time.monotonic_ns()-started
after={r['path']:stamp(BASE/'source'/r['path'])for r in files}
owner_after=stamp(OWNER)
save(OUTPUT/'source-after.json',(json.dumps(after,sort_keys=True,indent=2)+'\n').encode())
cleanup=result['cleanup']
assert cleanup['complete'] and cleanup['leader_reaped'] and cleanup['observed_echild'] and not cleanup['deadline_exceeded'] and not cleanup['remaining_direct_children'] and not cleanup['errors']
artifacts={name:pin((OUTPUT/name).read_bytes())for name in ('controls.stdout','controls.stderr','controls.owner.json','source-before.json','source-after.json')}
cases=None
if (OUTPUT/'cases.json').is_file():
 raw=(OUTPUT/'cases.json').read_bytes();artifacts['cases.json']=pin(raw)
 cases=json.loads(raw)
 assert cases['schema']=='hepta.resolution-kernel.source-policy-cases.v1'
 for index,row in enumerate(cases['cases']):
  import base64
  request=base64.b64decode(row['request_base64'],validate=True);reply=base64.b64decode(row['reply_base64'],validate=True)
  assert row['ordinal']==index and len(request)==row['request_bytes']
  assert hashlib.sha256(request).hexdigest()==row['request_sha256']
  assert len(reply)==row['output_bytes'] and hashlib.sha256(reply).hexdigest()==row['reply_sha256']
passed=result['returncode']==0 and not result['timed_out'] and cases is not None and cases['tests']==9 and cases['errors']==cases['failures']==cases['skipped']==0
report={'schema':'hepta.root.resolution-kernel.source-policy-result.v1','passed':passed,'owner':result,'elapsed_ns':elapsed,'source_before_after_equal':before==after,'owner_before_after_equal':owner_before==owner_after,'source_pins':{r['path']:r['pin']for r in files},'artifacts':artifacts,'case_count':len(cases['cases'])if cases is not None else None,'python':cases['python']if cases is not None else sys.version,'policy_sha256':cases['policy_sha256']if cases is not None else None,'native_executed':False,'installed_qualified':False,'existing_qualification_inventory_changed':False}
assert before==after and owner_before==owner_after
save(OUTPUT/'report.json',(json.dumps(report,sort_keys=True,indent=2)+'\n').encode())
print(json.dumps({'report':pin((OUTPUT/'report.json').read_bytes()),'passed':passed,'returncode':result['returncode'],'timed_out':result['timed_out'],'case_count':report['case_count'],'artifacts':artifacts}),flush=True)
raise SystemExit(0 if passed else 1)
