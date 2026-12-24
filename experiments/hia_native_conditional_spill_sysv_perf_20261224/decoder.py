"""Original exact conditional arithmetic/evaluator plus independent new 9 caller-register inverse CMOV decoder."""
import z3
MASK=(1<<64)-1
REGS=[0,1,2,6,7,8,9,10,11]
def calc(op,a,b):return {1:lambda:a+b,2:lambda:a-b,3:lambda:a*b,4:lambda:a&b,5:lambda:a|b,6:lambda:a^b}[op]()
def expected(rows,ret,values):
 v=list(values);symbolic=isinstance(v[0],z3.BitVecRef)
 for op,a,b,c,d in rows:
  if op<=6:r=calc(op,v[a],v[b])
  elif symbolic:r=z3.If(z3.ULT(v[a],v[b]) if op==7 else v[a]<v[b],v[c],v[d])
  else:
   signed=lambda x:x if x<1<<63 else x-(1<<64)
   cond=v[a]<v[b] if op==7 else signed(v[a])<signed(v[b]);r=v[c] if cond else v[d]
  v.append(r if symbolic else r&MASK)
 return v[ret]
def decode_part(code,regs,allow_ret=False):
    """Decode complete actual bytes independently; CMP saved values survive MOV, never a flag-writing op."""
    regs=dict(regs);i=0;ops=[];flags=None;returned=False
    while i<len(code):
        if code[i]==195:
            assert allow_ret and i==len(code)-1 and 0 in regs
            return regs,ops,True
        rex=code[i];assert rex&0xf8==0x48 and rex&2==0 and i+2<len(code)
        opcode=code[i+1];multi=opcode==15;ext=code[i+2] if multi else 0
        if multi:assert ext in (175,66,67,76,77) and i+3<len(code)
        m=code[i+3 if multi else i+2];assert m>>6==3
        r=((m>>3)&7)+(8 if rex&4 else 0);s=(m&7)+(8 if rex&1 else 0)
        assert r in REGS and s in REGS
        if multi:
            assert r in regs and s in regs
            if ext==175:regs[r]=regs[r]*regs[s];flags=None
            else:
                assert flags is not None
                fa,fb=flags;cond=z3.ULT(fa,fb) if ext in (66,67) else fa<fb
                if ext in (67,77):cond=z3.Not(cond)
                regs[r]=z3.If(cond,regs[s],regs[r])
            ops.append((ext,r,s));i+=4;continue
        if opcode==57:
            assert s in regs and r in regs;flags=(regs[s],regs[r]);ops.append(('cmp',s,r));i+=3;continue
        assert r in regs
        if opcode==137:regs[s]=regs[r]
        else:
            assert s in regs
            regs[s]=calc({1:1,41:2,33:4,9:5,49:6}[opcode],regs[s],regs[r]);flags=None
        ops.append((opcode,s,r));i+=3
    assert not allow_ret
    return regs,ops,False
