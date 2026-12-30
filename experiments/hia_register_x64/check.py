# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Differential assembly, all register pairs, bit-vector checks, and format controls."""
from pathlib import Path
from hashlib import sha256
from subprocess import run,PIPE
import sys
import argparse
import json
import tempfile
import z3 as z

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from register_check import decode,inspect,require

MAPPING = ("eax","edi","esi","edx","ecx","r8d","r9d","r10d","r11d")
OP = dict(mov="mov", add="add",sub="sub",mul="imul",xor="xor",ior="or",cmp="cmp",
          clt="cmovb",cge="cmovae",ceq="cmove",cne="cmovne",cle="cmovbe",cgt="cmova")
OP["and"] = "and"
PRED = dict(clt=z.ULT,cge=z.UGE,ceq=lambda a,b:a==b,cne=lambda a,b:a!=b,cle=z.ULE,cgt=z.UGT)
SEED = "35184be981f40b2e82d543fea90045cfcaec00928233817bf3504af07cbf7040"


def digest(x):
    return sha256(x).hexdigest()


def launch(path, data, valid):
    result = run([path],input=data,capture_output=True,timeout=6,env={"PATH":"","LC_ALL":"C"})
    require(not result.stderr and result.returncode==(0 if valid else 2) and
            bool(result.stdout)==valid,("assembler",data[:40],result.returncode,len(result.stdout)))
    return result.stdout


def gas(text, work):
    lines = [".intel_syntax noprefix",".text"]
    for inst in text.splitlines()[1:]:
        fields = inst.split()
        op = fields[0]
        if op == "ret":
            lines.append("ret")
            continue
        dst = MAPPING[int(fields[1][1:])]
        if op=="lit":
            lines.append("mov "+dst+",0x"+fields[-1])
        elif op=="inv":
            lines.append("not "+dst)
        else:
            lines.append(OP[op]+" "+dst+","+MAPPING[int(fields[2][1:])])
    run(["as","--64","-o",work/"obj"],input=("\n".join(lines)+"\n").encode(),check=True,timeout=6)
    run(["objcopy","--only-section=.text","-O","binary",work/"obj",work/"text"],check=True,timeout=6)
    return (work/"text").read_bytes()


def all_pairs():
    prefix = ["mov r0 r1","mov r7 r3","mov r8 r5"]
    for op in OP:
        body = list(prefix)
        for i in range(9):
            for j in range(9):
                if op in PRED:
                    body.append("cmp r2 r4")
                body.append(f"{op} r{i} r{j}")
            if len(body) >= 87:
                yield body
                body = list(prefix)
        if len(body)>len(prefix):
            yield body
    yield [f"lit r{i} {i*0x1fffffff:08x}" for i in range(9)] + [f"inv r{i}" for i in range(9)]
    yield ["mov r0 r1"]+["inv r0"]*127


def formulas(words):
    w = [z.Extract(31,0,t) for t in words]
    yield ["lit r0 ffffffff","add r1 r2","cge r0 r1"],z.If(z.ULT(w[0]+w[1],w[0]),-1,w[0]+w[1])
    yield ["mov r0 r6","mul r0 r5","add r0 r4","sub r0 r3","ior r0 r2","and r0 r1","inv r0"], (
        ~(((w[5]*w[4]+w[3]-w[2])|w[1])&w[0]))
    yield ["mov r8 r6","xor r8 r2","mov r0 r8"],w[5]^w[1]
    for i in range(6):
        for j in range(6):
            for op,fn in PRED.items():
                yield ["mov r7 r3", "mov r8 r4",f"cmp r{i+1} r{j+1}",f"{op} r7 r8",
                       "mov r0 r7"],z.If(fn(w[i],w[j]),w[3],w[2])


def format_cases():
    header = "HIAREG01 2 sum\n"
    mov = "mov r0 r1\n"
    for start in ("","HIAREG01 0 sum\n","HIAREG01 7 sum\n","HIAREG01 1 2sum\n",
                  "HIAREG01 1 \n","HIAREG01 1 "+"a"*64+"\n","HIAREG01 1 a-b\n"):
        yield start+mov+"ret\n"
    for body in ("ret\n",mov,mov+"ret",mov+"ret\n\n",mov+"ret\n"+mov,mov+"inv r1\n"*128+"ret\n",
                 "lit r0 0000000\nret\n","lit r0 0000000g\nret\n","mov r0 r3\nret\n",
                 "add r0 r1\nret\n","mov r0 r9\nret\n",mov+"clt r0 r1\nret\n",
                 mov+"add r1 r2\nceq r0 r2\nret\n",mov+"cmp r0 r2\nand r1 r2\nclt r0 r1\nret\n",
                 "xyz r1 r2\nret\n","inv r0\nret\n","inv r1\nret\n",mov+" "*4096):
        yield header+body


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("assembler",type=Path)
    args=p.parse_args()
    exe=args.assembler.resolve(strict=True)
    require(digest(exe.read_bytes())==SEED,"seed")
    words = [z.BitVec("arg"+str(i),64) for i in range(6)]
    reference, proofs, rejected, series = 0, 0, 0, sha256()
    with tempfile.TemporaryDirectory() as temp:
        def assemble(body,arity=6,symbol="example"):
            nonlocal reference
            source = "\n".join([f"HIAREG01 {arity} {symbol}", *body,"ret",""])
            obj = launch(exe,source.encode(),True)
            code = gas(source,Path(temp))
            require(inspect(obj,symbol)==code,"different x86 instructions")
            series.update(obj)
            reference += 1
            return decode(obj,symbol,words[:arity])[0]
        for body in all_pairs():
            assemble(body)
        for i in range(1,7):
            assemble([f"mov r0 r{i}"],i,"T"+"x"*62)
        for body, expected in formulas(words):
            value = assemble(body)
            solver = z.SolverFor("QF_BV")
            solver.set(timeout=5000)
            solver.add(value!=z.ZeroExt(32,expected))
            require(solver.check()==z.unsat,"return value")
            proofs += 1
        for text in format_cases():
            launch(exe,text.encode(),False)
            rejected += 1
    example = launch(exe,(HERE/"saturate.reg").read_bytes(),True)
    require(digest(example)=="9026ca9401e045c99ee3cf7766713af5aa41fd0e0f490840ebff1a93f27743dc","object")
    actual, stats = decode(example,"flow_saturate",words[:2])
    a,b = [z.Extract(31,0,w) for w in words[:2]]
    expected = z.If(z.ULT(a+b,a),z.BitVecVal(0xffffffff,32),a+b)
    solver = z.SolverFor("QF_BV")
    solver.set(timeout=5000)
    solver.add(actual != z.ZeroExt(32,expected))
    require(solver.check()==z.unsat,"saturation result")
    print(json.dumps(dict(assembler=SEED, source=digest((HERE/"assemble.hepta").read_bytes()),
                          binary_register_pairs=len(OP)*81, gas_comparisons=reference,
                          object_stream_sha256=series.hexdigest(), return_equalities=proofs+1,
                          rejected_formats=rejected,saturation=dict(object_sha256=digest(example),
                          **stats),solver=z.get_version_string()),indent=2,sort_keys=True))


if __name__=="__main__":
    main()
