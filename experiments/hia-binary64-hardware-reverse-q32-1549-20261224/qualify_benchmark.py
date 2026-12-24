"""Separate measured reverse conversion comparison, source/ABI same as #1652."""
import argparse,ctypes as C,gzip,json,os,statistics,struct,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
from decode import NAMES,pin,require
from qualify import wire,run,seal
def main():
 p=argparse.ArgumentParser()
 for key in ['hepta','actual','prior','rustc','output']:p.add_argument('--'+key,type=Path,required=True)
 a=p.parse_args();out=a.output.resolve();require(not out.exists(),'fresh output');out.mkdir(mode=0o700);actual=a.actual.resolve();prior=a.prior.resolve();rust=a.rustc.resolve();report=json.loads(gzip.decompress((actual/'PUBLIC_REPORT.json.gz').read_bytes()));old=json.loads((prior/'PUBLIC_REPORT.json').read_bytes());pure=prior/'binary64_integer_q32.x86_64.so';require(pin(pure.read_bytes())==old['actual_x64_shared'],'prior exact pure library')
 paths=[actual/('hw_'+name+'.x86_64.so') for name in NAMES];require(all(pin(p.read_bytes())==report['x64_loaded_consumers'][n]['linked'] for p,n in zip(paths,NAMES)),'actual qualified packet library pins')
 fixture=actual/'reverse.bin';rows=fixture.read_bytes()[16:];require(pin(rows)==report['reverse_packed'],'prior exact forward rows')
 rr=out/'rust.so';cc=out/'cxx.so';bench=out/'benchmark';obp=out/'observer_reference.so'
 run([rust,'--edition=2024','--crate-type=cdylib','-C','opt-level=3','-C','panic=abort',HERE/'reference.rs','-o',rr]);run(['g++','-std=c++20','-O3','-shared','-fPIC','-fno-fast-math','-ffp-contract=off',HERE/'reference.cpp','-o',cc]);run(['gcc','-shared','-fPIC','-O2','-fomit-frame-pointer','-msse2','-Wall','-Wextra','-Werror',HERE/'observer_reference.c','-o',obp]);run(['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror',HERE/'benchmark.c','-ldl','-lm','-o',bench])
 # Actual independent scoped comparators must survive the same modes and
 # preserve complete caller MXCSR/ABI, not merely match RNE defaults.
 class O(C.Structure):_fields_=[('result',C.c_uint64),('sp_before',C.c_uint64),('sp_after',C.c_uint64),('gpr_ok',C.c_uint64),('before',C.c_uint32),('after',C.c_uint32),('original',C.c_uint32),('restored',C.c_uint32)]
 FNS=[C.CFUNCTYPE(C.c_uint32,C.c_uint64),C.CFUNCTYPE(C.c_uint64,C.c_uint64)];obs=C.CDLL(str(obp));observers=[obs.observe_status,obs.observe_value]
 for fn,ft in zip(observers,FNS):fn.argtypes=[ft,C.c_uint64,C.c_uint32,C.POINTER(O)];fn.restype=C.c_int
 modes=list(map(int,report['actual_x64_modes']));canaries={};disasm={}
 for name,path in [('ScopedRust',rr),('ScopedCXX',cc)]:
  lib=C.CDLL(str(path));canaries[name]={};disasm[name]={}
  for op,n in enumerate(NAMES):
   fn=FNS[op&1](('scope_'+n,lib));cnt=0;abi=O()
   for i,row in enumerate(struct.iter_unpack('<7Q',rows)):
    if i>=512 and i%1024:continue
    for m in modes:
     require(observers[op&1](fn,row[0],m,C.byref(abi))==0 and abi.result==row[op+1] and abi.before==abi.after==m and abi.original==abi.restored and abi.sp_before==abi.sp_after and abi.gpr_ok==1,'scoped comparator result/ABI/environment mismatch '+str((name,n,i,m)));cnt+=1
   canaries[name][n]=cnt
   # Record exact compiler disassembly with paths removed, after actual mode controls.
   dis=run(['objdump','-d','--disassemble=scope_'+n,path]).decode();disasm[name][n]='\n'.join(dis.splitlines()[2:])+'\n'
 fds=[seal(p.read_bytes()) for p in [pure,rr,cc,*paths]]
 try:
  cmd=[bench,*['/proc/self/fd/'+str(fd) for fd in fds],fixture,actual/'packets.bin'];r=subprocess.run(list(map(str,cmd)),capture_output=True,timeout=180,pass_fds=tuple(fds));require(r.returncode==0 and not r.stderr,'benchmark terminal '+r.stderr.decode(errors='replace')[-500:])
 finally:
  for fd in fds:os.close(fd)
 lines=r.stdout.decode().splitlines();require(lines[1]=='PASS all_rows 126054 calls 4537944' and lines[-1]=='PASS all expected checksums and packet loaded bytes pre/post','actual bench output')
 arms=('PureHIA','PacketHIA','Rust','CXX','ScopedRust','ScopedCXX');samples=[];by={n:{c:{k:{} for k in arms} for c in ('valid','refusal')} for n in NAMES}
 for line in lines[2:-1]:
  _,n,cat,rrr,slot,arm,calls,cpu,wall,digest=line.split();row={'op':n,'category':cat,'round':int(rrr),'slot':int(slot),'arm':arm,'calls':int(calls),'process_cpu_ns':int(cpu),'wall_ns':int(wall),'checksum':digest};samples.append(row);require(int(rrr) not in by[n][cat][arm],'duplicate');by[n][cat][arm][int(rrr)]=(int(cpu)/int(calls),int(wall)/int(calls))
 require(len(samples)==432 and all(len(by[n][cat][k])==6 for n in NAMES for cat in ('valid','refusal') for k in arms),'balanced counter samples')
 perf={}
 for n in NAMES:
  perf[n]={}
  for cat in ('valid','refusal'):
   a=by[n][cat]
   perf[n][cat]={'median_cpu_ns_per_call':{k:statistics.median(x[0] for x in a[k].values()) for k in arms},'median_wall_ns_per_call':{k:statistics.median(x[1] for x in a[k].values()) for k in arms},'paired_packet_over':{k:statistics.median(a['PacketHIA'][r][0]/a[k][r][0] for r in range(6)) for k in arms if k!='PacketHIA'}}
 report={'status':'ACTUAL_BALANCED_REVERSE_RAW_BITS_BENCHMARK_PASS','scope':'Six pure #1652 vs native packet vs compiler-generated typed u32 status/u64 value same raw-input FFI boundary; exact all 126054 rows before timing, evenly spaced 8192 valid and 8192 refusal rows independently, six balanced orders, 32 pure repeats vs256 other arms to amortize overhead. CPU and wall kept separately; shared virtual host noise, some CPU>wall, no universal ranking. Scoped references save/restore environment, unscoped run under caller RNE only.','base_qualification_report':pin(gzip.decompress((actual/'PUBLIC_REPORT.json.gz').read_bytes())),'actual_exact_reverse_fixture':pin(fixture.read_bytes()),'actual_images':{k:pin(p.read_bytes()) for k,p in zip(('PureHIA','Rust_unscoped_scoped','CXX_unscoped_scoped',*NAMES),(pure,rr,cc,*paths))},'actual_sealed_input_images':True,'actual_mode_controls':canaries,'actual_compiler_scope_disassembly':disasm,'actual_correctness_calls_all_arms':4537944,'actual_environment':lines[0],'actual_samples':samples,'actual_performance':perf,'actual_stdout':pin(r.stdout),'actual_terminal':lines[-1],'rustc_version':run([rust,'--version']).decode().strip(),'gxx_version':run(['g++','--version']).decode().splitlines()[0],'typed_admission_changed':False,'universal_performance_claim':False}
 b=wire(report);require(not any(s in b for s in [b'/workspace/',b'/home/',b'/tmp/']),'private path');(out/'ACTUAL_BENCHMARK.json.gz').write_bytes(gzip.compress(b,mtime=0));print(json.dumps({'report':pin(b),'performance':perf,'canaries':canaries},sort_keys=True))
if __name__=='__main__':main()
