.intel_syntax noprefix
.text
.p2align 4
.globl hia_value_extension_identity
.type hia_value_extension_identity,@function
hia_value_extension_identity:
    push rbp
    push rbx
    push r12
    push r13
    push r14
    push r15
    sub rsp,88
    mov qword ptr [rsp+32],0
    mov r12,rdi
    mov r13,rdx
    mov r14,r8
    cmp rsi,128
    jne .Lbad
    cmp rcx,512
    jne .Lbad
    cmp r9,512
    jne .Lbad
    test r12,r12
    jz .Lbad
    test r13,r13
    jz .Lbad
    test r14,r14
    jz .Lbad
    test r13,7
    jnz .Lbad
    test r14,7
    jnz .Lbad
    mov rax,r12
    add rax,128
    jc .Lbad
    test rax,rax
    js .Lbad
    mov rbx,r13
    add rbx,512
    jc .Lbad
    test rbx,rbx
    js .Lbad
    mov rbp,r14
    add rbp,512
    jc .Lbad
    test rbp,rbp
    js .Lbad
    cmp rax,r13
    jbe .Linput_output_clear
    cmp rbx,r12
    ja .Lbad
.Linput_output_clear:
    cmp rax,r14
    jbe .Linput_context_clear
    cmp rbp,r12
    ja .Lbad
.Linput_context_clear:
    cmp rbx,r14
    jbe .Loutput_context_clear
    cmp rbp,r13
    ja .Lbad
.Loutput_context_clear:
    cld
    mov rdi,r13
    xor eax,eax
    mov ecx,64
    rep stosq
    mov [r13+144],r14
    mov eax,39
    syscall
    mov [r13+152],rax
.Ldrive:
    mov rdi,r12
    mov esi,128
    mov rdx,r13
    mov ecx,512
    mov r8,r14
    mov r9d,512
    call hia_identity_policy
    test eax,eax
    jz .Ldone
    cmp eax,1
    je .Llock
    cmp eax,2
    je .Lunlock
    cmp eax,3
    je .Lrandom
    cmp eax,4
    je .Lmap
    cmp eax,5
    je .Lread
    cmp eax,6
    je .Lpublish
    cmp eax,7
    je .Lunmap
    cmp eax,8
    je .Lunlink
    cmp eax,9
    je .Lpending
    cmp eax,10
    je .Lpublish_local
    cmp eax,11
    je .Ltransfer
    jmp .Lbad
.Llock:
    xor eax,eax
    mov edx,1
    lock cmpxchg qword ptr [r14+128],rdx
    test rax,rax
    jnz .Lbusy
    mov qword ptr [rsp+32],1
    jmp .Lfeedback
.Lbusy:
    mov eax,1
    jmp .Lfeedback
.Lunlock:
    cmp qword ptr [rsp+32],1
    jne .Lbad
    mov qword ptr [r14+128],0
    mov qword ptr [rsp+32],0
    xor eax,eax
    jmp .Lfeedback
.Lrandom:
    cmp qword ptr [rsp+32],1
    jne .Lbad
    mov eax,318
    lea rdi,[r13+448]
    mov esi,16
    xor edx,edx
    syscall
hia_identity_random_return:
    jmp .Lfeedback
.Lmap:
    cmp qword ptr [rsp+32],1
    jne .Lbad
    mov eax,9
    xor edi,edi
    mov esi,4096
    mov edx,3
    mov r10d,34
    mov r8,-1
    xor r9d,r9d
    syscall
hia_identity_mmap_return:
    jmp .Lfeedback
.Lread:
    cmp qword ptr [rsp+32],1
    jne .Lbad
    lea rax,[r13+256]
    mov [rsp],rax
    mov qword ptr [rsp+8],128
    mov rax,[r13+168]
    mov [rsp+16],rax
    mov qword ptr [rsp+24],128
    mov eax,310
    mov rdi,[r13+152]
    mov rsi,rsp
    mov edx,1
    lea r10,[rsp+16]
    mov r8d,1
    xor r9d,r9d
    syscall
hia_identity_read_return:
    jmp .Lfeedback
.Lpublish:
    cmp qword ptr [rsp+32],1
    jne .Lbad
    lea rax,[r13+256]
    mov [rsp],rax
    mov qword ptr [rsp+8],128
    mov rax,[r13+192]
    mov [rsp+16],rax
    mov qword ptr [rsp+24],128
    mov eax,311
    mov rdi,[r13+152]
    mov rsi,rsp
    mov edx,1
    lea r10,[rsp+16]
    mov r8d,1
    xor r9d,r9d
    syscall
hia_identity_publish_return:
    jmp .Lfeedback
.Lpublish_local:
    cmp qword ptr [rsp+32],1
    jne .Lbad
    mov rdi,[r13+192]
    lea rsi,[r13+256]
    mov ecx,16
    rep movsq
    xor eax,eax
    jmp .Lfeedback
.Lunmap:
    cmp qword ptr [rsp+32],1
    jne .Lbad
    mov eax,11
    mov rdi,[r13+192]
    mov esi,4096
    syscall
hia_identity_munmap_return:
    jmp .Lfeedback
.Lunlink:
    cmp qword ptr [rsp+32],1
    jne .Lbad
    mov rax,[r13+176]
    mov rdx,[r13+184]
    mov [rax+24],rdx
    xor eax,eax
    jmp .Lfeedback
.Ltransfer:
    cmp qword ptr [rsp+32],1
    jne .Lbad
    mov rax,[r13+192]
    mov qword ptr [rax+72],3
    xor eax,eax
    jmp .Lfeedback
.Lpending:
    cmp qword ptr [rsp+32],1
    jne .Lbad
    mov rax,[r13+192]
    mov rdx,[r13+216]
    mov [rax+72],rdx
    mov rdx,[r13+248]
    mov [rax+80],rdx
    xor eax,eax
.Lfeedback:
    mov [r13+136],rax
    jmp .Ldrive
.Ldone:
    cmp qword ptr [rsp+32],0
    jne .Lbad
    xor eax,eax
    jmp .Lreturn
.Lbad:
    cmp qword ptr [rsp+32],0
    je .Lbad_status
    mov qword ptr [r14+128],0
    mov qword ptr [rsp+32],0
.Lbad_status:
    mov eax,4294967293
.Lreturn:
    add rsp,88
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbx
    pop rbp
    ret
.size hia_value_extension_identity,.-hia_value_extension_identity
.section .note.GNU-stack,"",@progbits
