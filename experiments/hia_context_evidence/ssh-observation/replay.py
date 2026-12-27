"""Run a new explicitly selected cohort on a prepared Linux development installation."""
import argparse, os, sys, subprocess, json, time, hashlib, shutil
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

if not (sys.flags.isolated and sys.dont_write_bytecode and __debug__):
    raise SystemExit('use python3 -I -B')
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('root',type=Path)
parser.add_argument('--runtime-root',required=True,type=Path)
parser.add_argument('--width',type=int,required=True,choices=(1,2,3))
args=parser.parse_args()
r=args.root.resolve(strict=True)
h=r/'Hepta'
os.chdir(h)
os.umask(0o077)
def git(root,*args):
 return subprocess.check_output(['git','--no-replace-objects','-C',str(root),*args],text=True).strip()
head='0ef53ce37e3faf910b85c13d7d74c731cc16f481'
assert git(h,'rev-parse','HEAD')==head and not git(h,'status','--porcelain')
def read(p):return json.loads(p.read_bytes())
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
env=dict(HOME=str(Path.home()),LANG='C.UTF-8',LC_ALL='C.UTF-8',PATH='/usr/bin:/bin',TZ='UTC',TMPDIR=str(r))
runtime='6a03cb4030f40aad6bacecc6c8a67f4a0cc66356'
qroot=args.runtime_root.resolve(strict=True)
t=qroot/'hepta-runtime';app=qroot/'target-release/release/hepta-runtime'
assert git(t,'rev-parse','HEAD')==runtime and not git(t,'status','--porcelain')
assert read(t/'config/hia-capacity-v97-m3-source-pair.json')['hepta_source_sha']==head
assert read(r/'cold.json')['status']=='COLD_SELFHOST_REPLAY_PASS'
assert read(r/'cap0/installation-result.json')['native_calls']==38
assert read(r/'generations/report.json')['completed_native_calls']==175
for sub in ('','-core','-json'):
 a=read(r/('M3'+sub)/'installation-result.json')
 z=read(r/('M3'+sub+'-hold')/'installation-result.json')
 assert a['manifest_published'] and not z['manifest_published'] and z['original_guarded_storage_reconciled_after_ECHILD']
 if sub:
  control=read(r/('m3-controls'+sub)/'report.json')
  assert control['status'].endswith('_CONTROLS_PASS') and control['source_unchanged'] and len(control['native_cases'])==(3 if sub=='-core' else 5)
expected_runtime='adcf1bd1d8adb58ef614fbdc943c7a0342a7dd01836a29af979c71fa4c3a74c9'
assert digest(app)==expected_runtime
def run(idx,attempt):
 suff,filename,profilepart,field=[('','module-generation-manifest.json','','module_installation'),('-core','module-generation-core-manifest.json','-native-core','native_core_installation'),('-json','module-generation-json-core-manifest.json','-native-json-core','native_json_installation')][idx]
 prof='module-built-classic-v9-capacity-v97-generational'+profilepart+'-object-development-v1'
 manifest=r/('M3'+suff)/'installation-files'/filename
 w=r/('m3-worker'+suff)
 wk=read(w/'report.json')
 goal='ACTUAL_INSTALLED_CURRENT_V9_CAPACITY_V97_GENERATION'+profilepart.replace('-','_').upper()+'_WORKER_TOOL_PATH_PASS'
 assert wk['status']==goal and len(wk['checks'])>=16 and all(v is True for v in wk['checks'].values())
 assert wk['manifest_sha256']==digest(manifest) and len(wk['execution_refusals'])==4
 print('preflight',idx,digest(w/'report.json'),len(wk['checks']),len(wk['tool_calls']),len(wk['worker_calls']),flush=True)
 out=r/('candidate-mt'+str(idx)+'-'+str(attempt))
 args=['/usr/bin/python3.14','-I','-B','experiments/hia_compiler_modules_v9_worker/run_mcp_qualification.py','--worker-profile',prof,
 '--runtime',str(app),'--runtime-source',str(t),'--expected-runtime-source',runtime,
 '--hepta',str(h),'--expected-hepta-source',head,'--manifest',str(manifest),'--expected-manifest-sha256',digest(manifest),
 '--environment-profile','private-local-ssh-v1','--allow-private-local-sshd','--private-local-root',str(r),'--output',str(out)]
 for tag,name,receipt in [('word','candidate.o','build-receipt.json'),('complete','complete-compiler.o','complete-compiler-build.json')]:
  obj=w/name;b=read(w/receipt);p=b['native_build']['producer_receipt']
  assert b['native_artifact']['sha256']==digest(obj)==p['artifact_sha256'] and p['artifact_bytes']==obj.stat().st_size
  assert p[field]['manifest_sha256']==wk['manifest_sha256']
  args.extend(['--expected-'+tag+'-object-sha256',digest(obj),'--expected-'+tag+'-object-bytes',str(obj.stat().st_size)])
  print(tag,digest(obj),obj.stat().st_size,flush=True)
 log=out.with_suffix('.log')
 before=time.monotonic()
 with log.open('xb') as stream:
  q=subprocess.run(args,stdout=stream,stderr=subprocess.STDOUT,env=env)
 print('mcp-exit',idx,q.returncode,round(time.monotonic()-before,3),flush=True)
 if (out/'report.json').is_file():
  a=read(out/'report.json');print(a.get('status'),len(a.get('checks',{})),sum(v is True for v in a.get('checks',{}).values()),len(a.get('calls',[])),len(a.get('generation_selection_refusals',{})),digest(out/'report.json'),flush=True)
  if q.returncode:print('error',str(a.get('error',''))[-290:].replace(str(r),'ROOT'),flush=True)
  else: assert a['status']=='PASS' and all(v is True for v in a['checks'].values()) and not a.get('cleanup_errors') and a['scope']['selected_profile']==prof and len(a['generation_selection_refusals'])==9+idx*2
 assert not git(h,'status','--porcelain') and not git(t,'status','--porcelain')
 if q.returncode:print(log.read_text(errors='replace')[-480:].replace(str(r),'ROOT'),flush=True)
 return q.returncode

for idx in range(args.width):
 path=r/('candidate-mt'+str(idx)+'-'+str(args.width))
 if path.exists() or path.with_suffix('.log').exists():
  raise SystemExit('output already exists')
with ThreadPoolExecutor(max_workers=args.width) as pool:
 results=list(pool.map(lambda i:run(i,args.width),range(args.width)))
print('results',results,flush=True)
sys.exit(int(any(results)))
