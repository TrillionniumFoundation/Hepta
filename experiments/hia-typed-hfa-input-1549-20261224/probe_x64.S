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
    mov %rsp,64(%rdi)
    movabs $0x13579bdf24680001,%rbx
    movabs $0x13579bdf24680002,%rbp
    movabs $0x13579bdf24680003,%r12
    movabs $0x13579bdf24680004,%r13
    movabs $0x13579bdf24680005,%r14
    movabs $0x13579bdf24680006,%r15
#if WIDTH==32
    movq 0(%rdi),%xmm0
    movq 16(%rdi),%xmm1
    movq 32(%rdi),%xmm2
#else
    movq 0(%rdi),%xmm0
    movq 8(%rdi),%xmm1
    movq 16(%rdi),%xmm2
    movq 24(%rdi),%xmm3
    movq 32(%rdi),%xmm4
    movq 40(%rdi),%xmm5
#endif
    call typed_entry
    mov (%rsp),%rdi
#if WIDTH==32
    movq %xmm0,48(%rdi)
    movq $0,56(%rdi)
#else
    movq %xmm0,48(%rdi)
    movq %xmm1,56(%rdi)
#endif
    mov %rsp,72(%rdi)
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
    movq $1,80(%rdi)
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
