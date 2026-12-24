"""Actual mixed-width same algorithm ABI and local performance, with raw upper bit canaries."""
from pathlib import Path
import ctypes,hashlib,json,random,statistics,struct,subprocess,sys,shutil
from hepta.hia_x64_scalar_leaf_module_validation import bind_x64_leaf_module_object
H=Path(__file__).resolve().parent
sha=lambda x:hashlib.sha256(x).hexdigest();h=lambda p:sha(p.read_bytes());wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def need(x,m):
 if not x:raise ValueError(m)
def elf_payload(raw):
 need(raw[:16]==b'\x7fELF'+bytes([2,1,1,0])+bytes(8),'exact ELF64')
 typ,mach,version=struct.unpack_from('<HHI',raw,16);need((typ,mach,version)==(3,62,1),'exact Linux x64 DSO')
 shoff=struct.unpack_from('<Q',raw,40)[0];sz,num,si=struct.unpack_from('<HHH',raw,58);need(sz==64 and 0<si<num and shoff+num*sz==len(raw),'complete ELF section table')
 rows=[struct.unpack_from('<IIQQQQIIQQ',raw,shoff+i*sz) for i in range(num)];s=rows[si];n=raw[s[4]:s[4]+s[5]];ss={n[x[0]:n.index(b'\0',x[0])].decode():x for x in rows}
 t=ss['.text'];need(t[1:3]==(1,6) and not any(r[5] for r in rows if r[1] in (4,9)),'exact executable text, no relocations');need(sum(bool(r[2]&4) for r in rows)==1,'sole executable section')
 sy=ss['.dynsym'];st=ss['.dynstr'];names=raw[st[4]:st[4]+st[5]];tab=raw[sy[4]:sy[4]+sy[5]];need(len(tab)==48 and tab[:24]==bytes(24),'sole external function')
 nm,info,other,idx,val,size=struct.unpack_from('<IBBHQQ',tab,24);need(names[nm:names.index(b'\0',nm)]==b'mixed' and (info,other)==(18,0) and idx==rows.index(t) and val==t[3] and size==t[5],'full sole export binds all text')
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
 o=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();rust=Path(sys.argv[3]).resolve();out.mkdir();q=json.loads((o/'generate.json').read_bytes());p=json.loads((o/'proof.json').read_bytes());g=Path('/usr/bin/g++').resolve();ld=Path('/usr/bin/ld').resolve();r=random.Random(20261224);rows={};all_calls=0;all_timed=0
 def run(argv,timeout=30):
  p=subprocess.run([str(x) for x in argv],capture_output=True,check=True,timeout=timeout);need(not p.stderr,'actual tool stderr');return p.stdout
 driver=out/'driver';run([g,'-std=c++17','-O2','-march=x86-64','-mtune=generic','-fno-exceptions','-fno-rtti',H/'driver.cpp',H/'abi3.S','-ldl','-o',driver]);
 labels=('stock','cpp','rust','native_hia_mixed');M=(1<<64)-1
 for label,z in q['target_rows'].items():
  dest=out/label;dest.mkdir();src=o/(label+'.o');proof=p['objects'][label];need(h(src)==z['object_sha256']==proof['object_sha256'] and all(x['actual']==x['expected'] for x in proof['queries']),'actual native object proof');obj=dest/'native_hia_mixed.o';shutil.copyfile(src,obj);so=dest/'native_hia_mixed.so';need(not run([ld,'-shared','-z','defs','-z','noexecstack','-z','relro','-z','now',obj,'-o',so]),'linker no output');text,_=bind_x64_leaf_module_object(obj.read_bytes(),('mixed',));need(elf_payload(so.read_bytes())==text,'complete native linked text exact');lib=ctypes.CDLL(str(so));native=lib.mixed;before=loaded(native,text)
  for ext,key in [('.o','stock_object_sha256'),('.so','stock_linked_sha256')]:
   src=o/(label+'-stock'+ext);need(h(src)==z[key],'same stock exact source artifact');shutil.copyfile(src,dest/('stock'+ext))
  run([g,'-std=c++17','-O3','-march=x86-64','-mtune=generic','-fPIC','-fno-exceptions','-fno-rtti','-DCOND_GE='+('1' if label=='ge' else '0'),'-c',H/'reference.cpp','-o',dest/'cpp.o']);argv=[rust,'--edition=2021','--crate-type=lib','-O','-C','panic=abort','-C','target-cpu=x86-64','-C','relocation-model=pic','--emit=obj','-o',dest/'rust.o']
  if label=='ge':argv+=['--cfg','cond_ge']
  run(argv+[H/'reference.rs'])
  for k in ('cpp','rust'):run([ld,'-shared','-z','defs','-z','noexecstack','-z','relro','-z','now',dest/(k+'.o'),'-o',dest/(k+'.so')])
  corp={}
  for group,count in [('small',4096),('extreme',1024)]:
   cases=[]
   edges=(0,1,2,127,128,254,255,256,257,(1<<31)-1,1<<31,(1<<32)-256,(1<<32)-1)
   for i in range(count):
    low_x=(i%256) if group=='small' else (r.randrange(256));low_y=(edges[i%len(edges)] if i%3==0 else (r.randrange(256) if i%3==1 else r.getrandbits(32)));x=low_x|(r.getrandbits(56)<<8);y=low_y|(r.getrandbits(32)<<32);zz=(r.getrandbits(64) if group=='extreme' else (0 if i%4==0 else r.getrandbits(64)));cond=low_x<low_y if label=='lt' else low_x>=low_y;want=(zz+(((low_y+low_x)&0xffffffff) if cond else low_x))&M;cases.append((x,y,zz,want))
   data=b''.join(struct.pack('<QQQQ',*c) for c in cases);(dest/(group+'.bin')).write_bytes(data);cs=0
   for v in cases:cs^=v[3]
   corp[group]={'rows':count,'sha256':sha(data),'checksum':cs,'nonzero_x_upper_bits':sum(x>>8!=0 for x,_,_,_ in cases),'nonzero_y_upper_bits':sum(y>>32!=0 for _,y,_,_ in cases),'wrap32_sums':sum((x&255)+(y&0xffffffff)>0xffffffff for x,y,_,_ in cases),'predicate_true':sum(((x&255)<(y&0xffffffff)) if label=='lt' else ((x&255)>=(y&0xffffffff)) for x,y,_,_ in cases)}
  raw=run([driver,*[dest/(k+'.so') for k in labels],dest/'small.bin',dest/'extreme.bin'],90);(dest/'actual-driver.json').write_bytes(raw);obs=json.loads(raw);need(obs['full_abi_correctness_calls']==20480 and len(obs['observations'])==88,'all actual ABI/timing calls');summary={}
  for group in corp:
   by={k:[v for v in obs['observations'] if v['engine']==k and v['group']==group] for k in labels};want=corp[group]
   for k,rr in by.items():need(len(rr)==11 and all(v['round']==i and v['calls']==want['rows']*33 and v['checksum']==str(want['checksum']) for i,v in enumerate(rr)),'exact paired checksums/count')
   sx={k:{'median_ns':statistics.median(x['cpu_ns']/x['calls'] for x in rr),'min_ns':min(x['cpu_ns']/x['calls'] for x in rr),'max_ns':max(x['cpu_ns']/x['calls'] for x in rr)} for k,rr in by.items()}
   for k in labels[:-1]:sx['native_vs_'+k]={'paired_median_speedup':statistics.median(a['cpu_ns']/b['cpu_ns'] for a,b in zip(by[k],by['native_hia_mixed'])),'paired_wins':sum(a['cpu_ns']>b['cpu_ns'] for a,b in zip(by[k],by['native_hia_mixed']))}
   summary[group]=sx
  after=loaded(native,text);need(before==after==z['text_sha256'] and h(obj)==z['object_sha256'] and elf_payload(so.read_bytes())==text,'post native mapped text/ELF');arts={k:{'object_sha256':h(dest/(k+'.o')),'linked_sha256':h(dest/(k+'.so')),'linked_bytes':(dest/(k+'.so')).stat().st_size} for k in labels};arts['native_hia_mixed'].update(text_sha256=before,text_bytes=len(text),loaded_before_after_same=True)
  timed=sum(v['calls'] for v in obs['observations']);all_timed+=timed;all_calls+=obs['full_abi_correctness_calls'];rows[label]={'core_sha256':z['core_sha256'],'artifacts':arts,'corpus':corp,'actual_full_abi_calls':obs['full_abi_correctness_calls'],'timed_calls':timed,'actual_driver_sha256':sha(raw),'timing_observations':obs,'summary':summary}
 result={'status':'ACTUAL_LOCAL_MIXED_WIDTH_HIA_NATIVE_PACKET_OBJECT_COMPARISON','generate_sha256':h(o/'generate.json'),'proof_sha256':h(o/'proof.json'),'driver_sha256':h(driver),'driver_source_sha256':h(H/'driver.cpp'),'observer_source_sha256':h(H/'abi3.S'),'cpp_source_sha256':h(H/'reference.cpp'),'rust_source_sha256':h(H/'reference.rs'),'gxx_sha256':h(g),'rustc_sha256':h(rust),'linker_sha256':h(ld),'actual_full_abi_calls':all_calls,'timed_calls':all_timed,'rows':rows,'native_B3':False,'production':False,'whole_ISA_proved':False}
 (out/'report.json').write_bytes(wire(result));print(json.dumps({'calls':all_calls,'timed':all_timed,'sha':h(out/'report.json'),'comparisons':{k:v['summary'] for k,v in rows.items()}},sort_keys=True))
if __name__=='__main__':main()
