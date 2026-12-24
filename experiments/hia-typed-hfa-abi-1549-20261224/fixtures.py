"""Exact existing #1766 two-result fused versus explicit separate arithmetic."""
SIGNATURES=[('f32_fma_vs_explicit_separate',(32,32,32),(32,32)),('f64_fma_vs_explicit_separate',(64,64,64),(64,64))]
CT={32:'float',64:'double'}
def spec(k):
 from semantic import fixtures
 name,_,_=SIGNATURES[k];hits=[s for s in fixtures() if s['label']==name]
 if len(hits)!=1:raise ValueError('exact prior source fixture')
 return hits[0]
def probe_parts(t,k):
 _,args,_=SIGNATURES[k];w=args[0];ins=[]
 if t==0:
  for i in range(3):ins.append(('movd' if w==32 else 'movq')+f' {8*i}(%rdi),%xmm{i}')
  out=('movq %xmm0,%rax\nmov %eax,%ecx\nshr $32,%rax' if w==32 else 'movq %xmm0,%rcx\nmovq %xmm1,%rax')+'\nmov (%rsp),%rdi\nmov %rcx,24(%rdi)\nmov %rax,32(%rdi)'
 else:
  for i in range(3):ins.append(f'ldr {"s" if w==32 else "d"}{i},[x0,#{8*i}]')
  out=('fmov w9,s0\nfmov w10,s1' if w==32 else 'fmov x9,d0\nfmov x10,d1')+'\nldr x0,[sp,#160]\nstr x9,[x0,#24]\nstr x10,[x0,#32]'
 return '\n'.join(ins)+'\n',out+'\n'
