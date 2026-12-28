.intel_syntax noprefix
.text
    cld
    cmp rcx, 16
    jb .Lsmall
    cmp rcx, 64
    ja .Lrepeat
    movdqu xmm0, [rsi]
    movdqu xmm1, [rsi+rcx-16]
    movdqu [rdi], xmm0
    movdqu [rdi+rcx-16], xmm1
    cmp rcx, 32
    jbe .Ldone
    movdqu xmm0, [rsi+16]
    movdqu xmm1, [rsi+rcx-32]
    movdqu [rdi+16], xmm0
    movdqu [rdi+rcx-32], xmm1
    jmp .Ldone
.Lsmall:
    cmp rcx, 8
    jb .Lrepeat
    mov rax, [rsi]
    mov rdx, [rsi+rcx-8]
    mov [rdi], rax
    mov [rdi+rcx-8], rdx
    jmp .Ldone
.Lrepeat:
    rep movsb
.Ldone:
