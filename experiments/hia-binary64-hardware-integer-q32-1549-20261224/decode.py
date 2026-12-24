"""Closed finite template decoder, independent of HIA table generator."""
import hashlib,struct
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def require(ok,why):
 if not ok:raise ValueError(why)
NAMES=('u64','i64','u64_q32','i64_q32')
def decode(raw,target,op):
 require(target in (0,1) and op in range(4),'explicit finite selector');offset=0;rows=[]
 def take(b,name):
  nonlocal offset
  require(raw[offset:offset+len(b)]==b,'unexpected '+name);rows.append({'offset':offset,'bytes':b.hex(),'meaning':name});offset+=len(b)
 def x(h,n):take(bytes.fromhex(h),n)
 def a(w,n):take(struct.pack('<I',w),n)
 if target==0:
  x('48 83 ec 10','sub rsp,16');x('0f ae 1c 24','stmxcsr [rsp]');x('c7 44 24 04 80 1f 00 00','private RNE masked 0x1f80');x('0f ae 54 24 04','ldmxcsr [rsp+4]')
  if op&1:x('f2 48 0f 2a c7','cvtsi2sd xmm0,rdi signed')
  else:
   x('89 f8','mov eax,edi zero extends lower32');x('48 c1 ef 20','shr rdi,32 unsigned');x('f2 48 0f 2a c7','cvtsi2sd xmm0,rdi high32 exact')
   x('48 ba 00 00 00 00 00 00 f0 41','movabs rdx,binary64 2^32');x('66 48 0f 6e ca','movq xmm1,rdx');x('f2 0f 59 c1','mulsd xmm0,xmm1 exact high32 scale');x('f2 48 0f 2a c8','cvtsi2sd xmm1,rax low32 exact');x('f2 0f 58 c1','addsd xmm0,xmm1 single RNE')
  if op&2:x('48 ba 00 00 00 00 00 00 f0 3d','movabs rdx,binary64 2^-32');x('66 48 0f 6e ca','movq xmm1,rdx');x('f2 0f 59 c1','mulsd xmm0,xmm1 exact Q32 scale')
  x('66 48 0f 7e c0','movq rax,xmm0 result');x('0f ae 14 24','ldmxcsr [rsp] restore');x('48 83 c4 10','add rsp,16');x('c3','ret')
 else:
  for w,n in [(0xd53b4409,'MRS X9,FPCR'),(0xd53b442a,'MRS X10,FPSR'),(0xd51b441f,'MSR FPCR,XZR'),(0xd5033fdf,'ISB')]:a(w,n)
  # ISA fixed-point conversion encoding: sf=1, ftype=01 (D),
  # U bit 16, fixed scale 64-fbits=32 in bits15:10, Rn/Rd=0.
  unsigned=not(op&1);word=(0x9e420000|(32<<10) if op&2 else 0x9e620000)|(int(unsigned)<<16)
  a(word,('UCVTF' if unsigned else 'SCVTF')+' D0,X0'+(',#32' if op&2 else ''))
  for w,n in [(0x9e660000,'FMOV X0,D0'),(0xd51b442a,'MSR FPSR,X10'),(0xd51b4409,'MSR FPCR,X9'),(0xd5033fdf,'ISB'),(0xd65f03c0,'RET X30')]:a(w,n)
 require(len(raw)==offset,'trailing or missing instruction')
 return {'target':target,'op':NAMES[op],'text':pin(raw),'ops':rows}
def controls(raw,t,op):
 out=[]
 for label,b in [('truncated',raw[:-1]),('trailing',raw+b'\0')]+[(f'byte_{i}',raw[:i]+bytes([raw[i]^1])+raw[i+1:]) for i in range(len(raw))]:
  try:decode(b,t,op)
  except ValueError as e:out.append({'case':label,'refusal':str(e),'executed':False})
  else:raise ValueError('mutated packet accepted')
 return out
