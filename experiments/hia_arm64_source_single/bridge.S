// Copyright 2026 TrillionniumFoundation
// SPDX-License-Identifier: Apache-2.0
// Independent reference only. The HIA packer writes its own instructions.
// x0:x1 is input, x2:x3 output, x4:x5 scratch. Preserve all caller-owned state.
.text
    stp x29,x30,[sp,#-64]!
    stp x0,x1,[sp,#16]
    stp x2,x3,[sp,#32]
    stp x4,x5,[sp,#48]
    bl route
    cmp w0,#5
    b.eq region
    cmp w0,#4
    b.eq source
    cmp w0,#1
    b.eq admit_input
    cmp w0,#2
    b.eq lower_choice
    cmp w0,#3
    b.ne reject
lower_choice:
    mov w6,w0
    ldp x0,x1,[sp,#16]
    movz x2,#0x104,lsl #16
    movz x3,#16,lsl #16
    ldp x4,x5,[sp,#48]
    cmp w6,#2
    b.ne task_form
    bl nominal
    b lowered
task_form:
    bl task
lowered:
    cbz w0,reject
    cmp w0,#64,lsl #12
    b.hi reject
    mov w1,w0
    movz x0,#0x104,lsl #16
    stp x0,x1,[sp,#16]
    ldr x9,[sp,#48]
    bl clear
admit_input:
    ldp x0,x1,[sp,#16]
    ldp x2,x3,[sp,#32]
    ldp x4,x5,[sp,#48]
    bl admission
    cbnz w0,reject
    ldr x9,[sp,#32]
    bl clear
    ldr x9,[sp,#48]
    bl clear
    ldp x0,x1,[sp,#16]
    movz x2,#0x115,lsl #16
    movz x3,#16,lsl #16
    ldp x4,x5,[sp,#48]
    bl version
    cbz w0,reject
    ldr w1,[sp,#24]
    cmp w0,w1
    b.ne reject
    movz x0,#0x115,lsl #16
emit_input:
    ldp x2,x3,[sp,#32]
    ldp x4,x5,[sp,#48]
    bl emit
    b done
source:
    ldp x0,x1,[sp,#16]
    movz x2,#0x104,lsl #16
    movz x3,#16,lsl #16
    ldp x4,x5,[sp,#48]
    bl frontend
    cbz w0,reject
    cmp w0,#64,lsl #12
    b.hi reject
    mov w1,w0
    movz x0,#0x104,lsl #16
    ldr x9,[sp,#48]
    bl clear
    b emit_input
region:
    ldp x0,x1,[sp,#16]
    movz x2,#0x104,lsl #16
    movz x3,#16,lsl #16
    ldp x4,x5,[sp,#48]
    mov x5,x3
    bl assembler
    cbz w0,reject
    cmp w0,#256,lsl #12
    b.hi reject
    mov w5,w0
    movz x4,#0x104,lsl #16
    ldp x0,x1,[sp,#16]
    ldp x2,x3,[sp,#32]
    bl writer
    b done
reject:
    movn w0,#1
done:
    ldp x29,x30,[sp],#64
    ret
clear:
    movz x10,#64,lsl #16
again:
    str xzr,[x9],#8
    subs x10,x10,#8
    b.ne again
    ret
