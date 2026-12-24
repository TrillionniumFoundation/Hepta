"""Independent finite Microsoft x64 stack/register instruction decoder; no general ISA claim."""
import struct,z3
from decoder import calc
REGS=(8,9,10,11)
VOLATILE=set(REGS)|{0,1,2}
class Machine:
 def __init__(self,values,frame):
  assert 16<=frame<=288 and frame%16==0
  self.frame=frame;self.reg=dict(zip((1,2,8,9),values));self.memory={};self.flags=None;self.active=False;self.done=False
 def decode(self,code,stage):
  assert not self.done
  i=0;decoded=[];access=[]
  if stage=='begin':
   assert not self.active and code[:3]==b'\x48\x81\xec' and len(code)>=7 and struct.unpack_from('<I',code,3)[0]==self.frame
   self.active=True;i=7;decoded.append(('sub_rsp',self.frame))
  else:assert self.active
  limit=len(code)
  if stage=='finish':
   assert limit>=8 and code[-8:-5]==b'\x48\x81\xc4' and struct.unpack_from('<I',code,limit-5)[0]==self.frame and code[-1]==195
   limit-=8
  while i<limit:
   assert i+2<limit
   rex=code[i];op=code[i+1];m=code[i+2]
   assert rex&0xf8==0x48 and rex&2==0
   # Only exact [RSP + unsigned fixed aligned disp32] stack homes and MOV.
   if op in (137,139) and m&0xc7==0x84:
    assert rex in (72,76) and i+8<=limit and code[i+3]==36
    reg=((m>>3)&7)+(8 if rex&4 else 0);off=struct.unpack_from('<I',code,i+4)[0]
    assert reg in VOLATILE and off%8==0 and off+8<=self.frame
    if op==137:
     assert reg in self.reg and off not in self.memory
     self.memory[off]=self.reg[reg];access.append(('store',off//8,reg))
    else:
     assert off in self.memory
     self.reg[reg]=self.memory[off];access.append(('load',off//8,reg))
    decoded.append((op,reg,off));i+=8;continue
   multi=op==15;ext=m if multi else 0
   if multi:assert i+3<limit and ext in (175,66,76);m=code[i+3]
   assert m>>6==3
   r=((m>>3)&7)+(8 if rex&4 else 0);s=(m&7)+(8 if rex&1 else 0)
   assert r in VOLATILE and s in VOLATILE
   if multi:
    assert r in self.reg and s in self.reg
    if ext==175:self.reg[r]=self.reg[r]*self.reg[s];self.flags=None
    else:
     assert self.flags is not None
     a,b=self.flags;self.reg[r]=z3.If(z3.ULT(a,b) if ext==66 else a<b,self.reg[s],self.reg[r])
    decoded.append((ext,r,s));i+=4;continue
   if op==57:
    assert s in self.reg and r in self.reg;self.flags=(self.reg[s],self.reg[r]);decoded.append(('cmp',s,r));i+=3;continue
   assert r in self.reg
   if op==137:self.reg[s]=self.reg[r]
   else:
    assert s in self.reg
    self.reg[s]=calc({1:1,41:2,33:4,9:5,49:6}[op],self.reg[s],self.reg[r]);self.flags=None
   decoded.append((op,s,r));i+=3
  assert i==limit
  if stage=='finish':
   assert 0 in self.reg;self.active=False;self.done=True;decoded.append(('add_rsp',self.frame));decoded.append(('ret',))
  return decoded,access
def decode_whole(code,segments,values,frame):
 m=Machine(values,frame);decoded=[];access=[];p=0
 for i,n in enumerate(segments):
  b=code[p:p+n];assert len(b)==n;p+=n
  d,a=m.decode(b,'begin' if i==0 else 'finish' if i==len(segments)-1 else 'row');decoded.extend(d);access.extend(a)
 assert p==len(code) and m.done and not m.active
 return m.reg[0],decoded,access
