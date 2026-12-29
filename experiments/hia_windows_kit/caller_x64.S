# Linux x86-64 harness for the exact Microsoft x64 C caller and HIA leaf.
# One eight-byte record per call. Six byte arguments, high-bit flag, zero.
.section .bss
.balign 16
buffer: .skip 1048577

.text
.globl _start
.type _start,@function
_start:
    leaq buffer(%rip), %r12
    movq %r12, %r13
    movl $1048577, %r14d
.Lread:
    xorl %eax, %eax
    xorl %edi, %edi
    movq %r13, %rsi
    movq %r14, %rdx
    syscall
    testq %rax, %rax
    js .Lfail
    jz .Lready
    addq %rax, %r13
    subq %rax, %r14
    jne .Lread
    jmp .Lfail
.Lready:
    cmpq %r12, %r13
    je .Lfail
    testq $7, %r13
    jne .Lfail
    movq %r12, %r14
    testq $15, %rsp
    jne .Lfail
    subq $48, %rsp
    movq %rsp, %r15
.Lcall:
    cmpb $0, 7(%r12)
    jne .Lfail
    movzbq 6(%r12), %r11
    cmpq $1, %r11
    ja .Lfail
    negq %r11
    shlq $8, %r11
    movzbq 0(%r12), %rcx
    movzbq 1(%r12), %rdx
    movzbq 2(%r12), %r8
    movzbq 3(%r12), %r9
    orq %r11, %rcx
    orq %r11, %rdx
    orq %r11, %r8
    orq %r11, %r9
    movzbq 4(%r12), %rax
    orq %r11, %rax
    movq %rax, 32(%rsp)
    movzbq 5(%r12), %rax
    orq %r11, %rax
    movq %rax, 40(%rsp)
    call combine
    cmpq %rsp, %r15
    jne .Lfail
    cmpq $255, %rax
    ja .Lfail
    movb %al, (%r14)
    incq %r14
    addq $8, %r12
    cmpq %r13, %r12
    jne .Lcall
    addq $48, %rsp
    leaq buffer(%rip), %rsi
    subq %rsi, %r14
.Lwrite:
    movl $1, %eax
    movl $1, %edi
    movq %r14, %rdx
    syscall
    testq %rax, %rax
    jle .Lfail
    addq %rax, %rsi
    subq %rax, %r14
    jne .Lwrite
    xorl %edi, %edi
    jmp .Lexit
.Lfail:
    movl $2, %edi
.Lexit:
    movl $60, %eax
    syscall
.size _start, .-_start
.section .note.GNU-stack,"",@progbits
