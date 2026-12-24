// Independent conformance caller. HIA divide body is a direct supplied .o.
#ifdef __APPLE__
.section __TEXT,__text,regular,pure_instructions
.globl _observe_divide
_observe_divide:
#else
.text
.globl observe_divide
.type observe_divide,%function
observe_divide:
#endif
    sub sp, sp, #160
    stp x19, x20, [sp, #0]
    stp x21, x22, [sp, #16]
    stp x23, x24, [sp, #32]
    stp x25, x26, [sp, #48]
    stp x27, x28, [sp, #64]
    stp x29, x30, [sp, #80]
    stp d8, d9, [sp, #96]
    stp d10, d11, [sp, #112]
    stp d12, d13, [sp, #128]
    stp d14, d15, [sp, #144]
#ifdef __APPLE__
    adrp x9, _division_context@PAGE
    str x0, [x9, _division_context@PAGEOFF]
#else
    adrp x9, division_context
    str x0, [x9, :lo12:division_context]
#endif
    mov x10, sp
    str x10, [x0, #24]
    str x18, [x0, #40]
.macro marker reg, low
    movz \reg, #\low
    movk \reg, #0x2468, lsl #16
    movk \reg, #0x9bdf, lsl #32
    movk \reg, #0x1357, lsl #48
.endmacro
    marker x19, 19
    marker x20, 20
    marker x21, 21
    marker x22, 22
    marker x23, 23
    marker x24, 24
    marker x25, 25
    marker x26, 26
    marker x27, 27
    marker x28, 28
    marker x29, 29
    marker x14, 8
    fmov d8, x14
    marker x14, 9
    fmov d9, x14
    marker x14, 10
    fmov d10, x14
    marker x14, 11
    fmov d11, x14
    marker x14, 12
    fmov d12, x14
    marker x14, 13
    fmov d13, x14
    marker x14, 14
    fmov d14, x14
    marker x14, 15
    fmov d15, x14
    movz x10, #0xa000, lsl #16
    msr nzcv, x10
    mrs x10, nzcv
    str x10, [x0, #56]
    mov x9, x0
    ldr x16, [x9, #0]
    ldr x0, [x9, #8]
    blr x16
1:
    mrs x11, nzcv
    adr x10, 1b
    cmp x30, x10
    b.ne 2f
#ifdef __APPLE__
    adrp x9, _division_context@PAGE
    ldr x9, [x9, _division_context@PAGEOFF]
#else
    adrp x9, division_context
    ldr x9, [x9, :lo12:division_context]
#endif
    str x0, [x9, #16]
    str x11, [x9, #64]
    mov x10, sp
    str x10, [x9, #32]
    str x18, [x9, #48]
    mov x10, #1
    str x10, [x9, #72]
    ldr x12, [x9, #24]
    mov x13, sp
    cmp x12, x13
    b.ne 2f
    marker x13, 19
    cmp x19, x13
    b.ne 2f
    marker x13, 20
    cmp x20, x13
    b.ne 2f
    marker x13, 21
    cmp x21, x13
    b.ne 2f
    marker x13, 22
    cmp x22, x13
    b.ne 2f
    marker x13, 23
    cmp x23, x13
    b.ne 2f
    marker x13, 24
    cmp x24, x13
    b.ne 2f
    marker x13, 25
    cmp x25, x13
    b.ne 2f
    marker x13, 26
    cmp x26, x13
    b.ne 2f
    marker x13, 27
    cmp x27, x13
    b.ne 2f
    marker x13, 28
    cmp x28, x13
    b.ne 2f
    marker x13, 29
    cmp x29, x13
    b.ne 2f
    fmov x14, d8
    marker x13, 8
    cmp x14, x13
    b.ne 2f
    fmov x14, d9
    marker x13, 9
    cmp x14, x13
    b.ne 2f
    fmov x14, d10
    marker x13, 10
    cmp x14, x13
    b.ne 2f
    fmov x14, d11
    marker x13, 11
    cmp x14, x13
    b.ne 2f
    fmov x14, d12
    marker x13, 12
    cmp x14, x13
    b.ne 2f
    fmov x14, d13
    marker x13, 13
    cmp x14, x13
    b.ne 2f
    fmov x14, d14
    marker x13, 14
    cmp x14, x13
    b.ne 2f
    fmov x14, d15
    marker x13, 15
    cmp x14, x13
    b.ne 2f
    mov x13, #1
    str x13, [x9, #80]
    ldp d8, d9, [sp, #96]
    ldp d10, d11, [sp, #112]
    ldp d12, d13, [sp, #128]
    ldp d14, d15, [sp, #144]
    ldp x19, x20, [sp, #0]
    ldp x21, x22, [sp, #16]
    ldp x23, x24, [sp, #32]
    ldp x25, x26, [sp, #48]
    ldp x27, x28, [sp, #64]
    ldp x29, x30, [sp, #80]
    add sp, sp, #160
    ret
2:
    brk #0x4449
#ifndef __APPLE__
.size observe_divide, .-observe_divide
.section .note.GNU-stack,"",%progbits
#endif
