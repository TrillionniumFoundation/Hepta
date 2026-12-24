from pathlib import Path
import ctypes,hashlib,json,subprocess,sys
import z3
CORE,D,OLD=map(Path,sys.argv[1:4]);sys.path.insert(0,str(CORE.resolve()))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine
from hepta.hia_machine_elf import write_elf_object
sha=lambda b:hashlib.sha256(b).hexdigest();M=(1<<64)-1
p=assemble_program((D/'simplify.hepta').read_bytes());assert emit_program_machine(p).object_bytes==(D/'planner.o').read_bytes()
lib=ctypes.CDLL(str((D/'planner.so').resolve()));orig=ctypes.CDLL(str((OLD/'planner.so').resolve()));f={}
for name,n,owner in [('fold',1,lib),('rewrite_return',2,lib),('zero_byte',1,lib),('plan_byte',2,orig)]:
 fn=getattr(owner,name);fn.argtypes=[ctypes.c_uint64]*n;fn.restype=ctypes.c_uint64;f[name]=fn
queries={n:0 for n in f}
def ask(name,*a):queries[name]+=1;return f[name](*a)
values=[z3.BitVec('a'+str(i),64) for i in range(4)]
def calc(op,a,b):return {1:lambda:a+b,2:lambda:a-b,3:lambda:a*b,4:lambda:a&b,5:lambda:a|b,6:lambda:a^b}[op]()
def expected(rows,ret):
 v=values.copy()
 for op,a,b,c,d in rows:
  r=calc(op,v[a],v[b]) if op<=6 else z3.If(z3.ULT(v[a],v[b]) if op==7 else v[a]<v[b],v[c],v[d]);v.append(r)
 return v[ret]
def decode(code):
 # Independent only for the two explicit bounded target encodings.
 if code==bytes.fromhex('31c0c3'):return z3.BitVecVal(0,64)
 regs=dict(zip((1,2,8,9),values));i=0;flags=None
 while i<len(code):
  if code[i]==195:assert i==len(code)-1;return regs[0]
  rex=code[i];assert rex&0xf8==0x48 and i+2<len(code) and rex&2==0
  opcode=code[i+1];multi=opcode==15;ext=code[i+2] if multi else 0
  if multi:assert ext in (175,66,76) and i+3<len(code)
  m=code[i+3 if multi else i+2];assert m>>6==3;r=((m>>3)&7)+(8 if rex&4 else 0);s=(m&7)+(8 if rex&1 else 0)
  if multi:
   assert r in (0,1,2,8,9,10,11) and r in regs and s in regs
   if ext==175:regs[r]=regs[r]*regs[s];flags=None
   else:
    assert flags is not None;fa,fb=flags;regs[r]=z3.If(z3.ULT(fa,fb) if ext==66 else fa<fb,regs[s],regs[r])
   i+=4;continue
  if opcode==57:
   assert s in regs and r in regs;flags=(regs[s],regs[r]);i+=3;continue
  assert s in (0,1,2,8,9,10,11) and r in regs
  if opcode==137:regs[s]=regs[r]
  else:assert s in regs;regs[s]=calc({1:1,41:2,33:4,9:5,49:6}[opcode],regs[s],regs[r]);flags=None
  i+=3
 raise AssertionError('RET absent')
old=json.loads((OLD/'actual.json').read_bytes());assert len(old['actual_cases'])==373
out=[];symbols=[];text=bytearray()
for r in old['actual_cases']:
 desc=r['desc'];rep=ask('fold',desc);assert rep<8
 if rep==7:
  n=ask('zero_byte',0);code=bytes(ask('zero_byte',q) for q in range(1,n+1));assert ask('zero_byte',n+1)==0xffffffff;changed=None
 else:
  changed=ask('rewrite_return',desc,rep);assert (changed&~28)==(desc&~28) and (changed>>2)&7==rep
  n=ask('plan_byte',changed,0);assert 1<=n<=34;code=bytes(ask('plan_byte',changed,q) for q in range(1,n+1));assert ask('plan_byte',changed,n+1)==0xffffffff
 actual=decode(code);want=expected(r['ops'],r['result']);s=z3.Solver();s.set(timeout=10000);s.add(actual!=want);result=s.check()
 assert result==z3.unsat,(r['name'],str(result),s.reason_unknown())
 out.append({'name':r['name'],'desc':desc,'original_result':r['result'],'selected_result':rep,'rewritten_desc':changed,'old_code':r['code_hex'],'actual_code':code.hex(),'proof_sha256':sha(s.to_smt2().encode()),'all_input_unsat':True})
 symbols.append({'name':r['name'],'offset':len(text),'size':len(code),'global':True});text+=code
for invalid in (0,3|(7<<2),1|(9<<5),1|(8<<5)|(7<<9),1|(1<<5)|(1<<15),1<<63):assert ask('fold',invalid)==M
# Independent negative control: zeroing any genuine nonconstant output is not universally equal.
mut=[]
for r in old['actual_cases']:
 if len(mut)==12:break
 v=expected(r['ops'],r['result']);s=z3.Solver();s.set(timeout=10000);s.add(v!=0);result=s.check()
 if result==z3.sat:mut.append({'name':r['name'],'witness':[s.model().eval(x,model_completion=True).as_long() for x in values],'proof_sha256':sha(s.to_smt2().encode())})
assert len(mut)==12
obj=write_elf_object(bytes(text),symbols,[]);(D/'simplified.o').write_bytes(obj);subprocess.run(['gcc','-shared','-o',str(D/'alias.so'),str(D/'simplified.o')],check=True)
dll=ctypes.CDLL(str((D/'alias.so').resolve()))
for r in out:
 ptr=ctypes.cast(getattr(dll,r['name']),ctypes.c_void_p).value;assert ctypes.string_at(ptr,len(bytes.fromhex(r['actual_code'])))==bytes.fromhex(r['actual_code'])
report={'schema':'hepta.audit.detached-native-result-simplification.v1','input_actual_sha256':sha((OLD/'actual.json').read_bytes()),'actual_native_simplifier_core':p.sha256,'actual_simplifier_object_sha256':sha((D/'planner.o').read_bytes()),'actual_stock_relay_elf_sha256':sha(obj),'actual_linked_dso_sha256':sha((D/'alias.so').read_bytes()),'actual_native_queries':queries,'actual_direct_unsat':len(out),'actual_malformed_descriptors':6,'actual_sat_zero_mutants_not_executed':mut,'old_text_bytes':sum(len(bytes.fromhex(r['old_code'])) for r in out),'new_text_bytes':len(text),'actual_smaller':sum(len(bytes.fromhex(r['old_code']))>len(bytes.fromhex(r['actual_code'])) for r in out),'actual_larger':sum(len(bytes.fromhex(r['old_code']))<len(bytes.fromhex(r['actual_code'])) for r in out),'actual_selected_zero':sum(r['selected_result']==7 for r in out),'actual_rewritten_result':sum(r['selected_result']!=r['original_result'] for r in out),'cases':out,'scope':'native scalar algebraic result alias selection, actual prior native planner or native zero byte leaf, independent direct proofs; stock nonoverlapping ELF packaging, not ordinary/default/resource change'}
(D/'SIMPLIFY.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print({k:v for k,v in report.items() if k not in ('cases','actual_sat_zero_mutants_not_executed')})
