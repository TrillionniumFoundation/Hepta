"""Selected scalar ABI signatures and exact #1766 typed source fixtures.
No aggregate return, memory ABI, variadic or ordinary admission."""
import itertools
# Physical argument kinds: 32=float, 64=double, 0=uint64_t, 1=int64_t.
SIGNATURES=[(p,r) for p,r in zip(itertools.permutations((32,64,0)),(32,64,0,32,64,0))]
SIGNATURES += [((0,32,1),32),((64,1,0),64),((1,0,32),0)]
CT={32:'float',64:'double',0:'uint64_t',1:'int64_t'}
CARRIER={32:'bits32',64:'bits64',0:'u64bits',1:'i64bits'}
def spec(k):
 from semantic import make
 kinds,r=SIGNATURES[k];args=list(zip('abc',map(CARRIER.get,kinds)));rows=[];names={}
 w=32 if 64 not in kinds else 64;ft='f'+str(w)
 for a,t in zip('abc',kinds):
  x='x'+a
  if t in (32,64):
   rows.append((x,'f'+str(t),'fp.from_bits',[a]))
   if t!=w:
    y='w'+a;rows.append((y,ft,'fp.widen.exact',[x]));x=y
  else:
   rows += [(x,'u64' if t==0 else 'i64','int.from_bits',[a]),('i'+a,ft,'fp.from_integer.rne',[x])];x='i'+a
  names[t]=x
 # Preserve physical argument order in the arithmetic, including noncommutative addend.
 ordered=[('w'+a if t==32 and w==64 else 'x'+a if t in (32,64) else 'i'+a) for a,t in zip('abc',kinds)]
 rows += [('p',ft,'fp.fma.rne',ordered)]
 if r==0:
  rows += [('s','i64_status','fp.to_integer.rne.status',['p']),('out','status','int.status',['s'])];ret='status'
 else:
  if r!=w:rows += [('n','f32','fp.narrow.rne',['p'])]
  ret=CARRIER[r];rows += [('out',ret,'fp.to_bits',['n' if r!=w else 'p'])]
 return make('mixed_'+str(k),args,rows,['out'],[ret])
def probe_parts(t,k):
 kinds,r=SIGNATURES[k];ins=[];fp=gp=0
 if t==0:
  ins.append('mov %rdi,%rax')
  for i,v in enumerate(kinds):
   if v in (32,64):
    ins.append(('movd' if v==32 else 'movq')+f' {8*i}(%rax),%xmm{fp}');fp+=1
   else:
    ins.append(f'mov {8*i}(%rax),%'+['rdi','rsi','rdx'][gp]);gp+=1
  out='movd %xmm0,%eax' if r==32 else 'movq %xmm0,%rax' if r==64 else ''
 else:
  ins.append('mov x12,x0')
  for i,v in enumerate(kinds):
   if v in (32,64):
    ins.append(f'ldr {"s" if v==32 else "d"}{fp},[x12,#{8*i}]');fp+=1
   else:
    ins.append(f'ldr x{gp},[x12,#{8*i}]');gp+=1
  out='fmov w9,s0' if r==32 else 'fmov x9,d0' if r==64 else 'mov x9,x0'
 return '\n'.join(ins)+'\n',out+'\n'
