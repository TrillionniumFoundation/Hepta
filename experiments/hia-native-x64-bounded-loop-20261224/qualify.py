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
p=assemble_program((D/'loop.hepta').read_bytes());assert emit_program_machine(p).object_bytes==(D/'planner.o').read_bytes()
ec=assemble_program((ELF/'elf_alias.hepta').read_bytes());assert emit_program_machine(ec).object_bytes==(ELF/'container.o').read_bytes()
cc=assemble_program((COFF/'coff_container.hepta').read_bytes());assert emit_program_machine(cc).object_bytes==(COFF/'container.o').read_bytes()
l=ctypes.CDLL(str((D/'planner.so').resolve()));el=ctypes.CDLL(str((ELF/'container.so').resolve()));cl=ctypes.CDLL(str((COFF/'container.so').resolve()));f={}
for name,n,owner in [('loop_byte',4,l),('container_byte',5,el),('offset_step',3,el),('str_step',3,el),('symbol_byte',6,el),('coff_byte',3,cl),('name_emit',3,cl)]:
 fn=getattr(owner,name);fn.argtypes=[ctypes.c_uint64]*n;fn.restype=ctypes.c_uint64;f[name]=fn
queries={n:0 for n in f}
def ask(name,*a):queries[name]+=1;return f[name](*a)
from source import source
from hepta.hia_program_runtime import execute_program
def calc(op,a,b):return {1:lambda:a+b,2:lambda:a-b,3:lambda:a*b,4:lambda:a&b,5:lambda:a|b,6:lambda:a^b}[op]()
def expected(case,v):
 op,e=case;mask=(1<<e)-1
 count=v[0]&mask
 if isinstance(v[0],z3.BitVecRef):
  row=v[1]
  for i in range(mask):row=z3.If(z3.ULT(z3.BitVecVal(i,64),count),calc(op,row,v[2]),row)
  return row
 out=v[1]
 for _ in range(count):out=calc(op,out,v[2])&M
 return out
def decode(code,values,abi):
 regs=dict(zip((7,6,2) if abi==1 else (1,2,8),values));assert len(code) in (25,26) and code[-1]==195
 def mov(i,dst):
  rex,o,m=code[i:i+3];assert rex&0xf8==0x48 and rex&2==0 and o==137 and m>>6==3
  a=((m>>3)&7)+(8 if rex&4 else 0);b=(m&7)+(8 if rex&1 else 0);assert b==dst and a in regs;return regs[a]
 counter=mov(0,10);assert code[3:6]==bytes.fromhex('4983e2');mask=code[6];assert mask in (0,1,3,7,15,31);counter=counter&mask
 init=mov(7,0);assert code[10:14]==bytes.fromhex('4d85d274') and 15+code[14]==len(code)-1
 start=15;m=len(code)-22;assert m in (3,4);body=code[start:start+m];rex=body[0];assert rex&0xf8==0x48 and not rex&2
 if m==4:
  assert body[1:3]==bytes.fromhex('0faf') and body[3]&0xf8==0xc0 and not rex&4;src=(body[3]&7)+(8 if rex&1 else 0);op=3
 else:
  assert body[2]&0xc7==0xc0 and not rex&1;src=((body[2]>>3)&7)+(8 if rex&4 else 0);op={1:1,41:2,33:4,9:5,49:6}[body[1]]
 assert src in regs;step=regs[src];assert code[start+m:start+m+5]==bytes.fromhex('4983ea0175')
 delta=struct.unpack('b',code[start+m+5:start+m+6])[0];assert start+m+6+delta==start
 out=init
 for i in range(mask):out=z3.If(z3.ULT(z3.BitVecVal(i,64),counter),calc(op,out,step),out)
 return out,mask,op,delta
cases=list(itertools.product(range(1,7),range(6)));vals=[z3.BitVec('a'+str(i),64) for i in range(3)];rows={1:[],2:[]};fixtures={};mutants=[];lemmas=[];vmcalls=0
for e in range(6):
 mask=(1<<e)-1;v=z3.BitVec('counter_in_'+str(e),64);c=v&mask;s=z3.Solver();s.add(z3.UGT(c,mask));assert s.check()==z3.unsat;lemmas.append(sha(s.to_smt2().encode()))
 s=z3.Solver();s.add(z3.UGT(c,0),z3.Not(z3.ULT(c-1,c)));assert s.check()==z3.unsat;lemmas.append(sha(s.to_smt2().encode()))
for i,case in enumerate(cases):
 name=f'loop_{i}';core,raw=source(name,*case);fixtures[name]={'core_sha256':core.sha256,'source_sha256':sha(raw),'source_hex':raw.hex()}
 want=expected(case,vals);op,e=case
 for a,b,c in [(0,0,0),(1,1,3),(31,M,M),(M,0,1),(1<<63,2,7),(47,123,456),(32,1,1),(33,3,4)]:
  result=execute_program(core,name,[a,b,c]);assert result['status']=='returned' and result['result']==expected(case,(a,b,c));vmcalls+=1
 for abi in (1,2):
  n=ask('loop_byte',abi,op,e,0);assert n in (25,26);code=bytes(ask('loop_byte',abi,op,e,q) for q in range(1,n+1));assert ask('loop_byte',abi,op,e,n+1)==0xffffffff
  got,mask,k,delta=decode(code,vals,abi);s=z3.Solver();s.set(timeout=10000);s.add(got!=want);assert s.check()==z3.unsat
  row={'source':name,'symbol':f'loop_{abi}_{i}','case':case,'actual_code_hex':code.hex(),'core_sha256':core.sha256,'proof_sha256':sha(s.to_smt2().encode()),'actual_loop_mask':mask,'actual_backedge_delta':delta}
  if abi==2:
   nm=row['symbol'].encode();length=ask('coff_byte',len(code),len(nm),0);o=bytearray()
   for pos in range(1,length+1):
    z=ask('coff_byte',len(code),len(nm),pos);tag=z>>32
    if tag==0:b=z
    elif tag==1:b=code[z&0xffffffff]
    elif tag==2:j=z&0xffffffff;b=ask('name_emit',len(nm),j,nm[j])
    else:raise AssertionError(tag)
    assert b<=255;o.append(b)
   rawobj=bytes(o);assert rawobj==_coff(code,row['symbol']);row['actual_native_coff_sha256']=sha(rawobj);row['actual_native_coff_hex']=rawobj.hex()
  rows[abi].append(row);b=bytearray(code);b[-2]=1
  try:decode(bytes(b),vals,abi);raise RuntimeError('bad backedge accepted')
  except AssertionError:mutants.append({'source':name,'abi':abi,'control':'backedge_wrong_target','never_executed':True})
for abi,op,e in [(0,1,1),(3,1,1),(1,0,1),(2,7,1),(1,1,6)]:assert ask('loop_byte',abi,op,e,0)==0xffffffff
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
 op=D/f'loop_{abi}.o';so=D/f'loop_{abi}.so';op.write_bytes(obj);subprocess.run(['cc','-shared','-o',str(so),str(op)],check=True);return ctypes.CDLL(str(so.resolve())),{'native_exact_object_sha256':sha(obj),'actual_linked_dso_sha256':sha(so.read_bytes()),'machine_text_bytes':T}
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
   want=expected(row['case'],v[:3])
   if abi==1:
    r=ctypes.c_uint64();assert obs(ptr,*v,ctypes.byref(r))==1 and r.value==want
   else:
    ctx=Context();ctx.fn=ptr;ctx.args[:]=list(v)+[rng.getrandbits(64) for _ in range(4)];ms(ctypes.byref(ctx));assert ctx.result==want and ctx.sp0==ctx.sp1 and list(ctx.gpr)==gpre and bytes(ctx.xmm)==xmme and ctx.mx0==ctx.mx1 and ctx.fp0==ctx.fp1 and not(ctx.flags&(1<<10)) and ctx.guard==1
   calls+=1;digest.update(struct.pack('<5Q',*v,want))
  assert ctypes.string_at(ptr,len(code))==code
 counts[abi]=calls;digests[abi]=digest.hexdigest()
(D/'FIXTURES.json').write_text(json.dumps(fixtures,sort_keys=True,indent=2)+'\n')
r={'schema':'hepta.audit.native-x64-bounded-pure-loop.v1','actual_native_core_sha256':p.sha256,'actual_native_object_sha256':sha((D/'planner.o').read_bytes()),'actual_verified_source_cfgs':len(cases),'actual_stock_vm_calls':vmcalls,'count_and_termination_unsat':lemmas,'actual_machine_unsat_by_abi':{k:len(v) for k,v in rows.items()},'actual_native_elfs':elfs,'actual_native_ms_coff_objects':len(rows[2]),'actual_native_queries':queries,'actual_invalid_descriptors':5,'actual_malformed_branch_target_decoder_refusals':mutants,'actual_abi_calls':counts,'actual_abi_digests':digests,'scope':'exact bounded pure cyclic CFG, native actual conditional forward and loop backedge branches, count=a&((1<<exp)-1), modular arithmetic/bit recurrence, explicit SysV and MS target profiles; ordinary source fixtures verified, native descriptor-to-machine bytes and independent whole branch proof, actual native Linux ABI. No whole CFG parser/default/Windows runtime','actual_cases':rows}
(D/'REPORT.json').write_text(json.dumps(r,sort_keys=True,indent=2)+'\n');print({k:v for k,v in r.items() if k not in ('actual_cases','actual_malformed_branch_target_decoder_refusals')})
