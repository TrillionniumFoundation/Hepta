"""Actual local same parity algorithm only, current original Direct-v5 versus C++/Rust."""
import hashlib,json,shutil,statistics,subprocess,sys
from pathlib import Path
def sha(b):return hashlib.sha256(b).hexdigest()
def h(p):return sha(p.read_bytes())
def wire(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def need(x,m):
 if not x:raise ValueError(m)
def main():
 lab=Path(sys.argv[1]).resolve(strict=True);prior=Path(sys.argv[2]).resolve(strict=True);out=Path(sys.argv[3]).resolve();out.mkdir()
 qraw=(lab/'output1/qualification.json').read_bytes();q=json.loads(qraw);praw=(lab/'proof2/report.json').read_bytes();p=json.loads(praw)
 original=(prior/'report.json').read_bytes();orig=json.loads(original);need(sha(original)=='9e8957a0ab0e8f69e975eacb85529dd510d9d0e3cb992fc69277760f561d8819' and p['status']=='FINITE_EXACT_LINKED_PARITY_WRAPPER_BODY_SMT_PASS' and p['source_core_sha256']==q['exact_core_sha256'],'exact original parity and proof identities')
 labels=('default','v5_cmov','v5_caller','v5_wide','cpp_parity','rust_parity');art={}
 for k in labels:
  if k in q['ordinary_plan_objects']:z=q['ordinary_plan_objects'][k];src=lab/'output1'
  else:z=orig['artifacts'][k];src=prior
  for ext,field in [('.o','object_sha256'),('.so','linked_sha256')]:
   f=src/(k+ext);need(h(f)==z[field],'exact prior actual artifact');shutil.copyfile(f,out/f.name);need(h(out/f.name)==z[field],'exact isolated bytes')
  if k in p['rows']:need(p['rows'][k]['object_sha256']==z['object_sha256'] and p['rows'][k]['linked_sha256']==z['linked_sha256'] and all(v['actual']==v['expected'] for v in p['rows'][k]['obligations']),'exact independently proven actual v5 bytes')
  art[k]=z
 need(art['default']['object_sha256']==orig['artifacts']['hia_parity_select']['object_sha256'],'exact prior unplanned source incumbent')
 for k,z in orig['corpus'].items():
  f=prior/(k+'.bin');need(h(f)==z['sha256'],'exact prior input domain');shutil.copyfile(f,out/f.name)
 g=Path('/usr/bin/g++').resolve(strict=True);need(h(g)==orig['toolchains']['gxx_sha256'],'same local native C++ compiler')
 subprocess.run([str(g),'-std=c++17','-O2','-march=x86-64','-mtune=generic','-fno-exceptions','-fno-rtti',str(lab/'driver.cpp'),str(lab/'abi3.S'),'-ldl','-o',str(out/'driver')],check=True,capture_output=True,timeout=30)
 run=subprocess.run([str(out/'driver'),*[str(out/(k+'.so')) for k in labels],str(out/'small.bin'),str(out/'extreme.bin')],check=True,capture_output=True,timeout=90);need(not run.stderr,'actual native machine and ABI correctness')
 (out/'actual-driver.json').write_bytes(run.stdout);obs=json.loads(run.stdout);need(obs['full_abi_correctness_calls']==30720 and len(obs['observations'])==132,'exact all-arm full-ABI calls and timing rows')
 summary={}
 for g in ('small','extreme'):
  group={k:[z for z in obs['observations'] if z['group']==g and z['engine']==k] for k in labels}
  for k,rs in group.items():need(len(rs)==11 and all(z['round']==i and z['checksum']==orig['corpus'][g]['checksum'] and z['calls']==orig['corpus'][g]['rows']*33 for i,z in enumerate(rs)),'exact same corpus full-u64 checksum')
  sx={k:{'median_cpu_ns_per_call':statistics.median(z['cpu_ns']/z['calls'] for z in rs),'min_cpu_ns_per_call':min(z['cpu_ns']/z['calls'] for z in rs),'max_cpu_ns_per_call':max(z['cpu_ns']/z['calls'] for z in rs)} for k,rs in group.items()}
  for a in ('v5_cmov','v5_caller','v5_wide'):
   for b in ('default','cpp_parity','rust_parity'):
    sx[a+'_vs_'+b]={'paired_median_speedup':statistics.median(y['cpu_ns']/x['cpu_ns'] for x,y in zip(group[a],group[b])),'paired_wins':sum(x['cpu_ns']<y['cpu_ns'] for x,y in zip(group[a],group[b]))}
  summary[g]=sx
 for k,z in art.items():need(h(out/(k+'.o'))==z['object_sha256'] and h(out/(k+'.so'))==z['linked_sha256'],'unchanged actual artifacts')
 for k,z in orig['corpus'].items():need(h(out/(k+'.bin'))==z['sha256'],'unchanged same input domain')
 r={'status':'ACTUAL_LOCAL_EXPLICIT_V5_PARITY_SAME_ALGORITHM_NATIVE_COMPARISON','source_commit':'0af7a975d998181bc655f9894766007a959dafed','source_tree':'66bc07ab69ce3603e3169a3a990239963f96ae95','current_exact_parity_source_sha256':q['exact_source_sha256'],'current_exact_parity_core_sha256':q['exact_core_sha256'],'original_local_parity_comparison_sha256':sha(original),'plan_qualification_sha256':sha(qraw),'finite_machine_proof_sha256':sha(praw),'artifacts':art,'corpus':orig['corpus'],'actual_full_RAX_callee_save_RSP_canary_correctness_calls':obs['full_abi_correctness_calls'],'timed_calls':sum(z['calls'] for z in obs['observations']),'timing_observations':obs,'timing_summary':summary,'driver_sha256':h(out/'driver'),'driver_source_sha256':h(lab/'driver.cpp'),'abi_observer_sha256':h(lab/'abi3.S'),'same_prior_actual_local_cpp_rust_parity_objects':True,'existing_general_direct_v5_not_specialized_leaf':True,'native_B3':False,'AI_MAX_physical_qualification':False,'production_activated':False,'whole_machine_refinement_proved':False}
 (out/'report.json').write_bytes(wire(r));print(json.dumps({'status':r['status'],'report_sha256':h(out/'report.json'),'correctness':r['actual_full_RAX_callee_save_RSP_canary_correctness_calls'],'timed_calls':r['timed_calls'],'summary':summary},sort_keys=True))
if __name__=='__main__':main()
