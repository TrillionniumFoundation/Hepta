/* Independent Linux SysV observer of the actual Microsoft x64 callee. */
.text
.globl observe_win64_divide
.type observe_win64_divide,@function
observe_win64_divide:
    push %rbp
    push %rbx
    push %r12
    push %r13
    push %r14
    push %r15
    sub $56,%rsp
    mov %rdx,32(%rsp)
    mov %rsp,40(%rsp)
    stmxcsr 48(%rsp)
    fnstcw 52(%rsp)
    cld
    mov %rdi,%r11
    mov %rsi,%rcx
    movq $0x12345670,0(%rsp)
    movq $0x12345671,8(%rsp)
    movq $0x12345672,16(%rsp)
    movq $0x12345673,24(%rsp)
    movabs $0x9e3779b900000001,%rbx
    movabs $0x9e3779b900000002,%rbp
    movabs $0x9e3779b900000003,%rdi
    movabs $0x9e3779b900000004,%rsi
    movabs $0x9e3779b900000005,%r12
    movabs $0x9e3779b900000006,%r13
    movabs $0x9e3779b900000007,%r14
    movabs $0x9e3779b900000008,%r15
    movdqa marker6(%rip),%xmm6
    movdqa marker7(%rip),%xmm7
    movdqa marker8(%rip),%xmm8
    movdqa marker9(%rip),%xmm9
    movdqa marker10(%rip),%xmm10
    movdqa marker11(%rip),%xmm11
    movdqa marker12(%rip),%xmm12
    movdqa marker13(%rip),%xmm13
    movdqa marker14(%rip),%xmm14
    movdqa marker15(%rip),%xmm15
    call *%r11
    pushfq
    pop %r11
    mov 32(%rsp),%r10
    mov %r11,272(%r10)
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
    movdqu %xmm6,112(%r10)
    movdqu %xmm7,128(%r10)
    movdqu %xmm8,144(%r10)
    movdqu %xmm9,160(%r10)
    movdqu %xmm10,176(%r10)
    movdqu %xmm11,192(%r10)
    movdqu %xmm12,208(%r10)
    movdqu %xmm13,224(%r10)
    movdqu %xmm14,240(%r10)
    movdqu %xmm15,256(%r10)
    mov 48(%rsp),%r11d
    mov %r11d,280(%r10)
    stmxcsr 284(%r10)
    movzwl 52(%rsp),%r11d
    mov %r11w,288(%r10)
    fnstcw 290(%r10)
    cld
    add $56,%rsp
    pop %r15
    pop %r14
    pop %r13
    pop %r12
    pop %rbx
    pop %rbp
    ret
.size observe_win64_divide,.-observe_win64_divide
.section .rodata
.p2align 4
marker6:
    .quad 0x1122334400000006,0x5566778800000006
marker7:
    .quad 0x1122334400000007,0x5566778800000007
marker8:
    .quad 0x1122334400000008,0x5566778800000008
marker9:
    .quad 0x1122334400000009,0x5566778800000009
marker10:
    .quad 0x112233440000000a,0x556677880000000a
marker11:
    .quad 0x112233440000000b,0x556677880000000b
marker12:
    .quad 0x112233440000000c,0x556677880000000c
marker13:
    .quad 0x112233440000000d,0x556677880000000d
marker14:
    .quad 0x112233440000000e,0x556677880000000e
marker15:
    .quad 0x112233440000000f,0x556677880000000f
.section .note.GNU-stack,"",@progbits
