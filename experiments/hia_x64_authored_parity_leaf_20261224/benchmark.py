"""Actual same algorithm parity comparisons and finite packet variants, exact proof before link."""
from pathlib import Path
import ctypes,hashlib,json,random,statistics,struct,subprocess,sys,shutil
from hepta.hia_x64_scalar_leaf_module_validation import bind_x64_leaf_module_object
H=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
h=lambda p:sha(p.read_bytes());wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def need(x,m):
 if not x:raise ValueError(m)
def elf_payload(raw):
 need(raw[:16]==b'\x7fELF'+bytes([2,1,1,0])+bytes(8),'exact ELF64')
 typ,mach,version=struct.unpack_from('<HHI',raw,16);need((typ,mach,version)==(3,62,1),'exact Linux x64 DSO')
 shoff=struct.unpack_from('<Q',raw,40)[0];sz,num,si=struct.unpack_from('<HHH',raw,58);need(sz==64 and 0<si<num and shoff+num*sz==len(raw),'complete ELF section table')
 rows=[struct.unpack_from('<IIQQQQIIQQ',raw,shoff+i*sz) for i in range(num)];s=rows[si];n=raw[s[4]:s[4]+s[5]];ss={n[x[0]:n.index(b'\0',x[0])].decode():x for x in rows}
 t=ss['.text'];need(t[1:3]==(1,6) and not any(r[5] for r in rows if r[1] in (4,9)),'exact executable text, no relocations');need(sum(bool(r[2]&4) for r in rows)==1,'sole executable section')
 sy=ss['.dynsym'];st=ss['.dynstr'];names=raw[st[4]:st[4]+st[5]];tab=raw[sy[4]:sy[4]+sy[5]];need(len(tab)==48 and tab[:24]==bytes(24),'sole external function')
 nm,info,other,idx,val,size=struct.unpack_from('<IBBHQQ',tab,24);need(names[nm:names.index(b'\0',nm)]==b'edge_swap' and (info,other)==(18,0) and idx==rows.index(t) and val==t[3] and size==t[5],'full sole export binds all text')
 phoff=struct.unpack_from('<Q',raw,32)[0];psz,pn=struct.unpack_from('<HH',raw,54);need(psz==56 and 0<pn<16,'bounded program headers');ph=[struct.unpack_from('<IIQQQQQQ',raw,phoff+i*psz) for i in range(pn)];rx=[r for r in ph if r[0]==1 and r[1]&1];stack=[r for r in ph if r[0]==0x6474e551];need(len(rx)==1 and rx[0][1]==5 and len(stack)==1 and stack[0][1]==6 and not any(r[0]==1 and r[1]&3==3 for r in ph),'RX only; NX stack; no RWX')
 seg=rx[0];need(seg[2]<=t[4] and t[4]+t[5]<=seg[2]+seg[5] and t[3]-seg[3]==t[4]-seg[2],'exact mapped text relation')
 return raw[t[4]:t[4]+t[5]]

def loaded(fn,text):
 addr=ctypes.cast(fn,ctypes.c_void_p).value;need(ctypes.string_at(addr,len(text))==text,'exact live function text');rows=[]
 for line in Path('/proc/self/maps').read_text().splitlines():
  ext,perm,*_=line.split(maxsplit=2);lo,hi=(int(x,16) for x in ext.split('-'))
  if lo<=addr and addr+len(text)<=hi:rows.append(perm)
 need(rows==['r-xp'],'exact loaded private RX mapping');return sha(ctypes.string_at(addr,len(text)))

def main():
 generated=Path(sys.argv[1]).resolve();prior=Path(sys.argv[2]).resolve();out=Path(sys.argv[3]).resolve();out.mkdir();q=json.loads((generated/'generate.json').read_bytes());proof=json.loads((generated/'proof.json').read_bytes());old=json.loads((prior/'report.json').read_bytes());need(h(prior/'report.json')=='eb745c9a18263f2019d971ac2937bb360a4eb8e586a7cd2aa4e79f4f62e23198','exact prior measured parity experiment')
 rows={};libs=[]
 # Link only verified actual native emitted object; no assembly or target source translation.
 for k,r in q['target_rows'].items():
  f=generated/(k+'.o');p=proof['objects'][k];need(h(f)==r['object_sha256']==p['object_sha256'] and all(v['actual']==v['expected'] for v in p['queries']),'exact supplied-object proof before link')
  lab='native_hia_leaf' if k=='parity' else k;obj=out/(lab+'.o');so=out/(lab+'.so');shutil.copyfile(f,obj)
  x=subprocess.run(['/usr/bin/ld','-shared','-z','defs','-z','noexecstack','-z','relro','-z','now',str(obj),'-o',str(so)],capture_output=True,check=True,timeout=10);need(not x.stdout and not x.stderr,'native ELF-only linker')
  text,_=bind_x64_leaf_module_object(obj.read_bytes(),('edge_swap',));need(elf_payload(so.read_bytes())==text,'independent full linked target bytes unchanged')
  lib=ctypes.CDLL(str(so));libs.append(lib);fn=lib.edge_swap;fn.argtypes=[ctypes.c_uint64]*3;fn.restype=ctypes.c_uint64;live=loaded(fn,text)
  rows[k]={'object_sha256':h(obj),'linked_sha256':h(so),'linked_bytes':so.stat().st_size,'text_sha256':sha(text),'text_bytes':len(text),'live_before':live}
 # Separate extra constant variant actual correctness through original full ABI observer.
 g='/usr/bin/g++';obs_lib=out/'observer.so';subprocess.run([g,'-shared','-fPIC',str(H/'abi3.S'),'-o',str(obs_lib)],check=True,capture_output=True,timeout=15);obs=ctypes.CDLL(str(obs_lib)).check_entry;obs.argtypes=[ctypes.c_void_p,*([ctypes.c_uint64]*3),ctypes.POINTER(ctypes.c_uint64)];obs.restype=ctypes.c_int
 r=random.Random(20261224);vals=[0,1,2,127,128,255,256,1000,(1<<63)-1,1<<63,(1<<64)-1];extras={}
 for k,m,f,lib in [('mask128-factor127',128,127,libs[list(q['target_rows']).index('mask128-factor127')]),('mask255-factor2147483647',255,2147483647,libs[list(q['target_rows']).index('mask255-factor2147483647')])]:
  fn=lib.edge_swap;actual=[];samples=[(a,b,n) for a in vals[:4] for b in vals[:4] for n in vals]+[(r.getrandbits(64),r.getrandbits(64),r.getrandbits(64)) for _ in range(1536)]
  for a,b,n in samples:
   l,rr=(b,a) if n&m else (a,b);want=(l*f+rr)&((1<<64)-1);z=ctypes.c_uint64();need(obs(ctypes.cast(fn,ctypes.c_void_p),a,b,n,ctypes.byref(z))==1 and z.value==want,'variant full RAX and callee-save/RSP');actual.append((a,b,n,want,z.value))
  (out/(k+'-actual.json')).write_bytes(wire(actual));extras[k]={'full_abi_calls':len(actual),'records_sha256':h(out/(k+'-actual.json'))}
 labels=('default','v5_wide','cpp_parity','rust_parity','native_hia_leaf');art={}
 for k in labels[:-1]:
  z=old['artifacts'][k]
  for ext,field in [('.o','object_sha256'),('.so','linked_sha256')]:
   src=prior/(k+ext);need(h(src)==z[field],'exact prior actual comparison object');shutil.copyfile(src,out/src.name)
  art[k]=z
 art['native_hia_leaf']=rows['parity']
 for k,z in old['corpus'].items():
  src=prior/(k+'.bin');need(h(src)==z['sha256'],'same comparison corpus');shutil.copyfile(src,out/src.name)
 subprocess.run([g,'-std=c++17','-O2','-march=x86-64','-mtune=generic','-fno-exceptions','-fno-rtti',str(H/'driver.cpp'),str(H/'abi3.S'),'-ldl','-o',str(out/'driver')],check=True,capture_output=True,timeout=30)
 run=subprocess.run([str(out/'driver'),*[str(out/(k+'.so')) for k in labels],str(out/'small.bin'),str(out/'extreme.bin')],check=True,capture_output=True,timeout=90);need(not run.stderr,'actual same input ABI + paired repeats');(out/'actual-driver.json').write_bytes(run.stdout);observed=json.loads(run.stdout);need(observed['full_abi_correctness_calls']==25600 and len(observed['observations'])==110,'exact actual calls')
 summary={}
 for group in ('small','extreme'):
  by={k:[x for x in observed['observations'] if x['group']==group and x['engine']==k] for k in labels};want=old['corpus'][group]
  for k,rr in by.items():need(len(rr)==11 and all(z['round']==i and z['checksum']==want['checksum'] and z['calls']==want['rows']*33 for i,z in enumerate(rr)),'exact paired call count and checksum')
  sx={k:{'median_cpu_ns_per_call':statistics.median(z['cpu_ns']/z['calls'] for z in rr),'min_cpu_ns_per_call':min(z['cpu_ns']/z['calls'] for z in rr),'max_cpu_ns_per_call':max(z['cpu_ns']/z['calls'] for z in rr)} for k,rr in by.items()}
  for b in labels[:-1]:sx['native_hia_leaf_vs_'+b]={'paired_median_speedup':statistics.median(y['cpu_ns']/x['cpu_ns'] for x,y in zip(by['native_hia_leaf'],by[b])),'paired_wins':sum(x['cpu_ns']<y['cpu_ns'] for x,y in zip(by['native_hia_leaf'],by[b]))}
  summary[group]=sx
 for k,lib in zip(q['target_rows'],libs):
  lab='native_hia_leaf' if k=='parity' else k;need(h(out/(lab+'.o'))==rows[k]['object_sha256'] and h(out/(lab+'.so'))==rows[k]['linked_sha256'],'post actual target identity');rows[k]['live_after']=loaded(lib.edge_swap,(generated/(k+'.text')).read_bytes())
 for k,z in art.items():need(h(out/(k+'.o'))==z['object_sha256'] and h(out/(k+'.so'))==z['linked_sha256'],'immutable exact comparison artifacts')
 result={'status':'ACTUAL_LOCAL_NATIVE_HIA_AUTHORED_X64_PARITY_SAME_ALGORITHM','generate_sha256':h(generated/'generate.json'),'proof_sha256':h(generated/'proof.json'),'prior_report_sha256':h(prior/'report.json'),'native_target_artifacts':rows,'comparison_artifacts':art,'comparison_corpus':old['corpus'],'finite_extra_variants':extras,'actual_full_abi_correctness_calls':observed['full_abi_correctness_calls']+sum(x['full_abi_calls'] for x in extras.values()),'timed_calls':sum(z['calls'] for z in observed['observations']),'timing_summary':summary,'timing_observations':observed,'driver_source_sha256':h(H/'driver.cpp'),'observer_source_sha256':h(H/'abi3.S'),'driver_sha256':h(out/'driver'),'linker_sha256':h(Path('/usr/bin/ld').resolve()),'native_B3':False,'AI_MAX':False,'production':False,'whole_ISA_proved':False}
 (out/'report.json').write_bytes(wire(result));print(json.dumps({'report_sha256':h(out/'report.json'),'correctness':result['actual_full_abi_correctness_calls'],'timed_calls':result['timed_calls'],'summary':summary},sort_keys=True))
if __name__=='__main__':main()
