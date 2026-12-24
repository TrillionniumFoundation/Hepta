"""Independent receipt matrix, exact same source input and numeric correctness, paired summaries."""
from pathlib import Path
import json,gzip,hashlib,sys,itertools,collections,statistics
from decoder import expected
from bench import stats
H=Path(__file__).resolve().parent;full,dense,spill,old55=map(Path,sys.argv[1:5]);sha=lambda b:hashlib.sha256(b).hexdigest();h=lambda p:sha(p.read_bytes());wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode();M=(1<<64)-1
def req(x,msg):
 if not x:raise ValueError(msg)
f={x['source']:x for x in json.loads((full/'REPORT.json').read_bytes())['actual_cases']};d={x['source']:x for x in json.loads((dense/'REPORT.json').read_bytes())['cases']['1']};s=json.loads((spill/'report.json').read_bytes())['actual_objects'];old={x['source']:x for x in json.loads((old55/'REPORT.json').read_bytes())['actual_cases']};names=sorted(f)
req(set(f)==set(d)==set(s) and len(f)==57 and len(old)==55,'exact three source sets')
checks=rows=calls=0;res=[]
for out in (H/'output',H/'output-repeat'):
 p=json.loads((out/'report.json').read_bytes());raw=gzip.decompress((out/'correctness.json.gz').read_bytes());sr=gzip.decompress((out/'samples.json.gz').read_bytes());data=json.loads(raw);samples=json.loads(sr);req(sha(raw)==p['actual_correctness_sha256'] and sha(sr)==p['actual_samples_sha256'] and h(out/'bench.so')==p['bench_binary_sha256'] and h(H/'bench.c')==p['bench_source_sha256'],'exact current actual correctness/timing/harness byte identities');checks+=4
 keys={};inputs=None;summary={}
 for x in data:
  n=x['name'];a,b,c=f[n],d[n],s[n];req(a['actual_ordinary_core']==b['source_core_sha256']==c['ordinary_core_sha256'] and a['rows']==b['ops']==c['ordinary_ops'] and a['ret']==b['ret']==c['ordinary_return'],'exact all three same algorithm and source/Core');checks+=1
  if n in old:req(old[n]['actual_code_hex']==a['actual_code_hex'] and old[n]['frame']==a['frame'],'original #1853 machine exact same #1866 common55')
  if inputs is None:inputs=[v[:4] for v in x['rows']]
  req([v[:4] for v in x['rows']]==inputs and len(inputs)==512,'same input corpus')
  for aa,bb,cc,dd,w,fa,da,sa in x['rows']:req(expected(a['rows'],a['ret'],(aa,bb,cc,dd))==w==fa==da==sa,'independent actual numeric ABI result');rows+=3
  keys[n]=sum(v[4] for v in x['rows'])&M
 req(sha(wire(inputs))==p['native_input_corpus_sha256'],'exact same prior input vector serialization')
 req(len(samples)==2052 and p['actual_timed_calls']==268959744 and p['actual_warm_calls']==1050624 and p['actual_full_abi_calls']==87552,'exact timed and full ABI call roster')
 by=collections.defaultdict(list)
 for x in samples:
  req(x['timed_calls']==512*256 and x['checksum']==keys[x['name']]*256&M and x['warm_checksum']==keys[x['name']] and 0<x['cpu_ns'] and 0<x['wall_ns'],'actual exact warm/timed output checksum and timing positive')
  by[(x['round'],x['name'])].append(x);calls+=x['timed_calls'];checks+=1
 for n in names:
  orders=[]
  for r in range(12):
   xs=sorted(by[(r,n)],key=lambda x:x['order']);req(len(xs)==3 and [x['order'] for x in xs]==[0,1,2] and {x['arm'] for x in xs}=={'full','dense','spill'} and all(x['graph_order']==p['schedule'][r].index(n) for x in xs),'actual balanced round arm and graph schedule')
   orders.append(tuple(x['arm'] for x in xs));checks+=1
  req(len(set(orders))==6 and set(collections.Counter(orders).values())=={2},'each graph each arm permutation twice')
 # independently recompute all aggregate and per-graph medians from actual raw samples; preserve all losses.
 for group,ng in [('all57',names),('original55_only',sorted(old))]:
  got=stats(samples,ng);req(got==p[group],'actual exact paired numerical report recomputation')
  for pair,z in got.items():
   r=z['cpu_ns'];summary[group+'/'+pair]={'median_cpu_ratio':r['aggregate_median_ratio'],'aggregate_cpu_wins':r['aggregate_wins'],'graph_cpu_wins':r['graph_median_wins'],'graph_cpu_losses':r['graph_median_losses'],'median_wall_ratio':z['wall_ns']['aggregate_median_ratio']}
  checks+=1
 res.append({'report_sha256':h(out/'report.json'),'correctness_sha256':sha(raw),'samples_sha256':sha(sr),'summary':summary})
req(res[0]['correctness_sha256']==res[1]['correctness_sha256'],'exact repeated full numeric ABI results; timing independently sampled')
print(json.dumps({'status':'INDEPENDENT_SAME_SOURCE_SYSV_PERF_READBACK_PASS','actual_timed_calls_two_runs':calls,'independently_checked_abi_calls':rows,'identity_checks':checks,'runs':res,'timing_not_forced_equal':True,'production':False},sort_keys=True,indent=2))
