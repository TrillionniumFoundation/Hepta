"""Installed supplied-object proof qualification; zero ARM target executions."""
import argparse,hashlib,importlib.util,json,os,shutil,subprocess,sys,tarfile,time,zipfile
from pathlib import Path
parser=argparse.ArgumentParser()
parser.add_argument('--source',type=Path,required=True)
parser.add_argument('--head',required=True)
parser.add_argument('--output',type=Path,required=True)
args=parser.parse_args(); source=args.source.resolve(); out=args.output.resolve()
def git(*a):return subprocess.check_output(['git',*a],cwd=source).decode().strip()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
if git('rev-parse','HEAD')!=args.head or git('status','--porcelain','--untracked-files=all'):raise RuntimeError('exact clean source required')
out.mkdir(exist_ok=False)
def save(n,v):(out/n).write_text(json.dumps(v,sort_keys=True,indent=2)+'\n')
files=git('ls-files').splitlines()
def snapshot():return {p:sha(source/p) for p in files}
before=snapshot();save('source-before.json',before)
report={'schema':'hia.audit.installed-arm64-object.v1','head':args.head,'tree':git('rev-parse','HEAD^{tree}'),'tracked_files':len(files),'status':'running','steps':[],'ARM_target_executions':0,'current_cold_qualified':False}
def run(n,cmd,cwd,stdin=None):
 start=time.monotonic_ns()
 with (out/(n+'.stdout.log')).open('wb') as stdout,(out/(n+'.stderr.log')).open('wb') as stderr:
  p=subprocess.run(cmd,cwd=cwd,input=stdin,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'},stdout=stdout,stderr=stderr,timeout=90)
 report['steps'].append({'name':n,'returncode':p.returncode,'wall_ns':time.monotonic_ns()-start,'stdout_sha256':sha(out/(n+'.stdout.log')),'stderr_sha256':sha(out/(n+'.stderr.log'))})
 save('RESULT.json',report)
 if p.returncode:raise RuntimeError('original package step failed: '+n)
 return (out/(n+'.stdout.log')).read_bytes()
child_source=r'''
import importlib.abc,json,sys
from hashlib import sha256
from pathlib import Path
r=json.loads(sys.stdin.buffer.read()); installed=Path(r['installed']); subjects=Path(r['subjects'])
sys.path[:0]=[str(installed),r['dependencies']]
class NoProducer(importlib.abc.MetaPathFinder):
 def find_spec(self,fullname,path=None,target=None):
  if fullname in ('tools','tests','hepta.hia_arm64_scalar','hepta.hia_android_arm64_scalar','hepta.hia_program_native') or fullname.startswith(('tools.','tests.','hepta.hia_machine')):
   raise AssertionError('producer/checkout imported: '+fullname)
sys.meta_path.insert(0,NoProducer())
from hepta.hia_arm64_object_validation import validate_arm64_scalar_object
import subprocess
def absent(*a,**k):raise AssertionError('validator started a subprocess')
subprocess.Popen=absent
core=(subjects/'core.json').read_bytes(); observations=[]
for name,target in [('canonical-macho','arm64-apple-macos13'),('noncanonical-elf','aarch64-linux-android')]:
 obj=(subjects/(name+'.o')).read_bytes(); q=subjects/(name+'-queries')
 v=validate_arm64_scalar_object(core,obj,target=target,query_directory=q)
 f=subjects/(name+'.proof.json');f.write_text(json.dumps(v,sort_keys=True,indent=2)+'\n')
 assert v['ok'] and v['status']=='smt_validated_not_executed',v.get('error')
 assert [x['result'] for x in v['obligations']]==['sat']+['unsat']*4
 assert v['checker_before']==v['checker_after'] and v['solver_before']==v['solver_after']
 assert v['object_sha256']==sha256(obj).hexdigest()
 assert not any(v['scope'][x] for x in ('native_execution_observed','final_image_checked','loaded_image_checked','mcp_arm_proof_enabled','re_emission_used'))
 for x in v['obligations']:assert sha256((q/x['query_file']).read_bytes()).hexdigest()==x['smt2_sha256']
 observations.append({'name':name,'target':target,'object_sha256':sha256(obj).hexdigest(),'proof_sha256':sha256(f.read_bytes()).hexdigest(),'queries':[{'name':x['name'],'result':x['result'],'sha256':x['smt2_sha256']} for x in v['obligations']],'checker_sha256':v['checker_before']['sha256'],'solver_version':v['solver_before']['version'],'instructions':v['machine']['instructions_executed']})
for name,module in tuple(sys.modules.items()):
 if name=='hepta' or name.startswith('hepta.'):assert installed in Path(module.__file__).resolve().parents
assert not any(n in ('tools','tests') or n.startswith(('tools.','tests.','hepta.hia_machine')) for n in sys.modules)
print(json.dumps({'status':'PASS','ARM_target_executions':0,'producer_or_checkout_imports':False,'subprocesses_started':False,'cases':observations},sort_keys=True))
'''
save('RESULT.json',report)
try:
 build=out/'source-copy';build.mkdir()
 for n in files:
  p=build/n;p.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source/n,p)
 sdist=out/'sdist';sdist.mkdir();wheels=out/'wheels';wheels.mkdir();installed=out/'installed'
 run('sdist',[sys.executable,'-B','setup.py','sdist','--dist-dir',str(sdist)],build)
 archive,=sdist.glob('*.tar.gz');guide='docs/HIA_ARM64_SUPPLIED_OBJECT_VALIDATION.md'
 with tarfile.open(archive) as t:
  prefix=t.getnames()[0].split('/')[0]+'/'
  assert t.extractfile(prefix+guide).read()==(source/guide).read_bytes()
 run('wheel',[sys.executable,'-B','-m','pip','wheel','--no-deps','--no-build-isolation','--no-index','--wheel-dir',str(wheels),str(archive)],out)
 wheel,=wheels.glob('*.whl')
 run('install',[sys.executable,'-B','-m','pip','install','--no-deps','--no-index','--no-compile','--target',str(installed),str(wheel)],out)
 with zipfile.ZipFile(wheel) as z:
  for n in ('hia_arm64_object_format.py','hia_arm64_object_machine.py','hia_arm64_object_validation.py'):
   assert z.read('hepta/'+n)==(source/'hepta'/n).read_bytes()==(installed/'hepta'/n).read_bytes()
  assert guide not in z.namelist() and 'hepta/_data/'+guide not in z.namelist()
 dep=out/'dependencies';dep.mkdir()
 shutil.copytree(Path(importlib.util.find_spec('z3').origin).parent,dep/'z3',ignore=shutil.ignore_patterns('__pycache__'))
 sys.path.insert(0,str(source))
 from tests.test_hia_arm64_object_validation import identity_core,raw_object,ENTRY,EXIT,TARGETS
 from hepta.hia_arm64_scalar import emit_macos_arm64_scalar_object
 from hepta.hia_program import verify_program
 core=json.dumps(identity_core(),sort_keys=True,separators=(',',':')).encode()
 subjects=out/'subjects';subjects.mkdir();(subjects/'core.json').write_bytes(core)
 (subjects/'canonical-macho.o').write_bytes(emit_macos_arm64_scalar_object(verify_program(core)).object_bytes)
 (subjects/'noncanonical-elf.o').write_bytes(raw_object(ENTRY+EXIT,TARGETS[1]))
 child=out/'installed-consumer.py';child.write_text(child_source)
 request=json.dumps({'installed':str(installed),'subjects':str(subjects),'dependencies':str(dep)}).encode()
 consumer=json.loads(run('installed-consumer',[sys.executable,'-I','-S','-B',str(child)],out,request))
 assert consumer['status']=='PASS' and len(consumer['cases'])==2 and consumer['ARM_target_executions']==0
 report.update(status='PASS',consumer=consumer,source_guide_exact_in_sdist=True,source_guide_not_promoted_to_Agent_resource=True,packages={n:{'filename':p.name,'sha256':sha(p),'bytes':p.stat().st_size} for n,p in [('sdist',archive),('wheel',wheel)]})
except Exception as e:
 report.update(status='FAIL',error={'type':type(e).__name__,'message':str(e)})
finally:
 after=snapshot();save('source-after.json',after)
 report.update(source_before_after_equal=before==after,head_unchanged=git('rev-parse','HEAD')==args.head,git_clean=not git('status','--porcelain','--untracked-files=all'))
 if not all(report[x] for x in ('source_before_after_equal','head_unchanged','git_clean')):report['status']='FAIL'
 save('RESULT.json',report);print(json.dumps(report,sort_keys=True))
if report['status']!='PASS':raise SystemExit(1)
