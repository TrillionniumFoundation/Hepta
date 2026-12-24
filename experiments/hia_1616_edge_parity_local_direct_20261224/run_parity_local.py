"""Actual local #1616 Direct baseline/source parity vs local like-for-like Rust/C++."""
import json,hashlib,os,platform,statistics,struct,subprocess,sys,shutil,time
from pathlib import Path
from run_parity import make_inputs,sections,link,NAMES,SRC,sha,wire,need,PROOF_SHA
def direct_artifact(c,source,label,d,ld,q):
 from hepta.hia_program_native import build_program_machine
 from hepta.object_symbols import inspect_object_symbols
 obj=d/(label+'.o');so=d/(label+'.so')
 t=time.process_time_ns();a=build_program_machine(c,obj,kind='object');cpu=time.process_time_ns()-t
 raw=obj.read_bytes();need(sha(raw)==a['artifact_sha256']==a['object_sha256'] and a['claims']['direct_machine_code'] and not a['claims']['fallback_used'] and not a['claims']['self_hosted'] and not a['claims']['backend_refinement_proved'],'actual ordinary Direct object only')
 inv=inspect_object_symbols(raw,'ELF64',62);need(inv['defined']==frozenset(('edge_swap',)) and inv['undefined']==frozenset(('abort',)),'exact original Direct scalar external ABI')
 b=build_program_machine(c,so,kind='shared',linker=str(ld));linked=so.read_bytes()
 need(b['object_sha256']==a['object_sha256'] and b['claims']['external_linker_used'] and b['binary_inventory']['unresolved_imports']==['abort'] and b['toolchain']['role']=='link_generated_object_only','original Direct object/shared linker path')
 o=sections(raw);l=sections(linked);ot=o['.text'];lt=l['.text'];text=raw[ot[4]:ot[4]+ot[5]];linktext=linked[lt[4]:lt[4]+lt[5]];need(len(text)==len(linktext),'actual full text extent')
 def symbols(data,ss,st):
  names=data[st[4]:st[4]+st[5]];out=[]
  for i in range(ss[4],ss[4]+ss[5],24):
   n,info,other,si,v,z=struct.unpack_from('<IBBHQQ',data,i);out.append((names[n:names.index(b'\0',n)].decode(),v,si))
  return out
 syms=symbols(raw,o['.symtab'],o['.strtab']);dyn=symbols(linked,l['.dynsym'],l['.dynstr']);plt=l['.plt'];rp=l['.rela.plt']
 need(plt[5]==32 and rp[5]==24,'sole original abort PLT');off,info,add=struct.unpack_from('<QQq',linked,rp[4]);need(info&0xffffffff==7 and dyn[info>>32][0]=='abort' and add==0,'sole dynamic import')
 pl=linked[plt[4]+16:plt[4]+32];need(pl[:2]==b'\xff\x25' and plt[3]+16+6+struct.unpack_from('<i',pl,2)[0]==off,'abort PLT GOT slot exact')
 rel=o['.rela.text'];need(rel[5]==48,'exact ordinary two rel32 calls');expected=bytearray(text);rows=[]
 for i in range(rel[4],rel[4]+rel[5],24):
  at,info,add=struct.unpack_from('<QQq',raw,i);name,v,si=syms[info>>32];need(info&0xffffffff==4 and add==-4 and text[at-1]==0xe8 and text[at:at+4]==bytes(4),'exact ordinary PLT32')
  if si==0:need(name=='abort','sole abort import');target=plt[3]+16
  else:need(name=='__hia_native_fn_0','exact local body');target=lt[3]+v
  displacement=target+add-(lt[3]+at);expected[at:at+4]=struct.pack('<i',displacement);rows.append({'offset':at,'symbol':name,'disp32':displacement})
 need(bytes(expected)==linktext and sorted(x['symbol'] for x in rows)==['__hia_native_fn_0','abort'],'all actual native Direct linked text bytes independently replayed')
 return {'source_sha256':sha(source),'core_sha256':c.sha256,'object_sha256':sha(raw),'object_bytes':len(raw),'text_sha256':sha(text),'text_bytes':len(text),'linked_text_sha256':sha(linktext),'linked_sha256':sha(linked),'linked_bytes':len(linked),'actual_relocated_calls':rows,'build_cpu_ns':cpu,'direct_claims':a['claims'],'implementation_sha256':a['implementation_sha256']}
def main():
 repo=Path(sys.argv[1]).resolve(strict=True);src=Path(sys.argv[2]).resolve(strict=True);out=Path(sys.argv[3]).resolve();rust=Path(sys.argv[4]).resolve(strict=True);out.mkdir();g=Path('/usr/bin/g++').resolve(strict=True);ld=Path('/usr/bin/ld').resolve(strict=True);sys.path.insert(0,str(repo))
 from hepta.hia_agent_assembly import assemble_program
 def git(*a):return subprocess.run(['/usr/bin/git','-C',str(repo),*a],check=True,capture_output=True).stdout
 need(git('rev-parse','HEAD','HEAD^{tree}').decode().splitlines()==['0af7a975d998181bc655f9894766007a959dafed','66bc07ab69ce3603e3169a3a990239963f96ae95'] and not git('status','--porcelain=v1','--untracked-files=all'),'exact current source')
 qraw=(src/'output2/qualification.json').read_bytes();q=json.loads(qraw);need(sha(qraw)==PROOF_SHA,'exact local proof')
 artifacts={}
 for label,k in SRC.items():
  raw=(src/'output2'/(k+'.hepta')).read_bytes();c=assemble_program(raw);need(sha(raw)==q['source_candidate_rows'][k]['source_sha256'] and c.sha256==q['source_candidate_rows'][k]['core_sha256'],'exact proof source')
  artifacts[label]=direct_artifact(c,raw,label,out,ld,q)
 gflags=['-std=c++17','-O3','-march=x86-64','-mtune=generic','-fPIC','-fno-exceptions','-fno-rtti','-fno-asynchronous-unwind-tables','-fno-unwind-tables','-c'];rflags=['--edition=2024','--crate-type=lib','--emit=obj','-C','opt-level=3','-C','target-cpu=x86-64','-C','relocation-model=pic','-C','panic=abort','-C','codegen-units=1','-C','force-unwind-tables=no','-C','overflow-checks=no']
 for k in ('cpp_loop','cpp_parity','rust_loop','rust_parity'):
  cc,flags,ext=(g,gflags,'.cpp') if k.startswith('cpp') else (rust,rflags,'.rs')
  subprocess.run([str(cc),*flags,str(src/(k+ext)),'-o',str(out/(k+'.o'))],check=True,capture_output=True,timeout=30)
  artifacts[k]=link(out,k,ld)
 driverflags=['-std=c++17','-O2','-march=x86-64','-mtune=generic','-fno-exceptions','-fno-rtti'];subprocess.run([str(g),*driverflags,str(src/'driver.cpp'),'-ldl','-o',str(out/'driver')],check=True,capture_output=True,timeout=30)
 corpus=make_inputs(out);p=subprocess.run([str(out/'driver'),*[str(out/(k+'.so')) for k in NAMES],str(out/'small.bin'),str(out/'extreme.bin')],check=True,capture_output=True,timeout=90);need(not p.stderr,'actual direct comparison stderr');(out/'driver-observations.json').write_bytes(p.stdout)
 obs=json.loads(p.stdout);need(obs['correctness_calls']==32768 and len(obs['observations'])==121,'exact actual correctness and timing rows')
 summary={}
 for group,labels in [('small',NAMES),('extreme',('hia_parity_branch','hia_parity_select','cpp_parity','rust_parity'))]:
  gr={k:[z for z in obs['observations'] if z['group']==group and z['engine']==k] for k in labels}
  for k,rows in gr.items():need(len(rows)==11 and all(z['round']==i and z['checksum']==corpus[group]['checksum'] and z['calls']==corpus[group]['rows']*33 for i,z in enumerate(rows)),'all actual timed checksums and rounds')
  sx={k:{'median_cpu_ns_per_call':statistics.median(z['cpu_ns']/z['calls'] for z in rows),'min_cpu_ns_per_call':min(z['cpu_ns']/z['calls'] for z in rows),'max_cpu_ns_per_call':max(z['cpu_ns']/z['calls'] for z in rows)} for k,rows in gr.items()}
  comparisons=[('hia_parity_branch','cpp_parity'),('hia_parity_branch','rust_parity'),('hia_parity_select','cpp_parity'),('hia_parity_select','rust_parity'),('hia_parity_select','hia_parity_branch')]
  if group=='small':comparisons.extend([('hia_parity_branch','hia_original'),('hia_parity_select','hia_original'),('cpp_parity','cpp_loop'),('rust_parity','rust_loop'),('hia_original','cpp_loop'),('hia_original','rust_loop')])
  for a,b in comparisons:sx[a+'_vs_'+b]={'paired_median_speedup':statistics.median(y['cpu_ns']/x['cpu_ns'] for x,y in zip(gr[a],gr[b])),'paired_wins':sum(x['cpu_ns']<y['cpu_ns'] for x,y in zip(gr[a],gr[b]))}
  summary[group]=sx
 for k,v in artifacts.items():need(sha((out/(k+'.o')).read_bytes())==v['object_sha256'] and sha((out/(k+'.so')).read_bytes())==v['linked_sha256'],'unchanged actual native objects/shared payloads')
 need(not git('status','--porcelain=v1','--untracked-files=all'),'source unchanged')
 result={'status':'ACTUAL_LOCAL_DIRECT_SOURCE_PARITY_ALGORITHM_CPP_RUST_COMPARISON','source_commit':'0af7a975d998181bc655f9894766007a959dafed','source_tree':'66bc07ab69ce3603e3169a3a990239963f96ae95','source_proof_sha256':sha(qraw),'source_candidate_direct_not_B3':True,'different_local_host_not_AI_MAX':True,'actual_host':{'platform':platform.system(),'machine':platform.machine(),'logical_cpu_count':os.cpu_count(),'python':platform.python_version()},'toolchains':{'gxx_version':subprocess.check_output([str(g),'--version'],text=True).splitlines()[0],'rustc_version':subprocess.check_output([str(rust),'--version'],text=True).strip(),'linker_version':subprocess.check_output([str(ld),'--version'],text=True).splitlines()[0],'gxx_sha256':sha(g.read_bytes()),'rustc_sha256':sha(rust.read_bytes()),'linker_sha256':sha(ld.read_bytes()),'gxx_flags':gflags,'rustc_flags':rflags,'driver_flags':driverflags},'source_hashes':{k:sha((src/k).read_bytes()) for k in ('cpp_loop.cpp','cpp_parity.cpp','rust_loop.rs','rust_parity.rs','driver.cpp')},'artifacts':artifacts,'corpus':corpus,'correctness_calls':obs['correctness_calls'],'timed_calls':sum(z['calls'] for z in obs['observations']),'timing_observations':obs,'timing_summary':summary,'driver_sha256':sha((out/'driver').read_bytes()),'original_loop_extreme_counts_never_executed':True,'source_algorithm_transformation':True,'implicit_optimizer_claim':False,'whole_machine_refinement_proved':False,'production_activated':False}
 (out/'report.json').write_bytes(wire(result));print(json.dumps({'status':result['status'],'report_sha256':sha((out/'report.json').read_bytes()),'summary':summary,'correctness_calls':result['correctness_calls'],'timed_calls':result['timed_calls']},sort_keys=True))
if __name__=='__main__':main()
