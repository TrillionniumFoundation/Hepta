"""Independent bounded replay over (Z/2^64 Z)[x1,...,xn]. No target instructions run."""
from hashlib import sha256
import json

MASK=(1<<64)-1
ARGS=(7,6,2,1,8,9)
VOLATILE=(0,1,2,6,7,8,9,10,11)
LIMIT=256
DEGREE=64

def need(ok):
    if not ok:
        raise ValueError("unsupported instruction, state, or bounded polynomial identity")

class Ring:
    def __init__(self,n):
        need(1<=n<=6)
        self.n=n
        self.zero=(0,)*n
        self.budget=100000

    def variable(self,i):
        return {tuple(int(j==i) for j in range(self.n)):1}

    def num(self,k):
        return {self.zero:k&MASK} if k&MASK else {}

    def apply(self,tag,a,b):
        if tag=="mul":
            self.budget-=len(a)*len(b)
            need(self.budget>=0)
            out={}
            for ma,xa in a.items():
                for mb,xb in b.items():
                    key=tuple(i+j for i,j in zip(ma,mb,strict=True))
                    need(sum(key)<=DEGREE)
                    out[key]=(out.get(key,0)+xa*xb)&MASK
                    need(len(out)<=LIMIT)
        else:
            need(tag in ("add","sub"))
            out=dict(a)
            for key,v in b.items():
                out[key]=(out.get(key,0)+(v if tag=="add" else -v))&MASK
        out={k:v for k,v in out.items() if v}
        need(len(out)<=LIMIT)
        return out

def evaluate(core,r):
    args=core["params"]
    vals={p["name"]:r.variable(i) for i,p in enumerate(args)}
    block,=core["blocks"]
    for op in block["ops"]:
        target,=op["out"]
        if op["op"]=="const":
            v=r.num(op["attrs"]["value"])
        else:
            kind={"int.mul.wrap":"mul","int.sub.wrap":"sub","int.add.wrap":"add"}[op["op"]]
            x,y=op["args"]
            v=r.apply(kind,vals[x],vals[y])
        need(target["name"] not in vals)
        vals[target["name"]]=v
    result,=block["term"]["values"]
    return vals[result]

def decode(text,r):
    regs={ARGS[i]:r.variable(i) for i in range(r.n)}
    pos=0
    ranges=[]
    def take(n,signed=False):
        nonlocal pos
        need(pos+n<=len(text))
        value=int.from_bytes(text[pos:pos+n],"little",signed=signed)
        pos+=n
        return value
    def read(reg):
        need(reg in regs)
        return regs[reg]
    need(1<=len(text)<=644)
    while pos<len(text):
        start=pos
        op=take(1)
        if op==0xc3:
            need(pos==len(text))
            ranges.append([start,pos])
            return read(0),ranges
        rex=0
        if op in (0x41,0x48,0x49,0x4c,0x4d):
            rex=op
            op=take(1)
        if 0xb8<=op<=0xbf:
            need(rex in (0,0x41,0x48,0x49))
            dst=op-0xb8+8*(rex&1)
            # The x86-64 32-bit write clears the upper half.
            result=r.num(take(8 if rex&8 else 4))
        else:
            need(rex&8)
            if op==15:
                need(take(1)==0xaf)
            modrm=take(1)
            need(modrm>>6==3)
            rm=(modrm&7)+8*(rex&1)
            reg=((modrm>>3)&7)+8*((rex>>2)&1)
            dst=rm
            if op==0x89:
                result=read(reg)
            elif op in (1,0x29):
                result=r.apply("add" if op==1 else "sub",read(rm),read(reg))
            elif op==15:
                dst=reg
                result=r.apply("mul",read(reg),read(rm))
            else:
                need(op in (0x81,0x83) and reg in (0,5))
                imm=take(1 if op==0x83 else 4,signed=True)
                result=r.apply("add" if reg==0 else "sub",read(rm),r.num(imm))
        need(dst in VOLATILE)
        regs[dst]=result
        ranges.append([start,pos])
    raise ValueError("no final return")

def verify(program,text,locations):
    core,=program.as_dict()["functions"]
    ring=Ring(len(core["params"]))
    result,bounds=decode(text,ring)
    need(bounds==[r["text"] for r in locations])
    source=evaluate(core,ring)
    need(result==source)
    poly=json.dumps(sorted(source.items()),separators=(",",":")).encode()
    return dict(method="modular-polynomial-identity-v1",coefficient_bits=64,
                terms=len(source),degree=max(map(sum,source),default=0),identity_sha256=sha256(poly).hexdigest(),
                expression_equal=True,decoded_boundaries_equal=True,no_body_memory_operands=True,
                assumed_call_and_return=True,whole_isa_proved=False)
