// Keep the complete qualified shared library unchanged inside the test file.
// Only the JNI entry and its in-image tail target are called.
.text
.p2align 4
.incbin "library.so", 0, 624
.global combine
.type combine,%function
combine:
.incbin "library.so", 624
.size combine, 28
.section .note.GNU-stack,"",%progbits
