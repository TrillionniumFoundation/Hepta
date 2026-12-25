"""Separate old/current scalar-casts phase diagnostic, never a cold admission."""
import argparse,concurrent.futures,hashlib,json,os,platform,resource,shutil,subprocess,sys,time,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
ORDER=('A','B','B','A')
ROOTS={'A':('131e3ae7c2dfc1483788f7f8cd6a779134646429','e975fbaab3644b71fd55c66c50aa93b61e484532fc1c4f710b6cac16ee2fb05c',5418),
       'B':('fecc12938e31f854903327d0e132f188916b3233','0b730d9af7ba2bed222d7734d24093a7bdbc88fbb94875caf8ecaa3a3f869d11',5476)}
# Historical tree exact #2017, supplied as a preregistration pin, is checked
# through the actual historical source manifest; never attribute current admission.
PYTHON_SHA='ffa91f4fb142089dcfe1b2b874ce8641ef1a6f55c2505b8a81ca687ed7b8e796'
OWNER_SHA='415fc329ce3feae64dc6d3dc10aa1863a992d7b6ac1e83bc0df6a4fbaf72ceea'
def sha(b):return hashlib.sha256(b).hexdigest()
def h(p):return sha(Path(p).read_bytes())
def read(p):return json.loads(Path(p).read_bytes())
def write(p,x):
 with Path(p).open('x') as f:json.dump(x,f,indent=2,sort_keys=True);f.write('\n')
def identity():
 def readtext(p):
  try:return Path(p).read_text().strip()
  except OSError as e:return {'unavailable':type(e).__name__}
 return {'boot_id':readtext('/proc/sys/kernel/random/boot_id'),'kernel':platform.release(),'machine':platform.machine(),'affinity':sorted(os.sched_getaffinity(0)),
 'cpu_model':sorted(set(l.split(':',1)[1].strip() for l in Path('/proc/cpuinfo').read_text().splitlines() if l.startswith('model name'))),
 'cgroup':{n:readtext('/sys/fs/cgroup/'+n) for n in ('cpu.max','cpuset.cpus.effective','memory.max','memory.swap.max','pids.max')},
 'interpreter_sha256':h(Path(sys.executable).resolve()),'interpreter_version':sys.version}
def source_expected(a):return ROOTS[a.arm][1],ROOTS[a.arm][2]
def snapshot(a):
 sys.path.insert(0,str(a.root))
 from tools.hia_selfhost_contract import validated_snapshot
 from tools.hia_selfhost_references import digest
 _,manifest=validated_snapshot();expected,n=source_expected(a);assert len(manifest)==n and digest(manifest)==expected
 return manifest
def input_pins():
 p=read(HERE/'prereg.json')['actual_input_pins']
 for name,row in p.items():
  q=HERE/'inputs'/name;assert h(q)==row['sha256'] and q.stat().st_size==row['bytes']
 return p
def pins(a):
 return {'worker':h(a.root/'tools/qualify_hia_selfhost.py'),'references':h(a.root/'tools/hia_selfhost_references.py'),'archive':h(a.root/'tools/hia_evidence_archive.py'),
 'owner':h(a.root/'tools/hia_selfhost_process_owner.py'),'original_compiler_source':h(a.root/'examples/hia_bootstrap/selfhost.hepta'),'sample':h(a.root/'examples/hia_bootstrap/bytesum.hepta'),'script':h(Path(__file__)), 'prereg':h(HERE/'prereg.json')}
def usage():
 a=resource.getrusage(resource.RUSAGE_SELF);b=resource.getrusage(resource.RUSAGE_CHILDREN)
 return [a.ru_utime,a.ru_stime,b.ru_utime,b.ru_stime]
def delta(a,b):return [y-x for x,y in zip(a,b)]
def receipt_occurrences(x):
 if type(x) is dict:
  if 'native_elapsed_ns' in x and 'wall_elapsed_ns' in x and 'case' in x:
   yield x;return
  for v in x.values():yield from receipt_occurrences(v)
 elif type(x) is list:
  for v in x:yield from receipt_occurrences(v)
def declare(a):
 fs=os.statvfs(a.prelaunch.parent);assert fs.f_bavail*fs.f_frsize>=1_200_000_000 and fs.f_favail>=100000
 snapshot(a);p=pins(a);host=identity();assert p['owner']==OWNER_SHA and host['interpreter_sha256']==PYTHON_SHA
 write(a.prelaunch,{'status':'PRELAUNCH_NOT_STARTED','arm':a.arm,'index':a.index,'source_tree':read(HERE/'prereg.json')['sources'][a.arm]['tree'],'source_manifest_sha256':source_expected(a)[0],
 'host':host,'pins':p,'input_pins':input_pins(),'free_bytes':fs.f_bavail*fs.f_frsize,'free_inodes':fs.f_favail,'utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'no_current_admission':True})
def inner(a):
 from tools import qualify_hia_selfhost as q
 from tools import hia_selfhost_references as refs
 declaration=read(a.prelaunch);host=identity();p=pins(a);inputs=input_pins()
 assert declaration['host']==host and declaration['pins']==p and declaration['input_pins']==inputs
 assert declaration['index']==a.index and declaration['arm']==a.arm and declaration['source_manifest_sha256']==source_expected(a)[0]
 q._require_native_loader_host()
 before=snapshot(a);ident=refs.digest(before)
 evidence=a.out/'phase-evidence';evidence.mkdir(mode=0o700)
 for name in ('B3.image.bin','M3.image.bin','native-observer.elf','modified-selfhost.hepta'):
  shutil.copyfile(HERE/'inputs'/name,evidence/name);os.chmod(evidence/name,inputs[name]['mode'])
  assert h(evidence/name)==inputs[name]['sha256']
 # Exactly one actual original independent worker, source-specific full
 # before/after snapshots, same envelope validation, original final manifest.
 u0=usage();t0=time.monotonic_ns();family,ref,receipt=refs._run(evidence,'scalar-casts',ident)
 assert family=='scalar-casts' and refs.digest(refs.snapshot())==ident
 refpath=evidence/q.PHASE_REFERENCE_FILES[family]
 with refpath.open('x') as f:json.dump(ref,f,sort_keys=True,indent=2);f.write('\n')
 assert h(refpath)==inputs['independent-scalar-cast-reference.json']['sha256']
 t1=time.monotonic_ns();u1=usage()
 # Original two worker slots, original single archive lane, original phase
 # request, original worker and original collector; only selected family.
 u2=usage();t2=time.monotonic_ns()
 with q._PhaseArchivePool() as archives:
  with concurrent.futures.ThreadPoolExecutor(max_workers=q.QUALIFICATION_WORKERS) as pool:
   scheduled=[(family,label,pool.submit(q._run_qualification_phase,evidence,family,label,evidence/image,ident,archives)) for label,image in (('original','B3.image.bin'),('modified','M3.image.bin'))]
   results=q._collect_qualification_phases(evidence,scheduled)
 t3=time.monotonic_ns();u3=usage()
 rows={}
 for label,(report,process) in zip(('original','modified'),results):
  assert report['status']=='PASS' and process['returncode']==0 and report['checks']==read(HERE/'inputs'/('expected-'+label+'-checks.json'))
  raw=process['raw_artifacts'];archive=Path(raw['archive']);assert h(archive)==raw['archive_sha256']
  with zipfile.ZipFile(archive) as z:
   manifest_bytes=z.read('HIA_ARCHIVE_MANIFEST.json');assert sha(manifest_bytes)==raw['manifest_sha256'];manifest=json.loads(manifest_bytes)
  old=read(HERE/'inputs'/('expected-'+label+'-archive-manifest.json'))
  def binary(m):return {k:v for k,v in m['files'].items() if k.endswith(('.bin','.o','.so','.hepta','.elf'))}
  assert binary(manifest)==binary(old),label
  native=list(receipt_occurrences(report['observations']))
  rows[label]={'original_checks':report['checks'],'binary_file_count':len(binary(manifest)),'binary_bytes':sum(x['bytes'] for x in binary(manifest).values()),'binary_manifest_exact':True,
   'report_sha256':process['report_sha256'],'archive_sha256':raw['archive_sha256'],'archive_manifest_sha256':raw['manifest_sha256'],'archive_raw_bytes':raw['unpacked_bytes'],
   'worker_ns':process['completed_monotonic_ns']-process['started_monotonic_ns'],'body_ns':report['elapsed_ns'],'post_exit_archive_lag_ns':process['archive_completed_monotonic_ns']-process['completed_monotonic_ns'],
   'native_receipt_occurrences':len(native),'native_receipt_sum_ns':sum(x['native_elapsed_ns'] for x in native),'native_receipt_wall_sum_ns':sum(x['wall_elapsed_ns'] for x in native)}
 assert q.source_manifest()==before and identity()==host and pins(a)==p
 write(a.out/'arm.json',{'status':'COMPLETE_SCOPED_HISTORICAL_CURRENT_WORKER_DIAGNOSTIC','arm':a.arm,'index':a.index,'host':host,'pins':p,'source_manifest_sha256':ident,'source_manifest':before,
 'reference_raw_sha256':h(refpath),'reference_receipt':receipt,'reference_wall_ns':t1-t0,'reference_cpu_seconds_components':delta(u0,u1),
 'two_worker_archive_wall_ns':t3-t2,'two_worker_cpu_seconds_components':delta(u2,u3),'labels':rows,
 'original_max_workers':q.QUALIFICATION_WORKERS,'original_single_archive_lane':True,'current_cold_admission':False,'historical_compiler_input_only':True})
def outer(a):
 from tools.hia_selfhost_process_owner import run_owned
 declaration=read(a.prelaunch);assert declaration['host']==identity() and declaration['pins']==pins(a) and declaration['input_pins']==input_pins()
 fs=os.statvfs(a.out.parent);assert fs.f_bavail*fs.f_frsize>=1_200_000_000 and fs.f_favail>=100000
 a.out.mkdir()
 side=HERE.parent.parent/'hia-wave17-recovered/host-pressure-sidecar/cold-host-sidecar.py';assert h(side)==read(HERE/'prereg.json')['outside_owner_sidecar_sha256']
 tree=declaration['source_tree']
 def sidecar(label):
  subprocess.run([sys.executable,'-I','-S','-B',str(side),'--label',label,'--source-tree',tree,'--output-parent',str(a.out),'--out',str(a.out/(label+'-sidecar.json'))],check=True)
 sidecar('before')
 command=[sys.executable,'-I','-S','-B',str(Path(__file__).resolve()),'--root',str(a.root),'--arm',a.arm,'--index',str(a.index),'--prelaunch',str(a.prelaunch),'--out',str(a.out),'--inside']
 try:
  r=run_owned(command,cwd=str(a.out),env={'PATH':'/usr/bin:/bin','HOME':str(a.out),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC'},stdout_path=a.out/'stdout.raw',stderr_path=a.out/'stderr.raw',receipt_path=a.out/'owner.json',qualification_seconds=180,cleanup_seconds=3)
 finally:sidecar('after')
 assert r['returncode']==0 and r['cleanup']['complete'] and r['cleanup']['observed_echild']
 assert read(a.out/'arm.json')['status']=='COMPLETE_SCOPED_HISTORICAL_CURRENT_WORKER_DIAGNOSTIC'
 write(a.out/'terminal.json',{'status':'COMPLETE_SCOPED_WORKER_DIAGNOSTIC_AND_OWNER','arm_sha256':h(a.out/'arm.json'),'owner_sha256':h(a.out/'owner.json'),'prelaunch_sha256':h(a.prelaunch),'host':identity(),'current_cold_admission':False})
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--arm',choices=('A','B'),required=True);p.add_argument('--index',type=int,required=True);p.add_argument('--prelaunch',type=Path,required=True);p.add_argument('--out',type=Path);p.add_argument('--declare',action='store_true');p.add_argument('--inside',action='store_true');a=p.parse_args();a.root=a.root.resolve();a.prelaunch=a.prelaunch.resolve();assert 0<=a.index<4 and ORDER[a.index]==a.arm;sys.path.insert(0,str(a.root))
 if a.declare:declare(a)
 else:a.out=a.out.resolve();inner(a) if a.inside else outer(a)
