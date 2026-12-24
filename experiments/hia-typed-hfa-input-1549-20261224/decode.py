"""Closed decoder for actual by-value homogeneous two-field aggregate inputs/results."""
import struct
def require(x,y):
 if not x:raise ValueError(y)
def decode(t,w,n,raw):
 require(t in (0,1) and w in (32,64) and n in (1,2,3),'selected scope');require(t==0 or len(raw)%4==0,'word extent');q=list(raw) if t==0 else list(struct.unpack('<'+'I'*(len(raw)//4),raw));p=0;events=[];calls={};regs=([7,6,2,1,8,9] if t==0 else list(range(6)))[:n if w==32 else 2*n];frame=(8 if w==32 else 56) if t==0 else (16 if w==32 else 80)
 def take(xs,msg):
  nonlocal p
  require(q[p:p+len(xs)]==xs,msg);p+=len(xs)
 def call(name):
  calls[p+1 if t==0 else p*4]=name;take([232,0,0,0,0] if t==0 else [0x94000000],'exact CALL/BL placeholder');events.append(('call',name))
 def xmove(i,r):
  nonlocal p
  require(p+5<=len(q),'truncated MOVQ');a,b,c,d,m=q[p:p+5];require(a==102 and b&0xfe==72 and c==15 and d==126 and m>>6==3 and (m>>3)&7==i and (m&7)|((b&1)<<3)==r,'exact physical SSE classification register→raw');p+=5;events.append(('arg64',i,r))
 def xmem(op,r,off,event):
  nonlocal p
  require(p+5<=len(q),'truncated stack word');a,b,m,s,d=q[p:p+5];require(a&0xfb==72 and b==op and m&0xc7==0x44 and s==0x24 and d==off and ((m>>3)&7)|((a&4)<<1)==r,'exact private stack word');p+=5;events.append((event,r,off))
 def amove(i,r,bits):
  nonlocal p
  require(p<len(q),'truncated FMOV');v=q[p];require(v&0xfffffc00==(0x1e260000 if bits==32 else 0x9e660000) and (v>>5)&31==i and v&31==r,'exact HFA input member register→raw');p+=1;events.append(('arg'+str(bits),i,r))
 def amem(op,r,off,event):
  nonlocal p
  require(p<len(q),'truncated stack');v=q[p];require(v&0xffc003e0==op|0x3e0 and v&31==r and (v>>10)&0xfff==off//8,'exact private aligned stack slot');p+=1;events.append((event,r,off))
 if t==0:
  for i,r in enumerate(regs):xmove(i,r)
  take([72,131,236,frame],'aligned frame')
  if w==64:
   for j,r in enumerate(regs):xmem(137,r,8*j,'save')
  call('entry0')
  if w==64:
   xmem(137,0,48,'save')
   for j,r in enumerate(regs):xmem(139,r,8*j,'reload')
   call('entry1');xmem(139,2,48,'reload');take([102,72,15,110,194,102,72,15,110,200],'separate homogeneous double return XMM0/XMM1');events.append(('two64',2,0))
  else:take([102,72,15,110,192],'homogeneous float packed eightbyte return XMM0');events.append(('packed_return',0))
  take([72,131,196,frame,195],'restore frame RET')
 else:
  if w==32:
   take([0xa9bf7bfd,0x910003fd],'saved FP/LR aligned frame')
   for i,r in enumerate(regs):
    amove(2*i,r,32);amove(2*i+1,9,32)
    take([0xaa098000+(r<<5)+r],'ORR exact second member shifted 32 and low first');events.append(('pack32',r,9))
   call('entry0')
   take([0x1e270000,0xd360fc09,0x1e270121],'HFA separate S0 low32, LSR #32, S1 high32');events.append(('packed_return_separate',0))
   take([0xa8c17bfd,0xd65f03c0],'restore FP/LR RET')
  else:
   take([0xd10143ff,0xa9007bfd,0x910003fd],'80-byte aligned frame and FP/LR')
   for i,r in enumerate(regs):amove(i,r,64);amem(0xf9000000,r,16+8*i,'save')
   call('entry0');amem(0xf9000000,0,64,'save')
   for i,r in enumerate(regs):amem(0xf9400000,r,16+8*i,'reload')
   call('entry1');take([0x9e670001],'HFA D1 second member');events.append(('result1',0));amem(0xf9400000,9,64,'reload');take([0x9e670120],'HFA D0 first member');events.append(('result0',9));take([0xa9407bfd,0x910143ff,0xd65f03c0],'restore FP/LR/SP RET')
 require(p==len(q),'trailing bytes')
 return {'target':'SysV' if t==0 else 'AAPCS64','width':w,'arity':n,'physical_input':'one XMM low64 per float struct' if t==0 and w==32 else 'two consecutive FP registers per struct','physical_result':'one XMM low64 two float members' if t==0 and w==32 else 'two consecutive FP registers','calls':calls,'events':events,'raw_regs':regs,'frame':frame}
def prove(z,t,w,n,raw):
 d=decode(t,w,n,raw);F=[z.BitVec('fp'+str(i),128) for i in range(n if t==0 and w==32 else n*2)];exp=[z.Extract(63,0,a) for a in F] if t==0 or w==64 else [z.Concat(z.Extract(31,0,F[2*i+1]),z.Extract(31,0,F[2*i])) for i in range(n)]
 V=z.BitVecSort(64);fs=[z.Function('raw'+str(i),*([V]*len(exp)+[V])) for i in range(1 if w==32 else 2)];regs={};slots={};out={};checks=[];index=0
 for e in d['events']:
  op=e[0]
  if op in ('arg64','arg32'):
   _,i,r=e;regs[r]=z.Extract(63,0,F[i]) if op=='arg64' else z.ZeroExt(32,z.Extract(31,0,F[i]))
  elif op=='pack32':
   _,r,s=e;regs[r]=regs[r]|(regs[s]<<32)
  elif op=='save':
   _,r,o=e;slots[o]=regs[r]
  elif op=='reload':
   _,r,o=e;regs[r]=slots[o]
  elif op=='call':
   actual=[regs[r] for r in d['raw_regs']];checks += [a==b for a,b in zip(actual,exp)];regs={0:fs[index](*actual)};index+=1
  elif op=='packed_return':out[0]=regs[e[1]]
  elif op=='packed_return_separate':
   v=regs[e[1]];out[0]=z.Concat(z.Extract(63,32,v),z.Extract(31,0,v))
  elif op=='two64':out[0]=regs[e[1]];out[1]=regs[e[2]]
  else:out[int(op[-1])]=regs[e[1]]
 for i in range(len(fs)):checks.append(out[i]==fs[i](*exp))
 sp=z.BitVec('sp',64);inside=sp-d['frame'];s=z.Solver();s.add(sp&15==(8 if t==0 else 0),z.Not(z.And(*checks,inside&15==0,inside+d['frame']==sp)));require(s.check()==z.unsat,'conditional HFA by-value route/stack proof');return {'all_input_conditional_hfa_input_output_and_stack':'unsat','decoded':d}
