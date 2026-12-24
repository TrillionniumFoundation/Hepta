"""Closed decoder of pair lane transfer, stack stores/reloads, and explicit raw calls.
Symbolic route proof is conditional on each raw function respecting its integer ABI."""
import struct
def require(x,y):
 if not x:raise ValueError(y)
def decode(t,w,n,raw):
 require(t in (0,1) and w in (32,64) and n in (1,2,3),'selected scope')
 require(t==0 or len(raw)%4==0,'word extent')
 q=list(raw) if t==0 else list(struct.unpack('<'+'I'*(len(raw)//4),raw));p=0;events=[];calls={};regs=[7,6,2,1,8,9] if t==0 else list(range(6));frame=(8 if w==32 else 56) if t==0 else (16 if w==32 else 80)
 def take(xs,msg):
  nonlocal p
  require(q[p:p+len(xs)]==xs,msg);p+=len(xs)
 def call(name):
  calls[p+1 if t==0 else p*4]=name;take([232,0,0,0,0] if t==0 else [0x94000000],'explicit CALL/BL placeholder');events.append(('call',name))
 def xmove(i,r,l):
  nonlocal p
  require(p+5<=len(q),'truncated MOVQ');a,b,c,d,m=q[p:p+5];require(a==102 and b&0xfe==72 and c==15 and d==126 and m>>6==3 and (m>>3)&7==i and (m&7)|((b&1)<<3)==r,'MOVQ exact vector lane→raw register');p+=5;events.append(('arg',i,l,r))
 def xmem(op,r,off,event):
  nonlocal p
  require(p+5<=len(q),'truncated stack word');a,b,m,s,d=q[p:p+5];require(a&0xfb==72 and b==op and m&0xc7==0x44 and s==0x24 and d==off and ((m>>3)&7)|((a&4)<<1)==r,'exact aligned stack word slot');p+=5;events.append((event,r,off))
 def amove(i,r,l):
  nonlocal p
  require(p<len(q),'truncated lane transfer');v=q[p];require(v&0xfffffc00==(0x9e660000 if l==0 else 0x4e183c00) and v&31==r and (v>>5)&31==i,'FMOV/UMOV exact lane→raw register');p+=1;events.append(('arg',i,l,r))
 def amem(op,r,off,event):
  nonlocal p
  require(p<len(q),'truncated stack word');v=q[p];require(v&0xffc003e0==op|0x3e0 and v&31==r and (v>>10)&0xfff==off//8,'exact stack word slot');p+=1;events.append((event,r,off))
 if t==0:
  for i in range(n):
   xmove(i,regs[i if w==32 else 2*i],0)
   if w==64:
    take([102,15,115,0xd8+i,8],'PSRLDQ exact eight-byte high lane');xmove(i,regs[2*i+1],1)
  take([72,131,236,frame],'stack alloc and align')
  if w==64:
   for j,r in enumerate(regs[:2*n]):xmem(137,r,8*j,'save')
  call('entry0')
  if w==64:
   xmem(137,0,48,'save_result')
   for j,r in enumerate(regs[:2*n]):xmem(139,r,8*j,'reload')
   call('entry1')
   xmem(139,2,48,'reload_result')
   take([102,72,15,110,194,102,72,15,110,200,102,15,108,193],'MOVQ lane0 and lane1 + PUNPCKLQDQ')
  else:take([102,72,15,110,192],'packed result MOVQ')
  take([72,131,196,frame,195],'stack restore and RET')
 else:
  if w==32:
   take([0xa9bf7bfd,0x910003fd],'save frame/LR')
   for i in range(n):amove(i,i,0)
  else:
   take([0xd10143ff,0xa9007bfd,0x910003fd],'80-byte aligned frame, saved FP/LR')
   for i in range(n):amove(i,2*i,0);amove(i,2*i+1,1)
   for j,r in enumerate(regs[:2*n]):amem(0xf9000000,r,16+8*j,'save')
  call('entry0')
  if w==64:
   amem(0xf9000000,0,64,'save_result')
   for j,r in enumerate(regs[:2*n]):amem(0xf9400000,r,16+8*j,'reload')
   call('entry1');amem(0xf9400000,9,64,'reload_result')
   take([0x9e670120,0x4e181c00,0xa9407bfd,0x910143ff,0xd65f03c0],'FMOV lane0, INS lane1, restore FP/LR/SP, RET')
  else:take([0x9e670000,0xa8c17bfd,0xd65f03c0],'packed result FMOV, restore FP/LR, RET')
 require(p==len(q),'trailing packet bytes')
 return {'target':'SysV-x86-64' if t==0 else 'AAPCS64','frame':frame,'calls':calls,'events':events,'width':w,'arity':n,'raw_register_order':regs[:n if w==32 else 2*n],'result_mapping':'packed low64' if w==32 else 'independent lane0/lane1 to low/high64'}
def prove(z,t,w,n,raw):
 d=decode(t,w,n,raw);V=z.BitVecSort(64);regs={};saved={};values=[z.BitVec('arg'+str(i),128) for i in range(n)];exp=[z.Extract(64*l+63,64*l,values[i]) for i in range(n) for l in range(1 if w==32 else 2)];f=[z.Function('raw'+str(i),*([V]*len(exp)+[V])) for i in range(1 if w==32 else 2)];checks=[];results=[];rr=0;result_reg=0
 for e in d['events']:
  if e[0]=='arg':
   _,i,l,r=e;regs[r]=z.Extract(64*l+63,64*l,values[i])
  elif e[0]=='call':
   args=[regs[r] for r in d['raw_register_order']];checks += [a==b for a,b in zip(args,exp)];v=f[rr](*args);results.append(v);rr+=1
   # All caller-saved argument registers may be clobbered by raw call.
   regs={result_reg:v}
  elif e[0] in ('save','save_result'):
   _,r,o=e;saved[o]=regs[r]
  else:
   _,r,o=e;regs[r]=saved[o]
 if w==32:out=regs[0];want=f[0](*exp)
 else:out=z.Concat(regs[0],regs[2 if t==0 else 9]);want=z.Concat(f[1](*exp),f[0](*exp))
 sp=z.BitVec('sp',64);inside=sp-d['frame'];s=z.Solver();s.add(sp&15==(8 if t==0 else 0),z.Not(z.And(*checks,out==want,inside&15==0,inside+d['frame']==sp)));require(s.check()==z.unsat,'conditional exact lane route/stack proof');return {'all_input_conditional_lane_route_and_stack':'unsat','decoded':d}
