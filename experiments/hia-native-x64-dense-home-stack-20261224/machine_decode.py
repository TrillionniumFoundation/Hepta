import struct,z3
from decoder import calc
def decode(code,values,frame,abi):
 assert code[:3]==bytes.fromhex('4881ec') and struct.unpack_from('<I',code,3)[0]==frame
 assert code[-8:-5]==bytes.fromhex('4881c4') and struct.unpack_from('<I',code,len(code)-5)[0]==frame and code[-1]==195
 regs=dict(zip((7,6,2,1) if abi==1 else (1,2,8,9),values));mem={};i=7;flags=None;access=0;short=0
 while i<len(code)-8:
  rex=code[i];assert rex in (72,76);op=code[i+1];m=code[i+2]
  if op in (137,139):
   assert m&0xc7 in (0x44,0x84) and code[i+3]==36
   reg=((m>>3)&7)+(8 if rex&4 else 0)
   if m&0xc7==0x44:off=code[i+4];assert off<128;length=5;short+=1
   else:off=struct.unpack_from('<I',code,i+4)[0];assert off>=128;length=8
   assert off%8==0 and off+8<=frame and reg in (0,1,2,6,7,8,9)
   if op==137:assert reg in regs;mem[off]=regs[reg]
   else:assert off in mem;regs[reg]=mem[off]
   access+=1;i+=length;continue
  assert rex==72
  if op==57:
   assert m==200 and 0 in regs and 1 in regs;flags=(regs[0],regs[1]);i+=3;continue
  if op==15:
   if m==175:assert code[i+3]==193;regs[0]=regs[0]*regs[1];flags=None
   else:
    assert m in (66,76) and code[i+3]==194 and flags is not None and 0 in regs and 2 in regs
    a,b=flags;regs[0]=z3.If(z3.ULT(a,b) if m==66 else a<b,regs[2],regs[0])
   i+=4;continue
  assert op in (1,41,33,9,49) and m==200
  regs[0]=calc({1:1,41:2,33:4,9:5,49:6}[op],regs[0],regs[1]);flags=None;i+=3
 assert i==len(code)-8 and 0 in regs
 return regs[0],access,short
