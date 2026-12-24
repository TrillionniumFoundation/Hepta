"""Independent closed finite SIMD FMA lane packing and canonical result decoder."""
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
  for h,n in [('4883ec10','private frame16'),('0fae1c24','save MXCSR'),('c7442404801f0000','private exact RNE masked env'),('0fae542404','select private env'),('66480f6ec7','MOVQ A0,RDI'),('66480f6ed9','MOVQ A1,RCX'),('660f6cc3','PUNPCKLQDQ A=[a0,a1]'),('66480f6ece','MOVQ B0,RSI'),('66490f6ed8','MOVQ B1,R8'),('660f6ccb','PUNPCKLQDQ B=[b0,b1]'),('66480f6ed2','MOVQ C0,RDX'),('66490f6ed9','MOVQ C1,R9'),('660f6cd3','PUNPCKLQDQ C=[c0,c1]'),('c4e2f1a8c2','VFMADD213PD XMM0,XMM1,XMM2 each lane exactly a*b+c'),('66480f7ec0','MOVQ result0 RAX'),('660f73d808','PSRLDQ8 obtain lane1'),('66480f7ec2','MOVQ result1 RDX'),('c5f877','VZEROUPPER'),('0fae1424','restore MXCSR'),('4883c410','restore stack'),('4889c1','lane0 bits'),('48d1e1','shifted magnitude0'),('49b8000000000000e0ff','shifted infinity'),('4c39c1','cmp lane0'),('49b9000000000000f87f','canonical NaN'),('490f47c1','CMOVA lane0'),('4889d1','lane1 bits'),('48d1e1','shifted magnitude1'),('4c39c1','cmp lane1'),('490f47d1','CMOVA lane1'),('c3','ret')]:take(bytes.fromhex(h),n)
 else:
  for w,n in [(0xd53b4409,'save FPCR'),(0xd53b442a,'save FPSR'),(0xd51b441f,'private RNE'),(0xd5033fdf,'ISB'),(0x9e670000,'FMOV A0 X0'),(0x4e181c60,'INS A1 X3'),(0x9e670021,'FMOV B0 X1'),(0x4e181c81,'INS B1 X4'),(0x9e670042,'FMOV C0 X2'),(0x4e181ca2,'INS C1 X5'),(0x4e61cc02,'FMLA V2.2D,V0.2D,V1.2D each lane exactly c+a*b'),(0x9e660040,'FMOV X0 result0'),(0x4e183c41,'UMOV X1 result1'),(0xd51b442a,'restore FPSR'),(0xd51b4409,'restore FPCR'),(0xd5033fdf,'ISB'),(0xd37ff80b,'shifted magnitude0'),(0xd2fffc0c,'shifted infinity'),(0xeb0c017f,'compare0'),(0xd2efff0d,'canonical NaN'),(0x9a8081a0,'CSEL result0 HI'),(0xd37ff82b,'shifted magnitude1'),(0xeb0c017f,'compare1'),(0x9a8181a1,'CSEL result1 HI'),(0xd65f03c0,'ret')]:take(struct.pack('<I',w),n)
 require(i==len(raw),'exact extent');return {'target':t,'instructions':ops,'text':pin(raw),'lanes':[{'inputs':[0,1,2],'result':0},{'inputs':[3,4,5],'result':1}],'single_two_lane_fused_instruction':True}
def controls(raw,t):
 out=[]
 for label,b in [('short',raw[:-1]),('trailing',raw+b'\0')]+[(f'byte_{i}',raw[:i]+bytes([raw[i]^1])+raw[i+1:]) for i in range(len(raw))]:
  try:decode(b,t)
  except ValueError as e:out.append({'case':label,'refusal':str(e),'executed':False})
  else:raise ValueError('mutant admitted '+label)
 return out
