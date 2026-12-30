// Copyright 2026 TrillionniumFoundation
// SPDX-License-Identifier: Apache-2.0
// Darwin LC_MAIN, stdin to stdout, only read and write imported through libSystem.
.text
Lmain:
    stp x29,x30,[sp,#-64]!
    mov x29,sp
    stp x19,x20,[sp,#16]
    stp x21,x28,[sp,#32]
    stp x22,x23,[sp,#48]
    mov x23,#0
    adrp x28,0x680000
    cmp w0,#1
    b.eq Ldirect
    cmp w0,#2
    b.ne Largc
    ldr x1,[x1,#8]
    ldrb w8,[x1,#0]
    cmp w8,#45
    b.ne Largc
    ldrb w8,[x1,#1]
    cmp w8,#45
    b.ne Largc
    ldrb w8,[x1,#2]
    cmp w8,#112
    b.ne Largc
    ldrb w8,[x1,#3]
    cmp w8,#105
    b.ne Largc
    ldrb w8,[x1,#4]
    cmp w8,#112
    b.ne Largc
    ldrb w8,[x1,#5]
    cmp w8,#101
    b.ne Largc
    ldrb w8,[x1,#6]
    cmp w8,#115
    b.ne Largc
    ldrb w8,[x1,#7]
    cmp w8,#0
    b.ne Largc
    movz x23,#0x195,lsl #16
    add x23,x28,x23
Lreceive_chunk:
    mov x0,#0
    movz x1,#0x194,lsl #16
    add x1,x28,x1
    movz x2,#1,lsl #16
    bl Lread
    tbnz x0,#63,Lerr
    mov x22,x0
Lframe:
    ldr x8,[x23,#24]
    cbnz x8,Ldone
    movz x0,#0x194,lsl #16
    add x0,x28,x0
    mov x1,x22
    mov x2,x28
    movz x3,#0x10,lsl #16
    mov x4,x23
    mov x5,#32
    bl _hia_mod22
    cbz w0,Ladvance
    cmp w0,#2
    b.lo Lbad
    movz x8,#4,lsl #16
    add x8,x8,#2
    cmp w0,w8
    b.hi Lbad
    mov w1,w0
    mov x0,x28
    b Lparse
Ladvance:
    cbnz x22,Lreceive_chunk
    b Ldone
Ldirect:
    mov x19,#0
    movz x20,#0x80,lsl #16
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
Llarge:
    mov w0,#74
    b Lreturn
Lreceived:
    mov x0,x28
    mov x1,x19
    cmp x1,#8
    b.lo Ldispatch
    sub x11,x1,#8
    cmp x11,#256,lsl #12
    b.hi Lboot
    ldr x8,[x0]
    movz x9,#0x6640
    movk x9,#0x6f72,lsl #16
    movk x9,#0x746e,lsl #32
    movk x9,#0xa31,lsl #48
    cmp x8,x9
    b.eq Ltool02
    movz x9,#0x6d40
    movk x9,#0x722d,lsl #16
    movk x9,#0x6765,lsl #32
    movk x9,#0xa31,lsl #48
    cmp x8,x9
    b.eq Ltool19
    movz x9,#0x7740
    movk x9,#0x6863,lsl #16
    movk x9,#0x6365,lsl #32
    movk x9,#0xa6b,lsl #48
    cmp x8,x9
    b.eq Ltool20
    movz x9,#0x7240
    movk x9,#0x6370,lsl #16
    movk x9,#0x762d,lsl #32
    movk x9,#0xa31,lsl #48
    cmp x8,x9
    b.eq Ltool21
Ldispatch:
    cmp x1,#256,lsl #12
    b.hi Llarge
    add x2,x28,#0x110,lsl #12
    movz x3,#0xe0,lsl #16
    add x4,x28,#0xf10,lsl #12
    movz x5,#0x60,lsl #16
    bl _hia_mod00
Loutput:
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
    cbnz x23,Lframe
Ldone:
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
    ldp x22,x23,[sp,#48]
    ldp x21,x28,[sp,#32]
    ldp x19,x20,[sp,#16]
    ldp x29,x30,[sp],#64
    ret
Ltool02:
    add x0,x0,#8
    mov x1,x11
    add x2,x28,#0x110,lsl #12
    movz x3,#0x10,lsl #16
    add x4,x28,#0x210,lsl #12
    mov x5,x3
    bl _hia_mod02
    b Loutput
Ltool19:
    add x0,x0,#8
    mov x1,x11
    add x2,x28,#0x110,lsl #12
    movz x3,#0x10,lsl #16
    add x4,x28,#0x210,lsl #12
    mov x5,x3
    bl _hia_mod19
    b Loutput
Ltool20:
    add x0,x0,#8
    mov x1,x11
    add x2,x28,#0x110,lsl #12
    movz x3,#0x10,lsl #16
    add x4,x28,#0x210,lsl #12
    mov x5,x3
    bl _hia_mod20
    b Loutput
Ltool21:
    add x0,x0,#8
    mov x1,x11
Lparse:
    movz x21,#0x164,lsl #16
    add x21,x28,x21
    mov x2,x21
    movz x3,#0x10,lsl #16
    add x4,x2,x3
    mov x5,x3
    bl _hia_mod21
    cmp w0,#88
    b.lo Lbad
    cmp w0,#64,lsl #12
    b.hi Lbad
    mov w19,w0
    cbz x23,Lnative
    ldr x8,[x21]
    cmp x8,#2
    b.hi Lbad
    str x8,[x23,#16]
Lnative:
    ldr x9,[x21,#8]
    cmp x9,#5
    b.hi Lbad
    cmp x9,#2
    b.lo Lcontrol
    ldp x8,x1,[x21,#72]
    cmp x8,#88
    b.lo Lbad
    cmp x8,x19
    b.hs Lbad
    sub x10,x19,x8
    cmp x10,x1
    b.ne Lbad
    add x0,x21,x8
    add x2,x28,#0x110,lsl #12
    cbz x23,Lroute
    mov x10,x2
    movz x11,#0x140,lsl #16
Lreset:
    stp xzr,xzr,[x10],#16
    subs x11,x11,#16
    b.ne Lreset
Lroute:
    tbz x9,#0,Lassemble
    movz x3,#0x10,lsl #16
    add x4,x28,#0x210,lsl #12
    mov x5,x3
    bl _hia_mod02
    b Lpacket
Lassemble:
    movz x3,#0xe0,lsl #16
    add x4,x28,#0xf10,lsl #12
    movz x5,#0x60,lsl #16
    bl _hia_mod00
Lpacket:
    cmp w0,#64,lsl #12
    csel w11,w0,wzr,ls
    add x20,x28,#0x110,lsl #12
    sub x20,x20,x19
    mov x8,#0
Lprefix:
    ldrb w9,[x21,x8]
    strb w9,[x20,x8]
    add x8,x8,#1
    cmp x8,x19
    b.lo Lprefix
    add x19,x19,x11
    b Lreply
Lcontrol:
    mov x20,x21
Lreply:
    cbz x23,Lsend
    str x19,[x20,#-8]!
    add x19,x19,#8
    b Lsend
Lboot:
    ldr x8,[x0]
    movz x9,#0x4948
    movk x9,#0x5041,lsl #16
    movk x9,#0x5049,lsl #32
    movk x9,#0x3930,lsl #48
    cmp x8,x9
    b.ne Llarge
    add x2,x28,#0x810,lsl #12
    movz x3,#0x80,lsl #16
    movz x4,#0x102,lsl #16
    add x4,x28,x4
    movz x5,#0x40,lsl #16
    bl _hia_mod18
    cmp w0,#23
    b.ne Lbad
    mov x19,#0
    movz x20,#0x154,lsl #16
    add x20,x28,x20
Lnext:
    add x8,x28,#0x810,lsl #12
    add x8,x8,x19
    ldp x0,x1,[x8]
    add x0,x28,x0
    movz x2,#0x143,lsl #16
    add x2,x28,x2
    movz x3,#0x10,lsl #16
    movz x4,#0x102,lsl #16
    add x4,x28,x4
    mov x5,x3
    bl _hia_mod17
    cbz w0,Lbad
    cmp w0,#256,lsl #12
    b.hi Lbad
    tst w0,#65535
    b.ne Lbad
    mov w11,w0
    add x12,x20,x11
    movz x13,#0x1d4,lsl #16
    add x13,x28,x13
    cmp x12,x13
    b.hi Lbad
    movz x9,#0x143,lsl #16
    add x9,x28,x9
Lcopy:
    ldr x12,[x9],#8
    str x12,[x20],#8
    subs x11,x11,#8
    b.ne Lcopy
    movz x9,#0x143,lsl #16
    add x9,x28,x9
    bl Lclear
    movz x9,#0x102,lsl #16
    add x9,x28,x9
    bl Lclear
    add x19,x19,#16
    cmp x19,#368
    b.lo Lnext
    add x9,x28,#0x810,lsl #12
    bl Lclear
    movz x0,#0x154,lsl #16
    add x0,x28,x0
    sub x1,x20,x0
    add x2,x28,#0x810,lsl #12
    movz x3,#0x80,lsl #16
    movz x4,#0x102,lsl #16
    add x4,x28,x4
    movz x5,#0x40,lsl #16
    bl _hia_mod18
    cmp w0,#1024,lsl #12
    b.ls Lbad
    cmp w0,#2048,lsl #12
    b.hi Lbad
    mov w19,w0
    add x20,x28,#0x810,lsl #12
    b Lsend
Lclear:
    movz x10,#0x10,lsl #16
Lclearing:
    stp xzr,xzr,[x9],#16
    subs x10,x10,#16
    b.ne Lclearing
    ret
