.text
.p2align 2
.global hia_neon_dot2u32
.type hia_neon_dot2u32,%function
hia_neon_dot2u32:
    fmov d0,x0
    fmov d1,x1
    umull v0.2d,v0.2s,v1.2s
    addp d0,v0.2d
    fmov x0,d0
    ret
.size hia_neon_dot2u32,.-hia_neon_dot2u32
.global negative_wrong_reduction
.type negative_wrong_reduction,%function
negative_wrong_reduction:
    fmov d0,x0
    fmov d1,x1
    umull v0.2d,v0.2s,v1.2s
    addp d0,v1.2d
    fmov x0,d0
    ret
.size negative_wrong_reduction,.-negative_wrong_reduction
.global negative_signed_widen
.type negative_signed_widen,%function
negative_signed_widen:
    fmov d0,x0
    fmov d1,x1
    smull v0.2d,v0.2s,v1.2s
    addp d0,v0.2d
    fmov x0,d0
    ret
.size negative_signed_widen,.-negative_signed_widen
.section .note.GNU-stack,"",%progbits
