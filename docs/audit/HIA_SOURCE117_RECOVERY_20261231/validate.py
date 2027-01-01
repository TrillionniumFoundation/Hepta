import json,os,subprocess,time,hashlib,signal,traceback
from pathlib import Path
os.umask(0o022)
os.sched_setaffinity(0,{1})
r=Path(os.environ['HIA_SOURCE117_REPOSITORY'])
out=Path(str(Path(os.environ['HIA_SOURCE117_OUTPUT']) / 'derived-source-validation-v1'));out.mkdir(exist_ok=False)
tmp=r.parent/'source-validation-tmp';tmp.mkdir()
py=os.environ['HIA_SOURCE117_PYTHON']
env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',TMPDIR=str(tmp),TMP=str(tmp),TEMP=str(tmp))
surface=os.environ['HIA_SOURCE117_EXECUTION_SURFACE']
assert surface in ('local-executor','github-actions')
report={'schema':'hia.core.main9a-inventory-union-source-validation.local-v1','execution_surface':surface,'base':'4674035adabe4377de6556ba0cd76153fc16a6b5','incoming':'9a26894ff9da20a9da97e616205b28c9f58c65ad','commands':[],'native_qualified':False,'independent_local_run':surface=='local-executor','independent_hosted_run':surface=='github-actions','previous_local3553_outcome':'FAIL_SIGKILL_84.409182255_SECONDS_CAUSE_UNESTABLISHED','previous_local29250_outcome':'UNKNOWN_SOURCE_EXECUTOR_REPLACED','remote_v3_outcome':'UNKNOWN','python':subprocess.check_output([py,'--version'],text=True).strip(),'cpu_affinity':sorted(os.sched_getaffinity(0))}
def save():(out/'receipt.json').write_text(json.dumps(report,indent=2)+'\n')
def run(name,args,limit=900):
 argv=[py,'-B',*args];t=time.monotonic();timed=False
 report['active']={'name':name,'argv':argv};save();print(json.dumps(report['active']),flush=True)
 with (out/(name+'.stdout')).open('wb') as so,(out/(name+'.stderr')).open('wb') as se:
  p=subprocess.Popen(argv,cwd=r,env=env,stdout=so,stderr=se,start_new_session=True)
  try:p.wait(timeout=limit)
  except subprocess.TimeoutExpired:
   timed=True;os.killpg(p.pid,signal.SIGTERM)
   try:p.wait(timeout=3)
   except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);p.wait()
 row={'name':name,'argv':argv,'seconds':time.monotonic()-t,'rc':p.returncode,'timed_out':timed}
 for channel in ('stdout','stderr'):
  b=(out/(name+'.'+channel)).read_bytes();row[channel]={'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
 report['commands'].append(row);report.pop('active',None);save();print(json.dumps(row),flush=True)
 if p.returncode:raise RuntimeError(name+' failed')
 return row
try:
 for mode in ('write','check'):
  run('author-'+mode,['tools/refresh_hia_derived.py','--'+mode,'--report',str(out/(mode+'-author-records.json'))],900)
  value=json.loads((out/(mode+'-author-records.json')).read_text())
  assert value['status']=='CURRENT' and value['core_authors']==98 and len(value['author_records'])==117 and value['current_inventory_author_stages']==1 and value['current_inventory_source_outputs']==1
  if mode=='check':assert value['changed']==[]
  report[mode]={'core_authors':value['core_authors'],'stages':len(value['author_records']),'changed':value['changed']};save()
 run('integrated-source-controls',['tools/run_hia_unittest_gate.py','tests.test_hia_derived_refresh','tests.test_hia_core_backend_support_result','tests.test_hia_core_value_result','tests.test_hia_compiler_object_service','tests.test_hia_compiler_object_service_qualification','tests.test_hia_program_admission_result','tests.test_hia_agent_installed_resources','tests.test_hia_construction_refresh','tests.test_hia_current_native_source_authority','tests.test_hia_current_release_inventory','tests.test_hia_release_source_plan'],900)
 p=subprocess.run(['git','diff','--check'],cwd=r,capture_output=True)
 (out/'git-diff-check.stdout').write_bytes(p.stdout);(out/'git-diff-check.stderr').write_bytes(p.stderr);assert p.returncode==0
 patch=subprocess.check_output(['git','diff','--binary','--full-index','4674035adabe4377de6556ba0cd76153fc16a6b5'],cwd=r)
 (out/'complete-union.patch').write_bytes(patch)
 report['patch']={'bytes':len(patch),'sha256':hashlib.sha256(patch).hexdigest()}
 report['status']='PASS';save();print(json.dumps({'status':'PASS','patch':report['patch'],'receipt':str(out/'receipt.json')}),flush=True)
except BaseException as error:
 report['status']='FAIL';report['error']=repr(error);report['traceback']=traceback.format_exc();save();raise
