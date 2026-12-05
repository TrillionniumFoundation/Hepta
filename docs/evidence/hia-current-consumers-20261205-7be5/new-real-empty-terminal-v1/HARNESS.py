import hashlib,json,pathlib,sys,time
root=pathlib.Path('/home/qq/hia-p1-current-consumers-7be5b2c0120d-20261205')
source=root/'source'; out=root/'new-real-empty-terminal-v1';out.mkdir(mode=0o700,exist_ok=False)
sys.path.insert(0,str(source))
from tools import hia_maintenance_current_caller_costs as costs
from tools import hia_maintenance_current_submissions as submissions
from tools import hia_maintenance_current_runner as runner
boundary=costs.boundary
plan=out/'neutral.json';plan.write_bytes(boundary.encoded({'purpose':'neutral empty-file compatibility control','is_study_plan':False}));plan.chmod(0o400)
caller_source=out/'neutral.py';caller_source.write_bytes(b'raise SystemExit(7)\n');caller_source.chmod(0o400)
caller=boundary.start_original_caller(namespace=out,episode_id='only-original',argv=[str(pathlib.Path(sys.executable).resolve(strict=True)),'-I','-S','-B',str(caller_source)],cwd=out,env={'PATH':'/usr/bin:/bin','LC_ALL':'C'},plan_reference=boundary.reference(plan),source_references=[boundary.reference(caller_source)])
cap=boundary.observe_original_caller(caller,expected_request_sha256=caller.request_sha256,wait_ns=2_000_000_000)
assert type(cap) is boundary.TerminalCallerMeasurement,caller.snapshot
document=cap.document;assert document['waitpid']['returncode']==7
started=time.monotonic_ns()
interval={'origin_ns':started,'deadline_ns':started+30_000_000_000,'boot_id':runner.boot_id()}
read=costs._Read(interval);streams={}
for name,ref in document['raw_streams'].items():
 assert ref['bytes']==0
 try:costs.shared.reference(ref)
 except ValueError:old_rejected=True
 else:raise AssertionError('original empty-file failure was not reproduced')
 assert read.raw(cap,ref)==b''
 streams[name]={'reference':ref,'historical_nonempty_validator_refused':old_rejected,'current_exact_original_read_succeeded':True}
broken=object.__new__(submissions.ClosedSubmissionSet);broken._broken=True;broken._binding={'audit_deadline_ns':interval['deadline_ns']}
try:costs.read_caller_cost(cap,broken,expected_request_sha256=caller.request_sha256,arm='ordinary',observer_interval=interval)
except submissions.UnsettledSubmissions:parent_gate_refused=True
else:raise AssertionError('actual caller admitted an unqualified current parent')
cap.check_files()
result={'schema':'hepta.hia.current-empty-terminal-neutral-control.v1','host':'ai395','actual_direct_child_wait_completed':True,'waited_returncode':7,'elapsed_ns':document['interval']['observed_wall_ns'],'streams':streams,'actual_terminal_capability_type':type(cap).__name__,'unqualified_current_parent_refused':parent_gate_refused,'qualified_parent':False,'model_calls':0,'study_qualified':False,'original_terminal_document':document}
(out/'RESULT.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({key:value for key,value in result.items() if key!='original_terminal_document'},sort_keys=True))