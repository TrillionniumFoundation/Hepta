# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Only the closed, independently hashed fixture suite is linked and run."""
from pathlib import Path
from struct import pack
from fixtures import need,digest
from harness import guarded


def run_cases(run,cases):
    # Link the two ELF baselines separately, avoiding any edits to their symbols.
    start=["#include <stdio.h>","#include <stdint.h>","typedef uint32_t u32;"]
    win=start+["#define WIN __attribute__((ms_abi))","extern WIN u32 probe_caller(const u32 *);"]
    elf=start.copy()
    body=["int main(void){","u32 x[6]={0};"]
    asm=[".intel_syntax noprefix",".text"]
    data,expected=bytearray(),bytearray()
    plan_count=cross=0
    for i,(name,n,code,plan,rows) in enumerate(cases):
        Path(f"body{i}").write_bytes(code)
        asm+=[".balign 16",f".globl {name}",name+":",f'.incbin "body{i}"']
        asm+=guarded(i,name,n)
        signature="("+(",".join(["u32"]*n) or "void")+");"
        args=",".join(f"x[{j}]" for j in range(n))
        win+=[f"extern WIN u32 {name}"+signature,f"extern uint64_t dirty_{i}(const u32 *);"]
        elf+=[f"extern u32 {name}"+signature]
        body+=[f"for(unsigned i=0;i<{len(rows)};i++){{",
               f"if(fread(x,4,{n},stdin)!={n})return 1;",
               f"u32 y={name}({args});","#ifdef WIN",f"if(dirty_{i}(x)!=(uint64_t)y)return 2;"]
        if plan is not None:
            plan_count+=len(rows)
            Path(f"plan{i}").write_bytes(plan)
            asm+=[".balign 16",f".globl plan_{i}",f"plan_{i}:",f'.incbin "plan{i}"']
            win+=[f"extern WIN u32 plan_{i}"+signature]
            body+=[f"if(plan_{i}({args})!=y)return 3;"]
        if name=="weighted_fold":
            cross+=len(rows)
            body+=["if(probe_caller(x)!=(y^0x12345678u))return 4;"]
        body+=["#endif","if(fwrite(&y,4,1,stdout)!=1)return 5;","}"]
        for args,result in rows:
            data.extend(pack(f"<{n}I",*args))
            expected.extend(pack("<I",result))
    body+=["return getchar()==EOF ? 0 : 6;","}"]
    asm+=[".balign 16",".globl probe_caller","probe_caller:",
          '.incbin "caller.bin",0,38',".long weighted_fold - . - 4",'.incbin "caller.bin",42',
          '.section .note.GNU-stack,"",@progbits']
    Path("win.S").write_text("\n".join(asm)+"\n")
    for source,header in (("elf",elf),("win",win)):
        Path(source+".c").write_text("\n".join(header+body)+"\n")
    for cc in ("clang-21","gcc"):
        options=[cc,"-O2","-fno-lto","-Wl,-z,noexecstack","-o","runner"]
        for prefix in ("ordinary","portable"):
            run([*options,"elf.c",*[f"{prefix}{i}.o" for i in range(len(cases))]])
            need(run(["./runner"],bytes(data))==expected,"ELF mismatch "+prefix+" "+cc)
        extra=["-maccumulate-outgoing-args"] if cc=="gcc" else []
        run([*options,*extra,"win.c","win.S"])
        image=Path("runner").read_bytes()
        for name,_,code,plan,_ in cases:
            need(code in image and (plan is None or plan in image),"missing code "+name)
        need(run(["./runner"],bytes(data))==expected,"Linux Win64 ABI mismatch "+cc)
    n=len(expected)//4
    return {"execution":"Linux x86-64","vectors":n,"ordinary_sysv":n*2,"portable_sysv":n*2,
            "source_ms_abi":n*2,"source_guarded":n*2,"plan_ms_abi":plan_count*2,
            "source_via_windows_caller":cross*2,"total":2*(4*n+plan_count+cross),
            "inputs_sha256":digest(data),"outputs_sha256_per_pass":digest(expected)}
