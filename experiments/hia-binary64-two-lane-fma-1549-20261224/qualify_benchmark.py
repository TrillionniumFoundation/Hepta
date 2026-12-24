"""Feature-matched packed FMA comparison with actual scalar and SIMD references."""
import argparse,ctypes as C,gzip,json,os,statistics,struct,sys,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
from decode import pin,require
from qualify import run,seal,wire
def main():
 p=argparse.ArgumentParser()
 for n in ('hepta','actual','pure','scalar','rustc','output'):p.add_argument('--'+n,type=Path,required=True)
 a=p.parse_args();out=a.output.resolve();require(not out.exists(),'fresh output');out.mkdir(mode=0o700);actual=a.actual.resolve();pure=a.pure.resolve();scalar=a.scalar.resolve();core=a.hepta.resolve();rraw=gzip.decompress((actual/'PUBLIC_REPORT.json.gz').read_bytes());r=json.loads(rraw)
 fixture=actual/'pairs.bin';raw=fixture.read_bytes();require(pin(raw)==r['dataset']['fixture'],'exact pair fixture');group=list(struct.iter_unpack('<8Q',raw[16:]));n=len(group);require(n==r['dataset']['pairs'],'all rows')
 old=json.loads(gzip.decompress((pure/'PUBLIC_REPORT.json.gz').read_bytes()));pureso=pure/'binary64_fma.x86_64.so';require(pin(pureso.read_bytes())==old['artifact_members'][pureso.name],'exact pure scalar')
 prior='fb880efb38bd7bad74828b4fe1c0e746479ceea7';pp='experiments/hia-binary64-hardware-fma-1549-20261224/';git=lambda *x:subprocess.check_output(['git','-C',str(core),*x]);oldraw=gzip.decompress(git('show',prior+':'+pp+'PUBLIC_REPORT.json.gz'));benchraw=gzip.decompress(git('show',prior+':'+pp+'ACTUAL_BENCHMARK.json.gz'));require(oldraw==gzip.decompress((scalar/'actual/PUBLIC_REPORT.json.gz').read_bytes()) and benchraw==gzip.decompress((scalar/'bench/ACTUAL_BENCHMARK.json.gz').read_bytes()),'exact previous scalar qualification and benchmark');sr=json.loads(oldraw);sb=json.loads(benchraw);require(sb['actual_base_report']==pin(oldraw),'prior scalar binding')
 scal=scalar/'actual/hw_fma_bits.x86_64.so';rrs=scalar/'bench/rust.so';ccs=scalar/'bench/cxx.so';pair=actual/'hw_fma_pair.x86_64.so';require(pin(scal.read_bytes())==sr['x64_loaded_consumers']['fma_bits']['linked'] and pin(scal.read_bytes())==sb['actual_sealed_images']['PacketHIA'] and pin(rrs.read_bytes())==sb['actual_sealed_images']['Rust'] and pin(ccs.read_bytes())==sb['actual_sealed_images']['CXX'] and pin(pair.read_bytes())==r['x64_loaded_consumers']['fma_pair']['linked'],'exact previous and current selected machine images')
 fl=C.CDLL(str(actual/'feature.so'));fl.fma_feature.argtypes=[C.POINTER(C.c_uint32),C.POINTER(C.c_uint64)];fl.fma_feature.restype=C.c_int;ecx=C.c_uint32();xcr=C.c_uint64();require(fl.fma_feature(C.byref(ecx),C.byref(xcr))==1,'unsupported FMA3/AVX before compiling feature reference')
 rr=out/'rust_pair.so';cc=out/'cxx_pair.so';bench=out/'benchmark';run([a.rustc.resolve(),'--edition=2024','--crate-type=cdylib','-C','opt-level=3','-C','panic=abort','-C','target-feature=+avx,+fma',HERE/'reference.rs','-o',rr]);run(['g++','-std=c++20','-O3','-shared','-fPIC','-fno-fast-math','-ffp-contract=off','-mavx','-mfma',HERE/'reference.cpp','-o',cc]);run(['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror',HERE/'benchmark.c','-ldl','-lm','-o',bench])
 class Pair(C.Structure):_fields_=[('lo',C.c_uint64),('hi',C.c_uint64)]
 class O(C.Structure):_fields_=[('result0',C.c_uint64),('result1',C.c_uint64),('sp_before',C.c_uint64),('sp_after',C.c_uint64),('gpr_ok',C.c_uint64),('before',C.c_uint32),('after',C.c_uint32),('original',C.c_uint32),('restored',C.c_uint32)]
 FN=C.CFUNCTYPE(Pair,*([C.c_uint64]*6));obs=C.CDLL(str(actual/'observer.so'));obs.observe_pair.argtypes=[FN,*([C.c_uint64]*6),C.c_uint32,C.POINTER(O)];obs.observe_pair.restype=C.c_int
 modes=list(map(int,r['actual_x64_modes']));canaries={};disasm={}
 for name,path in [('RustSIMD',rr),('CXXSIMD',cc)]:
  lib=C.CDLL(str(path));fn=FN(('pair_scoped',lib));cnt=0;abi=O()
  for i,row in enumerate(group):
   if i>=1024 and i%512:continue
   for m in modes:
    require(obs.observe_pair(fn,*row[:6],m,C.byref(abi))==0 and (abi.result0,abi.result1)==row[6:] and abi.before==abi.after==m and abi.original==abi.restored and abi.sp_before==abi.sp_after and abi.gpr_ok==1,'actual scoped SIMD reference mismatch '+str((name,i,m)));cnt+=1
  canaries[name]=cnt;disasm[name]={}
  for sym in ('pair_ref','pair_scoped'):
   dis=run(['objdump','-d','--disassemble='+sym,path]).decode();require(any('vfmadd' in l and 'pd' in l and '%xmm' in l for l in dis.splitlines()),'actual packed hardware FMA comparator required');disasm[name][sym]='\n'.join(dis.splitlines()[2:])+'\n'
 paths=[pureso,scal,pair,rrs,ccs,rr,cc];fds=[seal(p.read_bytes()) for p in paths]
 try:
  res=subprocess.run(list(map(str,[bench,*['/proc/self/fd/'+str(fd) for fd in fds],fixture,actual/'packets.bin'])),capture_output=True,timeout=120,pass_fds=tuple(fds));require(res.returncode==0 and not res.stderr,'actual bench failure '+res.stderr.decode(errors='replace')[-1000:])
 finally:
  for fd in fds:os.close(fd)
 lines=res.stdout.decode().splitlines();v=lines[1].split();require(v[:2]==['PASS','all_pairs'] and int(v[2])==n and int(v[4])==n*11 and lines[-1]=='PASS all pair checksums and packet loaded bytes pre/post','actual complete pair correctness')
 arms=('PureScalar','PacketScalar','PacketSIMD','RustScalar','CXXScalar','ScopedRustScalar','ScopedCXXScalar','RustSIMD','CXXSIMD','ScopedRustSIMD','ScopedCXXSIMD');by={c:{k:{} for k in arms} for c in (0,1)};samples=[];strata={}
 for line in lines[2:-1]:
  v2=line.split()
  if v2[0]=='STRATUM':_,c,total,timed=v2;strata[c]={'population':int(total),'timed_distinct_pairs':int(timed)}
  else:
   _,cat,rrr,slot,arm,count,cpu,wall,digest=v2;cat=int(cat);rrr=int(rrr);require(rrr not in by[cat][arm],'duplicate');by[cat][arm][rrr]=(int(cpu)/int(count),int(wall)/int(count));samples.append({'category':cat,'round':rrr,'slot':int(slot),'arm':arm,'pairs':int(count),'process_cpu_ns':int(cpu),'wall_ns':int(wall),'checksum':digest})
 require(len(samples)==242 and all(len(by[c][k])==11 for c in (0,1) for k in arms),'complete balanced')
 perf={}
 for c in (0,1):
  b=by[c];perf['all_normal_inputs' if c else 'non_normal_input']={'median_cpu_ns_per_pair':{k:statistics.median(v[0] for v in b[k].values()) for k in arms},'median_wall_ns_per_pair':{k:statistics.median(v[1] for v in b[k].values()) for k in arms},'paired_packet_SIMD_over':{k:statistics.median(b['PacketSIMD'][i][0]/b[k][i][0] for i in range(11)) for k in arms if k!='PacketSIMD'}}
 report={'status':'ACTUAL_MATCHED_TWO_LANE_FMA_SCALAR_AND_SIMD_BENCHMARK_PASS','scope':'Each arm returns exact pair of fused canonical results. Separate scalar arms two independent exact prior calls; compiler SIMD uses actual packed FMA target features; scoped comparators preserve one environment per pair, scalar scoped per lane. Unscoped caller RNE. Exact all original pairs checked, alternate mode pairs for preserving arms, independent scoped SIMD ABI tests; 8192 evenly spaced pairs per stratum, 11 balanced rotations, shared virtual host timing noise. No universal claim.','actual_base_report':pin(rraw),'actual_old_scalar_report':pin(oldraw),'actual_old_scalar_benchmark_report':pin(benchraw),'actual_fixture':pin(raw),'actual_feature':{'CPUID_ECX':hex(ecx.value),'XCR0':hex(xcr.value)},'actual_compiler_SIMD_disassembly':disasm,'actual_compiler_SIMD_mode_ABI':canaries,'actual_correctness_pair_calls':n*11,'actual_additional_preserving_mode_pairs':int(v[6]),'actual_sealed_images':{k:pin(p.read_bytes()) for k,p in zip(('PureScalar','PacketScalar','PacketSIMD','RustScalar','CXXScalar','RustSIMD','CXXSIMD'),paths)},'actual_strata':strata,'actual_environment':lines[0],'actual_samples':samples,'actual_performance':perf,'actual_stdout':pin(res.stdout),'actual_terminal':lines[-1],'universal_performance_claim':False}
 b=wire(report);require(not any(v in b for v in (b'/workspace/',b'/home/',b'/tmp/')),'private path');(out/'ACTUAL_BENCHMARK.json.gz').write_bytes(gzip.compress(b,mtime=0));print(json.dumps({'report':pin(b),'canaries':canaries,'mode_pairs':int(v[6]),'perf':perf,'strata':strata},sort_keys=True))
if __name__=='__main__':main()
