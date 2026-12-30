"""Rebuild evidence from two pinned research programs and fixed synthetic ABI probes only."""
import json
import os
from pathlib import Path
import random
import re
import struct
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from validate import digest, need, prove, validate_object, validate_steps, z3

FIXTURES=(
    ("experiments/weight/hia_live_admission_gate_20261221_0b80/source/admission_gate.hepta",
     "9ee31c2c1c9125c5104fea04249b54b5df15dbc50117b33bd3a7d4812aa28e13",
     "8338290f0a3c2a6b82f7ae1f1349b5863b6b99de04dbe5c19d42e26620904c8d",
     "243add10a0b9841c1bb1f75a46139c30d0465fce18b0b0341419b1e8e5ae9453"),
    ("experiments/weight/hia_live_scalar_a_20261221_0b80/selector.hepta",
     "b9854aa06387c267f55b202a95b3d403a864e7b004693ff78ddea99f110e5ba8",
     "01d80b9d7de69e4bf3b63c80653a49f28c582ca6d2ec13c8366744274eedb02e",
     "e75f0c0510c6dca1a29de96b5fccb77b3f7a06c5f55edb750aaa180f553587f5"),
)
TOOLS={"frontend":"f9168f18f9f78a233fec648178f4a9d151c4ee6f8a5b52514c19ebab46597078",
       "backend":"e923a4cf2d38b499fae4d7e186940d66882d7358027f44a8ed60b36828898804"}


def run(command, raw, expected=0):
    p=subprocess.run([command],input=raw,capture_output=True,timeout=20,
                     env={"LC_ALL":"C","PATH":"/usr/bin:/bin"})
    need(p.returncode==expected and not p.stderr,f"{command.name} status {p.returncode} {p.stderr[:120]!r}")
    if expected:
        need(p.stdout==b"","failure leaked output")
    return p.stdout


def assembly(n,body="  ret(p0)",name="probe"):
    params=",".join(f"p{i}:u32" for i in range(n))
    return (f"hia-asm.v1 hepta.hia.program.v8 wide_test\nexports({name})\n"
            f"fn {name}({params}) -> (u32) effects() entry(entry)\n"
            f"block entry({params})\n{body}\nend\n").encode()


def fold(n,capacity=0):
    # Any isolated input 1 yields a distinct position-sensitive power modulo 2^32.
    ops=['  prime:u32 = const() {"value":16777619}']
    x="p0"
    for i in range(1,n):
        ops+=[f"  m{i}:u32 = int.mul.wrap({x},prime)",f"  a{i}:u32 = int.add.wrap(m{i},p{i})"]
        x=f"a{i}"
    while n+len(ops)<capacity:
        y=f"x{len(ops)}"
        ops.append(f"  {y}:u32 = int.sub.wrap({x},prime)")
        x=y
    return assembly(n,"\n".join(ops+[f"  ret({x})"]))


def vectors(n):
    yield [0]*n
    for v in [1,2,0x7fffffff,0x80000000,0xffffffff,0x55555555,0xaaaaaaaa]:
        yield [v]*n
    for i in range(n):
        row=[0]*n
        row[i]=1
        yield row
    for phase in (0,1):
        yield [0xffffffff*((i+phase)%2) for i in range(n)]
    yield list(range(n))
    yield list(range(n-1,-1,-1))
    rng=random.Random(791+n)
    for _ in range(64):
        yield [rng.getrandbits(32) for i in range(n)]
    for _ in range(16):
        yield [rng.randrange(4) for i in range(n)]


def compile_caller(name, n):
    types=",".join(["uint32_t"]*n)
    args=",".join(f"x[{i}]" for i in range(n))
    c=f"""
#include <stdint.h>
#include <stdio.h>
extern uint32_t {name}({types});
extern uint32_t dirty(const uint32_t *);
int main(void) {{
    uint32_t x[{n}];
    while (fread(x, sizeof x, 1, stdin)==1) {{
        uint32_t y={name}({args});
        if (y!=dirty(x)) return 41;
        if (fwrite(&y, sizeof y, 1, stdout)!=1) return 42;
    }}
    return ferror(stdin) ? 43 : 0;
}}
"""
    # Deliberately nonzero arbitrary upper bits in all integer argument carriers.
    stack=((max(n-6,0)+1)//2)*16
    lines=[".intel_syntax noprefix",".text",".globl dirty",".type dirty,@function",
           "dirty:","push rbx","mov rbx,rdi",f"sub rsp,{stack}","movabs r10,0xa5a55a5a00000000"]
    for i in range(n):
        lines += [f"mov eax,DWORD PTR [rbx+{4*i}]","or rax,r10"]
        if i<6:
            lines += ["mov "+("rdi","rsi","rdx","rcx","r8","r9")[i]+",rax"]
        else:
            lines += [f"mov QWORD PTR [rsp+{8*(i-6)}],rax"]
    lines += [f"call {name}",f"add rsp,{stack}","pop rbx","ret",".size dirty,.-dirty",
              '.section .note.GNU-stack,"",@progbits']
    Path("caller.c").write_text(c)
    Path("dirty.S").write_text("\n".join(lines)+"\n")
    subprocess.run(["cc","-O2","-std=c11","-fno-lto","-Werror","-Wall","-Wextra","-Wl,-z,noexecstack",
                    "caller.c","dirty.S","target.o","-o","caller"],timeout=20,check=True)


def compare(program,fn,details,probe):
    from hepta.hia_program_runtime import execute_program
    n=len(fn["params"])
    name=fn["name"]
    compile_caller(name,n)
    rows=list(vectors(n))
    stdin=b"".join(struct.pack(f"<{n}I",*row) for row in rows)
    expected=[]
    for row in rows:
        run_status=execute_program(program,name,row)
        need(run_status["status"]=="returned","unexpected VM failure")
        expected.append(run_status["values"][0])
    if probe:
        shift=len(fn["blocks"][0]["ops"])-(2*n-1)
        for row,y in zip(rows,expected,strict=True):
            acc=0
            for x in row:
                acc=(acc*16777619+x)&0xffffffff
            need(y==((acc-shift*16777619)&0xffffffff),"independent rolling sum")
        need(len(set(expected[8:8+n]))==n,"one-hot result collision")
    got=run(Path("caller").resolve(),stdin)
    need(got==struct.pack(f"<{len(rows)}I",*expected),f"{name} native / VM mismatch")
    return dict(name=name,u32_params=n,vectors=len(rows),distinct_returns=len(set(expected)),
                input_sha256=digest(stdin),returned_sha256=digest(got),**details)


def exercise(program,obj,probe=False):
    proof=validate_object(program,obj)
    Path("target.o").write_bytes(obj)
    return [compare(program,fn,detail,probe)
            for fn,detail in zip(program.as_dict()["functions"],proof,strict=True)]


def invalid_step(fn, code):
    try:
        validate_steps(fn,code)
    except ValueError:
        return
    raise ValueError("accepted mutated machine code")


def negatives(cli):
    bad={
        "arity_129":assembly(129),
        "slot_769":fold(128,769),
        "u64_argument":assembly(2).replace(b"p1:u32",b"p1:u64"),
        "missing_exports":assembly(1).replace(b"exports(probe)\n",b""),
        "extra_effect":assembly(1).replace(b"effects()",b"effects(trap)"),
        "reserved_symbol":assembly(1,name="main"),
        "extra_block":assembly(1,"  jump(other,p0)\nblock other(q:u32)\n  ret(q)"),
        "non_wrap_cast":assembly(1,'  w:u64 = int.cast(p0) {"mode":"checked"}\n  ret(p0)'),
        "extra_bytes":assembly(1)+b"invalid\n",
        "unknown_value":assembly(1,"  ret(missing)"),
        "unsupported_op":assembly(1,"  w:u32 = bit.neg(p0)\n  ret(w)"),
        "schema":assembly(1).replace(b"program.v8",b"program.v9"),
    }
    refused={}
    for kind,raw in bad.items():
        p=subprocess.run([cli],input=raw,capture_output=True,timeout=15)
        need(p.returncode in (2,3) and not p.stdout and not p.stderr,f"refusal {kind}")
        refused[kind]=p.returncode
    return refused

def qualify(h,runtime,release,kit):
    sys.path.insert(0,str(h))
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_safe_core_elf import _ELF
    control=kit/"control"
    kit=kit/"bin"
    cli=kit/"hia-wide"
    old=(control/"original").read_bytes()
    large=(control/"expanded").read_bytes()
    need(digest(old)=="da0ec26c1e41ae96a550ac1db18a1d9e0aa8e43ecaefb949bcd1ddea6ec90e2c","original guard")
    need(digest(large)=="4ef57177e998334c51c1287415cc8be680f4ca0453e052344aae006eb99363df","large guard")
    need(old[542:]==large[542:],"guard body differs")
    need(cli.read_bytes()==(HERE/"hia-wide").read_bytes(),"CLI bytes")
    for cmd,expected in TOOLS.items():
        need(digest((kit/cmd).read_bytes())==expected,cmd)
    frozen=digest(release.read_bytes())
    need(frozen=="e4ff3f3972a052a4e970d83ae7d7e51a434264fa495b41531f80c828bcc5b1c9","release digest")
    report=dict(schema="hepta.hia.experiment.wide-scalar.v1",target="x86_64-linux-gnu",
                z3=z3.get_version_string(),commands=TOOLS,self_sha256=frozen,fixtures=[],probes=[],
                guard_body_sha256=digest(old[542:]))
    for rel,source,core,pinned in FIXTURES:
        raw=(runtime/rel).read_bytes()
        need(digest(raw)==source,rel)
        program=assemble_program(raw)
        need(program.sha256==core,"Core digest")
        run(release,raw,2)
        native=run(kit/"frontend",raw)
        need(json.loads(native)==program.as_dict(),"native JSON Core disagrees")
        baseline=3 if rel==FIXTURES[0][0] else 0
        need(run(control/"original",native,baseline)==b"","original guard")
        need(run(control/"expanded",native)==b"","expanded guard")
        obj=run(cli,raw)
        need(digest(obj)==pinned,"object drift")
        v2=raw.replace(b"hia-asm.v1",b"hia-asm.v2",1)
        v2=re.sub(rb'const\(\) \{"value":([0-9]+)\}',rb'const \1',v2)
        need(assemble_program(v2).canonical_bytes==program.canonical_bytes,"v2 Core differs")
        need(run(kit/"frontend",v2)==native and run(cli,v2)==obj,"native spelling dependence")
        results=exercise(program,obj)
        report["fixtures"].append(dict(path=rel,source_sha256=source,v2_sha256=digest(v2),
          canonical_core_sha256=core,native_core_sha256=digest(native),self_status=2,
          object_sha256=pinned,object_bytes=len(obj),functions=results,
          original_guard_status=baseline,expanded_guard_status=0))
    report["fixture_step_lemmas"]=prove.cache_info().currsize
    report["rejections"]=negatives(cli)
    for n in [1,6,7,16,17,18,108,128]:
        source=assembly(n)
        expected=0 if n<=16 else 2
        run(release,source,expected)
        need(run(control/"original",run(kit/"frontend",source))==b"","narrow guard on probe")
        need(run(cli,source).startswith(b"\x7fELF"),"profile probe")
        raw=fold(n,768 if n==128 else 0)
        program=assemble_program(raw)
        obj=run(cli,raw)
        item,=exercise(program,obj,True)
        item["self_status_identity"]=expected
        item["object_sha256"]=digest(obj)
        report["probes"].append(item)
        if n==128:
            fn,=program.as_dict()["functions"]
            text=_ELF(obj,1).section(".text")["data"]
            def mutate(marker,replacement):
                start=text.index(bytes.fromhex(marker))
                raw=bytes.fromhex(replacement)
                invalid_step(fn,text[:start]+raw+text[start+len(raw):])
            mutate("8b842408180000","8b842410180000")
            mutate("4801c8","4829c8")
            mutate("4889842400000000","4889842408000000")
            invalid_step(fn,text+b"\x90")
            invalid_step(fn,text[:-1])
    report["static_mutations_rejected"]=["stack_argument","wrong_arithmetic","slot_alias","trailing","missing_ret"]
    return report


if __name__=="__main__":
    if len(sys.argv)!=5:
        raise SystemExit("qualify.py HEPTA RUNTIME FROZEN_HIA_SELF KIT")
    inputs=[Path(x).resolve() for x in sys.argv[1:]]
    work=Path.cwd()
    with tempfile.TemporaryDirectory(dir=work) as temp:
        os.chdir(temp)
        os.environ.update(TMPDIR=temp,PATH="/usr/bin:/bin",LC_ALL="C")
        try:
            result=qualify(*inputs)
        finally:
            os.chdir(work)
    print(json.dumps(result,indent=2,sort_keys=True))
