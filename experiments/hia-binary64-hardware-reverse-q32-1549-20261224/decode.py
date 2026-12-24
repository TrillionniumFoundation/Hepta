"""Closed reverse conversion decoder; independent of HIA table and branch assembler."""
import hashlib,struct
NAMES=('u64_status','u64_value','u64_q32_status','u64_q32_value','i64_q32_status','i64_q32_value')
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def require(ok,why):
 if not ok:raise ValueError(why)
def decode(raw,target,op):
 require(target in (0,1) and 0<=op<6,'bounded selector');q=op>=2;signed=op>=4;value=bool(op&1)
 positive=(0x41e0 if signed else 0x41f0 if q else 0x43f0)<<48
 negative=(0x41e0 if signed else 0x3de0 if q else 0x3fe0)<<48
 off=0;rows=[];labels={};branches=[]
 def take(b,name):
  nonlocal off
  require(raw[off:off+len(b)]==b,'instruction '+name);rows.append({'offset':off,'bytes':b.hex(),'meaning':name});off+=len(b)
 def x(h,n):take(bytes.fromhex(h),n)
 def a(w,n):take(struct.pack('<I',w),n)
 def label(n):labels[n]=off
 def j(opcode,name):
  nonlocal off
  x(opcode,'branch opcode '+name);require(off+4<=len(raw),'branch extent');d=struct.unpack_from('<i',raw,off)[0];branches.append((off+4+d,name));rows.append({'offset':off,'bytes':raw[off:off+4].hex(),'meaning':'signed displacement to '+name});off+=4
 def b(cond,name):
  nonlocal off
  require(off+4<=len(raw),'branch extent');w=struct.unpack_from('<I',raw,off)[0]
  if cond is None:require(w>>26==5,'unconditional branch opcode');d=w&0x3ffffff;bits=26
  else:require(w&0xff00001f==0x54000000|cond,'conditional branch opcode/condition');d=(w>>5)&0x7ffff;bits=19
  if d>>(bits-1):d-=1<<bits
  branches.append((off+d*4,name));rows.append({'offset':off,'bytes':raw[off:off+4].hex(),'meaning':'branch to '+name});off+=4
 def movx(r,imm,n):x(('48b9' if r=='rcx' else '48ba')+struct.pack('<Q',imm).hex(),n)
 def mova(r,imm,n):require(imm&((1<<48)-1)==0,'constant shape');a(0xd2e00000|((imm>>48)<<5)|r,n)
 def ret(v):
  if target==0:x('b8'+struct.pack('<I',v).hex()+'c3','return '+str(v))
  else:a(0xd2800000|(v<<5),'return '+str(v));a(0xd65f03c0,'ret x30')
 if target==0:
  x('4889f8','copy input');x('480fbaf03f','clear sign');movx('rcx',0x7ff0000000000000,'infinity');x('4839c8','compare abs');j('0f87','nan');j('0f84','inf');x('4885ff','sign test');j('0f88','negative')
  movx('rcx',positive,'positive bound');x('4839c8','compare abs');j('0f83','range');j('e9','valid')
  label('negative');movx('rcx',negative,'negative bound');x('4839c8','compare abs');j('0f87','range');j('e9','valid' if signed else 'zero')
 else:
  a(0xd37ff802,'lsl clear sign first');a(0xd341fc42,'lsr abs');mova(3,0x7ff0000000000000,'infinity');a(0xeb03005f,'cmp abs');b(8,'nan');b(0,'inf');a(0xf100001f,'cmp sign');b(11,'negative')
  mova(3,positive,'positive bound');a(0xeb03005f,'cmp abs');b(2,'range');b(None,'valid')
  label('negative');mova(3,negative,'negative bound');a(0xeb03005f,'cmp abs');b(8,'range');b(None,'valid' if signed else 'zero')
 for name,code in [('nan',1),('inf',2),('range',3),('zero',0)]:
  label(name);ret(0 if value else code)
 label('valid')
 if not value:ret(0)
 elif target==0:
  x('4883ec10','private frame');x('0fae1c24','save MXCSR');x('c7442404801f0000','private RNE mask flags');x('0fae542404','select private FP');x('66480f6ec7','FMOV input')
  if q:movx('rdx',0x41f0000000000000,'exact scale');x('66480f6eca','load scale');x('f20f59c1','multiply exact')
  if not signed:
   movx('rcx',(0x41e0 if q else 0x43e0)<<48,'raw midpoint');x('4839cf','cmp unsigned input');j('0f82','lower')
   movx('rdx',0x43e0000000000000,'exact 2^63');x('66480f6eca','load offset');x('f20f5cc1','subtract exact');x('f2480f2dc0','RNE signed low63');x('480fbae83f','restore unsigned high bit');j('e9','restore');label('lower')
  x('f2480f2dc0','RNE signed conversion')
  if not signed:label('restore')
  x('0fae1424','restore MXCSR');x('4883c410','restore SP');x('c3','ret')
 else:
  for w,n in [(0xd53b4409,'save FPCR'),(0xd53b442a,'save FPSR'),(0xd51b441f,'select private RNE'),(0xd5033fdf,'ISB'),(0x9e670000,'FMOV input')]:a(w,n)
  if q:mova(11,0x41f0000000000000,'exact scale');a(0x9e670161,'load scale');a(0x1e610800,'multiply exact')
  a(0x9e600000|(0 if signed else 1<<16),'FCVTNS' if signed else 'FCVTNU')
  for w,n in [(0xd51b442a,'restore FPSR'),(0xd51b4409,'restore FPCR'),(0xd5033fdf,'ISB'),(0xd65f03c0,'ret x30')]:a(w,n)
 require(off==len(raw),'extent');require(all(labels[name]==actual for actual,name in branches),'branch exact destination')
 return {'target':target,'op':NAMES[op],'text':pin(raw),'ops':rows,'exact_branch_destinations':labels,'branch_count':len(branches)}
def controls(raw,t,op):
 out=[]
 # All single-byte bit0 mutations, including every displacement byte, plus extent.
 for label,b in [('truncated',raw[:-1]),('trailing',raw+b'\0')]+[(f'byte_{i}',raw[:i]+bytes([raw[i]^1])+raw[i+1:]) for i in range(len(raw))]:
  try:decode(b,t,op)
  except ValueError as e:out.append({'case':label,'refusal':str(e),'executed':False})
  else:raise ValueError('mutation admitted '+label)
 return out
