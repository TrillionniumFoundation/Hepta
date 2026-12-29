.intel_syntax noprefix
.text
.globl text_head
.type text_head,@function
text_head:
    xor rax,rax
    cmp rsi,4096
    ja invalid
    test rsi,rsi
    jne entry
invalid:
    ret
entry:
    mov r11,rsi
    movabs r8,3345456959416527208
    mov ecx,10
    vpbroadcastb zmm1,ecx
    mov rcx,-1
    kmovq k1,rcx
next:
    cmp qword ptr [rdi],r8
    je marked
    cmp byte ptr [rdi],35
    jbe miss
    mov eax,3
    jmp store
marked:
    cmp byte ptr [rdi+8],118
    jne miss
    cmp byte ptr [rdi+10],32
    jne miss
    movzx eax,byte ptr [rdi+9]
    sub eax,49
    cmp eax,1
    ja miss
    vmovdqu8 zmm0{k1}{z},[rdi]
    vpcmpeqb k2,zmm0,zmm1
    vpmovb2m k3,zmm0
    kmovq r9,k2
    kmovq r10,k3
    tzcnt r9,r9
    tzcnt r10,r10
    cmp r9,r10
    jae miss
    inc eax
    jmp store
miss:
    xor eax,eax
store:
    mov byte ptr [rdx],al
    add rdi,64
    add rdx,1
    sub rsi,1
    jne next
    vzeroupper
    mov rax,r11
    ret
.size text_head,.-text_head
