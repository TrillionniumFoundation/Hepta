# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Rebuild and verify only the fixed Win64 register-plan fixtures."""
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import z3
import coff
import frame_model
import negative
from fixtures import digest,fixtures,framed,need,oracle,parts,pinned
from harness import native


def run(argv,data=b"",status=0):
    env={"LC_ALL":"C","PATH":"/usr/bin:/bin","TMPDIR":str(Path.cwd())}
    r=subprocess.run(argv,input=data,capture_output=True,env=env,timeout=60)
    if r.returncode!=status:
        raise ValueError(f"{argv[0]} returned {r.returncode}, expected {status}: {r.stderr[:500]!r}")
    return r.stdout


def baseline(reg,seed):
    need(digest(seed.read_bytes()) in {
        "e4ff3f3972a052a4e970d83ae7d7e51a434264fa495b41531f80c828bcc5b1c9",
        "4cc7618f19d810c6c7693d06bf2044a23f905d463a0c622206fc073f0f5883d2",
        "157b4221e22b411d0df81b7f4ab3eddfadf8fad10c9379257bdabfd001b5493e",
    },"unregistered HIA seed")
    source=pinned(reg/"assemble.hepta","3f4a8bbb7cb9a33b822d9cc68e1f11ee0fdc4e42d786db82026fe5b461434d39")
    elf=run([seed],source)
    need(digest(elf)=="35184be981f40b2e82d543fea90045cfcaec00928233817bf3504af07cbf7040","SysV emitter")
    Path("hia-reg").write_bytes(elf)
    Path("hia-reg").chmod(0o500)
    return digest(elf)


def clang(src,out,*options):
    run(["clang-21","--target=x86_64-pc-windows-msvc",*options,"-c",src,"-o",out])


def compare(name,n,ops,index,obj):
    frame=framed(ops)
    text=coff.inspect(obj,name,frame)
    Path("oracle.S").write_bytes(oracle(name,n,ops))
    clang("oracle.S","oracle.obj")
    ref=coff.contents(Path("oracle.obj").read_bytes())
    for section,value in coff.contents(obj).items():
        need(ref[section][0]==value[0],"Clang section "+name+" "+section)
    file=Path(f"f{index}.obj")
    file.write_bytes(obj)
    info=run(["llvm-readobj-21","--unwind","--relocations","--symbols",file]).decode()
    need("Format: COFF-x86-64" in info and "Name: "+name+"\n" in info,"LLVM object name")
    need(info.count("IMAGE_REL_AMD64_ADDR32NB")==3*int(frame)
         and info.count("RuntimeFunction {")==int(frame),"LLVM relocations and unwind")
    if frame:
        for label in ("PrologSize: 6","ALLOC_SMALL size=8","PUSH_NONVOL reg=RSI","PUSH_NONVOL reg=RDI"):
            need(label in info,label)
    return text


def link(functions):
    Path("caller.c").write_text(
        "typedef unsigned int u32;\n"
        "extern u32 weighted_fold(u32,u32,u32,u32,u32,u32);\n"
        "u32 probe_caller(const u32 *a){return weighted_fold(a[0],a[1],a[2],a[3],a[4],a[5])^0x12345678u;}\n")
    clang("caller.c","caller.obj","-ffreestanding","-O2","-fno-stack-protector","-funwind-tables")
    call=coff.probe(Path("caller.obj").read_bytes())
    Path("caller.bin").write_bytes(call)
    info=run(["llvm-objdump-21","-dr","--x86-asm-syntax=intel","caller.obj"]).decode()
    for token in ("[rsp + 0x20]","[rsp + 0x28]","IMAGE_REL_AMD64_REL32","weighted_fold"):
        need(token in info,"C call site "+token)
    run(["lld-link-21","/dll","/noentry","/nodefaultlib","/machine:x64","/timestamp:0","/opt:noicf",
         "/out:suite.dll","/export:probe_caller",*["/export:"+name for name in functions],
         *[f"f{i}.obj" for i in range(len(functions))],"caller.obj"])
    image=Path("suite.dll").read_bytes()
    stats=coff.pe(image,functions)
    info=run(["llvm-readobj-21","--coff-exports","--unwind","suite.dll"]).decode()
    need(info.count("RuntimeFunction {")==stats["runtime_functions"]
         and info.count("Export {")==stats["exports"],"PE LLVM readback")
    return image,dict(stats,dll_sha256=digest(image),caller_text_sha256=digest(call))


def verify(root,asm,seed):
    reg=root/"experiments/hia_register_x64"
    pinned(reg/"register_check.py","17ffdd6bac96b93e632b3a12e0daa7a3a3fb6cb59d256cc327a11460d6c1b8a8")
    sys.path.insert(0,str(reg))
    import register_check as checker
    src=pinned(HERE/"assemble.hepta","6dd15f0b0a3d465923af9c6e198b0b64fa907db918430ec0b58de7166782bfca")
    compiled=pinned(asm,"0299a466736c4cad33586be23b7999467d24c63bdc210c24da1026bf28d8b963")
    sysv_id=baseline(reg,seed)
    need(run([seed],src)==compiled,"v1 rebuild")
    alternate=src.replace(b"hia-asm.v1",b"hia-asm.v2",1)
    need(alternate!=src and run([seed],alternate)==compiled,"v2 header rebuild")
    need(run([sys.executable,"-IB",HERE/"author.py",root])==src,"regenerate HIA")
    report={"format":"hia-win64-coff-check.v1","windows_os_run":False,
            "alternate_v2_header_sha256":digest(alternate),"source_sha256":digest(src),"compiler_sha256":digest(compiled),"sysv_compiler_sha256":sysv_id,
            "tools":{cmd:run([cmd,"--version"]).decode().splitlines()[0]
                     for cmd in ("clang-21","gcc","lld-link-21","llvm-objdump-21","llvm-readobj-21")}}
    report["tools"]["z3"]=z3.get_version_string()
    cases,functions,objects=[],{},[]
    for index,raw in enumerate(fixtures(reg)):
        name,n,ops=parts(raw)
        need(name not in functions,"duplicate")
        obj=run([asm],raw)
        need(obj==run([asm],raw),"determinism")
        sysv=run(["./hia-reg"],raw)
        frame=framed(ops)
        text=compare(name,n,ops,index,obj)
        coff.prove(checker,sysv,text,name,n,frame,ops)
        unwind=coff.contents(obj)[".xdata"][0] if frame else b""
        frame_model.prove(text,n,frame,unwind)
        cases.append((name,n,ops,text))
        functions[name]=(text,frame)
        objects.append(dict(symbol=name,arity=n,framed=frame,operations=len(ops),
                            plan_sha256=digest(raw),text_bytes=len(text),text_sha256=digest(text),
                            coff_bytes=len(obj),coff_sha256=digest(obj),sysv_elf_sha256=digest(sysv)))
        if name=="weighted_fold":
            weighted=(sysv,obj,ops)
    image,report["link"]=link(functions)
    report["rejected_plans"]=negative.plans(run,asm)
    report["rejected_mutations"]=negative.controls(checker,*weighted,image,functions)
    report["fixed_calls"]=native(run,cases)
    report.update(objects=objects,clang_matched=len(cases),z3_return_mismatches_unsat=len(cases),
                  z3_stack_mismatches_unsat=len(cases))
    return report


if __name__=="__main__":
    need(len(sys.argv)==4,"usage: python -IB verify.py HEPTA HIA_WIN64 SEED")
    need(platform.system()=="Linux" and platform.machine()=="x86_64","Linux x86-64 required")
    paths=[Path(x).resolve(strict=True) for x in sys.argv[1:]]
    cwd=Path.cwd()
    with TemporaryDirectory(dir=cwd) as tmp:
        try:
            os.chdir(tmp)
            result=verify(*paths)
        finally:
            os.chdir(cwd)
    print(json.dumps(result,indent=2,sort_keys=True))
