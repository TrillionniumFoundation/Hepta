# Fixed x86-64 buffer/syscall carrier for five independently compiled HIA owners.
# No JSON, module-name, signature, instruction, symbol or relocation policy is
# implemented here. The output is written only after every owner has completed.
.section .text
.global _start, workspace_hole, admission_hole, projector_hole, module_hole, linker_hole
_start:
    cmpq $2, (%rsp)
    jne usage
    movq 16(%rsp), %r15
    xorl %r14d, %r14d
entry_length:
    cmpq $128, %r14
    ja usage
    cmpb $0, (%r15,%r14)
    je entry_ready
    incq %r14
    jmp entry_length
entry_ready:
    testq %r14, %r14
    jz usage
    xorl %edi, %edi
    movl $MAPPING_BYTES, %esi
    movl $3, %edx
    movl $0x22, %r10d
    movq $-1, %r8
    xorl %r9d, %r9d
    movl $9, %eax
    syscall
    cmpq $-4095, %rax
    jae io
    movq %rax, %r12
    movq %r14, META+8(%r12)
    xorl %r13d, %r13d
read_input:
    xorl %eax, %eax
    xorl %edi, %edi
    leaq (%r12,%r13), %rsi
    movl $WIRE_LIMIT+1, %edx
    subq %r13, %rdx
    syscall
    cmpq $-4, %rax
    je read_input
    testq %rax, %rax
    js io
    jz resolve_workspace
    addq %rax, %r13
    cmpq $WIRE_LIMIT, %r13
    ja space
    jmp read_input
resolve_workspace:
    movq %r13, META(%r12)
    movq %r12, %rdi
    movq %r13, %rsi
    leaq JSON_OFFSET(%r12), %rdx
    movl $JSON_BYTES, %ecx
    leaq WORK_OFFSET(%r12), %r8
    movl $WORKSPACE_BYTES, %r9d
    .byte 0xe8
workspace_hole: .long 0
    cmpl $0xfffffffe, %eax
    je space
    cmpl $0xffffffee, %eax
    je space
    testl %eax, %eax
    jz invalid
    cmpl $WIRE_LIMIT, %eax
    ja invalid
    movl %eax, %r13d
    leaq WORK_OFFSET(%r12), %rdi
    xorl %eax, %eax
    movl $CORE_BYTES, %ecx
    cld
    rep stosb
    leaq JSON_OFFSET(%r12), %rdi
    movq %r13, %rsi
    leaq WORK_OFFSET(%r12), %rdx
    movl $CORE_STATE, %ecx
    leaq WORK_OFFSET+CORE_STATE(%r12), %r8
    movl $CORE_ARENA, %r9d
    .byte 0xe8
admission_hole: .long 0
    cmpl $0xfffffffe, %eax
    je space
    testl %eax, %eax
    jnz invalid
    leaq WORK_OFFSET(%r12), %rdi
    xorl %eax, %eax
    movl $PROJECTOR_BYTES, %ecx
    rep stosb
    movq META+8(%r12), %rcx
    movq %rcx, WORK_OFFSET+PROJECTOR_CONFIG(%r12)
    movq %r15, %rsi
    leaq WORK_OFFSET+PROJECTOR_CONFIG+8(%r12), %rdi
    rep movsb
    movq %r12, %rdi
    movq META(%r12), %rsi
    leaq FRAMES_OFFSET(%r12), %rdx
    movl $JSON_BYTES, %ecx
    leaq WORK_OFFSET(%r12), %r8
    movl $PROJECTOR_BYTES, %r9d
    .byte 0xe8
projector_hole: .long 0
    cmpl $0xfffffffe, %eax
    je space
    cmpl $0xffffffee, %eax
    je space
    cmpl $32, %eax
    jb invalid
    cmpl $WIRE_LIMIT, %eax
    ja invalid
    movq %rax, META+16(%r12)
    leaq FRAMES_OFFSET(%r12), %rbx
    movabsq $0x3130535754414948, %rax
    cmpq %rax, (%rbx)
    jne invalid
    movq 8(%rbx), %rax
    testq %rax, %rax
    jz invalid
    cmpq $64, %rax
    ja invalid
    movq %rax, META+32(%r12)
    movq 16(%rbx), %rcx
    cmpq META+8(%r12), %rcx
    jne invalid
    addq $32, %rcx
    cmpq META+16(%r12), %rcx
    ja invalid
    cmpq $0, 24(%rbx)
    jne invalid
    movq %rcx, META+24(%r12)
    movq %rcx, META+48(%r12)
    movq %rbx, %rsi
    leaq LINK_OFFSET(%r12), %rdi
    rep movsb
    movabsq $0x31304b4e4c414948, %rax
    movq %rax, LINK_OFFSET(%r12)
    movq $0, META+40(%r12)
next_module:
    movq META+40(%r12), %rax
    cmpq META+32(%r12), %rax
    je link_modules
    movq META+24(%r12), %r13
    movq META+16(%r12), %rax
    subq %r13, %rax
    jc invalid
    cmpq $8, %rax
    jb invalid
    leaq FRAMES_OFFSET(%r12,%r13), %rbx
    movq (%rbx), %r14
    cmpq $64, %r14
    jb invalid
    cmpq $IMAGE_LIMIT, %r14
    ja invalid
    subq $8, %rax
    cmpq %rax, %r14
    ja invalid
    leaq 8(%r13,%r14), %rax
    movq %rax, META+56(%r12)
    leaq WORK_OFFSET(%r12), %rdi
    xorl %eax, %eax
    movl $IMAGE_LIMIT, %ecx
    rep stosb
    leaq 8(%rbx), %rdi
    movq %r14, %rsi
    leaq OBJECT_OFFSET(%r12), %rdx
    movl $IMAGE_LIMIT, %ecx
    leaq WORK_OFFSET(%r12), %r8
    movl $IMAGE_LIMIT, %r9d
    .byte 0xe8
module_hole: .long 0
    cmpl $0xfffffffe, %eax
    je space
    cmpl $64, %eax
    jb invalid
    cmpl $IMAGE_LIMIT, %eax
    ja invalid
    movl %eax, %r14d
    movq META+48(%r12), %r13
    leaq 8(%r13,%r14), %rax
    cmpq $WIRE_LIMIT, %rax
    ja space
    movq %rax, META+48(%r12)
    leaq LINK_OFFSET(%r12,%r13), %rdi
    movq %r14, (%rdi)
    addq $8, %rdi
    leaq OBJECT_OFFSET(%r12), %rsi
    movq %r14, %rcx
    rep movsb
    movq META+56(%r12), %rax
    movq %rax, META+24(%r12)
    incq META+40(%r12)
    jmp next_module
link_modules:
    movq META+24(%r12), %rax
    cmpq META+16(%r12), %rax
    jne invalid
    leaq WORK_OFFSET(%r12), %rdi
    xorl %eax, %eax
    movl $LINKER_STATE, %ecx
    rep stosb
    leaq LINK_OFFSET(%r12), %rdi
    movq META+48(%r12), %rsi
    leaq FINAL_OFFSET(%r12), %rdx
    movl $WIRE_LIMIT, %ecx
    leaq WORK_OFFSET(%r12), %r8
    movl $LINKER_STATE, %r9d
    .byte 0xe8
linker_hole: .long 0
    cmpl $0xfffffffe, %eax
    je space
    cmpl $64, %eax
    jb invalid
    cmpl $WIRE_LIMIT, %eax
    ja invalid
    movl %eax, %r14d
    leaq FINAL_OFFSET(%r12), %r13
write_output:
    testq %r14, %r14
    jz success
    movl $1, %eax
    movl $1, %edi
    movq %r13, %rsi
    movq %r14, %rdx
    syscall
    cmpq $-4, %rax
    je write_output
    testq %rax, %rax
    jle io
    addq %rax, %r13
    subq %rax, %r14
    jmp write_output
success: xorl %edi, %edi
    jmp exit
invalid: movl $2, %edi
    jmp exit
space: movl $3, %edi
    jmp exit
io: movl $4, %edi
    jmp exit
usage: movl $64, %edi
exit:
    movl $60, %eax
    syscall
    ud2
