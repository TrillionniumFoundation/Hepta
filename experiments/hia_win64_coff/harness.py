# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Run ONLY the already matched fixed COFF .text bytes under Linux/x86-64."""
from pathlib import Path
from struct import pack
from fixtures import need,digest,interpret,vectors


def guarded(index,name,n):
    """Linux/SysV helper invokes a real Win64 body with nonzero high halves."""
    save=("rbx","rbp","r12","r13","r14","r15")
    nonvolatile=("rbx","rbp","rdi","rsi","r12","r13","r14")
    registers=("rcx","rdx","r8","r9")
    s=[f".globl dirty_{index}",f"dirty_{index}:"]
    bad=f".Lbad_{index}"
    done=f".Ldone_{index}"
    # Six pushes plus 88 bytes convert entry (8 mod 16) to call (0 mod 16).
    s.extend("push "+r for r in save)
    s+=["sub rsp,88","mov r15,rsp","mov r11,rdi"]
    # Home [0,32) and guards [48,88). This particular emitter leaves both untouched.
    guards={i:0xa123456782130000+i for i in range(0,88,8) if i<32 or i>=48}
    for off,tag in guards.items():
        s+=[f"movabs r10,{tag:#x}",f"mov QWORD PTR [rsp+{off}],r10"]
    for i in range(n):
        dest=registers[i] if i<4 else f"QWORD PTR [rsp+{8*i}]"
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
    s+=["mov eax,eax",f"jmp {done}",bad+":","movabs rax,0x100000000",done+":","add rsp,88"]
    s.extend("pop "+r for r in reversed(save))
    return s+["ret"]


def native(run,cases):
    asm=[".intel_syntax noprefix",".text"]
    declarations=["#include <stdint.h>","#include <stdio.h>","typedef uint32_t u32;",
                  "#define WIN __attribute__((ms_abi))",
                  "extern WIN u32 probe_caller(const u32 *);"]
    main=["int main(void){","u32 a[6];"]
    input_data,expected=bytearray(),bytearray()
    direct,cross=0,0
    for i,(name,n,ops,code) in enumerate(cases):
        Path(f"f{i}.bin").write_bytes(code)
        asm+=[".balign 16",f".globl {name}",f".type {name},@function",name+":",
              f'.incbin "f{i}.bin"',f".size {name},.-{name}"]
        asm+=guarded(i,name,n)
        declarations+=[f"extern WIN u32 {name}("+",".join(["u32"]*n)+");",
                       f"extern uint64_t dirty_{i}(const u32 *);"]
        rows=list(vectors(n))
        for args in rows:
            input_data.extend(pack(f"<{n}I",*args))
            expected.extend(pack("<I",interpret(ops,args)))
        direct+=len(rows)
        main+=[f"for(unsigned j=0;j<{len(rows)};j++){{",
               f"if(fread(a,4,{n},stdin)!={n})return 1;",
               f"u32 value={name}("+",".join(f"a[{k}]" for k in range(n))+");",
               f"if(dirty_{i}(a)!=(uint64_t)value)return 2;"]
        if name=="weighted_fold":
            cross+=len(rows)
            main+=["if(probe_caller(a)!=(value^0x12345678u))return 3;"]
        main+=["if(fwrite(&value,4,1,stdout)!=1)return 4;","}"]
    main+=["return getchar()==EOF ? 0 : 5;","}"]
    # Same checked Windows C caller as in the DLL, with just the REL32 slot
    # resolved here by the Linux linker instead of the Windows linker.
    asm+=[".balign 16",".globl probe_caller","probe_caller:",
          '.incbin "caller.bin",0,38',".long weighted_fold - . - 4",'.incbin "caller.bin",42',
          '.section .note.GNU-stack,"",@progbits']
    Path("suite.S").write_text("\n".join(asm)+"\n")
    Path("suite.c").write_text("\n".join(declarations+main)+"\n")
    backends=["gcc","clang-21"]
    for cc in backends:
        options=["-maccumulate-outgoing-args"] if cc=="gcc" else []
        run([cc,"-O2","-fno-lto","-Wl,-z,noexecstack",*options,"suite.c","suite.S","-o","suite"])
        image=Path("suite").read_bytes()
        for name,_,_,code in cases:
            need(code in image,"lost HIA bytes "+name)
        need(run(["./suite"],bytes(input_data))==expected,"concrete "+cc)
    return {"platform":"linux-x86_64","compilers":backends,"vectors":direct,
            "ms_abi_calls":direct*2,"guarded_calls":direct*2,"windows_caller_calls":cross*2,
            "total_hia_calls":(2*direct+cross)*2,"input_sha256":digest(input_data),
            "result_sha256_per_pass":digest(expected)}
