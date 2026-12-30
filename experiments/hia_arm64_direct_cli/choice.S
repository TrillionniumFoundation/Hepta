// Copyright 2026 TrillionniumFoundation
// SPDX-License-Identifier: Apache-2.0
// Verification only. The independent layout uses the first byte of module 7.
.text
    cmp x1,#256,lsl #12
    b.hi outer_source
    cmp x1,#4
    b.ls platform
    ldr w6,[x0]
    movz w7,#0x6c63
    movk w7,#0x0a69,lsl #16
    cmp w6,w7
    b.ne platform
    add x0,x0,#4
    sub x1,x1,#4
    movz x3,#16,lsl #16
    mov x5,x3
    b assembler
platform:
    .space 200
outer_source:
    .space 2579536-8192-256
assembler:
    nop
