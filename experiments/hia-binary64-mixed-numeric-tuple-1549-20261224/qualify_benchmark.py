"""Same exact raw operation groups: new tuple vs existing individual packets,
pure stock HIA and existing separately scoped/unscoped Rust/C++ comparators."""
import argparse,gzip,json,os,statistics,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
from compose import FWD,REV,ORD,FP,RP,OP,pin,require,git
from qualify import wire,run,seal
def main():
 p=argparse.ArgumentParser()
 for n in ['hepta','actual','forward','reverse','order','pure-conversion','pure-order','output']:p.add_argument('--'+n,type=Path,required=True)
 a=p.parse_args();out=a.output.resolve();require(not out.exists(),'fresh output');out.mkdir(mode=0o700);core=a.hepta.resolve();actual=a.actual.resolve();rraw=gzip.decompress((actual/'PUBLIC_REPORT.json.gz').read_bytes());r=json.loads(rraw);fixture=actual/'tuple.bin';require(pin(fixture.read_bytes())==r['dataset']['fixture'],'exact tuple fixture')
 # Independent custody of exact previous compiler artifacts and separate
 # packet binaries from their immutable qualification/benchmark reports.
 lanes=[(FWD,FP,a.forward.resolve(),'actual','bench-final'),(REV,RP,a.reverse.resolve(),'actual','bench-final'),(ORD,OP,a.order.resolve(),'actual-payload-expanded','bench-payload-expanded')]
 meta=[];all_paths=[];names=['u64','i64_q32','u64_status','u64_value','i64_q32_status','i64_q32_value','classify','partial_order'];i=0;rustpaths=[];cxxpaths=[];prior_pins={}
 for ref,prefix,path,act,bench in lanes:
  report=gzip.decompress(git(core,ref,prefix+'ACTUAL_BENCHMARK.json.gz'));require(report==gzip.decompress((path/bench/'ACTUAL_BENCHMARK.json.gz').read_bytes()),'exact prior benchmark report');j=json.loads(report);pmap=j.get('actual_images') or j['actual_sealed_images'];pr=gzip.decompress(git(core,ref,prefix+'PUBLIC_REPORT.json.gz'));require(j['base_qualification_report']==pin(pr),'prior exact qualification bind');pj=json.loads(pr)
  prior_pins[ref]={'benchmark':pin(report),'qualification':pin(pr)}
  count=2 if ref!=REV else 4
  for name in names[i:i+count]:
   path2=path/act/('hw_'+name+'.x86_64.so');require(pin(path2.read_bytes())==pmap[name] and pin(path2.read_bytes())==pj['x64_loaded_consumers'][name]['linked'],'exact separate packet image');all_paths.append(path2)
  i+=count
  rp=path/bench/'rust.so';cp=path/bench/'cxx.so';require(pin(rp.read_bytes())==pmap.get('Rust_unscoped_scoped',pmap.get('Rust')) and pin(cp.read_bytes())==pmap.get('CXX_unscoped_scoped',pmap.get('CXX')),'exact separate compiler image');rustpaths.append(rp);cxxpaths.append(cp)
 batch=actual/'mixed_batch.x86_64.so';require(pin(batch.read_bytes())==r['artifact_members'][batch.name],'exact batch linked image')
 pure=a.pure_conversion.resolve()/'binary64_integer_q32.x86_64.so';pureo=a.pure_order.resolve()/'binary64_class_order.x86_64.so'
 pc=json.loads(git(core,'a8b1b033f61a272cf51491cd2fec29ad4de48bb1','experiments/hia-binary64-integer-q32-1549-20261224/PUBLIC_REPORT.json'));po=json.loads(git(core,'452807ef5013df89eccb1672aaa6de34cc153ebb','experiments/hia-binary64-class-order-1549-20261224/PUBLIC_SUMMARY.json'));require(pin(pure.read_bytes())==pc['actual_x64_shared'] and pin(pureo.read_bytes())==po['actual_x64_shared'],'exact pure input images')
 paths=[batch,*all_paths,pure,pureo,*rustpaths,*cxxpaths];require(len(paths)==17,'exact image inventory')
 exe=out/'benchmark';run(['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror',HERE/'benchmark.c',HERE/'observer_x64.S','-ldl','-lm','-o',exe])
 fds=[seal(p.read_bytes()) for p in paths]
 try:
  cmd=[exe,*['/proc/self/fd/'+str(fd) for fd in fds],fixture,actual/'packets.bin'];res=subprocess.run(list(map(str,cmd)),capture_output=True,timeout=120,pass_fds=tuple(fds));require(res.returncode==0 and not res.stderr,'actual bench refusal '+res.stderr.decode(errors='replace')[-1200:])
 finally:
  for fd in fds:os.close(fd)
 lines=res.stdout.decode().splitlines();require(lines[-1]=='PASS all tuple checksums and batch loaded bytes pre/post','actual terminal');v=lines[1].split();require(v[:2]==['PASS','all_rows'] and int(v[2])==r['dataset']['rows'] and int(v[4])==r['dataset']['rows']*7,'actual all tuple correctness counts')
 mode_count=int(v[6]);arms=('Batch','SeparatePacket','PureHIA','Rust','CXX','ScopedRust','ScopedCXX');by={cat:{k:{} for k in arms} for cat in (0,1)};samples=[];strata={}
 for line in lines[2:-1]:
  v=line.split()
  if v[0]=='STRATUM':_,cat,total,timed=v;strata[cat]={'population':int(total),'timed_distinct_rows':int(timed)}
  else:
   _,cat,rr,slot,arm,n,cpu,wall,digest=v;cat=int(cat);rr=int(rr);require(rr not in by[cat][arm],'duplicate');by[cat][arm][rr]=(int(cpu)/int(n),int(wall)/int(n));samples.append({'category':cat,'round':rr,'slot':int(slot),'arm':arm,'tuples':int(n),'process_cpu_ns':int(cpu),'wall_ns':int(wall),'checksum':digest})
 require(len(samples)==98 and all(len(by[c][k])==7 for c in (0,1) for k in arms),'complete balanced timing')
 perf={}
 for cat in (0,1):
  b=by[cat];perf['any_refusal' if cat else 'both_reverse_OK']={'median_cpu_ns_per_tuple':{k:statistics.median(v[0] for v in b[k].values()) for k in arms},'median_wall_ns_per_tuple':{k:statistics.median(v[1] for v in b[k].values()) for k in arms},'paired_batch_over':{k:statistics.median(b['Batch'][i][0]/b[k][i][0] for i in range(7)) for k in arms if k!='Batch'}}
 report={'status':'ACTUAL_MIXED_NUMERIC_TUPLE_SEPARATE_PACKET_AND_COMPILER_BENCHMARK_PASS','scope':'Exact eight scalar operations represented in five-result register tuple; same outputs for all seven arms. Batch has one scoped FP environment; separate packets and scoped compiler functions enter per scalar operation, unscoped requires caller RNE. Correctness all rows and scoped mode-canary per arm; balanced seven rotations each valid/refusal stratum, same8192 sampled tuples per arm. Shared-host CPU/wall noise retained. No universal claim.','actual_base_report':pin(rraw),'actual_prior_reports':prior_pins,'actual_fixture':pin(fixture.read_bytes()),'actual_all_arm_tuples':r['dataset']['rows']*7,'actual_additional_mode_tuples':mode_count,'actual_sealed_images':{str(i):pin(p.read_bytes()) for i,p in enumerate(paths)},'actual_strata':strata,'actual_environment':lines[0],'actual_samples':samples,'actual_performance':perf,'actual_stdout':pin(res.stdout),'actual_terminal':lines[-1],'universal_performance_claim':False}
 raw=wire(report);(out/'ACTUAL_BENCHMARK.json.gz').write_bytes(gzip.compress(raw,mtime=0));print(json.dumps({'report':pin(raw),'perf':perf,'strata':strata,'mode_tuples':mode_count},sort_keys=True))
if __name__=='__main__':main()
