# Fixed pure HIA calls only.  All formatting and validation are HIA policy.
.intel_syntax noprefix
.text
.global hia_native_scalar_repr
.type hia_native_scalar_repr,@function
hia_native_scalar_repr:
    push rbx
    push rbp
    push r12
    push r13
    push r14
    push r15
    sub rsp,8
    mov r12,rdi
    mov r15,rsi
    mov r13,rdx
    mov rbp,rcx
    mov r14,r8
    mov rbx,r9
    cmp rbx,16384
    jb .Lbad
    test r12,r12
    jz .Lbad
    test r13,r13
    jz .Lbad
    test r14,r14
    jz .Lbad
    mov rax,r12
    add rax,r15
    jc .Lbad
    mov rdx,r13
    add rdx,rbp
    jc .Lbad
    mov rcx,r14
    add rcx,rbx
    jc .Lbad
    cmp r12,rdx
    jae .Lso
    cmp r13,rax
    jb .Lbad
.Lso:
    cmp r12,rcx
    jae .Lsw
    cmp r14,rax
    jb .Lbad
.Lsw:
    cmp r13,rcx
    jae .Low
    cmp r14,rdx
    jb .Lbad
.Low:
    mov qword ptr [r14],0
    mov qword ptr [r14+8],0
.Lloop:
    mov rdi,r12
    mov rsi,r15
    mov rdx,r13
    mov rcx,rbp
    mov r8,r14
    mov r9,rbx
    .byte 0xe8
policy_hole:
    .long 0
    test eax,eax
    je .Ldone
    cmp eax,1
    je .Lrepr
    cmp eax,2
    jne .Lbad
    lea rdi,[r12+32]
    mov esi,8
    mov rdx,r13
    mov rcx,rbp
    mov r8,[r14+24]
    mov r9,rbx
    sub r9,r8
    add r8,r14
    .byte 0xe8
binary64_hole:
    .long 0
    jmp .Lfeedback
.Lrepr:
    lea rdi,[r14+256]
    mov rsi,[r14+16]
    mov rdx,r13
    mov rcx,rbp
    mov r8,[r14+24]
    mov r9,rbx
    sub r9,r8
    add r8,r14
    .byte 0xe8
unicode_hole:
    .long 0
.Lfeedback:
    mov eax,eax
    mov [r14+8],rax
    jmp .Lloop
.Ldone:
    mov eax,[r14+8]
    jmp .Lreturn
.Lbad:
    mov eax,0xfffffffd
.Lreturn:
    add rsp,8
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbp
    pop rbx
    ret
.size hia_native_scalar_repr,.-hia_native_scalar_repr
.section .note.GNU-stack,"",@progbits
