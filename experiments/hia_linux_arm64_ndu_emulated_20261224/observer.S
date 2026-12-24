// Independent Linux AArch64 AAPCS64 caller of exactly eight argument words.
// No x18 assignment, no NZCV preservation claim (caller clobbered by ABI).
.text
.p2align 2
.global observe_ndu
.type observe_ndu,%function
observe_ndu:
    sub sp,sp,#176
    stp x19,x20,[sp,#0]
    stp x21,x22,[sp,#16]
    stp x23,x24,[sp,#32]
    stp x25,x26,[sp,#48]
    stp x27,x28,[sp,#64]
    stp x29,x30,[sp,#80]
    stp d8,d9,[sp,#96]
    stp d10,d11,[sp,#112]
    stp d12,d13,[sp,#128]
    stp d14,d15,[sp,#144]
    adrp x9,observer_context
    str x0,[x9,:lo12:observer_context]
    mov x9,x0
    mov x10,sp
    str x10,[x9,#80]
    str x18,[x9,#96]
    mov x10,#0x6b6b
    str x10,[sp,#168]
.macro sentinel reg,n
    movz \reg,#\n
    movk \reg,#0x2468,lsl #16
    movk \reg,#0x9bdf,lsl #32
    movk \reg,#0x1357,lsl #48
.endm
    sentinel x19,19
    sentinel x20,20
    sentinel x21,21
    sentinel x22,22
    sentinel x23,23
    sentinel x24,24
    sentinel x25,25
    sentinel x26,26
    sentinel x27,27
    sentinel x28,28
    sentinel x29,29
.macro fsentinel reg,n
    sentinel x10,\n
    fmov \reg,x10
.endm
    fsentinel d8,8
    fsentinel d9,9
    fsentinel d10,10
    fsentinel d11,11
    fsentinel d12,12
    fsentinel d13,13
    fsentinel d14,14
    fsentinel d15,15
    ldr x16,[x9]
    ldp x0,x1,[x9,#8]
    ldp x2,x3,[x9,#24]
    ldp x4,x5,[x9,#40]
    ldp x6,x7,[x9,#56]
    blr x16
1:
    adr x10,1b
    cmp x30,x10
    b.ne 9f
    adrp x9,observer_context
    ldr x9,[x9,:lo12:observer_context]
    str x0,[x9,#72]
    mov x10,sp
    str x10,[x9,#88]
    ldr x11,[x9,#80]
    cmp x10,x11
    b.ne 9f
    str x18,[x9,#104]
    stp x19,x20,[x9,#112]
    stp x21,x22,[x9,#128]
    stp x23,x24,[x9,#144]
    stp x25,x26,[x9,#160]
    stp x27,x28,[x9,#176]
    str x29,[x9,#192]
    stp d8,d9,[x9,#200]
    stp d10,d11,[x9,#216]
    stp d12,d13,[x9,#232]
    stp d14,d15,[x9,#248]
    ldr x10,[sp,#168]
    mov x11,#0x6b6b
    cmp x10,x11
    b.ne 9f
    ldp d8,d9,[sp,#96]
    ldp d10,d11,[sp,#112]
    ldp d12,d13,[sp,#128]
    ldp d14,d15,[sp,#144]
    ldp x19,x20,[sp,#0]
    ldp x21,x22,[sp,#16]
    ldp x23,x24,[sp,#32]
    ldp x25,x26,[sp,#48]
    ldp x27,x28,[sp,#64]
    ldp x29,x30,[sp,#80]
    add sp,sp,#176
    ret
9:  brk #0x4e44
.size observe_ndu,.-observe_ndu
.section .note.GNU-stack,"",%progbits
