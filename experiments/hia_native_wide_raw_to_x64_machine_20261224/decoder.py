"""Exact independent #1705 decoder/evaluator/canonical helpers."""
import z3
def calc(op,a,b):
 return {1:lambda:a+b,2:lambda:a-b,3:lambda:a*b,4:lambda:a&b,5:lambda:a|b,6:lambda:a^b}[op]()
def expected(ops,ret,a,b):
 v=[a,b]
 for op,x,y in ops:v.append(calc(op,v[x],v[y]))
 return v[ret]
# Independent actual machine decode. Only register form 64-bit and ordinary RET.
def decode(code,a,b):
 regs={7:a,6:b};i=0;ops=[]
 while i<len(code):
  if code[i]==195:assert i==len(code)-1;return regs[0],ops
  rex=code[i];assert rex&0xf8==0x48 and i+2<len(code) and rex&2==0
  opcode=code[i+1];mul=opcode==15
  if mul:assert code[i+2]==175 and i+3<len(code)
  m=code[i+3 if mul else i+2];assert m>>6==3
  r=((m>>3)&7)+(8 if rex&4 else 0);s=(m&7)+(8 if rex&1 else 0)
  if mul:assert r in (0,1,2,6,7,8,9,10,11) and r in regs and s in regs;regs[r]=regs[r]*regs[s];ops.append(('imul',r,s));i+=4;continue
  assert s in (0,1,2,6,7,8,9,10,11)
  if opcode==49 and r==s:
   regs[s]=z3.BitVecVal(0,64);ops.append((opcode,s,r));i+=3;continue
  assert r in regs
  if opcode==137:regs[s]=regs[r]
  else:
   op={1:1,41:2,33:4,9:5,49:6}[opcode];assert s in regs;regs[s]=calc(op,regs[s],regs[r])
  ops.append((opcode,s,r));i+=3
 raise AssertionError('missing RET')
COMM={z3.Z3_OP_BADD,z3.Z3_OP_BMUL,z3.Z3_OP_BAND,z3.Z3_OP_BOR,z3.Z3_OP_BXOR}
def canonical(e):
 assert z3.is_bv(e) and e.size()==64
 if z3.is_const(e):return ('leaf',e.sexpr())
 k=e.decl().kind();assert k in COMM|{z3.Z3_OP_BSUB} and e.num_args()==2
 args=[canonical(x) for x in e.children()]
 if k in COMM:args.sort(key=repr)
 if k==z3.Z3_OP_BXOR and args[0]==args[1]:return ('leaf',z3.BitVecVal(0,64).sexpr())
 return (k,*args)
