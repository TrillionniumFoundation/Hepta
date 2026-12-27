"""Separate byte readers and bounded integer interpreter. Only the frozen leaf forms."""
from hashlib import sha256
import json
import random
import struct

S, HALF, ONE, INF = 1<<63, 0x3fe0000000000000, 0x3ff0000000000000, 0x7ff0000000000000
MASK = (1<<64)-1
SPECIAL = (0,S,1,S+1,(1<<52)-1,1<<52,HALF-1,HALF,HALF+1,ONE-1,ONE,ONE+1,
           INF-1,INF,INF+1,INF+(1<<51),S+INF,S+INF+1,S+INF+(1<<51),MASK)


def section(obj, machine):
    cpu, count, stamp, sym, num, opt, flags = struct.unpack_from("<HHIIIHH",obj)
    assert (cpu,count,stamp,num,opt,flags) == (machine,1,0,1,0,0)
    n, = struct.unpack_from("<I",obj,36)
    assert 0 < n < 128 and sym == (60+n+3)&-4
    assert struct.unpack_from("<8sIIIIIIHHI",obj,20) == (
        b".text\0\0\0",0,0,n,60,0,0,0,0,0x60500020)
    assert not any(obj[60+n:sym]) and struct.unpack_from("<IIIhHBB",obj,sym) == (0,4,0,1,0x20,2,0)
    assert struct.unpack_from("<I",obj,sym+18) == (len(obj)-sym-18,)
    assert obj[sym+22:] == b"wsp_terminal_majority\0"
    return obj[60:60+n]


def amd64(text):
    regs = {0:"rax", 1:"rcx", 2:"rdx", 8:"r8", 9:"r9"}
    pos = 0
    def take(n=1):
        nonlocal pos
        assert pos+n <= len(text)
        pos += n
        return int.from_bytes(text[pos-n:pos],"little")
    while pos < len(text):
        start = pos
        rex, op = 0, take()
        if op == 0xc3:
            assert pos == len(text)
            yield start, ("ret",)
            return
        if op in (0x41,0x48,0x49,0x4c,0x4d):
            rex, op = op, take()
        if 0xb8 <= op <= 0xbf:
            assert rex in (0,0x41,0x48,0x49)
            size = 8 if rex & 8 else 4
            yield start, ("mov%d"%(8*size),regs[op-0xb8+8*(rex&1)],take(size))
            continue
        assert rex & 8
        cc = take() if op == 15 else None
        modrm = take()
        assert modrm >> 6 == 3
        reg, rm = ((modrm>>3)&7) + 2*(rex&4), (modrm&7) + 8*(rex&1)
        if op == 0x83:
            assert reg == 7
            v = take()
            yield start, ("cmp.i8",regs[rm],v-256 if v>=128 else v)
        elif op == 0x39:
            yield start, ("cmp",regs[rm],regs[reg])
        else:
            assert op == 15
            yield start, ({66:"cmov.b",68:"cmov.e",71:"cmov.a"}[cc],regs[reg],regs[rm])
    raise ValueError("missing ret")


def arm64(text):
    regs = {k:"x%d"%k for k in (*range(8),9)}
    assert len(text)%4 == 0
    for i,(word,) in enumerate(struct.iter_unpack("<I", text)):
        d,n,m = word&31, (word>>5)&31, (word>>16)&31
        if word == 0xd65f03c0:
            assert i*4+4 == len(text)
            yield i*4, ("ret",)
            return
        if word & 0xff800000 == 0xd2800000:
            shift = ((word>>21)&3)*16
            yield i*4, ("movz",regs[d],((word>>5)&65535)<<shift,shift)
        elif word & 0xffe0fc1f == 0xeb00001f:
            yield i*4, ("cmp",regs[n],regs[m])
        elif word & 0xffc0001f == 0xf100001f:
            yield i*4, ("cmp.i",regs[n],(word>>10)&4095)
        else:
            assert word & 0xffe00c00 in (0x9a800000,0x9a800400)
            cc = {0:"eq",3:"lo",8:"hi",9:"ls"}[(word>>12)&15]
            name = ("csinc." if word&1024 else "csel.")+cc
            yield i*4, (name,regs[d],"xzr" if n==31 else regs[n],regs[m])
    raise ValueError("missing ret")


def model(ops, amd, action, word):
    r = {"rcx":action,"rdx":word} if amd else {"x0":action,"x1":word,"xzr":0}
    for row in ops:
        op = row[0]
        if op == "ret":
            return r["rax" if amd else "x0"]
        d,v = row[1:3]
        if op.startswith("mov"):
            r[d] = v
        elif op.startswith("cmp"):
            left,right = r[d], r[v] if op=="cmp" else v&MASK
        elif op.startswith("cmov."):
            old,source = r[d],r[v]
            r[d] = source if {"cmov.a":left>right,"cmov.b":left<right,"cmov.e":left==right}[op] else old
        else:
            x,y = r[v],r[row[3]]
            test = {"csel.eq":left==right,"csel.hi":left>right,"csel.lo":left<right,"csinc.ls":left<=right}[op]
            r[d] = x if test else (y+int(op.startswith("csinc")))&MASK
    raise ValueError("no return")


def oracle(a,b):
    p, = struct.unpack("<d",struct.pack("<Q",b))
    value = 7 if a>5 else 6 if not 0<=p<=1 else a if a<4 else 4+int(p>0.5)
    unsigned = 7 if a>5 else 6 if b>ONE and b!=S else a if a<4 else 4+int(HALF<b<=ONE)
    assert value == unsigned
    return a,b,value


def vectors(workload):
    # Same task order, seeds and draws as the CPU-independent terminal timing tables.
    public = []
    if workload:
        raw = workload.read_bytes()
        assert sha256(raw).hexdigest()=="9d002723eaf78aaf6fc5c156f3123a330eeff94f91722f71c8e0c1fffdcf9607"
        for case in json.loads(raw)["cases"]:
            row = oracle(*case["arguments"])
            assert case["function"]=="wsp_terminal_majority"
            assert case["expected"]=={"status":"returned","values":[row[-1]]}
            public.append(row)
        assert len(public)==210
    edge = [oracle(a,b) for a in (*range(8),S,MASK) for b in SPECIAL]
    tables = []
    for stream, seed in enumerate((0x5a172590,0xc06577a3)):
        rng = random.Random(seed)
        def uniform():
            return struct.unpack("<Q",struct.pack("<d",rng.getrandbits(53)/(1<<53)))[0]
        if public:
            tables.append((stream,"public",public))
        for task in ("valid","nonterminal","terminal","mixed"):
            rows = []
            for _ in range(8192):
                if task in ("valid","nonterminal"):
                    a,b = rng.randrange(6 if task=="valid" else 4),uniform()
                elif task=="terminal":
                    a,b = rng.randrange(4,6),HALF+rng.randrange(-2,3)
                else:
                    a = rng.choice((0,1,2,3,4,5,4,5,6,7,S,MASK))
                    mode = rng.randrange(4)
                    b = uniform() if mode==0 else rng.getrandbits(64) if mode==1 else rng.choice(SPECIAL)
                rows.append(oracle(a,b))
            tables.append((stream,task,rows))
    return tables, edge+public


def inspect(key, machine, obj, name, body, ops, tables):
    amd = machine == 0x8664
    assert name == "wsp_terminal_majority" and machine in (0x8664,0xaa64)
    def read(raw):
        text = section(raw,machine)
        decoded = list((amd64 if amd else arm64)(text))
        assert [x[1] for x in decoded] == ops and text == body
        return decoded
    code = read(obj)
    for index in (0,52,58,60,59+len(body),len(obj)-2):
        bad = bytearray(obj)
        bad[index] ^= 1
        try:
            read(bytes(bad))
        except (ValueError,AssertionError,KeyError,struct.error):
            continue
        raise ValueError("corruption accepted")
    forms = [x[1] for x in code]
    assert model(forms,amd,4,ONE)==5 and model(forms,amd,ONE,4)==7
    summary = []
    for stream,task,rows in tables:
        h = sha256()
        for a,b,want in rows:
            got = model(forms,amd,a,b)
            assert got==want, (key,stream,task,a,b,want,got)
            h.update(struct.pack("<QQQ",a,b,got))
        summary.append(dict(stream=stream,task=task,matched=len(rows),rows_sha256=h.hexdigest()))
    return dict(instructions=code, mutation_rejections=6, streams=summary,
                matched=sum(row["matched"] for row in summary))
