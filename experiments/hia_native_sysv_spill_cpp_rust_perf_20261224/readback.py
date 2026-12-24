"""Offline independent evidence consistency, no loading/execution or compilation."""
from pathlib import Path
import json,hashlib,gzip,itertools,collections,statistics,sys,z3
H=Path(__file__).resolve().parent
OLD=H.parent/'hia-native-conditional-spill-sysv-perf'
OLDSPILL=H.parent/'hia-native-x64-conditional-spill-9-32-target/output'
sha=lambda x:hashlib.sha256(x).hexdigest();h=lambda p:sha(p.read_bytes());wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode();M=(1<<64)-1
def req(p,m):
 if not p:raise ValueError(m)
def numeric(rows,ret,values):
 v=list(values)
 for op,a,b,c,d in rows:
  x,y=v[a],v[b]
  if op==1:x=x+y
  elif op==2:x=x-y
  elif op==3:x=x*y
  elif op==4:x=x&y
  elif op==5:x=x|y
  elif op==6:x=x^y
  elif op==7:x=v[c] if x<y else v[d]
  elif op==8:x=v[c] if ((x^(1<<63))<(y^(1<<63))) else v[d]
  else:raise ValueError('invalid source opcode')
  v.append(x&M)
 return v[ret]
def verify_ref_sources(p,name_rows):
 cpp=(p/'reference.cpp').read_text().splitlines();rust=(p/'reference.rs').read_text().splitlines();j,k=2,0;checks=0
 req(cpp[:2]==['#include <cstdint>','#include <stdint.h>'],'reference source prefix')
 for i,n in enumerate(sorted(name_rows)):
  f=f'gold_{i}';q=name_rows[n];rows=q['rows'];ret=q['ret']
  req(cpp[j]==f'extern "C" __attribute__((visibility("default"),noinline)) uint64_t {f}(uint64_t v0,uint64_t v1,uint64_t v2,uint64_t v3) {{' and rust[k]==f'#[no_mangle] #[inline(never)] pub extern "C" fn {f}(v0:u64,v1:u64,v2:u64,v3:u64)->u64 {{','source exact same four-u64 public function');j+=1;k+=1
  for r,(op,a,b,c,d) in enumerate(rows,4):
   lhs,rhs=f'v{a}',f'v{b}';t,fv=f'v{c}',f'v{d}'
   if op in (1,2,3,4,5,6):
    token=['+','-','*','&','|','^'][op-1];cpp_exp=f'{lhs} {token} {rhs}'
    rust_exp=f'{lhs}.wrapping_{["add","sub","mul"][op-1]}({rhs})' if op<=3 else cpp_exp
   elif op==7:
    cpp_exp=f'{lhs} < {rhs} ? {t} : {fv}';rust_exp=f'if {lhs} < {rhs} {{ {t} }} else {{ {fv} }}'
   elif op==8:
    cpp_exp=f'({lhs} ^ UINT64_C(0x8000000000000000)) < ({rhs} ^ UINT64_C(0x8000000000000000)) ? {t} : {fv}'
    rust_exp=f'if ({lhs} as i64) < ({rhs} as i64) {{ {t} }} else {{ {fv} }}'
   else:raise ValueError('unknown operation')
   req(cpp[j]==f'  uint64_t v{r} = {cpp_exp};' and rust[k]==f'  let v{r} = {rust_exp};','exact independent closed source operation spelling');j+=1;k+=1;checks+=1
  req(cpp[j:j+2]==[f'  return v{ret};','}'] and rust[k:k+2]==[f'  v{ret}','}'],'return exact prior source slot');j+=2;k+=2
 req(j==len(cpp) and k==len(rust),'complete no additional baseline source statements')
 return checks
def matrix(samples,names):
 by={(x['round'],x['name'],x['arm']):x for x in samples};out={}
 for l,r in [('cpp','spill'),('rust','spill'),('cpp','rust')]:
  z={}
  for clock in ['cpu_ns','wall_ns']:
   a=[sum(by[(i,n,l)][clock] for n in names)/sum(by[(i,n,r)][clock] for n in names) for i in range(12)]
   p={}
   for n in names:
    t=[by[(i,n,l)][clock]/by[(i,n,r)][clock] for i in range(12)];p[n]={'median_ratio':statistics.median(t),'wins':sum(x>1 for x in t),'losses':sum(x<1 for x in t),'ratios':t}
   z[clock]={'aggregate_round_ratios':a,'aggregate_median_ratio':statistics.median(a),'aggregate_wins':sum(x>1 for x in a),'aggregate_losses':sum(x<1 for x in a),'graph_median_wins':sum(x['median_ratio']>1 for x in p.values()),'graph_median_losses':sum(x['median_ratio']<1 for x in p.values()),'graph_median_equal':sum(x['median_ratio']==1 for x in p.values()),'per_graph':p}
  out[l+'_over_'+r]=z
 return out
old=json.loads((OLD/'output/report.json').read_bytes());o=json.loads((OLDSPILL/'report.json').read_bytes());original=json.loads(gzip.decompress((OLD/'output/correctness.json.gz').read_bytes()));abi=json.loads(gzip.decompress((OLDSPILL/'abi.json.gz').read_bytes()));S=o['actual_objects'];names=sorted(S);req(len(names)==57 and old['actual_correctness_sha256']=='77efb973a4cf0bc90e757a8e914bc678c488330c31e2ad5a709993a79e394a29','exact prior receipt roster')
# Independent mathematical equivalence of C++ sign-bit transform to signed bitvector compare (source semantics, not compiled implementation).
a,b=z3.BitVecs('left right',64);so=z3.Solver();so.set(timeout=10000);so.add(z3.Xor(z3.ULT(a^(1<<63),b^(1<<63)),a<b));req(so.check()==z3.unsat,'source signed comparison equivalence');(H/'signed-compare-source-equivalence.smt2').write_text(so.to_smt2())
res=[];fullchecks=0;numericrows=0;timed=0
for p in (H/'output',H/'output-repeat'):
 report=json.loads((p/'report.json').read_bytes());r=report;rr=json.loads((p/'sources.json').read_bytes());raw=gzip.decompress((p/'correctness.json.gz').read_bytes());correct=json.loads(raw);sraw=gzip.decompress((p/'samples.json.gz').read_bytes());samples=json.loads(sraw)
 req(set(rr)==set(S) and h(p/'sources.json')==r['source_rows_sha256'] and h(p/'bench.so')==r['bench_binary_sha256'] and h(H/'bench.c')==r['bench_sha256'] and sha(raw)==r['actual_correctness_sha256']==old['actual_correctness_sha256'] and correct==original and sha(sraw)==r['actual_samples_sha256'],'exact raw receipt identity and entirely same historical numeric matrix bytes');fullchecks+=7
 req(h(p/'reference.cpp')==r['compiler']['cpp_source_sha256'] and h(p/'reference.rs')==r['compiler']['rust_source_sha256'] and h(p/'reference-cpp.so')==r['compiler']['cpp_binary_sha256'] and h(p/'reference-rust.so')==r['compiler']['rust_binary_sha256'],'actual baseline source/binary identity')
 source_ops=verify_ref_sources(p,rr);fullchecks+=source_ops
 for n in names:
  z=S[n];t=rr[n];req(t['source_sha256']==z['source_sha256']==h(OLDSPILL/(n+'.hepta')) and t['core_sha256']==z['ordinary_core_sha256']==h(OLDSPILL/(n+'.core.json')) and t['rows']==z['ordinary_ops'] and t['ret']==z['ordinary_return'],'exact ordinary Core-derived rows and selection independent')
  fullchecks+=1
 for x in r['native_and_reference_identities']:
  n=x['source'];l=x['arm'];file=OLDSPILL/(n+'.so') if l=='spill' else p/f'reference-{l}.so'
  rawb=file.read_bytes();off=x['actual_file_offset'];length=x['text_size'];req(sha(rawb)==x['linked_sha256'] and sha(rawb[off:off+length])==x['text_sha256'] and length==r['exact_symbol_sizes'][n][l],'actual mapping offset exact code extent replay')
  if l=='spill':req(sha(rawb)==S[n]['linked_sha256'] and x['object_sha256']==S[n]['object_sha256']==h(OLDSPILL/(n+'.o')) and rawb[off:off+length].hex()==S[n]['actual_native_code_hex'],'exact preserved existing HIA linked/object/text bytes')
  fullchecks+=1
 req(len(r['native_and_reference_identities'])==171 and len({(x['source'],x['arm']) for x in r['native_and_reference_identities']})==171,'exact no duplicate complete 57×3 symbol observations')
 sums={};inputs=None
 for q in correct:
  n=q['name'];graph=rr[n];data=q['rows']
  req(len(data)==512 and [list(x[:4]) for x in data]==[x[:4] for x in abi[n]],'actual exact same prior input vectors')
  if inputs is None:inputs=[x[:4] for x in data]
  req(inputs==[x[:4] for x in data],'actual same inputs every function')
  for w in data:
   want=numeric(graph['rows'],graph['ret'],w[:4]);req(w[4:]==[want]*4,'independent per-input numeric expected and actual all3 outputs');numericrows+=3
  sums[n]=sum(x[4] for x in data)&M
 req(sha(wire(inputs))==r['native_input_corpus_sha256']==old['native_input_corpus_sha256'],'exact prior input corpus sha')
 req(len(samples)==r['actual_samples']==2052 and r['actual_native_abi_calls']==87552 and r['actual_timed_calls']==268959744 and r['actual_warm_calls']==1050624 and r['actual_every_return_checked'],'exact actual call roster')
 by=collections.defaultdict(list)
 for x in samples:
  req(x['timed_calls']==131072 and x['checksum']==sums[x['name']]*256&M and x['warm_checksum']==sums[x['name']] and x['every_return_checked'] and 0<x['cpu_ns'] and 0<x['wall_ns'],'actual complete warm and checked timing receipt');by[(x['round'],x['name'])].append(x);timed+=x['timed_calls'];fullchecks+=1
 for n in names:
  orders=[]
  for q in range(12):
   v=sorted(by[(q,n)],key=lambda x:x['order']);req(len(v)==3 and [x['order'] for x in v]==[0,1,2] and {x['arm'] for x in v}=={'spill','cpp','rust'} and all(x['graph_order']==r['schedule'][q].index(n) for x in v),'exact balanced recorded graph order');orders.append(tuple(x['arm'] for x in v));fullchecks+=1
  req(len(set(orders))==6 and set(collections.Counter(orders).values())=={2},'each 3-arm permutation exactly twice')
 summary={}
 for group,ns in [('all57',names),('original55_only',[n for n in names if not n.startswith('v2_')])]:
  mat=matrix(samples,ns);req(mat==r[group],'exact numerical paired summaries computed independently')
  for pair,z in mat.items():
   x=z['cpu_ns'];summary[group+'/'+pair]={'median_cpu_ratio':x['aggregate_median_ratio'],'median_wall_ratio':z['wall_ns']['aggregate_median_ratio'],'aggregate_cpu_wins':x['aggregate_wins'],'graph_cpu_wins':x['graph_median_wins'],'graph_cpu_losses':x['graph_median_losses']}
 res.append({'report_sha256':h(p/'report.json'),'actual_source_operations':source_ops,'raw_sample_sha256':sha(sraw),'raw_correctness_sha256':sha(raw),'compiler':r['compiler'],'summary':summary})
req(res[0]['compiler']==res[1]['compiler'] and res[0]['raw_correctness_sha256']==res[1]['raw_correctness_sha256'],'two actual identical baseline code identities and correct results, timing not forced equal')
out={'status':'INDEPENDENT_REUSED_EXACT_SPILL_VS_CPP_RUST_READBACK_PASS','actual_timed_calls_two_runs':timed,'actual_full_abi_numeric_rows_independent':numericrows,'actual_identity_and_schedule_checks':fullchecks,'all_input_signed_source_equivalence_unsat_sha256':h(H/'signed-compare-source-equivalence.smt2'),'runs':res,'no_execution_in_readback':True,'no_production':True};(H/'readback.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n');print(json.dumps(out,sort_keys=True))
