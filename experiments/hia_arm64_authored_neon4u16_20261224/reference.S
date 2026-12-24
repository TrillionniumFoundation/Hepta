.text
.p2align 2
.global hia_neon_mul4u16
.type hia_neon_mul4u16,%function
hia_neon_mul4u16:
    fmov d0,x0
    fmov d1,x1
    mul v0.4h,v0.4h,v1.4h
    fmov x0,d0
    ret
.size hia_neon_mul4u16,.-hia_neon_mul4u16
.global hia_neon_uqadd4u16
.type hia_neon_uqadd4u16,%function
hia_neon_uqadd4u16:
    mrs x2,fpsr
    fmov d0,x0
    fmov d1,x1
    uqadd v0.4h,v0.4h,v1.4h
    msr fpsr,x2
    isb
    fmov x0,d0
    ret
.size hia_neon_uqadd4u16,.-hia_neon_uqadd4u16
.section .note.GNU-stack,"",%progbits
