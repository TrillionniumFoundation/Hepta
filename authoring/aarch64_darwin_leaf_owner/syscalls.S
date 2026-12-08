/* Mechanical Darwin ABI. All admitted syscall policy lives in native HIA.
 * Raw LC_MAIN entry receives argc in x0. No C runtime entry is invoked.
 * Request bytes are copied from a bounded regular fd and made read-only.
 * Six two-bit selectors translate only bounded HIA offsets to addresses. */
.text
.p2align 2
.globl _start, _hia_policy_hole
.equ REQUEST_BYTES, 262144
.equ REQUEST_MAP, 278528
.equ STATE_BYTES, 4194304
.equ PLAN_BYTES, 128
.equ MAPPING_BYTES, 4489216
_start:
    cmp x0, #1
    b.ne invalid
    sub sp, sp, #256
    mov x0, #0
    mov x1, #3
    mov x2, #0
    mov x16, #92
    svc #0x80
    b.cs invalid
    and x0, x0, #3
    cbnz x0, invalid
    mov x0, #0
    add x1, sp, #64
    mov x16, #339
    svc #0x80
    b.cs invalid
    ldrh w9, [sp, #68]
    and w9, w9, #0xf000
    mov w10, #0x8000
    cmp w9, w10
    b.ne invalid
    ldr x20, [sp, #160]
    cmp x20, #128
    b.lo invalid
    mov x9, #REQUEST_BYTES
    cmp x20, x9
    b.hi invalid
    mov x0, #0
    movz x1, #(MAPPING_BYTES & 65535)
    movk x1, #(MAPPING_BYTES >> 16), lsl #16
    mov x2, #3
    mov x3, #0x1002
    mov x4, #-1
    mov x5, #0
    mov x16, #197
    svc #0x80
    b.cs invalid
    mov x19, x0
    movz x9, #(REQUEST_MAP & 65535)
    movk x9, #(REQUEST_MAP >> 16), lsl #16
    add x23, x19, x9
    mov x9, #STATE_BYTES
    add x21, x23, x9
    mov x0, #0
    mov x1, #0
    mov x2, #0
    mov x16, #199
    svc #0x80
    b.cs invalid
    cbnz x0, invalid
    mov x25, #0
read_request:
    mov x0, #0
    add x1, x19, x25
    sub x2, x20, x25
    add x2, x2, #1
    mov x16, #3
    svc #0x80
    b.cc read_ok
    cmp x0, #4
    b.eq read_request
    b invalid
read_ok:
    cbz x0, read_done
    add x25, x25, x0
    cmp x25, x20
    b.hi invalid
    b read_request
read_done:
    cmp x25, x20
    b.ne invalid
    mov x0, x19
    movz x1, #(REQUEST_MAP & 65535)
    movk x1, #(REQUEST_MAP >> 16), lsl #16
    mov x2, #1
    mov x16, #74
    svc #0x80
    b.cs invalid
    cbnz x0, invalid
advance:
    mov x0, x19
    mov x1, x20
    mov x2, x21
    mov x3, #PLAN_BYTES
    mov x4, x23
    mov x5, #STATE_BYTES
_hia_policy_hole:
    .long 0x94000000
    cmp w0, #1
    b.eq syscall_action
    cmp w0, #2
    b.eq relocate_action
    cmp w0, #4
    b.eq advance
    b invalid
syscall_action:
    ldr x9, [x21, #56]
    mov x10, #0
argument:
    add x11, x21, #8
    ldr x11, [x11, x10, lsl #3]
    and x12, x9, #3
    lsr x9, x9, #2
    cbz x12, argument_ready
    cmp x12, #1
    b.ne plan_pointer
    cmp x11, x20
    b.hs invalid
    add x11, x19, x11
    b argument_ready
plan_pointer:
    cmp x12, #2
    b.ne state_pointer
    cmp x11, #PLAN_BYTES
    b.hs invalid
    add x11, x21, x11
    b argument_ready
state_pointer:
    mov x13, #STATE_BYTES
    cmp x11, x13
    b.hs invalid
    add x11, x23, x11
argument_ready:
    str x11, [sp, x10, lsl #3]
    add x10, x10, #1
    cmp x10, #6
    b.lo argument
    cbnz x9, invalid
    ldr x16, [x21]
    ldp x0, x1, [sp]
    ldp x2, x3, [sp, #16]
    ldp x4, x5, [sp, #32]
    svc #0x80
    cset x15, cs
    stp x0, x1, [x23, #8]
    str x15, [x23, #24]
    b advance
relocate_action:
    ldr x9, [x21]
    ldr x10, [x21, #8]
    ldr x11, [x21, #16]
    cbz x10, invalid
    cmp x10, #130
    b.hi invalid
    mov x12, #STATE_BYTES
    cmp x9, x12
    b.hs invalid
    cmp x11, x12
    b.hs invalid
    add x13, x9, x10, lsl #3
    cmp x13, x12
    b.hi invalid
    add x13, x11, x10, lsl #3
    cmp x13, x12
    b.hi invalid
relocate_word:
    ldr x13, [x23, x9]
    cmn x13, #1
    b.eq null_word
    cmp x13, x12
    b.hs invalid
    add x13, x23, x13
    b store_word
null_word:
    mov x13, #0
store_word:
    str x13, [x23, x11]
    add x9, x9, #8
    add x11, x11, #8
    subs x10, x10, #1
    b.ne relocate_word
    stp xzr, xzr, [x23, #8]
    str xzr, [x23, #24]
    b advance
invalid:
    mov x0, #65
    mov x16, #1
    svc #0x80
    brk #0
