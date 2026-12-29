// Offline JNI register harness adapted from hia_a64_leaf/caller.S. One eight-byte record per call:
// six low bytes, uniform high-byte selector (0 or 1), reserved zero.
// Compact one result byte per record into the consumed prefix.
.text
.global _start
.type _start, %function
.p2align 4
_start:
    adrp x22, data
    add x22, x22, :lo12:data
    mov x19, x22
    mov x20, #0x100000
    add x20, x20, #1
.Lread:
    mov x0, #0
    mov x1, x19
    mov x2, x20
    mov x8, #63
    svc #0
    cmp x0, #0
    b.lt .Lfail
    b.eq .Leof
    add x19, x19, x0
    subs x20, x20, x0
    b.ne .Lread
    b .Lfail
.Leof:
    sub x21, x19, x22
    cbz x21, .Lfail
    tst x21, #7
    b.ne .Lfail
    mov x19, x22
    mov x20, x22
    mov x23, sp
    tst x23, #15
    b.ne .Lfail
.Lcall:
    ldrb w6, [x19, #6]
    cmp w6, #1
    b.hi .Lfail
    ldrb w7, [x19, #7]
    cbnz w7, .Lfail
    neg x6, x6
    lsl x16, x6, #8
    mov x0, #0x1111
    mov x1, #0x2222
    ldrb w2, [x19]
    ldrb w3, [x19, #1]
    ldrb w4, [x19, #2]
    ldrb w5, [x19, #3]
    ldrb w6, [x19, #4]
    ldrb w7, [x19, #5]
    orr x2, x2, x16
    orr x3, x3, x16
    orr x4, x4, x16
    orr x5, x5, x16
    orr x6, x6, x16
    orr x7, x7, x16
    bl combine
    mov x17, sp
    cmp x17, x23
    b.ne .Lfail
    cmp x0, #255
    b.hi .Lfail
    strb w0, [x20], #1
    add x19, x19, #8
    subs x21, x21, #8
    b.ne .Lcall
    sub x20, x20, x22
.Lwrite:
    mov x0, #1
    mov x1, x22
    mov x2, x20
    mov x8, #64
    svc #0
    cmp x0, #0
    b.le .Lfail
    add x22, x22, x0
    subs x20, x20, x0
    b.ne .Lwrite
    mov x0, #0
    b .Lexit
.Lfail:
    mov x0, #2
.Lexit:
    mov x8, #93
    svc #0
.size _start, .-_start
.bss
.p2align 4
data:
    .zero 0x100001
.section .note.GNU-stack,"",%progbits
