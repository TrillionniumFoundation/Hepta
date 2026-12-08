/* Independent finite-caller entry. It sets and reads back the same native
 * limits before entering the byte-identical original C caller body. The C
 * compiler only renames that source's unique _start to this external callee.
 * This file is not a compiler, runtime policy, seed, or HIA packer. */
.text
.p2align 2
.global _start
.type _start,%function
.macro constant reg, value
    movz \reg, #(\value & 65535)
    movk \reg, #((\value >> 16) & 65535), lsl #16
.endm

.macro limit resource, value
    sub sp, sp, #16
    constant x9, \value
    stp x9, x9, [sp]
    mov x0, #0
    mov x1, #\resource
    mov x2, sp
    mov x3, #0
    mov x8, #261
    svc #0
    cbnz x0, .Lbounds
    mov x0, #0
    mov x1, #\resource
    mov x2, #0
    mov x3, sp
    mov x8, #261
    svc #0
    cbnz x0, .Lbounds
    constant x9, \value
    ldp x10, x11, [sp]
    cmp x9, x10
    b.ne .Lbounds
    cmp x9, x11
    b.ne .Lbounds
    add sp, sp, #16
.endm

_start:
    limit 0, 10
    limit 1, 16777216
    limit 3, 8388608
    limit 4, 0
    limit 7, 32
    limit 9, 268435456
    mov x0, #4
    mov x1, #0
    mov x2, #0
    mov x3, #0
    mov x4, #0
    mov x8, #167
    svc #0
    cbnz x0, .Lbounds
    mov x0, #3
    mov x8, #167
    svc #0
    cbnz x0, .Lbounds
    bl hia_finite_caller_start
    mov x0, #71
    b .Lexit
.Lbounds:
    mov x0, #70
.Lexit:
    mov x8, #93
    svc #0
    brk #0
.size _start, .-_start
.section .note.GNU-stack,"",%progbits
