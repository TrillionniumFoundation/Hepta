import hashlib,json,subprocess,sys
from pathlib import Path
BASE=Path('/home/qian-qi/HeptaRuntimeTasks/hia-f22-core-package-a0c846c577cc-v1'); ROOT=BASE/'frozen-source'; OUT=BASE/'nominal-rejection-repro-v1'; TEMP=BASE/'original-five-steps-v1/runtime'
sys.path.insert(0,str(ROOT))
pins={'tests/test_hia_nominal_constructor_runtime.py':'d67c72e54b71ee17e4bf945ec868e6f485eaed03a8e2814bf2052f419c369811','tests/test_hia_program_composite.py':'9f4d9597d614192b181216e647b1a426bac699cc4c9e85c8013a4054afaf0c76'}
for path,sha in pins.items(): assert hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==sha
from tests.test_hia_program_composite import enum_owner_program
program=enum_owner_program();program['functions'][0]['effects']=['trap']
raw=json.dumps(program,separators=(',',':')).encode(); source=OUT/'rejected.hepta';source.write_bytes(raw)
installed=TEMP/'agent-store-package/reinstalled/c5db702a1e240ec9891842d3d436f0a28e9c25ad43d059f42786fdb9b3ae2ffd'
exe=installed/'hia'; before=exe.read_bytes();assert hashlib.sha256(before).hexdigest()=='3a53e92205cf1cf15b6e213b9f698816883d3a0338f7ba387c1d4fdb8f9759d4'
destination=OUT/'not-created/normalized.hepta'
command=[str(exe),'normalize',str(source),'-o',str(destination)]
result=subprocess.run(command,env={'PATH':''},capture_output=True,timeout=20,check=False)
for suffix,value in [('stdout',result.stdout),('stderr',result.stderr)]: (OUT/('actual.'+suffix)).write_bytes(value)
report={'schema':'hepta.hia.f22-original-nominal-rejection-reproduction.v1','source_head':'11e847f5c7038b6c62ba50dba5f6ad87d6fd09c9','command':command,'environment':{'PATH':''},'original_timeout_seconds':20,'input_bytes':len(raw),'input_sha256':hashlib.sha256(raw).hexdigest(),'source_pins':pins,'executable_sha256':hashlib.sha256(before).hexdigest(),'actual_returncode':result.returncode,'stdout_bytes':len(result.stdout),'stdout_sha256':hashlib.sha256(result.stdout).hexdigest(),'stderr_bytes':len(result.stderr),'stderr_sha256':hashlib.sha256(result.stderr).hexdigest(),'destination_exists':destination.exists(),'parent_exists':destination.parent.exists(),'expected_returncode':2,'expected_stdout_bytes':0,'expected_stderr_bytes':0,'original_tuple_matches':(result.returncode,result.stdout,result.stderr)==(2,b'',b''),'executable_unchanged':exe.read_bytes()==before,'original_test_source_unchanged':all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==v for p,v in pins.items()),'whole_original_package_qualified':False}
(OUT/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
print(json.dumps(report,sort_keys=True),flush=True)
