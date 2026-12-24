"""Independent closed decoder and symbolic adapter semantics; no arbitrary machine admission."""
import struct

def require(x,y):
 if not x:raise ValueError(y)
def decode(t,w,n,raw):
 require(t in (0,1) and w in (32,64) and n in (1,2,3),'selected scope');moves=[]
 if t==0:
  p=0;regs=[7,6,2]
  for i in range(n):
   require(raw[p]==0x66,'MOVD/Q prefix');p+=1
   if w==64:require(raw[p]==0x48,'REX.W');p+=1
   require(raw[p:p+2]==b'\x0f\x7e','MOVD/Q to GPR');p+=2;m=raw[p];p+=1;require(m>>6==3 and ((m>>3)&7)==i and (m&7)==regs[i],'exact SysV arg registers');moves.append({'from':i,'to':regs[i],'width':w})
  require(raw[p:p+4]==b'\x48\x83\xec\x08','entry stack realign');p+=4;require(raw[p:p+5]==b'\xe8\0\0\0\0','single CALL32 zero displacement');rel=p+1;p+=5;require(raw[p:p+4]==b'\x48\x83\xc4\x08','restore exact stack');p+=4;require(raw[p]==0x66,'result prefix');p+=1
  if w==64:require(raw[p]==0x48,'result width');p+=1
  require(raw[p:]==b'\x0f\x6e\xc0\xc3','MOVD/Q RAX→XMM0 + RET');return {'target':'SysV-x86-64','arg_moves':moves,'call_offset':rel,'call_encoding':'PLT32','stack_delta_before_call':-8,'typed_result_register':'XMM0','raw_result_register':'RAX','width':w,'arity':n}
 require(len(raw)%4==0,'ARM word extent');v=list(struct.unpack('<'+'I'*(len(raw)//4),raw));require(v[:2]==[0xa9bf7bfd,0x910003fd],'save x29/x30 and aligned frame');p=2;mask=0xfffffc00;expected=0x1e260000 if w==32 else 0x9e660000
 for i in range(n):
  k=v[p];p+=1;require(k&mask==expected and (k&31)==i and ((k>>5)&31)==i,'exact ABI FP reg→GPR');moves.append({'from':i,'to':i,'width':w})
 require(v[p]==0x94000000,'exact BL placeholder');rel=p*4;p+=1;require(v[p:]==[0x1e270000 if w==32 else 0x9e670000,0xa8c17bfd,0xd65f03c0],'FMOV result, restore frame, RET');return {'target':'AAPCS64','arg_moves':moves,'call_offset':rel,'call_encoding':'CALL26','stack_delta_before_call':-16,'typed_result_register':'V0','raw_result_register':'X0','width':w,'arity':n}
def prove(z,t,w,n,raw):
 d=decode(t,w,n,raw);S=z.BitVecSort(w);raw_call=z.Function('raw_kernel',*([z.BitVecSort(64)]*n+[z.BitVecSort(64)]));values=[z.BitVec('arg'+str(i),128) for i in range(n)];expected=[z.ZeroExt(64-w,z.Extract(w-1,0,x)) if w==32 else z.Extract(63,0,x) for x in values];regs={}
 for a in d['arg_moves']:
  v=z.Extract(a['width']-1,0,values[a['from']]);regs[a['to']]=z.ZeroExt(64-a['width'],v) if a['width']<64 else v
 actual=[regs[k] for k in ([7,6,2][:n] if t==0 else list(range(n)))];x=raw_call(*actual);y=raw_call(*expected);sp=z.BitVec('sp',64);stack_before=sp+d['stack_delta_before_call'];dom=sp&15==(8 if t==0 else 0);s=z.Solver();s.add(dom,z.Not(z.And(*[a==b for a,b in zip(actual,expected)],z.Extract(w-1,0,x)==z.Extract(w-1,0,y),stack_before&15==0,stack_before-d['stack_delta_before_call']==sp)));require(s.check()==z.unsat,'conditional ABI route/stack proof');return {'all_input_conditional_ABI_route_and_stack':'unsat','decoded':d}
