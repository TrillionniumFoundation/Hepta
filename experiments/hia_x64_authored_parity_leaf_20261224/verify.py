"""Independent exact supplied ELF machine semantics. No encoder or plan import.
Only closed scalar arithmetic leaf instructions are decoded. Old checker APIs unchanged.
"""
from pathlib import Path
import hashlib,json,struct,sys,z3
from hepta.hia_program import verify_program
from hepta.hia_x64_scalar_leaf_module_validation import bind_x64_leaf_module_object
sha=lambda b:hashlib.sha256(b).hexdigest()
wire=lambda z:json.dumps(z,sort_keys=True,separators=(',',':')).encode()
REG={0,1,2,6,7};CALLEE=(3,4,5,12,13,14,15)
def req(x,m):
 if not x:raise ValueError(m)
def decode(text):
 req(type(text) is bytes and 0<len(text)<=64,'finite leaf extent');p=0;ops=[]
 def take(n):
  nonlocal p
  req(p+n<=len(text),'truncated instruction');b=text[p:p+n];p+=n;return b
 def byte():return take(1)[0]
 def modrm():
  m=byte();r=(m>>3)&7;s=m&7;req(m>>6==3 and r in REG and s in REG,'closed register form, no memory/stack/callee-save');return r,s
 while p<len(text):
  start=p;first=byte()
  if first==0xc3:req(p==len(text),'sole terminal RET');row=('ret',)
  elif first==0xf6:
   req(byte()==0xc2,'exact TEST DL immediate only');imm=byte();req(imm!=0,'nonzero mask');row=('test_dl',imm)
  else:
   req(first==0x48,'one exact REX.W; no other prefixes');op=byte()
   if op==0x0f:
    sub=byte();req(sub in (0x44,0x45),'closed cmov condition');r,s=modrm();row=('cmove' if sub==0x44 else 'cmovne',r,s)
   elif op in (0x89,0x01):r,s=modrm();row=('mov' if op==0x89 else 'add',s,r)
   elif op in (0x69,0x6b):r,s=modrm();imm=int.from_bytes(take(4 if op==0x69 else 1),'little',signed=True);req(imm>=0,'finite nonnegative immediate');row=('imul',r,s,imm)
   else:raise ValueError('unreviewed machine opcode')
  ops.append((start,p,row));req(len(ops)<=16,'instruction count')
 req(ops[-1][2]==('ret',),'missing terminal return');return ops

def source_result(raw,ctx,init):
 c=verify_program(raw);req(c.canonical_bytes==raw and c.structured_bytes is None,'canonical primitive source');d=c.as_dict();req(d['schema']=='hepta.hia.program.v8' and len(d['functions'])==1 and c.scalar_entrypoints==frozenset({'edge_swap'}),'one exact public v8 scalar')
 f=d['functions'][0];req(f['name']=='edge_swap' and not f['effects'] and [x['type'] for x in f['params']]==['u64']*3 and f['returns']==['u64'] and len(f['blocks'])==1,'three-u64 pure ABI')
 b=f['blocks'][0];req(b['params']==f['params'] and b['id']==f['entry'] and b['term']['op']=='ret' and len(b['term']['values'])==1 and len(b['ops'])<=16,'closed one-block scalar')
 env={p['name']:a for p,a in zip(f['params'],[init[7],init[6],init[2]])};bv=lambda n:z3.BitVecVal(n,64,ctx=ctx);masks=[]
 for o in b['ops']:
  k=o['op'];v=[env[a] for a in o['args']];req(len(o['out'])==1,'single result')
  if k=='const':r=bv(o['attrs']['value'])
  elif k=='bit.and':r=v[0]&v[1];masks.append(r)
  elif k=='compare.ne':r=v[0]!=v[1]
  elif k=='select':r=z3.If(*v)
  elif k=='int.mul.wrap':r=v[0]*v[1]
  elif k=='int.add.wrap':r=v[0]+v[1]
  else:raise ValueError('unsupported Core operation')
  req((o['out'][0]['type']=='bool' and z3.is_bool(r)) or (o['out'][0]['type']=='u64' and z3.is_bv(r)),'exact scalar result type');env[o['out'][0]['name']]=z3.simplify(r)
 req(len(masks)==1,'one masked condition');return c,env[b['term']['values'][0]],masks[0]

def machine(text,ctx,init):
 decoded=decode(text);reg=init.copy();zf=None;bv=lambda n:z3.BitVecVal(n,64,ctx=ctx)
 for _,_,(k,*a) in decoded:
  if k=='test_dl':zf=(z3.Extract(7,0,reg[2])&z3.BitVecVal(a[0],8,ctx=ctx))==z3.BitVecVal(0,8,ctx=ctx)
  elif k=='mov':reg[a[0]]=reg[a[1]]
  elif k in ('cmovne','cmove'):
   req(zf is not None,'conditional before live TEST flags');reg[a[0]]=z3.If(zf if k=='cmove' else z3.Not(zf),reg[a[1]],reg[a[0]])
  elif k=='imul':reg[a[0]]=reg[a[1]]*bv(a[2]);zf=None # IMUL ZF undefined, prohibit later condition unless new TEST
  elif k=='add':reg[a[0]]=reg[a[0]]+reg[a[1]];zf=reg[a[0]]==bv(0)
  elif k=='ret':break
  else:raise ValueError('unreviewed decoded row')
 return decoded,reg

def proof(core,obj,out,label,mutant=False):
 text,binding=bind_x64_leaf_module_object(obj,('edge_swap',));ctx=z3.Context();init=[z3.BitVec('r'+str(i),64,ctx=ctx) for i in range(16)];bv=lambda n:z3.BitVecVal(n,64,ctx=ctx)
 c,want,masked=source_result(core,ctx,init);dec,reg=machine(text,ctx,init);zero=masked==bv(0);nonzero=masked!=bv(0)
 # Abstract valid ABI return-address word and aligned mapped stack. No instruction before RET modifies RSP or reads/writes data memory.
 pre=z3.And((init[4]&bv(15))==bv(8),z3.UGT(init[4],bv(0)),z3.ULE(init[4],bv((1<<64)-9)))
 checks=[('domain',pre,'sat'),('coverage',z3.And(pre,z3.Not(z3.Or(zero,nonzero))),'unsat'),('zero_domain',z3.And(pre,zero),'sat'),('nonzero_domain',z3.And(pre,nonzero),'sat'),('zero_refinement',z3.And(pre,zero,reg[0]!=want),'unsat'),('nonzero_refinement',z3.And(pre,nonzero,reg[0]!=want),'unsat'),('callee_rsp',z3.And(pre,z3.Or(*(reg[i]!=init[i] for i in CALLEE))),'unsat')]
 if mutant:checks=[('counterexample',z3.And(pre,init[7]==bv(1),init[6]==bv(2),init[2]==bv(1),reg[0]!=want),'sat')]
 r=[]
 for n,q,expected in checks:
  s=z3.Solver(ctx=ctx);s.set(timeout=5000);s.add(z3.simplify(q));raw=s.to_smt2().encode();observed=str(s.check());req(observed==expected,(label,n,observed));p=out/(label+'-'+n+'.smt2');p.write_bytes(raw);r.append({'name':n,'actual':observed,'expected':expected,'sha256':sha(raw)})
 return {'core_sha256':c.sha256,'object_sha256':sha(obj),'binding':binding,'decoded':dec,'queries':r,'proof_scope':'all u64 input values and arbitrary untouched scalar regs, aligned mapped ABI return slot; no pre-RET memory/stack writes or external calls; not whole ISA or production authority'}

def main():
 o=Path(sys.argv[1]);q=json.loads((o/'generate.json').read_bytes());proofs={};controls=[]
 for label,r in q['target_rows'].items():
  core=(o/(label+'.core.json')).read_bytes();obj=(o/(label+'.o')).read_bytes();req(sha(core)==r['core_sha256'] and sha(obj)==r['object_sha256'],'exact actual generated artifacts');proofs[label]=proof(core,obj,o,label)
 core=(o/'parity.core.json').read_bytes();obj=(o/'parity.o').read_bytes();text,b=bind_x64_leaf_module_object(obj,('edge_swap',));off=b['text_file_offset']
 # A still-decodable semantic corruption changes factor1000->999. Actual object bytes mutated, never executed.
 for label,pos,value in [('wrong-factor',text.index(bytes.fromhex('e8030000')),0xe7),('wrong-cond',text.index(bytes.fromhex('0f45'))+1,0x44),('wrong-mask',2,2)]:
  m=bytearray(obj);m[off+pos]=value;controls.append({'case':label,'proof':proof(core,bytes(m),o,label,True),'mutant_not_executed':True})
 for label,pos,value in [('malformed-prefix',0,0x66),('callee-save-modrm',5,0xfb),('nonterminal-ret',3,0xc3)]:
  m=bytearray(obj);m[off+pos]=value
  try:proof(core,bytes(m),o,label)
  except ValueError as e:controls.append({'case':label,'refused':str(e),'mutant_not_executed':True})
  else:raise AssertionError('malformed text admitted')
 (o/'proof.json').write_bytes(wire({'status':'INDEPENDENT_FINITE_HIA_AUTHORED_SCALAR_OBJECT_SMT_PASS','objects':proofs,'controls':controls,'old_profile_changed':False,'existing_independent_object_binder':True,'new_finite_semantic_decoder':True,'native_execution_authorized':False,'whole_ISA_proved':False}))
 print(json.dumps({'objects':len(proofs),'queries':sum(len(v['queries']) for v in proofs.values()),'controls':len(controls),'proof_sha256':sha((o/'proof.json').read_bytes())}))
if __name__=='__main__':main()
