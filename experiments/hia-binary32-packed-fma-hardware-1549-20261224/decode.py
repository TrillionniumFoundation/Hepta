"""Independent closed packed binary32 FMA/canonical-lane decoder."""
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
  for h,n in [('4883ec10','private frame16'),('0fae1c24','save MXCSR'),('c7442404801f0000','private RNE masked'),('0fae542404','select private env'),('66480f6ec7','MOVQ XMM0 packed A, upper64 zero'),('66480f6ece','MOVQ XMM1 packed B, upper64 zero'),('66480f6ed2','MOVQ XMM2 packed C, upper64 zero'),('c4e271a8c2','VFMADD213PS XMM0,XMM1,XMM2 each binary32 fused, upper two zeros ignored'),('66480f7ec0','MOVQ packed result'),('c5f877','VZEROUPPER'),('0fae1424','restore MXCSR'),('4883c410','restore SP'),('4989c0','copy high lane'),('49c1e820','shift high lane'),('89c1','copy low32 lane0'),('d1e1','shifted magnitude0'),('ba000000ff','shifted infinity32'),('39d1','compare lane0'),('b90000c07f','canonical NaN32'),('0f47c1','CMOVA lane0'),('89c0','zero extend low32'),('4589c1','copy lane1'),('41d1e1','shift magnitude1'),('4139d1','compare lane1'),('440f47c1','CMOVA lane1'),('49c1e020','position high32'),('4c09c0','combine packed u64'),('c3','ret')]:take(bytes.fromhex(h),n)
 else:
  for w,n in [(0xd53b4409,'save FPCR'),(0xd53b442a,'save FPSR'),(0xd51b441f,'private RNE'),(0xd5033fdf,'ISB'),(0x9e670000,'FMOV packed A'),(0x9e670021,'FMOV packed B'),(0x9e670042,'FMOV packed C'),(0x0e21cc02,'FMLA V2.2S,V0.2S,V1.2S two binary32 fused'),(0x9e660040,'FMOV packed result'),(0xd51b442a,'restore FPSR'),(0xd51b4409,'restore FPCR'),(0xd5033fdf,'ISB'),(0xd360fc0b,'extract high32'),(0x531f780c,'shifted magnitude0'),(0x52bfe00d,'shifted infinity32'),(0x6b0d019f,'compare lane0'),(0x52aff80e,'canonical NaN32'),(0x1a8081c0,'CSEL lane0 zero-extended'),(0x531f796c,'shifted magnitude1'),(0x6b0d019f,'compare lane1'),(0x1a8b81cb,'CSEL lane1'),(0xaa0b8000,'combine packed u64'),(0xd65f03c0,'ret')]:take(struct.pack('<I',w),n)
 require(i==len(raw),'exact extent');return {'target':t,'instructions':ops,'text':pin(raw),'two_lane_binary32_one_round':True,'x64_unused_upper_lanes_zero':t==0}
def controls(raw,t):
 out=[]
 for label,b in [('short',raw[:-1]),('trailing',raw+b'\0')]+[(f'byte_{i}',raw[:i]+bytes([raw[i]^1])+raw[i+1:]) for i in range(len(raw))]:
  try:decode(b,t)
  except ValueError as e:out.append({'case':label,'refusal':str(e),'executed':False})
  else:raise ValueError('mutant admitted '+label)
 return out
