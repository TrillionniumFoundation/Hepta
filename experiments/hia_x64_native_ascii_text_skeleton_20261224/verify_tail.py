"""Independent finite exact supplied two-function code, CALL plus tail JMP displacement/stack and Core evaluator.
No encoder/record/plan input, no whole-program executable authority.
"""
from pathlib import Path
import hashlib,json,struct,sys,z3
from hepta.hia_program import verify_program
from bind import bind,sha,req
wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode();REG={0,2,3,6,7};CALLEE=(3,5,12,13,14,15)
def decode(text,spans):
 out={};owner={}
 for name,d in spans.items():
  pc=d['offset'];end=pc+d['size']
  def take(n):
   nonlocal pc
   req(pc+n<=end,'truncated function instruction');v=text[pc:pc+n];pc+=n;return v
  def b():return take(1)[0]
  def modrm():
   m=b();d=(m>>3)&7;s=m&7;req(m>>6==3 and d in REG and s in REG,'closed register-only form');return d,s
  while pc<end:
   at=pc;op=b()
   if op==0x53:r=('push_rbx',)
   elif op==0x5b:r=('pop_rbx',)
   elif op==0xc3:req(pc==end and name=='helper','sole terminal helper RET');r=('ret',)
   elif op in (0xe8,0xe9):
    disp=int.from_bytes(take(4),'little',signed=True);r=('call' if op==0xe8 else 'tail',pc+disp,disp)
    if op==0xe9:req(pc==end and name=='outer','tail JMP must terminate public outer')
   else:
    req(op==0x48,'exact REX.W prefix only');op=b();d,s=modrm()
    if op in (0x89,1):r=('mov' if op==0x89 else 'add',s,d)
    elif op in (0x69,0x6b):
     imm=int.from_bytes(take(4 if op==0x69 else 1),'little',signed=True);req(imm>=0,'bounded nonnegative immediate');r=('imul',d,s,imm)
    else:raise ValueError('unreviewed instruction')
   req(at not in out,'no text overlap');out[at]=(pc,r);owner[at]=name
  req(r==('ret',) if name=='helper' else r[0]=='tail','closed helper terminal RET/public terminal tail transfer')
 req(0<len(out)<=32 and set(owner)==set(out),'bounded exact all instruction inventory')
 for at,(n,r) in out.items():
  if r[0] in ('call','tail'):req(r[1] in out and r[1]==spans['helper']['offset'] and owner[at]=='outer','CALL/JMP exact hidden helper symbol; no recursion/inside instruction')
  if r[0] not in ('ret','tail'):req(n in out and owner[n]==owner[at],'same-function fallthrough')
 return out,owner

def core_result(raw,ctx,initial):
 c=verify_program(raw);req(c.canonical_bytes==raw and c.structured_bytes is None,'exact primitive Core');x=c.as_dict();req(x['schema']=='hepta.hia.program.v8' and len(x['functions'])==2 and c.scalar_entrypoints==frozenset({'outer'}),'two exact functions/one public export');fs={f['name']:f for f in x['functions']};req(set(fs)=={'outer','helper'},'exact typed source call graph');bv=lambda n:z3.BitVecVal(n,64,ctx=ctx);calls=[]
 def eval_fn(name,values,depth):
  req(depth<=1,'bounded acyclic source calls');f=fs[name];req(not f['effects'] and all(p['type']=='u64' for p in f['params']) and len(f['params'])==(3 if name=='outer' else 2) and f['returns']==['u64'] and len(f['blocks'])==1,'exact pure function ABI');b=f['blocks'][0];req(b['params']==f['params'] and b['id']==f['entry'] and b['term']['op']=='ret' and len(b['term']['values'])==1 and len(b['ops'])<=8,'closed source block');env={p['name']:v for p,v in zip(f['params'],values)}
  for o in b['ops']:
   req(len(o['out'])==1 and o['out'][0]['type']=='u64','single u64 result');k=o['op'];vs=[env[z] for z in o['args']]
   if k=='const':v=bv(o['attrs']['value'])
   elif k=='int.add.wrap':v=vs[0]+vs[1]
   elif k=='int.mul.wrap':v=vs[0]*vs[1]
   elif k=='call':req(name=='outer' and o['attrs']=={'function':'helper'} and len(vs)==2,'exact typed source helper call');calls.append(vs);v=eval_fn('helper',vs,depth+1)
   else:raise ValueError('unreviewed Core op')
   env[o['out'][0]['name']]=z3.simplify(v)
  return env[b['term']['values'][0]]
 result=eval_fn('outer',[initial[7],initial[6],initial[2]],0);req(len(calls)==2,'exact two typed source calls');return c,result,calls

def machine(text,spans,ctx,initial):
 code,owners=decode(text,spans);reg=initial.copy();bv=lambda n:z3.BitVecVal(n,64,ctx=ctx);pc=spans['outer']['offset'];rsp=0;mem={0:('return',None)};stack=[];trace=[];writes=[];reads=[];callee_states=[];calls=[];rel=[];tail_snapshot=None;tail_boundary=None
 def write(a,v):
  req(a%8==0 and -16<=a<0 and a>=rsp,'only owned mapped private stack words');mem[a]=v;writes.append(a)
 def read(a):
  req(a in mem and a%8==0 and rsp<=a<=0,'exact initialized private stack read/outer return');reads.append(a);return mem[a]
 while True:
  req(pc in code and len(trace)<64,'bounded total actual machine path');trace.append(pc);n,(k,*args)=code[pc];own=owners[pc]
  if k=='push_rbx':req(own=='outer' and rsp==0 and not stack and not calls,'one explicit public callee-save push');rsp-=8;write(rsp,('value',reg[3]))
  elif k=='pop_rbx':
   req(own=='outer' and rsp==-8 and not stack and len(calls)==1,'balanced public callee-save pop after first helper');tag,v=read(rsp);req(tag=='value','saved RBX value');reg[3]=v;rsp+=8
  elif k=='mov':reg[args[0]]=reg[args[1]]
  elif k=='add':reg[args[0]]=reg[args[0]]+reg[args[1]]
  elif k=='imul':reg[args[0]]=reg[args[1]]*bv(args[2])
  elif k=='call':
   target,disp=args;req(own=='outer' and not stack and not calls and rsp==-8 and (8+rsp)%16==0,'first SysV call stack aligned and RBX saved');req(target==n+disp==spans['helper']['offset'],'exact hidden helper CALL target');rel.append({'kind':'call','pc':pc,'next_pc':n,'signed_disp32':disp,'target':target});calls.append((reg[7],reg[6]));snapshot=[reg[i] for i in CALLEE];rsp-=8;write(rsp,('return',n));stack.append((n,snapshot));n=target
  elif k=='tail':
   target,disp=args;req(own=='outer' and not stack and len(calls)==1 and tail_snapshot is None and rsp==0 and mem[0]==('return',None),'tail transfer must restore original caller stack and return slot before JMP');req(target==n+disp==spans['helper']['offset'],'exact hidden helper tail target');rel.append({'kind':'tail','pc':pc,'next_pc':n,'signed_disp32':disp,'target':target});calls.append((reg[7],reg[6]));tail_snapshot=[reg[i] for i in CALLEE];tail_boundary=[reg[i]!=initial[i] for i in CALLEE];n=target
  elif k=='ret':
   req(own=='helper','only helper RET');tag,t=read(rsp);req(tag=='return','exact return word');rsp+=8
   if stack:
    req(len(stack)==1 and tail_snapshot is None and rsp==-8,'exact first helper return stack');expected,snapshot=stack.pop();req(t==expected,'exact stored first call return');callee_states.append([reg[i]!=x for i,x in zip(CALLEE,snapshot)]);n=expected
   else:
    req(tail_snapshot is not None and t is None and rsp==8,'tail helper returns directly to original caller');callee_states.append([reg[i]!=x for i,x in zip(CALLEE,tail_snapshot)]);break
  else:raise ValueError('unreviewed reachable operation')
  pc=n
 req(set(trace)==set(code) and len(calls)==2 and len(callee_states)==2 and tail_boundary is not None and len([x for x in rel if x['kind']=='call'])==1 and len([x for x in rel if x['kind']=='tail'])==1,'complete model coverage, exactly one real CALL plus tail JMP');return code,reg,calls,callee_states,tail_boundary,{'trace':trace,'rel32':rel,'private_write_offsets':writes,'read_offsets':reads,'final_rsp_offset':rsp,'no_external_call':True,'original_caller_return_untouched':mem[0]==('return',None),'tail_entry_rsp_offset':0,'tail_creates_no_return_slot':True,'terminal_helper_returns_directly_to_original_caller':True}

def proof(core,obj,out,label,mutant=None):
 text,b=bind(obj);ctx=z3.Context();regs=[z3.BitVec('r'+str(i),64,ctx=ctx) for i in range(16)];bv=lambda n:z3.BitVecVal(n,64,ctx=ctx);c,want,source_calls=core_result(core,ctx,regs);code,r,machine_calls,callee,tail_boundary,stack=machine(text,b['spans'],ctx,regs);pre=z3.And((regs[4]&bv(15))==bv(8),z3.UGE(regs[4],bv(16)),z3.ULE(regs[4],bv((1<<64)-9)));checks=[('domain',pre,'sat'),('all_u64_return',z3.And(pre,r[0]!=want),'unsat'),('call0_typed_arguments',z3.And(pre,z3.Or(*(a!=b for a,b in zip(machine_calls[0],source_calls[0])))),'unsat'),('call1_typed_arguments',z3.And(pre,z3.Or(*(a!=b for a,b in zip(machine_calls[1],source_calls[1])))),'unsat'),('helper0_callee',z3.And(pre,z3.Or(*callee[0])),'unsat'),('helper1_callee',z3.And(pre,z3.Or(*callee[1])),'unsat'),('tail_boundary_callee_restored',z3.And(pre,z3.Or(*tail_boundary)),'unsat'),('outer_callee',z3.And(pre,z3.Or(*(r[i]!=regs[i] for i in CALLEE))),'unsat')]
 if mutant is not None:
  a,bb,n=mutant;checks=[('concrete_counterexample',z3.And(pre,regs[7]==bv(a),regs[6]==bv(bb),regs[2]==bv(n),r[0]!=want),'sat')]
 rows=[]
 for n,q,w in checks:
  s=z3.Solver(ctx=ctx);s.set(timeout=5000);s.add(z3.simplify(q));d=s.to_smt2().encode();got=str(s.check());req(got==w,(label,n,got));(out/(label+'-'+n+'.smt2')).write_bytes(d);rows.append({'name':n,'actual':got,'expected':w,'sha256':sha(d)})
 return {'core_sha256':c.sha256,'object_sha256':sha(obj),'binding':b,'decoded':{str(k):v for k,v in code.items()},'queries':rows,'stack_model':stack,'scope':'all arbitrary u64 inputs + arbitrary callee scalar register states; bounded private stack mapping at valid aligned SysV caller entry and return address assumed; exactly one regular internal CALL and one tail JMP for two logical source calls, no external code or arbitrary memory; finite supplied machine semantics only'}

def main():
 out=Path(sys.argv[1]);q=json.loads((out/'generate.json').read_bytes());pos={};neg=[]
 for label,z in q['target_rows'].items():
  c=(out/(label+'.core.json')).read_bytes();o=(out/(label+'.o')).read_bytes();req(sha(c)==z['core_sha256'] and sha(o)==z['object_sha256'],'exact actual core/object');p=proof(c,o,out,label);req(len(p['stack_model']['rel32'])==2,'independent actual relative call inventory');pos[label]=p
 label='factor17-forward';core=(out/(label+'.core.json')).read_bytes();obj=(out/(label+'.o')).read_bytes();text,b=bind(obj);off=b['text_offset']
 for name,at,v,args in [('wrong_factor',text.index(bytes.fromhex('486bc711'))+3,18,(2,3,5)),('wrong_saved_n',text.index(bytes.fromhex('4889d3'))+2,0xfb,(2,3,5)),('wrong_second_argument',text.index(bytes.fromhex('4889de'))+2,0xfe,(2,3,5))]:
  m=bytearray(obj);m[off+at]=v;neg.append({'case':name,'proof':proof(core,bytes(m),out,name,args),'mutant_not_executed':True})
 first=pos[label]['stack_model']['rel32'][0];second=pos[label]['stack_model']['rel32'][1]
 for name,pc,delta in [('call_inside_helper',first['pc'],first['signed_disp32']+1),('call_outer_recursion',first['pc'],b['spans']['outer']['offset']-first['next_pc']),('tail_outside_text',second['pc'],len(text)+1-second['next_pc']),('tail_inside_helper',second['pc'],second['signed_disp32']+1),('tail_outer_recursion',second['pc'],b['spans']['outer']['offset']-second['next_pc'])]:
  m=bytearray(obj);struct.pack_into('<i',m,off+pc+1,delta)
  try:proof(core,bytes(m),out,name)
  except ValueError as e:neg.append({'case':name,'refused':str(e),'mutant_not_executed':True})
  else:raise AssertionError('invalid displacement admitted')
 for name,at,v in [('pop_instead_of_push',0,0x5b),('premature_return',1,0xc3),('unreviewed_modrm',3,0xe3),('tail_as_CALL',second['pc'],0xe8)]:
  m=bytearray(obj);m[off+at]=v
  try:proof(core,bytes(m),out,name)
  except ValueError as e:neg.append({'case':name,'refused':str(e),'mutant_not_executed':True})
  else:raise AssertionError('invalid stack or machine shape admitted')
 # Genuine valid instruction mutant omits POP, preserving the exact hidden helper target and all post-removal instruction boundaries.
 from hepta.hia_machine_elf import write_elf_object
 pop=second['pc']-1;req(text[pop]==0x5b and text[second['pc']]==0xe9,'actual POP followed by tail');wrong=bytearray(text[:pop]+text[pop+1:]);struct.pack_into('<i',wrong,first['pc']+1,first['signed_disp32']-1);syms=[{'name':'outer','offset':0,'size':b['spans']['outer']['size']-1,'global':True},{'name':'helper','offset':b['spans']['helper']['offset']-1,'size':b['spans']['helper']['size'],'global':False}];bad=write_elf_object(bytes(wrong),syms,[],text_alignment=16)
 try:proof(core,bad,out,'tail_without_restore')
 except ValueError as e:req('restore original caller stack' in str(e),'specific tail boundary refusal');neg.append({'case':'tail_without_restore','refused':str(e),'mutant_object_sha256':sha(bad),'mutant_not_executed':True})
 else:raise AssertionError('tail without restored frame admitted')
 (out/'proof.json').write_bytes(wire({'status':'INDEPENDENT_FINITE_NATIVE_HIA_X64_CALL_TAIL_OBJECT_SMT_PASS','objects':pos,'controls':neg,'old_profiles_changed':False,'whole_ISA_proved':False,'execution_authority':False}));print('positive objects',len(pos),'queries',sum(len(v['queries']) for v in pos.values()),'negatives',len(neg),'proof',sha((out/'proof.json').read_bytes()))
if __name__=='__main__':main()
