"""Independent closed homogeneous FP aggregate ABI packet decoder and conditional proof."""
import struct
from fixtures import SIGNATURES
def require(x,y):
 if not x:raise ValueError(y)
def decode(t,k,n,raw):
 require(t in (0,1) and 0<=k<len(SIGNATURES) and n==0,'explicit signature');require(t==0 or len(raw)%4==0,'word extent');_,args,_=SIGNATURES[k];w=args[0]
 q=list(raw) if t==0 else list(struct.unpack('<'+'I'*(len(raw)//4),raw));p=0;events=[];calls={};regs=[7,6,2] if t==0 else [0,1,2]
 def take(xs,msg):
  nonlocal p
  require(q[p:p+len(xs)]==xs,msg);p+=len(xs)
 def xmem(op,r,off,bits,event):
  nonlocal p
  if bits==64:take([72],'64-bit stack word REX')
  require(p+4<=len(q),'truncated stack');b,m,s,d=q[p:p+4];require(b==op and m&0xc7==0x44 and s==0x24 and d==off and (m>>3)&7==r,'exact private stack slot');p+=4;events.append((event,r,off,bits))
 def amem(op,r,off,event):
  nonlocal p
  require(p<len(q),'truncated stack word');v=q[p];require(v&0xffc003e0==op|0x3e0 and v&31==r and (v>>10)&0xfff==off//8,'exact private stack slot');p+=1;events.append((event,r,off,64))
 def call(name):
  calls[p+1 if t==0 else p*4]=name;take([232,0,0,0,0] if t==0 else [0x94000000],'exact call placeholder');events.append(('call',name))
 if t==0:
  for i,d in enumerate(regs):
   take([102]+([72] if w==64 else [])+[15,126],'exact MOVD/Q width and opcode');require(p<len(q),'modrm');m=q[p];p+=1;require(m>>6==3 and (m>>3)&7==i and m&7==d,'exact FP-bank source to integer destination');events.append(('arg',i,d,w))
  take([72,131,236,40],'aligned 40-byte frame')
  for i,d in enumerate(regs):xmem(137,d,8*i,64,'save')
  call('entry0');xmem(137,0,24,64,'save')
  for i,d in enumerate(regs):xmem(139,d,8*i,64,'reload')
  call('entry1')
  if w==32:
   xmem(139,2,24,32,'reload')
   take([72,193,224,32,72,9,208,102,72,15,110,192],'SHL upper low32; OR lower; MOVQ packed SSE eightbyte');events.append(('pack32',))
  else:
   xmem(139,2,24,64,'reload');take([102,72,15,110,194,102,72,15,110,200],'MOVQ first XMM0, second XMM1');events.append(('two64',))
  take([72,131,196,40,195],'restore stack and RET')
 else:
  take([0xd100c3ff,0xa9007bfd,0x910003fd],'48-byte frame and FP/LR')
  for i,d in enumerate(regs):
   require(p<len(q),'truncated FMOV');v=q[p];p+=1;require(v&0xfffffc00==(0x1e260000 if w==32 else 0x9e660000) and (v>>5)&31==i and v&31==d,'exact FMOV bank and width');events.append(('arg',i,d,w));amem(0xf9000000,d,16+8*i,'save')
  call('entry0');amem(0xf9000000,0,40,'save')
  for i,d in enumerate(regs):amem(0xf9400000,d,16+8*i,'reload')
  call('entry1');take([(0x1e270000 if w==32 else 0x9e670000)+1],'HFA second S/D1 from W/X0');events.append(('result',1,0,w));amem(0xf9400000,9,40,'reload')
  take([(0x1e270000 if w==32 else 0x9e670000)+(9<<5)],'HFA first S/D0 from W/X9');events.append(('result',0,9,w));take([0xa9407bfd,0x9100c3ff,0xd65f03c0],'restore FP/LR/SP and RET')
 require(p==len(q),'trailing bytes')
 return {'target':'SysV' if t==0 else 'AAPCS64','width':w,'physical_result':'XMM0 packed low64 (two f32 members)' if t==0 and w==32 else 'XMM0,XMM1 low64 members' if t==0 else 'V0,V1 separate S/D HFA members','events':events,'calls':calls,'frame':40 if t==0 else 48,'raw_regs':regs}
def prove(z,t,k,n,raw):
 d=decode(t,k,n,raw);w=d['width'];F=[z.BitVec('fp'+str(j),128) for j in range(3)];exp=[z.ZeroExt(32,z.Extract(31,0,a)) if w==32 else z.Extract(63,0,a) for a in F];regs={};slots={};out={};V=z.BitVecSort(64);fs=[z.Function('raw'+str(i),V,V,V,V) for i in range(2)];checks=[];index=0
 for e in d['events']:
  op=e[0]
  if op=='arg':
   _,i,r,b=e;regs[r]=exp[i]
  elif op=='save':
   _,r,o,b=e;slots[o]=regs[r]
  elif op=='reload':
   _,r,o,b=e;regs[r]=z.ZeroExt(32,z.Extract(31,0,slots[o])) if b==32 else slots[o]
  elif op=='call':
   actual=[regs[i] for i in d['raw_regs']];checks += [a==b for a,b in zip(actual,exp)];regs={0:fs[index](*actual)};index+=1
  elif op=='pack32':
   packed=(regs[0]<<32)|regs[2];out[0]=z.Extract(31,0,packed);out[1]=z.Extract(63,32,packed)
  elif op=='two64':out[0]=regs[2];out[1]=regs[0]
  else:
   _,i,r,b=e;out[i]=z.Extract(w-1,0,regs[r])
 for i in range(2):checks.append(out[i]==z.Extract(w-1,0,fs[i](*exp)))
 sp=z.BitVec('sp',64);inside=sp-d['frame'];s=z.Solver();s.add(sp&15==(8 if t==0 else 0),z.Not(z.And(*checks,inside&15==0,inside+d['frame']==sp)));require(s.check()==z.unsat,'conditional HFA route/stack proof');return {'all_input_conditional_hfa_route_and_stack':'unsat','decoded':d}
