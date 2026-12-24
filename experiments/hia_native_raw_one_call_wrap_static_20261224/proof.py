"""Independent finite static machine decoder + symbolic source/Core call and stack proof."""
from pathlib import Path
import hashlib,json,struct,z3
from hepta.hia_program import verify_program
from bind_static import bind,req,sha
wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode();REG={0,2,3,6,7};CALLEE=(3,5,12,13,14,15);OP={1:'int.add.wrap',2:'int.sub.wrap',3:'int.mul.wrap',4:'bit.and',5:'bit.or',6:'bit.xor'}
def calc(op,a,b):return {1:lambda:a+b,2:lambda:a-b,3:lambda:a*b,4:lambda:a&b,5:lambda:a|b,6:lambda:a^b}[op]()
def core_shape(raw):
 c=verify_program(raw);req(c.canonical_bytes==raw and c.structured_bytes is None,'exact ordinary primitive Core');d=c.as_dict();req(d['schema']=='hepta.hia.program.v8' and d['module']=='wrap_call_once' and d['exports']==['outer'] and len(d['functions'])==2,'exact distinct source profile')
 fs={x['name']:x for x in d['functions']};req(set(fs)=={'helper','outer'},'exact ordinary source names')
 for n,f in fs.items():
  ps=['a','b'] if n=='helper' else ['a','b','n'];req(f['params']==[{'name':v,'type':'u64'} for v in ps] and f['returns']==['u64'] and not f['effects'] and len(f['blocks'])==1 and f['entry']=='entry','exact defined pure input signature')
  b=f['blocks'][0];req(b['id']=='entry' and b['params']==f['params'] and b['term']['op']=='ret','exact one ordinary typed block')
 hb=fs['helper']['blocks'][0];ob=fs['outer']['blocks'][0];req(len(hb['ops'])==1 and len(ob['ops'])==2,'distinct exactly one helper op and one public internal call+post-op')
 x=hb['ops'][0];call,y=ob['ops'];req(x['op'] in OP.values() and x['args']==['a','b'] and not x['attrs'] and x['out']==[{'name':'r','type':'u64'}] and hb['term']['values']==['r'],'exact wrapping helper source')
 req(call['op']=='call' and call['args']==['a','b'] and call['attrs']=={'function':'helper'} and call['out']==[{'name':'first','type':'u64'}],'exact one internal typed source call')
 req(y['op'] in OP.values() and y['args']==['first','n'] and not y['attrs'] and y['out']==[{'name':'result','type':'u64'}] and ob['term']['values']==['result'],'exact post-call wrapping Core')
 h=next(k for k,v in OP.items() if v==x['op']);o=next(k for k,v in OP.items() if v==y['op']);return c,h,o

def decode(text,spans):
 out={};owners={}
 for name,s in spans.items():
  pc=s['offset'];end=pc+s['size'];nret=0
  def take(n):
   nonlocal pc
   req(pc+n<=end,'truncated machine instruction');x=text[pc:pc+n];pc+=n;return x
  while pc<end:
   at=pc;op=take(1)[0]
   if op==83:ins=('push_rbx',)
   elif op==91:ins=('pop_rbx',)
   elif op==195:ins=('ret',);nret+=1;req(pc==end,'one exact terminal RET per function')
   elif op==232:
    disp=int.from_bytes(take(4),'little',signed=True);ins=('call',pc+disp,disp)
   else:
    req(op==72,'closed REX.W low-register form');k=take(1)[0]
    if k==15:
     req(take(1)[0]==175,'closed IMUL r64 r64 form');m=take(1)[0];a=(m>>3)&7;b=m&7;req(m>>6==3 and a in REG and b in REG,'closed arithmetic registers');ins=('arith',3,a,b)
    else:
     m=take(1)[0];a=(m>>3)&7;b=m&7;req(m>>6==3 and a in REG and b in REG,'closed register-only ModRM')
     if k==137:ins=('mov',b,a)
     else:req(k in (1,41,33,9,49),'closed wrapping opcode');ins=('arith',{1:1,41:2,33:4,9:5,49:6}[k],b,a)
   req(at not in out,'nonoverlap exact function machine bytes');out[at]=(pc,ins);owners[at]=name
  req(nret==1,'one exact terminal function RET')
 for at,(pc,ins) in out.items():
  if ins[0]=='call':req(owners[at]=='outer' and ins[1]==spans['helper']['offset'] and owners.get(ins[1])=='helper','exact direct internal call lands at hidden function start')
  if ins[0]!='ret':req(pc in out and owners[at]==owners[pc],'same-function instruction fallthrough')
 req(len(out)<=16,'finite exact machine instruction inventory');return out,owners
def run_static(text,spans,reg):
 code,owners=decode(text,spans);state=reg.copy();pc=spans['outer']['offset'];rsp=0;memory={0:('return',None)};stack=[];trace=[];writes=[];reads=[];calls=[];callee=[];disps=[]
 def wr(a,v):
  req(a in (-8,-16) and a>=rsp,'only mapped private two-word stack writes');memory[a]=v;writes.append(a)
 def rr(a):
  req(a in memory and a in (-16,-8,0) and a>=rsp,'only initialized private/return stack word read');reads.append(a);return memory[a]
 while True:
  req(pc in code and len(trace)<32,'finite reachable closed instruction path');trace.append(pc);nx,ins=code[pc];own=owners[pc];op,*a=ins
  if op=='push_rbx':req(own=='outer' and rsp==0 and not stack,'one explicit callee-save push');rsp-=8;wr(rsp,('value',state[3]))
  elif op=='pop_rbx':
   req(own=='outer' and rsp==-8 and not stack,'balanced public pop');tag,v=rr(rsp);req(tag=='value','exact saved nonvolatile word');state[3]=v;rsp+=8
  elif op=='mov':state[a[0]]=state[a[1]]
  elif op=='arith':op,d,s=a;state[d]=calc(op,state[d],state[s])
  elif op=='call':
   target,disp=a;req(own=='outer' and not stack and rsp==-8 and (8+rsp)%16==0 and target==nx+disp==spans['helper']['offset'],'exact relative target and SysV call-site aligned')
   calls.append([state[7],state[6]]);disps.append({'pc':pc,'next_pc':nx,'target':target,'disp32':disp});saved=[state[i] for i in CALLEE];rsp-=8;wr(rsp,('return',nx));stack.append((nx,saved));nx=target
  elif op=='ret':
   tag,val=rr(rsp);req(tag=='return','exact stored return PC');rsp+=8
   if own=='helper':
    req(len(stack)==1 and rsp==-8,'only balanced internal return');ret,saved=stack.pop();req(val==ret,'exact return to public caller');callee.append([state[j]!=x for j,x in zip(CALLEE,saved)]);nx=ret
   else:
    req(own=='outer' and val is None and not stack and rsp==8,'original caller return and restored RSP');break
  else:raise ValueError('unexpected static instruction')
  pc=nx
 req(len(calls)==len(callee)==1 and set(trace)==set(code) and memory[0]==('return',None),'exact whole source graph, all instructions, original return unchanged')
 return code,state,calls[0],callee[0],{'instruction_trace':trace,'call_displacement':disps[0],'private_writes':writes,'private_reads':reads,'final_rsp_offset':rsp,'original_caller_return_untouched':True,'no_external_calls':True}
def proof(core,obj,out,label,mutant=False):
 c,h,o=core_shape(core);text,b=bind(obj);regs=[z3.BitVec('r'+str(i),64) for i in range(16)];decoded,state,calls,callee,stack=run_static(text,b['spans'],regs)
 expected=calc(o,calc(h,regs[7],regs[6]),regs[2]);B=lambda x:z3.BitVecVal(x,64)
 pre=z3.And(regs[4]&B(15)==B(8),z3.UGE(regs[4],B(16)),z3.ULE(regs[4],B((1<<64)-9)))
 checks=[('domain',pre,'sat'),('return_all_u64',z3.And(pre,state[0]!=expected),'unsat'),('typed_helper_args',z3.And(pre,z3.Or(calls[0]!=regs[7],calls[1]!=regs[6])),'unsat'),('helper_callee',z3.And(pre,z3.Or(*callee)),'unsat'),('public_callee',z3.And(pre,z3.Or(*[state[i]!=regs[i] for i in CALLEE])),'unsat')]
 if mutant:checks=[('concrete_counterexample',z3.And(pre,regs[7]==B(1),regs[6]==B(2),regs[2]==B(3),state[0]!=expected),'sat')]
 q=[]
 for name,expr,want in checks:
  s=z3.Solver();s.set(timeout=5000);s.add(z3.simplify(expr));raw=s.to_smt2().encode();status=str(s.check());req(status==want,('actual static proof',label,name,status));(out/(label+'-'+name+'.smt2')).write_bytes(raw);q.append({'name':name,'result':status,'query_sha256':sha(raw)})
 return {'core_sha256':c.sha256,'object_sha256':sha(obj),'binding':b,'machine_hex':text.hex(),'decoded':{str(k):v for k,v in decoded.items()},'static_stack_model':stack,'queries':q,'scope':'static all arbitrary u64 and callee states; assumed valid caller aligned stack/private two words and original return; no target loader/execution'}
