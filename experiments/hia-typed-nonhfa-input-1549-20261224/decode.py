"""Independent closed non-HFA mixed by-value ABI decoder and conditional proof."""
import struct
from fixtures import SIGNATURES
def require(x,y):
 if not x:raise ValueError(y)
def decode(t,k,n,raw):
 require(t in (0,1) and 0<=k<len(SIGNATURES) and n==0,'explicit signature');require(t==0 or len(raw)%4==0,'word extent');q=list(raw) if t==0 else list(struct.unpack('<'+'I'*(len(raw)//4),raw));p=0;events=[];calls={};regs=[7,6] if t==0 else [0,1]
 def take(xs,msg):
  nonlocal p
  require(q[p:p+len(xs)]==xs,msg);p+=len(xs)
 def xmove(i,r,bits):
  nonlocal p
  take([102]+([72] if bits==64 else [])+[15,126],'exact MOVD/Q width/opcode');require(p<len(q),'modrm');m=q[p];p+=1;require(m>>6==3 and (m>>3)&7==i and m&7==r,'exact SSE member→GPR field');events.append(('fp',i,r,bits))
 def xmem(op,r,off,event):
  nonlocal p
  require(p+5<=len(q),'truncated stack');a,b,m,s,d=q[p:p+5];require(a&0xfb==72 and b==op and m&0xc7==0x44 and s==0x24 and d==off and (m>>3)&7==r,'exact stack word');p+=5;events.append((event,r,off))
 def amem(op,r,off,event):
  nonlocal p
  require(p<len(q),'truncated stack');v=q[p];require(v&0xffc003e0==op|0x3e0 and v&31==r and (v>>10)&0xfff==off//8,'exact stack word');p+=1;events.append((event,r,off))
 def call(name):
  calls[p+1 if t==0 else p*4]=name;take([232,0,0,0,0] if t==0 else [0x94000000],'exact CALL placeholder');events.append(('call',name))
 if t==0:
  if k==0:xmove(0,6,64)
  else:xmove(0,7,32);xmove(1,6,64)
  take([72,131,236,24],'aligned frame')
  for i,r in enumerate(regs):xmem(137,r,8*i,'save')
  call('entry0');xmem(137,0,16,'save')
  for i,r in enumerate(regs):xmem(139,r,8*i,'reload')
  call('entry1');xmem(139,2,16,'reload');take([102,15,110,194],'MOVD first result XMM0, second result RAX');events.append(('result0',2));take([72,131,196,24,195],'restore frame RET')
 else:
  take([0xd100c3ff,0xa9007bfd,0x910003fd],'48-byte frame and FP/LR')
  if k==1:take([0x2a0003e0],'MOV W0,W0 explicitly ignores input padding');events.append(('clear_padding',0))
  for i,r in enumerate(regs):amem(0xf9000000,r,16+8*i,'save')
  call('entry0');amem(0xf9000000,0,32,'save')
  for i,r in enumerate(regs):amem(0xf9400000,r,16+8*i,'reload')
  call('entry1');take([0xaa0003e1],'MOV X1,X0 second result');events.append(('copy_second',0,1));amem(0xf9400000,0,32,'reload');take([0xa9407bfd,0x9100c3ff,0xd65f03c0],'restore FP/LR/SP RET')
 require(p==len(q),'trailing bytes')
 return {'target':'SysV' if t==0 else 'AAPCS64','input_classification':('INTEGER,SSE' if k==0 else 'SSE,SSE') if t==0 else 'non-HFA X0,X1','result_classification':'SSE,INTEGER (XMM0,RAX)' if t==0 else 'non-HFA X0,X1','events':events,'calls':calls,'frame':24 if t==0 else 48,'raw_regs':regs}
def prove(z,t,k,n,raw):
 d=decode(t,k,n,raw);F=[z.BitVec('fp'+str(i),128) for i in range(2)];G={r:z.BitVec('gp'+str(i),64) for i,r in enumerate(d['raw_regs'])};regs=dict(G);slots={};index=0;V=z.BitVecSort(64);fs=[z.Function('raw'+str(i),V,V,V) for i in range(2)];checks=[];first=None
 if t==0:exp=[G[7],z.Extract(63,0,F[0])] if k==0 else [z.ZeroExt(32,z.Extract(31,0,F[0])),z.Extract(63,0,F[1])]
 else:exp=[G[0] if k==0 else z.ZeroExt(32,z.Extract(31,0,G[0])),G[1]]
 for e in d['events']:
  op=e[0]
  if op=='fp':
   _,i,r,b=e;regs[r]=z.Extract(63,0,F[i]) if b==64 else z.ZeroExt(32,z.Extract(31,0,F[i]))
  elif op=='clear_padding':regs[e[1]]=z.ZeroExt(32,z.Extract(31,0,regs[e[1]]))
  elif op=='save':
   _,r,o=e;slots[o]=regs[r]
  elif op=='reload':
   _,r,o=e;regs[r]=slots[o]
  elif op=='call':
   actual=[regs[r] for r in d['raw_regs']];checks += [a==b for a,b in zip(actual,exp)];regs={0:fs[index](*actual)};index+=1
  elif op=='result0':first=regs[e[1]]
  else:regs[e[2]]=regs[e[1]]
 first=first if t==0 else regs[0];second=regs[0 if t==0 else 1]
 sp=z.BitVec('sp',64);inside=sp-d['frame'];s=z.Solver();s.add(sp&15==(8 if t==0 else 0),z.Not(z.And(*checks,z.Extract(31,0,first)==z.Extract(31,0,fs[0](*exp)),second==fs[1](*exp),inside&15==0,inside+d['frame']==sp)));require(s.check()==z.unsat,'conditional non-HFA mixed route/padding/stack proof');return {'all_input_conditional_nonhfa_padding_route_and_stack':'unsat','decoded':d}
