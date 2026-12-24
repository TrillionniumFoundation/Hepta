from pathlib import Path
import ctypes,hashlib,json,struct,subprocess,sys,random,itertools
import z3
CORE,D,ELF,COFF=map(Path,sys.argv[1:5]);sys.path.insert(0,str(CORE.resolve()))
from hepta.hia_agent_assembly import assemble_program,render_assembly
from hepta.hia_program import verify_program
from hepta.hia_program_native import emit_program_machine
from hepta.hia_machine_elf import _reference_write_elf_object
from hepta.hia_windows_x64_scalar import _coff
sha=lambda b:hashlib.sha256(b).hexdigest();M=(1<<64)-1
p=assemble_program((D/'join.hepta').read_bytes());assert emit_program_machine(p).object_bytes==(D/'planner.o').read_bytes()
ec=assemble_program((ELF/'elf_alias.hepta').read_bytes());assert emit_program_machine(ec).object_bytes==(ELF/'container.o').read_bytes()
cc=assemble_program((COFF/'coff_container.hepta').read_bytes());assert emit_program_machine(cc).object_bytes==(COFF/'container.o').read_bytes()
l=ctypes.CDLL(str((D/'planner.so').resolve()));el=ctypes.CDLL(str((ELF/'container.so').resolve()));cl=ctypes.CDLL(str((COFF/'container.so').resolve()));f={}
for name,n,owner in [('join_byte',3,l),('container_byte',5,el),('offset_step',3,el),('str_step',3,el),('symbol_byte',6,el),('coff_byte',3,cl),('name_emit',3,cl)]:
 fn=getattr(owner,name);fn.argtypes=[ctypes.c_uint64]*n;fn.restype=ctypes.c_uint64;f[name]=fn
queries={n:0 for n in f}
def ask(name,*a):queries[name]+=1;return f[name](*a)
OP={1:'int.add.wrap',2:'int.sub.wrap',3:'int.mul.wrap',4:'bit.and',5:'bit.or',6:'bit.xor'}
def calc(op,a,b):return {0:lambda:a,1:lambda:a+b,2:lambda:a-b,3:lambda:a*b,4:lambda:a&b,5:lambda:a|b,6:lambda:a^b}[op]()
def source(name,case):
 kind,ca,cb,top,ta,tb,fop,fa,fb,jop,ja=case
 names=['a','b','c','d'];params=[{'name':n,'type':'u64'} for n in names];ops=[];aa,bb=names[ca],names[cb]
 if kind==2:
  for x,z in [(aa,'sa'),(bb,'sb')]:ops.append({'op':'int.cast','args':[x],'out':[{'name':z,'type':'i64'}],'attrs':{'mode':'wrap'}})
  aa,bb='sa','sb'
 ops.append({'op':'compare.eq' if kind==0 else 'compare.lt','args':[aa,bb],'out':[{'name':'cond','type':'bool'}],'attrs':{}})
 def arm(prefix,op,a,b):
  ps=[{'name':prefix+str(i),'type':'u64'} for i in range(4)];ins=[p['name'] for p in ps];ar=[];out=ins[a]
  if op:
   out=prefix+'r';ar.append({'op':OP[op],'args':[ins[a],ins[b]],'attrs':{},'out':[{'name':out,'type':'u64'}]})
  return {'id':prefix,'params':ps,'ops':ar,'term':{'op':'jump','target':'join','args':[out,ins[ja]]}}
 blocks=[{'id':'entry','params':params,'ops':ops,'term':{'op':'branch','cond':'cond','then':{'target':'yes','args':names},'else':{'target':'no','args':names}}},arm('yes',top,ta,tb),arm('no',fop,fa,fb)]
 joinps=[{'name':'phi','type':'u64'},{'name':'carry','type':'u64'}];joinops=[];joinret='phi'
 if jop:joinret='jr';joinops.append({'op':OP[jop],'args':['phi','carry'],'attrs':{},'out':[{'name':joinret,'type':'u64'}]})
 blocks.append({'id':'join','params':joinps,'ops':joinops,'term':{'op':'ret','values':[joinret]}})
 doc={'schema':'hepta.hia.program.v8','module':'detached_pure_join','exports':[name],'functions':[{'name':name,'params':params,'returns':['u64'],'effects':[],'entry':'entry','blocks':blocks}]}
 checked=verify_program(doc);raw=render_assembly(doc).encode();assert assemble_program(raw).canonical_bytes==checked.canonical_bytes
 return checked,raw
def pack(x):
 k,a,b,t,ta,tb,f,fa,fb,jop,ja=x;return k|(a<<2)|(b<<4)|(t<<6)|(ta<<9)|(tb<<11)|(f<<13)|(fa<<16)|(fb<<18)|(jop<<20)|(ja<<23)
def expected(case,v):
 kind,a,b,t,ta,tb,f,fa,fb,jop,ja=case
 if isinstance(v[0],z3.BitVecRef):
  cond=v[a]==v[b] if kind==0 else z3.ULT(v[a],v[b]) if kind==1 else v[a]<v[b]
  return calc(jop,z3.If(cond,calc(t,v[ta],v[tb]),calc(f,v[fa],v[fb])),v[ja])
 def signed(x):return x if x<1<<63 else x-(1<<64)
 cond=v[a]==v[b] if kind==0 else v[a]<v[b] if kind==1 else signed(v[a])<signed(v[b])
 return calc(jop,calc(t,v[ta],v[tb]) if cond else calc(f,v[fa],v[fb]),v[ja])&M
def decode_arm(code,regs):
 assert len(code) in (4,7,8) and code[-1]==195 and code[0]&0xfb==0x48 and code[1]==137 and code[2]&0xc7==0xc0
 a=((code[2]>>3)&7)+(8 if code[0]&4 else 0);assert a in regs;v=regs[a]
 if len(code)==4:return v
 rex=code[3];assert rex&0xfa==0x48
 if len(code)==8:
  assert code[4:6]==bytes.fromhex('0faf') and not rex&4 and code[6]&0xf8==0xc0
  b=(code[6]&7)+(8 if rex&1 else 0);assert b in regs;return v*regs[b]
 op={1:1,41:2,33:4,9:5,49:6}[code[4]];assert code[5]&0xc7==0xc0 and not rex&1
 b=((code[5]>>3)&7)+(8 if rex&4 else 0);assert b in regs
 return calc(op,v,regs[b])
def decode(code,v,abi):
 regs=dict(zip((7,6,2,1) if abi==1 else (1,2,8,9),v))
 rex=code[0];assert rex&0xf8==0x48 and not rex&2 and code[1]==57 and code[2]>>6==3
 a=(code[2]&7)+(8 if rex&1 else 0);b=((code[2]>>3)&7)+(8 if rex&4 else 0);assert a in regs and b in regs
 j=code[3];assert j in (117,115,125);skip=code[4];target=5+skip;assert skip in (5,8,9) and 5<target<len(code)
 jump=target-2;assert code[jump]==235;join=target+code[jump+1];assert target<join<len(code) and code[jump+1] in (3,6,7)
 yes=decode_arm(code[5:jump]+b'\xc3',regs);no=decode_arm(code[target:join]+b'\xc3',regs)
 cond=regs[a]==regs[b] if j==117 else z3.ULT(regs[a],regs[b]) if j==115 else regs[a]<regs[b]
 merged=z3.If(cond,yes,no);tail=code[join:];assert tail[-1]==195
 if tail==b"\xc3":return merged,target,join
 rex=tail[0];assert rex&0xfa==0x48
 if len(tail)==5:
  assert tail[1:3]==bytes.fromhex("0faf") and not rex&4 and tail[3]&0xf8==0xc0;rr=(tail[3]&7)+(8 if rex&1 else 0);assert rr in regs;result=merged*regs[rr]
 else:
  assert len(tail)==4 and tail[2]&0xc7==0xc0 and not rex&1;rr=((tail[2]>>3)&7)+(8 if rex&4 else 0);assert rr in regs;op={1:1,41:2,33:4,9:5,49:6}[tail[1]];result=calc(op,merged,regs[rr])
 return result,target,join
rng=random.Random(202612242042);cases=[]
for k,a,b in itertools.product(range(3),range(4),range(4)):
 for j in range(5):
  t=(k+a+j)%7;ff=(b+j*2)%7;ta=(a+j)%4;tb=(b+j+1)%4 if t else 0;fa=(b+j)%4;fb=(a+j+2)%4 if ff else 0
  joinop=(k+a+b+j)%7;ja=(a+j+1)%4 if joinop else 0;cases.append((k,a,b,t,ta,tb,ff,fa,fb,joinop,ja))
assert len(cases)==240 and len(set(cases))==240
vals=[z3.BitVec('a'+str(i),64) for i in range(4)];rows={1:[],2:[]};fixtures={};mutants=[]
for i,case in enumerate(cases):
 name=f'join_{i}';core,raw=source(name,case);fixtures[name]={'core_sha256':core.sha256,'source_sha256':sha(raw),'source_hex':raw.hex()}
 desc=pack(case);want=expected(case,vals)
 for abi in (1,2):
  n=ask('join_byte',abi,desc,0);assert 14<=n<=26;code=bytes(ask('join_byte',abi,desc,q) for q in range(1,n+1));assert ask('join_byte',abi,desc,n+1)==0xffffffff
  got,target,join=decode(code,vals,abi);s=z3.Solver();s.set(timeout=10000);s.add(got!=want);assert s.check()==z3.unsat
  row={'source':name,'symbol':f'join_{abi}_{i}','descriptor':desc,'case':case,'actual_code_hex':code.hex(),'core_sha256':core.sha256,'proof_sha256':sha(s.to_smt2().encode()),'actual_branch_target':target,'actual_join_target':join}
  if abi==2:
   nm=row['symbol'].encode();length=ask('coff_byte',len(code),len(nm),0);o=bytearray()
   for pos in range(1,length+1):
    v=ask('coff_byte',len(code),len(nm),pos);tag=v>>32
    if tag==0:b=v
    elif tag==1:b=code[v&0xffffffff]
    elif tag==2:j=v&0xffffffff;b=ask('name_emit',len(nm),j,nm[j])
    else:raise AssertionError(tag)
    assert b<=255;o.append(b)
   rawobj=bytes(o);assert rawobj==_coff(code,row['symbol']);row['actual_native_coff_sha256']=sha(rawobj);row['actual_native_coff_hex']=rawobj.hex()
  rows[abi].append(row)
  if i<12:
   b=bytearray(code);b[4]=1
   try:decode(bytes(b),vals,abi);raise RuntimeError('mutant accepted')
   except AssertionError:mutants.append({'source':name,'abi':abi,'control':'branch_target_in_middle','never_executed':True})
   b=bytearray(code);b[target-1]=1
   try:decode(bytes(b),vals,abi);raise RuntimeError('bad join target accepted')
   except AssertionError:mutants.append({'source':name,'abi':abi,'control':'join_target_in_middle','never_executed':True})

for abi,desc in [(0,0),(3,0),(1,3),(2,7<<6),(1,1<<11),(2,1<<25)]:assert ask('join_byte',abi,desc,0)==0xffffffff
# Each separate target module is native HIA byte-output ELF, with exact reference.
def emit_elf(abi):
 code=bytearray();symbols=[]
 for r in rows[abi]:
  b=bytes.fromhex(r['actual_code_hex']);off=len(code);end=ask('offset_step',16384,off,len(b));code+=b;assert end==len(code);symbols.append({'name':r['symbol'],'offset':off,'size':len(b),'global':True})
 symbols.sort(key=lambda r:r['name'].encode());N=len(symbols);T=len(code);L=1+sum(len(r['name'])+1 for r in symbols);strings=bytearray(1);offs=[]
 for r in symbols:
  nm=r['name'].encode();offs.append(len(strings));end=ask('str_step',L,len(strings),len(nm));strings+=nm+b'\0';assert end==len(strings)
 length=ask('container_byte',T,N,L,16,0);out=bytearray()
 for q in range(1,length+1):
  v=ask('container_byte',T,N,L,16,q);tag=v>>32
  if tag==0:b=v
  elif tag==1:b=code[v&0xffffffff]
  elif tag==2:
   i=(v>>16)&65535;j=v&65535;r=symbols[i];b=ask('symbol_byte',N|(i<<10)|(L<<20),T,r['offset'],r['size'],offs[i],j)
  elif tag==3:b=strings[v&0xffffffff]
  else:raise AssertionError(tag)
  assert b<=255;out.append(b)
 obj=bytes(out);assert obj==_reference_write_elf_object(bytes(code),symbols,[],text_alignment=16)
 op=D/f'join_{abi}.o';so=D/f'join_{abi}.so';op.write_bytes(obj);subprocess.run(['cc','-shared','-o',str(so),str(op)],check=True);return ctypes.CDLL(str(so.resolve())),{'native_exact_object_sha256':sha(obj),'actual_linked_dso_sha256':sha(so.read_bytes()),'machine_text_bytes':T}
tables={};elfs={}
for abi in (1,2):tables[abi],elfs[abi]=emit_elf(abi)
obs=ctypes.CDLL(str((D/'observer_sysv.so').resolve())).check_entry;obs.argtypes=[ctypes.c_void_p]+[ctypes.c_uint64]*4+[ctypes.POINTER(ctypes.c_uint64)];obs.restype=ctypes.c_uint32
ms=ctypes.CDLL(str((D/'observer_ms.so').resolve())).observe_ms
class Context(ctypes.Structure):
 _fields_=[('fn',ctypes.c_uint64),('args',ctypes.c_uint64*8),('result',ctypes.c_uint64),('sp0',ctypes.c_uint64),('sp1',ctypes.c_uint64),('gpr',ctypes.c_uint64*8),('xmm',ctypes.c_ubyte*160),('mx0',ctypes.c_uint32),('mx1',ctypes.c_uint32),('fp0',ctypes.c_uint16),('fp1',ctypes.c_uint16),('pad',ctypes.c_uint32),('flags',ctypes.c_uint64),('guard',ctypes.c_uint64)]
ms.argtypes=[ctypes.POINTER(Context)];ms.restype=None
gpre=[0x13579bdf24680000+i for i in range(1,9)];xmme=b''.join(struct.pack('<QQ',0x1234567800000000+i,0x89abcdef00000000+i) for i in range(6,16));counts={};digests={}
for abi in (1,2):
 calls=0;digest=hashlib.sha256();rng=random.Random(202612242042)
 for row in rows[abi]:
  code=bytes.fromhex(row['actual_code_hex']);ptr=ctypes.cast(getattr(tables[abi],row['symbol']),ctypes.c_void_p).value;assert ctypes.string_at(ptr,len(code))==code
  inputs=[(a,b,0x123456789abcdef0,M) for a,b in itertools.product((0,1,2,1<<63,M),repeat=2)]+[tuple(rng.getrandbits(64) for _ in range(4)) for _ in range(231)]
  for v in inputs:
   want=expected(row['case'],v)
   if abi==1:
    r=ctypes.c_uint64();assert obs(ptr,*v,ctypes.byref(r))==1 and r.value==want
   else:
    ctx=Context();ctx.fn=ptr;ctx.args[:]=list(v)+[rng.getrandbits(64) for _ in range(4)];ms(ctypes.byref(ctx));assert ctx.result==want and ctx.sp0==ctx.sp1 and list(ctx.gpr)==gpre and bytes(ctx.xmm)==xmme and ctx.mx0==ctx.mx1 and ctx.fp0==ctx.fp1 and not(ctx.flags&(1<<10)) and ctx.guard==1
   calls+=1;digest.update(struct.pack('<5Q',*v,want))
  assert ctypes.string_at(ptr,len(code))==code
 counts[abi]=calls;digests[abi]=digest.hexdigest()
(D/'FIXTURES.json').write_text(json.dumps(fixtures,sort_keys=True,indent=2)+'\n')
r={'schema':'hepta.audit.native-x64-pure-join-cfg.v1','actual_native_core_sha256':p.sha256,'actual_native_object_sha256':sha((D/'planner.o').read_bytes()),'actual_verified_source_cfgs':len(cases),'actual_machine_unsat_by_abi':{k:len(v) for k,v in rows.items()},'actual_native_elfs':elfs,'actual_native_ms_coff_objects':len(rows[2]),'actual_native_queries':queries,'actual_invalid_descriptors':6,'actual_malformed_branch_target_decoder_refusals':mutants,'actual_abi_calls':counts,'actual_abi_digests':digests,'scope':'exact pure four-block acyclic diamond-join, equality/unsigned/signed compare and one wrap/bit/identity op per arm and a shared typed join operation, explicit SysV and MS target profiles; ordinary source fixtures verified, native descriptor-to-machine bytes and independent whole branch proof, actual native Linux ABI. No whole CFG parser/default/Windows runtime','actual_cases':rows}
(D/'REPORT.json').write_text(json.dumps(r,sort_keys=True,indent=2)+'\n');print({k:v for k,v in r.items() if k not in ('actual_cases','actual_malformed_branch_target_decoder_refusals')})
