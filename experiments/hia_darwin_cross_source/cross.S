// Copyright 2026 TrillionniumFoundation
// SPDX-License-Identifier: Apache-2.0
// Darwin LC_MAIN, stdin to stdout, only read and write imported through libSystem.
.text
Lmain:
    stp x29,x30,[sp,#-48]!
    mov x29,sp
    stp x19,x20,[sp,#16]
    stp x21,x28,[sp,#32]
    cmp w0,#1
    b.ne Largc
    adrp x28,0x680000
    mov x19,#0
    movz x20,#0x10,lsl #16
    add x20,x20,#1
Lmore:
    mov x0,#0
    add x1,x28,x19
    sub x2,x20,x19
    bl Lread
    tbnz x0,#63,Lerr
    cbz x0,Lreceived
    add x19,x19,x0
    cmp x19,x20
    b.lo Lmore
    mov w0,#74
    b Lreturn
Lreceived:
    mov x0,x28
    mov x1,x19
    add x2,x28,#0x110,lsl #12
    movz x3,#0xe0,lsl #16
    add x4,x28,#0xf10,lsl #12
    movz x5,#0x60,lsl #16
    bl Lf0
    cbz w0,Lbad
    cmp w0,#256,lsl #12
    b.hi Lbad
    mov w19,w0
    add x20,x28,#0x110,lsl #12
Lsend:
    mov x0,#1
    mov x1,x20
    mov x2,x19
    bl Lwrite
    cmp x0,#0
    b.le Lerr
    add x20,x20,x0
    subs x19,x19,x0
    b.ne Lsend
    mov w0,#0
    b Lreturn
Lerr:
    mov w0,#4
    b Lreturn
Largc:
    mov w0,#64
    b Lreturn
Lbad:
    mov w0,#75
Lreturn:
    ldp x21,x28,[sp,#32]
    ldp x19,x20,[sp,#16]
    ldp x29,x30,[sp],#48
    ret
