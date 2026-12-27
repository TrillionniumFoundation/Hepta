"""Sufficient equality check over (Z/2^64Z)[a0,...,a5] by sparse coefficient comparison."""
from hashlib import sha256
import json
import re
from machine import ABI, Unsupported, check, decode

ZERO = (0,)*6


class Word:
    """terms represents P. The real value equals P modulo 2**bits."""
    def __init__(self, terms, bits=64):
        check(0<=bits<=64,"invalid precision")
        self.bits = bits
        mask = (1<<bits)-1
        self.terms = {exp:k&mask for exp,k in terms.items() if k&mask}
        check(len(self.terms)<=20000,"polynomial budget")

    @staticmethod
    def const(n):
        return Word({ZERO:n})

    @staticmethod
    def arg(i):
        return Word({tuple(int(i==j) for j in range(6)):1})

    def truncated(self):
        # A 32-bit write zero-extends. If the low word is constant we know
        # all 64 bits. Otherwise only claim congruence of the low 32 bits.
        low = Word(self.terms,min(32,self.bits))
        if low.bits==32 and set(low.terms)<={ZERO}:
            return Word(low.terms)
        return low

    def valuation(self):
        return min([self.bits]+[(v & -v).bit_length()-1 for v in self.terms.values()])

    def __add__(self, other):
        terms = dict(self.terms)
        for e,c in other.terms.items():
            terms[e] = terms.get(e,0)+c
        return Word(terms,min(self.bits,other.bits))

    def __neg__(self):
        return Word({e:-v for e,v in self.terms.items()},self.bits)

    def __sub__(self, other):
        return self+(-other)

    def __mul__(self, other):
        # (P+2^k*u)(Q+2^l*v). valuation is capped by the known precision.
        k = min(64,self.bits+other.valuation(),other.bits+self.valuation())
        check(len(self.terms)*len(other.terms)<=500000,"convolution budget")
        acc = {}
        for p,a in self.terms.items():
            for q,b in other.terms.items():
                e = tuple(x+y for x,y in zip(p,q,strict=True))
                acc[e] = acc.get(e,0)+a*b
        return Word(acc,k)

    def record(self):
        data = json.dumps(sorted(self.terms.items()),separators=(",",":")).encode()
        return dict(known_bits=self.bits,terms=len(self.terms),degree=max(map(sum,self.terms),default=0),
                    coefficients_sha256=sha256(data).hexdigest())

    def evaluate(self, args):
        check(self.bits==64,"partial polynomial")
        result = 0
        for e,k in self.terms.items():
            for i,deg in enumerate(e):
                if deg:
                    k *= args[i]**deg
            result += k
        return result%(1<<64)


def read(pattern, line):
    m = re.fullmatch(pattern,line)
    check(m is not None,"fixed HIA syntax")
    return m.groups()


def source(row):
    """Interpret the original HIA lines, independently of generated Rust/C++ or canonical JSON."""
    name = row["case"]
    lines = row["source"].split("\n")
    check(lines[0] in (f"hia-asm.v2 hepta.hia.program.v8 {name}",f"hia-asm.v2 hepta.hia.program.v9 {name}")
          and lines[2]=="block entry(*)" and lines[-2:]==["end",""],"module shape")
    args, = read(rf"fn {name}\(([^()]*)\) -> \(u64\) effects\(\) entry\(entry\)",lines[1])
    order = [read(r"([a-z][a-z0-9]*):u64",param)[0] for param in args.split(",")]
    env = {a:Word.arg(i) for i,a in enumerate(order)}
    check(1<=len(order)==len(env)<=6,"parameter list")
    for line in lines[3:-3]:
        symbol,expr = read(r"  ([a-z][a-z0-9]*):u64 = (.*)",line)
        check(symbol not in env,"repeated definition")
        if expr.startswith("const "):
            n = int(read(r"const ([0-9]+)",expr)[0])
            check(0<=n<1<<64,"literal range")
            term = Word.const(n)
        else:
            func,a,b = read(r"int\.(add|sub|mul)\.wrap\(([a-z0-9]+),([a-z0-9]+)\)",expr)
            term = {"add":Word.__add__,"sub":Word.__sub__,"mul":Word.__mul__}[func](env[a],env[b])
        env[symbol] = term
    result, = read(r"  ret\(([a-z][a-z0-9]*)\)",lines[-3])
    return len(order),env[result]


def model(body, arity):
    """Independent straight-line symbolic evaluation. Relevant flags are never read."""
    regs = {r:Word.arg(i) for i,r in enumerate(ABI[:arity])}
    rows = decode(body)
    low_writes = []
    def get(r):
        check(r in regs,"uninitialized register")
        return regs[r]
    for pc,(op,width,dst,src,value,text) in enumerate(rows):
        if op in ("mov","movabs"):
            term = get(src[0]) if src else Word.const(value)
        elif op=="lea":
            base,index = src
            scale,displacement = value
            term = Word.const(displacement)
            if base is not None:
                term += get(base)
            if index is not None:
                term += Word.const(scale)*get(index)
        elif op=="xor":
            check(src==(dst,),"nonzeroing XOR")
            term = Word.const(0)
        elif op=="imul":
            a,b = (get(dst),get(src[0])) if value is None else (get(src[0]),Word.const(value))
            term = a*b
        elif op in ("add","sub"):
            b = get(src[0]) if src else Word.const(value)
            term = get(dst)+b if op=="add" else get(dst)-b
        elif op in ("inc","dec"):
            term = get(dst)+Word.const(1 if op=="inc" else -1)
        elif op=="shl":
            term = get(dst)*Word.const(1 << (value & (width-1)))
        elif op=="not":
            term = -get(dst)-Word.const(1)
        elif op=="neg":
            term = -get(dst)
        else:
            raise Unsupported("arithmetic operation outside model "+op)
        regs[dst] = term if width==64 else term.truncated()
        if regs[dst].bits<64:
            low_writes.append([pc,regs[dst].bits])
    return get(0),[r[-1] for r in rows]+["ret"],low_writes


def prove(body, arity, expected):
    actual,lines,narrow = model(body,arity)
    check(actual.bits==64,"insufficient proven precision for RAX")
    check(actual.terms==expected.terms,"polynomial identity not established")
    return {"instructions":lines,"low_precision_steps":narrow,"polynomial":actual.record(),
            "result":"equal_coefficients_mod_2^64"}
