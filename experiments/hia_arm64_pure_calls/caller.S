// Copyright 2026 TrillionniumFoundation
// SPDX-License-Identifier: Apache-2.0
// Fixed Linux AArch64 test driver. x19 points to an immutable vector table.
// No imports. Only the final exit status is visible to the host.
.text
.globl _start
.type _start, %function
_start:
    adr x19, samples
    mov x20, sp
    ldp x21, x22, [x19], #16
.Lnext:
    ldp x0, x1, [x19], #16
    ldr x23, [x19], #8
    bl SUBJECT
    cmp sp, x20
    b.ne .Lbad
    and x0, x0, x22
    cmp x0, x23
    b.ne .Lbad
    subs x21, x21, #1
    b.ne .Lnext
    mov w0, #0
    b .Ldone
.Lbad:
    mov w0, #1
.Ldone:
    mov x8, #93
    svc #0
.size _start, .-_start
.balign 128
.section .samples,"a",%progbits
samples:
    .incbin "samples.bin"
