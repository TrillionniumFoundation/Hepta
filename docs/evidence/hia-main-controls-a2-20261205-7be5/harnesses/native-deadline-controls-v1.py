import json,pathlib,subprocess,sys,time
root=pathlib.Path('/home/qq/hia-main-controls-7be5-20261205/source');output=root.parent/'execution-v1';output.mkdir(mode=0o700,exist_ok=False)
command=[sys.executable,'-B','-m','unittest','-v',*json.load(sys.stdin)['tests']]
(output/'command.json').write_text(json.dumps(command,indent=2)+'\n')
start=time.monotonic_ns()
with (output/'stdout.log').open('xb') as out,(output/'stderr.log').open('xb') as err:
 result=subprocess.run(command,cwd=root,stdout=out,stderr=err,timeout=600)
report={'schema':'hepta.hia.main-control-integration-development.v1','command':command,'returncode':result.returncode,'started_ns':start,'ended_ns':time.monotonic_ns(),'retained_test_budgets':True,'same_source_A2_product':True,'new_fixture_only':True,'whole_release_qualified':False}
(output/'RESULT.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
print(json.dumps(report,sort_keys=True))
raise SystemExit(result.returncode)
