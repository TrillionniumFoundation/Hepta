"""One-shot register/flags/private-page controls for the exact diagnostic probe."""
import struct
import wrapper_profile as p
PUSH_REGISTERS=("rax","rcx","rdx","rbx","rbp","rsi","rdi","r8","r9","r10","r11","r12","r13","r14","r15")
VALUES={name:0x1020304050607000+0x101*i for i,name in enumerate(PUSH_REGISTERS)}
OUTPUT_BYTES=128+8+4096

def source(ordinal):
    p.need(ordinal in (0,11),"two fixed end-of-domain probe controls")
    helper=p.EDITS[-1]["after"]
    helper=helper[helper.index("diag_profile_snapshot:"):helper.index('.section .note.GNU-stack')]
    initialization="\n".join(" movabs "+name+","+hex(VALUES[name]) for name in PUSH_REGISTERS)
    saved="\n".join(" push "+name for name in PUSH_REGISTERS)
    return (""".intel_syntax noprefix
.text
.global _start
_start:
 lea rsp,[rsp-16]
 xor edi,edi
 mov esi,8192
 mov edx,3
 mov r10d,34
 mov r8,-1
 xor r9d,r9d
 mov eax,9
 syscall
 cmp rax,-4095
 jae failed
 mov [rsp],rax
 mov rdx,rsp
 mov [rax+832],rdx
 movabs rdx,0x3130475453414948
 mov [rax],rdx
 mov QWORD PTR [rax+8],1
 mov QWORD PTR [rax+16],832
 mov QWORD PTR [rax+48],12
 lea rdi,[rax+4096]
 mov esi,4096
 xor edx,edx
 mov eax,10
 syscall
 test rax,rax
 jnz failed
"""+initialization+"""
 std
 stc
 pushfq
 push rax
 mov rax,[rsp+8]
 mov [rsp+24],rax
 pop rax
 popfq
 push """+str(ordinal)+"""
 call diag_profile_snapshot
 lea rsp,[rsp+8]
 pushfq
"""+saved+"""
 mov rdx,[rsp+128]
 lea rax,[rsp+128]
 mov [rdx+840],rax
 cld
 mov rsi,rsp
 mov edx,128
 call write_block
 lea rsi,[rsp+136]
 mov edx,8
 call write_block
 mov rsi,[rsp+128]
 mov edx,4096
 call write_block
 xor edi,edi
 mov eax,60
 syscall
 ud2
failed:
 mov edi,77
 mov eax,60
 syscall
 ud2
write_block:
 mov edi,1
 mov eax,1
 syscall
 cmp rax,-4
 je write_block
 test rax,rax
 jle failed
 cmp rax,rdx
 ja failed
 add rsi,rax
 sub rdx,rax
 jnz write_block
 ret
"""+helper+""".section .note.GNU-stack,"",@progbits
""").encode("ascii")

def validate(raw,ordinal):
    p.need(type(raw) is bytes and len(raw)==OUTPUT_BYTES,"complete real harness bytes")
    p.need(ordinal in (0,11),"fixed harness ordinal")
    saved=struct.unpack_from("<16Q",raw)
    expected=tuple(VALUES[name] for name in reversed(PUSH_REGISTERS))
    p.need(saved[:15]==expected,"all fifteen real general registers were preserved")
    flags=struct.unpack_from("<Q",raw,128)[0]
    p.need(saved[15]==flags and flags&0x401==0x401,"complete original flags including DF/CF preserved")
    page=raw[136:];h=struct.unpack_from("<8Q",page)
    p.need(h==(int.from_bytes(p.FRAME_MAGIC,"little"),1,832,1<<ordinal,0,0,12,0),
           "one real probe and exact zero/error header")
    before,after=struct.unpack_from("<2Q",page,832)
    p.need(before==after and before>4096 and before%16==0,"original stack pointer and alignment preserved")
    rec=struct.unpack_from("<8Q",page,64+ordinal*64)
    clock=struct.unpack_from("<2Q",page,2192)
    usage=struct.unpack_from("<4Q",page,2048)
    p.need(rec==(*clock,*usage,VALUES["rax"],ordinal),"actual syscall temporaries copied exactly")
    p.need(clock[1]<1_000_000_000 and usage[1]<1_000_000 and usage[3]<1_000_000,
           "Linux clock and rusage time field bounds")
    allowed=set(range(64))|set(range(64+ordinal*64,128+ordinal*64))|set(range(832,848))|set(range(2048,2208))
    p.need(all(value==0 for i,value in enumerate(page) if i not in allowed),
           "all other original private page bytes remain zero")
    return {"ordinal":ordinal,"full_registers":15,"all_flags_equal":True,"DF_and_CF_preserved":True,
            "stack_pointer_before":str(before),"stack_pointer_after":str(after),
            "actual_guard_page":True,"private_page_other_bytes_zero":True,
            "raw_stdout":dict(zip(("bytes","sha256"),p.pin(raw)))}
