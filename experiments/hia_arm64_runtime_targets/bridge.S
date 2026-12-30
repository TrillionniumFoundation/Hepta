// Copyright 2026 TrillionniumFoundation
// SPDX-License-Identifier: Apache-2.0
// Independent reference for the three private HIA component calls.
.text
    stp x29,x30,[sp,#-80]!
    stp x0,x1,[sp,#16]
    stp x2,x3,[sp,#32]
    stp x4,x5,[sp,#48]
    str xzr,[x4]
    bl targets
    cbz w0,reject
    cmp w0,#256
    b.lo done
    cmp w0,#1536
    b.hs reject
    lsr w6,w0,#8
    and w7,w0,#255
    str x6,[sp,#64]
    ldp x0,x1,[sp,#16]
    add x0,x0,x7
    sub x1,x1,x7
    ldp x2,x3,[sp,#32]
    ldp x4,x5,[sp,#48]
    cmp w6,#1
    b.eq assemble
    movz x2,#0x4d0,lsl #16
assemble:
    bl source
    cbz w0,reject
    cmp w0,#256,lsl #12
    b.hi reject
    ldr x6,[sp,#64]
    cmp w6,#1
    b.ne translate
    ldr x7,[sp,#32]
    ldr w8,[x7,#16]
    movz w9,#1
    movk w9,#0xb7,lsl #16
    cmp w8,w9
    b.ne reject
    b done
translate:
    mov w1,w0
    movz x0,#0x4d0,lsl #16
    ldp x2,x3,[sp,#32]
    ldp x4,x5,[sp,#48]
    str x6,[x4]
    cmp w6,#5
    b.eq win
    bl targets
    b done
win:
    bl windows
    b done
reject:
    movn w0,#1
done:
    ldp x29,x30,[sp],#80
    ret
