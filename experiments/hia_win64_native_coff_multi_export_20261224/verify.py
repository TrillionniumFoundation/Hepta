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
p=assemble_program((D/'coff_multi.hepta').read_bytes());assert p.sha256=='d04433d7024ccd916ddf09a762cc55aae3789310be7177cdb30c1ceaf73a24ff';assert emit_program_machine(p).object_bytes==(D/'container.o').read_bytes()
q=assemble_program((R/'win64_stream_register.hepta').read_bytes());assert q.sha256=='98aeabd4992fbe4108ceedbb9b388187758cf3d82a2bc181e493586e74c4ebc6';assert emit_program_machine(q).object_bytes==(R/'planner.o').read_bytes()
f=load(D/'container.so',['coff_byte','offset_step','str_step','symbol_byte','name_emit']);g=load(R/'planner.so',['frontier','initial','step','finish'])
for n,a in [('coff_byte',4),('offset_step',3),('str_step',2),('symbol_byte',6),('name_emit',3)]:f[n].argtypes=[ctypes.c_uint64]*a;f[n].restype=ctypes.c_uint64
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
def core_source(name,ops,ret):
 params=[{'name':'a','type':'u64'},{'name':'b','type':'u64'}];names=['a','b']+['v'+str(i) for i in range(len(ops))];opnames={1:'int.add.wrap',2:'int.sub.wrap',3:'int.mul.wrap',4:'bit.and',5:'bit.or',6:'bit.xor'}
 return verify_program({'schema':'hepta.hia.program.v8','module':'dag_fixture','exports':[name],'functions':[{'name':name,'params':params,'returns':['u64'],'effects':[],'entry':'entry','blocks':[{'id':'entry','params':params,'ops':[{'op':opnames[op],'args':[names[a],names[b]],'out':[{'name':names[i+2],'type':'u64'}],'attrs':{}} for i,(op,a,b) in enumerate(ops)],'term':{'op':'ret','values':[names[ret]]}}]}]})
def expected(ops,ret,a,b):
 v=[a,b]
 for op,x,y in ops:
  a,b=v[x],v[y];v.append({1:a+b,2:a-b,3:a*b,4:a&b,5:a|b,6:a^b}[op]&MASK)
 return v[ret]
def reference_multi(text,records):
 strings=bytearray(b'\0'*4);syms=bytearray()
 for row in records:
  name=row['name'].encode()
  if len(name)<=8:field=name.ljust(8,b'\0')
  else:field=struct.pack('<II',0,len(strings));strings.extend(name+b'\0')
  syms.extend(struct.pack('<8sIhHBB',field,row['offset'],1,0x20,2,0))
 struct.pack_into('<I',strings,0,len(strings));at=(60+len(text)+3)&-4
 return struct.pack('<HHIIIHH',0x8664,1,0,at,len(records),0,0)+struct.pack('<8sIIIIIIHHI',b'.text\0\0\0',0,0,len(text),60,0,0,0,0,0x60500020)+text+bytes(at-60-len(text))+syms+strings
def parse(obj,code,records):
 h=struct.unpack_from('<HHIIIHH',obj,0);assert h[:3]==(0x8664,1,0) and h[4:]==(len(records),0,0);sym=h[3]
 sec=struct.unpack_from('<8sIIIIIIHHI',obj,20);assert sec==(b'.text\0\0\0',0,0,len(code),60,0,0,0,0,0x60500020)
 assert obj[60:60+len(code)]==code and obj[60+len(code):sym]==bytes(sym-60-len(code))
 st=sym+18*len(records);length=struct.unpack_from('<I',obj,st)[0];assert st+length==len(obj);actual=[]
 for i,row in enumerate(records):
  raw,val,sec,typ,sc,aux=struct.unpack_from('<8sIhHBB',obj,sym+18*i);assert (val,sec,typ,sc,aux)==(row['offset'],1,0x20,2,0)
  if raw[:4]==bytes(4):
   off=struct.unpack('<II',raw)[1];assert 4<=off<length;name=obj[st+off:obj.index(0,st+off)].decode()
  else:name=raw.rstrip(bytes(1)).decode()
  assert name==row['name'];actual.append((name,val))
 return {'header':h,'section_characteristics':0x60500020,'string_table_length':length,'records':actual}
prior=json.loads((R/'actual.json').read_bytes());pool=prior['actual_cases'];rng=random.Random(202612242022);names=set();letters=b'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ_';groups=[];data=[];mutants=0
for gi in range(3):
 for n in (1,2,4,8,16):
  rows=rng.sample(pool,n);text=bytearray();records=[];offset=0;stroff=4;strings=bytearray(bytes(4));nameoffs=[];groupdata=[]
  for i,row in enumerate(rows):
   k=(1,7,8,9,16,64,127,128)[(gi+i)%8]
   while True:
    name=chr(rng.choice(letters))+''.join(chr(rng.choice(letters+b'0123456789')) for _ in range(k-1))
    if name not in names and name!=row['name']:names.add(name);break
   p0=core_source(row['name'],row['ops'],row['result']);assert p0.sha256==row['core_sha256'];p1=core_source(name,row['ops'],row['result']);alpha=json.loads(p1.canonical_bytes);alpha['exports']=[row['name']];alpha['functions'][0]['name']=row['name'];assert verify_program(alpha).canonical_bytes==p0.canonical_bytes
   code=compile_actual(row);assert len(text)==offset;records.append({'name':name,'offset':offset});offset=ask('offset_step',16384,offset,len(code));assert offset!=MASK;text.extend(code);groupdata.append((name,row,code,p1.sha256))
   nm=name.encode();nameoffs.append(0 if k<=8 else stroff)
   moved=ask('str_step',stroff,k);assert moved!=MASK
   if k>8:
    assert len(strings)==stroff
    for j,b in enumerate(nm):strings.append(ask('name_emit',k,j,b))
    strings.append(ask('name_emit',k,k,256))
   assert moved==len(strings);stroff=moved
  assert stroff==len(strings) and offset==len(text)
  total=offset;length=ask('coff_byte',total,n,stroff,0);obj=bytearray();req=[0]*5
  for pos in range(1,length+1):
   v=ask('coff_byte',total,n,stroff,pos);tag=v>>32
   if tag==0:b=v
   elif tag==1:b=text[v&0xffffffff]
   elif tag==2:
    idx=(v>>16)&65535;q=v&65535;rec=records[idx];ln=len(rec['name']);b=ask('symbol_byte',total,rec['offset'],ln,nameoffs[idx],stroff,q)
    if b>>32==4:
     j=b&0xffffffff;assert j<ln;b=ask('name_emit',ln,j,rec['name'].encode()[j]);req[4]+=1
   elif tag==3:b=strings[v&0xffffffff]
   else:raise AssertionError(tag)
   assert b<=255;obj.append(b);req[tag]+=1
  assert ask('coff_byte',total,n,stroff,length+1)==MASK
  raw=bytes(obj);ref=reference_multi(bytes(text),records);assert raw==ref
  if n==1:assert raw==_coff(bytes(text),records[0]['name'])
  geometry=parse(raw,bytes(text),records)
  stem=f'g{gi}_n{n}';op=D/(stem+'.obj');op.write_bytes(raw)
  dump=subprocess.run(['objdump','-h','-t',str(op)],check=True,capture_output=True,text=True,timeout=10).stdout;assert 'pe-x86-64' in dump and all(rec['name'] in dump for rec in records);(D/(stem+'.objdump.txt')).write_text(dump)
  if n==1:
   for pos in (0,2,8,56):
    bad=bytearray(raw);bad[pos]^=1
    try:parse(bytes(bad),bytes(text),records)
    except (AssertionError,struct.error,ValueError,UnicodeError):mutants+=1
    else:raise AssertionError('mutant accepted')
  groups.append({'group':stem,'actual_native_coff_sha256':sha(raw),'actual_reference_sha256':sha(ref),'actual_objdump_sha256':sha(dump.encode()),'actual_symbols':records,'actual_geometry':geometry,'actual_requests_by_tag':req,'renamed_core_identities':[x[3] for x in groupdata]})
  data.extend(groupdata)
# Actual Linux diagnostic exact COFF text in closed ELF batches.
class Context(ctypes.Structure):
 _fields_=[('fn',ctypes.c_uint64),('args',ctypes.c_uint64*8),('result',ctypes.c_uint64),('sp0',ctypes.c_uint64),('sp1',ctypes.c_uint64),('gpr',ctypes.c_uint64*8),('xmm',ctypes.c_ubyte*160),('mx0',ctypes.c_uint32),('mx1',ctypes.c_uint32),('fp0',ctypes.c_uint16),('fp1',ctypes.c_uint16),('pad',ctypes.c_uint32),('flags',ctypes.c_uint64),('guard',ctypes.c_uint64)]
assert ctypes.sizeof(Context)==352
obs=load(D/'observer.so',['observe_ms'])['observe_ms'];obs.argtypes=[ctypes.POINTER(Context)];obs.restype=None;gpre=[0x13579bdf24680000+i for i in range(1,9)];xmme=b''.join(struct.pack('<QQ',0x1234567800000000+i,0x89abcdef00000000+i) for i in range(6,16));calls=0
for start in range(0,len(data),96):
 part=data[start:start+96];blob=bytearray();symbols=[]
 for name,row,code,_ in part:symbols.append({'name':name,'offset':len(blob),'size':len(code),'global':True});blob.extend(code)
 op=D/f'diagnostic_{start}.o';op.write_bytes(write_elf_object(bytes(blob),symbols,[]));so=D/f'diagnostic_{start}.so';subprocess.run(['cc','-shared','-Wl,-z,noexecstack','-o',str(so),str(op)],check=True,timeout=20);fs=load(so,[x[0] for x in part])
 for name,row,code,_ in part:
  ptr=ctypes.cast(fs[name],ctypes.c_void_p);assert ctypes.string_at(ptr,len(code))==code
  for a,b in list(itertools.product((0,1,2,1<<63,MASK),repeat=2))+[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(32)]:
   ctx=Context();ctx.fn=ptr.value;ctx.args[:]=[a,b]+[rng.getrandbits(64) for _ in range(6)];obs(ctypes.byref(ctx));assert ctx.result==expected(row['ops'],row['result'],a,b)&MASK and ctx.sp0==ctx.sp1 and list(ctx.gpr)==gpre and bytes(ctx.xmm)==xmme and ctx.mx0==ctx.mx1 and ctx.fp0==ctx.fp1 and not(ctx.flags&(1<<10)) and ctx.guard==1;calls+=1
  assert ctypes.string_at(ptr,len(code))==code
bad=[('coff_byte',(0,1,4,0)),('coff_byte',(16385,1,4,0)),('coff_byte',(1,0,4,0)),('coff_byte',(1,17,4,0)),('coff_byte',(1,1,134,0)),('str_step',(3,9)),('symbol_byte',(1,0,8,4,5,0)),('symbol_byte',(1,0,9,0,20,0)),('name_emit',(1,0,48))]
for name,args in bad:assert ask(name,*args)==MASK
for fd,dll,fs,raw in live:verify_loaded_symbols(fd,fs);assert os.pread(fd,len(raw)+1,0)==raw
L,N,ST=z3.Ints('L N ST');sy=((60+L+3)/4)*4;strings=sy+18*N;end=strings+ST;hyp=[L>=1,L<=16384,N>=1,N<=16,ST>=4,ST<=4+129*N];proofs=[]
for label,bad_expr in [('text_sym',sy<60+L),('sym_str',strings<=sy),('alignment',sy%4!=0),('bounded',end>19000)]:
 ss=z3.Solver();ss.add(*hyp,bad_expr);assert ss.check()==z3.unsat;proofs.append({'name':label,'sha256':sha(ss.to_smt2().encode())})
result={'schema':'hepta.audit.native-win64-coff-multi-export.v1','actual_native_container_core_sha256':p.sha256,'actual_native_object_sha256':sha((D/'container.o').read_bytes()),'actual_native_queries':counts,'actual_complete_coff_objects':len(groups),'actual_independent_reference_byte_equal':len(groups),'actual_singleton_stock_byte_equal':3,'actual_binutils_object_parse':len(groups),'actual_exports':len(data),'actual_linux_ms_abi_calls':calls,'actual_invalid_controls':len(bad),'actual_unexecuted_structural_mutants':mutants,'actual_geometry_unsat':proofs,'actual_groups':groups,'scope':'native ordinary ASCII names1..128, 1..16 global independent true-leaf MS x64 code. Native multi-export COFF bytes, independent generalized leaf reference and binutils inspect. Actual Linux MS ABI via same code ELF relay, not actual Windows loader/OS/CI; no relocs/local/unwind/default/production.'}
(D/'ACTUAL.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print(json.dumps({k:v for k,v in result.items() if k!='actual_groups'},sort_keys=True))
