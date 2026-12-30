# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Win64 mnemonic reference for independent Clang/LLVM assembly."""


def epilogue(tx):
    return ["add rsp,"+str(66696 if tx else 1160),"pop rsi","pop rdi","ret"]


def enter(tx):
    lines=["push rdi",".seh_pushreg rdi","push rsi",".seh_pushreg rsi"]
    if tx:
        # Every 4 KiB increase has its own unwind record and touches the new page.
        lines.extend(["sub rsp,4096",".seh_stackalloc 4096","mov byte ptr [rsp],0"]*16)
    lines.extend(["sub rsp,1160",".seh_stackalloc 1160",".seh_endprologue",
                  "mov rdi,rcx","mov rsi,rdx","mov r10,r8","mov r11,r9"])
    return lines


def shadow():
    return """mov [rsp+1152],r10
mov rdx,r10
lea r10,[rsp+1160]
test r11,r11
jz .Lstart
xor eax,eax
.Lcopy:
mov cl,[rdx+rax]
mov [r10+rax],cl
inc rax
cmp rax,r11
jb .Lcopy
.Lstart:""".splitlines()


def leave(tx):
    lines=[]
    if tx:
        lines.extend("""mov rcx,rax
shr rcx,32
jnz 8f
test r11,r11
jz 8f
mov rdx,[rsp+1152]
xor ecx,ecx
9:
mov r8b,[r10+rcx]
mov [rdx+rcx],r8b
inc rcx
cmp rcx,r11
jb 9b
8:""".splitlines())
    return lines+epilogue(tx)


def guard(tx):
    from snippets import PREFIX
    text=PREFIX[0].split("7: mov r10,rdx")[0].replace("rdx","r10").replace("rcx","r11")
    text=text.replace("ret","\n".join(epilogue(tx)))
    return enter(tx)+text.splitlines()+["7:"]+(shadow() if tx else [])


def proc(name):
    return [".text",".intel_syntax noprefix",f".globl {name}",name+":",f".seh_proc {name}"]


def reference(fn,tx):
    from oracle import assembly
    lines=proc(fn["name"])+guard(tx)
    src=assembly(fn,False).decode().splitlines()
    start=src.index("sub rsp,1152")+1
    for i in range(len(fn["params"])-2):
        offset=(66696 if tx else 1160)+56+8*i
        lines.extend([f"mov eax,DWORD PTR [rsp+{offset}]",src[start+1]])
        start+=2
    body="\n".join(src[start:]).replace("add rsp,1152\nret","\n".join(leave(tx)))
    return ("\n".join(lines+[body,".seh_endproc",""])).encode()
