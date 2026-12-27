"""Exact check of four fixed alternative leaves, including error precedence."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/"hia_interval_source")]
import decoder
import replay as src

REFERENCES = {
  "arm": "04fce7d205fee7d2860080d2c70080d2090180d25f0004ebc3b0809a3f0004eb63d4869a1f1000f10330839a3ff840f2e103819a5ff840f2e203829a1f1400f1e794879a229045fa429045fa2791879a229042fa6090879ac0035fd6",
  "armmax": "04fce7d205fee7d2860080d2c70080d2090180d25f0004ebc3b0809a3f0004eb63d4869a1f1000f10330839a3ff840f2e103819a5ff840f2e203829a3f0002eb2480829a2381839a1f1400f1e794879a829045fa6090879ac0035fd6",
  "sysv": "48b9000000000000e03fb80400000041b8050000004883ff04480f42c74c0f42c74839ca480f4dc74839f1490f4cc04831c94883fe01480f40f14883fa01480f40d1b9080000004839f2480f42d6480f42c148b9000000000000f03fbe060000004839d1480f42c6be070000004883ff05480f47c6c3",
  "sysv26": "48b9000000000000e03fb80400000041b8050000004839ca480f4dc74839f1490f4cc04883ff04480f42c74831c94883fe01480f40f14883fa01480f40d1b9080000004839f2480f42d6480f42c148b9000000000000f03fbe060000004839d1480f42c6be070000004c39c7480f47c6c3",
  "win": "49b9000000000000e03fb80400000041ba050000004883f904480f42c14c0f42d14d39c8480f4dc14939d1490f4cc24d31c94883fa01490f40d14983f8014d0f40c141b9080000004939d04c0f42c2490f42c149b9000000000000f03fba060000004d39c1480f42c2ba070000004883f905480f47c2c3",
  "win26": "49b9000000000000e03fb80400000041ba050000004d39c8480f4dc14939d1490f4cc24883f904480f42c14d31c94883fa01490f40d14983f8014d0f40c141b9080000004939d04c0f42c2490f42c149b9000000000000f03fba060000004d39c1480f42c2ba070000004c39d1480f47c2c3"
}
PINS = {
  "arm23": "0da06b49cc1c87327b13310f3f7a90366c4937e800acb3a15b2efe0e1d41b33e",
  "armmax": "f24959f194bd06ae372c59279ba6b5afd3b3a67da50c265ea156a631545597cf",
  "p26": "16032087a1e402bd0fa4edfdd06cbc3b186da63b6181ac49a277280b4b9f152c",
  "p27": "eb9f9e21e4ffe8edec6cf13387dcbb175e91cb598ace4ce6568996922d2004ca"
}
PLAN = {"arm":"arm23", "armmax":"armmax", "sysv26":"p26", "win26":"p26", "sysv":"p27", "win":"p27"}
REGISTERS = {"win":("rcx","rdx","r8"),"sysv":("rdi","rsi","rdx"),"arm":("x0","x1","x2")}
REMAP = {"rdi":"rcx","rsi":"rdx","rdx":"r8","rcx":"r9","r8":"r10","rax":"rax"}


def abi_of(key):
    return next(abi for abi in REGISTERS if key.startswith(abi))


def sequence(target, doc):
    arch = PLAN[target]
    target = abi_of(target)
    raw = (HERE/(arch+".plan")).read_bytes()
    assert src.digest(raw)==PINS[arch]
    lines = raw.decode("ascii").splitlines()
    assert lines[2:4]==["core "+src.CANONICAL,"entry "+src.NAME]
    abi = REGISTERS["sysv" if target!="arm" else "arm"]
    assert lines[4:7]==["bind "+name+" "+reg for name,reg in zip(src.PARAMS,abi,strict=True)]
    constants = {op["out"][0]["name"]:op["attrs"]["value"] for op in src.ops(doc) if op["op"]=="const"}
    pairs = []
    for i,line in enumerate(lines):
        if i < (7 if target=="arm" else 8):
            continue
        text,sep,anchor = line.partition(" => ")
        assert line=="ret" or sep and anchor
        args = text.split()
        remap = REMAP if target=="win" else {}
        op = (args[0],*(constants[x[1:]] if x.startswith("@") else
                       int(x) if x.isdigit() else remap.get(x,x) for x in args[1:]))
        pairs.append((op,anchor,i+1))
    assert pairs[-1][0]==("ret",)
    return pairs


def read(target, data, pairs):
    target = abi_of(target)
    reader = decoder.arm64 if target=="arm" else decoder.amd64
    decoded = list(reader(data))
    assert [op for pos,op in decoded]==[row[0] for row in pairs]
    offsets = [pos for pos,op in decoded]+[len(data)]
    assert offsets[0]==0 and all(a<b for a,b in zip(offsets,offsets[1:]))
    return [(pc,offsets[i+1],op,pairs[i][1],pairs[i][2]) for i,(pc,op) in enumerate(decoded)]


def negative(x):
    assert x.hi < src.SIGN or x.lo >= src.SIGN
    return x.lo >= src.SIGN


def simulate(key, steps, cell, env, *, anchors=True):
    target = abi_of(key)
    regs = dict(zip(REGISTERS[target],cell.words,strict=True))
    regs["xzr"] = src.constant(0)
    writable = {"arm":{"x0","x1","x2","x3","x4","x5","x6","x7","x9"},
                "sysv":{"rax","rsi","rdx","rcx","r8"},
                "win":{"rax","rdx","r8","r9","r10"}}[target]
    flags = {}
    for pc,end,op,anchor,line in steps:
        tag = op[0]
        if tag=="ret":
            assert pc==steps[-1][0] and not anchor
            result = regs["x0" if target=="arm" else "rax"]
            assert result.width==1
            return result.lo
        d,b = op[1:3]
        if tag=="tst.mag":
            assert b==63 and anchor=="-"
            x=regs[d]
            # Only +0 and -0 have zero low 63 bits. Both are singleton cells.
            flags={"eq":any(src.order(x,src.constant(v),cell.lu)==0 for v in (0,src.SIGN))}
            continue
        if tag=="cmp.i8" and b==1:
            assert anchor=="-"
            # Signed subtraction by one overflows exactly on INT64_MIN.
            flags={"o":src.order(regs[d],src.constant(src.SIGN),cell.lu)==0}
            continue
        if tag=="ccmp.ls":
            assert op[3]==2 and anchor=="-"
            # NZCV=0010 means C=1,Z=0. Only LS is observed afterwards.
            flags={"ls":flags["ls"] and src.order(regs[d],regs[b],cell.lu)<=0}
            continue
        if tag in ("cmp","cmp.i8","cmp.i"):
            x=regs[d]
            y=regs[b] if tag=="cmp" else src.constant(b)
            r=src.order(x,y,cell.lu)
            flags={"b":r<0,"lo":r<0,"a":r>0,"hi":r>0,"ls":r<=0}
            # The parent action domain spans SIGN for [6,2^64). Its
            # comparisons are exclusively unsigned, so do not split it.
            if x.tag!="A" and y.tag!="A":
                signed=r if negative(x)==negative(y) else (-1 if negative(x) else 1)
                flags.update(l=signed<0,lt=signed<0,ge=signed>=0,le=signed<=0)
            if anchors and anchor!="-":
                assert {"terminal":r>=0,"action_valid":r<=0,"ordered":r<=0}[anchor]==env[anchor]
            continue
        assert d in writable
        if tag=="xor":
            assert d==b
            result=src.constant(0)
            flags={}
        elif tag in ("movz","mov32","mov64"):
            result=src.constant(b)
        else:
            family,cc=tag.split(".")
            take=flags[cc]
            if family=="cmov":
                result=regs[b] if take else regs[d]
            else:
                assert family in ("csinc","csel")
                yes,no=regs[b],regs[op[3]]
                if family=="csinc":
                    assert no.width==1 and no.lo in (4,6)
                    no=src.constant(no.lo+1)
                result=yes if take else no
        regs[d]=result
        if anchors and anchor!="-":
            assert src.order(result,env[anchor],cell.lu)==0,(key,line,anchor)
    raise ValueError("missing return")


def check(target,data,doc):
    assert __debug__
    pairs = sequence(target,doc)
    steps = read(target,data,pairs)
    assert data.hex()==REFERENCES[target]
    candidate = src.rewrite(doc)
    domain = list(src.cells())
    totals = [0]*9
    for cell in domain:
        expected, env = src.evaluate(doc,cell.words,cell.lu)
        other,_ = src.evaluate(candidate,cell.words,cell.lu)
        result = simulate(target,steps,cell,env)
        assert expected==other==result==src.specification(cell)==src.ieee(cell.example())
        totals[result] += cell.weight
    assert len(domain)==504 and sum(totals)==1<<192
    assert list(map(str,totals))==json.loads((src.HERE/"counts.json").read_bytes())["counts_by_result_0_to_8"]
    # Verify every one-bit mismatch is detected by decode or exact step matching,
    # independent of the final identity check. Semantic controls are separate.
    refused = 0
    for bit in range(len(data)*8):
        changed = bytearray(data)
        changed[bit//8] ^= 1<<(bit%8)
        try:
            read(target,bytes(changed),pairs)
        except (ValueError,AssertionError,KeyError,IndexError):
            refused += 1
        else:
            raise AssertionError(("unbound bit",target,bit))
    return dict(sha256=src.digest(data),cells=len(domain),bytes=len(data),instructions=len(steps),
                weight=str(sum(totals)),decode_refusals=refused,steps=steps)


if __name__=="__main__":
    if not __debug__ or not sys.flags.isolated:
        raise SystemExit("use python3 -I -S -B")
    doc = src.pinned("INTERVAL_SELECTOR.core.json",src.ORIGINAL)
    rows = {k:check(k,bytes.fromhex(v),doc) for k,v in REFERENCES.items()}
    print(json.dumps(rows,indent=2,sort_keys=True))
