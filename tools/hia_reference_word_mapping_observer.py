"""Bounded ptrace instruction-pointer sampling of unchanged retained ELFs.

Diagnostic only: ptrace pauses alter execution time. No performance or cold
qualification is granted. Every target byte and complete output is checked.
"""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import bisect,ctypes,fcntl,json,os,platform,resource,signal,stat,struct,sys,time,traceback
ROOT=Path(__file__).resolve().parent
CAPTURE_SHA='316519a02b5a412af58a0c1f73346211062e7d2c6b06e80f9609af8e9979c141'
MAP_SHA='ad8fdc6607a033c6fc3826dff25914d7fb716bddd66083eb1d863f30fd0fa564'
WORK=120;CLEANUP=3;TARGET_WALL=20
PTRACE_TRACEME=0;PTRACE_CONT=7;PTRACE_GETREGS=12;PTRACE_SETOPTIONS=0x4200
OPTIONS=0x10|0x40|0x00100000
MAX_SAMPLES=50000
class Registers(ctypes.Structure):
 _fields_=[(name,ctypes.c_ulonglong) for name in
 ('r15','r14','r13','r12','rbp','rbx','r11','r10','r9','r8','rax','rcx','rdx','rsi',
  'rdi','orig_rax','rip','cs','eflags','rsp','ss','fs_base','gs_base','ds','es','fs','gs')]
LIBC=ctypes.CDLL(None,use_errno=True)
LIBC.ptrace.restype=ctypes.c_long
LIBC.ptrace.argtypes=(ctypes.c_uint,ctypes.c_uint,ctypes.c_void_p,ctypes.c_void_p)
def ptrace(request,pid,address=0,data=0):
 result=LIBC.ptrace(request,pid,ctypes.c_void_p(address),
                    ctypes.cast(data,ctypes.c_void_p) if not isinstance(data,int) else ctypes.c_void_p(data))
 if result==-1:
  error=ctypes.get_errno();raise OSError(error,os.strerror(error))
 return result
def pin(raw):return {'bytes':len(raw),'sha256':sha256(raw).hexdigest()}
def encoded(value):return (json.dumps(value,sort_keys=True,indent=2)+'\n').encode()
def write_new(path,raw,mode=0o400):
 with path.open('xb') as f:
  f.write(raw);f.flush();os.fsync(f.fileno())
 path.chmod(mode)
 assert path.read_bytes()==raw
def read_pinned(path,want):
 raw=path.read_bytes()
 assert pin(raw)=={k:want[k] for k in ('bytes','sha256')},str(path)
 return raw
def argv_payload(text):
 raw=bytes.fromhex(text);count,=struct.unpack_from('<Q',raw);at=8;args=[]
 assert 1<=count<=8
 for _ in range(count):
  n,=struct.unpack_from('<Q',raw,at);at+=8
  assert 1<=n<=4096 and at+n<=len(raw)
  value=raw[at:at+n];at+=n
  assert b'\0' not in value;args.append(value.decode('ascii'))
 assert at==len(raw) and args[0]=='child'
 return args
def stat_id(p):
 s=p.stat();return (s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def wait_event(pid,deadline):
 while True:
  got,status=os.waitpid(pid,os.WNOHANG)
  if got:return status
  if time.monotonic()>=deadline:raise TimeoutError('target work deadline')
  time.sleep(0.0002)
def memory_observation(pid,memfd,mapsfd,expected,exe_id):
 os.lseek(mapsfd,0,os.SEEK_SET);maps=os.read(mapsfd,65536).decode()
 assert len(maps)<65536
 selected=[]
 for line in maps.splitlines():
  fields=line.split(None,5);lo,hi=(int(x,16) for x in fields[0].split('-'))
  if lo<=4194304<hi:
   assert fields[1]=='r-xp' and int(fields[2],16)==0
   assert hi>=4194304+len(expected)
   selected.append({'start':lo,'end':hi,'permissions':fields[1],'file_offset':int(fields[2],16)})
 assert len(selected)==1
 loaded=os.pread(memfd,len(expected),4194304)
 assert loaded==expected,'complete mapped ELF bytes differ'
 # The descriptor was authorized and opened at the ptrace exec stop. It is
 # retained across the program's own original PR_SET_DUMPABLE(0) transition.
 return {'pid':pid,'complete_loaded_bytes':pin(loaded),'memory_equals_pinned_image':True,
         'mapping':selected[0],'executable_initial_identity':list(exe_id)}
def one(case_path,image_path,image,input_raw,wanted,argv,interval_us,global_deadline):
 case_path.mkdir(mode=0o700)
 image_id=stat_id(image_path)
 outfd=os.open(case_path/'stdout',os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 errfd=os.open(case_path/'stderr',os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 inputfd=os.memfd_create('hia-frozen-reference-profile',os.MFD_CLOEXEC|os.MFD_ALLOW_SEALING)
 assert os.write(inputfd,input_raw)==len(input_raw)
 os.lseek(inputfd,0,os.SEEK_SET)
 fcntl.fcntl(inputfd,fcntl.F_ADD_SEALS,15)
 assert fcntl.fcntl(inputfd,fcntl.F_GET_SEALS)==15
 start=time.monotonic();deadline=min(start+TARGET_WALL,global_deadline)
 pid=None;reaped=False;memfd=mapsfd=None;report={'interval_us':interval_us,'samples':[],
  'performance_measurement':False,'stdin_seals':15,'argv':argv,
  'target_limits':{'cpu_seconds':10,'address_bytes':268435456,'stack_bytes':8388608,
                   'core_bytes':0,'output_file_bytes':8388608,'work_seconds':TARGET_WALL,
                   'cleanup_seconds':CLEANUP},'events':[]}
 try:
  pid=os.fork()
  if pid==0:
   try:
    resource.setrlimit(resource.RLIMIT_CPU,(10,10))
    resource.setrlimit(resource.RLIMIT_AS,(268435456,268435456))
    resource.setrlimit(resource.RLIMIT_STACK,(8388608,8388608))
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    resource.setrlimit(resource.RLIMIT_FSIZE,(8388608,8388608))
    limits={str(k):list(resource.getrlimit(k)) for k in
            (resource.RLIMIT_CPU,resource.RLIMIT_AS,resource.RLIMIT_STACK,resource.RLIMIT_CORE,resource.RLIMIT_FSIZE)}
    with (case_path/'limits.json').open('x') as f:f.write(json.dumps(limits,sort_keys=True)+'\n')
    os.dup2(inputfd,0);os.dup2(outfd,1);os.dup2(errfd,2)
    os.closerange(3,1024)
    ptrace(PTRACE_TRACEME,0)
    os.kill(os.getpid(),signal.SIGSTOP)
    os.execve(str(image_path),argv,{'PATH':'','LANG':'C','LC_ALL':'C','TZ':'UTC'})
   except BaseException:
    os.write(2,traceback.format_exc().encode());os._exit(125)
  os.close(inputfd);inputfd=None;os.close(outfd);outfd=None;os.close(errfd);errfd=None
  status=wait_event(pid,deadline)
  assert os.WIFSTOPPED(status) and os.WSTOPSIG(status)==signal.SIGSTOP
  ptrace(PTRACE_SETOPTIONS,pid,data=OPTIONS);ptrace(PTRACE_CONT,pid)
  status=wait_event(pid,deadline)
  assert os.WIFSTOPPED(status) and os.WSTOPSIG(status)==signal.SIGTRAP and status>>16==4,('missing exec stop',status)
  executable=Path('/proc/%d/exe'%pid);exe=executable.stat()
  assert (exe.st_dev,exe.st_ino)==image_id[:2] and exe.st_size==len(image)
  memfd=os.open('/proc/%d/mem'%pid,os.O_RDONLY)
  mapsfd=os.open('/proc/%d/maps'%pid,os.O_RDONLY)
  report['before']=memory_observation(pid,memfd,mapsfd,image,(exe.st_dev,exe.st_ino))
  ptrace(PTRACE_CONT,pid)
  tick=time.monotonic()+(interval_us/1000000 if interval_us else 0)
  requested_stop=False
  while True:
   got,status=os.waitpid(pid,os.WNOHANG)
   if not got:
    now=time.monotonic()
    if now>=deadline:raise TimeoutError('target work deadline')
    if interval_us and not requested_stop and now>=tick:
     os.kill(pid,signal.SIGSTOP);requested_stop=True
    time.sleep(0.0002)
    continue
   if os.WIFEXITED(status) or os.WIFSIGNALED(status):
    reaped=True
    report['terminal_wait_status']=status
    report['returncode']=os.waitstatus_to_exitcode(status)
    break
   assert os.WIFSTOPPED(status),status
   sig=os.WSTOPSIG(status);event=status>>16
   if event==6:
    report['after']=memory_observation(pid,memfd,mapsfd,image,(exe.st_dev,exe.st_ino))
    report['events'].append({'kind':'ptrace-exit','signal':sig})
    ptrace(PTRACE_CONT,pid);requested_stop=False
    continue
   if sig==signal.SIGSTOP and requested_stop:
    regs=Registers();ptrace(PTRACE_GETREGS,pid,data=ctypes.byref(regs))
    assert len(report['samples'])<MAX_SAMPLES
    report['samples'].append({'offset':int(regs.rip)-4194304,'rsp':int(regs.rsp),'rbp':int(regs.rbp)})
    ptrace(PTRACE_CONT,pid);requested_stop=False
    tick=time.monotonic()+interval_us/1000000
   else:
    report['events'].append({'kind':'other-signal','signal':sig,'event':event})
    ptrace(PTRACE_CONT,pid,data=sig)
  assert report['returncode']==0,report['returncode']
  assert 'after' in report and len(report['events'])==1,report['events']
  for name in ('stdout','stderr'):
   with (case_path/name).open('rb') as f:os.fsync(f.fileno())
  stdout=(case_path/'stdout').read_bytes();stderr=(case_path/'stderr').read_bytes()
  assert stdout==wanted and stderr==b'','complete original native output differs'
  report['stdout']=pin(stdout);report['stderr']=pin(stderr)
  report['complete_original_output_equal']=True
  report['loaded_image_unchanged']=report['before']['complete_loaded_bytes']==report['after']['complete_loaded_bytes']==pin(image)
  assert stat_id(image_path)==image_id and image_path.read_bytes()==image
  report['source_image_unchanged']=True
  actual_limits=json.loads((case_path/'limits.json').read_bytes())
  expected_limits={str(resource.RLIMIT_CPU):[10,10],str(resource.RLIMIT_AS):[268435456,268435456],
                   str(resource.RLIMIT_STACK):[8388608,8388608],str(resource.RLIMIT_CORE):[0,0],
                   str(resource.RLIMIT_FSIZE):[8388608,8388608]}
  assert actual_limits==expected_limits,actual_limits
  report['actual_target_limits_verified']=actual_limits
  report['sampled']=interval_us is not None
  if interval_us:assert report['samples'],'no sampled instruction pointers'
  report['child_reaped']=True;report['passed']=True
 except BaseException:
  report['error']=traceback.format_exc()
  raise
 finally:
  if pid and not reaped:
   cleanup_start=time.monotonic()
   try:os.kill(pid,signal.SIGKILL)
   except ProcessLookupError:pass
   while time.monotonic()-cleanup_start<CLEANUP:
    try:got,status=os.waitpid(pid,os.WNOHANG)
    except ChildProcessError:reaped=True;break
    if got:
     if os.WIFEXITED(status) or os.WIFSIGNALED(status):
      reaped=True;report['cleanup_wait_status']=status;break
     if os.WIFSTOPPED(status):
      try:ptrace(PTRACE_CONT,pid,data=signal.SIGKILL)
      except OSError:pass
    time.sleep(0.001)
   report['cleanup_seconds']=time.monotonic()-cleanup_start
  for fd in (inputfd,outfd,errfd,memfd,mapsfd):
   if fd is not None:
    try:os.close(fd)
    except OSError:pass
  report['child_reaped']=reaped
  report['instrumented_wall_seconds']=time.monotonic()-start
  write_new(case_path/'REPORT.json',encoded(report))
 return report
def main():
 assert platform.machine()=='x86_64' and ctypes.sizeof(Registers)==216
 capture_raw=(ROOT/'CAPTURE.json').read_bytes();mapping_raw=(ROOT/'FUNCTION-MAP.json').read_bytes()
 assert sha256(capture_raw).hexdigest()==CAPTURE_SHA and sha256(mapping_raw).hexdigest()==MAP_SHA
 capture=json.loads(capture_raw);mapping=json.loads(mapping_raw)
 output=ROOT/'profile-v1';output.mkdir(mode=0o700,exist_ok=False)
 order=[(case,image,interval) for case,image in
        (('assembly-selfhost','qualification_assembly'),('vm30-base','vm_30m'))
        for interval in (None,1000,1700)]
 plan={'schema':'hepta.hia.native-reference-profile-plan.v1','qualification':False,
  'performance_measurement':False,'sample_registers':['RIP','RSP','RBP'],'writes_registers':False,
  'sampling_method':'PTRACE_TRACEME, exact exec/exit mapping checks, periodic SIGSTOP/GETREGS/CONT',
  'ptrace_options':['TRACEEXEC','TRACEEXIT','EXITKILL'],'complete_original_outputs_required':True,
  'work_seconds':WORK,'cleanup_seconds':CLEANUP,'target_work_seconds':TARGET_WALL,
  'limits':{'cpu_seconds':10,'address_bytes':268435456,'stack_bytes':8388608,'core_bytes':0},
  'order':order,'capture':pin(capture_raw),'function_map':pin(mapping_raw),
  'driver':pin(Path(__file__).read_bytes()),'python':{'version':sys.version,'image':pin(Path(sys.executable).resolve().read_bytes())},
  'host':{'machine':platform.machine(),'hostname':platform.node(),'affinity':sorted(os.sched_getaffinity(0))}}
 write_new(output/'FROZEN-PLAN.json',encoded(plan))
 started=time.monotonic();deadline=started+WORK
 report={'schema':'hepta.hia.native-reference-instruction-profile.v1','qualification':False,
  'performance_measurement':False,'status':'HOLD','plan':pin(encoded(plan)),'calls':[],'histograms':{}}
 def save():
  report['elapsed_seconds']=time.monotonic()-started
  (output/'REPORT.json').write_bytes(encoded(report))
 try:
  for index,(case,image_name,interval) in enumerate(order):
   assert deadline-time.monotonic()>=TARGET_WALL,'insufficient remaining original diagnostic work budget'
   item=capture['cases'][case];image_meta=capture['images'][image_name]
   image_path=ROOT/image_meta['path'];image=read_pinned(image_path,image_meta)
   source=read_pinned(ROOT/item['input']['path'],item['input'])
   wanted=read_pinned(ROOT/item['stdout']['path'],item['stdout'])
   functions=mapping['images'][image_name]['functions'];starts=[f['start'] for f in functions]
   assert starts==sorted(set(starts))
   case_path=output/('call-%02d'%index)
   result=one(case_path,image_path,image,source,wanted,argv_payload(item['native_argv_payload_hex']),interval,deadline)
   counts=Counter();outside=0
   for sample in result['samples']:
    offset=sample['offset'];position=bisect.bisect_right(starts,offset)-1
    if position>=0 and offset<functions[position]['end']:
     fn=functions[position];key=(fn['section'],fn['function'],fn['semantic_name'])
    else:
     outside+=1;key=('<transport-or-outside>','<none>','<none>')
    counts[key]+=1
   histogram=[dict(section=k[0],function=k[1],semantic_name=k[2],samples=n) for k,n in counts.most_common()]
   raw=(case_path/'REPORT.json').read_bytes()
   row={'case':case,'image':image_name,'index':index,'interval_us':interval,'report':dict(path=str(case_path/'REPORT.json'),**pin(raw)),
        'passed':True,'samples':len(result['samples']),'outside_source_functions':outside,'histogram':histogram}
   report['calls'].append(row);save()
   print(json.dumps({'event':'CALL','case':case,'index':index,'interval_us':interval,
                    'samples':row['samples'],'top':histogram[:6],'complete_output_equal':True}),flush=True)
  for image_name in ('qualification_assembly','vm_30m'):
   counts=Counter()
   for row in report['calls']:
    if row['image']==image_name:
     for h in row['histogram']:counts[(h['section'],h['function'],h['semantic_name'])]+=h['samples']
   total=sum(counts.values());assert total>0
   report['histograms'][image_name]=[dict(section=k[0],function=k[1],semantic_name=k[2],samples=n,fraction=n/total) for k,n in counts.most_common()]
  for image_name in ('qualification_assembly','vm_30m'):
   read_pinned(ROOT/capture['images'][image_name]['path'],capture['images'][image_name])
  report['status']='INSTRUMENTED_DIAGNOSTIC_COMPLETE';save()
  print(json.dumps({'event':'TERMINAL','status':report['status'],'calls':len(report['calls']),
   'report':pin((output/'REPORT.json').read_bytes()),
   'histograms':{k:v[:12] for k,v in report['histograms'].items()}}),flush=True)
 except BaseException:
  report['error']=traceback.format_exc();save();raise
if __name__=='__main__':main()
