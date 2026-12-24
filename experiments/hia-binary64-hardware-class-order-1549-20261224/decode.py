"""Closed decoder for the two finite packet forms. No arbitrary ISA admission."""
import hashlib,struct
NAMES=('classify','partial_order')
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def require(ok,why):
 if not ok:raise ValueError(why)
def decode(raw,t,op):
 require(t in (0,1) and op in (0,1),'explicit packet selector');i=0;rows=[];branches=[]
 def take(b,name):
  nonlocal i
  require(raw[i:i+len(b)]==b,'instruction '+name);rows.append({'offset':i,'bytes':b.hex(),'meaning':name});i+=len(b)
 def x(h,n):take(bytes.fromhex(h),n)
 def a(w,n):take(struct.pack('<I',w),n)
 def j(opcode):
  nonlocal i
  x(opcode,'selected classification condition');require(i+4<=len(raw),'branch extent');branches.append(i+4+struct.unpack_from('<i',raw,i)[0]);rows.append({'offset':i,'bytes':raw[i:i+4].hex(),'meaning':'branch displacement'});i+=4
 def b(cond):
  nonlocal i
  require(i+4<=len(raw),'branch extent');w=struct.unpack_from('<I',raw,i)[0];require(w&0xff00001f==(0x54000000|cond),'branch selected condition');d=(w>>5)&0x7ffff;d=d-(1<<19) if d>>18 else d;branches.append(i+4*d);rows.append({'offset':i,'bytes':raw[i:i+4].hex(),'meaning':'conditional branch'});i+=4
 def eax(v):x('b8'+struct.pack('<I',v).hex(),'return code '+str(v))
 def w0(v):a(0x52800000|(v<<5),'return code '+str(v))
 if t==0 and op==0:
  x('4889fa','copy input');x('480fbaf23f','clear sign');x('31c0','zero result');x('4885d2','zero test');j('0f84');eax(1);x('48b90000000000001000','minimum normal');x('4839ca','unsigned compare');j('0f82');eax(2);x('48b9000000000000f07f','infinity bound');x('4839ca','unsigned compare');j('0f82');eax(3);j('0f84');eax(4);require(all(v==i for v in branches),'branch must target unique ret');x('c3','ret')
 elif t==0:
  for h,n in [('4883ec10','private stack'),('0fae1c24','save MXCSR'),('c7442404801f0000','private mask RNE'),('0fae542404','select private FP'),('66480f6ec7','movq left'),('66480f6ece','movq right'),('660f2ec1','ucomisd (CF ZF PF)'),('0fae1424','restore MXCSR'),('488d642410','LEA restore stack flag preserving')]:x(h,n)
  eax(2);x('b900000000','less');x('0f42c1','CMOVB (CF)');x('b901000000','equal');x('0f44c1','CMOVE (ZF)');x('b903000000','unordered');x('0f4ac1','CMOVP (PF) overrides');x('c3','ret')
 elif op==0:
  a(0xd37ff802,'lsl sign clear');a(0xd341fc42,'lsr abs');w0(0);a(0xf100005f,'cmp zero');b(0);w0(1);a(0xd2e00003|(0x10<<5),'minimum normal');a(0xeb03005f,'cmp unsigned');b(3);w0(2);a(0xd2e00003|(0x7ff0<<5),'infinity');a(0xeb03005f,'cmp unsigned');b(3);w0(3);b(0);w0(4);require(all(v==i for v in branches),'branch must target unique ret');a(0xd65f03c0,'ret')
 else:
  for w,n in [(0xd53b4409,'save FPCR'),(0xd53b442a,'save FPSR'),(0xd51b441f,'private RNE'),(0xd5033fdf,'ISB'),(0x9e670000,'FMOV left'),(0x9e670021,'FMOV right'),(0x1e612000,'FCMP (NZCV)'),(0xd51b442a,'restore FPSR'),(0xd51b4409,'restore FPCR'),(0xd5033fdf,'ISB')]:a(w,n)
  w0(2)
  for val,cond,name in [(0,4,'less MI'),(1,0,'equal EQ'),(3,6,'unordered VS overrides')]:
   a(0x5280000b|(val<<5),'mov w11,'+str(val));a(0x1a800160|(cond<<12),name)
  a(0xd65f03c0,'ret')
 require(i==len(raw),'exact extent');return {'op':NAMES[op],'target':t,'text':pin(raw),'decoded':rows,'classification_branch_targets':branches}
def controls(raw,t,op):
 out=[]
 for label,b in [('short',raw[:-1]),('trailing',raw+b'\0')]+[(f'byte_{i}',raw[:i]+bytes([raw[i]^1])+raw[i+1:]) for i in range(len(raw))]:
  try:decode(b,t,op)
  except ValueError as e:out.append({'case':label,'refusal':str(e),'executed':False})
  else:raise ValueError('mutant admitted '+label)
 return out
