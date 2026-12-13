/* Mechanical Linux ABI for the immutable HIA selected Worker compiler.
 * The fixed configuration is copied from this ELF into private HIA state.
 * HIA validates its framing and selects every interpretation and transition.
 * HIA selects every syscall, argument, state transition and terminal result.
 * Buffer selectors only translate bounded HIA offsets to process addresses.
 * No shell, libc, dynamic loader or interpreter runs in this owner. */
.intel_syntax noprefix
.text
.global _start, policy_hole, stage_hole, sha_hole, config_hole
.equ STATE_BYTES,4194304
.equ PLAN_BYTES,128
_start:
    cmp QWORD PTR [rsp],1
    jne invalid
    sub rsp,160
    mov eax,72
    xor edi,edi
    mov esi,1034
    syscall
    test rax,rax
    js invalid
    and eax,15
    cmp eax,15
    jne invalid
    mov eax,5
    xor edi,edi
    mov rsi,rsp
    syscall
    test rax,rax
    js invalid
    mov eax,[rsp+24]
    and eax,0xf000
    cmp eax,0x8000
    jne invalid
    mov r13,[rsp+48]
    cmp r13,69
    jb invalid
    cmp r13,8405056
    ja invalid
    mov eax,9
    xor edi,edi
    mov rsi,r13
    mov edx,1
    mov r10d,2
    xor r8d,r8d
    xor r9d,r9d
    syscall
    cmp rax,-4095
    jae invalid
    mov r12,rax
    mov eax,9
    xor edi,edi
    mov esi,STATE_BYTES+4096
    mov edx,3
    mov r10d,0x22
    mov r8,-1
    xor r9d,r9d
    syscall
    cmp rax,-4095
    jae invalid
    mov r15,rax
    lea r14,[rax+STATE_BYTES]
    /* lea rsi,[rip+config]: the native packer binds this immutable view. */
    .byte 0x48,0x8d,0x35
config_hole: .long 0
    mov rcx,[rsi]
    cmp rcx,131
    jb invalid
    cmp rcx,262144
    ja invalid
    mov [r15+3699984],rcx
    add rsi,8
    lea rdi,[r15+3700000]
    cld
    rep movsb
advance:
    mov rdi,r12
    mov rsi,r13
    mov rdx,r14
    mov ecx,PLAN_BYTES
    mov r8,r15
    mov r9d,STATE_BYTES
    .byte 0xe8
policy_hole: .long 0
action:
    cmp eax,1
    je syscall_action
    cmp eax,2
    je relocate_action
    cmp eax,3
    je sha_action
    cmp eax,4
    je advance
    cmp eax,5
    je stage_action
    cmp eax,6
    je input_view_action
    jmp invalid
input_view_action:
    /* Only HIA can issue this private view transfer after a sealed mmap. */
    mov r12,[r14]
    mov r13,[r14+8]
    test r12,r12
    jz invalid
    cmp r13,170
    jb invalid
    cmp r13,1048576
    ja invalid
    mov rax,r12
    add rax,r13
    jc invalid
    jmp advance
stage_action:
    /* HIA owns these borrowed views, derived from successful mmap calls.
     * Only pointer arithmetic and the fixed parser call live in this ABI. */
    mov rdi,[r14]
    mov rsi,[r14+8]
    mov rdx,[r14+16]
    mov rcx,[r14+24]
    mov r8,[r14+32]
    mov r9,[r14+40]
    mov rax,rdi
    add rax,rsi
    jc invalid
    mov rax,rdx
    add rax,rcx
    jc invalid
    mov rax,r8
    add rax,r9
    jc invalid
    .byte 0xe8
stage_hole: .long 0
    mov [r15+8],rax
    jmp advance
syscall_action:
    xor ebx,ebx
    mov rbp,[r14+56]
argument:
    mov rax,[r14+8+rbx*8]
    mov rcx,rbp
    and ecx,3
    shr rbp,2
    test ecx,ecx
    jz argument_ready
    cmp ecx,1
    jne plan_pointer
    cmp rax,r13
    jae invalid
    add rax,r12
    jmp argument_ready
plan_pointer:
    cmp ecx,2
    jne state_pointer
    cmp rax,PLAN_BYTES
    jae invalid
    add rax,r14
    jmp argument_ready
state_pointer:
    cmp rax,STATE_BYTES
    jae invalid
    add rax,r15
argument_ready:
    mov [rsp+rbx*8],rax
    inc ebx
    cmp ebx,6
    jb argument
    test rbp,rbp
    jne invalid
    mov rax,[r14]
    mov rdi,[rsp]
    mov rsi,[rsp+8]
    mov rdx,[rsp+16]
    mov r10,[rsp+24]
    mov r8,[rsp+32]
    mov r9,[rsp+40]
    syscall
    mov [r15+8],rax
    jmp advance
relocate_action:
    mov rbx,[r14]
    mov rbp,[r14+8]
    mov rdx,[r14+16]
    test rbp,rbp
    jz invalid
    cmp rbp,130
    ja invalid
    lea rax,[rbx+rbp*8]
    cmp rax,STATE_BYTES
    ja invalid
    lea rax,[rdx+rbp*8]
    cmp rax,STATE_BYTES
    ja invalid
    cmp rbx,STATE_BYTES
    jae invalid
    cmp rdx,STATE_BYTES
    jae invalid
relocate_word:
    mov rax,[r15+rbx]
    cmp rax,-1
    je null_word
    cmp rax,STATE_BYTES
    jae invalid
    add rax,r15
    jmp store_word
null_word:
    xor eax,eax
store_word:
    mov [r15+rdx],rax
    add rbx,8
    add rdx,8
    dec rbp
    jne relocate_word
    mov QWORD PTR [r15+8],0
    jmp advance
sha_action:
    mov rsi,[r14]
    cmp rsi,1
    jb invalid
    cmp rsi,65537
    ja invalid
    lea rdi,[r15+65536]
    lea rdx,[r15+4096]
    mov ecx,32
    lea r8,[r15+4160]
    mov r9d,1184
    .byte 0xe8
sha_hole: .long 0
    mov [r15+8],rax
    jmp advance
invalid:
    mov eax,60
    mov edi,65
    syscall
    ud2
