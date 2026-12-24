"""Original exact stack/register independent decoder/evaluator helpers from #1712/#1715."""
import z3,struct
REGS=[0,1,2,6,7,8,9,10,11]
ZERO=z3.BitVecVal(0,64)
COMM={z3.Z3_OP_BADD,z3.Z3_OP_BMUL,z3.Z3_OP_BAND,z3.Z3_OP_BOR,z3.Z3_OP_BXOR}
def calc(op,a,b):return {1:lambda:a+b,2:lambda:a-b,3:lambda:a*b,4:lambda:a&b,5:lambda:a|b,6:lambda:a^b}[op]()

def expected(ops,ret,a,b):
 v=[a,b]
 for op,x,y in ops:v.append(calc(op,v[x],v[y]))
 return v[ret]

def decode(code,n,a,b):
 # Whole supplied code decode, no expected op/slot list used to perform decoding.
 # Frame allocation/restoration is exact. Every private stack access width8,
 # aligned and wholly within frame. Initial stores, subsequent SSA writes and
 # defined-before-use memory semantics checked independently.
 frame=((n+3)//2)*16;assert code[:3]==bytes.fromhex('4881ec') and struct.unpack_from('<I',code,3)[0]==frame
 i=7;stack={};regs={7:a,6:b};seen=[];reads=0;writes=0
 while i<len(code):
  if code[i:i+3]==bytes.fromhex('4881c4'):
   assert struct.unpack_from('<I',code,i+3)[0]==frame and code[i+7:]==b'\xc3' and 0 in regs;return regs[0],{'frame':frame,'reads':reads,'writes':writes,'records':seen}
  if code[i:i+2] in (b'\x48\x8b',b'\x48\x89'):
   assert i+8<=len(code) and code[i+3]==0x24;mod=code[i+2];assert mod&0xc7==0x84;reg=(mod>>3)&7;off=struct.unpack_from('<I',code,i+4)[0]
   assert off%8==0 and off+8<=frame and off//8<n+2
   if code[i+1]==0x89:
    assert reg in regs and off not in stack;stack[off]=regs[reg];writes+=1;seen.append(('store',reg,off))
   else:
    assert off in stack and reg in (0,1);regs[reg]=stack[off];reads+=1;seen.append(('load',reg,off))
   i+=8;continue
  if code[i:i+4]==bytes.fromhex('480fafc1'):op=3;step=4
  else:
   assert code[i]==0x48 and code[i+2]==0xc8
   op={1:1,41:2,33:4,9:5,49:6}[code[i+1]];step=3
  assert 0 in regs and 1 in regs;regs[0]=calc(op,regs[0],regs[1]);seen.append(('calc',op));i+=step
 raise AssertionError('missing balanced epilogue')

def fields(m):return [(m>>(6*i))&63 for i in range(9)]

def bits(s):return sum(1<<x for x in s)

def canonical(e):
 assert z3.is_bv(e) and e.size()==64
 if z3.is_const(e):return ('leaf',e.sexpr())
 k=e.decl().kind();assert k in COMM|{z3.Z3_OP_BSUB} and e.num_args()==2
 ch=[canonical(c) for c in e.children()]
 if k in COMM:ch.sort(key=repr)
 if k==z3.Z3_OP_BXOR and ch[0]==ch[1]:return ('leaf',ZERO.sexpr())
 return (k,*ch)

def decode_part(code,regs,allow_ret=False):
 regs=dict(regs);i=0;records=[]
 while i<len(code):
  if code[i]==195:
   assert allow_ret and i==len(code)-1 and 0 in regs;return regs,records,True
  rex=code[i];assert rex&0xf8==0x48 and rex&2==0 and i+2<len(code)
  opcode=code[i+1];mul=opcode==15
  if mul:assert code[i+2]==175 and i+3<len(code)
  m=code[i+3 if mul else i+2];assert m>>6==3
  r=((m>>3)&7)+(8 if rex&4 else 0);v=(m&7)+(8 if rex&1 else 0)
  assert r in REGS and v in REGS
  if mul:assert r in regs and v in regs;regs[r]=regs[r]*regs[v];records.append(('mul',r,v));i+=4;continue
  if opcode==49 and r==v:regs[v]=ZERO;records.append(('xor_zero',v));i+=3;continue
  assert r in regs
  if opcode==137:regs[v]=regs[r]
  else:
   op={1:1,41:2,33:4,9:5,49:6}[opcode];assert v in regs;regs[v]=calc(op,regs[v],regs[r])
  records.append((opcode,v,r));i+=3
 return regs,records,False
