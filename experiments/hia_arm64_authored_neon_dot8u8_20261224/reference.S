.text
.p2align 2
.global hia_neon_dot8u8
.type hia_neon_dot8u8,%function
hia_neon_dot8u8:
    fmov d1,x0
    fmov d2,x1
    movi v0.4s,#0
    udot v0.4s,v1.16b,v2.16b
    uaddlv d0,v0.4s
    fmov x0,d0
    ret
.size hia_neon_dot8u8,.-hia_neon_dot8u8
.global negative_wrong_reduction
.type negative_wrong_reduction,%function
negative_wrong_reduction:
    fmov d1,x0
    fmov d2,x1
    movi v0.4s,#0
    udot v0.4s,v1.16b,v2.16b
    uaddlv d0,v1.4s
    fmov x0,d0
    ret
.size negative_wrong_reduction,.-negative_wrong_reduction
.global negative_signed_dot
.type negative_signed_dot,%function
negative_signed_dot:
    fmov d1,x0
    fmov d2,x1
    movi v0.4s,#0
    sdot v0.4s,v1.16b,v2.16b
    uaddlv d0,v0.4s
    fmov x0,d0
    ret
.size negative_signed_dot,.-negative_signed_dot
.global negative_nonzero_accumulator
.type negative_nonzero_accumulator,%function
negative_nonzero_accumulator:
    fmov d1,x0
    fmov d2,x1
    movi v0.4s,#1
    udot v0.4s,v1.16b,v2.16b
    uaddlv d0,v0.4s
    fmov x0,d0
    ret
.size negative_nonzero_accumulator,.-negative_nonzero_accumulator
.section .note.GNU-stack,"",%progbits
