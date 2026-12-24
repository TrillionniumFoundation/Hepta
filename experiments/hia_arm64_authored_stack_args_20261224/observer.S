// Independent nine-u64 AAPCS64 caller, real ninth word at incoming SP.
.section .text.start,"ax",%progbits
.p2align 4
.global _start
.type _start,%function
_start:
    mov x29,xzr
    mov x30,xzr
    bl observer_main
    mov x8,#94
    svc #0
    brk #0
.size _start,.-_start
.section .text.observe_leaf,"ax",%progbits
.p2align 2
.global observe_leaf
.type observe_leaf,%function
observe_leaf:
    sub sp,sp,#128
    stp x19,x20,[sp,#16]
    stp x21,x22,[sp,#32]
    stp x23,x24,[sp,#48]
    stp x25,x26,[sp,#64]
    stp x27,x28,[sp,#80]
    stp x29,x30,[sp,#96]
    adrp x9,observer_context
    str x0,[x9,:lo12:observer_context]
    mov x10,sp
    str x10,[x0,#88]
    str x18,[x0,#192]
    mov x9,x0
.macro sentinel reg,low
    movz \reg,#\low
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
    ldr x16,[x9]
    ldp x0,x1,[x9,#8]
    ldp x2,x3,[x9,#24]
    ldp x4,x5,[x9,#40]
    ldp x6,x7,[x9,#56]
    ldr x10,[x9,#72]
    str x10,[sp]
    mov x10,#0x6b6b
    str x10,[sp,#8]
    blr x16
1:
    adr x10,1b
    cmp x30,x10
    b.ne 9f
    adrp x9,observer_context
    ldr x9,[x9,:lo12:observer_context]
    mov x10,sp
    ldr x11,[x9,#88]
    cmp x10,x11
    b.ne 9f
    ldr x10,[sp]
    ldr x11,[x9,#72]
    cmp x10,x11
    b.ne 9f
    ldr x10,[sp,#8]
    mov x11,#0x6b6b
    cmp x10,x11
    b.ne 9f
    str x0,[x9,#80]
    mov x10,sp
    str x10,[x9,#96]
    stp x19,x20,[x9,#104]
    stp x21,x22,[x9,#120]
    stp x23,x24,[x9,#136]
    stp x25,x26,[x9,#152]
    stp x27,x28,[x9,#168]
    str x29,[x9,#184]
    str x18,[x9,#200]
    ldp x19,x20,[sp,#16]
    ldp x21,x22,[sp,#32]
    ldp x23,x24,[sp,#48]
    ldp x25,x26,[sp,#64]
    ldp x27,x28,[sp,#80]
    ldp x29,x30,[sp,#96]
    add sp,sp,#128
    ret
9:  brk #0x6404
.size observe_leaf,.-observe_leaf
.section .note.GNU-stack,"",%progbits
