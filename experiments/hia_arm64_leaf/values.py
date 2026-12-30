# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Return value after checking HIAREG02 machine fields. Concrete or symbolic u32."""
from leaf import MASK,need


def result(ops,args,z=None):
    symbolic = z is not None
    reg = dict(enumerate(args))
    flags = {}
    for op,dst,reads,imm in ops:
        inputs = [reg[i] for i in reads]
        if op=="lit":
            out = z.BitVecVal(imm,32) if symbolic else imm
        elif op=="mov":
            out, = inputs
        elif op=="not":
            out = ~inputs[0]
        elif op=="neg":
            out = -inputs[0]
        elif op in ("add","sub","add.i","sub.i","add.lsl","sub.lsl"):
            right = imm if op.endswith(".i") else inputs[1] << (imm or 0)
            out = inputs[0] + right if op.startswith("add") else inputs[0] - right
        elif op=="lsl":
            out = inputs[0] << imm
        elif op=="mul":
            out = inputs[0]*inputs[1]
        elif op=="madd":
            out = inputs[0]*inputs[1]+inputs[2]
        elif op=="and":
            out = inputs[0]&inputs[1]
        elif op=="orr":
            out = inputs[0]|inputs[1]
        elif op=="eor":
            out = inputs[0]^inputs[1]
        elif op=="tst.1":
            low = inputs[0]&1
            flags = dict(eq=low==0,ne=low!=0)
            continue
        elif op=="cmp":
            a,b = inputs
            flags = dict(eq=a==b,ne=a!=b,hs=z.UGE(a,b) if symbolic else a>=b,
                         lo=z.ULT(a,b) if symbolic else a<b,hi=z.UGT(a,b) if symbolic else a>b,
                         ls=z.ULE(a,b) if symbolic else a<=b)
            continue
        elif op.startswith("sel."):
            take = flags[op[4:]]
            out = z.If(take,*inputs) if symbolic else inputs[0] if take else inputs[1]
        else:
            raise ValueError("undefined operation")
        need(dst is not None,"destination")
        reg[dst] = out if symbolic else out&MASK
    return reg[0]
