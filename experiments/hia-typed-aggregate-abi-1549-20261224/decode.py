"""Independent closed mixed aggregate ABI field decoder and conditional bit routing."""
import struct
from fixtures import SIGNATURES
def require(x,y):
 if not x:raise ValueError(y)
def decode(t,k,n,raw):
 require(t in (0,1) and 0<=k<len(SIGNATURES) and n==0,'explicit signature');require(t==0 or len(raw)%4==0,'word extent');_,args,results=SIGNATURES[k];r=results[0]
 q=list(raw) if t==0 else list(struct.unpack('<'+'I'*(len(raw)//4),raw));p=0;events=[];f=g=0;calls={};regs=[7,6][:len(args)] if t==0 else list(range(len(args)));temps=[10,11][:len(args)] if t==0 else list(range(9,9+len(args)))
 def take(xs,msg):
  nonlocal p
  require(q[p:p+len(xs)]==xs,msg);p+=len(xs)
 def xgpr(s,d):
  nonlocal p
  require(p+3<=len(q),'truncated GPR move');rex,op,m=q[p:p+3];require(rex&0xfa==72 and op==137 and m>>6==3 and ((m>>3)&7)|((rex&4)<<1)==s and (m&7)|((rex&1)<<3)==d,'exact MOV GPR register fields');p+=3
 def agpr(s,d):
  nonlocal p
  require(p<len(q),'truncated GPR move');v=q[p];require(v&0xffe0ffe0==0xaa0003e0 and (v>>16)&31==s and v&31==d,'exact ORR/MOV GPR register fields');p+=1
 def xmem(op,r,off,event):
  nonlocal p
  require(p+5<=len(q),'truncated stack word');a,b,m,s,d=q[p:p+5];require(a&0xfb==72 and b==op and m&0xc7==0x44 and s==0x24 and d==off and ((m>>3)&7)|((a&4)<<1)==r,'exact private stack slot');p+=5;events.append((event,r,off))
 def amem(op,r,off,event):
  nonlocal p
  require(p<len(q),'truncated stack word');v=q[p];require(v&0xffc003e0==op|0x3e0 and v&31==r and (v>>10)&0xfff==off//8,'exact private stack slot');p+=1;events.append((event,r,off))
 def call(name):
  calls[p+1 if t==0 else p*4]=name;take([232,0,0,0,0] if t==0 else [0x94000000],'exact call placeholder');events.append(('call',name))
 if t==1:take([0xd100c3ff,0xa9007bfd,0x910003fd],'48-byte frame and saved FP/LR')
 for i,(v,d) in enumerate(zip(args,temps)):
  if v in (32,64):
   if t==0:
    take([102],'MOVD/Q prefix');require(p<len(q),'REX');rex=q[p];p+=1
    require(rex in (0x41,0x49) and bool(rex&8)==(v==64),'exact MOVD/Q width');take([15,126],'MOVD/Q opcode');require(p<len(q),'modrm');m=q[p];p+=1;require(m>>6==3 and (m>>3)&7==f and (m&7)|((rex&1)<<3)==d,'FP source/destination fields')
   else:
    require(p<len(q),'truncated FMOV');ins=q[p];p+=1;require(ins&0xfffffc00==(0x1e260000 if v==32 else 0x9e660000) and (ins>>5)&31==f and ins&31==d,'FMOV width, FP bank and destination')
   events.append(('fp',f,d,v));f+=1
  else:
   s=regs[g];(xgpr if t==0 else agpr)(s,d);events.append(('gpr',s,d,64));g+=1
 if t==0:
  for s,d in zip(temps,regs):xgpr(s,d);events.append(('move',s,d,64))
  take([72,131,236,24],'aligned 24-byte frame')
  for i,d in enumerate(regs):xmem(137,d,8*i,'save')
  call('entry0');xmem(137,0,16,'save')
  for i,d in enumerate(regs):xmem(139,d,8*i,'reload')
  call('entry1')
  if r in (32,64):
   xmem(139,2,16,'reload')
   take([102]+([72] if r==64 else [])+[15,110,194],'SSE first result; INTEGER second result');events.append(('resultfp',2,r))
  else:
   xgpr(0,2);events.append(('move',0,2,64));xmem(139,0,16,'reload')
  take([72,131,196,24,195],'restore stack and RET')
 else:
  for i,(s,d) in enumerate(zip(temps,regs)):agpr(s,d);events.append(('move',s,d,64));amem(0xf9000000,d,16+8*i,'save')
  call('entry0');amem(0xf9000000,0,32,'save')
  for i,d in enumerate(regs):amem(0xf9400000,d,16+8*i,'reload')
  call('entry1');agpr(0,1);events.append(('move',0,1,64));amem(0xf9400000,0,32,'reload')
  take([0xa9407bfd,0x9100c3ff,0xd65f03c0],'restore FP/LR/SP and RET')
 require(p==len(q),'trailing bytes')
 return {'target':'SysV' if t==0 else 'AAPCS64','args':args,'result_fields':results,'physical_result':'XMM0,RAX' if t==0 and r in (32,64) else 'RAX,RDX' if t==0 else 'X0,X1 (non-HFA)','events':events,'calls':calls,'frame':24 if t==0 else 48,'raw_regs':regs}
def prove(z,t,k,n,raw):
 d=decode(t,k,n,raw);_,args,results=SIGNATURES[k];r=results[0];F=[z.BitVec('fp'+str(j),128) for j in range(2)];G={i:z.BitVec('gp'+str(j),64) for j,i in enumerate(d['raw_regs'])};expected=[];f=g=0
 for v in args:
  if v in (32,64):
   a=z.Extract(v-1,0,F[f]);expected.append(z.ZeroExt(32,a) if v==32 else a);f+=1
  else:expected.append(G[d['raw_regs'][g]]);g+=1
 regs=dict(G);slots={};V=z.BitVecSort(64);fs=[z.Function('raw'+str(i),*([V]*len(args)+[V])) for i in range(2)];checks=[];index=0;xmm=None
 for event in d['events']:
  op=event[0]
  if op=='fp':
   _,s,dest,w=event;a=z.Extract(w-1,0,F[s]);regs[dest]=z.ZeroExt(32,a) if w==32 else a
  elif op in ('move','gpr'):
   _,s,dest,w=event;regs[dest]=regs[s]
  elif op=='save':
   _,reg,off=event;slots[off]=regs[reg]
  elif op=='reload':
   _,reg,off=event;regs[reg]=slots[off]
  elif op=='call':
   actual=[regs[i] for i in d['raw_regs']];checks += [a==b for a,b in zip(actual,expected)];regs={0:fs[index](*actual)};index+=1
  else:
   _,reg,w=event;xmm=regs[reg]
 a,b=(xmm,regs[0]) if t==0 and r in (32,64) else (regs[0],regs[2]) if t==0 else (regs[0],regs[1]);a0,b0=fs[0](*expected),fs[1](*expected)
 # Struct float field compares its 32 meaningful bits, not unspecified padding.
 same_a=z.Extract(31,0,a)==z.Extract(31,0,a0) if r==32 else a==a0
 sp=z.BitVec('sp',64);inside=sp-d['frame'];s=z.Solver();s.add(sp&15==(8 if t==0 else 0),z.Not(z.And(*checks,same_a,b==b0,inside&15==0,inside+d['frame']==sp)));require(s.check()==z.unsat,'conditional exact aggregate result route/stack proof');return {'all_input_conditional_aggregate_route_and_stack':'unsat','decoded':d}
