"""Controlled actual same graph Microsoft ABI benchmark. Native code from exact already-qualified receipts."""
from pathlib import Path
import ctypes,hashlib,json,sys,gzip,os,subprocess,random,itertools,statistics,platform,struct
from hepta.native_mapping_identity import verify_loaded_symbols
from artifact import sealed_load,live
from decoder import expected
H=Path(__file__).resolve().parent;sha=lambda b:hashlib.sha256(b).hexdigest();h=lambda p:sha(p.read_bytes());wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode();MASK=(1<<64)-1
def req(x,m):
 if not x:raise ValueError(m)
def median(xs):return statistics.median(xs)
def stats(samples,names):
 out={}
 for arm1,arm2 in [('full','dense'),('full','spill'),('dense','spill')]:
  by={(s['round'],s['name'],s['arm']):s for s in samples};r={}
  for clk in ('cpu_ns','wall_ns'):
   ratios=[];wins=0;loss=0;per={}
   for i in range(12):
    a=sum(by[(i,n,arm1)][clk] for n in names);b=sum(by[(i,n,arm2)][clk] for n in names);ratios.append(a/b);wins+=a>b;loss+=a<b
   for n in names:
    rr=[by[(i,n,arm1)][clk]/by[(i,n,arm2)][clk] for i in range(12)];per[n]={'median_ratio':median(rr),'wins':sum(x>1 for x in rr),'losses':sum(x<1 for x in rr),'ratios':rr}
   r[clk]={'aggregate_round_ratios':ratios,'aggregate_median_ratio':median(ratios),'aggregate_wins':wins,'aggregate_losses':loss,'graph_median_wins':sum(z['median_ratio']>1 for z in per.values()),'graph_median_losses':sum(z['median_ratio']<1 for z in per.values()),'graph_median_equal':sum(z['median_ratio']==1 for z in per.values()),'per_graph':per}
  out[arm1+'_over_'+arm2]=r
 return out
def main():
 out,full,dense,spill,old55,observer=map(Path,sys.argv[1:7]);out=out.resolve();out.mkdir()
 pins=[(full/'REPORT.json','e311beb6c748d9712b65518cdf20ac3a20c32cfe5eed4efe39c5c970ecf8caef'),(dense/'REPORT.json','5bd5ae5f554a46105e4e2685d4df96c4f7548f01660a7ffd09ec0e6714aae388'),(spill/'report.json','4cd937986aecd260390611003e87edca42749aa155f953b2bba1e728b5d9fdcf'),(old55/'REPORT.json','3ed70de09b3992ef77af977a733042d34258fa9e8e5597cbbc994a1598cecc82'),(observer/'observer.so','a29427c67adfa1d64d67aed8ea0df394b3cbd42b4b9c0bac267d9d94cfb983d1')]
 req(all(h(p)==v for p,v in pins),'exact independently qualified native reports and observer')
 f=json.loads((full/'REPORT.json').read_bytes());d=json.loads((dense/'REPORT.json').read_bytes());s=json.loads((spill/'report.json').read_bytes());o=json.loads((old55/'REPORT.json').read_bytes())
 F={x['source']:x for x in f['actual_cases']};D={x['source']:x for x in d['cases']['2']};S=s['actual_objects'];O={x['source']:x for x in o['actual_cases']};names=sorted(F);req(set(F)==set(D)==set(S) and len(names)==57 and len(O)==55,'exact 57-graph common, separate original55 subset')
 for n in names:
  a,b,c=F[n],D[n],S[n];req(a['actual_ordinary_core']==b['source_core_sha256']==c['ordinary_core_sha256'] and a['rows']==b['ops']==c['ordinary_ops'] and a['ret']==b['ret']==c['ordinary_return'],'all three identical source, ordinary Core and algorithm '+n)
  if n in O:req(O[n]['actual_code_hex']==a['actual_code_hex'] and O[n]['actual_ordinary_core']==a['actual_ordinary_core'] and O[n]['frame']==a['frame'],'original55 old full-stack exact machine bytes retained')
 rawabi=gzip.decompress((spill/'abi.json.gz').read_bytes());req(sha(rawabi)==s['actual_abi_raw_sha256'],'exact prior actual ABI input corpus');abi=json.loads(rawabi);inputs=[tuple(x[:4]) for x in abi[names[0]]];req(len(inputs)==512 and all([tuple(x[:4]) for x in abi[n]]==inputs for n in names),'same exact four-u64 input corpus')
 arrays=(ctypes.c_uint64*2048)(*[v for row in inputs for v in row]);ptrs={n:{} for n in names};hold=[];identity_records=[];native_bytes={}
 # Original full MS stack diagnostic ELF has exact same code as each admitted native COFF.
 fullso=full/'ms_diag.so';fullobj=full/'ms_diag.o';req(h(fullso)=='413b8b6993f58c56b79d73d4d3b7d997c4239a415f540b8912e640b6abe879e5' and h(fullobj)=='7f1e2dff223a6d621a2f3082a0fbd5473beeacb6195343821a0159d740b20037','exact observed original MS diagnostic ELF container')
 fd,fs,ident=sealed_load(fullso.read_bytes(),[F[n]['symbol'] for n in names]);hold.append((fd,fs,ident));identity_records.append({'arm':'full','linked_sha256':h(fullso),'object_sha256':h(fullobj),'source_count':len(names),'diagnostic_elf_observed_only':True})
 for n in names:
  z=F[n];sym=z['symbol'];req(h(full/(sym+'.obj'))==z['actual_native_coff_sha256'] and h(full/(sym+'.exe'))==z['actual_static_pe_sha256'],'exact original native COFF and static PE receipts')
  ptr=ctypes.cast(fs[sym],ctypes.c_void_p).value;code=bytes.fromhex(z['actual_code_hex']);off=ident['symbols'][sym]['file_offset'];req(ctypes.string_at(ptr,len(code))==code and os.pread(fd,len(code),off)==code,'exact actual MS full-stack native machine body');ptrs[n]['full']=ptr;native_bytes[(n,'full')]=code
 # Exact previously qualified Microsoft dense diagnostic module sets.
 available={h(p):p for p in dense.glob('sysv_dense_*.so')}
 for m in d['actual_ms_diagnostic_modules']:
  fh=m['linked_sha256'];req(fh in available,'exact dense MS diagnostic native module');path=available[fh];req(h(path.with_suffix('.o'))==m['sha256'],'exact native diagnostic ELF object')
  nm=subprocess.check_output(['/usr/bin/nm','-D','--defined-only',str(path)],text=True);syms={line.split()[-1] for line in nm.splitlines() if line.strip()};selected=[n for n in names if D[n]['symbol'] in syms];req(len(selected)==m['objects'],'exact dense Microsoft symbols')
  fd,fs,ident=sealed_load(path.read_bytes(),[D[n]['symbol'] for n in selected]);hold.append((fd,fs,ident));identity_records.append({'arm':'dense','linked_sha256':fh,'object_sha256':m['sha256'],'source_count':len(selected)})
  for n in selected:
   z=D[n];sym=z['symbol'];req(h(dense/(sym+'.obj'))==z['actual_coff_sha256'] and h(dense/(sym+'.exe'))==z['actual_pe_sha256'],'exact dense native COFF/static PE prior')
   ptr=ctypes.cast(fs[sym],ctypes.c_void_p).value;code=bytes.fromhex(z['actual_native_code_hex']);off=ident['symbols'][sym]['file_offset'];req(ctypes.string_at(ptr,len(code))==code and os.pread(fd,len(code),off)==code and 'dense' not in ptrs[n],'exact actual MS dense mapped machine body');ptrs[n]['dense']=ptr;native_bytes[(n,'dense')]=code
 for n,z in S.items():
  path=spill/(n+'.so');req(h(path)==z['linked_sha256'] and h(path.with_suffix('.o'))==z['object_sha256'] and h(spill/(n+'.obj'))==z['actual_native_coff_sha256'] and h(spill/(n+'.exe'))==z['actual_static_pe_sha256'],'exact actual Microsoft spill DSO/object/COFF/PE');sym=z['actual_public_symbol'];fd,fs,ident=sealed_load(path.read_bytes(),[sym]);hold.append((fd,fs,ident));ptr=ctypes.cast(fs[sym],ctypes.c_void_p).value;code=bytes.fromhex(z['actual_native_code_hex']);off=ident['symbols'][sym]['file_offset'];req(ctypes.string_at(ptr,len(code))==code and os.pread(fd,len(code),off)==code,'exact actual spill mapped native body');ptrs[n]['spill']=ptr;native_bytes[(n,'spill')]=code
  identity_records.append({'arm':'spill','source':n,'linked_sha256':z['linked_sha256'],'object_sha256':z['object_sha256']})
 _,of,_=sealed_load((observer/'observer.so').read_bytes(),['observe_ms']);obs=of['observe_ms']
 class Context(ctypes.Structure):
  _fields_=[('fn',ctypes.c_uint64),('args',ctypes.c_uint64*8),('result',ctypes.c_uint64),('sp0',ctypes.c_uint64),('sp1',ctypes.c_uint64),('gpr',ctypes.c_uint64*8),('xmm',ctypes.c_ubyte*160),('mx0',ctypes.c_uint32),('mx1',ctypes.c_uint32),('fp0',ctypes.c_uint16),('fp1',ctypes.c_uint16),('pad',ctypes.c_uint32),('flags',ctypes.c_uint64),('guard',ctypes.c_uint64)]
 obs.argtypes=[ctypes.POINTER(Context)];obs.restype=None
 gpre=[0x13579bdf24680000+i for i in range(1,9)];xmme=b''.join(struct.pack('<QQ',0x1234567800000000+i,0x89abcdef00000000+i) for i in range(6,16))
 # Timing code is ordinary C solely for identical call harness; HIA machine bodies not compiled or modified.
 cc=subprocess.run(['/usr/bin/cc','-O3','-shared','-fPIC','-fno-lto','-o',str(out/'bench.so'),str(H/'bench.c')],capture_output=True,check=True,timeout=30);req(not cc.stdout and not cc.stderr,'compile call harness only');lib=ctypes.CDLL(str(out/'bench.so'));run=lib.run_sample;run.argtypes=[ctypes.c_void_p,ctypes.POINTER(ctypes.c_uint64),ctypes.c_uint64,ctypes.c_uint64,ctypes.POINTER(ctypes.c_uint64)];run.restype=ctypes.c_int
 original=os.sched_getaffinity(0);cpu=max(original);os.sched_setaffinity(0,{cpu});req(os.sched_getaffinity(0)=={cpu},'single-process pin only')
 correctness=[];checksums={}
 for n in names:
  req(set(ptrs[n])=={'full','dense','spill'},'all three exact arms')
  vals=[]
  for row in inputs:
   w=expected(F[n]['rows'],F[n]['ret'],row);matches=[]
   aux=[(row[j]^((j+1)*0x13579bdf2468ace))&MASK for j in range(4)]
   for label in ('full','dense','spill'):
    ctx=Context();ctx.fn=ptrs[n][label];ctx.args[:]=list(row)+aux;obs(ctypes.byref(ctx));req(ctx.result==w and ctx.sp0==ctx.sp1 and ctx.sp0%16==0 and list(ctx.gpr)==gpre and bytes(ctx.xmm)==xmme and ctx.mx0==ctx.mx1 and ctx.fp0==ctx.fp1 and not(ctx.flags&(1<<10)) and ctx.guard==1,'actual same-input complete Microsoft ABI '+n+'/'+label)
    matches.append([ctx.result,ctx.sp0==ctx.sp1,ctx.sp0%16,list(ctx.gpr),bytes(ctx.xmm).hex(),ctx.mx0,ctx.mx1,ctx.fp0,ctx.fp1,int(bool(ctx.flags&(1<<10))),ctx.guard])
   vals.append([*row,w,aux,*matches])
  correctness.append({'name':n,'rows':vals});checksums[n]=sum(x[4] for x in vals)&MASK
 rng=random.Random(202612242046);arms=('full','dense','spill');perms=list(itertools.permutations(arms));samples=[];schedule=[]
 for j in range(12):
  ordernames=names.copy();rng.shuffle(ordernames);schedule.append(ordernames)
  for i,n in enumerate(ordernames):
   permutation=perms[(j+i)%6] # each graph must have balanced orders across repeats; fixed graph phase below
   permutation=perms[(j+names.index(n))%6]
   for k,label in enumerate(permutation):
    z=(ctypes.c_uint64*4)();req(run(ptrs[n][label],arrays,512,256,z)==1 and z[0]==checksums[n]*256&MASK and z[3]==checksums[n],'actual timed checksum and same input sequence')
    samples.append({'round':j,'graph_order':i,'name':n,'arm':label,'order':k,'timed_calls':512*256,'checksum':z[0],'cpu_ns':z[1],'wall_ns':z[2],'warm_checksum':z[3]})
 for fd,fs,ident in hold:req(verify_loaded_symbols(fd,fs)==ident,'actual unchanged native mapped identity after timing')
 for (n,l),code in native_bytes.items():req(ctypes.string_at(ptrs[n][l],len(code))==code,'actual unchanged native full text after all timings')
 for fd,lib,fs,raw in live:req(os.pread(fd,len(raw)+1,0)==raw,'exact source DSO bytes after benchmarking')
 os.sched_setaffinity(0,original)
 corr=wire(correctness);(out/'correctness.json.gz').write_bytes(gzip.compress(corr,mtime=0,compresslevel=9));sam=wire(samples);(out/'samples.json.gz').write_bytes(gzip.compress(sam,mtime=0,compresslevel=9))
 report={'status':'ACTUAL_EXACT_SAME_SOURCE_MS_THREE_WAY_BENCHMARK','host_scope':'Dot Linux x86-64 actual Microsoft ABI native code, no Windows OS or independent physical LAN target','platform':platform.platform(),'pinned_cpu':cpu,'prior_process_affinity':sorted(original),'exact_report_pins':[{'file':p.parent.name+'/'+p.name,'sha256':v} for p,v in pins],'compiler':subprocess.check_output(['/usr/bin/cc','--version'],text=True).splitlines()[0],'bench_source_sha256':h(H/'bench.c'),'bench_binary_sha256':h(out/'bench.so'),'native_module_identities':identity_records,'exact_same_source_count':len(names),'original55_same_machine_full_baseline':len(O),'native_input_corpus_sha256':sha(wire(inputs)),'actual_full_abi_calls':len(names)*512*3,'actual_correctness_sha256':sha(corr),'actual_samples_sha256':sha(sam),'actual_timed_calls':sum(x['timed_calls'] for x in samples),'actual_warm_calls':len(samples)*512,'actual_samples':len(samples),'all57':stats(samples,names),'original55_only':stats(samples,sorted(O)),'graph_static':{n:{'full_text':len(bytes.fromhex(F[n]['actual_code_hex'])),'dense_text':len(bytes.fromhex(D[n]['actual_native_code_hex'])),'spill_text':len(bytes.fromhex(S[n]['actual_native_code_hex'])),'full_accesses':F[n]['actual_stack_accesses'],'dense_accesses':D[n]['stack_accesses'],'spill_accesses':len(S[n]['actual_stack_accesses'])} for n in names},'rounds':12,'permutations_each_graph_each_twice':True,'schedule':schedule,'no_speed_universal_claim':True,'no_ordinary_default_change':True,'actual_windows_execution':False,'production':False}
 (out/'report.json').write_bytes(wire(report));print(json.dumps({k:v for k,v in report.items() if k not in ('all57','original55_only','graph_static','schedule','native_module_identities')},sort_keys=True))
 for group in ('all57','original55_only'):
  for cmp,v in report[group].items():print(group,cmp,[(clock,x['aggregate_median_ratio'],x['aggregate_wins'],x['graph_median_wins'],x['graph_median_losses']) for clock,x in v.items()])
if __name__=='__main__':main()
