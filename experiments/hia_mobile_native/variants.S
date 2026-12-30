/* Test only. Concatenation of HIA-emitted leaves, with no patched text. */
.text
.p2align 4
leaves:
.incbin "leaves.bin"
.section .rodata
.p2align 3
.global variants
variants:
.set displacement, 0
.rept 256
    .quad leaves + displacement
    .set displacement, displacement + WIDTH
.endr
