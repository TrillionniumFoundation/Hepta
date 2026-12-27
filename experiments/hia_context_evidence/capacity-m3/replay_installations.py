"""Recreate the cold and installation stages of the pinned development run.

Use a dedicated new directory containing a clean Hepta checkout and no outputs.
The source tree is read only. Existing output names are never reused.
"""
from pathlib import Path
import os,sys,subprocess,json,hashlib,time,shutil,argparse,stat

if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
 raise SystemExit('use python3 -I -B')
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("root",type=Path)
parser.add_argument("stage",choices=["generation","module"])
args=parser.parse_args()
r=args.root.resolve(strict=True)
assert r==args.root and r.is_dir() and r.stat().st_uid==os.getuid() and stat.S_IMODE(r.stat().st_mode)==0o700
h=r/'Hepta';os.chdir(h);os.umask(0o077)
def git(root,*args):return subprocess.check_output(['git','--no-replace-objects','-C',str(root),*args],text=True).strip()
head='0ef53ce37e3faf910b85c13d7d74c731cc16f481'
assert git(h,'rev-parse','HEAD')==head and not git(h,'status','--porcelain')
def read(p):return json.loads(p.read_bytes())
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
env=dict(HOME=str(Path.home()),LANG='C.UTF-8',LC_ALL='C.UTF-8',PATH='/usr/bin:/bin',TZ='UTC',TMPDIR=str(r))
if args.stage=='module':
 p='experiments/hia_compiler_modules_v9_worker/capacity_v97/'
 m0=r/'cap0/installation-files/module-manifest.json'
 m1=r/'m0-core/installation-files/module-core-manifest.json'
 assert read(r/'cap0/installation-result.json')['native_calls']==38
 assert shutil.disk_usage(r).free>800*1024**2
 def run0(name,script,source,build=False,extras=()):
  output=r/name
  flags=['--module-manifest' if build else '--manifest',source,'--module-manifest-sha256' if build else '--manifest-sha256',digest(source)]
  argv=['/usr/bin/python3.14','-I','-B',*(['-S'] if build else []),p+script,*flags,'--output',output,*extras]
  start=time.monotonic()
  with (r/(name+'.log')).open('xb') as f:proc=subprocess.run(argv,env=env,stdout=f,stderr=subprocess.STDOUT)
  result=output/('installation-result.json' if build else ('bridge-controls.json' if script=='run_bridge_controls.py' else 'report.json'))
  a=read(result) if result.exists() and result.stat().st_size else {}
  print(name,proc.returncode,round(time.monotonic()-start,3),a.get('status'),len(a.get('checks',{})),shutil.disk_usage(r).free//1024**2,flush=True)
  if proc.returncode or not (a.get('status','').endswith('_PASS') or a.get('status','').endswith('_PUBLISHED')):
   print((r/(name+'.log')).read_text(errors='replace')[-430:].replace(str(prior),'ROOT'),flush=True);return False
  assert not git(h,'status','--porcelain')
  return True
 ok=run0('m0-core','build_core_profile.py',m0,True,['--expected-head',head])
 codes=[ok,run0('m0-admission','run_admission_controls.py',m0),run0('m0-bridge','run_bridge_controls.py',m0)]
 if ok:codes.append(run0('m0-controls','run_core_controls.py',m1,extras=['--expected-head',head]))
 codes.append(run0('m0-worker','run_worker_qualification.py',m0))
 if ok:codes.append(run0('m0-worker-core','run_worker_qualification.py',m1,extras=['--native-core']))
 codes.append(run0('m0-bridge-check','run_bridge_controls.py',m0))
 sys.exit(int(not all(codes)))

def invoke(name,script,*args):
 start=time.monotonic()
 with (r/(name+'.log')).open('xb') as f:
  p=subprocess.run(['/usr/bin/python3.14','-I','-B','-S',script,*args],env=env,stdout=f,stderr=subprocess.STDOUT)
 print(name, p.returncode, round(time.monotonic()-start,3),flush=True)
 if p.returncode!=0:
  print((r/(name+'.log')).read_text(errors='replace')[-650:].replace(str(r),'ROOT'));sys.exit(p.returncode)
 assert not git(h,'status','--porcelain')
cold=r/'cold.json'
invoke('cold','tools/replay_hia_selfhost_cold.py','--output',cold)
c=read(cold)
assert c['status']=='COLD_SELFHOST_REPLAY_PASS' and len(c['checks'])==11 and all(c['checks'].values())
assert c['generation_sha256']==['fef3bd6a2f5496375ef0db88975276d9a9b8ac384fe8959d69e6f8576190ee3c']*3
print('cold pin',digest(cold),flush=True)
m0=r/'cap0'
invoke('m0','experiments/hia_compiler_modules_v9_worker/capacity_v97/build.py','--expected-head',head,'--output',m0,'--root',h,'--cold',cold)
mani=m0/'installation-files/module-manifest.json'
assert read(m0/'installation-result.json')['native_calls']==38
print('M0',digest(mani),flush=True)
g='experiments/hia_compiler_modules_v9_generations/'
gen=r/'generations'
invoke('generations',g+'run.py','--baseline-root',h,'--expected-baseline-head',head,'--module-manifest',mani,'--module-manifest-sha256',digest(mani),'--output',gen)
proof=read(gen/'report.json')
assert proof['status']=='PASS' and proof['completed_native_calls']==175
print('generations 175',digest(gen/'report.json'),digest(gen/'result.json'),flush=True)

mani=r/'cap0/installation-files/module-manifest.json'
gen=r/'generations'
g='experiments/hia_compiler_modules_v9_generations/'
assert read(gen/'report.json')['status']=='PASS' and read(gen/'report.json')['completed_native_calls']==175
def invoke(kind,script,source,flag,extra,good):
 for hold in (True,False):
  name=kind+('-hold' if hold else '')
  output=r/name
  start=time.monotonic()
  with (r/(name+'.log')).open('xb') as f:
   p=subprocess.run(['/usr/bin/python3.14','-I','-S','-B',g+script,flag,source,flag+'-sha256',digest(source),'--expected-head',head,'--output',output,*extra,*(['--interrupt-after-native'] if hold else [])],env=env,stdout=f,stderr=subprocess.STDOUT)
  result=output/'installation-result.json'
  a=read(result) if result.exists() else {}
  print(name,p.returncode,round(time.monotonic()-start,3),a.get('status'),a.get('reason'),a.get('manifest_published'),flush=True)
  if p.returncode!=int(hold) or not a.get('original_guarded_storage_reconciled_after_ECHILD') or a.get('status')!=('HOLD' if hold else good):
   print(str(a.get('error',''))[:450].replace(str(r),'ROOT'),(r/(name+'.log')).read_text(errors='replace')[-450:].replace(str(r),'ROOT'));sys.exit(4)
  assert a.get('manifest_published') is (not hold)
  if hold: assert a['reason']=='CONTROLLED_INTERRUPTION_OBSERVED_NOT_ADMITTED' and not (output/'installation-files').exists()
  assert not git(h,'status','--porcelain')
invoke('M3','build_installation.py',mani,'--module-manifest',['--generation-root',gen,'--expected-generation-inputs-sha256',digest(gen/'inputs.json'),'--expected-generation-result-sha256',digest(gen/'result.json')],'CURRENT_V9_GENERATION_INSTALLATION_PUBLISHED')
m3=r/'M3/installation-files/module-generation-manifest.json'
invoke('M3-core','build_core_profile.py',m3,'--module-manifest',[],'CURRENT_M3_NATIVE_CORE_COMPOSITION_PUBLISHED')
core=r/'M3-core/installation-files/module-generation-core-manifest.json'
invoke('M3-json','build_json_core_profile.py',core,'--core-manifest',[],'CURRENT_M3_NATIVE_JSON_CORE_COMPOSITION_PUBLISHED')
js=r/'M3-json/installation-files/module-generation-json-core-manifest.json'
print('pins',*[digest(p) for p in (m3,core,js)])
g='experiments/hia_compiler_modules_v9_generations/'
cases=[('','module-generation-manifest.json',''),('-core','module-generation-core-manifest.json','core_'),('-json','module-generation-json-core-manifest.json','json_core_')]
def go(case,worker):
 suffix,filename,mid=case
 assert read(r/('M3'+suffix)/'installation-result.json')['manifest_published'] and read(r/('M3'+suffix+'-hold')/'installation-result.json')['status']=='HOLD'
 mani=r/('M3'+suffix)/'installation-files'/filename
 name=('m3-worker' if worker else 'm3-controls')+suffix
 folder=r/name
 cmd=['/usr/bin/python3.14','-I','-B',* ([] if worker else ['-S']),g+'run_'+mid+('worker_qualification.py' if worker else 'controls.py'),'--manifest',mani,'--manifest-sha256',digest(mani),'--output',folder,* ([] if worker else ['--expected-head',head])]
 t=time.monotonic()
 with (r/(name+'.log')).open('xb') as f:
  p=subprocess.run(cmd,env=env,stdout=f,stderr=subprocess.STDOUT)
 report=folder/'report.json';a=read(report) if report.exists() else {}
 print(name,p.returncode,round(time.monotonic()-t,3),a.get('status'),len(a.get('checks',{})),flush=True)
 if p.returncode or not a.get('status','').endswith('PASS'):
  print((r/(name+'.log')).read_text(errors='replace')[-500:].replace(str(r),'ROOT'),str(a.get('error',''))[:260].replace(str(r),'ROOT'),flush=True);return False
 assert not git(h,'status','--porcelain')
 return True
def safe(case,worker):
 try:return go(case,worker)
 except Exception as e:print(str(e)[:200].replace(str(r),'ROOT'),flush=True);return False
codes=[safe(case,False) for case in cases[1:]]+[safe(case,True) for case in cases]
sys.exit(int(not all(codes)))
