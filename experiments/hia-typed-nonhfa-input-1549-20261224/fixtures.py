"""Two exact previous #1766 source fixtures and true by-value non-HFA input shapes."""
SIGNATURES=[('scalar_status_chain',(0,64),(32,0)),('scalar_mixed_width',(32,64),(32,0))]
CT={32:'float',64:'double',0:'uint64_t'}
def spec(k):
 from semantic import fixtures
 name,_,_=SIGNATURES[k];hits=[s for s in fixtures() if s['label']==name]
 if len(hits)!=1:raise ValueError('exact prior source fixture')
 return hits[0]
def probe_parts(t,k):
 if t==0:
  if k==0:ins='movq 8(%rdi),%xmm0\nmov 0(%rdi),%rdi'
  else:ins='mov 0(%rdi),%eax\nmovabs $0xa5a5a5a500000000,%rcx\nor %rcx,%rax\nmovq %rax,%xmm0\nmovq 8(%rdi),%xmm1'
  out='movd %xmm0,%ecx\nmov (%rsp),%rdi\nmov %rcx,16(%rdi)\nmov %rax,24(%rdi)'
 else:
  ins='ldr x1,[x0,#8]\nldr x0,[x0,#0]'
  if k==1:ins+='\nmovk x0,#0xa5a5,lsl #32\nmovk x0,#0xa5a5,lsl #48'
  out='mov w9,w0\nldr x0,[sp,#160]\nstr x9,[x0,#16]\nstr x1,[x0,#24]'
 return ins+'\n',out+'\n'
