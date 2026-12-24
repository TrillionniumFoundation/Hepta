.text
.p2align 2
.global hia_neon_add2u32
.type hia_neon_add2u32,%function
hia_neon_add2u32:
    fmov d0, x0
    fmov d1, x1
    add v0.2s, v0.2s, v1.2s
    fmov x0, d0
    ret
.size hia_neon_add2u32, .-hia_neon_add2u32
.global hia_neon_sub2u32
.type hia_neon_sub2u32,%function
hia_neon_sub2u32:
    fmov d0, x0
    fmov d1, x1
    sub v0.2s, v0.2s, v1.2s
    fmov x0, d0
    ret
.size hia_neon_sub2u32, .-hia_neon_sub2u32
.global hia_neon_and2u32
.type hia_neon_and2u32,%function
hia_neon_and2u32:
    fmov d0, x0
    fmov d1, x1
    and v0.8b, v0.8b, v1.8b
    fmov x0, d0
    ret
.size hia_neon_and2u32, .-hia_neon_and2u32
.global hia_neon_xor2u32
.type hia_neon_xor2u32,%function
hia_neon_xor2u32:
    fmov d0, x0
    fmov d1, x1
    eor v0.8b, v0.8b, v1.8b
    fmov x0, d0
    ret
.size hia_neon_xor2u32, .-hia_neon_xor2u32
.section .note.GNU-stack,"",%progbits
