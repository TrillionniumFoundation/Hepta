
.text
.globl check_entry
.type check_entry,@function
check_entry:
    push %rbp
    push %rbx
    push %r12
    push %r13
    push %r14
    push %r15
    sub $24,%rsp
    mov 80(%rsp),%rax
    mov %rax,0(%rsp)
    mov %rsp,8(%rsp)
    mov %rdi,%r11
    mov %rsi,%rdi
    mov %rdx,%rsi
    mov %rcx,%rdx
    mov %r8,%rcx
    mov %r9,%r8
    movabs $0x123456789abcdef0,%rbp
    movabs $0x9876543210fedcba,%rbx
    movabs $0x8000000000000001,%r12
    movabs $0xfedcba9876543210,%r13
    movabs $0xaabbccddaabbccdd,%r14
    movabs $0x1111222233334444,%r15
    movabs $0xfeedfacecafebabe,%r9
    movabs $0x1122334455667788,%r10
    call *%r11
    cmp %rsp,8(%rsp)
    jne .Lbad
    pushfq
    pop %rcx
    test $0x400,%rcx
    jne .Lbad
    mov 0(%rsp),%rcx
    mov %rax,(%rcx)
    movabs $0x123456789abcdef0,%rcx
    cmp %rcx,%rbp
    jne .Lbad
    movabs $0x9876543210fedcba,%rcx
    cmp %rcx,%rbx
    jne .Lbad
    movabs $0x8000000000000001,%rcx
    cmp %rcx,%r12
    jne .Lbad
    movabs $0xfedcba9876543210,%rcx
    cmp %rcx,%r13
    jne .Lbad
    movabs $0xaabbccddaabbccdd,%rcx
    cmp %rcx,%r14
    jne .Lbad
    movabs $0x1111222233334444,%rcx
    cmp %rcx,%r15
    jne .Lbad
    mov $1,%eax
    jmp .Ldone
.Lbad:
    xor %eax,%eax
.Ldone:
    add $24,%rsp
    pop %r15
    pop %r14
    pop %r13
    pop %r12
    pop %rbx
    pop %rbp
    ret
.size check_entry,.-check_entry
.section .note.GNU-stack,"",@progbits
