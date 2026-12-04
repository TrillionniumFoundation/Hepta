from pathlib import Path
from hashlib import sha1,sha256
import ctypes,errno,json,os,signal,stat,subprocess,time,traceback
task=Path("/home/qq/HeptaRuntimeTasks/hia-worker-sha-final-2a-20261204-b1359-v1")
source=task/"hepta";out=task/"full-chain-observer-v2";out.mkdir(mode=0o700)
head="2a03549ad6e9a6bf616a182b3888d10bdb2e134b";tree="b18e30cf14f211b24b94ae4122ca40c3ac5132d8"
python="/usr/bin/python3"
env=os.environ.copy()
for n in ("PYTHONPATH","PYTHONHOME"):env.pop(n,None)
env.update(TMPDIR=str(task/"tmp"),PYTHONDONTWRITEBYTECODE="1",GIT_OPTIONAL_LOCKS="0")
started=time.monotonic();deadline=started+6000
lib=ctypes.CDLL(None,use_errno=True);assert lib.prctl(36,1,0,0,0)==0
report={"schema":"hepta.hia.worker-sha-2a-final-chain-observation.v1","passed":False,"head":head,"tree":tree,"calls":[],"full_installed_worker_qualified":False,"all_eleven_mcp_qualified":False}
# Original producer bodies and the 6000-second aggregate remain unchanged.
# Additional complete physical source custody is observed inside that interval.
import types
helper=Path('/home/qq/HeptaRuntimeTasks/hia-worker-sha-final-2a-20261204-b1359-v1-prepare-driver.py')
helper_raw=helper.read_bytes()
assert len(helper_raw)==17199 and sha256(helper_raw).hexdigest()=='0bd1707e0248496e375ce4651f2840e6b9346cf37ad5129d07a65d0c3c682302'
u=types.ModuleType('fixed_2a_source_custody');u.__file__=str(helper)
exec(compile(helper_raw,str(helper),'exec'),u.__dict__)
assert u.SOURCE==source and u.BASE==head and u.TREE==tree
source_before=None
own_raw,own_pin=u.read(__file__);helper_pin=u.read(helper)[1]
report.update(driver=own_pin,source_custody_observer=helper_pin,original_aggregate_seconds=6000,original_cleanup_seconds=3)
EXPECTED_PLANS={
 'examples/hia_bootstrap/cold_build_plans/build-plan.json':{'bytes':70807,'sha256':'158b1061021c8136e5b76769703b6c7fc8fb27dd9874f2b98f23b317f875f511'},
 'examples/hia_bootstrap/cold_source_bootstrap_plans/build-plan.json':{'bytes':14362,'sha256':'2fa85942161b00f88fe04436b9d3db05662e3086c2f2c3e3ba35a6cd7310b660'},
}
EXPECTED_RECEIPTS={
 'REPORT.json':{'bytes':11186,'sha256':'b8419792f3dd1f365fd8b3147374b573ce9a3b869ff44fcf6fd3b031c7a1dbff'},
 'SOURCE-BEFORE.json':{'bytes':4552273,'sha256':'7a2b977b0831f37da50c7b5fc0c4dfa84ca33c04c3fa9d0ee60c3980d3e07b67'},
 'preparation/report.json':{'bytes':10213,'sha256':'4593158d412c8a55641b262db8a200a8c9adbddfabd277646118c095f6e57202'},
 'preparation/after-source-pins.json':{'bytes':316242,'sha256':'91bde0e47cd62eb52dbdea799167dad1110c3fd1408344b1bf2db67b93264249'},
}
input_identities={};initial_files=None;after_pins=None
def admit_completed_preparation():
 global initial_files,after_pins
 documents={}
 for name,expected in EXPECTED_RECEIPTS.items():
  raw,identity=u.read(task/name)
  assert u.pin(raw)==expected,name
  documents[name]=json.loads(raw);input_identities[str(task/name)]=identity
 failed=documents['REPORT.json'];prep=documents['preparation/report.json']
 assert failed['passed'] is False and failed['base']==head and failed['tree']==tree
 assert [c['label'] for c in prep['calls']]==['release-source-dependencies','release-stage-recipes','worker-native-authority','native-contract-producer','worker-native-authority-check','source_release_cold_admit-check','cold_report_admit-check','release-stage-recipes-check','release-contract-check']
 assert all(c['returncode']==0 and c['stderr']['bytes']==0 for c in prep['calls'])
 assert prep['passed'] is True and prep['base_commit']==head and prep['changed_sources']==[]
 assert set(prep['changed_development_artifacts'])==set(EXPECTED_PLANS)
 assert prep['plan_regeneration_twice_exact'] is True and prep['source_count']==1898 and prep['phase_count']==60 and prep['qualification_nodes']==479882
 assert prep['whole_cold_qualified'] is False and prep['whole_native_delivery_qualified'] is False
 initial_files=documents['SOURCE-BEFORE.json'];after_pins=documents['preparation/after-source-pins.json']
 assert set(EXPECTED_PLANS)<=set(after_pins)
 for name,expected in EXPECTED_PLANS.items():assert after_pins[name]==expected,name
 original_receipt,receipt_id=u.read(u.ROOTS/'original-roots.json',0o400)
 original_custody,custody_id=u.read(u.ROOTS/'custody.json',0o400)
 assert u.pin(original_receipt)=={'bytes':1982,'sha256':u.RECEIPT_SHA}
 assert u.pin(original_custody)=={'bytes':2539,'sha256':u.CUSTODY_SHA}
 roots=json.loads(original_receipt);custody=json.loads(original_custody)
 assert [r['name'] for r in roots['bootstrap']]==list(u.NAMES)==[r['name'] for r in custody['files']]
 input_identities[str(u.ROOTS/'original-roots.json')]=receipt_id
 input_identities[str(u.ROOTS/'custody.json')]=custody_id
 for row,authority in zip(roots['bootstrap'],custody['files']):
  name=row['name'];original,original_id=u.read(u.ROOTS/name,0o500);copied,copied_id=u.read(task/'roots'/name,0o500)
  expected={k:row[k] for k in ('bytes','sha256')}
  assert copied==original and u.pin(original)==expected=={k:authority[k] for k in expected}
  assert sha1(b'blob '+str(len(original)).encode()+b'\0'+original).hexdigest()==authority['git_blob']
  input_identities[str(u.ROOTS/name)]=original_id;input_identities[str(task/'roots'/name)]=copied_id
 for name in ('preseed/report.json','root-path-transport.json','roots/original-roots.json','preparation/native-contract-producer.stdout'):
  raw,identity=u.read(task/name);input_identities[str(task/name)]=identity
  if name=='preparation/native-contract-producer.stdout':
   assert u.pin(raw)==prep['native_contract'] and raw==u.read(source/u.CONTRACT)[0]
  elif name=='preseed/report.json':
   seeds=json.loads(raw);assert seeds['passed'] is True and seeds['target_or_successor_compiler_used'] is False
   assert len(seeds['sources'])==14 and len(seeds['invocations'])==53
  elif name=='roots/original-roots.json':
   mapped=json.loads(raw)
   for previous,current in zip(roots['bootstrap'],mapped['bootstrap']):
    assert current['path']==str(task/'roots'/previous['name'])
    current['path']=previous['path']
   assert mapped==roots
 return {'schema':'hepta.hia.2a-completed-preparation-read-only-admission.v1',
         'original_observer_failed_preserved':True,'original_observer_job':'1a2405a701e-e37d-8adf',
         'original_native_preparation_passed':True,'native_steps_replayed':False,
         'exact_development_artifacts':EXPECTED_PLANS,'original_receipts':EXPECTED_RECEIPTS,
         'input_identities':input_identities}
def source_custody():
 assert initial_files is not None and after_pins is not None
 actual=u.inventory(initial_files)
 assert set(actual['files'])-set(initial_files['files'])==set(EXPECTED_PLANS)
 assert set(initial_files['files'])<=set(actual['files']) and actual['tracked_count']==8643
 for name,before in initial_files['files'].items():
  now=actual['files'][name]
  assert all(now[k]==before[k] for k in ('bytes','sha256','git_blob','git_mode','tracked')),name
 for name,expected in after_pins.items():
  assert name in actual['files'] and {k:actual['files'][name][k] for k in ('bytes','sha256')}==expected,name
 for name,expected in EXPECTED_PLANS.items():
  row=actual['files'][name]
  assert {k:row[k] for k in ('bytes','sha256')}==expected and row['git_mode']=='100644' and row['tracked'] is False,name
 return actual
def verify_observer_image():
 import sys
 assert sys.version==observer_preflight['python_version']
 target=Path(python).resolve(strict=True)
 assert str(target)==observer_preflight['real_executable']
 fd=os.open(target,os.O_RDONLY|os.O_CLOEXEC|os.O_NOFOLLOW)
 try:
  before=os.fstat(fd);parts=[]
  assert stat.S_ISREG(before.st_mode) and before.st_uid==0 and before.st_nlink==1
  while part:=os.read(fd,1048576):parts.append(part)
  raw=b''.join(parts)
  assert u.stamp(before)==u.stamp(os.fstat(fd))==u.stamp(target.lstat())==observer_preflight['image']['physical']
  assert u.pin(raw)=={k:observer_preflight['image'][k] for k in ('bytes','sha256')}
 finally:os.close(fd)
 return observer_preflight['image']
def admit_observer_environment():
 global observer_preflight
 previous,previous_id=u.read(task/'full-chain-observer-v1/SUMMARY.json')
 assert u.pin(previous)=={'bytes':3670,'sha256':'35669dc1a8c3885e5173640f5a26998b41995d0989347c1cf903e4118b38a406'}
 old=json.loads(previous)
 assert old['passed'] is False and old['calls']==[] and old['terminal_cleanup']=={'complete':True,'reaped':[],'terminal':'ECHILD'}
 assert old['source_unchanged'] and old['full_physical_source_unchanged_after_failure']
 path=task/'observer-python-preflight-v1/REPORT.json';raw,identity=u.read(path)
 assert u.pin(raw)=={'bytes':2627,'sha256':'8ca45f2c4b67584448ac2da5a78d4380a80cd1cb57bde58b2002de5ec6785e8f'}
 observer_preflight=json.loads(raw)
 assert observer_preflight['passed'] is True and observer_preflight['source_head']==head and observer_preflight['source_tree']==tree
 assert observer_preflight['native_producer_invocations']==0 and observer_preflight['prior_failed_job']=='1a2406461b0-e37d-8b94'
 assert observer_preflight['python_executable']==python
 names={'tools/hia_native_cold_construct.py','tools/hia_native_cold_export.py','tools/hia_native_cold_chain.py'}
 assert {r['path'] for r in observer_preflight['modules']}==names
 for row in observer_preflight['modules']:
  body,current=u.read(source/row['path'],0o644)
  assert current=={k:row[k] for k in ('bytes','sha256','physical')} and row['original_main_called'] is False
  assert sha1(b'blob '+str(len(body)).encode()+b'\0'+body).hexdigest()==row['git_blob']
 assert set(observer_preflight['original_producer_output_roots_absent'])=={'build-v1','export-v1','chain-v1'}
 assert all(observer_preflight['original_producer_output_roots_absent'].values())
 assert not any((task/n).exists() for n in observer_preflight['original_producer_output_roots_absent'])
 input_identities[str(task/'full-chain-observer-v1/SUMMARY.json')]=previous_id
 input_identities[str(path)]=identity
 report['observer_environment_repair']={'original_failed_job':'1a2406461b0-e37d-8b94','original_failed_summary':previous_id,'read_only_preflight':identity,'actual_python':python,'actual_version':observer_preflight['python_version'],'actual_image':verify_observer_image(),'native_producer_replay':False}
def pin(p):
 b=Path(p).read_bytes();return {"bytes":len(b),"sha256":sha256(b).hexdigest()}
def save():(out/"SUMMARY.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
def physical():
 assert subprocess.check_output(["/usr/bin/git","rev-parse","HEAD"],cwd=source,env=env).decode().strip()==head
 assert subprocess.check_output(["/usr/bin/git","rev-parse","HEAD^{tree}"],cwd=source,env=env).decode().strip()==tree
 count=0;size=0;digest=sha256()
 for row in subprocess.check_output(["/usr/bin/git","ls-tree","-rz","--full-tree","HEAD"],cwd=source,env=env).split(b"\0"):
  if not row:continue
  meta,name=row.split(b"\t");mode,kind,blob=meta.split();path=source/os.fsdecode(name);st=path.lstat()
  assert kind==b"blob" and mode in (b"100644",b"100755") and stat.S_ISREG(st.st_mode) and st.st_nlink==1
  assert stat.S_IMODE(st.st_mode)==(0o755 if mode==b"100755" else 0o644)
  raw=path.read_bytes();assert sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest().encode()==blob
  count+=1;size+=len(raw);digest.update(row+b"\0")
 assert subprocess.check_output(["/usr/bin/git","status","--porcelain=v1","--untracked-files=no"],cwd=source,env=env)==b""
 return {"files":count,"bytes":size,"full_ls_tree_sha256":digest.hexdigest()}
def reap():
 t=time.monotonic()+3;rows=[]
 while True:
  try:
   pid,status=os.waitpid(-1,os.WNOHANG)
   if pid:rows.append([pid,status]);continue
  except ChildProcessError:return {"complete":True,"terminal":"ECHILD","reaped":rows}
  if time.monotonic()>=t:return {"complete":False,"terminal":"children-remain","reaped":rows}
  time.sleep(0.02)
def run(label,args):
 verify_observer_image()
 print("FINAL_CHAIN_BEGIN",label,flush=True);t=time.monotonic()
 with (out/(label+".stdout")).open("xb") as stdout,(out/(label+".stderr")).open("xb") as stderr:
  child=subprocess.Popen(args,cwd=source,env=env,stdout=stdout,stderr=stderr,start_new_session=True)
  try:code=child.wait(timeout=max(.1,deadline-time.monotonic()))
  except subprocess.TimeoutExpired:
   os.killpg(child.pid,signal.SIGTERM)
   try:child.wait(timeout=3)
   except subprocess.TimeoutExpired:os.killpg(child.pid,signal.SIGKILL);child.wait()
   report["observer_timeout"]=True;save();raise
 cleanup=reap()
 row={"label":label,"argv":args,"returncode":code,"elapsed_seconds":time.monotonic()-t,"stdout":pin(out/(label+".stdout")),"stderr":pin(out/(label+".stderr")),"cleanup":cleanup}
 report["calls"].append(row);save();print("FINAL_CHAIN_TERMINAL",json.dumps(row),flush=True)
 assert code==0 and cleanup["complete"],row
try:
 admit_observer_environment()
 admission=admit_completed_preparation();source_before=source_custody()
 for name,identity in input_identities.items():assert u.read(name)[1]==identity,name
 admission['full_source_inventory']=u.write_json(out/"SOURCE-BEFORE.json",source_before)
 report['preparation_read_only_admission']=u.write_json(out/'PREPARATION-READ-ONLY-ADMISSION.json',admission)
 report["full_physical_source_before"]=admission['full_source_inventory']
 report["source_before"]=physical();assert report["source_before"]["files"]==8643
 fs=os.statvfs(task);report["available_bytes_before"]=fs.f_bavail*fs.f_frsize;save()
 prep=json.loads((task/"preparation/report.json").read_bytes())
 assert prep["passed"] and prep["base_commit"]==head and prep["changed_sources"]==[] and prep["source_count"]==1898
 run("construction",[python,"-I","-B","tools/hia_native_cold_construct.py","--source",str(source),"--head",head,"--preparation",str(task/"preparation"),"--preseed",str(task/"preseed"),"--output",str(task/"build-v1")])
 run("native-source-export",[python,"-I","-B","tools/hia_native_cold_export.py","--source",str(source),"--build",str(task/"build-v1"),"--preparation",str(task/"preparation"),"--output",str(task/"export-v1")])
 run("cold-release-install-rebuild",[python,"-I","-B","tools/hia_native_cold_chain.py","--source",str(source),"--head",head,"--preparation",str(task/"preparation"),"--build",str(task/"build-v1"),"--export",str(task/"export-v1"),"--output",str(task/"chain-v1")])
 q=json.loads((task/"chain-v1/qualification.json").read_bytes())
 assert q["passed"] and q["whole_cold_qualified"] and q["source_head"]==head
 assert physical()==report["source_before"]
 assert source_custody()==source_before
 verify_observer_image()
 for name,identity in input_identities.items():assert u.read(name)[1]==identity,name
 assert u.read(__file__)[0]==own_raw and u.read(helper)[1]==helper_pin
 report["full_source_bytes_modes_names_and_physical_unchanged"]=True
 report.update(passed=True,source_unchanged=True,qualification=pin(task/"chain-v1/qualification.json"),elapsed_seconds=time.monotonic()-started)
 save();print("FINAL_NATIVE_CHAIN_OBSERVER_PASS",json.dumps({"head":head,"qualification":report["qualification"],"elapsed_seconds":report["elapsed_seconds"]}),flush=True)
except BaseException:
 report["error"]=traceback.format_exc();report["elapsed_seconds"]=time.monotonic()-started
 try:report["source_unchanged"]=physical()==report.get("source_before")
 except BaseException:report["source_terminal_error"]=traceback.format_exc()
 try:report["full_physical_source_unchanged_after_failure"]=(source_before is not None and source_custody()==source_before)
 except BaseException:report["full_physical_source_terminal_error"]=traceback.format_exc()
 report["terminal_cleanup"]=reap();save();raise
