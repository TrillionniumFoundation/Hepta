import hashlib,json,sys,subprocess
from pathlib import Path
BASE=Path('/home/qian-qi/HeptaRuntimeTasks/hia-f22-core-package-a0c846c577cc-v1');ROOT=BASE/'frozen-source';TEMP=BASE/'original-five-steps-v1/runtime';OUT=BASE/'nominal-oracle-original-v1';ORACLE=OUT/'oracle'
sys.path.insert(0,str(ROOT))
from tools.build_hia_nominal_constructor import COMPONENTS
from tools.build_hia_json_preflight import admit_cold_build
from tools.build_hia_nominal_json import admit_compile_receipt
from tools.qualify_hia_selfhost import compile_stage
cold=TEMP/'hia-cold.json';compiler=Path(subprocess.check_output(['/usr/bin/python3','-B','-m','tools.hia_cold_compiler','--cold-report',str(cold)],cwd=ROOT,timeout=30).decode().strip())
compiler_raw=compiler.read_bytes();cold_raw=cold.read_bytes();admitted=admit_cold_build(compiler_raw,cold_raw)
receipts=json.loads((TEMP/'core-edit/build.json').read_bytes())['compile_receipts']
report={'schema':'hepta.hia.f22-original-constructor-oracle.v1','source_head':'11e847f5c7038b6c62ba50dba5f6ad87d6fd09c9','native_compiler_sha256':hashlib.sha256(compiler_raw).hexdigest(),'cold_sha256':hashlib.sha256(cold_raw).hexdigest(),'original_compilation_api':'tools.qualify_hia_selfhost.compile_stage default profile','roles':{},'original_test_unchanged':True,'whole_original_package_qualified':False}
ORACLE.mkdir(mode=0o700)
for role in ('owner','render','types'):
 source=COMPONENTS[role];body=(ROOT/source).read_bytes();assert admitted[source]==hashlib.sha256(body).hexdigest()
 image,receipt=compile_stage(ORACLE,role,compiler,body);raw=image.read_bytes();admit_compile_receipt(receipt,compiler_bytes=compiler_raw,source_bytes=body,image_bytes=raw)
 expected=receipts[source];assert expected['source_sha256']==hashlib.sha256(body).hexdigest() and expected['compiler_sha256']==hashlib.sha256(compiler_raw).hexdigest()
 assert expected['produced_sha256']==hashlib.sha256(raw).hexdigest() and expected['produced_bytes']==len(raw),(role,expected,len(raw),hashlib.sha256(raw).hexdigest())
 destination=ORACLE/(role+'.image.bin')
 if image!=destination:
  with destination.open('xb') as stream:stream.write(raw)
 assert destination.read_bytes()==raw
 report['roles'][role]={'source':source,'source_sha256':hashlib.sha256(body).hexdigest(),'image_bytes':len(raw),'image_sha256':hashlib.sha256(raw).hexdigest(),'original_product_compile_receipt':expected,'independent_compile_receipt':receipt,'exact_original_product_image_match':True}
 (OUT/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
 print(json.dumps({'stage':'original_oracle_compiled','role':role,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()},sort_keys=True),flush=True)
installed=TEMP/'agent-store-package/reinstalled/c5db702a1e240ec9891842d3d436f0a28e9c25ad43d059f42786fdb9b3ae2ffd'
command=['/usr/bin/python3','-B','-m','tests.test_hia_nominal_constructor_runtime',str(installed/'hia-nominal-constructor'),'--oracle-images',str(ORACLE),'--ordinary',str(installed/'hia')]
report['original_test_command']=command
with (OUT/'test.stdout').open('xb') as stdout,(OUT/'test.stderr').open('xb') as stderr:
 result=subprocess.run(command,cwd=ROOT,stdout=stdout,stderr=stderr,check=False)
report['returncode']=result.returncode;report['passed']=result.returncode==0
for suffix in ('stdout','stderr'):
 raw=(OUT/('test.'+suffix)).read_bytes();report['test_'+suffix]={'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
assert compiler.read_bytes()==compiler_raw and cold.read_bytes()==cold_raw
report['compiler_and_cold_unchanged']=True
(OUT/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
print(json.dumps({'stage':'original_constructor_test_complete','passed':report['passed'],'returncode':result.returncode},sort_keys=True),flush=True)
raise SystemExit(result.returncode)
