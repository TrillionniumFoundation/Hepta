"""Exact original independent #1883 decoder and semantic oracle functions."""
import z3
M=(1<<64)-1
def calc(op,a,b):return {0:lambda:a,1:lambda:a+b,2:lambda:a-b,3:lambda:a*b,4:lambda:a&b,5:lambda:a|b,6:lambda:a^b}[op]()
def expected(case,v):
 kind,a,b,t,ta,tb,f,fa,fb,jop,ja=case
 if isinstance(v[0],z3.BitVecRef):
  cond=v[a]==v[b] if kind==0 else z3.ULT(v[a],v[b]) if kind==1 else v[a]<v[b]
  return calc(jop,z3.If(cond,calc(t,v[ta],v[tb]),calc(f,v[fa],v[fb])),v[ja])
 def signed(x):return x if x<1<<63 else x-(1<<64)
 cond=v[a]==v[b] if kind==0 else v[a]<v[b] if kind==1 else signed(v[a])<signed(v[b])
 return calc(jop,calc(t,v[ta],v[tb]) if cond else calc(f,v[fa],v[fb]),v[ja])&M
def decode_arm(code,regs):
 assert len(code) in (4,7,8) and code[-1]==195 and code[0]&0xfb==0x48 and code[1]==137 and code[2]&0xc7==0xc0
 a=((code[2]>>3)&7)+(8 if code[0]&4 else 0);assert a in regs;v=regs[a]
 if len(code)==4:return v
 rex=code[3];assert rex&0xfa==0x48
 if len(code)==8:
  assert code[4:6]==bytes.fromhex('0faf') and not rex&4 and code[6]&0xf8==0xc0
  b=(code[6]&7)+(8 if rex&1 else 0);assert b in regs;return v*regs[b]
 op={1:1,41:2,33:4,9:5,49:6}[code[4]];assert code[5]&0xc7==0xc0 and not rex&1
 b=((code[5]>>3)&7)+(8 if rex&4 else 0);assert b in regs
 return calc(op,v,regs[b])
def decode(code,v,abi):
 regs=dict(zip((7,6,2,1) if abi==1 else (1,2,8,9),v))
 rex=code[0];assert rex&0xf8==0x48 and not rex&2 and code[1]==57 and code[2]>>6==3
 a=(code[2]&7)+(8 if rex&1 else 0);b=((code[2]>>3)&7)+(8 if rex&4 else 0);assert a in regs and b in regs
 j=code[3];assert j in (117,115,125);skip=code[4];target=5+skip;assert skip in (5,8,9) and 5<target<len(code)
 jump=target-2;assert code[jump]==235;join=target+code[jump+1];assert target<join<len(code) and code[jump+1] in (3,6,7)
 yes=decode_arm(code[5:jump]+b'\xc3',regs);no=decode_arm(code[target:join]+b'\xc3',regs)
 cond=regs[a]==regs[b] if j==117 else z3.ULT(regs[a],regs[b]) if j==115 else regs[a]<regs[b]
 merged=z3.If(cond,yes,no);tail=code[join:];assert tail[-1]==195
 if tail==b"\xc3":return merged,target,join
 rex=tail[0];assert rex&0xfa==0x48
 if len(tail)==5:
  assert tail[1:3]==bytes.fromhex("0faf") and not rex&4 and tail[3]&0xf8==0xc0;rr=(tail[3]&7)+(8 if rex&1 else 0);assert rr in regs;result=merged*regs[rr]
 else:
  assert len(tail)==4 and tail[2]&0xc7==0xc0 and not rex&1;rr=((tail[2]>>3)&7)+(8 if rex&4 else 0);assert rr in regs;op={1:1,41:2,33:4,9:5,49:6}[tail[1]];result=calc(op,merged,regs[rr])
 return result,target,join
