# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Run ONLY the already matched fixed COFF .text bytes under Linux/x86-64."""
from pathlib import Path
import signal
from objects import digest,need


def guarded(index,name,n):
    """Linux/SysV helper invokes a real Win64 body with nonzero high halves."""
    save=("rbx","rbp","r12","r13","r14","r15")
    nonvolatile=("rbx","rbp","rdi","rsi","r12","r13","r14")
    registers=("r8","r9")
    s=[f".globl dirty_{index}",f"dirty_{index}:"]
    bad=f".Lbad_{index}"
    done=f".Ldone_{index}"
    # Six pushes plus 88 bytes convert entry (8 mod 16) to call (0 mod 16).
    s.extend("push "+r for r in save)
    s+=["sub rsp,88","mov r15,rsp","mov r11,rdx","mov rcx,rdi","mov rdx,rsi"]
    # Home [0,32) and guards [48,88). This particular emitter leaves both untouched.
    guards={i:0xa123456782130000+i for i in range(0,88,8) if i<32 or i>=48}
    for off,tag in guards.items():
        s+=[f"movabs r10,{tag:#x}",f"mov QWORD PTR [rsp+{off}],r10"]
    for i in range(n):
        dest=registers[i] if i<2 else f"QWORD PTR [rsp+{16+8*i}]"
        tag=(0x93e60000+i)<<32
        s+=[f"mov eax,DWORD PTR [r11+{i*4}]",f"movabs r10,{tag:#x}","or rax,r10",f"mov {dest},rax"]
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


def sources(functions,arities,records):
    from caller import caller
    native,calls=caller(arities,records)
    paths=[".text",".intel_syntax noprefix"]
    win=native.replace("extern u64 ","extern __attribute__((ms_abi)) u64 ")
    decl=["extern __attribute__((ms_abi)) u64 probe_caller(const byte *,u64,const unsigned *);"]
    for i,(name,code) in enumerate(functions.items()):
        Path(f"f{i}.bin").write_bytes(code)
        paths+=[".balign 16",f".globl {name}",name+":",f'.incbin "f{i}.bin"']
        paths+=guarded(i,name,arities[name])
        decl.append(f"extern u64 dirty_{i}(const byte *,u64,const unsigned *);")
        old=f"case {i}: return "+name+"(p,n"+"".join(f",r->args[{j}]" for j in range(arities[name]))+");"
        need(win.count(old)==1,"fixture caller changed")
        new=old.replace(": return ",": { u64 value=")
        new+=f" if (dirty_{i}(p,n,r->args)!=value) return ~0ULL;"
        if name=="choose_byte":
            new+=" if (probe_caller(p,n,r->args)!=(value^0x12345678u)) return ~0ULL;"
        win=win.replace(old,new+" return value; }")
    paths+=[".balign 16",".globl probe_caller","probe_caller:",
            '.incbin "caller.bin",0,33',".long choose_byte - . - 4",'.incbin "caller.bin",37',
            '.section .note.GNU-stack,"",@progbits']
    Path("win.S").write_text("\n".join(paths)+"\n")
    need(win.count("static u64 invoke(")==1,"dispatcher")
    win=win.replace("static u64 invoke(","\n".join(decl)+"\nstatic u64 invoke(")
    Path("win.c").write_text(win)
    Path("portable.c").write_text(native)
    # Guarded calls follow successful direct calls. Trap cases stop at the first call.
    calls["guarded"]=calls["normal"]+calls["rejected_descriptors"]
    calls["probe"]=4+sum(2+(n==0) for name,n,_,_,_,_,answer in records
                         if name=="choose_byte" and not isinstance(answer,str))
    return calls


def build(run,folder,functions,arities,records):
    calls=sources(functions,arities,records)
    Path("start.S").write_bytes((folder/"start.S").read_bytes())
    bins={}
    for kind in ("win-clang","win-gcc","sysv","arm"):
        native=kind.startswith("win-")
        arch="aarch64" if kind=="arm" else "x86_64"
        cc=["gcc","-maccumulate-outgoing-args"] if kind=="win-gcc" else [
            "clang-21","--target="+arch+"-unknown-linux-gnu"]
        run([*cc,"-ffreestanding","-std=c11","-O2","-fno-builtin","-fno-stack-protector",
             "-fno-ident","-Wall","-Wextra","-Werror","-c","win.c" if native else "portable.c","-o","test.o"])
        run([*cc,"-c","start.S","-o","start.o"])
        if native:
            run([*cc,"-c","win.S","-o","win.o"])
            objects=["win.o"]
        else:
            objects=[f"{kind}{i}.o" for i in range(len(functions))]
        run(["ld.lld-21","-static","--build-id=none","-z","noexecstack","-e","_start",
             "-o",kind,"start.o","test.o",*objects])
        image=Path(kind).read_bytes()
        if native:
            need(all(code in image for code in functions.values()),"linked Win64 code changed")
        bins[kind]=digest(image)
    return calls,bins


def execute(run,bins,calls,pins):
    need(bins==pins,"unexpected runner digest")
    for label,key in bins.items():
        cmd=["qemu-aarch64","./arm"] if label=="arm" else ["./"+label]
        need(digest(Path(label).read_bytes())==key,"runner changed")
        need(not run([*cmd,"0"]),"normal output")
        for index in range(1,len(calls["traps"])+1):
            run([*cmd,str(index)],status=-signal.SIGILL)
    return {"host":"Linux x86-64","qemu":"Linux AArch64 user mode","runner_sha256":bins,
            "regular_per_runner":calls["normal"],"descriptor_errors_per_runner":calls["rejected_descriptors"],
            "traps_per_runner":len(calls["traps"]),"win_extra_guarded_per_compiler":calls["guarded"],
            "win_extra_probe_per_compiler":calls["probe"],"calls_total":4*calls["total"]+
            2*(calls["guarded"]+calls["probe"]),"all_trap_children_sigill":True}
