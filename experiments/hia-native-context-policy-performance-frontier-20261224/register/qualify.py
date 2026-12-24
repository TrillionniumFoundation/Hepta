"""Actual HIA-authored byte plan, native ELF emission, independent x86 subset proof."""
from pathlib import Path
import sys,json,hashlib,ctypes,struct,subprocess
import z3
core,d,container,original,inline=map(Path,sys.argv[1:6]);sys.path.insert(0,str(core.resolve()))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine
from hepta.hia_machine_elf import _reference_write_elf_object
sha=lambda b:hashlib.sha256(b).hexdigest();M=(1<<64)-1
p=assemble_program((d/'leaf_plan.hepta').read_bytes());assert emit_program_machine(p).object_bytes==(d/'plan.o').read_bytes()
e=assemble_program((container/'elf_alias.hepta').read_bytes());assert emit_program_machine(e).object_bytes==(container/'container.o').read_bytes()
def load(path,name,n):
 f=getattr(ctypes.CDLL(str(path.resolve())),name);f.argtypes=[ctypes.c_uint64]*n;f.restype=ctypes.c_uint64;return f
native=load(d/'plan.so','plan_byte',1);length=native(0);assert length==141
code=bytes(native(i) for i in range(1,length+1));assert native(length+1)==0xffffffff
assert code==(d/'reference.bin').read_bytes() and sha(code)==json.loads((d/'PLAN.json').read_text())['expected_text_sha256']
# Decode the actual emitted bytes independently, not instruction descriptors.
registers={0,1,2,6,7,8,9,10,11}
def decode(raw):
 pc=0;result={}
 while pc<len(raw):
  start=pc;rex=0
  if 0x40<=raw[pc]<0x50:rex=raw[pc];pc+=1
  w=64 if rex&8 else 32;op=raw[pc];pc+=1
  if op in (0x77,0x73):
   assert rex==0;disp=struct.unpack('b',raw[pc:pc+1])[0];pc+=1;assert disp>0;row=('ja' if op==0x77 else 'jae',pc+disp)
  elif op==0xc3:assert rex==0;row=('ret',)
  elif op==0x8d:assert rex==0 and raw[pc:pc+2]==bytes.fromhex('0440');pc+=2;row=('lea3',0,0,32)
  elif 0xb8<=op<=0xbf:
   assert w==32;reg=(op-0xb8)+(8 if rex&1 else 0);imm=struct.unpack_from('<I',raw,pc)[0];pc+=4;row=('imm',reg,imm,w)
  else:
   if op==0x0f:op=(op<<8)|raw[pc];pc+=1
   m=raw[pc];pc+=1;assert m>>6==3 and not rex&2
   rm=(m&7)+(8 if rex&1 else 0);reg=((m>>3)&7)+(8 if rex&4 else 0)
   if op==0xc1:assert (m>>3)&7==5;imm=raw[pc];pc+=1;assert imm<w;row=('shr',rm,imm,w)
   elif op==0x83:assert (m>>3)&7==1;imm=struct.unpack('b',raw[pc:pc+1])[0];pc+=1;row=('or',rm,imm,w)
   elif op==0xc7:assert (m>>3)&7==0 and w==64;imm=struct.unpack_from('<i',raw,pc)[0];pc+=4;row=('imm',rm,imm,w)
   elif op==0x0fb7:assert w==32;row=('movzx16',reg,rm,w)
   elif op==0x0faf:row=('imul',reg,rm,w)
   elif op==0x0f97:assert rex==0 and rm==0;row=('seta',rm)
   elif op==0x84:assert rex==0 and reg==rm==0;row=('test8',rm,reg,8)
   elif op in (0x0f42,0x0f43,0x0f44,0x0f45,0x0f46,0x0f47):assert w==64;row=({0x0f42:'cmovb',0x0f43:'cmovae',0x0f44:'cmove',0x0f45:'cmovne',0x0f46:'cmovbe',0x0f47:'cmova'}[op],reg,rm,w)
   elif op==0x89:row=('mov',rm,reg,w)
   elif op==0x39:row=('cmp',rm,reg,w)
   elif op==0x01:row=('add',rm,reg,w)
   elif op==0x31:row=('xor',rm,reg,w)
   else:raise ValueError(hex(op))
  result[start]=(pc,row)
 for start,(end,row) in result.items():
  if row[0] in ('ja','jae'):assert row[1] in result and row[1]>end
  elif row[0]=='ret':assert end==len(raw)
  else:assert row[1] in registers
  if row[0] in ('mov','movzx16','imul','cmp','add','xor','cmovb','cmovae','cmove','cmovne','cmovbe','cmova','test8','lea3'):assert row[2] in registers
 return result
decoded=decode(code)
def value64(v,w):return v if w==64 else z3.ZeroExt(32,z3.Extract(31,0,v))
def machine(v, cuts=None, trace=None):
 initial={reg:z3.BitVecVal(0,64) for reg in registers}
 for reg,val in zip((7,6,2,1,8),v):initial[reg]=val
 # Caller-saved scratch registers are independently arbitrary, not assumed zero.
 for reg in (0,9,10,11):initial[reg]=z3.BitVec('caller_scratch_'+str(reg),64)
 def go(pc,regs,flags,seen):
  assert pc not in seen;end,row=decoded[pc];op=row[0];reg=dict(regs)
  if pc in (0x1c,0x47,0x78):
   k={0x1c:0,0x47:1,0x78:2}[pc];dst=(2,1,8)[k]
   if trace is not None:trace['cost'].append((k,reg[dst]))
   if cuts is not None:reg[dst]=cuts[0][k]

  if op=='ret':return reg[0]
  if op in ('ja','jae'):
   assert flags is not None
   tag,x,y=flags;assert tag=='cmp';cond=z3.UGT(x,y) if op=='ja' else z3.UGE(x,y)
   return z3.If(cond,go(row[1],reg,flags,seen|{pc}),go(end,reg,flags,seen|{pc}))
  if op=='seta':
   assert flags is not None and flags[0]=='cmp';_,x,y=flags;dest=row[1];reg[dest]=z3.Concat(z3.Extract(63,8,reg[dest]),z3.If(z3.UGT(x,y),z3.BitVecVal(1,8),z3.BitVecVal(0,8)));return go(end,reg,flags,seen|{pc})
  dest,arg,w=row[1:]
  if op=='imm':reg[dest]=z3.BitVecVal(arg,64)
  elif op=='mov':reg[dest]=value64(reg[arg],w)
  elif op=='movzx16':reg[dest]=z3.ZeroExt(48,z3.Extract(15,0,reg[arg]))
  elif op=='cmp':
   flags=('cmp',value64(reg[dest],w),value64(reg[arg],w))
   if pc in (0x1e,0x47,0x85):
    k={0x1e:0,0x47:1,0x85:2}[pc]
    if trace is not None:trace['fit'].append((k,flags[1],flags[2]))
    if cuts is not None:flags=('cmp',z3.If(cuts[1][k],z3.BitVecVal(0,64),z3.BitVecVal(1,64)),z3.BitVecVal(0,64))
  elif op=='test8':flags=('test',z3.Extract(7,0,reg[dest])&z3.Extract(7,0,reg[arg]),z3.BitVecVal(0,8))
  elif op=='lea3':reg[dest]=value64(reg[arg]*3,w)
  elif op in ('cmovb','cmovae','cmove','cmovne','cmovbe','cmova'):
   assert flags is not None;tag,x,y=flags
   if op in ('cmovb','cmovae','cmovbe','cmova'):assert tag=='cmp';cond={'cmovb':z3.ULT,'cmovae':z3.UGE,'cmovbe':z3.ULE,'cmova':z3.UGT}[op](x,y)
   else:assert tag=='test';cond=(x==y) if op=='cmove' else (x!=y)
   reg[dest]=z3.If(cond,reg[arg],reg[dest])
  else:
   a=value64(reg[dest],w)
   if op=='shr':out=z3.LShR(a,arg)
   elif op=='or':out=a|z3.BitVecVal(arg,64)
   elif op=='imul':out=a*value64(reg[arg],w)
   elif op=='add':out=a+value64(reg[arg],w)
   elif op=='xor':out=a^value64(reg[arg],w)
   else:raise ValueError(op)
   reg[dest]=value64(out,w);flags=None
  return go(end,reg,flags,seen|{pc})
 return go(0,initial,None,set())
cap,w,*ps=z3.BitVecs('cap weights p0 p1 p2',64)
tw=w&65535;sw=z3.LShR(w,16)&65535
cost=[(p&0xffffffff)*sw+z3.LShR(p,32)*tw for p in ps];fit=[z3.ULE(p&0xffffffff,cap) for p in ps]
f0,f1,f2=fit;c0,c1,c2=cost
zero,one,two,none=[z3.BitVecVal(i,64) for i in range(4)]
want=z3.If(z3.And(f0,z3.Or(z3.Not(f1),z3.ULE(c0,c1)),z3.Or(z3.Not(f2),z3.ULE(c0,c2))),zero,z3.If(z3.And(f1,z3.Or(z3.Not(f0),z3.ULT(c1,c0)),z3.Or(z3.Not(f2),z3.ULE(c1,c2))),one,z3.If(f2,two,none)))
def check(expr):
 s=z3.Solver();s.set(timeout=10000);s.add(expr);res=s.check();assert res==z3.unsat,(res,s.reason_unknown());return sha(s.to_smt2().encode())
tr={'cost':[],'fit':[]};machine([cap,w,*ps],trace=tr);assert [x[0] for x in tr['cost']]==[0,1,2] and [x[0] for x in tr['fit']]==[0,1,2]
parts=[]
for (i,actual_cost),(j,actual_size,actual_cap) in zip(tr['cost'],tr['fit']):
 assert i==j
 parts.append({'cut':i,'cost_unsat':check(z3.simplify(actual_cost!=cost[i])),
               'fit_operands_unsat':check(z3.simplify(z3.Or(actual_size!=(ps[i]&0xffffffff),actual_cap!=cap)))})
a,b,l,u=z3.Ints('a b l u');bound=z3.And(a>=0,a<=4294967295,b>=0,b<=4294967295,l>=0,l<=65535,u>=0,u<=65535,a*l+b*u>=1<<49)
domain=check(bound)
c0,c1,c2=z3.BitVecs('score0 score1 score2',64);f0,f1,f2=z3.Bools('fit0 fit1 fit2')
want=z3.If(z3.And(f0,z3.Or(z3.Not(f1),z3.ULE(c0,c1)),z3.Or(z3.Not(f2),z3.ULE(c0,c2))),zero,z3.If(z3.And(f1,z3.Or(z3.Not(f0),z3.ULT(c1,c0)),z3.Or(z3.Not(f2),z3.ULE(c1,c2))),one,z3.If(f2,two,none)))
got=machine([cap,w,*ps],cuts=([c0,c1,c2],[f0,f1,f2]))
proof=check(z3.And(z3.ULT(c0,1<<49),z3.ULT(c1,1<<49),z3.ULT(c2,1<<49),got!=want))
# Container emitted by prior qualified native HIA object, exact static comparison.
cb=load(container/'container.so','container_byte',5);sb=load(container/'container.so','symbol_byte',6)
name='choose_profile';nb=name.encode();strings=b'\0'+nb+b'\0';N=1;T=len(code);L=len(strings)
sym=[{'name':name,'offset':0,'size':T,'global':True}]
size=cb(T,N,L,16,0);out=bytearray()
for pos in range(1,size+1):
 v=cb(T,N,L,16,pos);tag=v>>32
 if tag==0:x=v
 elif tag==1:x=code[v&0xffffffff]
 elif tag==2:
  i=(v>>16)&65535;j=v&65535;assert i==0
  x=sb(N|(i<<10)|(L<<20),T,0,T,1,j)
 elif tag==3:x=strings[v&0xffffffff]
 else:raise ValueError(tag)
 assert x<=255;out.append(x)
assert bytes(out)==_reference_write_elf_object(code,sym,[],text_alignment=16)
(d/'leaf.o').write_bytes(out);subprocess.run(['cc','-shared','-o',str(d/'leaf.so'),str(d/'leaf.o')],check=True)
lib=ctypes.CDLL(str((d/'leaf.so').resolve()));f=lib.choose_profile;f.argtypes=[ctypes.c_uint64]*5;f.restype=ctypes.c_uint64
ptr=ctypes.cast(f,ctypes.c_void_p).value;assert ctypes.string_at(ptr,len(code))==code
data=(inline/'INPUTS.bin').read_bytes();n=0
obs=ctypes.CDLL(str((d/'observer.so').resolve())).check_entry;obs.argtypes=[ctypes.c_void_p]+[ctypes.c_uint64]*5+[ctypes.POINTER(ctypes.c_uint64)];obs.restype=ctypes.c_uint32
for row in struct.iter_unpack('<6Q',data):
 result=ctypes.c_uint64();assert obs(ptr,*row[:5],ctypes.byref(result))==1 and result.value==row[5];n+=1
assert n==20000 and ctypes.string_at(ptr,len(code))==code
# Non-executed malformed control: branch into instruction must refuse.
mut=bytearray(code);mut[0]=0xff
try:decode(bytes(mut));raise RuntimeError('malformed branch accepted')
except (AssertionError,ValueError):pass
report={'schema':'hepta.audit.context-policy-explicit-native-register-leaf.v1','actual_plan_core_sha256':p.sha256,'actual_plan_object_sha256':sha((d/'plan.o').read_bytes()),'native_exact_text_sha256':sha(code),'native_exact_object_sha256':sha(out),'actual_text_bytes':len(code),'actual_instruction_count':len(decoded),'composed_decoded_x86_argmin_unsat':proof,'cutpoint_proofs':parts,'cost_domain_unsat':domain,'original_monolithic_proof_timeout_retained':True,'modeled_stack_body_unchanged':True,'modeled_callee_saved_body_unchanged':True,'actual_real_scalar_calls':n,'actual_gpr_sp_df_canary_checks':n,'actual_input_sha256':sha(data),'reference_assembler_text_exact':True,'native_hia_container_reference_exact':True,'malformed_instruction_refused':1,'scope':'fixed SysV five scalar inputs and single scalar result, exact native byte/ELF emission, independent decoded all-input pure model and finite actual execution; caller/loader environment remains assumed, no production/default change'}
(d/'REPORT.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(report)
