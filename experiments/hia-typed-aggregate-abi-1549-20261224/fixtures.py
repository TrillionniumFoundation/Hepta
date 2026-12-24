"""Exact existing #1766 semantic fixtures, explicitly selected aggregate ABI."""
# Kind 0 unsigned u64, 1 signed i64, 32 float, 64 double; scalar return fields.
SIGNATURES=[
 ('scalar_status_chain',(0,64),(32,0)),
 ('q32_status_chain',(32,),(64,0)),
 ('f32_u64_roundtrip',(0,),(0,0)),
 ('f64_i64_roundtrip',(1,),(0,1)),
 ('f32_iq32_roundtrip',(1,),(0,1)),
 ('f64_uq32_roundtrip',(0,),(0,0))]
CT={32:'float',64:'double',0:'uint64_t',1:'int64_t'}
def spec(k):
 from semantic import fixtures
 name,args,results=SIGNATURES[k];hits=[s for s in fixtures() if s['label']==name]
 if len(hits)!=1:raise ValueError('exact prior source fixture')
 return hits[0]
def probe_parts(t,k):
 _,kinds,results=SIGNATURES[k];r=results[0];ins=[];fp=gp=0
 if t==0:
  ins.append('mov %rdi,%rax')
  for i,v in enumerate(kinds):
   if v in (32,64):
    ins.append(('movd' if v==32 else 'movq')+f' {8*i}(%rax),%xmm{fp}');fp+=1
   else:
    ins.append(f'mov {8*i}(%rax),%'+['rdi','rsi'][gp]);gp+=1
  if r==32:out='movd %xmm0,%ecx\nmov (%rsp),%rdi\nmov %rcx,16(%rdi)\nmov %rax,24(%rdi)'
  elif r==64:out='movq %xmm0,%rcx\nmov (%rsp),%rdi\nmov %rcx,16(%rdi)\nmov %rax,24(%rdi)'
  else:out='mov (%rsp),%rdi\nmov %rax,16(%rdi)\nmov %rdx,24(%rdi)'
 else:
  ins.append('mov x12,x0')
  for i,v in enumerate(kinds):
   if v in (32,64):
    ins.append(f'ldr {"s" if v==32 else "d"}{fp},[x12,#{8*i}]');fp+=1
   else:
    ins.append(f'ldr x{gp},[x12,#{8*i}]');gp+=1
  out=('mov w9,w0' if r==32 else 'mov x9,x0')+'\nldr x0,[sp,#160]\nstr x9,[x0,#16]\nstr x1,[x0,#24]'
 return '\n'.join(ins)+'\n',out+'\n'
