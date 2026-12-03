# Actual syscalls, allocation/free, byte copying and fixed captured six-word calls.
# Exact submission order, ownership, clocks and observation dispatch are HIA policy.
.intel_syntax noprefix
.text
.global hia_background_business_repr
.type hia_background_business_repr,@function
hia_background_business_repr:
    push rbx
    push rbp
    push r12
    push r13
    push r14
    push r15
    sub rsp,136
    mov r12,rdi
    mov r15,rsi
    mov r13,rdx
    mov rbp,rcx
    mov r14,r8
    mov rbx,r9
    cmp rbp,128
    jb .Lbad
    cmp rbx,1064960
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
    jae .Lso_ok
    cmp r13,rax
    jb .Lbad
.Lso_ok:
    cmp r12,rcx
    jae .Lsw_ok
    cmp r14,rax
    jb .Lbad
.Lsw_ok:
    cmp r13,rcx
    jae .Low_ok
    cmp r14,rdx
    jb .Lbad
.Low_ok:
    mov [rsp+112],r13
    lea r13,[r14+16384]
    mov rbp,1048576
    mov rbx,16384
    mov qword ptr [r13+128],0
    mov qword ptr [r13+680],0
    mov qword ptr [rsp],0
    mov [rsp+8],r14
    mov [rsp+16],r12
    mov [rsp+24],r13
.Lloop:
    mov rdi,r12
    mov rsi,r15
    mov rdx,r13
    mov rcx,rbp
    mov r8,r14
    mov r9,rbx
    cmp qword ptr [r13+128],5500
    jae .Lformatter
    cmp qword ptr [r13+128],5000
    jae .Llifecycle
    cmp qword ptr [r13+128],1200
    jb .Lordinary_policy
    cmp qword ptr [r13+128],1300
    jb .Llifecycle
.Lordinary_policy:
    cmp qword ptr [r13+680],0
    jne .Lpublication
    .byte 0xe8
policy_hole:
    .long 0
    jmp .Lpolicy_return
.Lpublication:
    cmp qword ptr [r13+680],1
    jne .Lbad
    .byte 0xe8
publication_hole:
    .long 0
    jmp .Lpolicy_return
.Llifecycle:
    .byte 0xe8
lifecycle_hole:
    .long 0
    jmp .Lpolicy_return
.Lformatter:
    .byte 0xe8
formatter_hole:
    .long 0
.Lpolicy_return:
    test eax,eax
    je .Lreturn
    cmp eax,10
    je .Lloop
    cmp eax,1
    je .Lsyscall
    cmp eax,4
    je .Laddress
    cmp eax,6
    je .Lallocate
    cmp eax,7
    je .Lfree
    cmp eax,8
    je .Lcopy
    cmp eax,9
    je .Lprovider
    cmp eax,11
    je .Lscalar
.Lbad:
    mov eax,0xfffffffd
    jmp .Lreturn
.Lsyscall:
    mov qword ptr [rsp+120],0
    jmp .Ltranslate_begin
.Lprovider:
    mov qword ptr [rsp+120],1
    jmp .Ltranslate_begin
.Lscalar:
    mov qword ptr [rsp+120],2
.Ltranslate_begin:
    mov r10,[r13+8]
    xor ecx,ecx
.Ltranslate:
    mov rax,[r13+16+rcx*8]
    mov r11,r10
    and r11d,3
    add rax,[rsp+r11*8]
    mov [rsp+32+rcx*8],rax
    shr r10,2
    inc ecx
    cmp ecx,6
    jb .Ltranslate
    mov rdi,[rsp+32]
    mov rsi,[rsp+40]
    mov rdx,[rsp+48]
    mov r10,[rsp+56]
    mov r8,[rsp+64]
    mov r9,[rsp+72]
    cmp qword ptr [rsp+120],0
    jne .Linvoke
    mov rax,[r13]
    syscall
    jmp .Lfeedback
.Linvoke:
    mov rcx,r10
    cmp qword ptr [rsp+120],2
    je .Lscalar_call
    mov r11,[r13]
    call r11
    jmp .Lafter_call
.Lscalar_call:
    .byte 0xe8
scalar_hole:
    .long 0
.Lafter_call:
    mov eax,eax
    jmp .Lfeedback
.Laddress:
    mov rax,[r13]
    cmp rax,rbp
    jae .Lbad
    add rax,r13
    jmp .Lfeedback
.Lallocate:
    mov rdi,[r13]
    call malloc
    jmp .Lfeedback
.Lfree:
    mov rdi,[r13]
    call free
    xor eax,eax
    jmp .Lfeedback
.Lcopy:
    mov rax,[r13]
    cmp rax,3
    ja .Lbad
    mov rsi,[r13+8]
    add rsi,[rsp+rax*8]
    mov rax,[r13+16]
    cmp rax,3
    ja .Lbad
    mov rdi,[r13+24]
    add rdi,[rsp+rax*8]
    mov rcx,[r13+32]
    cld
    rep movsb
    xor eax,eax
    jmp .Lfeedback
.Lfeedback:
    mov [r13+448],rax
    jmp .Lloop
.Lreturn:
    test eax,eax
    jne .Lepilogue
    mov rdi,[rsp+112]
    mov rsi,r13
    mov ecx,128
    cld
    rep movsb
.Lepilogue:
    add rsp,136
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbp
    pop rbx
    ret
.size hia_background_business_repr,.-hia_background_business_repr
.section .note.GNU-stack,"",@progbits
