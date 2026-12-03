#!/usr/bin/env python3
"""Compare four frozen original frontend requests on complete native ELF images.

Sixteen independent mapped controls bracket 64 ordinary ABBA calls.  This
finite component observation never grants whole-cold or release adoption.
All work, including CLI/source checks, is bounded by 240 seconds plus the
original 3-second cleanup.  The original cold campaign remains 180+3.
"""
from pathlib import Path
from hashlib import sha256
import argparse,ctypes,fcntl,importlib.util,json,math,os,platform,resource,signal,statistics,struct,subprocess,sys,time,traceback
HEAD='1a2a8ebdeebcafb78d307c1a484fec11265f2fda'
TREE='337bbc1fe80db852d1c1021d2176f846b2eb4308'
MAPPING_SHA='3561c083c4376fb39c329514a9fc540ed1ff86b8c64b229dcd95afdd77307917'
CAPTURE_SHA='6e0d1590beb2b94453b7054dda357a815f794da0e1bac85c66db2e1d1c06a11e'
CONSTRUCTION_SHA='a428ecaa1ab02422fa2cd8e0384fdc5c892a2b9c9a33995c742df0eb27d13227'
BOUNDARY_SHA='31f6963ef9888b27fa8005cd550f8ca0345bd724d6951aff0b3bc0b43b7d29c8'
SOURCE_PINS={'examples/hia_bootstrap/core_cli/assembly_driver.hepta': (16408, '675de3ce41fe43831729967028dd038e9a786e40fbb29010f12930bb25336d37'), 'examples/hia_bootstrap/core_edit/publication_policy.hepta': (90735, 'bbe10409699e464d715a34fa72dacbfdad17a197ce252aa1c700ae5818a6e97a'), 'examples/hia_bootstrap/evaluate_reference_wire_filter_packer.hepta': (14285, '38a33454644032d243dc8da137df18a49f6b9821f4f977f981754f7ab708e260'), 'examples/hia_bootstrap/seed_backend_assembly_packer.hepta': (89298, '1c1778a4cd056ace57a64edf0adda5097be916493f7cdcda8b5ebed57e1e1a67'), 'examples/hia_bootstrap/seed_backend_filter_packer.hepta': (14278, 'f41a8c261e8e0fee158b7c932745249f64a9190cba8f00eb2266ace0259c2633'), 'examples/hia_bootstrap/seed_cold_bulk_word_backend.hepta': (177218, '33732eea6047b6a6289dc9d9f8cd4844036fc18206c9ae85967b50eab6e6b4f5'), 'examples/hia_bootstrap/seed_front_bulk/core_admission.hepta': (464026, '68ea794f201e19ca118536085fe4261323fce1fd79783bd3a71a4eed39b1018c'), 'examples/hia_bootstrap/seed_front_bulk/core_cli/assembly_diagnostic_report.hepta': (469826, '8da5bc03bd12734a0f8ac7ff8f848d799671583ad5ee36e6f5853dd15edbd053'), 'examples/hia_bootstrap/seed_front_bulk/core_cli/assembly_pretty.hepta': (31483, '18b740c1ea8c6ffd116a910cc34cf835b952047072c3229249c8b491e668c87c'), 'examples/hia_bootstrap/seed_front_bulk/core_cli/assembly_syntax_diagnostics.hepta': (195928, '36b285949cac641241bc53896cadb8c98a01a796a3c0e2e95525536af7fa455a'), 'examples/hia_bootstrap/seed_front_bulk/core_edit/publication_frontend.hepta': (396575, 'bac4519e226b30d4fee07cbfc41a8aa7664e08274274b34fc91d8463892bfd22'), 'examples/hia_bootstrap/seed_front_bulk/core_edit/publication_import.hepta': (284529, '0db797f4762aaebce6bac0f47b1d36e0a4584f2b5a7959a0026ad101da7d7e05'), 'examples/hia_bootstrap/seed_front_bulk/evaluate_reference_wire.hepta': (339632, '65fb1fb024c670a3c9ace9d00bc384f0fa9427f71c61851fd1a28a93405cd8d8'), 'examples/hia_bootstrap/seed_front_bulk/json_canonical.hepta': (113768, '531e090f776f9b39a722fe64269e947672f334c0a20efeff217ae3b4fa83439d'), 'examples/hia_bootstrap/seed_front_inline_reads/core_admission.hepta': (479861, 'de638324ab3c82c237d2b5318ff18df5c35e3760fb11aa7efa53cfd79006f49e'), 'examples/hia_bootstrap/seed_front_inline_reads/core_cli/assembly_diagnostic_report.hepta': (474828, 'fcc608bd8da5f4f7a04ee090924656c913965a8f44b982697fa5f2dc75b9e788'), 'examples/hia_bootstrap/seed_front_inline_reads/core_cli/assembly_pretty.hepta': (34189, 'b4467a69daa82d29f689931a0915b104b72f90849fa24f675dbaf051894e9ae1'), 'examples/hia_bootstrap/seed_front_inline_reads/core_cli/assembly_syntax_diagnostics.hepta': (208628, '36fa8e79b4d42b2801491719767fb10f0f4d82733bd0416cba5090cd8e5b55e5'), 'examples/hia_bootstrap/seed_front_inline_reads/core_edit/publication_frontend.hepta': (406805, 'f60d6d47c32a16c646a1521aa26ab4428718de97140a2bd67bf47f089a883c7a'), 'examples/hia_bootstrap/seed_front_inline_reads/core_edit/publication_import.hepta': (294194, '5e410e1e1377647be90e5fc251ea9221bb397b0efe29cadf1834f6124bb8da51'), 'examples/hia_bootstrap/seed_front_inline_reads/evaluate_reference_wire.hepta': (359552, 'e188b4a29e90513a8485d5b965b502c3df69779a334a89ad938ecfa507b660ac'), 'examples/hia_bootstrap/seed_front_inline_reads/json_canonical.hepta': (119514, '5092cef51b623ee43556e0788d6fbb76c2075422f377e7c3a7c104fdb93a2015'), 'tools/build_hia_front_inline_reads_native.py': (11588, 'fd2d4d60c006ad5d33b7cde4836d2383f3ac965a4388f4086fd220da41c7de38'), 'tools/generate_hia_front_inline_reads.py': (1696, '3afc5bf329474dc49eca93605ac2c6d7144f518713b9ee1487d4dc23511deffc'), 'tools/generate_hia_seed_front_bulk.py': (9649, '3b1508a996d5ba81e8f25ae0639d8743dfa2c206a8419ff96cd7e0e01e56c8c0'), 'tools/generate_hia_worker_config_json.py': (30768, 'df8cac19b22a667f7fe34adc9bdb0e3036465debf350ca861908b9fa17da16f5'), 'tools/hia_front_inline_reads.py': (10522, '5ccee1a0062f7d508d0c5da4e06f95100f1ced4bd7a9c59c94adf4291e51a412'), 'tools/hia_native_seed_test_support.py': (3887, 'de616fcd3f1a8b2b1fabb0deb0bbae41b5262e9600eb58f590c93e8903a49359'), 'tools/hia_seed_front_hot.py': (14016, 'b6061166cb8e3ee061a1b9fb86a4adf85b7af48a9e6f6a454761ba1730dfef91')}
IMAGES={'current-assembly': (1175318, '6f84f559510aeb55096dc2ffb72f36dbfb4ffa68801dff2e399e188aff2f528f'), 'current-projector': (198748, '665594af87440092a9121724e42e74458c0d73d2fa3c1e6962adacffed11c209'), 'original-assembly': (1172649, '0f1533c963f8a71840ab0afc8e3182c6ac682d221d5c5509404d147b861c8ae0'), 'original-projector': (194621, 'e574dbb1d589aa77da81c61588917281389539e3d6fdbce7488d85abd3e7a059')}
CASES=('assembly-capacity','assembly-core','projector-capacity','projector-exports')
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
def ordinary(out,image_path,image,request,wanted,argv,deadline):
 out.mkdir(mode=0o700)
 image_id=identity(image_path)
 inputfd=os.memfd_create('hia-frozen-frontend-profile',os.MFD_CLOEXEC|os.MFD_ALLOW_SEALING)
 assert os.write(inputfd,request)==len(request);os.lseek(inputfd,0,os.SEEK_SET)
 fcntl.fcntl(inputfd,fcntl.F_ADD_SEALS,15);assert fcntl.fcntl(inputfd,fcntl.F_GET_SEALS)==15
 outfd=os.open(out/'stdout',os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 errfd=os.open(out/'stderr',os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 pid=None;reaped=False
 report={'instrumented':False,'argv':argv,'environment':ENV,'stdin_seals':15,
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
    os.execve(str(image_path),argv,ENV)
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
 assert construction['passed'] and construction['native_calls']==92 and construction['source']=={'head':HEAD,'tree':TREE}
 assert boundary['passed'] and boundary['native_calls']==4756 and boundary['source']=={'head':HEAD,'tree':TREE}
 assert set(capture['cases'])==set(CASES) and capture['native_calls_executed']==0
 observer_raw=args.mapping_observer.read_bytes();assert sha256(observer_raw).hexdigest()==MAPPING_SHA
 spec=importlib.util.spec_from_file_location('frozen_mapping_observer',args.mapping_observer)
 observer=importlib.util.module_from_spec(spec);spec.loader.exec_module(observer)
 assert observer.TARGET_WALL==TARGET_WALL and observer.CLEANUP==CLEANUP and ctypes.sizeof(observer.Registers)==216
 images={};image_paths={};case_bytes={};initial_ids={}
 for name,(size,digest) in IMAGES.items():
  path=args.products/'products'/(name+'.elf');raw=checked(path,size,digest)
  assert raw[:6]==b'\x7fELF\x02\x01' and struct.unpack_from('<HH',raw,16)==(2,62)
  assert construction['products'][name+'.elf']==pin(raw)
  images[name]=raw;image_paths[name]=path;initial_ids[name]=identity(path)
 for name in CASES:
  item=capture['cases'][name];assert item['argv']==(['child','--agent-compact'] if item['role']=='assembly' else ['child'])
  case_bytes[name]=tuple(checked(args.capture/item[k]['path'],item[k]['bytes'],item[k]['sha256']) for k in ('input','stdout'))
 before_affinity=sorted(os.sched_getaffinity(0));assert before_affinity
 selected_cpu=before_affinity[0]
 os.sched_setaffinity(0,{selected_cpu});assert sorted(os.sched_getaffinity(0))==[selected_cpu]
 blocks=[{'round':rnd,'case':CASES[(j+rnd)%len(CASES)],'order':['original','current','current','original']} for rnd in range(4) for j in range(4)]
 order=[(label,name,variant) for label in ('pre','post') for name in CASES for variant in ('original','current')]
 plan={'schema':'hepta.hia.frontend-inline-real-packet-plan.v1','source':before,'work_seconds':WORK,'cleanup_seconds':CLEANUP,
  'target_work_seconds':TARGET_WALL,'cold_budget_unchanged_seconds':[180,3],
  'native_semantic_controls':16,'ordinary_timed_calls':64,'mapped_control_order':order,'blocks':blocks,
  'cases':{n:{k:capture['cases'][n][k] for k in ('role','phase','selection','input','stdout','argv')} for n in CASES},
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
 report={'schema':'hepta.hia.frontend-inline-real-packet-observation.v1','status':'HOLD','source':before,'plan':pin(plan_raw),
  'mapped_controls':[],'timed_calls':[],'blocks':[],'whole_cold_qualified':False,'whole_delivery_qualified':False,'adoption_granted':False}
 def save():
  report['total_work_seconds']=time.monotonic()-started
  args.output.joinpath('REPORT.json').write_bytes(encoded(report))
 def mapped(label):
  for name in CASES:
   for variant in ('original','current'):
    assert time.monotonic()<deadline
    profile=capture['cases'][name]['role'];key=variant+'-'+profile
    out=args.output/('mapped-'+label+'-'+name+'-'+variant)
    value=observer.one(out,image_paths[key],images[key],*case_bytes[name],capture['cases'][name]['argv'],None,deadline)
    assert value['passed'] and value['loaded_image_unchanged'] and value['child_reaped']
    report['mapped_controls'].append({'position':label,'case':name,'variant':variant,
     'report':dict(path=out.name+'/REPORT.json',**pin((out/'REPORT.json').read_bytes())),
     'instrumented_wall_seconds':value['instrumented_wall_seconds'],'complete_image_before_after_equal':True,'complete_original_output_equal':True})
    save()
    print(json.dumps({'event':'MAPPED_CONTROL','position':label,'case':name,'variant':variant,'passed':True}),flush=True)
 try:
  save();mapped('pre')
  for bi,block in enumerate(blocks):
   name=block['case'];profile=capture['cases'][name]['role'];values=[]
   for within,variant in enumerate(block['order']):
    key=variant+'-'+profile
    out=args.output/('ordinary-%02d-%d-%s-%s'%(bi,within,name,variant))
    value=ordinary(out,image_paths[key],images[key],*case_bytes[name],capture['cases'][name]['argv'],deadline)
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

