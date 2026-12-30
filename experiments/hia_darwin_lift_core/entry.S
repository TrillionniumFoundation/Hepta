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
    adrp x28,0x3c0000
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
    mov w0,#74
    b Lreturn
Lreceived:
    mov x0,x28
    add x28,x28,#0x810,lsl #12
    mov x1,x19
    add x2,x28,#0x410,lsl #12
    movz x3,#0x40,lsl #16
    add x4,x28,#0x820,lsl #12
    mov x5,x3
    mov x6,x28
    cmp x1,#1024,lsl #12
    b.ls Lrequest_call
    movz x2,#0x510,lsl #16
    add x2,x28,x2
    movz x3,#0x80,lsl #16
Lrequest_call:
    mov x20,x2
    mov x21,x3
    bl Lrequest
    cbz w0,Lbad
    cmp w0,w21
    b.hi Lbad
    mov w19,w0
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
Lrequest:
    cmp x1,#512,lsl #12
    b.hi Lcompile
    cmp x1,#256,lsl #12
    b.ls Lnormal_size
    ldr x8,[x0]
    movz x9,#0x6f74
    movk x9,#0x742d,lsl #16
    movk x9,#0x7865,lsl #32
    movk x9,#0xa74,lsl #48
    cmp x8,x9
    b.eq Lnormal_size
    movz x9,#0x6f63
    movk x9,#0x6572,lsl #16
    movk x9,#0x762d,lsl #32
    movk x9,#0x2031,lsl #48
    cmp x8,x9
    b.ne Lcompile
Lnormal_size:
    stp x29,x30,[sp,#-96]!
    mov x29,sp
    str x28,[sp,#72]
    mov x28,x6
    str xzr,[sp,#80]
    cmp x1,#8
    b.ls Lraw
    ldr x8,[x0]
    movz x9,#0x696c
    movk x9,#0x7466,lsl #16
    movk x9,#0x762d,lsl #32
    movk x9,#0xa31,lsl #48
    cmp x8,x9
    b.eq Lto_lift
    movz x9,#0x6f74
    movk x9,#0x632d,lsl #16
    movk x9,#0x726f,lsl #32
    movk x9,#0xa65,lsl #48
    cmp x8,x9
    b.eq Lto_core
    movk x9,#0x742d,lsl #16
    movk x9,#0x7865,lsl #32
    movk x9,#0xa74,lsl #48
    cmp x8,x9
    b.eq Lto_text
    movz x9,#0x6f63
    movk x9,#0x6572,lsl #16
    movk x9,#0x762d,lsl #32
    movk x9,#0x2031,lsl #48
    cmp x8,x9
    b.ne Lraw
    str x9,[sp,#80]
    add x0,x0,#8
    sub x1,x1,#8
Lraw:
    stp x0,x1,[sp,#16]
    stp x2,x3,[sp,#32]
    stp x4,x5,[sp,#48]
    str xzr,[x4]
    bl _hia_mod09
    cbz w0,Louter_reject
    cmp w0,#256
    b.hs Ltarget
    ldr x8,[sp,#80]
    cbnz x8,Louter_reject
    b Louter_done
Ltarget:
    cmp w0,#1536
    b.hs Louter_reject
    lsr w6,w0,#8
    and w7,w0,#255
    str x6,[sp,#64]
    ldp x0,x1,[sp,#16]
    cmp x7,x1
    b.hs Louter_reject
    add x0,x0,x7
    sub x1,x1,x7
    ldr x8,[sp,#80]
    cbz x8,Lready
Ljson:
    ldrb w9,[x0]
    cmp w9,#123
    b.ne Louter_reject
    stp x0,x1,[sp,#16]
    movz x2,#0x620,lsl #16
    add x2,x28,x2
    movz x3,#0x200,lsl #16
    movz x4,#0x820,lsl #16
    add x4,x28,x4
    movz x5,#0x400,lsl #16
    movz x9,#0x10,lsl #16
    mov x10,#128
    stp x9,x10,[x4,#48]
    bl _hia_mod09
    cbz w0,Louter_reject
    cmp w0,#256,lsl #12
    b.hi Louter_reject
    mov w1,w0
    str x1,[sp,#80]
    movz x0,#0x620,lsl #16
    add x0,x28,x0
    movz x2,#0xc20,lsl #16
    add x2,x28,x2
    movz x3,#32,lsl #16
    ldp x4,x5,[sp,#48]
    bl _hia_mod06
    ldp x9,x10,[sp,#16]
    cmp w0,w10
    b.ne Louter_reject
    movz x11,#0xc20,lsl #16
    add x11,x28,x11
Lmatch:
    ldrb w12,[x9],#1
    ldrb w13,[x11],#1
    cmp w12,w13
    b.ne Louter_reject
    subs x10,x10,#1
    b.ne Lmatch
    ldr x9,[sp,#48]
    bl Linner_clear
    movz x0,#0x620,lsl #16
    add x0,x28,x0
    ldr x1,[sp,#80]
    ldr x6,[sp,#64]
Lready:
    ldp x2,x3,[sp,#32]
    cbz x6,Lreturn_text
    ldp x4,x5,[sp,#48]
    cmp w6,#1
    b.eq Louter_assemble
    movz x2,#0x4d0,lsl #16
    add x2,x28,x2
Louter_assemble:
    bl Lcompile
    cbz w0,Louter_reject
    cmp w0,#256,lsl #12
    b.hi Louter_reject
    ldr x6,[sp,#64]
    cmp w6,#1
    b.ne Louter_translate
    ldr x7,[sp,#32]
    ldr w8,[x7,#16]
    movz w9,#1
    movk w9,#0xb7,lsl #16
    cmp w8,w9
    b.ne Louter_reject
    b Louter_done
Louter_translate:
    mov w1,w0
    movz x0,#0x4d0,lsl #16
    add x0,x28,x0
    ldp x2,x3,[sp,#32]
    ldp x4,x5,[sp,#48]
    str x6,[x4]
    cmp w6,#5
    b.eq Louter_win
    bl _hia_mod09
    b Louter_done
Louter_win:
    bl _hia_mod10
    b Louter_done
Lto_lift:
    add x0,x0,#8
    sub x1,x1,#8
    ldrb w8,[x0]
    cmp w8,#123
    b.ne Louter_reject
    bl Llifting
    b Louter_done
Lto_core:
    add x0,x0,#8
    sub x1,x1,#8
    movz x3,#32,lsl #16
    movz x5,#16,lsl #16
    bl _hia_mod06
    cmp w0,#512,lsl #12
    b.hi Louter_reject
    b Louter_done
Lto_text:
    stp x2,x3,[sp,#32]
    stp x4,x5,[sp,#48]
    str xzr,[sp,#64]
    add x0,x0,#8
    sub x1,x1,#8
    b Ljson
Lreturn_text:
    mov w7,w1
Lcopy_text:
    ldrb w9,[x0],#1
    strb w9,[x2],#1
    subs x1,x1,#1
    b.ne Lcopy_text
    mov w0,w7
    b Louter_done
Louter_reject:
    movn w0,#1
Louter_done:
    ldr x28,[sp,#72]
    ldp x29,x30,[sp],#96
    ret
Lcompile:
    mov x11,#0
    b Linner_begin
Llifting:
    mov x11,#1
Linner_begin:
    stp x29,x30,[sp,#-80]!
    mov x29,sp
    stp x19,x20,[sp,#64]
    mov x19,x11
    stp x0,x1,[sp,#16]
    stp x2,x3,[sp,#32]
    stp x4,x5,[sp,#48]
    cmp x3,#2048,lsl #12
    b.ne Lregular
    bl _hia_mod08
    cmp w0,#17
    b.eq Linner_bootstrap
    b Linner_reject
Lregular:
    bl _hia_mod00
    cbz x19,Lordinary
    cmp w0,#1
    b.lo Linner_reject
    cmp w0,#3
    b.hi Linner_reject
Lordinary:
    cmp w0,#6
    b.eq Linner_bootstrap
    b.hi Linner_extra
    cmp w0,#5
    b.eq Linner_region
    cmp w0,#4
    b.eq Linner_source
    cmp w0,#1
    b.eq Linner_admit_input
    cmp w0,#2
    b.eq Linner_lower_choice
    cmp w0,#3
    b.ne Linner_reject
Linner_lower_choice:
    mov w6,w0
    ldp x0,x1,[sp,#16]
    movz x2,#0x164,lsl #16
    add x2,x28,x2
    movz x3,#16,lsl #16
    ldp x4,x5,[sp,#48]
    cmp w6,#2
    b.ne Linner_task_form
    bl _hia_mod01
    b Linner_lowered
Linner_task_form:
    bl _hia_mod02
Linner_lowered:
    cbz w0,Linner_reject
    cmp w0,#64,lsl #12
    b.hi Linner_reject
    mov w1,w0
    movz x0,#0x164,lsl #16
    add x0,x28,x0
    stp x0,x1,[sp,#16]
    ldr x9,[sp,#48]
    bl Linner_clear
Linner_admit_input:
    ldp x0,x1,[sp,#16]
    ldp x2,x3,[sp,#32]
    ldp x4,x5,[sp,#48]
    bl _hia_mod03
    cbnz w0,Linner_reject
    ldr x9,[sp,#32]
    bl Linner_clear
    ldr x9,[sp,#48]
    bl Linner_clear
    ldp x0,x1,[sp,#16]
    movz x2,#0x175,lsl #16
    add x2,x28,x2
    movz x3,#16,lsl #16
    ldp x4,x5,[sp,#48]
    bl _hia_mod04
    cbz w0,Linner_reject
    ldr w1,[sp,#24]
    cmp w0,w1
    b.ne Linner_reject
    movz x0,#0x175,lsl #16
    add x0,x28,x0
Linner_emit_input:
    cbz x19,Lnormal_emit
    mov x19,x1
    mov x20,x0
Lnormal_emit:
    movz x2,#0x1c7,lsl #16
    add x2,x28,x2
    movz x3,#512,lsl #16
    movz x4,#0x3c8,lsl #16
    add x4,x28,x4
    movz x5,#256,lsl #16
    bl _hia_mod05
    cbz w0,Linner_reject
    cmp w0,#256,lsl #12
    b.hi Linner_reject
    tst w0,#7
    b.ne Linner_reject
    cbnz x19,Lrender_lift
    movz x9,#0x1c7,lsl #16
    add x9,x28,x9
    ldr x10,[sp,#32]
    mov w11,w0
Linner_copy_object:
    ldr x12,[x9],#8
    str x12,[x10],#8
    subs w11,w11,#8
    b.ne Linner_copy_object
    b Linner_done
Linner_source:
    ldp x0,x1,[sp,#16]
    movz x2,#0x164,lsl #16
    add x2,x28,x2
    movz x3,#16,lsl #16
    ldp x4,x5,[sp,#48]
    bl _hia_mod06
    cbz w0,Linner_reject
    cmp w0,#256,lsl #12
    b.hi Linner_reject
    mov w1,w0
    movz x0,#0x164,lsl #16
    add x0,x28,x0
    ldr x9,[sp,#48]
    bl Linner_clear
    b Linner_emit_input
Linner_dense:
    ldr x6,[sp,#48]
    add x6,x6,#256,lsl #12
    stp x6,x0,[sp,#16]
Linner_region:
    ldp x0,x1,[sp,#16]
    movz x2,#0x164,lsl #16
    add x2,x28,x2
    movz x3,#16,lsl #16
    ldp x4,x5,[sp,#48]
    mov x5,x3
    bl _hia_mod07
    cbz w0,Linner_reject
    cmp w0,#256,lsl #12
    b.hi Linner_reject
    mov w5,w0
    movz x4,#0x164,lsl #16
    add x4,x28,x4
    ldp x0,x1,[sp,#16]
    ldp x2,x3,[sp,#32]
    bl _hia_mod08
    b Linner_done
Linner_bootstrap:
    mov x19,#0
    movz x20,#0x590,lsl #16
    add x20,x28,x20
Linner_module_loop:
    ldr x9,[sp,#32]
    add x9,x9,x19
    ldp x0,x1,[x9]
    ldr x9,[sp,#16]
    add x0,x0,x9
    bl Lcanonical
    cbz x0,Linner_reject
    movz x2,#0x164,lsl #16
    add x2,x28,x2
    movz x3,#16,lsl #16
    ldr x4,[sp,#48]
    mov x5,x3
    bl _hia_mod07
    cbz w0,Linner_reject
    cmp w0,#256,lsl #12
    b.hi Linner_reject
    tst w0,#65535
    b.ne Linner_reject
    mov w12,w0
    add x13,x20,x12
    movz x14,#0x610,lsl #16
    add x14,x28,x14
    cmp x13,x14
    b.hi Linner_reject
    movz x9,#0x164,lsl #16
    add x9,x28,x9
Linner_copy_module:
    ldr x14,[x9],#8
    str x14,[x20],#8
    subs x12,x12,#8
    b.ne Linner_copy_module
    movz x9,#0x164,lsl #16
    add x9,x28,x9
    bl Linner_clear_one
    ldr x9,[sp,#48]
    bl Linner_clear_one
    add x19,x19,#16
    ldr x11,[sp,#40]
    cmp x11,#2048,lsl #12
    mov x11,#176
    mov x12,#272
    csel x11,x12,x11,eq
    cmp x19,x11
    b.lo Linner_module_loop
    movz x0,#0x590,lsl #16
    add x0,x28,x0
    sub x1,x20,x0
    ldp x2,x3,[sp,#32]
    ldp x4,x5,[sp,#48]
    bl _hia_mod08
    b Linner_done
Linner_clear_one:
    movz x10,#16,lsl #16
    b Linner_again
Linner_reject:
    movn w0,#1
Linner_done:
    ldp x19,x20,[sp,#64]
    ldp x29,x30,[sp],#80
    ret
Linner_clear:
    movz x10,#64,lsl #16
Linner_again:
    str xzr,[x9],#8
    subs x10,x10,#8
    b.ne Linner_again
    ret
Linner_extra:
    tbz w0,#30,Linner_dense
    ldr x9,[sp,#32]
    and w0,w0,#0x3fffffff
    stp x9,x0,[sp,#16]
    movz x10,#0x3c8,lsl #16
    add x10,x28,x10
    mov x9,#1
    str x9,[x10]
    b Linner_source
Lrender_lift:
    mov x0,x20
    mov x1,x19
    movz x2,#0x620,lsl #16
    add x2,x28,x2
    movz x3,#0x200,lsl #16
    movz x4,#0x820,lsl #16
    add x4,x28,x4
    movz x5,#0x400,lsl #16
    movz x9,#0x10,lsl #16
    mov x10,#128
    stp x9,x10,[x4,#48]
    bl _hia_mod09
    cbz w0,Linner_reject
    cmp w0,#256,lsl #12
    b.hi Linner_reject
    mov w11,w0
    movz x9,#0x620,lsl #16
    add x9,x28,x9
    ldr x10,[sp,#32]
Llift_copy:
    ldrb w12,[x9],#1
    strb w12,[x10],#1
    subs x11,x11,#1
    b.ne Llift_copy
    b Linner_done
Lcanonical:
    stp x29,x30,[sp,#-32]!
    mov x29,sp
    stp x0,x1,[sp,#16]
    cbz x1,Lmismatch
    movz x9,#0x620,lsl #16
    add x9,x28,x9
    movz x10,#0x620,lsl #16
Lwipe:
    stp xzr,xzr,[x9],#16
    subs x10,x10,#16
    b.ne Lwipe
    movz x2,#0xc20,lsl #16
    add x2,x28,x2
    movz x3,#0x20,lsl #16
    movz x4,#0x820,lsl #16
    add x4,x28,x4
    movz x5,#0x10,lsl #16
    bl _hia_mod06
    cbz w0,Lmismatch
    cmp w0,#512,lsl #12
    b.hi Lmismatch
    mov w1,w0
    movz x0,#0xc20,lsl #16
    add x0,x28,x0
    movz x2,#0x620,lsl #16
    add x2,x28,x2
    movz x3,#0x200,lsl #16
    movz x4,#0x820,lsl #16
    add x4,x28,x4
    movz x5,#0x400,lsl #16
    mov x9,x4
    movz x10,#0x10,lsl #16
Lwipe_front:
    stp xzr,xzr,[x9],#16
    subs x10,x10,#16
    b.ne Lwipe_front
    movz x9,#0x10,lsl #16
    mov x10,#128
    stp x9,x10,[x4,#48]
    bl _hia_mod09
    ldp x9,x10,[sp,#16]
    cmp w0,w10
    b.ne Lmismatch
    mov x1,x10
    movz x0,#0x620,lsl #16
    add x0,x28,x0
    mov x11,x0
Lcanonical_byte:
    ldrb w12,[x9],#1
    ldrb w13,[x11],#1
    cmp w12,w13
    b.ne Lmismatch
    subs x10,x10,#1
    b.ne Lcanonical_byte
    b Lcanonical_return
Lmismatch:
    mov x0,#0
    mov x1,#0
Lcanonical_return:
    ldp x29,x30,[sp],#32
    ret
