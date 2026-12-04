import hashlib,json,subprocess,sys
from contextlib import redirect_stdout,redirect_stderr
from io import StringIO
from pathlib import Path
BASE=Path('/home/qian-qi/HeptaRuntimeTasks/hia-f22-core-package-a0c846c577cc-v1');ROOT=BASE/'frozen-source';OUT=BASE/'nominal-publication-repro-v1';TEMP=BASE/'original-five-steps-v1/runtime'
sys.path.insert(0,str(ROOT))
from tests.test_hia_program_composite import enum_owner_program
from hepta.cli import _reference_hia_main
source=OUT/'valid.hepta';source.write_bytes(json.dumps(enum_owner_program(),separators=(',',':')).encode())
installed=TEMP/'agent-store-package/reinstalled/c5db702a1e240ec9891842d3d436f0a28e9c25ad43d059f42786fdb9b3ae2ffd';exe=installed/'hia';before=exe.read_bytes()
assert hashlib.sha256(before).hexdigest()=='3a53e92205cf1cf15b6e213b9f698816883d3a0338f7ba387c1d4fdb8f9759d4'
protected=OUT/'protected';protected.mkdir();alias=OUT/'alias';alias.symlink_to(protected,target_is_directory=True)
def reference(target):
 stdout,stderr=StringIO(),StringIO()
 with redirect_stdout(stdout),redirect_stderr(stderr):
  code=_reference_hia_main(['normalize',str(source),'-o',str(target)])
 return code,stdout.getvalue().encode(),stderr.getvalue().encode()
def actual(target): return subprocess.run([str(exe),'normalize',str(source),'-o',str(target)],env={'PATH':''},capture_output=True,timeout=20,check=False)
report={'schema':'hepta.hia.f22-nominal-publication-reference-repro.v1','source_head':'11e847f5c7038b6c62ba50dba5f6ad87d6fd09c9','executable_sha256':hashlib.sha256(before).hexdigest(),'cases':{},'original_timeout_seconds':20,'whole_gate_qualified':False}
for name,target in [('symlink-parent',alias/'normalized.hepta'),('existing-file',OUT/'existing.hepta')]:
 if name=='existing-file':target.write_bytes(b'protected original')
 expected=reference(target);result=actual(target)
 for tag,value in [('expected.stdout',expected[1]),('expected.stderr',expected[2]),('actual.stdout',result.stdout),('actual.stderr',result.stderr)]:(OUT/(name+'.'+tag)).write_bytes(value)
 report['cases'][name]={'expected_rc':expected[0],'actual_rc':result.returncode,'whole_tuple_equal':(result.returncode,result.stdout,result.stderr)==expected,'expected_stdout':expected[1].decode(),'actual_stdout':result.stdout.decode(),'expected_stderr':expected[2].decode(),'actual_stderr':result.stderr.decode(),'protected_entries':[p.name for p in protected.iterdir()],'existing_file_unchanged':name!='existing-file' or target.read_bytes()==b'protected original'}
report['executable_unchanged']=exe.read_bytes()==before
(OUT/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
print(json.dumps(report,sort_keys=True),flush=True)
