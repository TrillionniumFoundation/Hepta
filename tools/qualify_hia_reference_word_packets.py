#!/usr/bin/env python3
"""Compare four frozen original VM requests on complete native ELF images.

Sixteen independent mapped controls bracket 64 ordinary ABBA calls.  This
finite component observation never grants whole-cold or release adoption.
All work, including CLI/source checks, is bounded by 240 seconds plus the
original 3-second cleanup.  The original cold campaign remains 180+3.
"""
from pathlib import Path
from hashlib import sha256
import argparse,ctypes,fcntl,importlib.util,json,math,os,platform,resource,signal,statistics,struct,subprocess,sys,time,traceback
HEAD='4821f9b8c6c0541c13276521e58c056c30078897'
TREE='ef7db3a8816973dc76a817c689f1ff95ccfc0bce'
MAPPING_SHA='3561c083c4376fb39c329514a9fc540ed1ff86b8c64b229dcd95afdd77307917'
CAPTURE_SHA='bbb2f0cfbbdf50404c7860f603c0278581e2db997fcf16227a8db52a90a98c34'
CONSTRUCTION_SHA='47c5ff198ef908dc0d4b68e45f1a52237e3664880956c4b82297f08f44c542a5'
BOUNDARY_SHA='24f0d6782716c8f5c1ff8162a4b0532c2c537e3452cc5c3c97cefd407b185023'
SOURCE_PINS={
 'examples/hia_bootstrap/owned_reference.hepta':(285394,'5106673b05282dab7db39a5af431699de2e978ee6197c9291089fa616e872dbe'),
 'examples/hia_bootstrap/cold_export_reference_vm.hepta':(285403,'8f4b483eb94d8c67962317be8fe564dfe9d1b786f4d37c40cdf91075ccfda160'),
 'examples/hia_bootstrap/cold_reference_word/owned_reference.hepta':(287942,'1c02032030248239a41eda6ab26c4afcbaf6c9946829b430990d1a788dc4b1e9'),
 'examples/hia_bootstrap/cold_reference_word/cold_export_reference_vm.hepta':(287951,'c19b28fbb3e895602bfdbe20debe12147fc106f816a541c9a3a883468b86e93b')}
IMAGES={
 'original-owned':(708381,'1f164447c5407662ccf2b4829189adab51d2cd7bcfa023785902e9607c94af69'),
 'original-export-30m':(708381,'86bb8987049bc6a5b6b18deddbcaecfd41f56198fd5bda1559e7ccc1610f5d42'),
 'current-owned':(721640,'28462635b84b92bcb18a20e801c0f867603bb0c26a44841b1aff7358f5841a03'),
 'current-export-30m':(721640,'2e3e2e2c525ec3a4f01cb357403be46917476d86ee7cb8d327ecd6fee45ac24e')}
CASES=('base','reference-core','reference-owned','reference-bulk')
WORK=240;CLEANUP=3;TARGET_WALL=20
LIMITS={resource.RLIMIT_CPU:(10,10),resource.RLIMIT_AS:(268435456,268435456),
 resource.RLIMIT_STACK:(8388608,8388608),resource.RLIMIT_CORE:(0,0),resource.RLIMIT_FSIZE:(8388608,8388608)}
ENV={'PATH':'','LANG':'C','LC_ALL':'C','TZ':'UTC'}
def pin(raw):return {'bytes':len(raw),'sha256':sha256(raw).hexdigest()}
def encoded(value):return (json.dumps(value,sort_keys=True,indent=2)+'\n').encode()
def checked(path,size,digest):
 raw=path.read_bytes()
 assert len(raw)==size and sha256(raw).hexdigest()==digest,str(path)
 return raw
def write_new(path,raw,mode=0o400):
 with path.open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
 path.chmod(mode);assert path.read_bytes()==raw
def identity(path):
 s=path.stat();return (s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def source_check(source,deadline):
 def git(*args):
  remaining=deadline-time.monotonic();assert remaining>0,'component work deadline'
  p=subprocess.run(['/usr/bin/git','--no-replace-objects','-C',str(source),*args],
   stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=min(10,remaining),env=dict(os.environ,GIT_NO_REPLACE_OBJECTS='1'))
  assert p.returncode==0,(args,p.stderr.decode())
  return p.stdout.decode().strip()
 assert git('rev-parse','HEAD')==HEAD and git('rev-parse','HEAD^{tree}')==TREE
 assert git('status','--porcelain=v1','--untracked-files=all')==''
 pins={}
 for name,(n,digest) in SOURCE_PINS.items():pins[name]=pin(checked(source/name,n,digest))
 return {'head':HEAD,'tree':TREE,'clean':True,'sources':pins}
def ordinary(out,image_path,image,request,wanted,deadline):
 out.mkdir(mode=0o700)
 image_id=identity(image_path)
 inputfd=os.memfd_create('hia-frozen-reference-profile',os.MFD_CLOEXEC|os.MFD_ALLOW_SEALING)
 assert os.write(inputfd,request)==len(request);os.lseek(inputfd,0,os.SEEK_SET)
 fcntl.fcntl(inputfd,fcntl.F_ADD_SEALS,15);assert fcntl.fcntl(inputfd,fcntl.F_GET_SEALS)==15
 outfd=os.open(out/'stdout',os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 errfd=os.open(out/'stderr',os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 pid=None;reaped=False
 report={'instrumented':False,'argv':['child'],'environment':ENV,'stdin_seals':15,
  'timing_span':'immediately before fork through terminal wait4; output verification and fsync recorded in total component work',
  'target_wall_seconds':TARGET_WALL,'target_limits':{str(k):list(v) for k,v in LIMITS.items()}}
 started=time.monotonic_ns()
 target_deadline=min(started/1e9+TARGET_WALL,deadline)
 try:
  assert time.monotonic()<deadline
  pid=os.fork()
  if pid==0:
   try:
    for kind,value in LIMITS.items():resource.setrlimit(kind,value)
    actual={'limits':{str(k):list(resource.getrlimit(k)) for k in LIMITS},
            'affinity':sorted(os.sched_getaffinity(0))}
    with (out/'limits.json').open('x') as f:f.write(json.dumps(actual,sort_keys=True)+'\n')
    os.dup2(inputfd,0);os.dup2(outfd,1);os.dup2(errfd,2);os.closerange(3,1024)
    os.execve(str(image_path),['child'],ENV)
   except BaseException:
    os.write(2,traceback.format_exc().encode());os._exit(125)
  os.close(inputfd);inputfd=None;os.close(outfd);outfd=None;os.close(errfd);errfd=None
  while True:
   got,status,usage=os.wait4(pid,os.WNOHANG)
   if got:
    assert os.WIFEXITED(status) or os.WIFSIGNALED(status)
    reaped=True;break
   if time.monotonic()>=target_deadline:raise TimeoutError('ordinary native target work deadline')
   time.sleep(0.0002)
  ended=time.monotonic_ns()
  report.update(pid=pid,wait_status=status,returncode=os.waitstatus_to_exitcode(status),
   elapsed_ns=ended-started,user_seconds=usage.ru_utime,system_seconds=usage.ru_stime,
   maximum_rss_kib=usage.ru_maxrss,minor_faults=usage.ru_minflt,major_faults=usage.ru_majflt,
   voluntary_context_switches=usage.ru_nvcsw,involuntary_context_switches=usage.ru_nivcsw)
  assert report['returncode']==0,report['returncode']
  for name in ('stdout','stderr'):
   with (out/name).open('rb') as f:os.fsync(f.fileno())
  stdout=(out/'stdout').read_bytes();stderr=(out/'stderr').read_bytes()
  assert stdout==wanted and stderr==b'','complete retained output differs'
  actual=json.loads((out/'limits.json').read_bytes())
  assert actual['limits']=={str(k):list(v) for k,v in LIMITS.items()}
  assert actual['affinity']==sorted(os.sched_getaffinity(0))
  assert identity(image_path)==image_id and image_path.read_bytes()==image
  report.update(stdout=pin(stdout),stderr=pin(stderr),complete_original_output_equal=True,
   source_image_unchanged=True,actual_target_limits=actual,passed=True)
 except BaseException:
  report['error']=traceback.format_exc();raise
 finally:
  if pid and not reaped:
   cleanup=time.monotonic()
   try:os.kill(pid,signal.SIGKILL)
   except ProcessLookupError:pass
   while time.monotonic()-cleanup<CLEANUP:
    try:got,status,_=os.wait4(pid,os.WNOHANG)
    except ChildProcessError:reaped=True;break
    if got:reaped=True;report['cleanup_wait_status']=status;break
    time.sleep(0.001)
   report['cleanup_seconds']=time.monotonic()-cleanup
  for fd in (inputfd,outfd,errfd):
   if fd is not None:
    try:os.close(fd)
    except OSError:pass
  report['child_reaped']=reaped;report['total_call_ns']=time.monotonic_ns()-started
  write_new(out/'REPORT.json',encoded(report))
 return report
def main():
 started=time.monotonic();deadline=started+WORK
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--source',type=Path,required=True)
 p.add_argument('--products',type=Path,required=True,help='directory containing pinned CONSTRUCTION.json, QUALIFICATION.json and products/')
 p.add_argument('--capture',type=Path,required=True,help='directory containing exact frozen CAPTURE.json and retained packets')
 p.add_argument('--mapping-observer',type=Path,required=True)
 p.add_argument('--output',type=Path,required=True)
 args=p.parse_args()
 for field in ('source','products','capture','mapping_observer','output'):setattr(args,field,getattr(args,field).resolve())
 args.output.mkdir(mode=0o700,exist_ok=False)
 assert platform.machine()=='x86_64'
 before=source_check(args.source,deadline)
 capture_raw=args.capture.joinpath('CAPTURE.json').read_bytes();assert sha256(capture_raw).hexdigest()==CAPTURE_SHA
 construction_raw=args.products.joinpath('CONSTRUCTION.json').read_bytes();assert sha256(construction_raw).hexdigest()==CONSTRUCTION_SHA
 boundary_raw=args.products.joinpath('QUALIFICATION.json').read_bytes();assert sha256(boundary_raw).hexdigest()==BOUNDARY_SHA
 construction=json.loads(construction_raw);boundary=json.loads(boundary_raw);capture=json.loads(capture_raw)
 assert construction['passed'] and construction['native_calls']==72 and construction['source']=={'head':HEAD,'tree':TREE}
 assert boundary['passed'] and boundary['native_calls']==20384 and boundary['source']=={'head':HEAD,'tree':TREE}
 assert set(capture['cases'])==set(CASES) and capture['native_calls_executed']==0
 observer_raw=args.mapping_observer.read_bytes();assert sha256(observer_raw).hexdigest()==MAPPING_SHA
 spec=importlib.util.spec_from_file_location('frozen_mapping_observer',args.mapping_observer)
 observer=importlib.util.module_from_spec(spec);spec.loader.exec_module(observer)
 assert observer.TARGET_WALL==TARGET_WALL and observer.CLEANUP==CLEANUP and ctypes.sizeof(observer.Registers)==216
 images={};image_paths={};case_bytes={};initial_ids={}
 for name,(size,digest) in IMAGES.items():
  path=args.products/'products'/(name+'.elf');raw=checked(path,size,digest)
  assert raw[:6]==b'\x7fELF\x02\x01' and struct.unpack_from('<HH',raw,16)==(2,62)
  assert construction['products'][name]==pin(raw)
  images[name]=raw;image_paths[name]=path;initial_ids[name]=identity(path)
 for name in CASES:
  item=capture['cases'][name];assert item['argv']==['child']
  case_bytes[name]=tuple(checked(args.capture/item[k]['path'],item[k]['bytes'],item[k]['sha256']) for k in ('input','stdout'))
 before_affinity=sorted(os.sched_getaffinity(0));assert before_affinity
 selected_cpu=before_affinity[0]
 os.sched_setaffinity(0,{selected_cpu});assert sorted(os.sched_getaffinity(0))==[selected_cpu]
 blocks=[{'round':rnd,'case':CASES[(j+rnd)%len(CASES)],'order':['original','current','current','original']} for rnd in range(4) for j in range(4)]
 order=[(label,name,variant) for label in ('pre','post') for name in CASES for variant in ('original','current')]
 plan={'schema':'hepta.hia.reference-word-real-packet-plan.v1','source':before,'work_seconds':WORK,'cleanup_seconds':CLEANUP,
  'target_work_seconds':TARGET_WALL,'cold_budget_unchanged_seconds':[180,3],
  'native_semantic_controls':16,'ordinary_timed_calls':64,'mapped_control_order':order,'blocks':blocks,
  'cases':{n:{k:capture['cases'][n][k] for k in ('profile','phase','selection','input','stdout','argv')} for n in CASES},
  'images':{k:pin(v) for k,v in images.items()},'capture':pin(capture_raw),'construction':pin(construction_raw),'boundary':pin(boundary_raw),
  'mapping_observer':pin(observer_raw),'driver':pin(Path(__file__).read_bytes()),
  'all_elapsed_values_retained':True,'component_timing_does_not_grant_adoption':True,'whole_cold_qualified':False,'whole_delivery_qualified':False,
  'comparison':'same source behavior, fixed input/output bytes, argv/environment, resource limits and private CPU affinity; fixed ELF load base; ASLR not altered',
  'timing':'untraced fork/exec through wait4; mapped control time excluded from ABBA ratios and included in total component work',
  'aggregation':'four ABBA block ratios per case; report every value, median and geometric mean; no selected fastest trial',
  'host':{'hostname':platform.node(),'machine':platform.machine(),'cpu_model':next((x.split(':',1)[1].strip() for x in Path('/proc/cpuinfo').read_text().splitlines() if x.startswith('model name')),None),
          'original_affinity':before_affinity,'private_affinity':[selected_cpu],'python':sys.version},
  'python_image':pin(Path(sys.executable).resolve().read_bytes())}
 plan_raw=encoded(plan);write_new(args.output/'FROZEN-PLAN.json',plan_raw)
 report={'schema':'hepta.hia.reference-word-real-packet-observation.v1','status':'HOLD','source':before,'plan':pin(plan_raw),
  'mapped_controls':[],'timed_calls':[],'blocks':[],'whole_cold_qualified':False,'whole_delivery_qualified':False,'adoption_granted':False}
 def save():
  report['total_work_seconds']=time.monotonic()-started
  args.output.joinpath('REPORT.json').write_bytes(encoded(report))
 def mapped(label):
  for name in CASES:
   for variant in ('original','current'):
    assert time.monotonic()<deadline
    profile=capture['cases'][name]['profile'];key=variant+'-'+profile
    out=args.output/('mapped-'+label+'-'+name+'-'+variant)
    value=observer.one(out,image_paths[key],images[key],*case_bytes[name],['child'],None,deadline)
    assert value['passed'] and value['loaded_image_unchanged'] and value['child_reaped']
    report['mapped_controls'].append({'position':label,'case':name,'variant':variant,
     'report':dict(path=out.name+'/REPORT.json',**pin((out/'REPORT.json').read_bytes())),
     'instrumented_wall_seconds':value['instrumented_wall_seconds'],'complete_image_before_after_equal':True,'complete_original_output_equal':True})
    save()
    print(json.dumps({'event':'MAPPED_CONTROL','position':label,'case':name,'variant':variant,'passed':True}),flush=True)
 try:
  save();mapped('pre')
  for bi,block in enumerate(blocks):
   name=block['case'];profile=capture['cases'][name]['profile'];values=[]
   for within,variant in enumerate(block['order']):
    key=variant+'-'+profile
    out=args.output/('ordinary-%02d-%d-%s-%s'%(bi,within,name,variant))
    value=ordinary(out,image_paths[key],images[key],*case_bytes[name],deadline)
    assert value['passed'] and value['child_reaped']
    values.append(value['elapsed_ns'])
    report['timed_calls'].append({'block':bi,'round':block['round'],'case':name,'variant':variant,'within':within,
     'elapsed_ns':value['elapsed_ns'],'user_seconds':value['user_seconds'],'system_seconds':value['system_seconds'],
     'report':dict(path=out.name+'/REPORT.json',**pin((out/'REPORT.json').read_bytes()))})
    save()
   original=(values[0]+values[3])/2;current=(values[1]+values[2])/2
   result=dict(block,block=bi,elapsed_ns=values,original_mean_ns=original,current_mean_ns=current,speedup=original/current)
   report['blocks'].append(result);save();print(json.dumps({'event':'ABBA_BLOCK',**result}),flush=True)
  mapped('post')
  assert len(report['mapped_controls'])==16 and len(report['timed_calls'])==64 and len(report['blocks'])==16
  assert source_check(args.source,deadline)==before
  for name,image in images.items():assert image_paths[name].read_bytes()==image and identity(image_paths[name])==initial_ids[name]
  for name in CASES:
   for j,k in enumerate(('input','stdout')):assert (args.capture/capture['cases'][name][k]['path']).read_bytes()==case_bytes[name][j]
  try:extra=os.waitpid(-1,os.WNOHANG)
  except ChildProcessError:report['echild']=True
  else:raise AssertionError(('unexpected child after comparison',extra))
  report['per_case']={}
  for name in CASES:
   rows=[x for x in report['blocks'] if x['case']==name];ratios=[x['speedup'] for x in rows]
   report['per_case'][name]={'blocks':len(rows),'speedups':ratios,'median_speedup':statistics.median(ratios),
    'geometric_mean_speedup':math.exp(sum(math.log(x) for x in ratios)/len(ratios)),
    'original_ns_sum':sum(x['elapsed_ns'][0]+x['elapsed_ns'][3] for x in rows),
    'current_ns_sum':sum(x['elapsed_ns'][1]+x['elapsed_ns'][2] for x in rows)}
  report['status']='FINITE_NATIVE_SEMANTICS_PASS_TIMINGS_RECORDED';save()
  assert report['total_work_seconds']<=WORK
  print(json.dumps({'event':'TERMINAL','status':report['status'],'total_work_seconds':report['total_work_seconds'],'mapped_controls':16,'ordinary_calls':64,'per_case':report['per_case'],'whole_cold_qualified':False}),flush=True)
 except BaseException:
  report['error']=traceback.format_exc();save();raise
 finally:
  os.sched_setaffinity(0,set(before_affinity));report['affinity_restored']=sorted(os.sched_getaffinity(0))==before_affinity;save()
if __name__=='__main__':main()

