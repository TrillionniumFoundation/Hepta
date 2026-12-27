"""Exercise two M0, three M3, or all five transport profiles in parallel on the same prepared host."""
from pathlib import Path
import argparse, hashlib, json, os, shutil, subprocess, sys, time
if not (sys.flags.isolated and sys.dont_write_bytecode and __debug__):
    raise SystemExit("use python3 -I -B")
parser=argparse.ArgumentParser()
parser.add_argument("--private-local-root",required=True,type=Path)
parser.add_argument("--build",choices=("dev","release"),required=True)
parser.add_argument("--cohort",choices=("m0","m3","all"),required=True)
parser.add_argument("--binary-sha256",required=True)
parser.add_argument("--allow-private-local-sshd",action="store_true",required=True)
args=parser.parse_args()
r=args.private_local_root.resolve(strict=True)
h=r/"Hepta"
os.chdir(h)
os.umask(0o077)
def git(root,*args):return subprocess.check_output(["git","--no-replace-objects","-C",root,*args],text=True).strip()
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
head="0785eef9cebb818efdf88cfb31617acaeb839466"
assert git(h,"rev-parse","HEAD")==head and not git(h,"status","--porcelain")
build="target-release/release/hepta-runtime" if args.build=="release" else "target/debug/hepta-runtime"
expected_runtime=args.binary_sha256
env=dict(HOME=str(Path.home()),LANG='C.UTF-8',LC_ALL='C.UTF-8',PATH='/usr/bin:/bin',TZ='UTC',TMPDIR=str(r))
items=[(key,i) for key,count in (("m0",2),("m3",3)) if args.cohort in ("all",key) for i in range(count)]
runtime='db1cf3d4cb3275e2e717a84744e1317fec32dfd9'
qroot=r
t=qroot/'hepta-runtime';app=qroot/build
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
assert read(r/'source-pair.log')['default_worker_observed'] and read(r/'source-pair.log')['hepta_source_sha']==head
assert digest(app)==expected_runtime

def run(item):
 generation,idx=item
 if generation=='m0':
  suff,filename,profilepart,field,location=[('','module-manifest.json','','module_installation','cap0'),('-core','module-core-manifest.json','-native-core','native_core_installation','m0-core')][idx]
  prof='module-built-classic-v9-capacity-v97'+profilepart+'-object-development-v1'
  manifest=r/location/'installation-files'/filename
  w=r/('m0-worker'+suff)
  goal='ACTUAL_INSTALLED_CURRENT_V9_CAPACITY_V97_MODULE'+profilepart.replace('-','_').upper()+'_WORKER_TOOL_PATH_PASS'
  count=[15,17][idx]
 else:
  assert generation=='m3'
  suff,filename,profilepart,field=[('','module-generation-manifest.json','','module_installation'),('-core','module-generation-core-manifest.json','-native-core','native_core_installation'),('-json','module-generation-json-core-manifest.json','-native-json-core','native_json_installation')][idx]
  prof='module-built-classic-v9-capacity-v97-generational'+profilepart+'-object-development-v1'
  manifest=r/('M3'+suff)/'installation-files'/filename
  w=r/('m3-worker'+suff)
  goal='ACTUAL_INSTALLED_CURRENT_V9_CAPACITY_V97_GENERATION'+profilepart.replace('-','_').upper()+'_WORKER_TOOL_PATH_PASS'
  count=[16,18,19][idx]
 wk=read(w/'report.json')
 prefix=generation+'-'+str(idx)
 assert wk['status']==goal and len(wk['checks'])==count and all(v is True for v in wk['checks'].values())
 assert wk['manifest_sha256']==digest(manifest) and wk['execution_refusals']
 print('preflight',idx,digest(w/'report.json'),len(wk['checks']),len(wk['tool_calls']),len(wk['worker_calls']),flush=True)
 out=r/('transport-'+prefix)
 assert not out.exists()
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
 before=time.monotonic_ns()
 print(prefix,'started',before,flush=True)
 with log.open('xb') as stream:
  q=subprocess.run(args,stdout=stream,stderr=subprocess.STDOUT,env=env)
 print('mcp-exit',prefix,q.returncode,before,time.monotonic_ns(),flush=True)
 if (out/'report.json').is_file():
  a=read(out/'report.json');print(a.get('status'),len(a.get('checks',{})),sum(v is True for v in a.get('checks',{}).values()),len(a.get('calls',[])),len(a.get('generation_selection_refusals',{})),digest(out/'report.json'),flush=True)
  if q.returncode:print('error',str(a.get('error',''))[-290:].replace(str(prior),'ROOT'),flush=True)
  else: assert a['status']=='PASS' and all(v is True for v in a['checks'].values()) and not a.get('cleanup_errors') and a['scope']['selected_profile']==prof and len(a.get('generation_selection_refusals',{}))==(9+idx*2 if generation=='m3' else 0)
 assert not git(h,'status','--porcelain') and not git(t,'status','--porcelain')
 if q.returncode:print(log.read_text(errors='replace')[-480:].replace(str(prior),'ROOT'),flush=True)
 return q.returncode

from concurrent.futures import ThreadPoolExecutor
assert shutil.disk_usage(r).free>1500*1024**2
with ThreadPoolExecutor(max_workers=len(items)) as pool:
 results=list(pool.map(run,items))
print('results',results,flush=True)
sys.exit(int(any(results)))
