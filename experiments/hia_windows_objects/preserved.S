.text
.p2align 2
.globl _test_preserved
_test_preserved:
    stp x29, x30, [sp, #-32]!
    mov x29, sp
    stp x19, x20, [sp, #16]
    mov x19, x29
    mov x20, #0x7b9
    mov x0, #248
    mov x1, #20
    bl _add_low
    cmp x0, #12
    b.ne 1f
    cmp x20, #0x7b9
    b.ne 1f
    cmp x19, x29
    b.ne 1f
    cmp sp, x19
    b.ne 1f
    mov x0, #0
    b 2f
1:
    mov x0, #1
2:
    ldp x19, x20, [sp, #16]
    ldp x29, x30, [sp], #32
    ret
