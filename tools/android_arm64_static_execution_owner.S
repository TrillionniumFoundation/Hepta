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
    sub sp, sp, #96
    stp x19, x20, [sp, #0]
    stp x21, x22, [sp, #16]
    stp x23, x24, [sp, #32]
    stp x25, x26, [sp, #48]
    stp x27, x28, [sp, #64]
    stp x29, x30, [sp, #80]
    adrp x9, observer_context
    str x0, [x9, :lo12:observer_context]
    mov x10, sp
    str x10, [x0, #64]
    str x18, [x0, #168]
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
    blr x16
    adrp x9, observer_context
    ldr x9, [x9, :lo12:observer_context]
    str x0, [x9, #56]
    mov x10, sp
    str x10, [x9, #72]
    stp x19, x20, [x9, #80]
    stp x21, x22, [x9, #96]
    stp x23, x24, [x9, #112]
    stp x25, x26, [x9, #128]
    stp x27, x28, [x9, #144]
    str x29, [x9, #160]
    str x18, [x9, #176]
    ldr x10, [x9, #64]
    mov sp, x10
    ldp x19, x20, [sp, #0]
    ldp x21, x22, [sp, #16]
    ldp x23, x24, [sp, #32]
    ldp x25, x26, [sp, #48]
    ldp x27, x28, [sp, #64]
    ldp x29, x30, [sp, #80]
    add sp, sp, #96
    ret
.size observe_leaf, .-observe_leaf
.section .note.GNU-stack,"",%progbits


// Run the unchanged integer observer on the owner's private 64 KiB RW stack.
// x1 is the checked aligned top. x19 retains the original C SP across the
// original observer, which itself saves/restores all integer callee state.
.section .text.observe_static_leaf,"ax",%progbits
.p2align 2
.global observe_static_leaf
.type observe_static_leaf,%function
observe_static_leaf:
    stp x19, x30, [sp, #-16]!
    mov x19, sp
    mov sp, x1
    bl observe_leaf
    mov sp, x19
    ldp x19, x30, [sp], #16
    ret
.size observe_static_leaf, .-observe_static_leaf
.section .note.GNU-stack,"",%progbits
