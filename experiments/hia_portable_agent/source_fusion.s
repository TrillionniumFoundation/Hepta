.intel_syntax noprefix
.text
.globl text_scan
.type text_scan,@function
.macro scan_body flavour
    xor rax,rax
    xor rdx,rdx
    cmp rsi,16777216
    ja .Linvalid\@
    test rsi,rsi
    jne .Lentry\@
.Linvalid\@:
    ret
.Lentry\@:
.if \flavour & 1
    push rbx
    xor rbx,rbx
    xor r8,r8
.endif
.if \flavour & 2
    push r12
    xor r12,r12
    xor r9,r9
    movzx ecx,byte ptr [rdi+rsi-1]
    cmp ecx,9
    sete dl
    cmp ecx,32
    sete cl
    or dl,cl
.endif
    mov ecx,10
    vpbroadcastb zmm1,ecx
    mov ecx,32
    vpbroadcastb zmm2,ecx
    mov ecx,9
    vpbroadcastb zmm3,ecx
.if \flavour & 1
    mov ecx,4
    vpbroadcastb zmm4,ecx
.endif
.if \flavour & 2
    mov ecx,13
    vpbroadcastb zmm5,ecx
.endif
    mov rcx,-1
    kmovq k1,rcx
.Lnext\@:
    cmp rsi,64
    jae .Lscan\@
    mov rcx,-1
    bzhi rcx,rcx,rsi
    kmovq k1,rcx
.Lscan\@:
    vmovdqu8 zmm0{k1}{z},[rdi]
    vpcmpeqb k2,zmm0,zmm1
    vpcmpeqb k3,zmm0,zmm2
.if \flavour & 1
    vpsubb zmm6,zmm0,zmm3
    vpcmpub k4,zmm6,zmm4,2
    korq k4,k4,k3
    kandnq k4,k4,k1
.endif
.if \flavour & 2
    vpcmpeqb k5,zmm0,zmm3
    vpcmpeqb k6,zmm0,zmm5
    korq k7,k5,k3
    korq k6,k6,k2
.endif
.if \flavour & 1
    kmovq r11,k2
    popcnt r11,r11
    add r8,r11
    kmovq r10,k4
    mov r11,r10
    shld r11,rbx,1
    mov rbx,r10
    andn r11,r11,r10
    popcnt r11,r11
    add rax,r11
.endif
.if \flavour & 2
    kmovq r11,k5
    popcnt r11,r11
    add r9,r11
    kmovq r10,k7
    mov r11,r10
    shld r11,r12,1
    mov r12,r10
    kmovq rcx,k6
    and r11,rcx
    popcnt r11,r11
    add rdx,r11
.endif
    add rdi,64
    sub rsi,64
    ja .Lnext\@
    vzeroupper
.if \flavour & 1
    shl r8,32
    or rax,r8
.endif
.if \flavour & 2
    shl r9,32
    or rdx,r9
    pop r12
.endif
.if \flavour & 1
    pop rbx
.endif
    ret
.endm

text_scan:
.if MODE == 4
    push rdi
    push rsi
    sub rsp,8
    call .Lwc
    mov [rsp],rax
    mov rdi,[rsp+16]
    mov rsi,[rsp+8]
    call .Llint
    pop rax
    pop rsi
    pop rdi
    ret
.Lwc:
    scan_body 1
.Llint:
    scan_body 2
.else
    scan_body MODE
.endif
.size text_scan,.-text_scan
