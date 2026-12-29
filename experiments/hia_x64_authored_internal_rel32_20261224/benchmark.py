"""Actual exact 2-call source, independently linked HIA native objects and same-ABI comparison."""
from pathlib import Path
import ctypes,hashlib,json,random,statistics,struct,subprocess,sys,shutil
from bind import bind,bind_linked,sha,req
H=Path(__file__).resolve().parent;h=lambda p:sha(p.read_bytes());wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def loaded(lib,text,binding):
 fn=lib.outer;addr=ctypes.cast(fn,ctypes.c_void_p).value-binding['spans']['outer']['offset'];req(ctypes.string_at(addr,len(text))==text,'exact complete loaded native text incl hidden helper');perms=[]
 for line in Path('/proc/self/maps').read_text().splitlines():
  span,perm,*_=line.split(maxsplit=2);lo,hi=(int(v,16) for v in span.split('-'))
  if lo<=addr and addr+len(text)<=hi:perms.append(perm)
 req(perms==['r-xp'],'sole loaded private RX mapping')
 try:getattr(lib,'helper')
 except AttributeError:pass
 else:raise ValueError('hidden helper exposed as dynamic symbol')
 return sha(ctypes.string_at(addr,len(text)))
def main():
 o=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();rust=Path(sys.argv[3]).resolve();out.mkdir();q=json.loads((o/'generate.json').read_bytes());p=json.loads((o/'proof.json').read_bytes());g=Path('/usr/bin/g++').resolve();ld=Path('/usr/bin/ld').resolve();r=random.Random(20261224);rows={};all_calls=all_timed=0
 def run(argv,timeout=30):
  p=subprocess.run([str(x) for x in argv],capture_output=True,check=True,timeout=timeout);req(not p.stderr,'actual tool stderr');return p.stdout
 driver=out/'driver';run([g,'-std=c++17','-O2','-march=x86-64','-mtune=generic','-fno-exceptions','-fno-rtti',H/'driver.cpp',H/'abi3.S','-ldl','-o',driver]);labels=('stock','cpp','rust','hia_forward','hia_backward');M=(1<<64)-1
 for variant,factor in [('factor17',17),('factor128',128)]:
  d=out/variant;d.mkdir();native={};artifacts={};stock=q['target_rows'][variant+'-forward']
  for direction in ('forward','backward'):
   label=variant+'-'+direction;z=q['target_rows'][label];proof=p['objects'][label];src=o/(label+'.o');req(h(src)==z['object_sha256']==proof['object_sha256'] and all(v['actual']==v['expected'] for v in proof['queries']),'exact supplied object proof before linking');obj=d/('hia_'+direction+'.o');so=d/('hia_'+direction+'.so');shutil.copyfile(src,obj);req(not run([ld,'-shared','-z','defs','-z','noexecstack','-z','relro','-z','now',obj,'-o',so]),'pure ELF linker');text,binding=bind(obj.read_bytes());link=bind_linked(so.read_bytes(),text,binding);lib=ctypes.CDLL(str(so));before=loaded(lib,text,binding);native[direction]=(lib,text,binding,before);artifacts['hia_'+direction]={'object_sha256':h(obj),'linked_sha256':h(so),'linked_bytes':so.stat().st_size,'text_sha256':sha(text),'text_bytes':len(text),'binding':link,'native_rel32':proof['stack_model']['rel32'],'actual_loaded_before':before}
  for ext,k in [('.o','stock_object_sha256'),('.so','stock_linked_sha256')]:
   src=o/(variant+'-stock'+ext);req(h(src)==stock[k],'exact stock same source');shutil.copyfile(src,d/('stock'+ext))
  run([g,'-std=c++17','-O3','-march=x86-64','-mtune=generic','-fPIC','-fno-exceptions','-fno-rtti','-DFACTOR='+str(factor),'-c',H/'reference.cpp','-o',d/'cpp.o']);argv=[rust,'--edition=2021','--crate-type=lib','-O','-C','panic=abort','-C','target-cpu=x86-64','-C','relocation-model=pic','--emit=obj','-o',d/'rust.o']
  if factor==128:argv+=['--cfg','factor128']
  run(argv+[H/'reference.rs'])
  for k in ('cpp','rust'):run([ld,'-shared','-z','defs','-z','noexecstack','-z','relro','-z','now',d/(k+'.o'),'-o',d/(k+'.so')])
  corpus={}
  for group,n in [('small',4096),('extreme',1024)]:
   edges=(0,1,2,17,127,128,255,(1<<32)-1,1<<32,(1<<63)-1,1<<63,M);rr=[]
   for i in range(n):
    a,b,c=(edges[i%len(edges)],edges[(i//len(edges))%len(edges)],edges[(i//(len(edges)**2))%len(edges)]) if i<512 else tuple(r.getrandbits(64) for _ in range(3));w=((a*factor+b)*factor+c)&M;rr.append((a,b,c,w))
   data=b''.join(struct.pack('<QQQQ',*v) for v in rr);(d/(group+'.bin')).write_bytes(data);cs=0
   for v in rr:cs^=v[3]
   corpus[group]={'rows':n,'sha256':sha(data),'checksum':str(cs)}
  raw=run([driver,*[d/(k+'.so') for k in labels],d/'small.bin',d/'extreme.bin'],90);(d/'actual-driver.json').write_bytes(raw);obs=json.loads(raw);req(obs['full_abi_correctness_calls']==25600 and len(obs['observations'])==110,'all native actual ABI and paired rows');summary={}
  for group,want in corpus.items():
   by={k:[v for v in obs['observations'] if v['engine']==k and v['group']==group] for k in labels}
   for k,rr in by.items():req(len(rr)==11 and all(v['round']==i and v['calls']==want['rows']*33 and v['checksum']==want['checksum'] for i,v in enumerate(rr)),'same exact typed source fixture and checksum')
   sx={k:{'median_ns':statistics.median(x['cpu_ns']/x['calls'] for x in rr),'min_ns':min(x['cpu_ns']/x['calls'] for x in rr),'max_ns':max(x['cpu_ns']/x['calls'] for x in rr)} for k,rr in by.items()}
   for a in ('hia_forward','hia_backward'):
    for k in ('stock','cpp','rust'):sx[a+'_vs_'+k]={'paired_median_speedup':statistics.median(v['cpu_ns']/w['cpu_ns'] for v,w in zip(by[k],by[a])),'paired_wins':sum(v['cpu_ns']>w['cpu_ns'] for v,w in zip(by[k],by[a]))}
   summary[group]=sx
  for direction,(lib,text,binding,before) in native.items():
   k='hia_'+direction;after=loaded(lib,text,binding);req(before==after and h(d/(k+'.o'))==artifacts[k]['object_sha256'] and h(d/(k+'.so'))==artifacts[k]['linked_sha256'],'post-execution exact native machine custody');artifacts[k]['actual_loaded_after']=after
  for k in ('stock','cpp','rust'):artifacts[k]={'object_sha256':h(d/(k+'.o')),'linked_sha256':h(d/(k+'.so')),'linked_bytes':(d/(k+'.so')).stat().st_size}
  timed=sum(x['calls'] for x in obs['observations']);all_timed+=timed;all_calls+=obs['full_abi_correctness_calls'];rows[variant]={'factor':factor,'core_sha256':stock['core_sha256'],'artifacts':artifacts,'corpus':corpus,'actual_full_abi_calls':obs['full_abi_correctness_calls'],'timed_calls':timed,'actual_driver_sha256':sha(raw),'timing_observations':obs,'summary':summary}
 result={'status':'ACTUAL_LOCAL_HIA_AUTHORED_INTERNAL_CALL_MACHINE_EXECUTION_COMPARISON','generate_sha256':h(o/'generate.json'),'proof_sha256':h(o/'proof.json'),'driver_sha256':h(driver),'driver_source_sha256':h(H/'driver.cpp'),'observer_source_sha256':h(H/'abi3.S'),'cpp_source_sha256':h(H/'reference.cpp'),'rust_source_sha256':h(H/'reference.rs'),'gxx_sha256':h(g),'rustc_sha256':h(rust),'linker_sha256':h(ld),'actual_full_abi_calls':all_calls,'timed_calls':all_timed,'rows':rows,'native_B3':False,'production':False,'whole_ISA_proved':False}
 (out/'report.json').write_bytes(wire(result));print(json.dumps({'calls':all_calls,'timed':all_timed,'sha':h(out/'report.json'),'summary':{k:v['summary'] for k,v in rows.items()}},sort_keys=True))
if __name__=='__main__':main()
