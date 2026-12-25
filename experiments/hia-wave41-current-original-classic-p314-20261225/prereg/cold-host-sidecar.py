"""Sparse outside-owner cold timing diagnostics; never changes host knobs or gates."""
import argparse,json,os,pathlib,platform,time
from datetime import datetime,timezone
p=argparse.ArgumentParser()
p.add_argument('--label',choices=['before','after'],required=True)
p.add_argument('--source-tree',required=True)
p.add_argument('--output-parent',type=pathlib.Path,required=True)
p.add_argument('--out',type=pathlib.Path,required=True);a=p.parse_args()
def read(q):
 try:
  return pathlib.Path(q).read_text()[:16384].strip()
 except (OSError,UnicodeError) as e:
  return {'unavailable':type(e).__name__}
cg=read('/proc/self/cgroup')
# Only use the actual current process's unified cgroup; no traversal outside cgroup fs.
root=pathlib.Path('/sys/fs/cgroup').resolve()
cgpath=root
if isinstance(cg,str):
 for line in cg.splitlines():
  if line.startswith('0::'):
   tail=line.split(':',2)[2].lstrip('/')
   q=(root/tail).resolve()
   if q.is_relative_to(root) and q.is_dir():cgpath=q
   break
def files(base,names):return {n:read(base/n) for n in names}
cpuinfo=read('/proc/cpuinfo')
models=sorted(set(x.split(':',1)[1].strip() for x in cpuinfo.splitlines() if x.startswith('model name') and ':' in x)) if isinstance(cpuinfo,str) else cpuinfo
stat=read('/proc/stat')
if isinstance(stat,str):stat=next((x for x in stat.splitlines() if x.startswith('cpu ')),None)
space=os.statvfs(a.output_parent)
j={'schema':'hepta.hia.original-cold-host-sidecar.v1','label':a.label,'source_tree':a.source_tree,'utc':datetime.now(timezone.utc).isoformat(),'monotonic_ns':time.monotonic_ns(),'boot_id':read('/proc/sys/kernel/random/boot_id'),'kernel':platform.release(),'machine':platform.machine(),'process_affinity_count':len(os.sched_getaffinity(0)) if hasattr(os,'sched_getaffinity') else None,'cpu_models_observed':models,'host_cpu_aggregate':stat,'loadavg':read('/proc/loadavg'),'host_pressure':files(pathlib.Path('/proc/pressure'),['cpu','io','memory']),'process_cgroup_report':cg,'cgroup_pressure_and_quota':files(cgpath,['cpu.max','cpu.stat','cpu.pressure','cpuset.cpus.effective','memory.current','memory.max','memory.events','memory.pressure','io.pressure','io.stat']),'output_free_bytes':space.f_bavail*space.f_frsize,'output_free_inodes':space.f_favail,'original_owner_seconds':180,'original_cleanup_seconds':3,'inside_timed_owner':False,'host_knobs_changed':False,'performance_or_causality_claim':False}
a.out.write_text(json.dumps(j,indent=2,sort_keys=True)+'\n')
print(json.dumps({'label':a.label,'source_tree':a.source_tree,'boot_id':j['boot_id'],'affinity':j['process_affinity_count'],'cpu_max':j['cgroup_pressure_and_quota']['cpu.max'],'free_bytes':j['output_free_bytes'],'readout_only':True},sort_keys=True))
