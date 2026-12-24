// Independent freestanding Linux AArch64 entry for the original caller.
.section .text.start,"ax",%progbits
.p2align 4
.global _start
.type _start,%function
_start:
    mov x29,xzr
    mov x30,xzr
    bl observer_main
    mov x8,#94
    svc #0
    brk #0
.size _start,.-_start
.section .note.GNU-stack,"",%progbits
