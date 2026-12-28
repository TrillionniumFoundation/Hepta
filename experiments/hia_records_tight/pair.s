.intel_syntax noprefix
.text
    cld
    cmp rcx, 8
    jb .Lrepeat
    cmp rcx, 32
    ja .Lrepeat
    mov rax, [rsi]
    mov rdx, [rsi+rcx-8]
    mov [rdi], rax
    mov [rdi+rcx-8], rdx
    cmp rcx, 16
    jbe .Ldone
    mov rax, [rsi+8]
    mov rdx, [rsi+rcx-16]
    mov [rdi+8], rax
    mov [rdi+rcx-16], rdx
    jmp .Ldone
.Lrepeat:
    rep movsb
.Ldone:
