"""A finite order argument on bytes, for exactly two pinned plans and three bindings."""
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/"hia_interval_source")]
import decoder
import replay as src

REFERENCES = {
    "sysv": "41b80000000048b900000000000000804839ce490f44f04839ca490f44d0b80400000048b9000000000000e03f4839ca480f43c741b8050000004839ce490f47c04883ff04480f42c7b9080000004839d6480f47c148b9000000000000f03f41b8060000004839ce490f47c04839ca490f47c0b9070000004883ff05480f47c1c3",
    "win": "41ba0000000049b900000000000000804c39ca490f44d24d39c84d0f44c2b80400000049b9000000000000e03f4d39c8480f43c141ba050000004c39ca490f47c24883f904480f42c141b9080000004c39c2490f47c149b9000000000000f03f41ba060000004c39ca490f47c24d39c8490f47c241b9070000004883f905490f47c1c3",
    "arm": "0300f0d204fce7d205fee7d2860080d2c70080d2090180d23f0003ebe103819a5f0003ebe203829a5f0004ebc330809a3f0004eb6394869a1f1000f10330839a3f0002eb2381839a3f0005ebe380839a5f0005ebe380839a1f1400f16094879ac0035fd6"
}
PINS = {"x86":"e09d4a11eacd7297c2d52d3b4cf8add141a99307dd90abba77dfdf1025211cab",
        "arm":"05a5447acc167a52f4f34b01181f6a099ab4186c96bbaa1aa009f13c06647983"}
REGISTERS = {"win":("rcx","rdx","r8"),"sysv":("rdi","rsi","rdx"),"arm":("x0","x1","x2")}
REMAP = {"rdi":"rcx","rsi":"rdx","rdx":"r8","rcx":"r9","r8":"r10","rax":"rax"}


def sequence(target, doc):
    arch = "arm" if target=="arm" else "x86"
    raw = (HERE/(arch+".plan")).read_bytes()
    assert src.digest(raw)==PINS[arch]
    lines = raw.decode("ascii").splitlines()
    assert lines[2:4]==["core "+src.CANONICAL,"entry "+src.NAME]
    abi = REGISTERS["sysv" if arch=="x86" else "arm"]
    assert lines[4:7]==["bind "+name+" "+reg for name,reg in zip(src.PARAMS,abi,strict=True)]
    constants = {op["out"][0]["name"]:op["attrs"]["value"] for op in src.ops(doc) if op["op"]=="const"}
    pairs = []
    for i,line in enumerate(lines):
        if i < (7 if arch=="arm" else 8):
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
    reader = decoder.arm64 if target=="arm" else decoder.amd64
    decoded = list(reader(data))
    assert [op for pos,op in decoded]==[row[0] for row in pairs]
    offsets = [pos for pos,op in decoded]+[len(data)]
    assert offsets[0]==0 and all(a<b for a,b in zip(offsets,offsets[1:]))
    return [(pc,offsets[i+1],op,pairs[i][1],pairs[i][2]) for i,(pc,op) in enumerate(decoded)]


def simulate(target, steps, cell, env):
    regs = dict(zip(REGISTERS[target],cell.words,strict=True))
    regs["xzr"] = src.constant(0)
    writable = {"arm":{"x0","x1","x2","x3","x4","x5","x6","x7","x9"},
                "sysv":{"rax","rsi","rdx","rcx","r8"},
                "win":{"rax","rdx","r8","r9","r10"}}[target]
    flags = None
    for pc,end,op,anchor,line in steps:
        tag = op[0]
        if tag=="ret":
            assert pc==steps[-1][0] and not anchor
            result = regs["x0" if target=="arm" else "rax"]
            assert result.width==1
            return result.lo
        d,b = op[1:3]
        if tag in ("cmp","cmp.i8","cmp.i"):
            a = regs[d]
            other = regs[b] if tag=="cmp" else src.constant(b)
            flags = src.order(a,other,cell.lu)
            if anchor!="-":
                # The relation is specified by the source operation, independently of
                # which condition the subsequent conditional write actually uses.
                rel = {"lower_minus_zero":"eq","upper_minus_zero":"eq","lower_above_half":"gt",
                       "ordered":"le","action_valid":"le","terminal":"ge","upper_valid":"le",
                       "lower_valid":"le"}[anchor]
                assert {"eq":flags==0,"gt":flags>0,"le":flags<=0,"ge":flags>=0}[rel]==env[anchor]
            continue
        assert d in writable
        if tag in ("movz","mov32","mov64"):
            result = src.constant(b)
        else:
            assert flags in (-1,0,1)
            if tag.startswith("cmov."):
                take = {"cmov.e":flags==0,"cmov.b":flags<0,"cmov.a":flags>0,
                        "cmov.ae":flags>=0}[tag]
                result = regs[b] if take else regs[d]
            else:
                take = {"csel.eq":flags==0,"csel.hi":flags>0,"csel.lo":flags<0,
                        "csinc.ls":flags<=0}[tag]
                yes,no = regs[b],regs[op[3]]
                if tag=="csinc.ls":
                    assert no.width==1 and no.lo in (4,6)
                    no = src.constant(no.lo+1)
                result = yes if take else no
        regs[d] = result
        if anchor!="-":
            assert src.order(result,env[anchor],cell.lu)==0, (target,line,anchor)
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
