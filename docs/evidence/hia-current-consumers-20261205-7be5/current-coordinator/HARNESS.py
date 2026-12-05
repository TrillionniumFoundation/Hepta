import hashlib,json,os,pathlib,subprocess,sys,time
root=pathlib.Path('/home/qq/hia-p1-current-consumers-7be5b2c0120d-20261205')
repo=root/'source'; evidence=root/'current-coordinator-controls-v1'
evidence.mkdir(mode=0o700,exist_ok=False)
payload=json.load(sys.stdin)
for name,text in payload['files'].items():
 path=repo/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_text(text);path.chmod(0o644)
(evidence/'HARNESS.py').write_text(payload['harness'])
actual=evidence/'actual-originals';actual.mkdir(mode=0o700)
names=list(payload['files'])
def pins():return {name:{'bytes':len((repo/name).read_bytes()),'sha256':hashlib.sha256((repo/name).read_bytes()).hexdigest()} for name in names}
before=pins()
command=[sys.executable,'-B','-m','unittest','-v','tests.test_hia_maintenance_current_submissions','tests.test_hia_maintenance_current_consumers','tests.test_hia_maintenance_current_audit_chain','tests.test_hia_maintenance_current_coordinator']
start=time.monotonic_ns()
result=subprocess.run(command,cwd=repo,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=45,
 env={**os.environ,'HIA_CURRENT_CONTROL_EVIDENCE':str(actual),'PYTHONDONTWRITEBYTECODE':'1'})
(evidence/'stdout.log').write_bytes(result.stdout);(evidence/'stderr.log').write_bytes(result.stderr)
record={'schema':'hepta.hia.development-control-observation.v1','host':'ai395','base_source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=repo,text=True).strip(),'modified_source_pins':before,'source_after':pins(),'control_kind':'synthetic schedule/provider/parent records; actual complete Git-tracked DRAFT freeze refusal by original 180+3 audit owner; actual original refusal/pipe/guard controls; no model, admitted coordinator, qualified parent or study','command':command,'started_ns':start,'ended_ns':time.monotonic_ns(),'returncode':result.returncode,'stdout':{'bytes':len(result.stdout),'sha256':hashlib.sha256(result.stdout).hexdigest()},'stderr':{'bytes':len(result.stderr),'sha256':hashlib.sha256(result.stderr).hexdigest()},'retained_actual_originals':str(actual)}
(evidence/'RESULT.json').write_text(json.dumps(record,sort_keys=True,indent=2)+'\n')
print(json.dumps(record));print(result.stderr.decode())
raise SystemExit(result.returncode)
