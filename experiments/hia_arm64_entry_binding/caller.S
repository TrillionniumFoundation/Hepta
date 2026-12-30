// Copyright 2026 TrillionniumFoundation
// SPDX-License-Identifier: Apache-2.0
// Freestanding Linux AArch64. Only synthetic integer arithmetic and stdout.
.text
.global _start
_start:
    mov x19, sp
    mov x20, #20
    mov x21, #21
    mov x22, #22
    mov x23, #23
    mov x24, #24
    mov x25, #25
    mov x26, #26
    mov x27, #27
    mov x28, #28
    mov x29, #29
    adr x0, input
    mov x1, #8
    adr x2, output
    mov x3, #16
    adr x4, work
    mov x5, #24
    bl hia_probe
    cmp sp, x19
    b.ne failed
    cmp x20, #20
    ccmp x21, #21, #0, eq
    ccmp x22, #22, #0, eq
    ccmp x23, #23, #0, eq
    ccmp x24, #24, #0, eq
    ccmp x25, #25, #0, eq
    ccmp x26, #26, #0, eq
    ccmp x27, #27, #0, eq
    ccmp x28, #28, #0, eq
    ccmp x29, #29, #0, eq
    b.ne failed
    adr x1, result
    str w0, [x1]
    mov x0, #1
    mov x2, #48
    mov x8, #64
    svc #0
    cmp x0, #48
    b.ne failed
    mov x0, #0
    b exit
failed:
    mov x0, #1
exit:
    mov x8, #93
    svc #0
.balign 8
input:
    .quad -8
.data
.balign 8
result:
    .word 0, 0x5aa55aa5
output:
    .quad 7, 23
work:
    .quad 11, 37, 41
.section .note.GNU-stack,"",@progbits
