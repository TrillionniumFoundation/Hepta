.intel_syntax noprefix
.text
.globl text_stat
.type text_stat,@function
text_stat:
    xor eax,eax
    cmp rsi,16777216
    ja no_data
    test rsi,rsi
    je no_data
    xor edx,edx
    xor r8d,r8d
    xor r9d,r9d
.ifdef LINT
    movzx eax,byte ptr [rdi+rsi-1]
    cmp eax,9
    sete r8b
    cmp eax,32
    sete al
    or r8b,al
.endif
    mov eax,10
    vpbroadcastb zmm1,eax
    mov eax,32
    vpbroadcastb zmm2,eax
    mov eax,9
    vpbroadcastb zmm3,eax
.ifdef LINT
    mov eax,13
.else
    mov eax,4
.endif
    vpbroadcastb zmm4,eax
    mov rax,-1
    kmovq k1,rax
next:
    cmp rsi,64
    jae scan
    bzhi rax,rax,rsi
    kmovq k1,rax
scan:
    vmovdqu8 zmm0{k1}{z},[rdi]
    vpcmpeqb k2,zmm0,zmm1
    vpcmpeqb k3,zmm0,zmm2
.ifdef LINT
    vpcmpeqb k4,zmm0,zmm3
    vpcmpeqb k5,zmm0,zmm4
    korq k3,k3,k4
    korq k2,k2,k5
    kmovq r11,k4
    kmovq r10,k3
    kmovq rcx,k2
.else
    vpsubb zmm5,zmm0,zmm3
    vpcmpub k4,zmm5,zmm4,2
    korq k3,k3,k4
    kandnq k3,k3,k1
    kmovq r11,k2
    kmovq r10,k3
.endif
    popcnt r11,r11
    add r9,r11
    mov r11,r10
    shld r11,rdx,1
    mov rdx,r10
.ifdef LINT
    and r11,rcx
.else
    andn r11,r11,r10
.endif
    popcnt r11,r11
    add r8,r11
    add rdi,64
    sub rsi,64
    ja next
    vzeroupper
    shl r9,32
    mov rax,r8
    or rax,r9
no_data:
    ret
.size text_stat,.-text_stat
