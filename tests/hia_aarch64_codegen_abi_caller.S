/* Independent AAPCS64 test caller; never a compiler, seed, or HIA packer.
 * The two incbin members are complete programs actually emitted on target.
 * Each is called 1024 times in one process. The two explicit negative modes
 * corrupt caller state after a call to demonstrate real rejection paths.
 */
#ifndef ABI_MODE
#define ABI_MODE 0
#endif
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

.macro state
    movz x16, #0x60, lsl #16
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
    state
    mov x9, sp
    tst x9, #15
    b.ne .Lsp
    str x9, [x16]
    str x18, [x16, #8]
    mov x9, #2048
    str x9, [x16, #16]
    str xzr, [x16, #24]
    constant w9, 0xfffe0100
    str w9, [x16, #64]

.Lnext:
    state
    mov x9, #-1
    str x9, [x16, #80]
    .irp reg,19,20,21,22,23,24,25,26,27,28,29
        mov x\reg, #(4096 + \reg)
    .endr
    .irp reg,8,9,10,11,12,13,14,15
        mov x9, #(32768 + \reg)
        fmov d\reg, x9
    .endr
    add x0, x16, #64
    mov x1, #4
    add x2, x16, #80
    mov x3, #4
    add x4, x16, #1, lsl #12
    mov x5, #4096
    ldr x9, [x16, #16]
    cmp x9, #1024
    b.ls .Lchanged
    bl .Loriginal_image
    b .Lreturned
.Lchanged:
    bl .Lchanged_image
.Lreturned:
    .if ABI_MODE == 1
        sub sp, sp, #16
    .endif
    .if ABI_MODE == 2
        mov x19, #0
    .endif
    state
    mov x9, sp
    ldr x10, [x16]
    cmp x9, x10
    b.ne .Lsp
    tst x9, #15
    b.ne .Lsp
    ldr x10, [x16, #8]
    cmp x18, x10
    b.ne .Lplatform
    .irp reg,19,20,21,22,23,24,25,26,27,28,29
        mov x9, #(4096 + \reg)
        cmp x\reg, x9
        b.ne .Lsaved
    .endr
    .irp reg,8,9,10,11,12,13,14,15
        mov x9, #(32768 + \reg)
        fmov x10, d\reg
        cmp x10, x9
        b.ne .Lsimd
    .endr
    cmp x0, #4
    b.ne .Lresult
    ldr w10, [x16, #80]
    constant w9, 0xa5a45b5a
    cmp w10, w9
    b.ne .Loutput
    ldr w10, [x16, #84]
    mov w9, #-1
    cmp w10, w9
    b.ne .Lcanary
    ldr x9, [x16, #24]
    add x9, x9, #1
    str x9, [x16, #24]
    ldr x9, [x16, #16]
    subs x9, x9, #1
    str x9, [x16, #16]
    b.ne .Lnext
    movz x9, #0x3641
    movk x9, #0x4134, lsl #16
    movk x9, #0x4942, lsl #32
    movk x9, #0x0a31, lsl #48
    str x9, [x16, #32]
    ldr x9, [x16, #24]
    str x9, [x16, #40]
    mov x0, #1
    add x1, x16, #32
    mov x2, #16
    mov x8, #64
    svc #0
    cmp x0, #16
    b.ne .Lio
    mov x0, #0
    b .Lexit
.Lsp:       mov x0, #10
            b .Lexit
.Lplatform: mov x0, #11
            b .Lexit
.Lsaved:    mov x0, #12
            b .Lexit
.Lsimd:     mov x0, #13
            b .Lexit
.Lresult:   mov x0, #14
            b .Lexit
.Loutput:   mov x0, #15
            b .Lexit
.Lcanary:   mov x0, #16
            b .Lexit
.Lbounds:   mov x0, #17
            b .Lexit
.Lio:       mov x0, #4
.Lexit:
    mov x8, #93
    svc #0
    brk #0
.size _start, .-_start

.p2align 2
.global actual_original
.type actual_original,%function
actual_original:
.Loriginal_image:
    .incbin "original-transform.flat"
.size actual_original, .-actual_original

.p2align 2
.global actual_changed
.type actual_changed,%function
actual_changed:
.Lchanged_image:
    .incbin "changed-transform.flat"
.size actual_changed, .-actual_changed

.section .note.GNU-stack,"",%progbits
