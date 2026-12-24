.text
.globl abi_probe
.type abi_probe,@function
abi_probe:
    push %rbx
    push %rbp
    push %r12
    push %r13
    push %r14
    push %r15
    sub $8,%rsp
    mov %rdi,(%rsp)
    mov %rsp,32(%rdi)
    movabs $0x13579bdf24680001,%rbx
    movabs $0x13579bdf24680002,%rbp
    movabs $0x13579bdf24680003,%r12
    movabs $0x13579bdf24680004,%r13
    movabs $0x13579bdf24680005,%r14
    movabs $0x13579bdf24680006,%r15
#if WIDTH==32
    movd 0(%rdi),%xmm0
    movd 8(%rdi),%xmm1
    movd 16(%rdi),%xmm2
#else
    movq 0(%rdi),%xmm0
    movq 8(%rdi),%xmm1
    movq 16(%rdi),%xmm2
#endif
    call typed_entry
#if WIDTH==32
    movd %xmm0,%eax
#else
    movq %xmm0,%rax
#endif
    mov (%rsp),%rdi
    mov %rax,24(%rdi)
    mov %rsp,40(%rdi)
    movabs $0x13579bdf24680001,%rax
    cmp %rax,%rbx
    jne .Lbad
    movabs $0x13579bdf24680002,%rax
    cmp %rax,%rbp
    jne .Lbad
    movabs $0x13579bdf24680003,%rax
    cmp %rax,%r12
    jne .Lbad
    movabs $0x13579bdf24680004,%rax
    cmp %rax,%r13
    jne .Lbad
    movabs $0x13579bdf24680005,%rax
    cmp %rax,%r14
    jne .Lbad
    movabs $0x13579bdf24680006,%rax
    cmp %rax,%r15
    jne .Lbad
    movq $1,48(%rdi)
    add $8,%rsp
    pop %r15
    pop %r14
    pop %r13
    pop %r12
    pop %rbp
    pop %rbx
    ret
.Lbad: ud2
.size abi_probe,.-abi_probe
.section .note.GNU-stack,"",@progbits
