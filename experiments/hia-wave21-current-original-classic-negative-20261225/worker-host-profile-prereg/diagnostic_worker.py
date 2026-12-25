"""Bounded separate original worker diagnostic with exact fresh reference, source and archive checks."""
import argparse,hashlib,json,os,pstats,resource,secrets,shutil,subprocess,sys,time,zipfile
from pathlib import Path
D=Path(__file__).resolve().parent;R=D.parent;W=R.parent;S=W/'hia-wave21-native-ingress-layout-joint/source';I=D/'inputs'
PIN='1e16dc5488aae97f659577b4609106666a8a82d7fcfcbeef427ecae68684f267'
def h(b):return hashlib.sha256(b).hexdigest()
def read(p):return json.loads(p.read_bytes())
def j(p,v):p.write_text(json.dumps(v,sort_keys=True,indent=2)+'\n')
def ru():
 a=resource.getrusage(resource.RUSAGE_SELF);b=resource.getrusage(resource.RUSAGE_CHILDREN);return [a.ru_utime,a.ru_stime,b.ru_utime,b.ru_stime]
def diff(a,b):return [y-x for x,y in zip(a,b)]
def host():
 return {'boot_id':Path('/proc/sys/kernel/random/boot_id').read_text().strip(),'uname':list(os.uname()),'affinity':sorted(os.sched_getaffinity(0)),'interpreter_sha256':h(Path(sys.executable).resolve().read_bytes())}
def snapshot():
 sys.path.insert(0,str(S));from tools.hia_selfhost_contract import validated_snapshot;from tools.hia_selfhost_references import digest
 _,m=validated_snapshot();return m,digest(m)
def preflight(outparent):
 f=read(D/'prereg.json');assert h((D/'prereg.json').read_bytes())==PIN
 for n,v in f['source_pins'].items():assert h((S/n).read_bytes())==v
 for n,v in f['input_pins'].items():
  p=I/n;assert len(p.read_bytes())==v['bytes'] and h(p.read_bytes())==v['sha256'] and p.stat().st_mode&0o777==v['mode']
 m,identity=snapshot();assert identity==f['original_manifest_sha256'] and len(m)==f['original_manifest_count']
 hs=host();assert hs['interpreter_sha256']==f['interpreter_sha256']
 fs=os.statvfs(outparent);assert fs.f_bavail*fs.f_frsize>=1_200_000_000 and fs.f_favail>=100000
 return f,m,identity,hs
def inner(family,out):
 f,before,identity,hs=preflight(out.parent);from tools import qualify_hia_selfhost as q;from tools import hia_selfhost_references as refs
 q._require_native_loader_host();prior_request=read(I/f'phase-{family}-original.request.json');prior_report=read(I/f'phase-{family}-original.json')
 assert prior_request['source_manifest_sha256']==identity
 e=out/'evidence';e.mkdir(mode=0o700)
 for n in ('B3.image.bin','native-observer.elf','modified-selfhost.hepta'):
  shutil.copyfile(I/n,e/n);os.chmod(e/n,f['input_pins'][n]['mode']);assert h((e/n).read_bytes())==f['input_pins'][n]['sha256']
 # Original fresh independent reference path and complete source/envelope validation.
 u0=ru();t0=time.monotonic_ns();name,ref,reference_receipt=refs._run(e,family,identity)
 assert name==family and refs.digest(refs.snapshot())==identity
 refpath=e/q.PHASE_REFERENCE_FILES[family]
 with refpath.open('x') as z:json.dump(ref,z,sort_keys=True,indent=2);z.write('\n')
 assert refpath.read_bytes()==(I/q.PHASE_REFERENCE_FILES[family]).read_bytes()
 reference={'wall_ns':time.monotonic_ns()-t0,'resource_delta_seconds':diff(u0,ru()),'receipt':reference_receipt,'payload_sha256':h(refpath.read_bytes())};j(out/'reference.json',reference)
 # Fresh exact original request, paths are only new private output/input copies;
 # the actual profiled command and all source/identity checks are retained.
 from tools.hia_evidence_archive import OWNER
 pd=e/'phase-runs'/(family+'-original');pd.mkdir(parents=True,mode=0o700);token=secrets.token_hex(32);(pd/OWNER).write_text(token)
 req={'schema':'hepta.hia.selfhost-phase-request.v1','family':family,'compiler_label':'original','directory':str(pd),'inputs':q._phase_inputs(e,family,e/'B3.image.bin','original'),'source_manifest_sha256':identity}
 expected={k:v['sha256'] for k,v in prior_request['inputs'].items()};assert {k:v['sha256'] for k,v in req['inputs'].items()}==expected
 request=out/'phase.request.json';report=out/'phase.report.json';profile=out/'worker.prof';usage=out/'worker-usage.json';j(request,req)
 command=[sys.executable,'-I','-S','-B',str(D/'profile_worker.py'),str(S/'tools/qualify_hia_selfhost.py'),str(request),str(report),str(profile),str(usage)]
 started=time.monotonic_ns();u2=ru()
 with (out/'phase.stdout.log').open('wb') as stdout,(out/'phase.stderr.log').open('wb') as stderr:
  with subprocess.Popen(command,cwd=pd,stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr) as child:rc=child.wait();pid=child.pid
 completed=time.monotonic_ns();u3=ru()
 process={'schema':'hepta.hia.selfhost-phase-process.v1','family':family,'compiler_label':'original','command':command,'returncode':rc,'worker_pid':pid,'started_monotonic_ns':started,'completed_monotonic_ns':completed,'wall_elapsed_ns':completed-started,'report_sha256':h(report.read_bytes()) if report.exists() else None,'explicit_diagnostic_profile_wrapper':True,'actual_parent_resource_delta_seconds':diff(u2,u3)}
 process_path=out/'phase.process.json';j(process_path,process)
 assert rc==0 and report.exists() and profile.exists() and usage.exists()
 actual=read(report);q._read_phase_inputs(req['inputs'])
 assert actual['schema']=='hepta.hia.selfhost-phase.v1' and actual['family']==family and actual['compiler_label']=='original' and actual['worker_pid']==pid
 assert actual['source_manifest_sha256']==identity and actual['input_sha256']==expected
 assert actual['python']=={'isolated':True,'no_site':True,'dont_write_bytecode':True} and actual['fresh_host_oracle_process'] is True and actual['successor_process_reuse'] is False
 assert actual['status']=='PASS' and actual['checks']==prior_report['checks']
 obs=read(usage);assert obs['worker_pid']==pid and obs['profile_sha256']==h(profile.read_bytes()) and obs['original_script_sha256']==f['source_pins']['tools/qualify_hia_selfhost.py']
 # Original archive path performs original complete stage ownership/readback.
 u4=ru();t4=time.monotonic_ns();_,sealed=q._seal_qualification_phase(pd,token,process_path,actual,process)
 arch_ns=time.monotonic_ns()-t4;arch_cpu=diff(u4,ru());archive=Path(sealed['raw_artifacts']['archive']);assert h(archive.read_bytes())==sealed['raw_artifacts']['archive_sha256']
 with zipfile.ZipFile(archive) as z:
  raw=z.read('HIA_ARCHIVE_MANIFEST.json');assert h(raw)==sealed['raw_artifacts']['manifest_sha256'];manifest=json.loads(raw)
  binary={k:v for k,v in manifest['files'].items() if k.endswith(('.bin','.o','.so','.hepta','.elf'))}
  assert binary==read(I/(family+'-expected-binary-manifest.json'))
  for n,v in binary.items():
   b=z.read(n);assert len(b)==v['bytes'] and h(b)==v['sha256']
 stats=pstats.Stats(str(profile))
 ranked=[]
 for (file,line,name),(primitive,calls,selftime,cumulative,callers) in stats.stats.items():ranked.append({'file':file,'line':line,'function':name,'primitive_calls':primitive,'calls':calls,'self_wall_seconds':selftime,'cumulative_wall_seconds':cumulative})
 ranked.sort(key=lambda x:(-x['self_wall_seconds'],x['file'],x['line'],x['function']))
 j(out/'profile-ranked.json',ranked)
 after,afterid=snapshot();assert before==after and identity==afterid and host()==hs
 j(out/'result.json',{'status':'COMPLETE_SCOPED_PROFILED_ORIGINAL_WORKER_DIAGNOSTIC','family':family,'source_manifest_sha256':identity,'source_unchanged':True,'reference':reference,'phase_worker_report_status':actual['status'],'checks_total':len(actual['checks']),'checks_exact':True,'actual_phase_body_wall_ns':actual['elapsed_ns'],'profile':obs,'actual_parent_worker_wall_ns':completed-started,'actual_parent_worker_cpu_delta_seconds':diff(u2,u3),'original_archive_wall_ns':arch_ns,'original_archive_cpu_delta_seconds':arch_cpu,'binary_manifest_exact':True,'binary_artifact_count':len(binary),'binary_artifact_bytes':sum(v['bytes'] for v in binary.values()),'archive_sha256':sealed['raw_artifacts']['archive_sha256'],'archive_manifest_sha256':sealed['raw_artifacts']['manifest_sha256'],'prior_report_sha256':f['families'][family]['prior_phase_report_sha256'],'profile_top_self_wall':ranked[:30],'native_performance_score':False,'current_admission':False})
def outer(family,out):
 f,m,ident,hs=preflight(out.parent);out.mkdir();from tools.hia_selfhost_process_owner import run_owned
 r=run_owned([sys.executable,'-I','-S','-B',str(Path(__file__).resolve()),'--family',family,'--out',str(out),'--inside'],cwd=str(out),env={'PATH':'/usr/bin:/bin','HOME':str(out),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC'},stdout_path=out/'stdout.raw',stderr_path=out/'stderr.raw',receipt_path=out/'owner.json',qualification_seconds=180,cleanup_seconds=3)
 print(r['returncode'],r['cleanup'])
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--family',choices=('signed','names'),required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--inside',action='store_true');p.add_argument('--preflight-only',action='store_true');a=p.parse_args();a.out=a.out.resolve()
 if a.preflight_only:
  f,m,ident,hs=preflight(a.out.parent);print('STATIC_EXACT_PREFLIGHT_PASS',ident,len(m),hs['interpreter_sha256'])
 elif a.inside:inner(a.family,a.out)
 else:outer(a.family,a.out)
