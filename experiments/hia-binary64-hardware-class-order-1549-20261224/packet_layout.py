"""Explicit finite raw-u64 classification and hardware partial-order templates."""
import struct
NAMES=('classify','partial_order')
def x64_plan(op):
 o=[]
 def x(h,n):o.append(('raw',bytes.fromhex(h),n))
 def j(h,n):o.append(('branch',bytes.fromhex(h),n))
 def label(n):o.append(('label',b'',n))
 def eax(v):x('b8'+struct.pack('<I',v).hex(),'mov eax,'+str(v))
 if op==0:
  x('4889fa','mov rdx,rdi');x('480fbaf23f','btr rdx,63 abs bits');x('31c0','xor eax,eax');x('4885d2','test abs');j('0f84','done')
  eax(1);x('48b90000000000001000','movabs rcx,min normal');x('4839ca','cmp rdx,rcx');j('0f82','done')
  eax(2);x('48b9000000000000f07f','movabs rcx,infinity');x('4839ca','cmp rdx,rcx');j('0f82','done')
  eax(3);j('0f84','done');eax(4);label('done');x('c3','ret')
 else:
  x('4883ec10','sub rsp,16');x('0fae1c24','stmxcsr [rsp]');x('c7442404801f0000','private RNE masked exceptions');x('0fae542404','ldmxcsr [rsp+4]')
  x('66480f6ec7','movq xmm0,rdi');x('66480f6ece','movq xmm1,rsi');x('660f2ec1','ucomisd xmm0,xmm1')
  x('0fae1424','restore MXCSR');x('488d642410','lea rsp,[rsp+16] preserve comparison flags')
  eax(2);x('b900000000','mov ecx,0');x('0f42c1','cmovb eax,ecx CF');x('b901000000','mov ecx,1');x('0f44c1','cmove eax,ecx ZF');x('b903000000','mov ecx,3');x('0f4ac1','cmovp eax,ecx PF unordered overrides');x('c3','ret')
 return o
def a64_plan(op):
 o=[]
 def a(w,n):o.append(('raw',w,n))
 def b(c,n):o.append(('branch',c,n))
 def label(n):o.append(('label',0,n))
 def mov(r,v):a(0x52800000|(v<<5)|r,'mov w'+str(r)+','+str(v))
 if op==0:
  a(0xd37ff802,'lsl x2,x0,#1');a(0xd341fc42,'lsr x2,x2,#1 abs');mov(0,0);a(0xf100005f,'cmp x2,#0');b(0,'done')
  mov(0,1);a(0xd2e00203,'movz x3,#0x10,lsl48');a(0xeb03005f,'cmp x2,x3');b(3,'done')
  mov(0,2);a(0xd2effe03,'movz x3,#0x7ff0,lsl48');a(0xeb03005f,'cmp x2,x3');b(3,'done')
  mov(0,3);b(0,'done');mov(0,4);label('done');a(0xd65f03c0,'ret')
 else:
  for w,n in [(0xd53b4409,'MRS X9,FPCR'),(0xd53b442a,'MRS X10,FPSR'),(0xd51b441f,'MSR FPCR,XZR'),(0xd5033fdf,'ISB'),(0x9e670000,'FMOV D0,X0'),(0x9e670021,'FMOV D1,X1'),(0x1e612000,'FCMP D0,D1'),(0xd51b442a,'MSR FPSR,X10'),(0xd51b4409,'MSR FPCR,X9'),(0xd5033fdf,'ISB')]:a(w,n)
  mov(0,2);mov(11,0);a(0x1a804160,'CSEL W0,W11,W0,MI');mov(11,1);a(0x1a800160,'CSEL W0,W11,W0,EQ');mov(11,3);a(0x1a806160,'CSEL W0,W11,W0,VS');a(0xd65f03c0,'RET X30')
 return o
def xbytes(plan):
 offsets={};n=0
 for kind,code,name in plan:
  if kind=='label':offsets[name]=n
  else:n+=len(code)+(4 if kind=='branch' else 0)
 o=bytearray()
 for kind,code,name in plan:
  if kind=='label':continue
  o+=code
  if kind=='branch':o+=struct.pack('<i',offsets[name]-len(o)-4)
 return bytes(o)
def abytes(plan):
 offsets={};n=0
 for kind,code,name in plan:
  if kind=='label':offsets[name]=n
  else:n+=1
 o=[]
 for kind,code,name in plan:
  if kind=='label':continue
  if kind=='branch':code=0x54000000|(((offsets[name]-len(o))&0x7ffff)<<5)|code
  o.append(code)
 return struct.pack('<'+'I'*len(o),*o)
def packets():return [[xbytes(x64_plan(op)) for op in range(2)],[abytes(a64_plan(op)) for op in range(2)]]
