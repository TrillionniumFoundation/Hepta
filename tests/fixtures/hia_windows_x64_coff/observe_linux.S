/* Explicit Linux SysV caller -> Win64 register/shadow-space observer.
 * This is a test harness, not product HIA compilation or a Windows loader. */
.text
.globl observe_win64_leaf
.type observe_win64_leaf,@function
observe_win64_leaf:
    push %rbp
    push %rbx
    push %r12
    push %r13
    push %r14
    push %r15
    sub $56,%rsp
    mov %r9,32(%rsp)
    mov %rsp,40(%rsp)
    movq $0x12345670,0(%rsp)
    movq $0x12345671,8(%rsp)
    movq $0x12345672,16(%rsp)
    movq $0x12345673,24(%rsp)
    mov %rdi,%r11
    mov %r8,%r9
    mov %rcx,%r8
    mov %rsi,%rcx
    /* RDX already holds the second argument. Pre-CALL stack is 16-byte aligned. */
    movabs $0x9e3779b900000001,%rbx
    movabs $0x9e3779b900000002,%rbp
    movabs $0x9e3779b900000003,%rdi
    movabs $0x9e3779b900000004,%rsi
    movabs $0x9e3779b900000005,%r12
    movabs $0x9e3779b900000006,%r13
    movabs $0x9e3779b900000007,%r14
    movabs $0x9e3779b900000008,%r15
    call *%r11
    /* Same RSP is expected after architectural RET. */
    mov 32(%rsp),%r10
    mov %rax,0(%r10)
    mov %rbx,8(%r10)
    mov %rbp,16(%r10)
    mov %rdi,24(%r10)
    mov %rsi,32(%r10)
    mov %r12,40(%r10)
    mov %r13,48(%r10)
    mov %r14,56(%r10)
    mov %r15,64(%r10)
    mov %rsp,%r11
    sub 40(%rsp),%r11
    mov %r11,72(%r10)
    mov 0(%rsp),%r11
    mov %r11,80(%r10)
    mov 8(%rsp),%r11
    mov %r11,88(%r10)
    mov 16(%rsp),%r11
    mov %r11,96(%r10)
    mov 24(%rsp),%r11
    mov %r11,104(%r10)
    add $56,%rsp
    pop %r15
    pop %r14
    pop %r13
    pop %r12
    pop %rbx
    pop %rbp
    ret
.size observe_win64_leaf,.-observe_win64_leaf
.section .note.GNU-stack,"",@progbits
