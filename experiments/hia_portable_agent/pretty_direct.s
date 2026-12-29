.intel_syntax noprefix
.text
.globl render
.type render,@function
# SysV render(src,n,dst,cap). Inputs are already checked compact Core.
render:
    test rsi, rsi
    je .Lfail
    cmp rsi, 262144
    ja .Lfail
    cmp rcx, 132
    jb .Lfail
    add rsi, rdi
    mov r8, rdx
    mov eax, 1048576
    cmp rcx, rax
    cmova rcx, rax
    sub rcx, 132
    add rcx, rdx
    xor r9, r9
    mov r10, -1
    mov eax, 32
    vpbroadcastb zmm1, eax
    mov eax, 34
    vpbroadcastb xmm2, eax
    mov eax, 92
    vpbroadcastb xmm3, eax
.Lnext:
    cmp rdi, rsi
    je .Lfinish
    cmp rdx, rcx
    ja .Lfail
    movzx eax, BYTE PTR [rdi]
    inc rdi
    mov [rdx], al
    inc rdx
    cmp al, 34
    je .Lscan
    cmp al, 58
    je .Lcolon
    cmp al, 44
    je .Lline
    mov r11, rax
    or al, 32
    cmp al, 123
    je .Lopen
    cmp al, 125
    jne .Lnext
    sub r9, 2
    jb .Lfail
    dec rdx
    jmp .Lindent
.Lcolon:
    mov BYTE PTR [rdx], 32
    inc rdx
    jmp .Lnext
.Lopen:
    cmp rdi, rsi
    je .Lfail
    cmp r9, 128
    jae .Lfail
    add r11, 2
    cmp [rdi], r11b
    jne .Ldeeper
    mov [rdx], r11b
    inc rdi
    inc rdx
    jmp .Lnext
.Ldeeper:
    add r9, 2
.Lline:
    xor r11, r11
.Lindent:
    mov BYTE PTR [rdx], 10
    inc rdx
    bzhi rax, r10, r9
    kmovq k1, rax
    vmovdqu8 [rdx]{k1}, zmm1
    cmp r9, 64
    jbe .Lendline
    mov rax, r9
    sub rax, 64
    bzhi rax, r10, rax
    kmovq k1, rax
    vmovdqu8 [rdx+64]{k1}, zmm1
.Lendline:
    add rdx, r9
    test r11, r11
    je .Lnext
    mov [rdx], r11b
    inc rdx
    jmp .Lnext
.Lscan:
    lea r11, [rdi+16]
    cmp r11, rsi
    ja .Lscalar
    lea r11, [rdx+15]
    cmp r11, rcx
    ja .Lscalar
    vmovdqu8 xmm0, [rdi]
    vpcmpeqb k2, xmm0, xmm2
    vpcmpeqb k3, xmm0, xmm3
    korq k2, k2, k3
    kmovq rax, k2
    tzcnt rax, rax
    jc .Lchunk
    inc rax
    bzhi r11, r10, rax
    kmovq k1, r11
    vmovdqu8 [rdx]{k1}, xmm0
    add rdi, rax
    add rdx, rax
    cmp BYTE PTR [rdi-1], 34
    je .Lnext
    jmp .Lescape
.Lchunk:
    vmovdqu8 [rdx], xmm0
    add rdi, 16
    add rdx, 16
    jmp .Lscan
.Lscalar:
    cmp rdi, rsi
    je .Lfail
    cmp rdx, rcx
    ja .Lfail
    movzx eax, BYTE PTR [rdi]
    inc rdi
    mov [rdx], al
    inc rdx
    cmp al, 34
    je .Lnext
    cmp al, 92
    jne .Lscan
.Lescape:
    cmp rdi, rsi
    je .Lfail
    cmp rdx, rcx
    ja .Lfail
    movzx eax, BYTE PTR [rdi]
    inc rdi
    mov [rdx], al
    inc rdx
    jmp .Lscan
.Lfinish:
    test r9, r9
    jne .Lfail
    mov BYTE PTR [rdx], 10
    mov rax, rdx
    sub rax, r8
    inc rax
    vzeroupper
    ret
.Lfail:
    xor eax, eax
    vzeroupper
    ret
.size render,.-render
.section .note.GNU-stack,"",@progbits
