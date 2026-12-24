"""Closed decoder for single fused raw-u64 triple packet."""
import hashlib,struct
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def require(ok,why):
 if not ok:raise ValueError(why)
def decode(raw,t):
 require(t in (0,1),'bounded target');i=0;ops=[]
 def take(b,n):
  nonlocal i
  require(raw[i:i+len(b)]==b,'instruction '+n);ops.append({'offset':i,'bytes':b.hex(),'meaning':n});i+=len(b)
 if t==0:
  for h,n in [('4883ec10','sub rsp,16'),('0fae1c24','save MXCSR'),('c7442404801f0000','private exact RNE masked env'),('0fae542404','ldmxcsr private'),('66480f6ec7','MOVQ XMM0,RDI'),('66480f6ece','MOVQ XMM1,RSI'),('66480f6ed2','MOVQ XMM2,RDX'),('c4e2f1a9c2','VEX FMA3 VFMADD213SD XMM0,XMM1,XMM2 exact a*b+c one rounding'),('66480f7ec0','MOVQ RAX,XMM0'),('c5f877','VZEROUPPER caller-clobbered YMM upper lanes'),('0fae1424','restore MXCSR'),('4883c410','restore SP'),('4889c2','copy result'),('48d1e2','sign-free doubled magnitude'),('48b9000000000000e0ff','shifted Inf threshold'),('4839ca','compare unsigned'),('48ba000000000000f87f','canonical qNaN'),('480f47c2','CMOVA NaN'),('c3','ret')]:take(bytes.fromhex(h),n)
 else:
  for w,n in [(0xd53b4409,'save FPCR'),(0xd53b442a,'save FPSR'),(0xd51b441f,'private RNE'),(0xd5033fdf,'ISB'),(0x9e670000,'FMOV D0,X0'),(0x9e670021,'FMOV D1,X1'),(0x9e670042,'FMOV D2,X2'),(0x1f410800,'FMADD D0,D0,D1,D2 one rounding'),(0x9e660000,'FMOV X0,D0'),(0xd51b442a,'restore FPSR'),(0xd51b4409,'restore FPCR'),(0xd5033fdf,'ISB'),(0xd37ff80b,'shifted magnitude'),(0xd2fffc0c,'infinity threshold'),(0xeb0c017f,'cmp unsigned'),(0xd2efff0c,'canonical NaN'),(0x9a808180,'CSEL HI'),(0xd65f03c0,'ret')]:take(struct.pack('<I',w),n)
 require(i==len(raw),'exact packet extent');return {'target':t,'instructions':ops,'text':pin(raw),'one_fused_arithmetic_instruction':True,'x64_requires_FMA3_AVX_OSXSAVE_XCR0_XMM_YMM':t==0}
def controls(raw,t):
 out=[]
 for label,b in [('short',raw[:-1]),('trailing',raw+b'\0')]+[(f'byte_{i}',raw[:i]+bytes([raw[i]^1])+raw[i+1:]) for i in range(len(raw))]:
  try:decode(b,t)
  except ValueError as e:out.append({'case':label,'refusal':str(e),'executed':False})
  else:raise ValueError('mutant admitted '+label)
 return out
