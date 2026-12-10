/* Fixed byte transport only. All admission, compilation, borrowed ABI code
 * generation and ELF linkage execute the four embedded HIA images. The exact
 * native compiler workspace passes directly to the adapter, never to a host
 * callback. No runtime path, dynamic import or source dispatch exists here. */
.intel_syntax noprefix
.text
.global _start
.global projector_call_hole, compiler_call_hole, adapter_call_hole, linker_call_hole
.equ MIB, 1048576
.equ RAW, 0
.equ PROJECT, MIB+4096
.equ OBJECT, PROJECT+MIB
.equ STATE, OBJECT+MIB
.equ SHARED, STATE+MIB
.equ META, SHARED+MIB
.equ MAP_BYTES, META+4096
.equ STAGE, 0
.equ STATUS, 8
.equ INPUT_LEN, 16
.equ PROJECT_LEN, 24
.equ OBJECT_LEN, 32
.equ SHARED_LEN, 40
.equ DIAGNOSTIC, 64
.equ SIGACTION, 96

_start:
    cmp QWORD PTR [rsp],1
    jne early_failure
    cld
    mov eax,9
    xor edi,edi
    mov esi,MAP_BYTES
    mov edx,3
    mov r10d,0x22
    mov r8,-1
    xor r9d,r9d
    syscall
    cmp rax,-4095
    jae early_failure
    mov r12,rax
    lea r13,[r12+META]
    mov QWORD PTR [r13+STAGE],1
    /* SIGPIPE becomes an ordinary write refusal, with no partial success. */
    mov QWORD PTR [r13+SIGACTION],1
    mov eax,13
    mov edi,13
    lea rsi,[r13+SIGACTION]
    xor edx,edx
    mov r10d,8
    syscall
    test rax,rax
    jne failed

read_input:
    mov rbx,[r13+INPUT_LEN]
    xor eax,eax
    xor edi,edi
    lea rsi,[r12+RAW+rbx]
    mov edx,MIB+1
    sub rdx,rbx
    syscall
    cmp rax,-4
    je read_input
    test rax,rax
    js failed
    je project_input
    add rbx,rax
    mov [r13+INPUT_LEN],rbx
    cmp rbx,MIB
    jbe read_input
    mov eax,0xffffffff
    jmp failed

project_input:
    mov QWORD PTR [r13+STAGE],2
    lea rdi,[r12+RAW]
    mov rsi,[r13+INPUT_LEN]
    lea rdx,[r12+PROJECT]
    mov ecx,MIB
    lea r8,[r12+STATE]
    mov r9d,MIB
    .byte 0xe8
projector_call_hole:
    .long 0
    mov eax,eax
    test eax,eax
    je failed
    cmp eax,MIB
    ja failed
    mov [r13+PROJECT_LEN],rax

    mov QWORD PTR [r13+STAGE],3
    call clear_state
    lea rdi,[r12+PROJECT]
    mov rsi,[r13+PROJECT_LEN]
    lea rdx,[r12+OBJECT]
    mov ecx,MIB
    lea r8,[r12+STATE]
    mov r9d,MIB
    .byte 0xe8
compiler_call_hole:
    .long 0
    mov eax,eax
    test eax,eax
    je failed
    cmp eax,MIB
    ja failed
    mov [r13+OBJECT_LEN],rax

    /* Preserve STATE from that successful compile, including real offsets. */
    mov QWORD PTR [r13+STAGE],4
    lea rdi,[r12+RAW]
    mov rsi,[r13+INPUT_LEN]
    lea rdx,[r12+OBJECT]
    mov ecx,MIB
    lea r8,[r12+STATE]
    mov r9d,MIB
    .byte 0xe8
adapter_call_hole:
    .long 0
    mov eax,eax
    test eax,eax
    je failed
    cmp eax,MIB
    ja failed
    mov [r13+OBJECT_LEN],rax

    mov QWORD PTR [r13+STAGE],5
    call clear_state
    lea rdi,[r12+OBJECT]
    mov rsi,[r13+OBJECT_LEN]
    lea rdx,[r12+SHARED]
    mov ecx,MIB
    lea r8,[r12+STATE]
    mov r9d,MIB
    .byte 0xe8
linker_call_hole:
    .long 0
    mov eax,eax
    test eax,eax
    je failed
    cmp eax,MIB
    ja failed
    mov [r13+SHARED_LEN],rax
    mov QWORD PTR [r13+STAGE],6
    xor ebx,ebx

write_output:
    mov eax,1
    mov edi,1
    lea rsi,[r12+SHARED+rbx]
    mov rdx,[r13+SHARED_LEN]
    sub rdx,rbx
    syscall
    cmp rax,-4
    je write_output
    test rax,rax
    jle failed
    add rbx,rax
    cmp rbx,[r13+SHARED_LEN]
    jb write_output
    xor ebx,ebx
    jmp finish

clear_state:
    xor eax,eax
    lea rdi,[r12+STATE]
    mov ecx,MIB/8
    rep stosq
    ret

failed:
    mov [r13+STATUS],rax
    mov rax,0x3130524542414948
    mov [r13+DIAGNOSTIC],rax
    mov rax,[r13+STAGE]
    mov [r13+DIAGNOSTIC+8],rax
    mov rax,[r13+STATUS]
    mov [r13+DIAGNOSTIC+16],rax
    xor ebx,ebx
write_diagnostic:
    mov eax,1
    mov edi,2
    lea rsi,[r13+DIAGNOSTIC+rbx]
    mov edx,24
    sub rdx,rbx
    syscall
    cmp rax,-4
    je write_diagnostic
    test rax,rax
    jle diagnostic_done
    add rbx,rax
    cmp rbx,24
    jb write_diagnostic
diagnostic_done:
    mov ebx,2
finish:
    mov eax,11
    mov rdi,r12
    mov esi,MAP_BYTES
    syscall
    mov eax,60
    mov edi,ebx
    syscall
early_failure:
    mov eax,60
    mov edi,111
    syscall
    ud2
.section .note.GNU-stack,"",@progbits
