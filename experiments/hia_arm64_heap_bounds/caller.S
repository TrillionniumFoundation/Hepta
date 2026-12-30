// Copyright 2026 TrillionniumFoundation
// SPDX-License-Identifier: Apache-2.0
// Linux AArch64 harness for one fixed synthetic probe. Input table is local.
// STATUS, USED, TOUCHED and ZERO_OR per row. Only write(1) and exit.
.text
    adr x19, cases
    ldr x20, [x19], #8
    mov x21, sp
next:
    // Include one full page below the predicted deepest function.
    sub sp, sp, #1027, lsl #12
    mov x22, sp
    mov x3, sp
    mov x4, #0xaaaaaaaaaaaaaaaa
paint:
    str x4, [x3], #8
    cmp x3, x21
    b.lo paint
    mov sp, x21
    ldp x0, x1, [x19], #16
    bl probe
    cmp sp, x21
    b.ne failure
    cmp x11, x21
    b.ne failure
    sub x3, x21, #1024, lsl #12
    add x3, x3, #16
    cmp x10, x3
    b.lo failure
    cmp x10, x11
    b.hi failure
    sub x1, x10, x3
    mov x23, xzr
    mov sp, x22
check_zero:
    cmp x3, x10
    b.hs watermark
    ldrb w4, [x3], #1
    orr x23, x23, x4
    b check_zero
watermark:
    mov x4, #0xaaaaaaaaaaaaaaaa
scan:
    cmp x22, x21
    b.hs failure
    ldr x5, [x22]
    cmp x5, x4
    b.ne report
    add x22, x22, #8
    b scan
report:
    sub x2, x21, x22
    sub sp, x21, #32
    stp x0, x1, [sp]
    stp x2, x23, [sp,#16]
    mov x0, #1
    mov x1, sp
    mov x2, #32
    mov x8, #64
    svc #0
    mov sp, x21
    cmp x0, #32
    b.ne failure
    subs x20, x20, #1
    b.ne next
    mov x0, #0
    b exit
failure:
    mov x0, #1
exit:
    mov x8, #93
    svc #0
    .org 256
cases:
