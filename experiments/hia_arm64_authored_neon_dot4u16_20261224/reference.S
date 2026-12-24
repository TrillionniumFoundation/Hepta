.text
.p2align 2
.global hia_neon_dot4u16
.type hia_neon_dot4u16,%function
hia_neon_dot4u16:
    fmov d0,x0
    fmov d1,x1
    umull v0.4s,v0.4h,v1.4h
    uaddlv d0,v0.4s
    fmov x0,d0
    ret
.size hia_neon_dot4u16,.-hia_neon_dot4u16
.global negative_narrow_reduction
.type negative_narrow_reduction,%function
negative_narrow_reduction:
    fmov d0,x0
    fmov d1,x1
    umull v0.4s,v0.4h,v1.4h
    addv s0,v0.4s
    fmov x0,d0
    ret
.size negative_narrow_reduction,.-negative_narrow_reduction
.global negative_signed_widen
.type negative_signed_widen,%function
negative_signed_widen:
    fmov d0,x0
    fmov d1,x1
    smull v0.4s,v0.4h,v1.4h
    uaddlv d0,v0.4s
    fmov x0,d0
    ret
.size negative_signed_widen,.-negative_signed_widen
.section .note.GNU-stack,"",%progbits
