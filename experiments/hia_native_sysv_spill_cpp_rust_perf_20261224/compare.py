"""Exact #1884 pure SysV spill artifact reuse; independent ordinary C++/Rust references."""
from pathlib import Path
import ctypes,hashlib,json,sys,gzip,os,subprocess,random,itertools,statistics,platform,collections
H=Path(__file__).resolve().parent
prior_dir=H.parent/'hia-native-conditional-spill-sysv-perf'
spill_dir=H.parent/'hia-native-x64-conditional-spill-9-32-target'
sys.path.insert(0,str(spill_dir))
from hepta.hia_agent_assembly import assemble_program
from hepta.native_mapping_identity import verify_loaded_symbols
from artifact import sealed_load,live,verify_object
from oracle import ordinary_descriptor
from decoder import expected
sha=lambda b:hashlib.sha256(b).hexdigest();h=lambda p:sha(p.read_bytes());wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode();MASK=(1<<64)-1
def req(x,msg):
 if not x:raise ValueError(msg)
ARMS=('spill','cpp','rust')
def stats(samples,names):
 out={};by={(s['round'],s['name'],s['arm']):s for s in samples}
 for left,right in (('cpp','spill'),('rust','spill'),('cpp','rust')):
  r={}
  for clk in ('cpu_ns','wall_ns'):
   ratios=[sum(by[(j,n,left)][clk] for n in names)/sum(by[(j,n,right)][clk] for n in names) for j in range(12)]
   per={}
   for n in names:
    rr=[by[(j,n,left)][clk]/by[(j,n,right)][clk] for j in range(12)];per[n]={'median_ratio':statistics.median(rr),'wins':sum(x>1 for x in rr),'losses':sum(x<1 for x in rr),'ratios':rr}
   r[clk]={'aggregate_round_ratios':ratios,'aggregate_median_ratio':statistics.median(ratios),'aggregate_wins':sum(x>1 for x in ratios),'aggregate_losses':sum(x<1 for x in ratios),'graph_median_wins':sum(z['median_ratio']>1 for z in per.values()),'graph_median_losses':sum(z['median_ratio']<1 for z in per.values()),'graph_median_equal':sum(z['median_ratio']==1 for z in per.values()),'per_graph':per}
  out[left+'_over_'+right]=r
 return out
def compile_ref(out,graphs):
 cpp=['#include <cstdint>','#include <stdint.h>'];rs=[]
 for i,(name,rows,ret) in enumerate(graphs):
  label=f'gold_{i}'
  cpp.append(f'extern "C" __attribute__((visibility("default"),noinline)) uint64_t {label}(uint64_t v0,uint64_t v1,uint64_t v2,uint64_t v3) {{')
  rs.append(f'#[no_mangle] #[inline(never)] pub extern "C" fn {label}(v0:u64,v1:u64,v2:u64,v3:u64)->u64 {{')
  for k,(op,a,b,c,d) in enumerate(rows,4):
   x,y=f'v{a}',f'v{b}';u,v=f'v{c}',f'v{d}'
   if op<=6:
    t={1:'+',2:'-',3:'*',4:'&',5:'|',6:'^'}[op];ex=f'{x} {t} {y}'
    rx=f'{x}.wrapping_{ {1:"add",2:"sub",3:"mul"}[op]}({y})' if op<=3 else ex
   else:
    cond=f'{x} < {y}' if op==7 else f'({x} ^ UINT64_C(0x8000000000000000)) < ({y} ^ UINT64_C(0x8000000000000000))'
    rcond=f'{x} < {y}' if op==7 else f'({x} as i64) < ({y} as i64)'
    ex=f'{cond} ? {u} : {v}';rx=f'if {rcond} {{ {u} }} else {{ {v} }}'
   cpp.append(f'  uint64_t v{k} = {ex};');rs.append(f'  let v{k} = {rx};')
  cpp.extend([f'  return v{ret};','}']);rs.extend([f'  v{ret}','}'])
 (out/'reference.cpp').write_text('\n'.join(cpp)+'\n');(out/'reference.rs').write_text('\n'.join(rs)+'\n')
 rust=H.parent/'hia-rust-recovery-isolated/toolchain/bin/rustc';gpp='/usr/bin/g++'
 cv=subprocess.check_output([gpp,'--version'],text=True).splitlines()[0];rv=subprocess.check_output([str(rust),'--version'],text=True).strip();req('14.2.0' in cv and '1.95.0' in rv,'exact prior GCC and Rust compiler versions')
 commands={'cpp':[gpp,'-O3','-march=native','-fPIC','-shared','-fno-lto','-std=c++17','-o',str(out/'reference-cpp.so'),str(out/'reference.cpp')],
 'rust':[str(rust),'--edition=2021','--crate-name','reference','--crate-type','cdylib','-C','opt-level=3','-C','target-cpu=native','-C','panic=abort','-C','codegen-units=1','-A','unused_variables','-o',str(out/'reference-rust.so'),str(out/'reference.rs')]}
 for label,cmd in commands.items():
  r=subprocess.run(cmd,capture_output=True,check=True,timeout=60);req(not r.stdout and not r.stderr,'actual baseline compile clean '+label)
 return {'cpp_version':cv,'rust_version':rv,'cpp_compiler_sha256':h(Path(gpp).resolve()),'rust_compiler_sha256':h(rust.resolve()),'flags':{'cpp':commands['cpp'][1:commands['cpp'].index('-o')],'rust':commands['rust'][1:commands['rust'].index('-o')]},'cpp_source_sha256':h(out/'reference.cpp'),'rust_source_sha256':h(out/'reference.rs')}
def main():
 out=Path(sys.argv[1]).resolve();out.mkdir()
 prior=prior_dir/'output/report.json';repeat=prior_dir/'output-repeat/report.json';spill=spill_dir/'output';observer=H.parent/'hia-native-x64-conditional-optimized-prep/observer.so'
 pins=[(prior,'cb1c54fd36905c4146b497611ed992863d0437a0a2d63be5a02363e8424932aa'),(repeat,'5b28cf2fce8b5785f087d15ee3428a8a7d8e1af7abd13ffa52ef33620144ea7b'),(spill/'report.json','ad19338131784dd6c53ab6cb0c64bfb5177e803bccedc8155134ea9bdbfda230'),(observer,'3c38d8f83bfe72ab98000a9c2b27824494593585e10b04427d797a76e2be2b5b')]
 req(all(h(p)==z for p,z in pins),'exact already qualified prior artifacts; do not substitute')
 old=json.loads(prior.read_bytes());old2=json.loads(repeat.read_bytes());s=json.loads((spill/'report.json').read_bytes());S=s['actual_objects'];names=sorted(S)
 prev={x['source']:x for x in old['native_module_identities'] if x['arm']=='spill'};prev2={x['source']:x for x in old2['native_module_identities'] if x['arm']=='spill'};req(len(names)==57 and set(names)==set(prev)==set(prev2) and prev==prev2,'all57 exact prior matched spill roster')
 abi_raw=gzip.decompress((spill/'abi.json.gz').read_bytes());req(sha(abi_raw)==s['actual_abi_raw_sha256'],'exact prior ABI input corpus')
 abi=json.loads(abi_raw);inputs=[tuple(x[:4]) for x in abi[names[0]]];req(len(inputs)==512 and all([tuple(x[:4]) for x in abi[n]]==inputs for n in names) and sha(wire(inputs))==old['native_input_corpus_sha256']==old2['native_input_corpus_sha256'],'same exact 512 four-u64 tuples')
 graphs=[];identities=[];ptrs={n:{} for n in names};codes={};sizes={};source_rows={}
 for n in names:
  z=S[n];src=(spill/(n+'.hepta')).read_bytes();core=assemble_program(src);desc,rows,ret=ordinary_descriptor(core);req(sha(src)==z['source_sha256'] and core.sha256==h(spill/(n+'.core.json'))==z['ordinary_core_sha256'] and core.canonical_bytes==(spill/(n+'.core.json')).read_bytes() and wire(rows)==wire(z['ordinary_ops']) and desc==z['native_rows'] and ret==z['ordinary_return'],'exact independently parsed ordinary Core graph '+n);graphs.append((n,rows,ret));source_rows[n]={'source_sha256':sha(src),'core_sha256':core.sha256,'rows':rows,'ret':ret}
  p=spill/(n+'.so');ob=p.with_suffix('.o');req(h(p)==z['linked_sha256']==prev[n]['linked_sha256'] and h(ob)==z['object_sha256']==prev[n]['object_sha256'],'exact #1880/#1884 same prior actual DSO/object '+n);code=bytes.fromhex(z['actual_native_code_hex']);sym=z['actual_public_symbol'];req(sha(code)==z['native_code_sha256'],'exact prior text digest');verify_object(ob.read_bytes(),code,sym)
  # Same unchanged existing per-artifact mapping gate as exact successful prior benchmark. Any rejection ends.
  fd,fs,identity=sealed_load(p.read_bytes(),[sym]);off=identity['symbols'][sym]['file_offset'];ptr=ctypes.cast(fs[sym],ctypes.c_void_p).value;req(ctypes.string_at(ptr,len(code))==os.pread(fd,len(code),off)==code,'exact unchanged prior sealed mapped native text')
  ptrs[n]['spill']=ptr;codes[(n,'spill')]=code;sizes[n]={'spill':len(code)}
  identities.append({'arm':'spill','source':n,'symbol':sym,'linked_sha256':h(p),'object_sha256':h(ob),'text_sha256':sha(code),'text_size':len(code),'actual_file_offset':off})
 info=compile_ref(out,graphs)
 for label in ('cpp','rust'):
  p=out/f'reference-{label}.so';raw=p.read_bytes();nm=subprocess.check_output(['/usr/bin/nm','-D','-S','--defined-only',str(p)],text=True);roster={line.split()[-1]:int(line.split()[1],16) for line in nm.splitlines() if len(line.split())==4}
  names_gold=[f'gold_{i}' for i in range(57)];req(set(names_gold)<=set(roster) and all(roster[x]>0 for x in names_gold),'exact 57 nonzero baseline public symbol extents')
  # Baseline artifacts are ordinary compiler references, not HIA or any prior refused HIA route. Same verifier unchanged for these actual generated local references.
  fd,fs,idn=sealed_load(raw,names_gold)
  for i,n in enumerate(names):
   sym=names_gold[i];ptr=ctypes.cast(fs[sym],ctypes.c_void_p).value;size=roster[sym];off=idn['symbols'][sym]['file_offset'];code=os.pread(fd,size,off);req(len(code)==size and ctypes.string_at(ptr,size)==code,'exact baseline mapped text and file symbol extent');ptrs[n][label]=ptr;codes[(n,label)]=code;sizes[n][label]=size;identities.append({'arm':label,'source':n,'symbol':sym,'linked_sha256':sha(raw),'text_sha256':sha(code),'text_size':size,'actual_file_offset':off})
  info[label+'_binary_sha256']=sha(raw)
 _,of,_=sealed_load(observer.read_bytes(),['check_entry']);obs=of['check_entry'];obs.argtypes=[ctypes.c_void_p]+[ctypes.c_uint64]*4+[ctypes.POINTER(ctypes.c_uint64)];obs.restype=ctypes.c_uint32
 # Ordinary benchmark harness only, unchanged ABI; actual every returned value compared within timing, same overhead all arms.
 cmd=['/usr/bin/cc','-O3','-shared','-fPIC','-fno-lto','-o',str(out/'bench.so'),str(H/'bench.c')];cc=subprocess.run(cmd,check=True,capture_output=True,timeout=30);req(not cc.stdout and not cc.stderr,'compile call harness only');lib=ctypes.CDLL(str(out/'bench.so'));run=lib.run_checked_sample;run.argtypes=[ctypes.c_void_p,ctypes.POINTER(ctypes.c_uint64),ctypes.POINTER(ctypes.c_uint64),ctypes.c_uint64,ctypes.c_uint64,ctypes.POINTER(ctypes.c_uint64)];run.restype=ctypes.c_int
 initial_live=[verify_loaded_symbols(fd,fs) for fd,dll,fs,raw in live];original=os.sched_getaffinity(0);cpu=max(original);os.sched_setaffinity(0,{cpu});req(os.sched_getaffinity(0)=={cpu},'exact one process CPU affinity')
 try:
  arrays=(ctypes.c_uint64*2048)(*[v for x in inputs for v in x]);correct=[];want_arrays={};checksums={}
  for n,rows,ret in graphs:
   vals=[]
   for j,row in enumerate(inputs):
    want=expected(rows,ret,row);req(want==abi[n][j][4],'same independent previously qualified return');observed=[]
    for label in ARMS:
     got=ctypes.c_uint64(0xa5a5a5a5a5a5a5a5);req(obs(ptrs[n][label],*row,ctypes.byref(got))==1 and got.value==want,'actual full ABI and return '+n+'/'+label);observed.append(got.value)
    vals.append([*row,want,*observed])
   correct.append({'name':n,'rows':vals});want_arrays[n]=(ctypes.c_uint64*512)(*[v[4] for v in vals]);checksums[n]=sum(v[4] for v in vals)&MASK
  rng=random.Random(202612242046);perms=list(itertools.permutations(ARMS));samples=[];schedule=[]
  for j in range(12):
   order=names.copy();rng.shuffle(order);schedule.append(order)
   for i,n in enumerate(order):
    for k,label in enumerate(perms[(j+names.index(n))%6]):
     z=(ctypes.c_uint64*5)();req(run(ptrs[n][label],arrays,want_arrays[n],512,256,z)==1 and z[0]==(checksums[n]*256&MASK) and z[3]==checksums[n] and z[4]==512*256,'actual every timed/warm return and aggregate '+n+'/'+label)
     samples.append({'round':j,'graph_order':i,'name':n,'arm':label,'order':k,'timed_calls':z[4],'checksum':z[0],'cpu_ns':z[1],'wall_ns':z[2],'warm_checksum':z[3],'every_return_checked':True})
  for (fd,dll,fs,raw),initial in zip(live,initial_live):
   # Retain and recheck sealed raw identities. Baseline/old native text independently full compared below.
   req(os.pread(fd,len(raw)+1,0)==raw,'unchanged exact sealed raw bytes');req(verify_loaded_symbols(fd,fs)==initial,'unchanged exact mapping identity after timing')
  for (n,label),code in codes.items():req(ctypes.string_at(ptrs[n][label],len(code))==code,'unchanged full mapped function text')
 finally:os.sched_setaffinity(0,original)
 corr=wire(correct);sam=wire(samples);(out/'correctness.json.gz').write_bytes(gzip.compress(corr,mtime=0,compresslevel=9));(out/'samples.json.gz').write_bytes(gzip.compress(sam,mtime=0,compresslevel=9));(out/'sources.json').write_bytes(wire(source_rows))
 subset=[n for n in names if not n.startswith('v2_')];req(len(subset)==55,'exact original55 only')
 report={'status':'ACTUAL_REUSED_EXACT_SPILL_VS_CPP_RUST_EVERY_RETURN_CHECKED','basis':[{'path':p.relative_to(H.parent).as_posix(),'sha256':z} for p,z in pins],'host_scope':'same local Dot Linux x86-64, not physical LAN host','platform':platform.platform(),'pinned_cpu':cpu,'previous_affinity':sorted(original),'compiler':info,'bench_sha256':h(H/'bench.c'),'bench_binary_sha256':h(out/'bench.so'),'source_rows_sha256':h(out/'sources.json'),'native_input_corpus_sha256':sha(wire(inputs)),'actual_native_abi_calls':57*512*3,'actual_correctness_sha256':sha(corr),'actual_samples_sha256':sha(sam),'actual_timed_calls':sum(x['timed_calls'] for x in samples),'actual_warm_calls':len(samples)*512,'actual_samples':len(samples),'actual_every_return_checked':True,'all57':stats(samples,names),'original55_only':stats(samples,subset),'exact_symbol_sizes':sizes,'native_and_reference_identities':identities,'mapped_identity_sets':len(live),'rounds':12,'permutations_each_graph_each_twice':True,'schedule':schedule,'no_prior_mapping_refusal_retry':True,'no_hia_recompilation':True,'no_gate_change':True,'no_fallback':True,'no_universal_performance_claim':True,'production':False}
 (out/'report.json').write_bytes(wire(report));print(json.dumps({k:v for k,v in report.items() if k not in ('all57','original55_only','native_and_reference_identities','exact_symbol_sizes','schedule')},sort_keys=True))
 for group in ('all57','original55_only'):
  for cmp,v in report[group].items():print(group,cmp,[(clock,x['aggregate_median_ratio'],x['aggregate_wins'],x['graph_median_wins'],x['graph_median_losses']) for clock,x in v.items()])
if __name__=='__main__':main()
