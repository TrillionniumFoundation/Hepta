"""Actual exact 2-call source with explicit tail transfer, independently linked HIA native objects and same-ABI comparison."""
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
 o=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();prior=Path(sys.argv[3]).resolve();out.mkdir();q=json.loads((o/'generate.json').read_bytes());p=json.loads((o/'proof.json').read_bytes());old=json.loads((prior/'report.json').read_bytes());req(h(prior/'report.json')=='dd7aa491798cec811633d1c19be711069f65756875ea92df809f3a99852c60fc','exact prior actual #1641 reference and ordinary two-CALL artifacts');g=Path('/usr/bin/g++').resolve();ld=Path('/usr/bin/ld').resolve();rows={};all_calls=all_timed=0
 def run(argv,timeout=30):
  p=subprocess.run([str(x) for x in argv],capture_output=True,check=True,timeout=timeout);req(not p.stderr,'actual tool stderr');return p.stdout
 driver=out/'driver';run([g,'-std=c++17','-O2','-march=x86-64','-mtune=generic','-fno-exceptions','-fno-rtti',H/'driver.cpp',H/'abi3.S','-ldl','-o',driver]);labels=('stock','cpp','rust','call_forward','call_backward','tail_forward','tail_backward')
 for variant,factor in [('factor17',17),('factor128',128)]:
  d=out/variant;d.mkdir();native={};artifacts={};stock=q['target_rows'][variant+'-forward'];oldrow=old['rows'][variant];req(oldrow['core_sha256']==stock['core_sha256'],'exact original same source Core')
  for direction in ('forward','backward'):
   label=variant+'-'+direction;z=q['target_rows'][label];proof=p['objects'][label];src=o/(label+'.o');req(h(src)==z['object_sha256']==proof['object_sha256'] and all(v['actual']==v['expected'] for v in proof['queries']),'actual tail supplied object proof before linkage');obj=d/('tail_'+direction+'.o');so=d/('tail_'+direction+'.so');shutil.copyfile(src,obj);req(not run([ld,'-shared','-z','defs','-z','noexecstack','-z','relro','-z','now',obj,'-o',so]),'ELF-only linkage');text,binding=bind(obj.read_bytes());link=bind_linked(so.read_bytes(),text,binding);lib=ctypes.CDLL(str(so));before=loaded(lib,text,binding);native[direction]=(lib,text,binding,before);artifacts['tail_'+direction]={'object_sha256':h(obj),'linked_sha256':h(so),'linked_bytes':so.stat().st_size,'text_sha256':sha(text),'text_bytes':len(text),'binding':link,'native_rel32':proof['stack_model']['rel32'],'actual_loaded_before':before}
  for k in labels[:5]:
   orig='hia_'+k.removeprefix('call_') if k.startswith('call_') else k;z=oldrow['artifacts'][orig];src=prior/variant
   for ext,key in [('.o','object_sha256'),('.so','linked_sha256')]:
    f=src/(orig+ext);req(h(f)==z[key],'exact previous actual same-source competitor');shutil.copyfile(f,d/(k+ext))
   artifacts[k]=z
  req(artifacts['stock']['object_sha256']==stock['stock_object_sha256'] and artifacts['stock']['linked_sha256']==stock['stock_linked_sha256'],'same new fresh stock source admission matches old stock bytes')
  corpus=oldrow['corpus'];
  for group,z in corpus.items():
   src=prior/variant/(group+'.bin');req(h(src)==z['sha256'],'exact prior same source input rows');shutil.copyfile(src,d/src.name)
  raw=run([driver,*[d/(k+'.so') for k in labels],d/'small.bin',d/'extreme.bin'],90);(d/'actual-driver.json').write_bytes(raw);obs=json.loads(raw);req(obs['full_abi_correctness_calls']==35840 and len(obs['observations'])==154,'exact actual full ABI and paired rows');summary={}
  for group,want in corpus.items():
   by={k:[v for v in obs['observations'] if v['engine']==k and v['group']==group] for k in labels}
   for k,rr in by.items():req(len(rr)==11 and all(v['round']==i and v['calls']==want['rows']*33 and v['checksum']==want['checksum'] for i,v in enumerate(rr)),'exact same source fixture/checksum')
   sx={k:{'median_ns':statistics.median(x['cpu_ns']/x['calls'] for x in rr),'min_ns':min(x['cpu_ns']/x['calls'] for x in rr),'max_ns':max(x['cpu_ns']/x['calls'] for x in rr)} for k,rr in by.items()}
   for a in ('tail_forward','tail_backward'):
    for k in labels[:5]:sx[a+'_vs_'+k]={'paired_median_speedup':statistics.median(v['cpu_ns']/w['cpu_ns'] for v,w in zip(by[k],by[a])),'paired_wins':sum(v['cpu_ns']>w['cpu_ns'] for v,w in zip(by[k],by[a]))}
   summary[group]=sx
  for direction,(lib,text,binding,before) in native.items():
   k='tail_'+direction;after=loaded(lib,text,binding);req(before==after and h(d/(k+'.o'))==artifacts[k]['object_sha256'] and h(d/(k+'.so'))==artifacts[k]['linked_sha256'],'post-execution exact native linked text');artifacts[k]['actual_loaded_after']=after
  for k,z in artifacts.items():req(h(d/(k+'.o'))==z['object_sha256'] and h(d/(k+'.so'))==z['linked_sha256'],'post all exact compared objects')
  timed=sum(x['calls'] for x in obs['observations']);all_timed+=timed;all_calls+=obs['full_abi_correctness_calls'];rows[variant]={'factor':factor,'core_sha256':stock['core_sha256'],'artifacts':artifacts,'corpus':corpus,'actual_full_abi_calls':obs['full_abi_correctness_calls'],'timed_calls':timed,'actual_driver_sha256':sha(raw),'timing_observations':obs,'summary':summary}
 result={'status':'ACTUAL_LOCAL_HIA_AUTHORED_CALL_TAIL_MACHINE_EXECUTION_COMPARISON','generate_sha256':h(o/'generate.json'),'proof_sha256':h(o/'proof.json'),'prior_two_call_actual_report_sha256':h(prior/'report.json'),'driver_sha256':h(driver),'driver_source_sha256':h(H/'driver.cpp'),'observer_source_sha256':h(H/'abi3.S'),'gxx_sha256':h(g),'linker_sha256':h(ld),'actual_full_abi_calls':all_calls,'timed_calls':all_timed,'rows':rows,'native_B3':False,'production':False,'whole_ISA_proved':False}
 (out/'report.json').write_bytes(wire(result));print(json.dumps({'calls':all_calls,'timed':all_timed,'sha':h(out/'report.json'),'summary':{k:v['summary'] for k,v in rows.items()}},sort_keys=True))
if __name__=='__main__':main()
