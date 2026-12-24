"""Closed decoder: exactly one scoped five-hardware-operation raw-bit leaf."""
import struct
from hashlib import sha256
def pin(b):return {'bytes':len(b),'sha256':sha256(b).hexdigest()}
def require(v,why):
 if not v:raise ValueError(why)
def decode_x64(raw):
 require(type(raw) is bytes,'explicit finite x64 mixed packet');i=0;ops=[]
 def t(code,meaning):
  nonlocal i
  b=bytes.fromhex(code);require(raw[i:i+len(b)]==b,'x64 '+meaning+' differs');ops.append({'offset':i,'bytes':b.hex(),'meaning':meaning});i+=len(b)
 for c,m in [
 ('4883ec10','SUB RSP,16 owned frame'),('0fae1c24','STMXCSR [RSP]'),('c7442404801f0000','MOV [RSP+4],0x1f80'),('0fae542404','LDMXCSR [RSP+4] private RNE'),
 ('66480f6ec7','MOVQ XMM0,RDI (a)'),('66480f6ece','MOVQ XMM1,RSI (b)'),('66480f6ed7','MOVQ XMM2,RDI (a)'),('66480f6eda','MOVQ XMM3,RDX (c)'),
 ('f20f59c1','MULSD XMM0,XMM1'),('f20f58c3','ADDSD XMM0,XMM3'),('f20f5cc2','SUBSD XMM0,XMM2'),('f20f5ec1','DIVSD XMM0,XMM1'),
 ('66480f7ec0','MOVQ RAX,XMM0'),('48d1e0','SHL RAX,1 sign discard'),('48d1e8','SHR RAX,1 logical abs'),('66480f6ec0','MOVQ XMM0,RAX'),('f20f51c0','SQRTSD XMM0,XMM0'),('66480f7ec0','MOVQ RAX,XMM0 result'),
 ('0fae1424','LDMXCSR [RSP] exact restore'),('4883c410','ADD RSP,16 exact restore'),('4889c2','MOV RDX,RAX'),('48d1e2','SHL RDX,1'),('48b9000000000000e0ff','MOVABS RCX,shifted infinity'),('4839ca','CMP RDX,RCX'),('48ba000000000000f87f','MOVABS RDX,canonical NaN'),('480f47c2','CMOVA RAX,RDX'),('c3','RET')]:t(c,m)
 require(i==len(raw)==124,'exact full x64 packet extent');return {'target':'x86_64','text':pin(raw),'instructions':ops,'flow':['p=a*b','s=p+c','d=s-a','q=d/b','abs(q)','sqrt(abs(q))','canonical final NaN'],'fp_op_count':5,'scope_count':1,'abi':'SysV integer RDI/RSI/RDX -> RAX, caller-clobbered XMM0..3/RAX/RCX/RDX, exact restored private16B stack/MXCSR'}
def decode_a64(raw):
 require(type(raw) is bytes and len(raw)==108,'exact finite A64 mixed packet extent');w=list(struct.unpack('<27I',raw));ops=[]
 expected=[(0xd53b4409,'MRS X9,FPCR'),(0xd53b442a,'MRS X10,FPSR'),(0xd51b441f,'MSR FPCR,XZR RNE'),(0xd5033fdf,'ISB'),(0x9e670000,'FMOV D0,X0 (a)'),(0x9e670021,'FMOV D1,X1 (b)'),(0x9e670002,'FMOV D2,X0 (a)'),(0x9e670043,'FMOV D3,X2 (c)'),(0x1e610800,'FMUL D0,D0,D1'),(0x1e632800,'FADD D0,D0,D3'),(0x1e623800,'FSUB D0,D0,D2'),(0x1e611800,'FDIV D0,D0,D1'),(0x9e660000,'FMOV X0,D0'),(0xd37ff800,'LSL X0,X0,#1'),(0xd341fc00,'LSR X0,X0,#1'),(0x9e670000,'FMOV D0,X0'),(0x1e61c000,'FSQRT D0,D0'),(0x9e660000,'FMOV X0,D0 result'),(0xd51b442a,'MSR FPSR,X10 restore'),(0xd51b4409,'MSR FPCR,X9 restore'),(0xd5033fdf,'ISB'),(0xd37ff80b,'LSL X11,X0,#1'),(0xd2fffc0c,'MOVZ X12,#0xffe0,LSL#48'),(0xeb0c017f,'CMP X11,X12'),(0xd2efff0c,'MOVZ X12,#0x7ff8,LSL#48'),(0x9a808180,'CSEL X0,X12,X0,HI'),(0xd65f03c0,'RET X30')]
 for j,(v,m) in enumerate(expected):
  require(w[j]==v,'A64 '+m+' differs');ops.append({'offset':j*4,'word':f'{v:08x}','meaning':m})
 return {'target':'aarch64','text':pin(raw),'instructions':ops,'flow':['p=a*b','s=p+c','d=s-a','q=d/b','abs(q)','sqrt(abs(q))','canonical final NaN'],'fp_op_count':5,'scope_count':1,'abi':'AAPCS64 integer X0/X1/X2 -> X0, caller-clobbered D0..3/X9–12, exact FPCR/FPSR restore, no stack, LR unchanged'}
def controls(raw,target):
 dec=decode_x64 if target=='x86_64' else decode_a64;normal=dec(raw);ops=normal['instructions'];cases={}
 if target=='x86_64':
  for j in (2,4,7,8,9,10,11,13,14,16,18,19,24,25):
   b=bytearray(raw);b[ops[j]['offset']+len(bytes.fromhex(ops[j]['bytes']))-1]^=1;cases['wrong_'+str(j)+'_'+ops[j]['meaning']]=bytes(b)
 else:
  for j in (2,3,4,7,8,9,10,11,13,14,16,18,19,20,24,25):
   b=bytearray(raw);b[4*j]^=1;cases['wrong_'+str(j)+'_'+ops[j]['meaning']]=bytes(b)
 cases['truncated']=raw[:-1];cases['trailing']=raw+b'\0'
 out=[]
 for name,b in cases.items():
  try:dec(b)
  except ValueError as e:out.append({'case':name,'actual_refusal':str(e),'mutant_executed':False})
  else:raise ValueError('actual modified packet unexpectedly admitted '+name)
 return out
