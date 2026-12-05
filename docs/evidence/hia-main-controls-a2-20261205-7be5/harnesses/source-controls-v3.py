import json,pathlib,subprocess,sys,time
root=pathlib.Path('/home/qq/hia-main-controls-7be5-20261205/source');output=root.parent/'source-controls-v3';output.mkdir(mode=0o700,exist_ok=False)
modules=['tests.test_hia_service_bootstrap_current_callers','tests.test_hia_service_bootstrap_historical_matrix','tests.test_hia_retained_solver_contract_data','tests.test_hia_additive_caller_source_admission','tests.test_hia_retained_caller_source_fixture','tests.test_hia_retained_additive_gate_data']
command=[sys.executable,'-B','-m','unittest','-v',*modules];start=time.monotonic_ns()
with (output/'stdout.log').open('xb') as out,(output/'stderr.log').open('xb') as err:
 child=subprocess.run(command,cwd=root,stdout=out,stderr=err,timeout=180)
report={'schema':'hepta.hia.main-control-source-readers-development.v1','command':command,'returncode':child.returncode,'started_ns':start,'ended_ns':time.monotonic_ns(),'whole_release_qualified':False}
(output/'RESULT.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(json.dumps(report,sort_keys=True));raise SystemExit(child.returncode)
