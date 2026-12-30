// Copyright 2026 TrillionniumFoundation
// SPDX-License-Identifier: Apache-2.0
// Consume one private test frame prepared from the fixed fixtures.
.text
.global _start
_start:
    mov x19, #0x1000000
    mov sp, x19
    mov x20, #0x1000000
    mov x21, x20
    mov x22, #0x800000
read_more:
    mov x0, #0
    mov x1, x21
    mov x2, x22
    mov x8, #63
    svc #0
    cmp x0, #0
    b.lt failed
    b.eq done
    add x21, x21, x0
    subs x22, x22, x0
    b.ne read_more
    b failed
done:
    sub x21, x21, x20
    cmp x21, #96
    b.lo failed
    ldr x1, [x20, #8]
    ldr x3, [x20, #16]
    ldr x5, [x20, #24]
    cmp x1, x21
    b.hs failed
    cmp x3, x21
    b.hs failed
    cmp x5, x21
    b.hs failed
    add x0, x20, #48
    add x2, x0, x1
    add x2, x2, #16
    add x4, x2, x3
    add x4, x4, #16
    add x6, x4, x5
    add x6, x6, #16
    sub x6, x6, x20
    cmp x6, x21
    b.ne failed
    bl hia_case
    cmp sp, x19
    b.ne failed
    str w0, [x20]
send:
    mov x0, #1
    mov x1, x20
    mov x2, x21
    mov x8, #64
    svc #0
    cmp x0, #0
    b.le failed
    add x20, x20, x0
    subs x21, x21, x0
    b.ne send
    mov x0, #0
    b exit
failed:
    mov x0, #1
exit:
    mov x8, #93
    svc #0
.section .note.GNU-stack,"",@progbits
