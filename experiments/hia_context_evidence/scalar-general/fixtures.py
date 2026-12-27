"""Deterministic, finite DAG coverage. Each program still needs an all-input proof."""
from hashlib import sha256


def module(name, arity, statements, result, *, version=8):
    params = ",".join(f"x{i}:u64" for i in range(arity))
    lines = [f"hia-asm.v2 hepta.hia.program.v{version} {name}",
             f"fn {name}({params}) -> (u64) effects() entry(entry)", "block entry(*)"]
    lines += ["  "+row for row in statements]
    lines += [f"  ret({result})","end"]
    return ("\n".join(lines)+"\n").encode("ascii")


def combine(name, values, rows):
    acc = values[0]
    for i,arg in enumerate(values[1:]):
        rows.append(f"acc{i}:u64 = int.add.wrap({acc},{arg})")
        acc = f"acc{i}"
    return module(name,6,rows,acc)


def pressure(n):
    # The inputs stay live through the prefix, as does each prefix result.
    rows = []
    for i in range(n):
        lhs = "x0" if i==0 else f"p{i-1}"
        rows.append(f"p{i}:u64 = int.add.wrap({lhs},x{i+1})")
    return combine(f"peak{6+n}",[f"p{i}" for i in reversed(range(n))]+[f"x{i}" for i in range(6)],rows)


def reschedule():
    # The authored order needs a tenth slot. The two early products can be combined first.
    rows = [f"p{i}:u64 = int.mul.wrap(x{i},x{i+1})" for i in range(4)]
    rows += ["a:u64 = int.add.wrap(p0,p1)","b:u64 = int.sub.wrap(p2,p3)"]
    return combine("reschedule",["a","b"]+[f"x{i}" for i in range(6)],rows)


def generated(case):
    # No corpus randomness or solver-dependent preselection.
    seed = sha256(f"hia-fixed-u64-dag/v1/{case}".encode()).digest()
    arity = 1+case%6
    rows = [f"root:u64 = int.mul.wrap(x0,x{arity-1})"]
    acc = "root"
    ops = ("add","sub","mul")
    literals = (0,1,127,128,255,2**31-1,2**31,2**32-1,2**32,2**64-1,2**64-128,2**64-129)
    for i in range(3 + case%3):
        s = seed[5*i:5*i+5]
        lit = literals[s[0]%len(literals)]
        x = f"x{s[1]%arity}"
        left,right,join = (ops[k%3] for k in s[2:])
        rows.extend((f"k{i}:u64 = const {lit}",
                     f"l{i}:u64 = int.{left}.wrap({acc},k{i})",
                     f"r{i}:u64 = int.{right}.wrap({acc},{x})",
                     f"j{i}:u64 = int.{join}.wrap(l{i},r{i})"))
        acc = f"j{i}"
    return module(f"dag{case:02d}",arity,rows,acc,version=8+(case//6)%2)


def examples(weighted):
    yield "weighted",weighted
    yield "identity",module("identity",1,[],"x0")
    yield "square",module("square",1,["sq:u64 = int.mul.wrap(x0,x0)"],"sq")
    yield "constant",module("constant",1,[f"m:u64 = const {2**64-1}"],"m")
    yield "swap",module("swap",2,["a:u64 = int.add.wrap(x0,x1)","r:u64 = int.sub.wrap(a,x0)"],"r")
    yield "shared",module("shared",3,["a:u64 = int.mul.wrap(x0,x1)","b:u64 = int.add.wrap(a,x2)",
                                     "c:u64 = int.sub.wrap(a,x1)","r:u64 = int.mul.wrap(b,c)"],"r")
    yield "bounds",module("bounds",3,[
        "k0:u64 = const 127","k1:u64 = const 128",f"k2:u64 = const {2**64-128}",
        f"k3:u64 = const {2**64-2**31}","k4:u64 = const 2147483648",
        f"k5:u64 = const {2**32}","a:u64 = int.add.wrap(k0,x0)","b:u64 = int.sub.wrap(x1,k1)",
        "c:u64 = int.add.wrap(x2,k2)","d:u64 = int.sub.wrap(a,k3)",
        "e:u64 = int.mul.wrap(b,k4)","f:u64 = int.add.wrap(c,k5)","g:u64 = int.sub.wrap(e,d)",
        "h:u64 = int.add.wrap(g,f)"],"h")
    yield "wide",module("wide",5,["a:u64 = int.mul.wrap(x0,x4)","b:u64 = int.mul.wrap(x1,x3)",
                                  "c:u64 = int.sub.wrap(a,b)","q:u64 = int.add.wrap(c,x2)"],"q",version=9)
    yield "peak9",pressure(3)
    yield "reschedule",reschedule()
    yield "limit64",module("limit64",2,["t0:u64 = int.add.wrap(x0,x1)"]+
        [f"t{i}:u64 = int.add.wrap(t{i-1},x0)" for i in range(1,64)],"t63")
    for case in range(36):
        yield f"dag{case:02d}",generated(case)
