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
p=assemble_program((D/'coff_container.hepta').read_bytes());assert p.sha256=='81070c9effa9646499aa7696c3b152959ffb313de5eba32c580275f6a36207c4';assert emit_program_machine(p).object_bytes==(D/'container.o').read_bytes()
q=assemble_program((R/'win64_stream_register.hepta').read_bytes());assert q.sha256=='98aeabd4992fbe4108ceedbb9b388187758cf3d82a2bc181e493586e74c4ebc6';assert emit_program_machine(q).object_bytes==(R/'planner.o').read_bytes()
f=load(D/'container.so',['coff_byte','name_emit']);g=load(R/'planner.so',['frontier','initial','step','finish'])
for n,a in [('coff_byte',3),('name_emit',3)]:f[n].argtypes=[ctypes.c_uint64]*a;f[n].restype=ctypes.c_uint64
for n,a in [('frontier',4),('initial',0),('step',5),('finish',4)]:g[n].argtypes=[ctypes.c_uint64]*a;g[n].restype=ctypes.c_uint64
counts={}
def ask(n,*a):counts[n]=counts.get(n,0)+1;return (f[n] if n in f else g[n])(*a)
def compile_actual(r):
 ops=r['ops'];n=len(ops);ret=r['result'];rows=[op|(a<<3)|(b<<9) for op,a,b in ops];need=1<<ret;after={}
 for i in range(n,0,-1):after[i]=need;need=ask('frontier',n,i,rows[i-1],need)
 m=ask('initial');out=bytearray()
 for i in range(1,n+1):
  ctrl=n|(i<<6);row=rows[i-1];size=ask('step',ctrl,row,m,after[i],0);nm=ask('step',ctrl,row,m,after[i],256);assert size<=7 and nm!=MASK;out.extend(ask('step',ctrl,row,m,after[i],t) for t in range(1,size+1));m=nm
 size=ask('finish',n,ret,m,0);out.extend(ask('finish',n,ret,m,t) for t in range(1,size+1))
 assert out.hex()==r['machine_hex'];return bytes(out)
def parse_coff(obj,code,name):
 h=struct.unpack_from('<HHIIIHH',obj,0);assert h[:3]==(0x8664,1,0) and h[4:]==(1,0,0)
 sy=h[3];row=struct.unpack_from('<8sIIIIIIHHI',obj,20);assert row==(bytes.fromhex('2e74657874000000'),0,0,len(code),60,0,0,0,0,0x60500020)
 assert obj[60:60+len(code)]==code and obj[60+len(code):sy]==bytes(sy-60-len(code))
 rn,val,sec,typ,sc,aux=struct.unpack_from('<8sIhHBB',obj,sy);assert (val,sec,typ,sc,aux)==(0,1,0x20,2,0)
 stlen=struct.unpack_from('<I',obj,sy+18)[0];assert sy+18+stlen==len(obj)
 actualname=rn.rstrip(bytes(1)).decode() if rn[:4]!=bytes(4) else obj[sy+22:].rstrip(bytes(1)).decode()
 assert actualname==name;return {'header':h,'section':{'size':len(code),'raw_offset':60,'characteristics':0x60500020},'string_table_length':stlen,'symbol':actualname}
def core_source(name,ops,ret):
 params=[{'name':'a','type':'u64'},{'name':'b','type':'u64'}];names=['a','b']+['v'+str(i) for i in range(len(ops))];opnames={1:'int.add.wrap',2:'int.sub.wrap',3:'int.mul.wrap',4:'bit.and',5:'bit.or',6:'bit.xor'}
 return verify_program({'schema':'hepta.hia.program.v8','module':'dag_fixture','exports':[name],'functions':[{'name':name,'params':params,'returns':['u64'],'effects':[],'entry':'entry','blocks':[{'id':'entry','params':params,'ops':[{'op':opnames[op],'args':[names[a],names[b]],'out':[{'name':names[i+2],'type':'u64'}],'attrs':{}} for i,(op,a,b) in enumerate(ops)],'term':{'op':'ret','values':[names[ret]]}}]}]})
def expected(ops,ret,a,b):
 v=[a,b]
 for op,x,y in ops:
  a,b=v[x],v[y];v.append({1:a+b,2:a-b,3:a*b,4:a&b,5:a|b,6:a^b}[op]&MASK)
 return v[ret]
prior=json.loads((R/'actual.json').read_bytes());rng=random.Random(202612242015);selected=[]
for n in (1,2,4,8,12,16,24,32):selected.extend(rng.sample([r for r in prior['actual_cases'] if len(r['ops'])==n and r['name'].startswith('dag_')],6))
letters=b'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ_';names=set();rows=[];data=[];mutants=0
for i,r in enumerate(selected):
 length=(1,7,8,9,16,64,127,128)[i%8]
 while True:
  name=chr(rng.choice(letters))+''.join(chr(rng.choice(letters+b'0123456789')) for _ in range(length-1))
  if name not in names and name!=r['name']:names.add(name);break
 src=core_source(r['name'],r['ops'],r['result']);assert src.sha256==r['core_sha256'];new=core_source(name,r['ops'],r['result']);doc=json.loads(new.canonical_bytes);doc['exports']=[r['name']];doc['functions'][0]['name']=r['name'];assert verify_program(doc).canonical_bytes==src.canonical_bytes
 code=compile_actual(r);rawname=name.encode();n=len(rawname);total=ask('coff_byte',len(code),n,0);obj=bytearray();req=[0,0,0]
 for pos in range(1,total+1):
  v=ask('coff_byte',len(code),n,pos);tag=v>>32
  if tag==0:b=v
  elif tag==1:b=code[v&0xffffffff]
  elif tag==2:
   j=v&0xffffffff;assert j<n;b=ask('name_emit',n,j,rawname[j])
  else:raise AssertionError(tag)
  assert b<=255;obj.append(b);req[tag]+=1
 assert ask('coff_byte',len(code),n,total+1)==MASK
 raw=bytes(obj);assert raw==_coff(code,name);geometry=parse_coff(raw,code,name)
 if i<4:
  for off in (0,2,8,56):
   bad=bytearray(raw);bad[off]^=1
   try:parse_coff(bytes(bad),code,name)
   except (AssertionError,struct.error,ValueError,UnicodeError):mutants+=1
   else:raise AssertionError('COFF mutant')
 (D/(f'case_{i}.obj')).write_bytes(raw);rows.append({'name':name,'old_core_sha256':src.sha256,'renamed_core_sha256':new.sha256,'code_hex':code.hex(),'native_coff_sha256':sha(raw),'stock_full_byte_equal':True,'coff_bytes':len(raw),'requests_by_tag':req,'independent_geometry':geometry});data.append((name,r,code))
# Same exact native COFF payload into ELF diagnostic; not Windows loader.
blob=bytearray();syms=[]
for name,r,code in data:syms.append({'name':name,'offset':len(blob),'size':len(code),'global':True});blob.extend(code)
obj=write_elf_object(bytes(blob),syms,[]);op=D/'diagnostic.o';op.write_bytes(obj);so=D/'diagnostic.so';subprocess.run(['cc','-shared','-Wl,-z,noexecstack','-o',str(so),str(op)],check=True,timeout=20);fs=load(so,[x[0] for x in data])
class Context(ctypes.Structure):
 _fields_=[('fn',ctypes.c_uint64),('args',ctypes.c_uint64*8),('result',ctypes.c_uint64),('sp0',ctypes.c_uint64),('sp1',ctypes.c_uint64),('gpr',ctypes.c_uint64*8),('xmm',ctypes.c_ubyte*160),('mx0',ctypes.c_uint32),('mx1',ctypes.c_uint32),('fp0',ctypes.c_uint16),('fp1',ctypes.c_uint16),('pad',ctypes.c_uint32),('flags',ctypes.c_uint64),('guard',ctypes.c_uint64)]
assert ctypes.sizeof(Context)==352
obs=load(D/'observer.so',['observe_ms'])['observe_ms'];obs.argtypes=[ctypes.POINTER(Context)];obs.restype=None
gpre=[0x13579bdf24680000+i for i in range(1,9)];xmme=b''.join(struct.pack('<QQ',0x1234567800000000+i,0x89abcdef00000000+i) for i in range(6,16));calls=0
for name,r,code in data:
 ptr=ctypes.cast(fs[name],ctypes.c_void_p);assert ctypes.string_at(ptr,len(code))==code
 for a,b in list(itertools.product((0,1,2,1<<63,MASK),repeat=2))+[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(32)]:
  ctx=Context();ctx.fn=ptr.value;ctx.args[:]=[a,b]+[rng.getrandbits(64) for _ in range(6)];obs(ctypes.byref(ctx));assert ctx.result==expected(r['ops'],r['result'],a,b)&MASK and ctx.sp0==ctx.sp1 and list(ctx.gpr)==gpre and bytes(ctx.xmm)==xmme and ctx.mx0==ctx.mx1 and ctx.fp0==ctx.fp1 and not(ctx.flags&(1<<10)) and ctx.guard==1;calls+=1
 assert ctypes.string_at(ptr,len(code))==code
bad=[('coff_byte',(0,1,0)),('coff_byte',(16385,1,0)),('coff_byte',(1,0,0)),('coff_byte',(1,129,0)),('name_emit',(1,0,48)),('name_emit',(9,9,97)),('name_emit',(129,0,97))]
for n,args in bad:assert ask(n,*args)==MASK
# independent bounded COFF geometry
L,N=z3.Ints('L N');sy=((60+L+3)/4)*4;st=sy+18;end=st+z3.If(N<=8,4,5+N);hyp=[L>=1,L<=16384,N>=1,N<=128]
proofs=[]
for k,bad_expr in [('text_sym_disjoint',sy<60+L),('symbol_string_disjoint',st<sy+18),('sym_alignment',sy%4!=0),('whole_bound',end>17000)]:
 s=z3.Solver();s.add(*hyp,bad_expr);assert s.check()==z3.unsat;proofs.append({'name':k,'sha256':sha(s.to_smt2().encode())})
for fd,dll,fs,raw in live:verify_loaded_symbols(fd,fs);assert os.pread(fd,len(raw)+1,0)==raw
out={'schema':'hepta.audit.native-win64-coff-container.v1','actual_container_core_sha256':p.sha256,'actual_container_object_sha256':sha((D/'container.o').read_bytes()),'actual_ms_planner_core_sha256':q.sha256,'actual_native_queries':counts,'actual_native_coff_objects':len(rows),'actual_full_stock_byte_equal':len(rows),'actual_linux_microsoft_abi_calls':calls,'actual_invalid_controls':len(bad),'actual_structural_mutants_unexecuted':mutants,'actual_bounded_geometry_proofs':proofs,'actual_cases':rows,'scope':'explicit native true leaf Microsoft x64 AMD64 COFF single ordinary named export, actual generated pure MS ABI text, independent exact COFF parse; diagnostic actual Linux same bytes, not Windows OS/loader/CI. No relocations/nonleaf unwind/default/production.'}
(D/'ACTUAL.json').write_text(json.dumps(out,indent=2,sort_keys=True)+'\n');print(json.dumps({k:v for k,v in out.items() if k!='actual_cases'},sort_keys=True))
