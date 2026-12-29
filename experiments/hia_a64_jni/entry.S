// JNI static method. x0 is JNIEnv*, x1 is jclass. These values are
// never dereferenced. The signed jint arguments start in w2.
.text
.p2align 4
.global Java_org_hepta_hia_HiaCombine_combine
.type Java_org_hepta_hia_HiaCombine_combine,%function
.hidden combine
Java_org_hepta_hia_HiaCombine_combine:
    mov w0, w2
    mov w1, w3
    mov w2, w4
    mov w3, w5
    mov w4, w6
    mov w5, w7
    b combine
.size Java_org_hepta_hia_HiaCombine_combine, .-Java_org_hepta_hia_HiaCombine_combine
.section .note.GNU-stack,"",%progbits
