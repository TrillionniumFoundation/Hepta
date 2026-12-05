import hashlib,json,os,pathlib,subprocess,time
root=pathlib.Path('/home/qq/hia-p1-current-consumers-7be5b2c0120d-20261205')
source=root/'source'; evidence=root/'new-remote-controls-v1'
evidence.mkdir(mode=0o700,exist_ok=False)
files=['tools/hia_maintenance_current_submissions.py','tools/hia_maintenance_current_audit.py','tools/hia_maintenance_current_caller_costs.py','tests/test_hia_maintenance_current_submissions.py','tests/test_hia_maintenance_current_consumers.py']
def pins():
 return {name:{'bytes':len((source/name).read_bytes()),'sha256':hashlib.sha256((source/name).read_bytes()).hexdigest()} for name in files}
before=pins()
names=['test_complete_40_schema_rows_preserve_two_plus_eight_and_four_arms','test_original_budgets_and_every_complete_cell_are_mandatory','test_same_arm_original_calibrations_are_required_without_future_hashes','test_current_parent_closed_shape_requires_frontend_selection_and_archive','test_profile_must_name_exact_tracked_study_path_and_mode','test_published_draft_profile_prevents_execution','test_neutral_frozen_shape_retains_original_protocol_without_minting_parent','test_profile_boolean_usage_and_source_commitment_cannot_be_relabelled']
commands=[
 ['/usr/bin/python3','-B','-m','unittest','tests.test_hia_maintenance_current_submissions','tests.test_hia_maintenance_current_consumers','-v'],
 ['/usr/bin/python3','-B','tests/test_hia_maintenance_current_runner.py','--source-root',str(source),'--legacy-runner',str(source/'tools/hia_maintenance_runner.py'),*[ 'CurrentRunnerControls.'+name for name in names],'-v']]
rows=[]
for number,command in enumerate(commands,1):
 start=time.monotonic_ns()
 result=subprocess.run(command,cwd=source,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=45,check=False,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
 streams={}
 for stream,raw in (('stdout',result.stdout),('stderr',result.stderr)):
  name=str(number)+'.'+stream;(evidence/name).write_bytes(raw)
  streams[stream]={'path':name,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
 rows.append({'argv':command,'returncode':result.returncode,'elapsed_ns':time.monotonic_ns()-start,'streams':streams})
after=pins()
report={'schema':'hepta.hia.current-consumer-new-remote-controls.v1','host':'ai395','head':subprocess.check_output(['/usr/bin/git','-C',str(source),'rev-parse','HEAD'],text=True).strip(),'new_observation_after_executor_disconnect':True,'reconstruction_of_old_logs':False,'source_before':before,'source_after':after,'sources_identical':before==after,'episodes':rows,'qualified_parent':False,'model_calls':0,'private_audit_executed':False,'study_qualified':False}
(evidence/'RESULT.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,sort_keys=True))
raise SystemExit(0 if before==after and all(r['returncode']==0 for r in rows) else 1)