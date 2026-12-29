"""Independent finite supplied-object mixed-width machine decoder and all-bit refinement.
Uses existing unchanged ELF binder; never consumes native packet/plan/encoder.
"""
import hashlib,json,sys,z3
from pathlib import Path
from hepta.hia_program import verify_program
from hepta.hia_x64_scalar_leaf_module_validation import bind_x64_leaf_module_object
sha=lambda b:hashlib.sha256(b).hexdigest();wire=lambda v:json.dumps(v,sort_keys=True,separators=(',',':')).encode();REG={0,1,2,6,7};CALLEE=(3,4,5,12,13,14,15)
def need(x,m):
 if not x:raise ValueError(m)
def decode(raw):
 need(type(raw) is bytes and 0<len(raw)<=64,'bounded exact machine leaf');p=0;ops=[]
 def take(n):
  nonlocal p
  need(p+n<=len(raw),'truncated instruction');v=raw[p:p+n];p+=n;return v
 def b():return take(1)[0]
 def modrm():
  m=b();r=(m>>3)&7;s=m&7;need(m>>6==3 and r in REG and s in REG,'register-only local caller set');return r,s
 while p<len(raw):
  st=p;op=b();prefix=None
  if op in (0x40,0x48):prefix=op;op=b()
  if op==0xc3:need(prefix is None and p==len(raw),'sole terminal RET');row=('ret',)
  elif op==0x0f:
   sub=b();d,s=modrm()
   if sub==0xb6:need(prefix==(0x40 if s in (6,7) else None),'exact low byte register REX or no REX');row=('movzx8_32',d,s)
   elif sub in (0x42,0x43):need(prefix is None,'32-bit CMOV only');row=('cmovb32' if sub==0x42 else 'cmovae32',d,s)
   else:raise ValueError('unreviewed extended opcode')
  elif op in (0x89,0x01,0x39):
   r,s=modrm();need(prefix is None or (prefix==0x48 and op==0x01),'only 64-bit ADD or approved no-prefix 32-bit operations');row=({0x89:'mov32',0x01:'add64' if prefix else 'add32',0x39:'cmp32'}[op],s,r)
  else:raise ValueError('unreviewed opcode')
  ops.append((st,p,row));need(len(ops)<=16,'instruction budget')
 need(ops[-1][2]==('ret',),'explicit terminal RET');return ops

def evaluate_core(raw,ctx,regs):
 c=verify_program(raw);need(c.canonical_bytes==raw and c.structured_bytes is None,'canonical primitive Core');d=c.as_dict();need(d['schema']=='hepta.hia.program.v8' and len(d['functions'])==1 and c.scalar_entrypoints==frozenset({'mixed'}),'closed single pure export');f=d['functions'][0];need([x['type'] for x in f['params']]==['u8','u32','u64'] and f['returns']==['u64'] and not f['effects'] and len(f['blocks'])==1,'exact mixed ABI')
 b=f['blocks'][0];need(b['params']==f['params'] and b['id']==f['entry'] and b['term']['op']=='ret' and len(b['term']['values'])==1 and len(b['ops'])<=16,'one block/return')
 widths={'u8':8,'u32':32,'u64':64};env={p['name']:z3.Extract(widths[p['type']]-1,0,v) for p,v in zip(f['params'],(regs[7],regs[6],regs[2]))};condition=None
 for o in b['ops']:
  k=o['op'];a=[env[x] for x in o['args']];need(len(o['out'])==1,'one output');typ=o['out'][0]['type'];w=widths.get(typ)
  if k=='int.cast':need(o['attrs']=={'mode':'wrap'} and w is not None,'wrap cast only');v=z3.ZeroExt(w-a[0].size(),a[0]) if w>=a[0].size() else z3.Extract(w-1,0,a[0])
  elif k=='int.add.wrap':need(a[0].size()==a[1].size()==w,'exact arithmetic width');v=a[0]+a[1]
  elif k in ('compare.lt','compare.ge'):need(a[0].size()==a[1].size() and condition is None,'one unsigned comparison');condition=z3.ULT(*a) if k=='compare.lt' else z3.UGE(*a);v=condition
  elif k=='select':v=z3.If(*a)
  else:raise ValueError('unsupported Core op')
  need((typ=='bool' and z3.is_bool(v)) or (w is not None and z3.is_bv(v) and v.size()==w),'exact source value type');env[o['out'][0]['name']]=z3.simplify(v)
 need(condition is not None,'explicit condition domain');return c,env[b['term']['values'][0]],condition

def machine(raw,ctx,initial):
 rows=decode(raw);v=initial.copy();cf=None
 low=lambda x:z3.Extract(31,0,x);widen=lambda x:z3.ZeroExt(64-x.size(),x)
 for _,_,(k,*a) in rows:
  if k=='movzx8_32':v[a[0]]=widen(z3.Extract(7,0,v[a[1]]))
  elif k=='mov32':v[a[0]]=widen(low(v[a[1]]))
  elif k=='add32':
   x,y=low(v[a[0]]),low(v[a[1]]);result=x+y;cf=z3.ULT(result,x);v[a[0]]=widen(result)
  elif k=='cmp32':cf=z3.ULT(low(v[a[0]]),low(v[a[1]]))
  elif k in ('cmovb32','cmovae32'):
   need(cf is not None,'conditional move before defined CF');v[a[0]]=widen(z3.If(cf if k=='cmovb32' else z3.Not(cf),low(v[a[1]]),low(v[a[0]])))
  elif k=='add64':x,y=v[a[0]],v[a[1]];result=x+y;cf=z3.ULT(result,x);v[a[0]]=result
  elif k=='ret':break
  else:raise ValueError('unsupported decoded op')
 return rows,v

def prove(core,obj,out,label,mutant=None):
 raw,binding=bind_x64_leaf_module_object(obj,('mixed',));ctx=z3.Context();initial=[z3.BitVec('r'+str(i),64,ctx=ctx) for i in range(16)];bv=lambda n:z3.BitVecVal(n,64,ctx=ctx);c,expected,cond=evaluate_core(core,ctx,initial);d,r=machine(raw,ctx,initial)
 pre=z3.And((initial[4]&bv(15))==bv(8),z3.UGT(initial[4],bv(0)),z3.ULE(initial[4],bv((1<<64)-9)))
 checks=[('domain',pre,'sat'),('domain_true',z3.And(pre,cond),'sat'),('domain_false',z3.And(pre,z3.Not(cond)),'sat'),('exhaustive',z3.And(pre,z3.Not(z3.Or(cond,z3.Not(cond)))),'unsat'),('true_full_rax',z3.And(pre,cond,r[0]!=expected),'unsat'),('false_full_rax',z3.And(pre,z3.Not(cond),r[0]!=expected),'unsat'),('callee_rsp',z3.And(pre,z3.Or(*(r[i]!=initial[i] for i in CALLEE))),'unsat')]
 if mutant:
  x,y,z=mutant;checks=[('concrete_counterexample',z3.And(pre,initial[7]==bv(x),initial[6]==bv(y),initial[2]==bv(z),r[0]!=expected),'sat')]
 results=[]
 for n,q,exp in checks:
  s=z3.Solver(ctx=ctx);s.set(timeout=5000);s.add(z3.simplify(q));data=s.to_smt2().encode();actual=str(s.check());need(actual==exp,(label,n,actual));(out/(label+'-'+n+'.smt2')).write_bytes(data);results.append({'name':n,'expected':exp,'actual':actual,'sha256':sha(data)})
 return {'core_sha256':c.sha256,'object_sha256':sha(obj),'machine':d,'binding':binding,'queries':results,'scope':'all arbitrary 64-bit raw argument regs including undefined upper ABI bits; source u8/u32 truncation; no memory/stack/callee modifications before RET, valid caller return slot assumed; finite supplied object only'}
def main():
 out=Path(sys.argv[1]);q=json.loads((out/'generate.json').read_bytes());positive={};negative=[]
 for label,z in q['target_rows'].items():
  core=(out/(label+'.core.json')).read_bytes();obj=(out/(label+'.o')).read_bytes();need(sha(core)==z['core_sha256'] and sha(obj)==z['object_sha256'],'exact actual native output');positive[label]=prove(core,obj,out,label)
 core=(out/'lt.core.json').read_bytes();obj=(out/'lt.o').read_bytes();text,b=bind_x64_leaf_module_object(obj,('mixed',));off=b['text_file_offset']
 # Valid decoded machine semantics mutations. Do not execute.
 for label,pos,byte,example in [('wrong_condition',text.index(bytes.fromhex('0f42'))+1,0x43,(1,2,0)),('wrong_compare_order',text.index(bytes.fromhex('39f0'))+1,0xc6,(1,2,0)),('wrong_add_operand',text.index(bytes.fromhex('4801d0'))+2,0xc8,(1,2,1<<40))]:
  m=bytearray(obj);m[off+pos]=byte;negative.append({'case':label,'result':prove(core,bytes(m),out,label,example),'mutant_not_executed':True})
 # Repackage a true width-change control: same instruction sequence, 32-bit ADD instead of REX.W ADD.
 from hepta.hia_machine_elf import write_elf_object
 wrong=text.replace(bytes.fromhex('4801d0'),bytes.fromhex('01d0'));need(len(wrong)==len(text)-1,'one actual width-change instruction');bad=write_elf_object(wrong,[{'name':'mixed','offset':0,'size':len(wrong),'global':True}],[],text_alignment=16);negative.append({'case':'wrong_add_width','result':prove(core,bad,out,'wrong_add_width',(1,2,1<<40)),'mutant_not_executed':True})
 # The original invalid low-byte REX refuses.
 for label,pos,byte in [('wrong_movzx_prefix',0,0x48),('callee_modrm',3,0xfb),('premature_return',4,0xc3)]:
  m=bytearray(obj);m[off+pos]=byte
  try:prove(core,bytes(m),out,label)
  except ValueError as e:negative.append({'case':label,'refused':str(e),'mutant_not_executed':True})
  else:raise AssertionError('unexpected malformed byte admission')
 (out/'proof.json').write_bytes(wire({'status':'FINITE_MIXED_WIDTH_NATIVE_HIA_SUPPLIED_OBJECT_PROOF','objects':positive,'controls':negative,'old_profiles_changed':False,'whole_ISA_proved':False,'execution_authority':False}));print('positive',len(positive),'queries',sum(len(x['queries']) for x in positive.values()),'negative',len(negative),'sha',sha((out/'proof.json').read_bytes()))
if __name__=='__main__':main()
