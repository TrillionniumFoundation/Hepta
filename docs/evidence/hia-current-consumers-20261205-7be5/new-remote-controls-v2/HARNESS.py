import hashlib,json,os,pathlib,subprocess,sys,time
root=pathlib.Path('/home/qq/hia-p1-current-consumers-7be5b2c0120d-20261205')
source=root/'source'; evidence=root/'new-remote-controls-v2'
evidence.mkdir(mode=0o700,exist_ok=False)
changed=[]
for record in subprocess.check_output(['/usr/bin/git','-C',str(source),'ls-files','--stage','-z']).split(b'\0'):
 if not record:continue
 header,name=record.split(b'\t',1);mode,blob,stage=header.split()
 path=source/name.decode()
 if path.is_file() and not path.is_symlink() and mode in (b'100644',b'100755'):
  expected=0o644 if mode==b'100644' else 0o755
  before=path.stat().st_mode&0o777
  if before!=expected:
   raw=path.read_bytes();path.chmod(expected)
   assert path.read_bytes()==raw
   changed.append({'path':name.decode(),'before':before,'after':expected,'sha256':hashlib.sha256(raw).hexdigest()})
(evidence/'GIT-MODE-PREPARATION.json').write_text(json.dumps({'host_umask':oct(os.umask(0o077)),'changed':changed,'bytes_rewritten':False},indent=2)+'\n')
files=['tools/hia_maintenance_current_submissions.py','tools/hia_maintenance_current_audit.py','tools/hia_maintenance_current_caller_costs.py','tests/test_hia_maintenance_current_submissions.py','tests/test_hia_maintenance_current_consumers.py']
def pins():return {name:{'bytes':len((source/name).read_bytes()),'sha256':hashlib.sha256((source/name).read_bytes()).hexdigest(),'mode':(source/name).stat().st_mode&0o777} for name in files}
before=pins()
command=['/usr/bin/python3','-B','-m','unittest','tests.test_hia_maintenance_current_submissions','tests.test_hia_maintenance_current_consumers','-v']
started=time.monotonic_ns()
result=subprocess.run(command,cwd=source,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=45,check=False,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
streams={}
for stream,raw in (('stdout',result.stdout),('stderr',result.stderr)):
 (evidence/stream).write_bytes(raw);streams[stream]={'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
report={'schema':'hepta.hia.current-consumer-new-remote-controls.v1','host':'ai395','head':subprocess.check_output(['/usr/bin/git','-C',str(source),'rev-parse','HEAD'],text=True).strip(),'new_observation_after_executor_disconnect':True,'reconstruction_of_old_logs':False,'source_before':before,'source_after':pins(),'sources_identical':before==pins(),'argv':command,'returncode':result.returncode,'elapsed_ns':time.monotonic_ns()-started,'streams':streams,'qualified_parent':False,'model_calls':0,'private_audit_executed':False,'study_qualified':False}
(evidence/'RESULT.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'returncode':result.returncode,'mode_preparations':len(changed),'sources_identical':report['sources_identical'],'streams':streams}))
raise SystemExit(result.returncode)