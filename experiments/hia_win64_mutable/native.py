# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Run ONLY the already matched fixed COFF .text bytes under Linux/x86-64."""
from pathlib import Path
from objects import digest,need


def guarded(index,name,n):
    """Linux/SysV helper invokes a real Win64 body with nonzero high halves."""
    save=("rbx","rbp","r12","r13","r14","r15")
    nonvolatile=("rbx","rbp","rdi","rsi","r12","r13","r14")
    s=[f".globl dirty_{index}",f"dirty_{index}:"]
    bad=f".Lbad_{index}"
    done=f".Ldone_{index}"
    # Six pushes plus 88 bytes convert entry (8 mod 16) to call (0 mod 16).
    s.extend("push "+r for r in save)
    s+=["sub rsp,88","mov r15,rsp","mov [rsp+32],r8d","mov [rsp+40],r9d",
        "mov r8,rdx","mov r9,rcx","mov rcx,rdi","mov rdx,rsi"]
    # Home [0,32) and guards [48,88). This particular emitter leaves both untouched.
    guards={i:0xa123456782130000+i for i in range(0,88,8) if i<32 or i>=48}
    for off,tag in guards.items():
        s+=[f"movabs r10,{tag:#x}",f"mov QWORD PTR [rsp+{off}],r10"]
    for i in range(n):
        s.append(f"mov DWORD PTR [rsp+{36+i*8}],{0x93e60000+i:#x}")
    tags={r:0xfedcba9876543000+i for i,r in enumerate(nonvolatile)}
    for r,value in tags.items():
        s.append(f"movabs {r},{value:#x}")
    # Each XMM has a distinct pattern repeated on all four 32-bit lanes.
    for i in range(6,16):
        s+=[f"mov r10d,{0x98764000+i:#x}",f"movd xmm{i},r10d",f"pshufd xmm{i},xmm{i},0"]
    s+=["test rsp,15",f"jne {bad}",f"call {name}","cmp r15,rsp",f"jne {bad}"]
    for r,value in tags.items():
        s+=[f"movabs r10,{value:#x}",f"cmp {r},r10",f"jne {bad}"]
    for i in range(6,16):
        s+=[f"mov r10d,{0x98764000+i:#x}","movd xmm0,r10d","pshufd xmm0,xmm0,0",
            f"pcmpeqb xmm0,xmm{i}","pmovmskb r10d,xmm0","cmp r10d,65535",f"jne {bad}"]
    for off,tag in guards.items():
        s+=[f"movabs r10,{tag:#x}",f"cmp QWORD PTR [rsp+{off}],r10",f"jne {bad}"]
    s+=[f"jmp {done}",bad+":","movabs rax,0xffffffffffffffff",done+":","add rsp,88"]
    s.extend("pop "+r for r in reversed(save))
    return s+["ret"]


def build(run,mutable,functions,arities,mode):
    from caller import caller
    direct=caller(arities)
    dirty=direct
    paths=[".text",".intel_syntax noprefix"]
    for i,(name,code) in enumerate(functions.items()):
        Path(f"f{i}.bin").write_bytes(code)
        paths+=[".balign 16",f".globl {name}",name+":",f'.incbin "f{i}.bin"']
        paths+=guarded(i,name,arities[name])
        need(dirty.count(name+"(")==2,"caller shape")
        dirty=dirty.replace(name+"(",f"dirty_{i}(")
    Path("guarded.S").write_text("\n".join(paths+['.section .note.GNU-stack,"",@progbits',""]))
    Path("start.S").write_bytes((mutable/"start.S").read_bytes())
    win=direct.replace("extern u64 ","extern __attribute__((ms_abi)) u64 ")
    need(win.count("ms_abi")==len(functions),"caller declarations")
    runners={}
    for kind in ("clang","gcc","guarded","sysv"):
        Path("test.c").write_text(dirty if kind=="guarded" else direct if kind=="sysv" else win)
        cc=["gcc","-maccumulate-outgoing-args"] if kind=="gcc" else ["clang-21"]
        run([*cc,"-c","test.c","-std=c11","-O2","-ffreestanding","-fno-stack-protector",
             "-fno-builtin","-fno-ident","-Wall","-Wextra","-Werror","-o","test.o"])
        run([*cc,"-c","start.S","-o","start.o"])
        if kind=="sysv":
            objects=[f"sysv{i}.o" for i in range(len(functions))]
        else:
            run([*cc,"-c","guarded.S","-o","guarded.o"])
            objects=["guarded.o"]
        label=mode+"-"+kind
        run(["ld.lld-21","-static","--build-id=none","-z","noexecstack","-e","_start",
             "-o",label,"start.o","test.o",*objects])
        image=Path(label).read_bytes()
        if kind!="sysv":
            need(all(code in image for code in functions.values()),"linked Win64 code changed")
        runners[label]=digest(image)
    return runners


def execute(bins,pins,records):
    from caller import run_all
    from collections import Counter
    need(bins==pins,"unexpected runner digest")
    env={"PATH":"/usr/bin:/bin","LC_ALL":"C","TMPDIR":str(Path.cwd())}
    expected=Counter(row[0] for row in records)
    for label,key in bins.items():
        need(digest(Path(label).read_bytes())==key,"runner changed")
        result=run_all(["./"+label],Path.cwd(),env,records)
        need(expected==result["outcomes"] and result["total"]==len(records),"record count")
    return dict(host="Linux x86-64",runner_sha256=bins,per_runner=result,total_calls=len(bins)*len(records))
