import json,os,pathlib,subprocess,time,traceback
base=pathlib.Path('/home/qian-qi/hia-audit-96e358051fdd-runtime-campaign')
out=base/'runtime-C4-optimized-resource-observation-v1';out.mkdir(mode=0o700)
job='1a2568d5258-e37d-1d2b1';unit='hepta-runtime-job-'+job+'.service';nonce='be373af54ecc88296035dc1121b72e19'
report={'schema':'hia.audit.runtime.active-gate-resource-observation.v1','job':job,'unit':unit,'scope':'two bounded readonly resource observations of the already running gate; no source, interpreter, gate or system changes','atomic_snapshot':False,'requested_interval_seconds':3,'old_C4_comparable_live_resource_interval_available':False,'samples':[]}
def read(path,limit=32768):
 try:
  with pathlib.Path(path).open('rb') as f:b=f.read(limit+1)
  if len(b)>limit:raise ValueError('bounded metadata read exceeded')
  return {'text':b.decode('utf-8'),'bytes':len(b)}
 except BaseException as e:return {'error':type(e).__name__+': '+str(e)}
def ticks(pid):
 raw=pathlib.Path('/proc/%d/stat'%pid).read_text();parts=raw.rsplit(') ',1)[1].split()
 return {'start_ticks':int(parts[19]),'user_ticks':int(parts[11]),'system_ticks':int(parts[12])}
properties=['LoadState','ActiveState','SubState','Description','ExecMainPID','ControlGroup','CPUQuotaPerSecUSec','CPUQuotaPeriodUSec','CPUUsageNSec','CPUWeight','MemoryCurrent','MemoryPeak','MemoryMax','MemoryHigh','IOReadBytes','IOWriteBytes','TasksCurrent']
def sample():
 row={'started_unix_ns':time.time_ns(),'started_monotonic_ns':time.monotonic_ns()}
 p=subprocess.run(['systemctl','--user','show',unit,'--property='+','.join(properties)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=10)
 row['systemctl_exit_code']=p.returncode;row['systemctl_stderr']=p.stderr.decode(errors='replace')
 values=dict(line.split('=',1) for line in p.stdout.decode().splitlines() if '=' in line);row['systemd']=values
 if p.returncode!=0 or values.get('LoadState')!='loaded' or values.get('Description')!='Hepta Runtime job '+job+' '+nonce:
  row['identity_verified']=False;row['completed_unix_ns']=time.time_ns();return row
 pid=int(values['ExecMainPID']);before=ticks(pid);row['pid']=pid;row['process_before']=before;row['affinity']=sorted(os.sched_getaffinity(pid))
 raw=read('/proc/%d/cgroup'%pid);row['proc_cgroup']=raw;lines=raw.get('text','').splitlines()
 cgroups=[x.split(':',2)[2] for x in lines if x.startswith('0::')]
 if len(cgroups)!=1 or cgroups[0]!=values.get('ControlGroup'):raise ValueError('bound process and unit cgroup differ')
 current=pathlib.Path('/sys/fs/cgroup')/cgroups[0].lstrip('/')
 row['target_cgroup']={}
 for name in ['cpu.max','cpu.stat','cpu.weight','cpu.pressure','memory.current','memory.peak','memory.max','memory.high','memory.events','memory.events.local','memory.pressure','io.stat','io.pressure','pids.current','pids.max']:
  row['target_cgroup'][name]=read(current/name)
 row['ancestor_limits']=[]
 for ancestor in current.parents:
  if str(ancestor).startswith('/sys/fs/cgroup'):
   row['ancestor_limits'].append({'path':str(ancestor),**{name:read(ancestor/name) for name in ['cpu.max','cpu.stat','memory.max','memory.high','cpu.pressure','memory.pressure','io.pressure']}})
 row['host_pressure']={name:read('/proc/pressure/'+name) for name in ['cpu','memory','io']}
 row['host_loadavg']=read('/proc/loadavg')
 row['host_cpu_stat_first_line']=read('/proc/stat',1<<20).get('text','').splitlines()[:1]
 gate=base/'runtime-main-convergence-controls-C4-optimized-v1/RESULT.json'
 try:
  g=json.loads(gate.read_bytes());row['observed_gate_progress']={'status':g['status'],'active':g.get('active',{}).get('label'),'formal_phase_wall_seconds':g.get('original_historical_phase_wall_seconds'),'completed_commands':[{'label':x['label'],'passed':x.get('passed'),'wall_seconds':x.get('wall_seconds')} for x in g['commands']]}
 except BaseException as e:row['gate_progress_read_error']=type(e).__name__+': '+str(e)
 after=ticks(pid);row['process_after']=after;row['identity_verified']=after['start_ticks']==before['start_ticks']
 row['completed_unix_ns']=time.time_ns();row['completed_monotonic_ns']=time.monotonic_ns()
 return row
try:
 report['samples'].append(sample());time.sleep(3);report['samples'].append(sample())
 a,b=report['samples']
 report['same_bound_unit_and_process_observed']=bool(a.get('identity_verified') and b.get('identity_verified') and a.get('pid')==b.get('pid') and a['process_before']['start_ticks']==b['process_before']['start_ticks'] and a['systemd']['ControlGroup']==b['systemd']['ControlGroup'])
 if report['same_bound_unit_and_process_observed']:
  def counters(x,name):return {line.split()[0]:int(line.split()[1]) for line in x['target_cgroup'][name]['text'].splitlines()}
  ca,cb=counters(a,'cpu.stat'),counters(b,'cpu.stat')
  report['target_cpu_stat_delta']={k:cb[k]-ca[k] for k in ca if k in cb}
  report['sample_start_interval_seconds']=(b['started_monotonic_ns']-a['started_monotonic_ns'])/1e9
 report['status']='OBSERVED' if report['same_bound_unit_and_process_observed'] else 'UNIT_NO_LONGER_OBSERVABLE'
except BaseException as e:report['status']='OBSERVATION_INCOMPLETE';report['error']={'type':type(e).__name__,'message':str(e),'traceback':traceback.format_exc()}
report['causal_attribution_to_PGO_or_machine_configuration']=False
raw=(json.dumps(report,sort_keys=True,indent=2)+'\n').encode();(out/'OBSERVATION.json').write_bytes(raw)
import hashlib
print(json.dumps({'status':report['status'],'report':str(out/'OBSERVATION.json'),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'sample_start_interval_seconds':report.get('sample_start_interval_seconds'),'target_cpu_stat_delta':report.get('target_cpu_stat_delta')},sort_keys=True),flush=True)
