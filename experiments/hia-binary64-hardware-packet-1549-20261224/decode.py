"""Closed decoder of the five finite raw-bit hardware FP packet kinds.

Only the selected fixed scalar arithmetic instructions and private FP
environment handling are admitted. It is NOT a generic ISA decoder.
"""
import struct
from hashlib import sha256
NAMES=('add','sub','mul','div','sqrt')
X64_OP={0x58:'add',0x5c:'sub',0x59:'mul',0x5e:'div',0x51:'sqrt'}
A64_OP={0x1e612800:'add',0x1e613800:'sub',0x1e610800:'mul',0x1e611800:'div',0x1e61c000:'sqrt'}
CANON=0x7ff8000000000000
THRESHOLD=0xffe0000000000000
def pin(b):return {'bytes':len(b),'sha256':sha256(b).hexdigest()}
def require(v,why):
 if not v:raise ValueError(why)
def decode_x64(raw,selected):
 require(type(raw) is bytes and selected in NAMES,'explicit bounded x64 packet')
 i=0;ops=[]
 def take(expected,meaning):
  nonlocal i
  expected=bytes.fromhex(expected);require(raw[i:i+len(expected)]==expected,'x64 '+meaning+' instruction differs');ops.append({'offset':i,'bytes':expected.hex(),'meaning':meaning});i+=len(expected)
 take('48 83 ec 10','sub rsp,16 owned frame')
 take('0f ae 1c 24','stmxcsr [rsp]')
 take('c7 44 24 04 80 1f 00 00','mov dword [rsp+4],0x1f80 exact private RNE masks/flags')
 take('0f ae 54 24 04','ldmxcsr [rsp+4]')
 take('66 48 0f 6e c7','movq xmm0,rdi')
 take('66 48 0f 6e ce','movq xmm1,rsi')
 piece=raw[i:i+4];require(len(piece)==4 and piece[:2]==b'\xf2\x0f' and piece[2] in X64_OP,'x64 scalar FP opcode');opcode=X64_OP[piece[2]];require(opcode==selected and piece[3]==(0xc0 if opcode=='sqrt' else 0xc1),'x64 selected opcode/operand differs');ops.append({'offset':i,'bytes':piece.hex(),'meaning':opcode+'sd xmm0,'+('xmm0' if opcode=='sqrt' else 'xmm1')});i+=4
 take('66 48 0f 7e c0','movq rax,xmm0 result')
 take('0f ae 14 24','ldmxcsr [rsp] restore all incoming bits')
 take('48 83 c4 10','add rsp,16 exact restore')
 take('48 89 c2','mov rdx,rax')
 take('48 d1 e2','shl rdx,1 discard sign')
 take('48 b9 00 00 00 00 00 00 e0 ff','movabs rcx,0xffe0000000000000')
 take('48 39 ca','cmp rdx,rcx unsigned')
 take('48 ba 00 00 00 00 00 00 f8 7f','movabs rdx,canonical_qNaN (flags unchanged)')
 take('48 0f 47 c2','cmova rax,rdx if magnitude exceeds infinity')
 take('c3','ret')
 require(i==len(raw)==82,'x64 exact full packet consumed');return {'target':'x86_64','op':opcode,'text':pin(raw),'operations':ops,'fp_operation_count':1,'fp_environment':'save all MXCSR; private 0x1f80; restore exact saved; no x87','abi':'rdi/rsi raw u64; result rax; caller-clobbered xmm0/xmm1/rax/rcx/rdx; private stack16 restored; no branches/imports'}
def decode_a64(raw,selected):
 require(type(raw) is bytes and len(raw)==68 and selected in NAMES,'explicit bounded A64 packet extent')
 words=list(struct.unpack('<17I',raw));ops=[]
 def require_word(j,w,s):
  require(words[j]==w,'A64 '+s+' instruction differs');ops.append({'offset':4*j,'word':f'{w:08x}','meaning':s})
 for j,w,s in [(0,0xd53b4409,'MRS X9,FPCR'),(1,0xd53b442a,'MRS X10,FPSR'),(2,0xd51b441f,'MSR FPCR,XZR exact private zero RNE'),(3,0xd5033fdf,'ISB'),(4,0x9e670000,'FMOV D0,X0'),(5,0x9e670021,'FMOV D1,X1')]:require_word(j,w,s)
 require(words[6] in A64_OP and A64_OP[words[6]]==selected,'A64 selected scalar FP opcode/operands differ');ops.append({'offset':24,'word':f'{words[6]:08x}','meaning':selected.upper()+' D0,D0'+('' if selected=='sqrt' else ',D1')})
 for j,w,s in [(7,0x9e660000,'FMOV X0,D0 result'),(8,0xd51b442a,'MSR FPSR,X10 exact restore'),(9,0xd51b4409,'MSR FPCR,X9 exact restore'),(10,0xd5033fdf,'ISB'),(11,0xd37ff80b,'LSL X11,X0,#1 sign discard'),(12,0xd2fffc0c,'MOVZ X12,#0xffe0,LSL#48'),(13,0xeb0c017f,'CMP X11,X12 unsigned'),(14,0xd2efff0c,'MOVZ X12,#0x7ff8,LSL#48 (flags unchanged)'),(15,0x9a808180,'CSEL X0,X12,X0,HI'),(16,0xd65f03c0,'RET X30')]:require_word(j,w,s)
 return {'target':'aarch64','op':selected,'text':pin(raw),'operations':ops,'fp_operation_count':1,'fp_environment':'save FPCR/FPSR; write zero FPCR; ISB; restore exact saved FPSR and FPCR; ISB','abi':'x0/x1 raw u64; result x0; caller-clobbered d0/d1/x9-x12; no stack; LR unmodified; no branches/imports'}
def controls(raw,target,name):
 dec=decode_x64 if target=='x86_64' else decode_a64
 variants={}
 if target=='x86_64':
  for tag,off,val in [('wrong_FP_opcode',33,0x59 if name!='mul' else 0x58),('wrong_FP_operand',34,0xc2),('wrong_RNE_environment',13,0x3f),('wrong_restore',42,0x1c),('wrong_stack',3,8),('wrong_canonical_condition',79,0x46)]:
   b=bytearray(raw);require(b[off]!=val,'negative must change actual byte '+tag);b[off]=val;variants[tag]=bytes(b)
 else:
  for tag,idx,val in [('wrong_FP_opcode',6,0x1e610800 if name!='mul' else 0x1e612800),('wrong_FP_operand',6,int.from_bytes(raw[24:28],'little')^1),('wrong_private_FPCR',2,0xd51b4409),('wrong_restore',8,0xd51b4429),('wrong_sync',10,0xd503201f),('wrong_canonical_condition',15,0x9a809180)]:
   b=bytearray(raw);require(int.from_bytes(b[4*idx:4*idx+4],'little')!=val,'negative must change actual word '+tag);struct.pack_into('<I',b,4*idx,val);variants[tag]=bytes(b)
 variants['truncated']=raw[:-1];variants['trailing']=raw+b'\0'
 out=[]
 for label,b in variants.items():
  try:dec(b,name)
  except ValueError as ex:out.append({'case':label,'actual_refusal':str(ex),'mutant_executed':False})
  else:raise ValueError('mutated packet admitted '+label)
 return out
