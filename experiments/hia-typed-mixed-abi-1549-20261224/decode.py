"""Independent closed mixed scalar ABI field decoder and symbolic route proof."""
import struct
from fixtures import SIGNATURES
def require(x,y):
 if not x:raise ValueError(y)
def decode(t,k,n,raw):
 require(t in (0,1) and 0<=k<len(SIGNATURES) and n==0,'explicit signature')
 require(t==0 or len(raw)%4==0,'word extent');args,r=SIGNATURES[k];q=list(raw) if t==0 else list(struct.unpack('<'+'I'*(len(raw)//4),raw));p=0;events=[];f=g=0;calls={};regs=[7,6,2] if t==0 else [0,1,2];temps=[10,11,0] if t==0 else [9,10,11]
 def take(xs,msg):
  nonlocal p
  require(q[p:p+len(xs)]==xs,msg);p+=len(xs)
 def xgpr(s,d):
  nonlocal p
  require(p+3<=len(q),'truncated GPR move');rex,op,m=q[p:p+3];require(rex&0xfa==72 and op==137 and m>>6==3 and ((m>>3)&7)|((rex&4)<<1)==s and (m&7)|((rex&1)<<3)==d,'exact MOV GPR register fields');p+=3
 def agpr(s,d):
  nonlocal p
  require(p<len(q),'truncated GPR move');v=q[p];require(v&0xffe0ffe0==0xaa0003e0 and (v>>16)&31==s and v&31==d,'exact ORR/MOV GPR register fields');p+=1
 if t==1:take([0xa9bf7bfd,0x910003fd],'saved frame and LR')
 for i,(v,d) in enumerate(zip(args,temps)):
  if v in (32,64):
   if t==0:
    take([102],'MOVD/Q prefix');rex=0
    if p<len(q) and q[p]&0xf0==0x40:rex=q[p];p+=1
    require(rex in (0,0x41,0x48,0x49) and bool(rex&8)==(v==64),'exact MOVD/Q width');take([15,126],'MOVD/Q opcode')
    require(p<len(q),'truncated modrm');m=q[p];p+=1;require(m>>6==3 and (m>>3)&7==f and (m&7)|((rex&1)<<3)==d,'mixed FP register field')
   else:
    require(p<len(q),'truncated FMOV');ins=q[p];p+=1;require(ins&0xfffffc00==(0x1e260000 if v==32 else 0x9e660000) and (ins>>5)&31==f and ins&31==d,'mixed FMOV width, FP bank and destination')
   events.append(('fp',f,d,v));f+=1
  else:
   s=regs[g];(xgpr if t==0 else agpr)(s,d);events.append(('gpr',s,d,64));g+=1
 for s,d in zip(temps,regs):(xgpr if t==0 else agpr)(s,d);events.append(('move',s,d,64))
 if t==0:take([72,131,236,8],'stack realign')
 calls[p+1 if t==0 else p*4]='entry0';take([232,0,0,0,0] if t==0 else [0x94000000],'exact call placeholder')
 if t==0:
  take([72,131,196,8],'stack restore')
  if r==32:take([102,15,110,192],'MOVD result')
  if r==64:take([102,72,15,110,192],'MOVQ result')
  take([195],'RET')
 else:
  if r==32:take([0x1e270000],'FMOV S0,W0 result')
  if r==64:take([0x9e670000],'FMOV D0,X0 result')
  take([0xa8c17bfd,0xd65f03c0],'restore frame and LR, RET')
 require(p==len(q),'trailing bytes')
 return {'target':'SysV' if t==0 else 'AAPCS64','args':args,'result':r,'events':events,'calls':calls,'frame':8 if t==0 else 16,'raw_regs':regs}
def prove(z,t,k,n,raw):
 d=decode(t,k,n,raw);args,r=SIGNATURES[k];F=[z.BitVec('fp'+str(j),128) for j in range(3)];G={i:z.BitVec('gp'+str(j),64) for j,i in enumerate(d['raw_regs'])};expected=[];f=g=0
 for v in args:
  if v in (32,64):
   a=z.Extract(v-1,0,F[f]);expected.append(z.ZeroExt(32,a) if v==32 else a);f+=1
  else:expected.append(G[d['raw_regs'][g]]);g+=1
 regs=dict(G)
 for op,s,dest,w in d['events']:
  if op=='fp':
   a=z.Extract(w-1,0,F[s]);regs[dest]=z.ZeroExt(32,a) if w==32 else a
  else:regs[dest]=regs[s]
 actual=[regs[i] for i in d['raw_regs']];V=z.BitVecSort(64);fn=z.Function('raw_kernel',V,V,V,V);x=fn(*actual);y=fn(*expected);sp=z.BitVec('sp',64);inside=sp-d['frame'];s=z.Solver();s.add(sp&15==(8 if t==0 else 0),z.Not(z.And(*[a==b for a,b in zip(actual,expected)],z.Extract(31,0,x)==z.Extract(31,0,y) if r==32 else x==y,inside&15==0,inside+d['frame']==sp)));require(s.check()==z.unsat,'conditional route/stack proof');return {'all_input_conditional_bank_route_and_stack':'unsat','decoded':d}
