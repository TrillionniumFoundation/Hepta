"""Observe unchanged maintenance subprocess.run calls; no source writes or native qualification."""
import hashlib,inspect,json,os,subprocess,sys,time,traceback
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
ROOT=Path(sys.argv[1]);OUT=Path(sys.argv[2]);OUT.mkdir(mode=0o700)
require(ROOT.resolve(strict=True)==ROOT and not OUT.is_relative_to(ROOT),'observation paths')
sys.path.insert(0,str(ROOT))
refresh=load_module('fixed57_refresh_observer',ROOT/'tools/refresh_hia_derived.py')
source,source_pin=read(ROOT/'tools/refresh_hia_derived.py')
require(source_pin['sha256']=='2fc336fe2bef7562a4a66f8286c2033096410b2b0223e0b70a099de9842905a4','fixed refresh source differs')
planned=tuple(refresh.maintenance_commands())
require(len(planned)==110 and len(tuple(refresh.commands()))==100 and len(tuple(refresh.installation_commands()))==2 and len(tuple(refresh.construction_commands()))==8,'original maintenance domain')
put(OUT/'MAINTENANCE_COMMANDS.json',wire({'source':source_pin,'commands':[{'ordinal':i,'label':label,'arguments':list(args)} for i,(label,args) in enumerate(planned)]}))
original_subprocess=refresh.subprocess
original_run=original_subprocess.run
sequence=0;observations=[]
probe_sequence=0
def observed_dependency(*args,**kwargs):
 global probe_sequence
 index=probe_sequence;probe_sequence+=1
 require(len(args)==1 and set(kwargs)=={'cwd','env','stdin','stdout','stderr','timeout','check'},'original dependency-probe keyword domain')
 require(kwargs['stdin'] is subprocess.DEVNULL and kwargs['stdout'] is subprocess.PIPE and kwargs['stderr'] is subprocess.PIPE and kwargs['timeout']==10 and kwargs['check'] is False,'original dependency-probe options')
 folder=OUT/('dependency-%03d'%index);folder.mkdir(mode=0o700)
 entry=time.monotonic_ns()
 start={'kind':'original_dependency_probe','ordinal':index,'argv':args[0],
  'cwd':str(kwargs['cwd']) if kwargs['cwd'] is not None else None,'env':kwargs['env'],
  'timeout_seconds':10,'check':False,'stdin':'DEVNULL','stdout':'PIPE','stderr':'PIPE','call_entered_ns':entry}
 first=put(folder/'START.json',wire(start));began=time.monotonic_ns()
 try:result=original_run(*args,**kwargs)
 except BaseException:
  put(folder/'EXCEPTION.json',wire({'start':first,'error':traceback.format_exc(),'observed_ns':time.monotonic_ns()}))
  raise
 ended=time.monotonic_ns()
 require(type(result.stdout) is bytes and type(result.stderr) is bytes,'dependency byte streams')
 stdout=put(folder/'stdout.bin',result.stdout);stderr=put(folder/'stderr.bin',result.stderr)
 put(folder/'COMPLETE.json',wire({'start':first,'run_started_ns':began,'run_returned_ns':ended,
  'elapsed_ns':ended-began,'entry_persistence_ns':began-entry,'returncode':result.returncode,
  'stdout':stdout,'stderr':stderr,'return_object_unchanged':True}))
 return result
class SubprocessObserver:
 def __getattr__(self,name):return getattr(original_subprocess,name)
 def run(self,*args,**kwargs):
  global sequence
  frame=inspect.currentframe().f_back
  if frame.f_code is refresh.dependency_probe.__code__:return observed_dependency(*args,**kwargs)
  require(frame.f_code is refresh.run_stage.__code__,'unreviewed refresh subprocess call site')
  ordinal=sequence;require(ordinal<len(planned),'unexpected extra maintenance call')
  label,arguments=planned[ordinal]
  require(len(args)==1 and args[0]==[sys.executable,'-B',*arguments],'original argv differs')
  require(set(kwargs)=={'cwd','env','stdout','stderr','check'} and kwargs['stdout'] is subprocess.PIPE and kwargs['stderr'] is subprocess.PIPE and kwargs['check'] is False,'original subprocess.run keyword domain differs')
  stage=Path(kwargs['cwd']);require(kwargs['env']==refresh.author_environment(stage),'original author environment differs')
  sequence+=1
  folder=OUT/('%03d'%ordinal);folder.mkdir(mode=0o700)
  entry_ns=time.monotonic_ns()
  start={'ordinal':ordinal,'label':label,'arguments':list(arguments),'argv':args[0],
   'cwd':str(stage),'env':kwargs['env'],'call_entered_ns':entry_ns,
   'original_run_kwargs':{'stdout':'subprocess.PIPE','stderr':'subprocess.PIPE','check':False,'timeout_present':False},
   'scope':'durable wrapper-entry event, not independent proof of child spawn',
   'incomplete_stdout':None,'incomplete_stderr':None}
  start_ref=put(folder/'START.json',wire(start))
  run_started=time.monotonic_ns()
  try:result=original_run(*args,**kwargs)
  except BaseException:
   ended=time.monotonic_ns()
   put(folder/'EXCEPTION.json',wire({'ordinal':ordinal,'label':label,'start':start_ref,
    'run_started_ns':run_started,'exception_observed_ns':ended,'elapsed_ns':ended-run_started,
    'error':traceback.format_exc(),'original_stdout':None,'original_stderr':None}))
   raise
  ended=time.monotonic_ns()
  require(type(result.stdout) is bytes and type(result.stderr) is bytes,'original byte streams')
  stdout=put(folder/'stdout.bin',result.stdout);stderr=put(folder/'stderr.bin',result.stderr)
  completed={'ordinal':ordinal,'label':label,'start':start_ref,'run_started_ns':run_started,
   'run_returned_ns':ended,'elapsed_ns':ended-run_started,
   'entry_persistence_ns':run_started-entry_ns,'returncode':result.returncode,
   'stdout':stdout,'stderr':stderr,'arguments_unchanged':True,'return_object_unchanged':True}
  completed['persistence_started_ns']=time.monotonic_ns()
  put(folder/'COMPLETE.json',wire(completed))
  observations.append(completed)
  return result
refresh.subprocess=SubprocessObserver()
original_argv=sys.argv
sys.argv=[str(ROOT/'tools/refresh_hia_derived.py'),'--check','--report',str(OUT/'DERIVED.json')]
status=None
try:status=refresh.main()
finally:
 refresh.subprocess=original_subprocess;sys.argv=original_argv
 require(read(ROOT/'tools/refresh_hia_derived.py')[1]==source_pin,'refresh source changed')
 put(OUT/'OBSERVER_EXIT.json',wire({'maintenance_calls_entered':sequence,
  'maintenance_calls_returned':len(observations),'main_returncode':status,
  'source':source_pin,'source_file_modified':False,'runtime_proxy_restored':True,
  'mode':'original --check; maintenance command argv and order unchanged',
  'qualification_inherited':False}))
raise SystemExit(status if type(status) is int else 1)
