// Freestanding entry. The return value from observer_main becomes the exit status.
.section .text.start,"ax",%progbits
.p2align 4
.global _start
.type _start,%function
_start:
    mov x29, xzr
    mov x30, xzr
    bl observer_main
    mov x8, #94
    svc #0
    brk #0
.size _start, .-_start

// Same-repository original observer body, a699bd035ec66bb185f4975e9060b19835649ded,
// blob 206f32fb2f4ed535eb234fd434b6d54a82474395. No license notice removed.
// Independent Linux AArch64 integer observer. x18 is read, never assigned.
.section .text.observe_leaf,"ax",%progbits
.p2align 2
.global observe_leaf
.type observe_leaf,%function
observe_leaf:
    // Independent synthetic caller: reserve the complete real stack
    // frame, initialize the future 64-byte callee scratch and both
    // surrounding canaries, then release only the lower 80 bytes
    // before actual BLR. The callee may allocate precisely its 64B.
    sub sp, sp, #192
    movz x10, #0x6d6d
    movk x10, #0x6d6d, lsl #16
    movk x10, #0x6d6d, lsl #32
    movk x10, #0x6d6d, lsl #48
    stp x10, x10, [sp, #0]
    stp x10, x10, [sp, #80]
    movz x10, #0xa5a5
    movk x10, #0xa5a5, lsl #16
    movk x10, #0xa5a5, lsl #32
    movk x10, #0xa5a5, lsl #48
    stp x10, x10, [sp, #16]
    stp x10, x10, [sp, #32]
    stp x10, x10, [sp, #48]
    stp x10, x10, [sp, #64]
    add sp, sp, #80
    stp x19, x20, [sp, #16]
    stp x21, x22, [sp, #32]
    stp x23, x24, [sp, #48]
    stp x25, x26, [sp, #64]
    stp x27, x28, [sp, #80]
    stp x29, x30, [sp, #96]
    adrp x9, observer_context
    str x0, [x9, :lo12:observer_context]
    mov x10, sp
    str x10, [x0, #72]
    str x18, [x0, #176]
    mov x9, x0
.macro sentinel reg, low
    movz \reg, #\low
    movk \reg, #0x2468, lsl #16
    movk \reg, #0x9bdf, lsl #32
    movk \reg, #0x1357, lsl #48
.endmacro
    sentinel x19, 19
    sentinel x20, 20
    sentinel x21, 21
    sentinel x22, 22
    sentinel x23, 23
    sentinel x24, 24
    sentinel x25, 25
    sentinel x26, 26
    sentinel x27, 27
    sentinel x28, 28
    sentinel x29, 29
    ldr x16, [x9, #0]
    ldp x0, x1, [x9, #8]
    ldp x2, x3, [x9, #24]
    ldp x4, x5, [x9, #40]
    ldr x6, [x9, #56]
    blr x16
    // Observe actual returned X30 before other work.
1:
    adr x10, 1b
    cmp x30, x10
    b.eq 2f
    brk #0x4c52
2:
    adrp x9, observer_context
    ldr x9, [x9, :lo12:observer_context]
    str x0, [x9, #64]
    mov x10, sp
    str x10, [x9, #80]
    stp x19, x20, [x9, #88]
    stp x21, x22, [x9, #104]
    stp x23, x24, [x9, #120]
    stp x25, x26, [x9, #136]
    stp x27, x28, [x9, #152]
    str x29, [x9, #168]
    str x18, [x9, #184]
    // Refuse a wrong returned SP before touching the scratch area.
    ldr x10, [x9, #72]
    mov x11, sp
    cmp x10, x11
    b.ne 4f
    // Reacquire the full 192-byte observer frame before reading the
    // private scratch and both guard canaries. No reads below current SP.
    sub sp, sp, #80
    movz x13, #0x6d6d
    movk x13, #0x6d6d, lsl #16
    movk x13, #0x6d6d, lsl #32
    movk x13, #0x6d6d, lsl #48
    ldp x11, x12, [sp, #0]
    cmp x11, x13
    b.ne 4f
    cmp x12, x13
    b.ne 4f
    ldp x11, x12, [sp, #80]
    cmp x11, x13
    b.ne 4f
    cmp x12, x13
    b.ne 4f
    ldp x11, x12, [sp, #16]
    stp x11, x12, [x9, #192]
    ldp x11, x12, [sp, #32]
    stp x11, x12, [x9, #208]
    ldp x11, x12, [sp, #48]
    stp x11, x12, [x9, #224]
    ldp x11, x12, [sp, #64]
    stp x11, x12, [x9, #240]
    ldp x19, x20, [sp, #96]
    ldp x21, x22, [sp, #112]
    ldp x23, x24, [sp, #128]
    ldp x25, x26, [sp, #144]
    ldp x27, x28, [sp, #160]
    ldp x29, x30, [sp, #176]
    add sp, sp, #192
    ret
4:
    brk #0x5350
.size observe_leaf, .-observe_leaf
.section .note.GNU-stack,"",%progbits
