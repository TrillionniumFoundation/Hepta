// Copyright 2026 TrillionniumFoundation
// SPDX-License-Identifier: Apache-2.0
// Independent reference only. The HIA packer writes its own instructions.
// x0:x1 is input, x2:x3 output, x4:x5 scratch. Preserve all caller-owned state.
.text
    stp x29,x30,[sp,#-80]!
    stp x19,x20,[sp,#64]
    stp x0,x1,[sp,#16]
    stp x2,x3,[sp,#32]
    stp x4,x5,[sp,#48]
    bl route
    cmp w0,#6
    b.eq bootstrap
    b.hi extra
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
    movz x2,#0x164,lsl #16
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
    movz x0,#0x164,lsl #16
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
    movz x2,#0x175,lsl #16
    movz x3,#16,lsl #16
    ldp x4,x5,[sp,#48]
    bl version
    cbz w0,reject
    ldr w1,[sp,#24]
    cmp w0,w1
    b.ne reject
    movz x0,#0x175,lsl #16
emit_input:
    movz x2,#0x1c7,lsl #16
    movz x3,#512,lsl #16
    movz x4,#0x3c8,lsl #16
    movz x5,#256,lsl #16
    bl emit
    cbz w0,reject
    cmp w0,#256,lsl #12
    b.hi reject
    tst w0,#7
    b.ne reject
    movz x9,#0x1c7,lsl #16
    ldr x10,[sp,#32]
    mov w11,w0
copy_object:
    ldr x12,[x9],#8
    str x12,[x10],#8
    subs w11,w11,#8
    b.ne copy_object
    b done
source:
    ldp x0,x1,[sp,#16]
    movz x2,#0x164,lsl #16
    movz x3,#16,lsl #16
    ldp x4,x5,[sp,#48]
    bl frontend
    cbz w0,reject
    cmp w0,#256,lsl #12
    b.hi reject
    mov w1,w0
    movz x0,#0x164,lsl #16
    ldr x9,[sp,#48]
    bl clear
    b emit_input
dense:
    ldr x6,[sp,#48]
    add x6,x6,#256,lsl #12
    stp x6,x0,[sp,#16]
region:
    ldp x0,x1,[sp,#16]
    movz x2,#0x164,lsl #16
    movz x3,#16,lsl #16
    ldp x4,x5,[sp,#48]
    mov x5,x3
    bl assembler
    cbz w0,reject
    cmp w0,#256,lsl #12
    b.hi reject
    mov w5,w0
    movz x4,#0x164,lsl #16
    ldp x0,x1,[sp,#16]
    ldp x2,x3,[sp,#32]
    bl writer
    b done
bootstrap:
    mov x19,#0
    movz x20,#0x186,lsl #16
module_loop:
    ldr x9,[sp,#32]
    add x9,x9,x19
    ldp x0,x1,[x9]
    ldr x9,[sp,#16]
    add x0,x0,x9
    movz x2,#0x164,lsl #16
    movz x3,#16,lsl #16
    ldr x4,[sp,#48]
    mov x5,x3
    bl assembler
    cbz w0,reject
    cmp w0,#256,lsl #12
    b.hi reject
    tst w0,#65535
    b.ne reject
    mov w12,w0
    add x13,x20,x12
    movz x14,#0x1c6,lsl #16
    cmp x13,x14
    b.hi reject
    movz x9,#0x164,lsl #16
copy_module:
    ldr x14,[x9],#8
    str x14,[x20],#8
    subs x12,x12,#8
    b.ne copy_module
    movz x9,#0x164,lsl #16
    bl clear_one
    ldr x9,[sp,#48]
    bl clear_one
    add x19,x19,#16
    cmp x19,#144
    b.lo module_loop
    movz x0,#0x186,lsl #16
    sub x1,x20,x0
    ldp x2,x3,[sp,#32]
    ldp x4,x5,[sp,#48]
    bl writer
    b done
clear_one:
    movz x10,#16,lsl #16
    b again
reject:
    movn w0,#1
done:
    ldp x19,x20,[sp,#64]
    ldp x29,x30,[sp],#80
    ret
clear:
    movz x10,#64,lsl #16
again:
    str xzr,[x9],#8
    subs x10,x10,#8
    b.ne again
    ret
extra:
    tbz w0,#30,dense
    ldr x9,[sp,#32]
    and w0,w0,#0x3fffffff
    stp x9,x0,[sp,#16]
    movz x10,#0x3c8,lsl #16
    mov x9,#1
    str x9,[x10]
    b source
