"""Independent GNU disassembly and quantifier-free bit-vector replay of held samples."""
import collections
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

import z3

BASE = Path(sys.argv[1]).resolve()
PLAN = "071e54d7ef444f23edbaa00f83f4332a687bff26651900287208cdcc104d845f"
IDENTITY = "2a14dc66d995e0d8c352c23cc60d7cae643d81a4e7cdc24654136954988894c0"
FILES = {
    "scalar-general/campaign.json": "03e60ac1a8361910850557dbbcacb89f98438e2769e1b5fb7e9d2dac91b901be",
    "scalar-fallback/fallback.json": "102ac8db48045565d0b8512f4b9600ae3a743f296c4cbe9c72762dfcd27b699f",
}
ABI = ("rdi", "rsi", "rdx", "rcx", "r8", "r9")
VALID = (*ABI, "rax", "r10", "r11")
WIDE = dict(zip(("edi","esi","edx","ecx","r8d","r9d","eax","r10d","r11d"),VALID,strict=True))
ROOT = "/functions/0/blocks/0/"
CONTROL = {"PATH":"/usr/bin:/bin","LC_ALL":"C","LANG":"C"}


def sha(data):
    return sha256(data).hexdigest()


def canon(data):
    return json.dumps(data,sort_keys=True,separators=(",",":"),allow_nan=False).encode()


def objdump(*opts):
    return subprocess.check_output(["/usr/bin/objdump",*opts],env=CONTROL,
                                   text=True,encoding="ascii",timeout=15)


def disassemble(blob, scratch, entry):
    file = scratch/"image.bin"
    with file.open("xb") as f:
        f.write(blob)
    try:
        if entry is None:
            raw = objdump("-D","-b","binary","-m","i386:x86-64","-Mintel","--insn-width=16",file)
            offset, size = 0,len(blob)
        else:
            raw = objdump("-h","-t","-r","-d","-Mintel","--insn-width=16",file)
            assert "file format elf64-x86-64" in raw and "RELOCATION RECORDS" not in raw
            section, = re.findall(r"^\s*\d+\s+\.text\s+([\da-f]+)\s+0+\s+0+\s+([\da-f]+)\s",raw,re.M)
            size, offset = (int(x,16) for x in section)
            assert 1 <= size <= 644 and offset == 64 and offset+size <= len(blob) <= 1424
            sym, = re.findall(r"^0+ g\s+F \.text\s+([\da-f]+) "+re.escape(entry)+r"$",raw,re.M)
            assert int(sym,16)==size
    finally:
        file.unlink()
    rows=[]
    pos=0
    for line in raw.splitlines():
        if not re.match(r"^\s*[0-9a-f]+:\s",line):
            continue
        addr, encoding, text = line.split("\t")
        insn = bytes.fromhex(encoding)
        end = pos+len(insn)
        assert int(addr[:-1],16)==pos and insn and blob[offset+pos:offset+end]==insn
        token, *rest = text.split()
        assert len(rest)<=1
        args = rest[0].split(",") if rest else []
        rows.append(dict(mnemonic=token,args=args,text=[pos,end],file=[offset+pos,offset+end],
                         sha256=sha(insn)))
        pos=end
    assert rows and pos==size
    return rows,blob[offset:offset+size]


def source_model(source, symbol):
    # Parse the fixtures' actual text, independently of the assembler, Core object or plan.
    data=source.encode("ascii")
    assert data.endswith(b"\n") and b"\r" not in data
    lines=source.splitlines()
    assert re.fullmatch(r"hia-asm\.v2 hepta\.hia\.program\.v[89] "+re.escape(symbol),lines[0])
    header=re.fullmatch(r"fn "+re.escape(symbol)+r"\((\w+:u64(?:,\w+:u64){0,5})\) -> \(u64\) effects\(\) entry\(entry\)",lines[1])
    assert header and lines[2]=="block entry(*)" and lines[-1]=="end"
    inputs = [p[:-4] for p in header[1].split(",")]
    assert len(inputs)==len(set(inputs))
    symbols=[z3.BitVec(f"arg{i}",64) for i in range(len(inputs))]
    env=dict(zip(inputs,symbols,strict=True))
    nodes={}
    spans={}
    assert len(lines[3:-2])<=64
    for i,line in enumerate(lines[3:-1],3):
        start=sum(len(x)+1 for x in lines[:i])+2
        expected=dict(line=i+1,end_line=i+1,column=3,end_column=len(line)+1,
                      byte_start=start,byte_end=start+len(line)-2)
        if i==len(lines)-2:
            result,=re.fullmatch(r"  ret\((\w+)\)",line).groups()
            spans[ROOT+"term"]=expected
            break
        key=ROOT+"ops/"+str(i-3)
        spans[key]=expected
        name,expr = re.fullmatch(r"  (\w+):u64 = (.+)",line).groups()
        assert name not in env
        if expr.startswith("const "):
            n=int(re.fullmatch("const ([0-9]+)",expr)[1])
            assert 0<=n<1<<64
            env[name]=z3.BitVecVal(n,64)
            nodes[name]=("const",n,key)
        else:
            op,lhs,rhs=re.fullmatch(r"int\.(add|mul|sub)\.wrap\((\w+),(\w+)\)",expr).groups()
            x,y=env[lhs],env[rhs]
            env[name]={"add":x+y,"sub":x-y,"mul":x*y}[op]
            nodes[name]=(op,(lhs,rhs),key)
    return env[result],symbols,inputs,nodes,result,spans


def native_model(rows, symbols):
    regs=dict(zip(ABI,symbols))
    for index,row in enumerate(rows):
        op,args=row["mnemonic"],row["args"]
        if op=="ret":
            assert args==[] and index==len(rows)-1
            return regs["rax"]
        assert op in {"mov","movabs","add","sub","imul"}
        dst,src=args
        assert dst in VALID or dst in WIDE
        if src.startswith("0x"):
            immediate=int(src,16)
            assert 0<=immediate<1<<64
            if dst in WIDE:
                assert op=="mov" and immediate<1<<32
                operand=z3.ZeroExt(32,z3.BitVecVal(immediate,32))
            else:
                assert op in ("movabs","add","sub")
                operand=z3.BitVecVal(immediate,64)
        else:
            assert src in regs and dst in VALID and op!="movabs"
            operand=regs[src]
        if op in ("mov","movabs"):
            regs[WIDE.get(dst,dst)]=operand
        elif op=="add":
            regs[dst]=regs[dst]+operand
        elif op=="sub":
            regs[dst]=regs[dst]-operand
        else:
            # Signed and unsigned products have identical low 64 bits.
            regs[dst]=regs[dst]*operand
    raise ValueError("ret absent")


def query(source,result,symbols,want_sat=False):
    q=z3.SolverFor("QF_BV")
    q.set(timeout=20000)
    q.add(result!=source)
    status=q.check()
    if not want_sat:
        assert status==z3.unsat, str(status)
        return "unsat"
    assert status==z3.sat
    model=q.model()
    return {"status":"sat", "args":[model.eval(s,model_completion=True).as_long() for s in symbols],
            "expected":model.eval(source).as_long(),"actual":model.eval(result).as_long()}


def verify_mapping(rows,locations,plan,inputs,nodes,result,spans):
    # Walk the explicit plan in the caller-supplied order against objdump output.
    # Track the symbol currently in each volatile register, including copies.
    regs=dict(zip(ABI,inputs))
    literals={}
    seen=set()
    pairs=iter(zip(rows,locations,strict=True))

    def source(path):
        return dict(**spans[path],path=path,kind="terminator" if path.endswith("/term") else "instruction",
                    function=plan["function"],block="entry")

    def consume(op,role,path,extra=()):
        ins,record=next(pairs)
        assert ins["mnemonic"]==op
        assert record == dict(text=ins["text"],file=ins["file"],sha256=ins["sha256"],
                            role=role,source=source(path),additional_sources=[source(k) for k in extra])
        return ins["args"],ins["text"][1]-ins["text"][0]

    for step in plan["steps"]:
        name,dst,form=step["value"],step["target"],step["form"]
        op,args,path=nodes[name]
        assert name not in seen
        seen.add(name)
        if op=="const":
            assert not step["swap"]
            if form=="literal":
                assert dst is None
                literals[name]=args
                continue
            assert form in {"mov32","mov64"}
            (d,k),size=consume("mov" if form=="mov32" else "movabs",form,path)
            assert dst in VALID and int(k,16)==args
            if form=="mov32":
                assert WIDE[d]==dst and args<1<<32 and size in (5,6)
            else:
                assert d==dst and size==10
        else:
            assert not step["swap"] or op in ("add","mul")
            x,y=args[::-1] if step["swap"] else args
            if regs.get(dst)!=x:
                (d,src),size=consume("mov","copy",path)
                assert dst==d and regs[src]==x and size==3
                regs[d]=x
            assert regs[dst]==x
            if form=="reg":
                op="imul" if op=="mul" else op
                (d,src),size=consume(op,op,path)
                assert dst==d and regs[src]==y and size==(4 if op=="imul" else 3)
            else:
                assert form in {"imm8","imm32"} and op in ("add","sub") and y in literals
                (d,k),size=consume(op,op+"."+form,path,[nodes[y][-1]])
                assert d==dst and int(k,16)==literals[y] and size=={"imm8":4,"imm32":7}[form]
        regs[dst]=name
    assert seen==nodes.keys() and regs[plan["return_from"]]==result
    if plan["return_from"]!="rax":
        args,size=consume("mov","return_copy",ROOT+"term")
        assert args==["rax",plan["return_from"]] and size==3
    assert consume("ret","ret",ROOT+"term")==([],1) and next(pairs,None) is None


def read_cases():
    samples=[]
    for f,pin in FILES.items():
        raw=(BASE/f).read_bytes()
        assert sha(raw)==pin
        samples.extend(json.loads(raw)["cases"])
    assert len(samples)==96
    return samples


def check():
    capture=json.load(sys.stdin)
    assert (capture["plan"],capture["identity"],capture["files"])==(PLAN,IDENTITY,FILES)
    assert capture["hepta"]=="9628db1b819d5b7c1d2ea5fdb2836c347795802a"
    cases=read_cases()
    results=[]
    opcodes=collections.Counter()
    roles=collections.Counter()
    controls=capture["controls"]
    with tempfile.TemporaryDirectory(dir=Path.cwd()) as private:
        scratch=Path(private)
        for index,(case,receipt) in enumerate(zip(cases,capture["receipts"],strict=True)):
            src,plan,blob=case["source"],case["plan"],bytes.fromhex(case["object_hex"])
            assert sha(src.encode())==case.get("source_sha256",case.get("selected_source_sha256"))==receipt["source_sha256"]
            assert receipt["target"]=="x86_64-unknown-linux-gnu" and receipt["symbol"]==plan["function"]
            assert receipt["core_sha256"]==plan["core_sha256"] and receipt["plan_sha256"]==sha(canon(plan))
            assert receipt["object_sha256"]==sha(blob) and receipt["object_bytes"]==len(blob)
            assert receipt["controller_core_sha256"]=="6da116ee379b9bcdf7c5fed48a0ab87b90eb50ff247c9d0e5d21c91bfef0e1d1"
            assert 0<receipt["controller_vm_steps"]<=500000
            assert all(receipt[k] is False for k in ("adopted","executed","linked","whole_machine_proved"))
            assert receipt["identity"]["expression_equal"] and receipt["identity"]["decoded_boundaries_equal"]
            rows,text=disassemble(blob,scratch,plan["function"])
            assert len(text)==receipt["text_bytes"] and sha(text)==receipt["text_sha256"]
            srcval,symbols,inputs,nodes,result,spans=source_model(src,plan["function"])
            dstval=native_model(rows,symbols)
            verify_mapping(rows,receipt["locations"],plan,inputs,nodes,result,spans)
            answer=query(srcval,dstval,symbols)
            opcodes.update(ins["mnemonic"] for ins in rows)
            roles.update(l["role"] for l in receipt["locations"])
            results.append(dict(core=receipt["core_sha256"],plan=receipt["plan_sha256"],
                                object=receipt["object_sha256"],instructions=len(rows),text_bytes=len(text),
                                receipt=sha(canon(receipt)),degree=receipt["identity"]["degree"]))
            if index==0:
                corrupted=bytes.fromhex(controls["altered"])
                assert corrupted==text[:5]+b"\x29"+text[6:]
                wrong,_=disassemble(corrupted,scratch,None)
                witness=query(srcval,native_model(wrong,symbols),symbols,True)
                x,gain,bias,charge=witness["args"]
                assert (x*gain+bias-charge)%(1<<64)==witness["expected"]
                assert (x*gain-bias-charge)%(1<<64)==witness["actual"]!=witness["expected"]
            assert answer=="unsat"
        probes={}
        for label,fixture in controls.pop("probes").items():
            value=fixture["verdict"]
            if label in ("degree128","terms561","pairs100980"):
                assert value=="E_IDENTITY_UNESTABLISHED"
            else:
                assert label in ("degree64","terms153","pairs96390") and value=="identity established"
            blob=bytes.fromhex(fixture["object_hex"])
            rows,text=disassemble(blob,scratch,label)
            srcval,symbols,*_=source_model(fixture["source"],label)
            dstval=native_model(rows,symbols)
            verdict=query(srcval,dstval,symbols)
            probes[label]={"identity_check":value,"z3_counterexample":verdict,
                           "source_sha256":sha(fixture["source"].encode()),"plan_sha256":sha(canon(fixture["plan"])),
                           "object_sha256":sha(blob),"text_sha256":sha(text),"text_bytes":len(text),
                           "vm_steps":fixture["vm_steps"]}
        assert len(probes)==6
        coverage={"distinct_"+key:len({r[key] for r in results}) for key in ("core","plan","object")}
        summary=dict(coverage,entries=len(results),instructions=sum(opcodes.values()),
                     text_bytes=sum(r["text_bytes"] for r in results),mnemonics=dict(opcodes),
                     roles=dict(roles),z3_unsigned_low64_counterexample_unsat=len(results),
                     max_valid_polynomial_degree=max(r["degree"] for r in results),
                     vm_min_steps=min(r["controller_vm_steps"] for r in capture["receipts"]),
                     vm_max_steps=max(r["controller_vm_steps"] for r in capture["receipts"]),
                     negative_count=len(controls["negative"]))
    return dict(schema="hia.plan-identity-review.v1",hepta=capture["hepta"],identity=IDENTITY,service=PLAN,
                objdump=objdump("--version").splitlines()[0],z3=z3.get_version_string(),
                files=FILES,summary=summary,plans=results,controls=controls,boundary_pairs=probes,
                altered_counterexample=witness,executed=False,linked=False,whole_isa_proved=False)


if __name__=="__main__":
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        raise SystemExit("Run with -I -B")
    os.umask(0o077)
    print(json.dumps(check(),indent=2,sort_keys=True))
