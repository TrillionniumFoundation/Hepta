"""Finite closed mixed register tuple packet, exact prior packet body instances.
No assembler/compiler creates the output instructions. All source and original
machine object bytes are read from explicit immutable prior experiment trees.
"""
import argparse,hashlib,importlib.util,io,json,struct,subprocess,sys,zipfile
from pathlib import Path
FWD='66e45d2ec6ff58128b95478aedf1a86f8e8beed1';REV='6f4447b997216855929a8cbfe35ee8a0f8415a71';ORD='b9b944964498f6a379d8e088f55703b0c56e12ff'
FP='experiments/hia-binary64-hardware-integer-q32-1549-20261224/';RP='experiments/hia-binary64-hardware-reverse-q32-1549-20261224/';OP='experiments/hia-binary64-hardware-class-order-1549-20261224/'
NAMES=('fu','fiq','rus','ruv','riss','risv','class','order')
def require(x,m):
 if not x:raise ValueError(m)
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def git(core,ref,path):return subprocess.check_output(['git','-C',str(core),'show',ref+':'+path])
def load(core,ref,path,name):
 raw=git(core,ref,path);ns={'__name__':name,'__file__':path};exec(compile(raw,path,'exec'),ns);return ns,pin(raw)
def text(obj):
 require(obj[:6]==b'\x7fELF\x02\x01','ELF64 little endian');off=struct.unpack_from('<Q',obj,40)[0];sz,n,st=struct.unpack_from('<HHH',obj,58);require(sz==64 and 0<st<n and off+64*n<=len(obj),'section extent');rows=[struct.unpack_from('<II4QII2Q',obj,off+i*64) for i in range(n)]
 def data(row):
  p,l=row[4:6];require(p+l<=len(obj),'section bound');return obj[p:p+l]
 names=data(rows[st]);ts=[r for r in rows if names[r[0]:].split(b'\0',1)[0]==b'.text'];require(len(ts)==1 and ts[0][2]&4 and not ts[0][2]&1,'unique RX text');return data(ts[0])
def prior_bodies(core):
 f,fp=load(core,FWD,FP+'generate_source.py','exact_forward');r,rp=load(core,REV,RP+'packet_layout.py','exact_reverse');o,op=load(core,ORD,OP+'packet_layout.py','exact_order')
 import gzip
 archives={};receipts={}
 for ref,pp in [(FWD,FP),(REV,RP),(ORD,OP)]:
  ar=git(core,ref,pp+'MACHINE_ARTIFACTS.zip');rec=gzip.decompress(git(core,ref,pp+'PUBLIC_REPORT.json.gz'));j=json.loads(rec);require(j['archive']==pin(ar),'exact previous archive pin');z=zipfile.ZipFile(io.BytesIO(ar));require({n:pin(z.read(n)) for n in z.namelist()}==j['artifact_members'],'exact previous artifacts');archives[ref]=z;receipts[ref]={'report':pin(rec),'archive':pin(ar)}
 bodies={};proof={}
 for t,arch in [(0,'x86_64'),(1,'aarch64')]:
  bodies[t]={};proof[arch]={}
  # Exact original prior artifacts in all cases. Forward core has no
  # internal branches, its selected private scope only is removed.
  for name,index,previous in [('fu',0,'u64'),('fiq',3,'i64_q32')]:
   raw=f['packets']()[t][index];old=text(archives[FWD].read('hw_'+previous+'.'+arch+'.o'));require(raw==old,'forward exact prior packet')
   if t==0:
    pre=bytes.fromhex('4883ec100fae1c24c7442404801f00000fae542404');post=bytes.fromhex('0fae14244883c410c3');require(raw.startswith(pre) and raw.endswith(post),'forward env template')
    new=raw[len(pre):-len(post)]+b'\xc3'
   else:
    pre=struct.pack('<4I',0xd53b4409,0xd53b442a,0xd51b441f,0xd5033fdf);post=struct.pack('<4I',0xd51b442a,0xd51b4409,0xd5033fdf,0xd65f03c0);require(raw.startswith(pre) and raw.endswith(post),'A64 forward env template');new=raw[len(pre):-len(post)]+struct.pack('<I',0xd65f03c0)
   bodies[t][name]=new;proof[arch][name]={'prior':pin(raw),'inner':pin(new),'removed_exact_private_entry':pre.hex(),'removed_exact_private_exit':post[:-1 if t==0 else -4].hex()}
  for name,index,previous in [('rus',0,'u64_status'),('ruv',1,'u64_value'),('riss',4,'i64_q32_status'),('risv',5,'i64_q32_value')]:
   pl=r['x64_plan' if t==0 else 'a64_plan'](index);asm=r['assemble_x64' if t==0 else 'assemble_a64'];raw=asm(pl);require(raw==text(archives[REV].read('hw_'+previous+'.'+arch+'.o')),'reverse exact prior packet')
   if t==0:
    remove={bytes.fromhex(s) for s in ('4883ec10','0fae1c24','c7442404801f0000','0fae542404','0fae1424','4883c410')}
   else:remove={0xd53b4409,0xd53b442a,0xd51b441f,0xd5033fdf,0xd51b442a,0xd51b4409}
   selected=[v for v in pl if not(v[0]=='raw' and v[1] in remove)];removed=[v[2] for v in pl if v not in selected];require(len(pl)-len(selected)==(6 if t==0 else 7) if index&1 else pl==selected,'exact reverse scope removal')
   new=asm(selected);require([v for v in pl if v[0] in ('label','branch')]==[v for v in selected if v[0] in ('label','branch')],'same original reverse branches')
   bodies[t][name]=new;proof[arch][name]={'prior':pin(raw),'inner':pin(new),'removed_scope_instructions':removed,'original_branch_label_edge_exact':True}
  for name,index,previous in [('class',0,'classify'),('order',1,'partial_order')]:
   pl=o['x64_plan' if t==0 else 'a64_plan'](index);asm=o['xbytes' if t==0 else 'abytes'];raw=asm(pl);require(raw==text(archives[ORD].read('hw_'+previous+'.'+arch+'.o')),'order exact prior packet')
   if t==0:remove={bytes.fromhex(s) for s in ('4883ec10','0fae1c24','c7442404801f0000','0fae542404','0fae1424','488d642410')}
   else:remove={0xd53b4409,0xd53b442a,0xd51b441f,0xd5033fdf,0xd51b442a,0xd51b4409}
   selected=[v for v in pl if not(v[0]=='raw' and v[1] in remove)];require(len(pl)-len(selected)==(6 if t==0 else 7) if index else pl==selected,'exact compare scope removal')
   new=asm(selected);bodies[t][name]=new;proof[arch][name]={'prior':pin(raw),'inner':pin(new),'removed_scope_instructions':[v[2] for v in pl if v not in selected],'same_flag_result_sequence':True}
 return bodies,{'exact_priors':receipts,'prior_plan_source_pins':[fp,rp,op],'body_refinement':proof}
def x64_outer(bodies):
 out=bytearray();calls=[]
 def x(h):out.extend(bytes.fromhex(h))
 def load(off,reg):x('48 8b '+{'rdi':'7c','rsi':'74','rax':'44','rdx':'54','rcx':'4c'}[reg]+' 24 '+f'{off:02x}')
 def store(off,reg):x('48 89 '+{'rdi':'7c','rsi':'74','rax':'44','rdx':'54','rcx':'4c'}[reg]+' 24 '+f'{off:02x}')
 def call(n):calls.append((len(out),n));x('e800000000')
 def one(n,inp,dst):load(inp,'rdi');call(n);store(dst,'rax')
 def combine(n,inp,bits,second=None):
  load(inp,'rdi')
  if second is not None:load(second,'rsi')
  call(n);x('c1e0'+f'{bits:02x}');x('4809442448')
 x('4883ec68 0fae1c24 c7442404801f0000 0fae542404')
 for off,reg in [(8,'rdi'),(16,'rsi'),(24,'rdx'),(32,'rcx')]:store(off,reg)
 one('fu',8,40);one('fiq',16,48);one('rus',24,72);one('ruv',24,56);combine('riss',32,2);one('risv',32,64);combine('class',24,4);combine('order',24,7,32)
 x('0fae1424');load(40,'rax');load(48,'rdx');load(56,'rcx');x('4c8b442440 4c8b4c2448 4883c468 c3')
 extent=len(out);offsets={}
 for name in NAMES:offsets[name]=len(out);out.extend(bodies[name])
 for off,n in calls:struct.pack_into('<i',out,off+1,offsets[n]-off-5)
 return bytes(out),{'outer_bytes':extent,'body_offsets':offsets,'calls':calls}
def a64_outer(bodies):
 o=[];calls=[]
 def a(w):o.append(w)
 def st(r,off):a(0xf90003e0|((off//8)<<10)|r)
 def ld(r,off):a(0xf94003e0|((off//8)<<10)|r)
 def call(n):calls.append((len(o)*4,n));a(0x94000000)
 def one(n,inp,dst):ld(0,inp);call(n);st(0,dst)
 def combine(n,inp,bits,second=None):
  ld(0,inp)
  if second is not None:ld(1,second)
  call(n);a(0xd3400000|((64-bits)<<16)|((63-bits)<<10));ld(11,72);a(0xaa00016b);st(11,72)
 a(0xd101c3ff);st(30,96)
 for r,off in enumerate((8,16,24,32)):st(r,off)
 a(0xd53b4409);st(9,0);a(0xd53b442a);st(10,104);a(0xd51b441f);a(0xd5033fdf)
 one('fu',8,40);one('fiq',16,48);one('rus',24,72);one('ruv',24,56);combine('riss',32,2);one('risv',32,64);combine('class',24,4);combine('order',24,7,32)
 ld(9,0);ld(10,104);a(0xd51b442a);a(0xd51b4409);a(0xd5033fdf)
 for r,off in enumerate((40,48,56,64,72)):ld(r,off)
 ld(30,96);a(0x9101c3ff);a(0xd65f03c0)
 extent=len(o)*4;offsets={}
 for name in NAMES:offsets[name]=len(o)*4;o.extend(v[0] for v in struct.iter_unpack('<I',bodies[name]))
 for off,n in calls:o[off//4]=0x94000000|(((offsets[n]-off)//4)&0x3ffffff)
 return struct.pack('<'+'I'*len(o),*o),{'outer_bytes':extent,'body_offsets':offsets,'calls':calls}
def compose(core):
 b,proof=prior_bodies(core);x,xm=x64_outer(b[0]);a,am=a64_outer(b[1]);return (x,a),{'prior':proof,'layout':{'x64':xm,'a64':am},'packets':{'x64':pin(x),'a64':pin(a)}}
