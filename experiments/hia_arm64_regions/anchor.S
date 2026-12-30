.text
.globl copy_chunk
copy_chunk:
    cmp x11, x14
    b.ls 1f
    mov x0, #86
    mov x8, #94
    svc #0
1:  sub x14, x14, x11
    cmp x13, x14
    b.ls 1f
    mov x0, #86
    mov x8, #94
    svc #0
1:  cmp x12, x14
    b.ls 1f
    mov x0, #86
    mov x8, #94
    svc #0
1:  sub x14, x14, x12
    cmp x13, x14
    b.ls 1f
    mov x0, #86
    mov x8, #94
    svc #0
1:  add x9, x9, x11
    add x10, x10, x12
2:  cmp x13, #8
    b.lo 3f
    ldr x14, [x10], #8
    str x14, [x9], #8
    sub x13, x13, #8
    b 2b
3:  cbz x13, 5f
4:  ldrb w14, [x10], #1
    strb w14, [x9], #1
    subs x13, x13, #1
    b.ne 4b
5:  rev x9, x9
    rev x11, x11
move_shuffle:
    mov x13, x12
    mov x12, x11
    mov x11, x10
    mov x10, x9
direction:
    cmp x11, x12
    b.ls 2f
    add x9, x9, x13
    add x10, x10, x13
    cbz x13, 5f
1:  ldrb w14, [x10, #-1]!
    strb w14, [x9, #-1]!
    subs x13, x13, #1
    b.ne 1b
    b 5f
2:  cmp x13, #8
    b.lo 3f
    ldr x14, [x10], #8
    str x14, [x9], #8
    sub x13, x13, #8
    b 2b
3:  cbz x13, 5f
4:  ldrb w14, [x10], #1
    strb w14, [x9], #1
    subs x13, x13, #1
    b.ne 4b
5:
