"""Independent outer call/register/stack decoder for exact closed finite batch."""
import struct
from compose import NAMES,pin,require
def decode(raw,t,bodies):
 require(t in (0,1),'bounded target');i=0;calls=[];rows=[]
 def take(b,n):
  nonlocal i
  require(raw[i:i+len(b)]==b,'outer '+n);rows.append({'offset':i,'bytes':b.hex(),'meaning':n});i+=len(b)
 def x(h,n):take(bytes.fromhex(h),n)
 def a(w,n):take(struct.pack('<I',w),n)
 def call(name):
  nonlocal i
  if t==0:
   x('e8','CALL '+name);require(i+4<=len(raw),'CALL extent');d=struct.unpack_from('<i',raw,i)[0];calls.append((i+4+d,name));i+=4
  else:
   require(i+4<=len(raw),'BL extent');w=struct.unpack_from('<I',raw,i)[0];require(w>>26==37,'BL opcode');d=w&0x3ffffff;d=d-(1<<26) if d>>25 else d;calls.append((i+4*d,name));i+=4
 def move(reg,off,load):
  if t==0:
   modrm={'rax':0x44,'rcx':0x4c,'rdx':0x54,'rsi':0x74,'rdi':0x7c}[reg]
   x(bytes([0x48,0x8b if load else 0x89,modrm,0x24,off]).hex(),('load' if load else 'store')+' '+reg+' '+'private frame '+str(off))
  else:
   require(off%8==0 and off<=104,'frame extent');a((0xf94003e0 if load else 0xf90003e0)|((off//8)<<10)|reg,('load' if load else 'store')+' x'+str(reg)+' at '+str(off))
 if t==0:
  for h,n in [('4883ec68','private frame104 aligned call'),('0fae1c24','save MXCSR'),('c7442404801f0000','exact private RNE mask flags'),('0fae542404','select private FP')]:x(h,n)
  for reg,off in [('rdi',8),('rsi',16),('rdx',24),('rcx',32)]:move(reg,off,False)
  arg='rdi';second='rsi';result='rax'
 else:
  a(0xd101c3ff,'private frame112 aligned');move(30,96,False)
  for reg,off in enumerate((8,16,24,32)):move(reg,off,False)
  a(0xd53b4409,'save FPCR X9');move(9,0,False);a(0xd53b442a,'save FPSR X10');move(10,104,False);a(0xd51b441f,'private FPCR zero');a(0xd5033fdf,'ISB')
  arg=0;second=1;result=0
 for name,inp,dst,shift,other in [('fu',8,40,None,None),('fiq',16,48,None,None),('rus',24,72,None,None),('ruv',24,56,None,None),('riss',32,72,2,None),('risv',32,64,None,None),('class',24,72,4,None),('order',24,72,7,32)]:
  move(arg,inp,True)
  if other is not None:move(second,other,True)
  call(name)
  if shift is None:move(result,dst,False)
  elif t==0:x(bytes((0xc1,0xe0,shift)).hex(),'lossless code shift');x('4809442448','OR private packed codes')
  else:a(0xd3400000|((64-shift)<<16)|((63-shift)<<10),'lossless code shift');move(11,72,True);a(0xaa00016b,'OR packed codes');move(11,72,False)
 if t==0:
  x('0fae1424','restore exact original MXCSR')
  for reg,off in [('rax',40),('rdx',48),('rcx',56)]:move(reg,off,True)
  x('4c8b442440','return r8 bits');x('4c8b4c2448','return r9 codes');x('4883c468','restore exact private frame');x('c3','return')
 else:
  move(9,0,True);move(10,104,True);a(0xd51b442a,'restore FPSR');a(0xd51b4409,'restore FPCR');a(0xd5033fdf,'ISB')
  for reg,off in enumerate((40,48,56,64,72)):move(reg,off,True)
  move(30,96,True);a(0x9101c3ff,'restore frame');a(0xd65f03c0,'return')
 outer=i;offsets={}
 for n in NAMES:offsets[n]=i;take(bodies[n],'exact prior scope-elided body '+n)
 require(i==len(raw),'no unadmitted tail');require(len(calls)==8 and all(offsets[n]==a for a,n in calls),'all local call targets exact')
 return {'target':t,'outer_extent':outer,'body_offsets':offsets,'calls':calls,'outer_instruction_records':rows[:len(rows)-8],'body_pins':{k:pin(v) for k,v in bodies.items()},'packet':pin(raw)}
def controls(raw,t,bodies):
 out=[]
 for label,b in [('short',raw[:-1]),('trailing',raw+b'\0')]+[(f'byte_{i}',raw[:i]+bytes([raw[i]^1])+raw[i+1:]) for i in range(len(raw))]:
  try:decode(b,t,bodies)
  except ValueError as e:out.append({'case':label,'refusal':str(e),'executed':False})
  else:raise ValueError('mutant admitted '+label)
 return out
