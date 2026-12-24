"""Exact original raw code classifier/partial order six-arm matched benchmark."""
import argparse,ctypes as C,gzip,json,os,statistics,struct,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
from decode import NAMES,pin,require
from qualify import wire,run,seal
def main():
 p=argparse.ArgumentParser()
 for k in ('actual','prior','rustc','output'):p.add_argument('--'+k,type=Path,required=True)
 a=p.parse_args();out=a.output.resolve();require(not out.exists(),'fresh output');out.mkdir(mode=0o700);actual=a.actual.resolve();prior=a.prior.resolve();rust=a.rustc.resolve();rraw=gzip.decompress((actual/'PUBLIC_REPORT.json.gz').read_bytes());r=json.loads(rraw);old=json.loads((prior/'PUBLIC_SUMMARY.json').read_bytes());pure=prior/'binary64_class_order.x86_64.so';require(pin(pure.read_bytes())==old['actual_x64_shared'],'prior exact pure library')
 paths=[actual/('hw_'+n+'.x86_64.so') for n in NAMES];require(all(pin(p.read_bytes())==r['x64_loaded_consumers'][n]['linked'] for p,n in zip(paths,NAMES)),'exact packet image')
 fixture=actual/'order.bin';raw=fixture.read_bytes();require(pin(raw)==r['actual_fixture'] and raw[:8]==b'HIACMPO1','exact fixture');groups=[];off=8
 for n in NAMES:
  count=struct.unpack_from('<Q',raw,off)[0];off+=8;require(count==r['actual_rows'][n],'exact rows');groups.append(list(struct.iter_unpack('<3Q',raw[off:off+24*count])));off+=24*count
 require(off==len(raw),'complete fixture')
 rr=out/'rust.so';cc=out/'cxx.so';bench=out/'benchmark';obp=out/'observer_reference.so'
 run([rust,'--edition=2024','--crate-type=cdylib','-C','opt-level=3','-C','panic=abort',HERE/'reference.rs','-o',rr]);run(['g++','-std=c++20','-O3','-shared','-fPIC','-fno-fast-math','-ffp-contract=off',HERE/'reference.cpp','-o',cc]);run(['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror',HERE/'benchmark.c','-ldl','-lm','-o',bench]);run(['gcc','-shared','-fPIC','-O2','-fomit-frame-pointer','-msse2','-Wall','-Wextra','-Werror',HERE/'observer_reference.c','-o',obp])
 class O(C.Structure):_fields_=[('result',C.c_uint64),('sp_before',C.c_uint64),('sp_after',C.c_uint64),('gpr_ok',C.c_uint64),('before',C.c_uint32),('after',C.c_uint32),('original',C.c_uint32),('restored',C.c_uint32)]
 FN=[C.CFUNCTYPE(C.c_uint32,C.c_uint64),C.CFUNCTYPE(C.c_uint32,C.c_uint64,C.c_uint64)];obs=C.CDLL(str(obp));ob=[obs.observe_class,obs.observe_order]
 for i,o in enumerate(ob):o.argtypes=[FN[i]]+[C.c_uint64]*(i+1)+[C.c_uint32,C.POINTER(O)];o.restype=C.c_int
 modes=list(map(int,r['actual_x64_modes']));canaries={};disasm={}
 for name,path in [('ScopedRust',rr),('ScopedCXX',cc)]:
  lib=C.CDLL(str(path));canaries[name]={};disasm[name]={}
  for op,n in enumerate(NAMES):
   fn=FN[op](('scope_'+n,lib));cnt=0;abi=O()
   for i,row in enumerate(groups[op]):
    if i>=512 and i%1024:continue
    for m in modes:
     require(ob[op](fn,*row[:op+1],m,C.byref(abi))==0 and abi.result==row[2] and abi.before==abi.after==m and abi.original==abi.restored and abi.sp_before==abi.sp_after and abi.gpr_ok==1,'scoped result/ABI/env mismatch '+str((name,n,i,m)));cnt+=1
   canaries[name][n]=cnt;dis=run(['objdump','-d','--disassemble=scope_'+n,path]).decode();disasm[name][n]='\n'.join(dis.splitlines()[2:])+'\n'
 fds=[seal(p.read_bytes()) for p in [pure,rr,cc,*paths]]
 try:
  result=subprocess.run(list(map(str,[bench,*['/proc/self/fd/'+str(fd) for fd in fds],fixture,actual/'packets.bin'])),capture_output=True,timeout=120,pass_fds=tuple(fds));require(result.returncode==0 and not result.stderr,'bench refusal '+result.stderr.decode(errors='replace')[-500:])
 finally:
  for fd in fds:os.close(fd)
 lines=result.stdout.decode().splitlines();require(lines[-1]=='PASS all expected checksums and packet loaded bytes pre/post','bench terminal')
 arms=('PureHIA','PacketHIA','Rust','CXX','ScopedRust','ScopedCXX');samples=[];strata={};counts={};by={n:{cat:{k:{} for k in arms} for cat in (0,1)} for n in NAMES}
 for line in lines[1:-1]:
  v=line.split()
  if v[0]=='PASS':_,n,_,rows,_,calls=v;counts[n]={'rows':int(rows),'calls':int(calls)}
  elif v[0]=='STRATUM':_,n,cat,total,timed=v;strata[n+':'+cat]={'population':int(total),'timed_distinct_rows':int(timed)}
  else:
   _,n,cat,rrr,slot,arm,calls,cpu,wall,digest=v;cat=int(cat);row={'op':n,'category':cat,'round':int(rrr),'slot':int(slot),'arm':arm,'calls':int(calls),'process_cpu_ns':int(cpu),'wall_ns':int(wall),'checksum':digest};samples.append(row);require(int(rrr) not in by[n][cat][arm],'duplicate');by[n][cat][arm][int(rrr)]=(int(cpu)/int(calls),int(wall)/int(calls))
 require(len(samples)==144 and all(len(by[n][cat][k])==6 for n in NAMES for cat in (0,1) for k in arms) and all(counts[n]=={'rows':r['actual_rows'][n],'calls':r['actual_rows'][n]*6} for n in NAMES),'complete balanced timings')
 perf={}
 for n in NAMES:
  perf[n]={}
  for cat in (0,1):
   k=by[n][cat];label=('normal' if cat else 'non_normal') if n=='classify' else ('unordered' if cat else 'ordered')
   perf[n][label]={'median_cpu_ns_per_call':{arm:statistics.median(x[0] for x in k[arm].values()) for arm in arms},'median_wall_ns_per_call':{arm:statistics.median(x[1] for x in k[arm].values()) for arm in arms},'paired_packet_over':{arm:statistics.median(k['PacketHIA'][i][0]/k[arm][i][0] for i in range(6)) for arm in arms if arm!='PacketHIA'}}
 report={'status':'ACTUAL_MATCHED_RAW_CLASS_AND_PARTIAL_ORDER_BENCHMARK_PASS','scope':'Exact prior pure and HIA packets against compiler generated Rust/C++ raw u64 inputs u32 result, correct arity per operation. Scope comparators preserve MXCSR; unscoped run only caller RNE. All exact rows checked first; separate strata classify normal vs nonnormal, partial_order ordered vs unordered; up to8192 evenly spaced distinct rows per category, balanced six rotations and bounded repeats; CPU/wall retained separately, shared virtual host noise. Classification packet requires no FP scope; scoped reference has extra save/restore and unscoped reference also retained. No universal claim.','base_qualification_report':pin(rraw),'actual_fixture':pin(raw),'actual_all_correctness':counts,'actual_mode_controls':canaries,'actual_disassembly':disasm,'actual_sealed_images':{n:pin(p.read_bytes()) for n,p in zip(('PureHIA','Rust','CXX',*NAMES),(pure,rr,cc,*paths))},'actual_environment':lines[0],'actual_strata':strata,'actual_samples':samples,'actual_performance':perf,'actual_stdout':pin(result.stdout),'actual_terminal':lines[-1],'rustc_version':run([rust,'--version']).decode().strip(),'gxx_version':run(['g++','--version']).decode().splitlines()[0],'ordinary_typed_admission_changed':False,'universal_performance_claim':False}
 b=wire(report);require(not any(s in b for s in [b'/workspace/',b'/home/',b'/tmp/']),'private paths');(out/'ACTUAL_BENCHMARK.json.gz').write_bytes(gzip.compress(b,mtime=0));print(json.dumps({'report':pin(b),'strata':strata,'performance':perf,'canaries':canaries},sort_keys=True))
if __name__=='__main__':main()
