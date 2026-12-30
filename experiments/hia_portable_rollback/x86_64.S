.intel_syntax noprefix
.text
/* Immediately after successful descriptor checks, r10=ptr, r11=size. */
lea rax,[r11+15]
and rax,-16
add rax,1168
mov rdx,rsp
sub rdx,rax
jc .Lbad
lea rcx,[rsp+8]
test rsi,rsi
jz .Lout
cmp rdi,rcx
jae .Lout
lea rcx,[rdi+rsi]
cmp rdx,rcx
jb .Lbad
.Lout:
test r11,r11
jz .Lbegin
lea rcx,[rsp+8]
cmp r10,rcx
jae .Lbegin
lea rcx,[r10+r11]
cmp rdx,rcx
jae .Lbegin
.Lbad:
mov eax,4
shl rax,32
ret
.Lbegin:
mov rcx,rsp
.Lprobe:
cmp rax,4096
jb .Lready
sub rsp,4096
mov byte ptr [rsp],0
sub rax,4096
jmp .Lprobe
.Lready:
mov rsp,rdx
mov byte ptr [rsp],0
mov [rsp+1152],r10
mov [rsp+1160],rcx
mov rdx,r10
lea r10,[rsp+1168]
test r11,r11
jz .Lstart
xor eax,eax
.Lcopy:
mov cl,[rdx+rax]
mov [r10+rax],cl
inc rax
cmp rax,r11
jb .Lcopy
.Lstart:
/* split */
mov rcx,rax
shr rcx,32
jnz .Ldone
test r11,r11
jz .Ldone
mov rdx,[rsp+1152]
xor ecx,ecx
.Lcommit:
mov r8b,[r10+rcx]
mov [rdx+rcx],r8b
inc rcx
cmp rcx,r11
jb .Lcommit
.Ldone:
mov rsp,[rsp+1160]
ret
