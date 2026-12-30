# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Test one fixed artifact in a separate native harness. No downloaded code or weight files."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from struct import unpack_from
from subprocess import run
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from cases import stream
from generate import generate, SCHEMA

SOURCE = "fb1ebf6b20c72edef76240dd5058cc603719b0d653cb19fff1688af1e0e720aa"
TOOL = "045dbcb4a3bef1a4e85367004ae15fdf6afcc3400b91387847b849109c761e20"
IMAGE = "22dde01c209fd59a41ec9eca5b2686caba75d10935fcb3dee03ae21177fccedd"
SECOND = "801f1099dc08ff2b0aa14096f44d7746830742720cd109782bf20c1bd176376e"
NAME = "hia_residual85_f64_alpha1_v1"
ENV = {"PATH":"/usr/bin:/bin", "LC_ALL":"C"}


def need(ok, what):
    if not ok:
        raise ValueError(what)


def sha(raw):
    return sha256(raw).hexdigest()


def read(path, identity):
    raw = path.read_bytes()
    need(sha(raw) == identity, path.name)
    return raw


def invoke(*args, data=b"", success=True):
    p = run(args, input=data, capture_output=True, env=ENV, timeout=60)
    need(not p.stderr and (p.returncode==0 if success else p.returncode in (2,3) and not p.stdout),
         (Path(args[0]).name, p.returncode, p.stderr[:260]))
    return p.stdout


def code(path, tmp):
    dest = tmp/"text"
    invoke("objcopy","-O","binary","--only-section=.text",path,dest)
    return dest.read_bytes()


def inspect(path, tmp):
    raw = read(path,IMAGE)
    need(raw[:7]==b"\x7fELF\x02\x01\x01" and unpack_from("<HH",raw,16)==(1,62), "ELF")
    symbols = invoke("nm","-g",path).decode().splitlines()
    need(len(symbols)==1 and symbols[0].split()[1:]==["T",NAME],"public symbol")
    body = code(path,tmp)
    lines = invoke("objdump","--no-show-raw-insn","-d",path).decode().splitlines()
    ops = Counter(m[1] for s in lines if (m:=re.match(r"\s*[0-9a-f]+:\s+(\w+)",s)))
    need(not any("fmadd" in op or "fmsub" in op for op in ops),"unexpected fused operation")
    totals = dict(stmxcsr=5,ldmxcsr=10,mulsd=2,addsd=3)
    need(all(ops[op]==count for op,count in totals.items()),"MXCSR and SSE2 site counts")
    # Assemble two reference sequences for the test only. The object came from HIA.
    for opcode in ("mulsd","addsd"):
        sequence = f""".text
subq $16, %rsp
stmxcsr (%rsp)
movl $0x1f80, 4(%rsp)
ldmxcsr 4(%rsp)
movq %rax, %xmm0
movq %rcx, %xmm1
{opcode} %xmm1, %xmm0
movq %xmm0, %rax
ldmxcsr (%rsp)
addq $16, %rsp
"""
        invoke("as","--64","-o",tmp/"reference.o",data=sequence.encode())
        snippet = code(tmp/"reference.o",tmp)
        need(len(snippet)>0 and body.count(snippet)==totals[opcode],"reference sequence "+opcode)
    return dict(bytes=len(raw), sha256=sha(raw), text=len(body), text_sha256=sha(body),
                static_counts=totals, symbol=NAME, kind="ET_REL"),body


def controls(assembler, source, original):
    header = f"hia-asm.v1 {SCHEMA} ".encode()
    need(source.startswith(header),"research source")
    # Isolate the two primitive encodings using a second label and each choice of opcode.
    simple = header+b"""probe
fn probe(v0:readbuf,v1:mutbuf) -> (u32) effects(read,write,trap) entry(start)
block start(v0:readbuf,v1:mutbuf)
  v2:usize = const() {"value":0}
  v3:u64 = buffer.load.u64.le(v0,v2)
  v4:u64 = f64.bits.mul.rne(v3,v3)
  _ = buffer.store.u64.le(v1,v2,v4)
  v5:u32 = const() {"value":0}
  ret(v5)
end
"""
    mul, add = b"f64.bits.mul.rne", b"f64.bits.add.rne"
    for program, obj in ((source,original),(simple,invoke(assembler,data=simple))):
        changed = invoke(assembler,data=program.replace(mul,add,1))
        need([(a,b) for a,b in zip(obj,changed,strict=True) if a!=b]==[(0x59,0x58)],"opcode edit")
    invalid = {
        "standard_v8":source.replace(SCHEMA.encode(),b"hepta.hia.program.v8",1),
        "standard_v9":source.replace(SCHEMA.encode(),b"hepta.hia.program.v9",1),
        "other_schema":source.replace(b"research.v1",b"research.v2",1),
        "wrong_rounding":simple.replace(b"mul.rne",b"mul.rtz"),
        "bad_operand":simple.replace(b"rne(v3,v3)",b"rne(v3,v2)"),
        "bad_output":simple.replace(b"v4:u64",b"v4:usize"),
        "arity_one":simple.replace(b"rne(v3,v3)",b"rne(v3)"),
        "arity_three":simple.replace(b"rne(v3,v3)",b"rne(v3,v3,v3)"),
        "no_target_name":simple.replace(b"fn probe(",b"fn ("),
        "second_export":source+simple[simple.index(b"fn probe"):],
        "wrong_abi":simple.replace(b"readbuf",b"mutbuf"),
        "missing_store_effect":simple.replace(b"read,write,trap",b"read,trap"),
        "unknown_integer_op":simple.replace(mul,b"int.mul.wrap"),
        "truncated":simple[:-3],
    }
    for name, case in invalid.items():
        p = run([assembler],input=case,capture_output=True,timeout=10,env=ENV)
        need(p.returncode==2 and not p.stdout and not p.stderr,("rejection",name,p.returncode))
    return sorted(invalid)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("root","build","complete","source"):
        parser.add_argument("--"+key,type=lambda s:Path(s).resolve(strict=True),required=True)
    args = parser.parse_args()
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize, "use python3 -IB")
    os.umask(0o077)
    source = read(args.source,SOURCE)
    tool = args.build/"hia-fp64-words"
    obj = args.build/"residual85.o"
    executable = read(tool,TOOL)
    read(args.complete,SECOND)
    program = (args.build/"research.hepta").read_bytes()
    need(generate(args.root)==program,"checked-in HIA source patch")
    need(invoke(args.complete,data=program)==executable,"second build path")
    original = read(obj,IMAGE)
    need(invoke(tool,data=source)==original,"actual object")
    rejected = controls(tool,source,original)
    with TemporaryDirectory(dir=args.build) as folder:
        tmp = Path(folder)
        report,body = inspect(obj,tmp)
        tests,data = stream()
        need(sha(data)=="e8a22443db6efe08ed569fef23497f3d535a616a3827e3b993f5136fd0562178","fixtures")
        binary = tmp/"run"
        invoke("cc","-std=c11","-Wall","-Wextra","-Werror","-msse2","-O2","-ffp-contract=off",
               "-fno-fast-math",HERE/"harness.c",obj,"-lm","-o",binary)
        need(code(binary,tmp).count(body)==1,"linked HIA text")
        observed = invoke(binary,data=data)
        need(observed==f"{len(tests)} {len(tests)*8}\n".encode(),"native harness")
    checks = {k:rc for k,(_,_,rc) in tests}
    rows = sum(unpack_from("<Q",out,16)[0] for _,(_,out,rc) in tests if rc==0)
    result = dict(schema=SCHEMA, candidate_decision="REJECT_FRESH64_REGRESSION",
                  real_worlds_rerun=0, changed_parameters=False, source_sha256=SOURCE,
                  assembler_source=sha(program), assembler=TOOL, artifact=report, cases=checks,
                  cases_stream_sha256=sha(data), source_rejections=rejected, single_opcode_edits=2,
                  output_and_fenv_checks=len(tests)*8, output_rows_per_mode=rows,
                  environments=dict(rounding=["nearest","down","up","zero"],
                                    extra=["gradual, clean flags","FTZ+DAZ, preset sticky flags"]))
    print(json.dumps(result,sort_keys=True,indent=2))


if __name__=="__main__":
    main()
