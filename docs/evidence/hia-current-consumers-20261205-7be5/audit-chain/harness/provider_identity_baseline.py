
import hashlib,json,pathlib,subprocess,sys,time
root=pathlib.Path('/home/qq/hia-p1-current-consumers-7be5b2c0120d-20261205')
repo=root/'source'; evidence=root/'audit-chain-provider-identity-baseline-v1'
evidence.mkdir(mode=0o700,exist_ok=False)
payload=json.load(sys.stdin)
for name,text in payload.items():
 path=repo/name; assert not path.exists(),name
 path.write_text(text);path.chmod(0o644)
(evidence/'HARNESS.py').write_text(sys.argv[1] if False else "")
command=[sys.executable,'-B','-m','unittest','-v','tests.test_hia_maintenance_current_audit_chain.ProviderObservationIdentityControls.test_two_actual_file_reads_have_same_original_identity']
started=time.monotonic_ns()
completed=subprocess.run(command,cwd=repo,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30)
(evidence/'stdout.log').write_bytes(completed.stdout);(evidence/'stderr.log').write_bytes(completed.stderr)
record={'schema':'hepta.hia.development-control-observation.v1','host':'ai395','source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=repo,text=True).strip(),'source_dirty_production':False,'control_kind':'synthetic provider protocol and owners on real immutable files; no native/model/parent qualification','command':command,'started_ns':started,'ended_ns':time.monotonic_ns(),'returncode':completed.returncode,'stdout':{'bytes':len(completed.stdout),'sha256':hashlib.sha256(completed.stdout).hexdigest()},'stderr':{'bytes':len(completed.stderr),'sha256':hashlib.sha256(completed.stderr).hexdigest()},'new_test_sha256':hashlib.sha256(next(iter(payload.values())).encode()).hexdigest()}
(evidence/'RESULT.json').write_text(json.dumps(record,sort_keys=True,indent=2)+'\n')
print(json.dumps(record));print(completed.stderr.decode())
