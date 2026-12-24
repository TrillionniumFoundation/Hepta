"""Closed physical entry-stack reads for three exact pressure fixtures."""
import struct
from fixtures import SIGNATURES
def req(p,m):
 if not p:raise ValueError(m)
def decode(t,k,n,raw):
 req(t in (0,1) and 0<=k<len(SIGNATURES) and n==0,'explicit scope');req(t==0 or len(raw)%4==0,'word extent');w=64 if k==1 else 32;q=list(raw) if t==0 else list(struct.unpack('<'+'I'*(len(raw)//4),raw));p=0;events=[];calls={}
 def take(xs,msg):
  nonlocal p
  req(q[p:p+len(xs)]==xs,msg);p+=len(xs)
 def fm(i,r,b):
  nonlocal p
  if t==0:
   take([102]+([72] if b==64 else [])+[15,126],'exact MOVD/Q');req(p<len(q),'modrm');v=q[p];p+=1;req(v>>6==3 and (v>>3)&7==i and v&7==r,'exact FP-bank field')
  else:
   req(p<len(q),'word');v=q[p];p+=1;req(v&0xfffffc00==(0x1e260000 if b==32 else 0x9e660000) and (v>>5)&31==i and v&31==r,'exact FMOV register width/source')
  events.append(('fp',i,r,b))
 if t==0:
  fm(0,7,32 if k==2 else w);fm(1 if k==2 else 7,6,64 if k==2 else w)
  bits=64 if k==2 else w
  if bits==64:take([72],'stack word width')
  offset=24 if k==2 else 8;take([0x8b,0x54,0x24,offset],'exact incoming stack argument offset');events.append(('entry_stack',offset,2,bits));take([72,131,236,8],'align stack');calls[p+1]='entry0';take([232,0,0,0,0],'exact CALL32');take([72,131,196,8,102]+([72] if w==64 else [])+[15,110,192,195],'restore SP and typed result MOVD/Q RET')
 else:
  fm(0,0,32 if k==2 else w);fm(1 if k==2 else 7,1,64 if k==2 else w)
  bits=64 if k==2 else w;take([0xb94003e2 if bits==32 else 0xf94003e2],'exact entry SP spill slot');events.append(('entry_stack',0,2,bits));take([0xa9bf7bfd,0x910003fd],'aligned saved FP/LR');calls[p*4]='entry0';take([0x94000000],'exact BL');take([0x1e270000 if w==32 else 0x9e670000,0xa8c17bfd,0xd65f03c0],'typed result FMOV, restore FP/LR/SP')
 req(p==len(q),'trailing bytes')
 return {'target':'SysV-x64' if t==0 else 'AAPCS64','profile':SIGNATURES[k][0],'physical_arity':11 if k==2 else 9,'logical_raw_arity':3,'events':events,'calls':calls,'raw_regs':[7,6,2] if t==0 else [0,1,2],'frame':8 if t==0 else 16,'result_width':w,'spill_offset':24 if t==0 and k==2 else 8 if t==0 else 0}
def prove(z,t,k,n,raw):
 d=decode(t,k,n,raw);w=d['result_width'];F=[z.BitVec('fp'+str(i),128) for i in range(8)];S=[z.BitVec('spill'+str(i),64) for i in range(3)];regs={}
 def norm(v,b):
  a=z.Extract(b-1,0,v);return z.ZeroExt(32,a) if b==32 else a
 # Independent ABI: first eight physical FP slots in FP bank, ninth FP spill;
 # first six SysV / eight AAPCS integer slots in GPR, ninth at respective spill.
 exp=[norm(F[0],32 if k==2 else w),norm(F[1 if k==2 else 7],64 if k==2 else w),norm(S[2 if t==0 and k==2 else 0],64 if k==2 else w)]
 for typ,i,r,b in d['events']:
  regs[r]=norm(F[i] if typ=='fp' else S[(i-8)//8 if t==0 else i//8],b)
 actual=[regs[r] for r in d['raw_regs']];V=z.BitVecSort(64);fn=z.Function('exact_raw_fma',V,V,V,V);a=fn(*actual);e=fn(*exp);sp=z.BitVec('sp',64);inside=sp-d['frame'];s=z.Solver();s.add(sp&15==(8 if t==0 else 0),z.Not(z.And(*[x==y for x,y in zip(actual,exp)],z.Extract(w-1,0,a)==z.Extract(w-1,0,e),inside&15==0,inside+d['frame']==sp)));req(s.check()==z.unsat,'conditional exact selected physical spill/stack routing');return {'all_input_conditional_stack_spill_route':'unsat','decoded':d}
