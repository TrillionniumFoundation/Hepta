/* A separate ISA spelling for the implementation check. Never used to emit HIA. */
.text
.macro scan value
#ifdef __aarch64__
    mov x3, #65535
    cmp x1, x3
    b.ls 1f
    mov x0, #0x100000000
    ret
1:  cbnz x1, 2f
    mov x0, #0
    ret
2:  cbnz x0, 3f
    mov x0, #0x200000000
    ret
3:  adds x3, x0, x1
    b.cc 4f
    mov x0, #0x300000000
    ret
4:  mov w2, #0
    mov w6, #\value
    cmp x1, #16
    b.lo 6f
    dup v1.16b, w6
    movi v2.16b, #192
5:  ldr q0, [x0], #16
    cmeq v3.16b, v0.16b, v1.16b
    cmge v4.16b, v0.16b, v2.16b
    ushr v3.16b, v3.16b, #7
    ushr v4.16b, v4.16b, #7
    addv b3, v3.16b
    addv b4, v4.16b
    umov w3, v3.b[0]
    umov w4, v4.b[0]
    add w2, w2, w3
    add w2, w2, w4, lsl #16
    sub x1, x1, #16
    cmp x1, #16
    b.hs 5b
6:  cbz x1, 8f
7:  ldrb w3, [x0], #1
    cmp w3, w6
    cinc w2, w2, eq
    and w3, w3, #192
    cmp w3, #128
    cset w4, ne
    add w2, w2, w4, lsl #16
    subs x1, x1, #1
    b.ne 7b
8:  mov w0, w2
    ret
#elif defined(__x86_64__)
    .intel_syntax noprefix
    cmp rsi, 65535
    jbe 1f
    mov eax, 1
    shl rax, 32
    ret
1:  xor eax, eax
    test rsi, rsi
    jnz 2f
    ret
2:  test rdi, rdi
    jnz 3f
    mov eax, 2
    shl rax, 32
    ret
3:  mov rcx, rdi
    add rcx, rsi
    jnc 4f
    mov eax, 3
    shl rax, 32
    ret
4:  cmp esi, 16
    jb 6f
    pxor xmm0, xmm0
    mov edx, \value * 0x01010101
    movd xmm1, edx
    pshufd xmm1, xmm1, 0
    mov edx, 0xbfbfbfbf
    movd xmm2, edx
    pshufd xmm2, xmm2, 0
    pxor xmm3, xmm3
    pxor xmm4, xmm4
5:  movdqu xmm5, [rdi]
    movdqa xmm6, xmm5
    pcmpeqb xmm5, xmm1
    pcmpgtb xmm6, xmm2
    movdqa xmm7, xmm0
    psubb xmm7, xmm5
    psadbw xmm7, xmm0
    paddq xmm3, xmm7
    movdqa xmm7, xmm0
    psubb xmm7, xmm6
    psadbw xmm7, xmm0
    paddq xmm4, xmm7
    add rdi, 16
    sub esi, 16
    cmp esi, 16
    jae 5b
    psllq xmm4, 16
    por xmm3, xmm4
    movdqa xmm5, xmm3
    psrldq xmm5, 8
    paddq xmm3, xmm5
    movd eax, xmm3
6:  test esi, esi
    jz 8f
7:  movzx ecx, byte ptr [rdi]
    xor edx, edx
    cmp cl, \value
    sete dl
    add eax, edx
    and ecx, 192
    cmp ecx, 128
    setne dl
    shl edx, 16
    add eax, edx
    inc rdi
    dec esi
    jnz 7b
8:  ret
#else
#error Unsupported ABI
#endif
.endm
.set needle, 0
.rept 256
    scan needle
    .set needle, needle + 1
.endr
