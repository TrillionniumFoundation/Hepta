"""Pure native HIA Win64 COFF container and Linux Microsoft ABI diagnostic."""
from pathlib import Path
import ctypes,hashlib,json,os,struct,subprocess,sys,random,itertools
import z3
CORE,D,R=map(Path,sys.argv[1:4]);sys.path.insert(0,str(CORE.resolve()))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine
from hepta.hia_program import verify_program
from hepta.hia_machine_elf import write_elf_object
from hepta.hia_windows_x64_scalar import _coff
from hepta.hia_program_selfhost import _sealed_executable
from hepta.native_mapping_identity import verify_loaded_symbols
sha=lambda b:hashlib.sha256(b).hexdigest();MASK=(1<<64)-1
live=[]
def load(path,names):
 raw=path.read_bytes();fd,_=_sealed_executable(raw);assert os.pread(fd,len(raw)+1,0)==raw;dll=ctypes.CDLL('/proc/self/fd/'+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW);fs={n:getattr(dll,n) for n in names};verify_loaded_symbols(fd,fs);live.append((fd,dll,fs,raw));return fs
p=assemble_program((D/'frame_coff.hepta').read_bytes());assert p.sha256=='1f2235887b8066c0470414178db287c3300c581d9f93d43fbbce201b22b632b3';assert emit_program_machine(p).object_bytes==(D/'container.o').read_bytes()
q=assemble_program((R/'win64_stream_stack.hepta').read_bytes());assert q.sha256=='3cc5ad27fabd37c385825808b6c8a0f242812fc9e4908ab364b936afcaf37cc2';assert emit_program_machine(q).object_bytes==(R/'planner.o').read_bytes()
f=load(D/'container.so',['frame_coff_byte','name_emit','frame_check']);g=load(R/'planner.so',['back_step','emit_part'])
for n,a in [('frame_coff_byte',4),('name_emit',3),('frame_check',4)]:f[n].argtypes=[ctypes.c_uint64]*a;f[n].restype=ctypes.c_uint64
for n,a in [('back_step',5),('emit_part',6)]:g[n].argtypes=[ctypes.c_uint64]*a;g[n].restype=ctypes.c_uint64
counts={}
def ask(n,*a):counts[n]=counts.get(n,0)+1;return (f[n] if n in f else g[n])(*a)
def core_source(name,ops,ret):
 params=[{'name':'a','type':'u64'},{'name':'b','type':'u64'}];names=['a','b']+['v'+str(i) for i in range(len(ops))];opnames={1:'int.add.wrap',2:'int.sub.wrap',3:'int.mul.wrap',4:'bit.and',5:'bit.or',6:'bit.xor'}
 return verify_program({'schema':'hepta.hia.program.v8','module':'dag_fixture','exports':[name],'functions':[{'name':name,'params':params,'returns':['u64'],'effects':[],'entry':'entry','blocks':[{'id':'entry','params':params,'ops':[{'op':opnames[op],'args':[names[a],names[b]],'out':[{'name':names[i+2],'type':'u64'}],'attrs':{}} for i,(op,a,b) in enumerate(ops)],'term':{'op':'ret','values':[names[ret]]}}]}]})
def expected(ops,ret,a,b):
 v=[a,b]
 for op,x,y in ops:
  a,b=v[x],v[y];v.append({1:a+b,2:a-b,3:a*b,4:a&b,5:a|b,6:a^b}[op]&MASK)
 return v[ret]
def compile_actual(r,mode):
 n=len(r['ops']);ret=r['result'];rows=[op|(a<<3)|(b<<9) for op,a,b in r['ops']]
 live=(1<<(n+2))-1
 if mode=='pruned':
  live=1<<ret
  for i in range(n,0,-1):live=ask('back_step',n,ret,i,rows[i-1],live)
 out=bytearray()
 for i in range(n+2):
  row=0 if i in (0,n+1) else rows[i-1];size=ask('emit_part',n,ret,i,row,live,0);assert size<=28;out.extend(ask('emit_part',n,ret,i,row,live,t) for t in range(1,size+1))
 assert out.hex()==r['variants'][mode]['hex'];return bytes(out)
def unwind(frame):
 if frame<=128:return bytes([1,7,1,0,7,((frame//8-1)<<4)|2,0,0])
 return bytes([1,7,2,0,7,1])+struct.pack('<H',frame//8)
def reference(text,name,frame):
 # Independent explicit PE/COFF x64 V1 frame-only reference:
 # https://learn.microsoft.com/en-us/cpp/build/exception-handling-x64?view=msvc-180
 strings=bytearray(b'\0'*4);syms=[]
 for n,value,sec,typ,storage in [(name,0,1,0x20,2),('__hia_win_end',len(text),1,0,3),('__hia_win_unwind',0,2,0,3)]:
  b=n.encode()
  if len(b)<=8:field=b.ljust(8,b'\0')
  else:field=struct.pack('<II',0,len(strings));strings.extend(b+b'\0')
  syms.append(struct.pack('<8sIhHBB',field,value,sec,typ,storage,0))
 struct.pack_into('<I',strings,0,len(strings));raw=bytearray(bytes(140));h=[]
 for n,content,rel,flags in [(b'.text',text,b'',0x60500020),(b'.xdata',unwind(frame),b'',0x40300040),(b'.pdata',bytes(12),b''.join(struct.pack('<IIH',4*i,i,3) for i in range(3)),0x40300040)]:
  raw.extend(bytes((-len(raw))%4));off=len(raw);raw.extend(content);rat=len(raw) if rel else 0;raw.extend(rel);h.append(struct.pack('<8sIIIIIIHHI',n.ljust(8,b'\0'),0,0,len(content),off,rat,0,len(rel)//10,0,flags))
 raw.extend(bytes((-len(raw))%4));sym=len(raw);raw.extend(b''.join(syms));raw.extend(strings);raw[:20]=struct.pack('<HHIIIHH',0x8664,3,0,sym,3,0,0);raw[20:140]=b''.join(h);return bytes(raw)
def inspect_coff(raw,text,name,frame):
 h=struct.unpack_from('<HHIIIHH',raw,0);assert h[:3]==(0x8664,3,0) and h[4:]==(3,0,0);sym=h[3]
 sections=[struct.unpack_from('<8sIIIIIIHHI',raw,20+40*i) for i in range(3)]
 assert [s[0].rstrip(bytes(1)) for s in sections]==[b'.text',b'.xdata',b'.pdata']
 for s,content,flags in zip(sections,(text,unwind(frame),bytes(12)),(0x60500020,0x40300040,0x40300040)):
  assert s[3]==len(content) and s[-1]==flags and raw[s[4]:s[4]+s[3]]==content and s[4]%4==0
 assert sections[0][7]==sections[1][7]==0 and sections[2][7]==3
 relrows=[struct.unpack_from('<IIH',raw,sections[2][5]+10*i) for i in range(3)];assert relrows==[(4*i,i,3) for i in range(3)]
 st=sym+54;stsize=struct.unpack_from('<I',raw,st)[0];assert st+stsize==len(raw)
 for i,(want,val,sec,typ,storage) in enumerate([(name,0,1,0x20,2),('__hia_win_end',len(text),1,0,3),('__hia_win_unwind',0,2,0,3)]):
  rn,v,s,t,c,a=struct.unpack_from('<8sIhHBB',raw,sym+18*i);assert (v,s,t,c,a)==(val,sec,typ,storage,0)
  if rn[:4]==bytes(4):
   no=struct.unpack('<II',rn)[1];actual=raw[st+no:raw.index(0,st+no)].decode()
  else:actual=rn.rstrip(bytes(1)).decode()
  assert actual==want
 return {'coff_header':h,'sections':[{ 'name':s[0].rstrip(bytes(1)).decode(),'size':s[3],'offset':s[4],'reloc_count':s[7]} for s in sections],'relocs':relrows,'unwind_hex':unwind(frame).hex()}
def inspect_pe(raw,text,frame):
 assert raw[:2]==b'MZ';off=struct.unpack_from('<I',raw,0x3c)[0];assert raw[off:off+4]==b'PE\0\0';machine,nsec,*rest=struct.unpack_from('<HHIIIHH',raw,off+4);assert machine==0x8664;opt=off+24;optsize=rest[-2];assert struct.unpack_from('<H',raw,opt)[0]==0x20b;entry=struct.unpack_from('<I',raw,opt+16)[0]
 secs={}
 for i in range(nsec):
  row=struct.unpack_from('<8sIIIIIIHHI',raw,opt+optsize+40*i);secs[row[0].rstrip(bytes(1)).decode()]=row
 t=secs['.text'];x=secs['.xdata'];p=secs['.pdata'];assert entry==t[2] and raw[t[4]:t[4]+len(text)]==text and raw[x[4]:x[4]+8]==unwind(frame)
 pd=struct.unpack_from('<III',raw,p[4]);assert pd==(t[2],t[2]+len(text),x[2]),pd
 return {'pe_machine':machine,'entry_rva':entry,'pdata_rvas':pd,'xdata_hex':unwind(frame).hex(),'actual_pe_bytes':len(raw)}
prior=json.loads((R/'actual.json').read_bytes());byframe={}
for row in prior['actual_graphs']:
 n=len(row['ops']);frame=((n+3)//2)*16;byframe.setdefault(frame,row)
rng=random.Random(202612242038);groups=[];data=[];exe_count=0
for i,(frame,r) in enumerate(sorted(byframe.items())):
 for mode in ('baseline','pruned'):
  code=compile_actual(r,mode);name=('w'+str(i)+'_'+mode) if i%2==0 else 'long_frame_'+str(i)+'_'+mode
  new=core_source(name,r['ops'],r['result']);old=core_source(r['name'],r['ops'],r['result']);assert old.sha256==r['core_sha256'];doc=json.loads(new.canonical_bytes);doc['exports']=[r['name']];doc['functions'][0]['name']=r['name'];assert verify_program(doc).canonical_bytes==old.canonical_bytes
  assert ask('frame_check',len(code),frame,int.from_bytes(code[:7],'little'),int.from_bytes(code[-8:],'little'))==1
  L=ask('frame_coff_byte',len(code),len(name),frame,0);out=bytearray();names=name.encode()
  for pos in range(1,L+1):
   v=ask('frame_coff_byte',len(code),len(name),frame,pos);tag=v>>32
   if tag==0:b=v
   elif tag==1:b=code[v&0xffffffff]
   elif tag==2:
    j=v&0xffffffff;assert j<len(names);b=ask('name_emit',len(names),j,names[j])
   else:raise AssertionError(tag)
   assert b<=255;out.append(b)
  actual=bytes(out);assert actual==reference(code,name,frame);coff=inspect_coff(actual,code,name,frame)
  op=D/(name+'.obj');op.write_bytes(actual)
  dump=subprocess.run(['objdump','-h','-r','-t',str(op)],check=True,capture_output=True,text=True,timeout=10).stdout;assert 'pe-x86-64' in dump and name in dump;pe=None
  if mode=='pruned':
   exe=D/(name+'.exe');result=subprocess.run(['ld','-mi386pep','-e',name,'--subsystem','console','-o',str(exe),str(op)],check=True,capture_output=True,timeout=15);raw=exe.read_bytes();pe=inspect_pe(raw,code,frame);pe['sha256']=sha(raw);exe_count+=1
  groups.append({'name':name,'core_sha256':r['core_sha256'],'renamed_core_sha256':new.sha256,'frame':frame,'native_coff_object_sha256':sha(actual),'native_coff_object_bytes':len(actual),'independent_coff':coff,'independent_objdump_sha256':sha(dump.encode()),'actual_static_pe_link':pe,'actual_code_sha256':sha(code)})
  data.append((name,r,code))
# exact text Linux Microsoft ABI diagnostic, no Windows unwind execution.
blob=bytearray();symbols=[]
for name,r,code in data:symbols.append({'name':name,'offset':len(blob),'size':len(code),'global':True});blob.extend(code)
op=D/'diagnostic.o';op.write_bytes(write_elf_object(bytes(blob),symbols,[]));so=D/'diagnostic.so';subprocess.run(['cc','-shared','-Wl,-z,noexecstack','-o',str(so),str(op)],check=True,timeout=20);fs=load(so,[x[0] for x in data])
class Context(ctypes.Structure):
 _fields_=[('fn',ctypes.c_uint64),('args',ctypes.c_uint64*8),('result',ctypes.c_uint64),('sp0',ctypes.c_uint64),('sp1',ctypes.c_uint64),('gpr',ctypes.c_uint64*8),('xmm',ctypes.c_ubyte*160),('mx0',ctypes.c_uint32),('mx1',ctypes.c_uint32),('fp0',ctypes.c_uint16),('fp1',ctypes.c_uint16),('pad',ctypes.c_uint32),('flags',ctypes.c_uint64),('guard',ctypes.c_uint64)]
obs=load(D/'observer.so',['observe_ms'])['observe_ms'];obs.argtypes=[ctypes.POINTER(Context)];obs.restype=None
gpre=[0x13579bdf24680000+i for i in range(1,9)];xmme=b''.join(struct.pack('<QQ',0x1234567800000000+i,0x89abcdef00000000+i) for i in range(6,16));calls=0
for name,r,code in data:
 ptr=ctypes.cast(fs[name],ctypes.c_void_p);assert ctypes.string_at(ptr,len(code))==code
 for a,b in list(itertools.product((0,1,2,1<<63,MASK),repeat=2))+[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(32)]:
  ctx=Context();ctx.fn=ptr.value;ctx.args[:]=[a,b]+[rng.getrandbits(64) for _ in range(6)];obs(ctypes.byref(ctx))
  assert ctx.result==expected(r['ops'],r['result'],a,b)&MASK and ctx.sp0==ctx.sp1 and list(ctx.gpr)==gpre and bytes(ctx.xmm)==xmme and ctx.mx0==ctx.mx1 and ctx.fp0==ctx.fp1 and not(ctx.flags&(1<<10)) and ctx.guard==1;calls+=1
 assert ctypes.string_at(ptr,len(code))==code
for fn,args,want in [('frame_coff_byte',(0,1,32,0),MASK),('frame_coff_byte',(64,1,24,0),MASK),('frame_coff_byte',(64,1,288,0),MASK),('frame_coff_byte',(64,129,32,0),MASK),('frame_check',(64,32,0,0),0),('name_emit',(1,0,48),MASK)]:assert ask(fn,*args)==want
F=z3.BitVec('F',64);hyp=[z3.UGE(F,32),z3.ULE(F,272),F&15==0];sm=((z3.LShR(F,3)-1)<<4)|2;sm_dec=z3.LShR(sm,4)*8+8;lg=z3.LShR(F,3);proofs=[]
for k,bad in [('small_alloc_decode',z3.And(z3.ULE(F,128),sm_dec!=F)),('large_alloc_decode',z3.And(z3.UGT(F,128),lg*8!=F)),('no_page_probe_extent',z3.UGE(F,4096))]:
 s=z3.Solver();s.add(*hyp,bad);assert s.check()==z3.unsat;proofs.append({'name':k,'sha256':sha(s.to_smt2().encode())})
for fd,dll,fs,raw in live:verify_loaded_symbols(fd,fs);assert os.pread(fd,len(raw)+1,0)==raw
out={'schema':'hepta.audit.native-win64-frame-unwind-coff.v1','actual_native_container_core_sha256':p.sha256,'actual_native_container_object_sha256':sha((D/'container.o').read_bytes()),'actual_native_planner_core_sha256':q.sha256,'actual_native_queries':counts,'actual_coff_objects':len(groups),'actual_reference_equal':len(groups),'actual_static_pe_links':exe_count,'actual_linux_ms_abi_calls':calls,'actual_invalid_controls':6,'actual_frame_geometry_unsat':proofs,'actual_groups':groups,'scope':'bounded pure native Microsoft x64 private stack frame, exact V1 ALLOC_SMALL/LARGE metadata and ADDR32NB pdata/COFF. Actual GNU static PE link and RVA checks plus Linux MS ABI exact text; no Windows loader/unwind execution/OS/CI/default/production. Microsoft official x64 exception handling reference https://learn.microsoft.com/en-us/cpp/build/exception-handling-x64?view=msvc-180'}
(D/'ACTUAL.json').write_text(json.dumps(out,indent=2,sort_keys=True)+'\n');print(json.dumps({k:v for k,v in out.items() if k!='actual_groups'},sort_keys=True))
