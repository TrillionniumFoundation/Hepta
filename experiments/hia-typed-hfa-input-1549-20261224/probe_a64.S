.text
.p2align 2
.global abi_probe
.type abi_probe,%function
abi_probe:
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
    str x0,[sp,#160]
    mov x9,sp
    str x9,[x0,#64]
    str x18,[sp,#168]
.macro mark reg, low
    movz \reg,#\low
    movk \reg,#0x2468,lsl #16
    movk \reg,#0x9bdf,lsl #32
    movk \reg,#0x1357,lsl #48
.endm
    mark x19,19
    mark x20,20
    mark x21,21
    mark x22,22
    mark x23,23
    mark x24,24
    mark x25,25
    mark x26,26
    mark x27,27
    mark x28,28
    mark x29,29
    mark x9,8
    fmov d8,x9
    mark x9,9
    fmov d9,x9
    mark x9,10
    fmov d10,x9
    mark x9,11
    fmov d11,x9
    mark x9,12
    fmov d12,x9
    mark x9,13
    fmov d13,x9
    mark x9,14
    fmov d14,x9
    mark x9,15
    fmov d15,x9
#if WIDTH==32
    ldr s0,[x0,#0]
    ldr s1,[x0,#4]
    ldr s2,[x0,#16]
    ldr s3,[x0,#20]
    ldr s4,[x0,#32]
    ldr s5,[x0,#36]
#else
    ldr d0,[x0,#0]
    ldr d1,[x0,#8]
    ldr d2,[x0,#16]
    ldr d3,[x0,#24]
    ldr d4,[x0,#32]
    ldr d5,[x0,#40]
#endif
    bl typed_entry
1:
    adr x9,1b
    cmp x9,x30
    b.ne .Lbad
    ldr x0,[sp,#160]
#if WIDTH==32
    fmov w9,s0
    fmov w10,s1
    orr x9,x9,x10,lsl #32
    str x9,[x0,#48]
    str xzr,[x0,#56]
#else
    str d0,[x0,#48]
    str d1,[x0,#56]
#endif
    mov x9,sp
    str x9,[x0,#72]
    ldr x9,[sp,#168]
    cmp x9,x18
    b.ne .Lbad
.macro chk reg, low
    mark x9,\low
    cmp \reg,x9
    b.ne .Lbad
.endm
    chk x19,19
    chk x20,20
    chk x21,21
    chk x22,22
    chk x23,23
    chk x24,24
    chk x25,25
    chk x26,26
    chk x27,27
    chk x28,28
    chk x29,29
    fmov x10,d8
    chk x10,8
    fmov x10,d9
    chk x10,9
    fmov x10,d10
    chk x10,10
    fmov x10,d11
    chk x10,11
    fmov x10,d12
    chk x10,12
    fmov x10,d13
    chk x10,13
    fmov x10,d14
    chk x10,14
    fmov x10,d15
    chk x10,15
    mov x9,#1
    str x9,[x0,#80]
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
.Lbad: brk #0x4650
.size abi_probe,.-abi_probe
.section .note.GNU-stack,"",%progbits
