/* SysV AMD64 observer.  Save our caller's nonvolatile registers, seed all six
 * for the candidate, and keep RSP 16-byte aligned immediately before CALL.
 * The ordinary C ABI does not promise canonical high bits for a u8 result. */
.text
.globl capture_affine_abi
.type capture_affine_abi,@function
capture_affine_abi:
    push %rbx
    push %rbp
    push %r12
    push %r13
    push %r14
    push %r15
    sub $40,%rsp
    mov %rdi,0(%rsp)
    mov %rsi,8(%rsp)
    mov %rdx,16(%rsp)
    mov %rsp,24(%rsp)
    stmxcsr 32(%rsp)
    fnstcw 36(%rsp)
    movabs $0x123456789abcdef0,%rbx
    movabs $0x23456789abcdef01,%rbp
    movabs $0x3456789abcdef012,%r12
    movabs $0x456789abcdef0123,%r13
    movabs $0x56789abcdef01234,%r14
    movabs $0x6789abcdef012345,%r15
    mov 8(%rsp),%rdi
    cld
    call *0(%rsp)
    mov 16(%rsp),%r10
    mov %rax,0(%r10)
    mov %rbx,8(%r10)
    mov %rbp,16(%r10)
    mov %r12,24(%r10)
    mov %r13,32(%r10)
    mov %r14,40(%r10)
    mov %r15,48(%r10)
    mov %rsp,56(%r10)
    mov 24(%rsp),%r11
    mov %r11,64(%r10)
    pushfq
    pop %r11
    mov %r11,72(%r10)
    mov 32(%rsp),%eax
    mov %rax,80(%r10)
    stmxcsr 32(%rsp)
    mov 32(%rsp),%eax
    mov %rax,88(%r10)
    movzwl 36(%rsp),%eax
    mov %rax,96(%r10)
    fnstcw 36(%rsp)
    movzwl 36(%rsp),%eax
    mov %rax,104(%r10)
    ldmxcsr 80(%r10)
    fldcw 96(%r10)
    cld
    add $40,%rsp
    pop %r15
    pop %r14
    pop %r13
    pop %r12
    pop %rbp
    pop %rbx
    ret
.size capture_affine_abi,.-capture_affine_abi
.section .note.GNU-stack,"",@progbits
