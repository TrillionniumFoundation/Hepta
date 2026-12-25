"""Explicit diagnostic wrapper; executes exact original worker via runpy, no worker edits."""
import cProfile,hashlib,json,os,resource,runpy,sys,time
from pathlib import Path
script,request,report,profile,usage=map(Path,sys.argv[1:])
def ru():
 a=resource.getrusage(resource.RUSAGE_SELF);b=resource.getrusage(resource.RUSAGE_CHILDREN)
 return {'self_user_seconds':a.ru_utime,'self_system_seconds':a.ru_stime,'child_user_seconds':b.ru_utime,'child_system_seconds':b.ru_stime}
before=ru();t0=time.monotonic_ns();p=cProfile.Profile()
sys.argv=[str(script),'--phase-request',str(request),'--output',str(report)]
try:
 p.enable();runpy.run_path(str(script),run_name='__main__')
finally:
 p.disable();wall=time.monotonic_ns()-t0;after=ru();p.dump_stats(str(profile))
 usage.write_text(json.dumps({'schema':'explicit-original-worker-cprofile-diagnostic.v1','worker_pid':os.getpid(),'original_script_sha256':hashlib.sha256(script.read_bytes()).hexdigest(),'request_sha256':hashlib.sha256(request.read_bytes()).hexdigest(),'wall_elapsed_ns':wall,'actual_process_resource_delta_seconds':{k:after[k]-before[k] for k in before},'profile_sha256':hashlib.sha256(profile.read_bytes()).hexdigest(),'profile_timer':'default wall; child CPU separately actual getrusage, instrumented diagnostic no native score'},sort_keys=True,indent=2)+'\n')
