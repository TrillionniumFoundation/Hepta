"""Independent exact true-leaf MS x64 emitted byte decoder and COFF reader."""
if not __debug__:raise SystemExit('qualification requires active assertions')
import struct
from semantics import calc,expected,flags,MASK,SIGN
REGS=(0,1,2,8,9,10,11)
def decode(code,regs,combine,select,compare):
 pc=0;pending=None;movs=0;trace=[]
 while pc<len(code):
  if code[pc]==195:
   assert pc==len(code)-1 and pending is None;return regs[0],trace
  assert pc+2<len(code);rex=code[pc];op=code[pc+1];assert rex&0xf8==0x48 and rex&2==0
  if op==15:assert pc+3<len(code);ext=code[pc+2];m=code[pc+3];size=4
  else:ext=0;m=code[pc+2];size=3
  assert m>>6==3;r=((m>>3)&7)+(8 if rex&4 else 0);s=(m&7)+(8 if rex&1 else 0);assert r in REGS and s in REGS
  if op==57:
   assert pending is None and s in regs and r in regs;pending=compare(regs[s],regs[r]);movs=0;trace.append(('cmp',s,r))
  elif op==137:
   assert r in regs
   if pending is not None:assert movs==0;movs=1
   regs[s]=regs[r];trace.append(('mov',s,r))
  elif op==15 and ext in (66,67,76,77):
   assert pending is not None and r in regs and s in regs
   k=7 if ext<70 else 8;inv=bool(ext&1);regs[r]=select(k,pending,regs[r],regs[s]) if inv else select(k,pending,regs[s],regs[r]);trace.append(('cmov',ext,r,s));pending=None
  else:
   assert pending is None
   if op==15:assert ext==175 and r in regs and s in regs;regs[r]=combine(3,regs[r],regs[s]);trace.append(('imul',r,s))
   else:
    k={1:1,41:2,33:4,9:5,49:6}[op];assert r in regs and s in regs;regs[s]=combine(k,regs[s],regs[r]);trace.append(('arith',k,s,r))
  pc+=size
 raise ValueError('RET absent')
def structural(case,code):
 nodes={('arg',i):i for i in range(4)}
 def intern(k,*args):
  if k in (1,3,4,5,6):args=tuple(sorted(args))
  t=(k,*args)
  if t not in nodes:nodes[t]=len(nodes)
  return nodes[t]
 vals=list(range(4))
 for k,a,b,c,d in case['ops']:vals.append(intern(k,vals[a],vals[b]) if k<=6 else intern(k,vals[a],vals[b],vals[c],vals[d]))
 got,trace=decode(code,dict(zip((1,2,8,9),range(4))),lambda k,a,b:intern(k,a,b),lambda k,ab,c,d:intern(k,*ab,c,d),lambda a,b:(a,b))
 assert got==vals[case['ret']]
 return trace
def numeric(code,args):
 return decode(code,dict(zip((1,2,8,9),args)),lambda k,a,b:calc(k,a,b),lambda k,ab,c,d:c if ab[k-7] else d,lambda a,b:flags(a,b))[0]
def parse_coff(obj,code,name):
 head=struct.unpack_from('<HHIIIHH',obj,0);assert head[:3]==(0x8664,1,0) and head[4:]==(1,0,0)
 sy=head[3];sec=struct.unpack_from('<8sIIIIIIHHI',obj,20);assert sec==(bytes.fromhex('2e74657874000000'),0,0,len(code),60,0,0,0,0,0x60500020)
 assert sy%4==0 and sy>=60+len(code) and obj[60:60+len(code)]==code and obj[60+len(code):sy]==bytes(sy-60-len(code))
 rn,val,secno,typ,sc,aux=struct.unpack_from('<8sIhHBB',obj,sy);assert (val,secno,typ,sc,aux)==(0,1,0x20,2,0)
 stlen=struct.unpack_from('<I',obj,sy+18)[0];assert sy+18+stlen==len(obj)
 if len(name)<=8:assert rn.rstrip(b'\0').decode()==name and stlen==4
 else:assert rn==struct.pack('<II',0,4) and obj[sy+22:]==name.encode()+b'\0' and stlen==5+len(name)
 return {'code_bytes':len(code),'symbol_table_offset':sy,'symbol':name,'string_table_length':stlen,'object_bytes':len(obj),'relocations':0}
