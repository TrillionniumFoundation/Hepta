"""Pure original exec/resources aggregation. No product execution."""
import collections,hashlib,json,pathlib,re
R=pathlib.Path('/tmp/native-da664-resource-read-v1')
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
p=json.loads((R/'PID_ROWS.json').read_bytes());prefix=json.loads((R/'PHASE_PREFIX_MAP.json').read_bytes());d=json.loads((R/'EXEC_DECOMPOSITION.json').read_bytes())
def role(v):return v['execs'][0]['role']
def cpu(vs):
 rows=[x for v in vs for x in v.get('sigchld',[])]
 return {'observed_processes':len(vs),'processes_with_sigchld_cpu_record':sum(bool(v.get('sigchld')) for v in vs),'user_ticks':sum(x['utime_ticks'] for x in rows),'system_ticks':sum(x['stime_ticks'] for x in rows),'missing_cpu_pids':[v['pid'] for v in vs if not v.get('sigchld')]}
phase=[];all_owners=set();all_leaves=set()
for row in prefix['rows']:
 pid=row['phase_driver_pid'];driver=p[str(pid)];assert 'execveat(3,' in driver['execs'][0]['raw']
 owners=[v for v in p.values() if role(v)=='hia-cold-child' and any(x['parent']==pid for x in v.get('sigchld',[]))]
 owner_ids={v['pid'] for v in owners};leaves=[v for v in p.values() if role(v)=='child' and any(x['parent'] in owner_ids for x in v.get('sigchld',[]))]
 leaf_ids={v['pid'] for v in leaves};assert row['first_target_pid'] in leaf_ids
 assert not owner_ids&all_owners and not leaf_ids&all_leaves;all_owners|=owner_ids;all_leaves|=leaf_ids
 top=sorted(leaves,key=lambda v:sum(x['utime_ticks']+x['stime_ticks'] for x in v.get('sigchld',[])),reverse=True)[:3]
 phase.append({'phase':row['phase'],'driver_pid':pid,'driver':cpu([driver]),'subprocess_owners':cpu(owners),'target_execs':cpu(leaves),'target_exit_codes':dict(collections.Counter(str(v['termination']['exit_code']) for v in leaves)),'target_signals':dict(collections.Counter(str(v['termination']['signal']) for v in leaves)),'top_target_cpu_records':[{'pid':v['pid'],'exec':v['execs'][0],'sigchld':v.get('sigchld',[])} for v in top]})
assert len(all_owners)==11925 and len(all_leaves)==11923
masters=[]
for key,marker in [('phase_drivers','execveat(3,'),('phase_archivers','execveat(4,'),('master','execveat(7,')]:
 vs=[v for v in d['master_processes'] if marker in v['execs'][0]['raw']];masters.append({'role_from_this_run_fd':key,**cpu(vs)})

def stat(s):return {x.split()[0]:int(x.split()[1]) for x in s.splitlines()}
def pressure(s):
 return {x.split()[0]:{kv.split('=')[0]:float(kv.split('=')[1]) if '.' in kv else int(kv.split('=')[1]) for kv in x.split()[1:]} for x in s.splitlines()}
rows=[json.loads(x) for x in (R/'full-cold.resources.jsonl').read_text().splitlines()]
inside=[x for x in rows if 151282414824<=x['monotonic_ns']<=331282414824 and 'child_cgroup_counters' in x]
a,b=inside[0],inside[-1];sa=stat(a['child_cgroup_counters']['cpu.stat']);sb=stat(b['child_cgroup_counters']['cpu.stat'])
sample={'sample_rows':len(rows),'inside_original_deadline_rows':len(inside),'original_deadline_interval_ns':[151282414824,331282414824],'inner_sample_interval_ns':[a['monotonic_ns'],b['monotonic_ns']],'sample_seconds':(b['monotonic_ns']-a['monotonic_ns'])/1e9,'cgroup_name':a['child_cgroup'],'cpu_counter_delta':{k:sb[k]-v for k,v in sa.items()},'cpu_max_values':sorted({x['child_cgroup_counters']['cpu.max'] for x in inside}),'memory_available_kb_min':min(int(x['memory']['MemAvailable'].split()[0]) for x in inside),'storage_available_bytes_min':min(v['available_bytes'] for x in inside for v in x['storage'].values() if 'available_bytes'in v),'pressure':{}}
for kind in ['cpu','io','memory']:
 pa=pressure(a['child_cgroup_counters'][kind+'.pressure']);pb=pressure(b['child_cgroup_counters'][kind+'.pressure'])
 sample['pressure'][kind]={'total_usec_delta':{k:pb[k]['total']-pa[k]['total'] for k in pa},'max_avg10':{k:max(pressure(x['child_cgroup_counters'][kind+'.pressure'])[k]['avg10'] for x in inside) for k in pa}}
trace=(R/'full-cold.exec.trace').read_text()
cal=re.findall(r'si_(?:u|s)time=(\d+) /\* ([\d.]+) s \*/',trace)
assert cal and all(abs(int(t)/100-float(s))<1e-7 for t,s in cal)
result={'schema':'hepta.original-failed-cold-process-cost-readback.v1','run_id':49550659308,'source':'da664843dc2673e731a3d3cc0086ca8d3741c4e8','inputs':{n:pin((R/n).read_bytes()) for n in ['full-cold.exec.trace','full-cold.resources.jsonl','original-full-cold-post-chain.resources.jsonl','PHASE_PREFIX_MAP.json']},'exec':{k:v for k,v in d.items() if k!='master_processes'},'master_roles':masters,'phase_rows':phase,'resource_sample':sample,'strace_cpu_tick_annotation':{'matched_annotations':len(cal),'ticks_per_annotated_second':100,'cpu_not_elapsed_wall_time':True,'missing_records_and_sub_tick_rounding_are_not_zero_cost':True},'limitations':['No timestamps or syscall durations; cannot calculate fork or exec wall time.','Counts are exec invocations and observed SIGCHLD relationships, not all forks.','One phase driver lacks SIGCHLD CPU annotation; zero ticks do not mean zero time.','Cgroup counters cover hosted-compute-agent.service, not an isolated product counter.','Prefix reads establish first request identities only, not full phase/archive sealing.','Exit2 and SIGILL can be expected refusals; not new failures without plan comparison.'],'product_execution':False,'original_native_deadline_failure_preserved':True,'passed':True}
raw=(json.dumps(result,indent=2,sort_keys=True)+'\n').encode();(R/'COST_READBACK.json').write_bytes(raw)
print(json.dumps({'result':pin(raw),'master_roles':masters,'resources':sample,'phases':[{'phase':x['phase'],'owner_execs':x['subprocess_owners']['observed_processes'],'leaf_execs':x['target_execs']['observed_processes'],'driver_u':x['driver']['user_ticks'],'driver_s':x['driver']['system_ticks'],'leaf_u':x['target_execs']['user_ticks'],'leaf_s':x['target_execs']['system_ticks']} for x in phase]},indent=2))
