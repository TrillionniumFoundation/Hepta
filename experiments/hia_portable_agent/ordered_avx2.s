.intel_syntax noprefix
.text
.globl r17_gemm2x128
.type r17_gemm2x128,@function
r17_gemm2x128:
    jmp guard_begin
guard_extent:
    mov eax,1
    shl rax,32
    ret
guard_null:
    mov eax,2
    shl rax,32
    ret
guard_address:
    mov eax,3
    shl rax,32
    ret
guard_alias:
    mov eax,4
    shl rax,32
    ret
guard_shape:
    mov eax,1
    ret
guard_domain:
    mov eax,2
    ret
guard_begin:
    cmp rsi,1048576
    ja guard_extent
    test rsi,rsi
    je guard_donerdi
    test rdi,rdi
    je guard_null
    mov rax,rdi
    add rax,rsi
    jb guard_address
guard_donerdi:
    cmp rcx,1048576
    ja guard_extent
    test rcx,rcx
    je guard_donerdx
    test rdx,rdx
    je guard_null
    mov rax,rdx
    add rax,rcx
    jb guard_address
guard_donerdx:
    cmp r9,1048576
    ja guard_extent
    test r9,r9
    je guard_doner8
    test r8,r8
    je guard_null
    mov rax,r8
    add rax,r9
    jb guard_address
guard_doner8:
    test r9,r9
    je guard_shapechecks
    lea r10,[r8+r9]
    test rsi,rsi
    je guard_afterrdi
    mov rax,rdi
    add rax,rsi
    cmp rax,r8
    jbe guard_afterrdi
    cmp r10,rdi
    ja guard_alias
guard_afterrdi:
    test rcx,rcx
    je guard_afterrdx
    mov rax,rdx
    add rax,rcx
    cmp rax,r8
    jbe guard_afterrdx
    cmp r10,rdx
    ja guard_alias
guard_afterrdx:
guard_shapechecks:
    mov r10,[rsp+8]
    test r10,r10
    je guard_shape
    cmp r10,512
    ja guard_shape
    cmp rsi,2048
    jne guard_shape
    mov rax,r10
    shl rax,10
    cmp rcx,rax
    jne guard_shape
    mov rax,r10
    shl rax,4
    cmp r9,rax
    jne guard_shape
    mov eax,863
    vmovq xmm4,rax
    vpbroadcastq ymm4,xmm4
    movabs rax,0x800000000000036a
    vmovq xmm5,rax
    vpbroadcastq ymm5,xmm5
    movabs rax,0x8000000000000114
    vmovq xmm6,rax
    vpbroadcastq ymm6,xmm6
    mov eax,1073741823
    vmovq xmm7,rax
    vpbroadcastq ymm7,xmm7
    vpxor ymm3,ymm3,ymm3
    mov r11,rdi
    add rsi,rdi
    xor r9d,r9d
guard_next:
    vmovdqu ymm0,[r11]
    vpsllq ymm0,ymm0,1
    vpsrlq ymm1,ymm0,53
    vpsubq ymm2,ymm1,ymm4
    vpsllvq ymm2,ymm0,ymm2
    vpsubq ymm1,ymm1,ymm5
    vpcmpgtq ymm1,ymm1,ymm6
    vpor ymm1,ymm1,ymm7
    vpand ymm1,ymm1,ymm0
    vpor ymm1,ymm1,ymm2
    vpor ymm3,ymm3,ymm1
    add r11,32
    cmp r11,rsi
    jb guard_next
    test r9d,r9d
    jne guard_check
    inc r9d
    mov r11,rdx
    mov rsi,r10
    shl rsi,10
    add rsi,rdx
    jmp guard_next
guard_check:
    vptest ymm3,ymm3
    vzeroupper
    jne guard_domain
    sub rsp,16
    stmxcsr [rsp]
    mov DWORD PTR [rsp+4],8064
    ldmxcsr [rsp+4]
    lea r9,[r8+r10*8]
cols4_begin:
    cmp r10,4
    jb cols4_done
    xorpd xmm0,xmm0
    xorpd xmm1,xmm1
    xorpd xmm2,xmm2
    xorpd xmm3,xmm3
    xor ecx,ecx
cols4_k:
    movsd xmm4,QWORD PTR [rdi+rcx]
    movhpd xmm4,QWORD PTR [rdi+rcx+1024]
    movsd xmm5,QWORD PTR [rdx+rcx+0]
    unpcklpd xmm5,xmm5
    mulpd xmm5,xmm4
    addpd xmm0,xmm5
    movsd xmm6,QWORD PTR [rdx+rcx+1024]
    unpcklpd xmm6,xmm6
    mulpd xmm6,xmm4
    addpd xmm1,xmm6
    movsd xmm7,QWORD PTR [rdx+rcx+2048]
    unpcklpd xmm7,xmm7
    mulpd xmm7,xmm4
    addpd xmm2,xmm7
    movsd xmm5,QWORD PTR [rdx+rcx+3072]
    unpcklpd xmm5,xmm5
    mulpd xmm5,xmm4
    addpd xmm3,xmm5
    add rcx,8
    cmp rcx,1024
    jb cols4_k
    pextrw eax,xmm0,3
    and eax,32752
    cmp eax,32752
    je cols4_nonfinite
    pextrw eax,xmm0,7
    and eax,32752
    cmp eax,32752
    je cols4_nonfinite
    movlpd QWORD PTR [r8+0],xmm0
    movhpd QWORD PTR [r9+0],xmm0
    pextrw eax,xmm1,3
    and eax,32752
    cmp eax,32752
    je cols4_nonfinite
    pextrw eax,xmm1,7
    and eax,32752
    cmp eax,32752
    je cols4_nonfinite
    movlpd QWORD PTR [r8+8],xmm1
    movhpd QWORD PTR [r9+8],xmm1
    pextrw eax,xmm2,3
    and eax,32752
    cmp eax,32752
    je cols4_nonfinite
    pextrw eax,xmm2,7
    and eax,32752
    cmp eax,32752
    je cols4_nonfinite
    movlpd QWORD PTR [r8+16],xmm2
    movhpd QWORD PTR [r9+16],xmm2
    pextrw eax,xmm3,3
    and eax,32752
    cmp eax,32752
    je cols4_nonfinite
    pextrw eax,xmm3,7
    and eax,32752
    cmp eax,32752
    je cols4_nonfinite
    movlpd QWORD PTR [r8+24],xmm3
    movhpd QWORD PTR [r9+24],xmm3
    add r8,32
    add r9,32
    add rdx,4096
    sub r10,4
    jmp cols4_begin
cols4_nonfinite:
    ldmxcsr [rsp]
    add rsp,16
    mov eax,3
    ret
cols4_done:
cols1_begin:
    cmp r10,1
    jb cols1_done
    xorpd xmm0,xmm0
    xor ecx,ecx
cols1_k:
    movsd xmm4,QWORD PTR [rdi+rcx]
    movhpd xmm4,QWORD PTR [rdi+rcx+1024]
    movsd xmm5,QWORD PTR [rdx+rcx+0]
    unpcklpd xmm5,xmm5
    mulpd xmm5,xmm4
    addpd xmm0,xmm5
    add rcx,8
    cmp rcx,1024
    jb cols1_k
    pextrw eax,xmm0,3
    and eax,32752
    cmp eax,32752
    je cols1_nonfinite
    pextrw eax,xmm0,7
    and eax,32752
    cmp eax,32752
    je cols1_nonfinite
    movlpd QWORD PTR [r8+0],xmm0
    movhpd QWORD PTR [r9+0],xmm0
    add r8,8
    add r9,8
    add rdx,1024
    sub r10,1
    jmp cols1_begin
cols1_nonfinite:
    ldmxcsr [rsp]
    add rsp,16
    mov eax,3
    ret
cols1_done:
    ldmxcsr [rsp]
    add rsp,16
    xor eax,eax
    ret
.size r17_gemm2x128,.-r17_gemm2x128
