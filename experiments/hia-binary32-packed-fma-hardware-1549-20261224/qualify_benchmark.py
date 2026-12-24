"""Actual FMA-only comparison, exact feature gate and same fused raw ABI."""
import argparse,ctypes as C,gzip,json,os,statistics,struct,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
from decode import pin,require
from qualify import run,seal,wire
def main():
 p=argparse.ArgumentParser()
 for n in ('actual','prior','rustc','output'):p.add_argument('--'+n,type=Path,required=True)
 a=p.parse_args();out=a.output.resolve();require(not out.exists(),'fresh output');out.mkdir(mode=0o700);actual=a.actual.resolve();prior=a.prior.resolve();rraw=gzip.decompress((actual/'PUBLIC_REPORT.json.gz').read_bytes());r=json.loads(rraw);old=json.loads(gzip.decompress((prior/'PUBLIC_REPORT.json.gz').read_bytes()));fixture=prior/'fma32.bin';raw=fixture.read_bytes();require(pin(raw)==r['actual_fixture'],'exact fused fixture');group=list(struct.iter_unpack('<4Q',raw[16:]));pure=prior/'binary32_packed_fma.x86_64.so';pkt=actual/'hw_fp32_packed_fma.x86_64.so';require(pin(pure.read_bytes())==old['artifact_members'][pure.name] and pin(pkt.read_bytes())==r['x64_loaded_consumers']['fp32_packed_fma']['linked'],'exact tested native images')
 # Recheck actual host CPU/OS FMA state before compiling and invoking
 # compiler references with explicit FMA3/AVX target options.
 fl=C.CDLL(str(actual/'feature.so'));fl.fma_feature.argtypes=[C.POINTER(C.c_uint32),C.POINTER(C.c_uint64)];fl.fma_feature.restype=C.c_int;ecx=C.c_uint32();xcr=C.c_uint64();require(fl.fma_feature(C.byref(ecx),C.byref(xcr))==1,'unsupported FMA feature; no hardware comparison')
 rr=out/'rust.so';cc=out/'cxx.so';bench=out/'benchmark';run([a.rustc.resolve(),'--edition=2024','--crate-type=cdylib','-C','opt-level=3','-C','panic=abort','-C','target-feature=+avx,+fma',HERE/'reference.rs','-o',rr]);run(['g++','-std=c++20','-O3','-shared','-fPIC','-fno-fast-math','-ffp-contract=off','-mavx','-mfma',HERE/'reference.cpp','-o',cc]);run(['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror',HERE/'benchmark.c','-ldl','-lm','-o',bench])
 class O(C.Structure):_fields_=[('result',C.c_uint64),('sp_before',C.c_uint64),('sp_after',C.c_uint64),('gpr_ok',C.c_uint64),('before',C.c_uint32),('after',C.c_uint32),('original',C.c_uint32),('restored',C.c_uint32)]
 FN=C.CFUNCTYPE(C.c_uint64,C.c_uint64,C.c_uint64,C.c_uint64);obs=C.CDLL(str(actual/'observer.so'));obs.observe_leaf.argtypes=[FN,C.c_uint64,C.c_uint64,C.c_uint64,C.c_uint32,C.POINTER(O)];obs.observe_leaf.restype=C.c_int
 modes=list(map(int,r['actual_x64_modes']));canaries={};disasm={}
 for name,path in [('Rust',rr),('CXX',cc)]:
  lib=C.CDLL(str(path));fn=FN(('fma_scoped',lib));cnt=0;abi=O()
  for i,row in enumerate(group):
   if i>=1024 and i%512:continue
   for m in modes:
    require(obs.observe_leaf(fn,*row[:3],m,C.byref(abi))==0 and abi.result==row[3] and abi.before==abi.after==m and abi.original==abi.restored and abi.sp_before==abi.sp_after and abi.gpr_ok==1,'actual scoped reference mismatch '+str((name,i,m)));cnt+=1
  canaries[name]=cnt;disasm[name]={}
  for symbol in ('fma_ref','fma_scoped'):
   dis=run(['objdump','-d','--disassemble='+symbol,path]).decode();require(any('vfmadd' in line and 'ps' in line and '%xmm' in line for line in dis.splitlines()),'actual comparator must use packed hardware binary32 FMA');disasm[name][symbol]='\n'.join(dis.splitlines()[2:])+'\n'
 fds=[seal(p.read_bytes()) for p in (pure,pkt,rr,cc)]
 try:
  cmd=[bench,*['/proc/self/fd/'+str(fd) for fd in fds],fixture,actual/'packets.bin'];res=subprocess.run(list(map(str,cmd)),capture_output=True,timeout=120,pass_fds=tuple(fds));require(res.returncode==0 and not res.stderr,'actual bench failure '+res.stderr.decode(errors='replace')[-1000:])
 finally:
  for fd in fds:os.close(fd)
 lines=res.stdout.decode().splitlines();require(lines[1]=='PASS all_rows 151077 calls 906462' and lines[-1]=='PASS all fused checksums and packet loaded bytes pre/post','complete correctness/terminal')
 arms=('PureHIA','PacketHIA','Rust','CXX','ScopedRust','ScopedCXX');by={c:{k:{} for k in arms} for c in (0,1)};samples=[];strata={}
 for line in lines[2:-1]:
  v=line.split()
  if v[0]=='STRATUM':_,c,total,n=v;strata[c]={'population':int(total),'timed_distinct_rows':int(n)}
  else:
   _,cat,rrr,slot,arm,n,cpu,wall,digest=v;cat=int(cat);rrr=int(rrr);require(rrr not in by[cat][arm],'duplicate');by[cat][arm][rrr]=(int(cpu)/int(n),int(wall)/int(n));samples.append({'category':cat,'round':rrr,'slot':int(slot),'arm':arm,'calls':int(n),'process_cpu_ns':int(cpu),'wall_ns':int(wall),'checksum':digest})
 require(len(samples)==72 and all(len(by[c][k])==6 for c in (0,1) for k in arms),'balanced complete')
 perf={}
 for c in (0,1):
  b=by[c];perf['all_normal_inputs' if c else 'non_normal_input']={'median_cpu_ns_per_call':{k:statistics.median(v[0] for v in b[k].values()) for k in arms},'median_wall_ns_per_call':{k:statistics.median(v[1] for v in b[k].values()) for k in arms},'paired_packet_over':{k:statistics.median(b['PacketHIA'][i][0]/b[k][i][0] for i in range(6)) for k in arms if k!='PacketHIA'}}
 report={'status':'ACTUAL_FEATURE_MATCHED_PACKED_BINARY32_FMA_BENCHMARK_PASS','scope':'Same raw packed u64 input/output, two exact binary32 fused lanes with independent canonical NaN; actual packed Rust/C++ intrinsic FMA comparators explicitly feature enabled after actual FMA3 OS check, scoped and unscoped distinct. Exact all rows tested before timing; 8192 evenly spaced rows per normal/edge stratum, six balanced rotations. Shared virtual host CPU/wall noise, no universal ranking or typed FP admission.','actual_base_report':pin(rraw),'actual_fixture':pin(raw),'actual_reference_feature':{'CPUID_ECX':hex(ecx.value),'XCR0':hex(xcr.value)},'actual_reference_disassembly':disasm,'actual_mode_checks_each':canaries,'actual_all_arm_correctness_calls':906462,'actual_sealed_images':{k:pin(p.read_bytes()) for k,p in zip(('PureHIA','PacketHIA','Rust','CXX'),(pure,pkt,rr,cc))},'actual_environment':lines[0],'actual_strata':strata,'actual_samples':samples,'actual_performance':perf,'actual_stdout':pin(res.stdout),'actual_terminal':lines[-1],'universal_performance_claim':False}
 b=wire(report);require(not any(s in b for s in (b'/workspace/',b'/home/',b'/tmp/')),'private path');(out/'ACTUAL_BENCHMARK.json.gz').write_bytes(gzip.compress(b,mtime=0));print(json.dumps({'report':pin(b),'canaries':canaries,'performance':perf,'strata':strata},sort_keys=True))
if __name__=='__main__':main()
