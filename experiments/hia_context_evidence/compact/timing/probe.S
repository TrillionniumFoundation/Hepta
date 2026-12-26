# SysV test caller. Return UINT64_MAX on any preserved-register or direction-flag mismatch.
.text
.globl checked_call
.type checked_call, @function
checked_call:
    pushq %rbx
    pushq %rbp
    pushq %r12
    pushq %r13
    pushq %r14
    pushq %r15
    subq $8, %rsp
    movq %rsp, (%rsp)
    movq %rdi, %r11
    movq %rsi, %r10
    movq $1001, %rbx
    movq $1002, %rbp
    movq $1003, %r12
    movq $1004, %r13
    movq $1005, %r14
    movq $1006, %r15
    movq 0(%r10), %rdi
    movq 8(%r10), %rsi
    movq 16(%r10), %rdx
    movq 24(%r10), %rcx
    movq 32(%r10), %r8
    movq 40(%r10), %r9
    testq $15, %rsp
    jnz .Lbad
    call *%r11
    pushfq
    popq %r11
    cld
    testq $1024, %r11
    jnz .Lbad
    cmpq %rsp, (%rsp)
    jne .Lbad
    cmpq $1001, %rbx
    jne .Lbad
    cmpq $1002, %rbp
    jne .Lbad
    cmpq $1003, %r12
    jne .Lbad
    cmpq $1004, %r13
    jne .Lbad
    cmpq $1005, %r14
    jne .Lbad
    cmpq $1006, %r15
    je .Ldone
.Lbad:
    movq $-1, %rax
.Ldone:
    addq $8, %rsp
    popq %r15
    popq %r14
    popq %r13
    popq %r12
    popq %rbp
    popq %rbx
    ret
.size checked_call, .-checked_call
.section .note.GNU-stack,"",@progbits
